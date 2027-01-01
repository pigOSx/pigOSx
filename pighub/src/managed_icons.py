#!/usr/bin/env python3
"""Synchronise the pigOSx icon bank and actual installed package icons, in user session."""
import argparse
import base64
import configparser
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import tempfile

BANK=Path("/usr/share/pighub-central/icon-bank")
SYSTEM=Path("/usr/share")
PNG=b"\x89PNG\r\n\x1a\n"
SPECIAL={"pighubcentral":"pighub","pighub-central":"pighub","pighub-signature-four":"pighub","pigmail-native":"pigmail"}
NEMO={"nemo","nemo-home","nemo-file-manager","nemo-folder-handler","org.cinnamon.nemo","system-file-manager"}
FIREFOX={"firefox","firefox-esr","org.mozilla.firefox","firefox_firefox","pigfirefox","pigosx-pigfirefox-smartglass"}
def key(name,firefox=False):
    n=name.casefold().removesuffix(".desktop")
    if n in NEMO:return "nemo"
    if n in FIREFOX:return "pigfirefox" if firefox else None
    for prefix in ("org.pigosx.","org.caussens.","fr.caussens.","pigapp-"):
        if n.startswith(prefix):n=n[len(prefix):];break
    n=SPECIAL.get(n,n)
    return n if re.fullmatch(r"pig[a-z0-9-]+",n) else None

def safe(p,home):
    try:
        if not p.is_absolute() or p==home or not p.is_relative_to(home):return False
        for parent in (p,*p.parents):
            if parent==home:break
            if parent.is_symlink():return False
            if parent.exists() and parent!=p and not parent.is_dir():return False
        return not p.exists() or(p.is_file() and p.stat().st_uid==os.getuid())
    except OSError:return False

def desktop(raw):
    try:
        txt=raw.decode("utf-8-sig")
        match=re.search(r"(?m)^\[Desktop Entry\][ \t]*\r?\n",txt)
        if not match:return None
        after=re.search(r"(?m)^\[",txt[match.end():])
        stop=match.end()+after.start() if after else len(txt)
        c=configparser.ConfigParser(interpolation=None,strict=False)
        c.optionxform=str
        c.read_string(txt[match.start():stop])
        e=c["Desktop Entry"]
        if e.get("Type")!="Application" or not e.get("Exec") or e.get("Hidden","false").lower()=="true":return None
        return txt,match.end(),stop,e
    except (ValueError,UnicodeError,configparser.Error,KeyError):return None

def patch_desktop(raw,icon):
    row=desktop(raw)
    if row is None:return raw
    txt,a,b,e=row
    section=txt[a:b]
    line="Icon="+str(icon).replace("\\","\\\\")
    if re.search(r"(?m)^Icon=[^\r\n]*",section):
        section=re.sub(r"(?m)^Icon=[^\r\n]*",lambda _:line,section,count=1)
    else:section=line+("\r\n" if "\r\n" in section else "\n")+section
    result=(txt[:a]+section+txt[b:]).encode("utf-8")
    return (b"\xef\xbb\xbf"+result) if raw.startswith(b"\xef\xbb\xbf") else result

def trusted_asset(p,system):
    try:
        return p.is_file() and p.resolve().is_relative_to(system.resolve()) and p.suffix.lower() in (".png",".svg") and 0<p.stat().st_size<4_000_000
    except OSError:return False

def named_asset(name,system):
    if not re.fullmatch(r"[a-zA-Z0-9_.-]+",name):return None
    for size in ("512x512","256x256","128x128","scalable","64x64","48x48","32x32"):
        for suffix in (".png",".svg"):
            p=system/"icons/hicolor"/size/"apps"/(name+suffix)
            if trusted_asset(p,system):return p
    for suffix in (".png",".svg"):
        p=system/"pixmaps"/(name+suffix)
        if trusted_asset(p,system):return p
    return None

def read_desktop(p):
    try:
        if not p.is_file() or p.stat().st_size>100_000:return None
        return p.read_bytes()
    except OSError:return None

def assets(bank=BANK,system=SYSTEM,firefox=False):
    result={p.stem:p for p in sorted(bank.glob("*.png")) if trusted_asset(p,system)}
    # Application-owned new package artwork wins over the generic legacy bank.
    for p in sorted((system/"applications").glob("*.desktop")):
        k=key(p.stem,firefox)
        if not k or k in ("nemo","pigfirefox"):continue
        raw=read_desktop(p)
        row=desktop(raw) if raw else None
        if row is None:continue
        icon=row[3].get("Icon","")
        # Never substitute a generic system or third-party image for a pig application.
        if not key(Path(icon).stem,firefox) and not re.fullmatch(r"pig[a-z0-9-]+",Path(icon).parent.name.casefold()):continue
        found=Path(icon) if icon.startswith("/") else named_asset(icon,system)
        if found and trusted_asset(found,system):result[k]=found
    for k,p in {"pighub":system/"pighub-central/pighub.png",
                "piganticons":system/"pixmaps/piganticons.png",
                "pigfirefox":system/"pigfirefox-icon/pigfirefox.png"}.items():
        if (k!="pigfirefox" or firefox) and trusted_asset(p,system):result[k]=p
    return result

def artwork(source,suffix):
    raw=source.read_bytes()
    if suffix==source.suffix.lower():return raw
    if suffix==".svg" and source.suffix.lower()==".png" and raw.startswith(PNG):
        return ('<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 256 256"><image width="256" height="256" xlink:href="data:image/png;base64,'+base64.b64encode(raw).decode()+'"/></svg>\n').encode()
    if suffix==".png":
        try:
            import gi
            gi.require_version("GdkPixbuf","2.0")
            from gi.repository import GdkPixbuf
            pic=GdkPixbuf.Pixbuf.new_from_file_at_scale(str(source),256,256,True)
            ok,data=pic.save_to_bufferv("png",[],[])
            return bytes(data) if ok else None
        except Exception:return None
    return None

def valid_exec(k,row):
    # Non-pig standard launchers are only handled on existing pigOSx installs.
    cmd=row[3].get("Exec","")
    if k=="nemo":return bool(re.search(r'(?:^|[/\s"])nemo(?:[\s"]|$)',cmd))
    if k=="pigfirefox":return bool(re.search(r'firefox',cmd,re.I))
    return True

def plan(home,data,desktop_dir,bank=BANK,system=SYSTEM):
    firefox=any(p.exists() for p in (data/"pigFirefox",data/"pigIdentity",data/"icons/pigosx-pigfirefox-minimal.png"))
    official=assets(bank,system,firefox)
    result={}
    def add(p,raw):
        if raw is not None and safe(p,home) and (not p.exists() or p.read_bytes()!=raw):result[p]=raw
    local=data/"applications"
    roots=[local]
    if desktop_dir and desktop_dir!=home and desktop_dir.is_relative_to(home):roots.append(desktop_dir)
    installed=set()
    for folder in roots:
        if folder.is_symlink():continue
        for p in sorted(folder.glob("*.desktop")):
            k=key(p.stem,firefox)
            if k not in official or not safe(p,home) or p.stat().st_size>100_000:continue
            raw=p.read_bytes(); row=desktop(raw)
            if not row or not valid_exec(k,row):continue
            installed.add(k)
            add(p,patch_desktop(raw,official[k]))
    # Add an override only for Nemo / Firefox whose system launcher uses the
    # native icon, preserving its original command and Desktop Entry ID.
    for p in sorted((system/"applications").glob("*.desktop")):
        k=key(p.stem,firefox)
        if k not in official:continue
        installed.add(k)
        if k not in ("nemo","pigfirefox") or (local/p.name).exists() or (local/p.name).is_symlink():continue
        raw=read_desktop(p)
        row=desktop(raw) if raw else None
        if row and valid_exec(k,row):
            revised=patch_desktop(raw,official[k])
            if revised!=raw:add(local/p.name,revised)
    hub=data/"pigHub/app"
    if (hub/"pighub.py").is_file() and safe(hub/"pighub.py",home):
        for k,src in official.items():
            if k in ("nemo","pigfirefox") and k not in installed:continue
            add(hub/"signature04"/(k+".png"),artwork(src,".png"))
            old=hub/"assets"/(k+".png")
            if old.exists() or k=="pighub":add(old,artwork(src,".png"))
    # Update existing icons in pigOSx-managed themes, never change the active
    # theme, panel layout, ordinary system icons or custom third-party themes.
    for root in (data/"icons",home/".icons"):
        if not root.is_dir() or root.is_symlink():continue
        for theme in root.iterdir():
            if not theme.is_dir() or theme.is_symlink() or not (theme.name.casefold()=="hicolor" or theme.name.casefold().startswith("pigosx")):continue
            for folder in theme.rglob("*"):
                if not folder.is_dir() or folder.is_symlink() or folder.name not in ("apps","applications"):continue
                for p in folder.iterdir():
                    k=key(p.stem,firefox)
                    if k not in official or p.suffix.lower() not in (".png",".svg") or not safe(p,home):continue
                    add(p,artwork(official[k],p.suffix.lower()))
    return result

def atomic(p,raw,mode):
    p.parent.mkdir(parents=True,exist_ok=True)
    fd,tmp=tempfile.mkstemp(prefix=".pigicon-",dir=p.parent)
    try:
        with os.fdopen(fd,"wb") as w:w.write(raw);w.flush();os.fsync(w.fileno())
        os.chmod(tmp,mode);os.replace(tmp,p)
    finally:Path(tmp).unlink(missing_ok=True)

def apply(home,state,changes):
    if not changes:return None
    if not safe(state/"marker",home):raise ValueError("État non sûr")
    state.mkdir(parents=True,mode=0o700,exist_ok=True)
    journal=Path(tempfile.mkdtemp(prefix="avant-",dir=state));journal.chmod(0o700)
    rows=[]
    for p,new in changes.items():
        if not safe(p,home):raise ValueError("Chemin non sûr")
        old=p.read_bytes() if p.exists() else None
        if old is not None and len(old)>4_000_000:raise ValueError("Fichier trop volumineux")
        mode=stat.S_IMODE(p.stat().st_mode) if old is not None else 0o644
        name=str(len(rows))+".bak"
        if old is not None:atomic(journal/name,old,0o600)
        rows.append((p,old,new,mode,name))
    atomic(journal/"journal.json",json.dumps([{"path":str(p.relative_to(home)),"backup":name if old is not None else None,"mode":mode,"after":hashlib.sha256(new).hexdigest()} for p,old,new,mode,name in rows],indent=2).encode(),0o600)
    done=[]
    try:
        for p,old,new,mode,name in rows:
            if not safe(p,home) or (p.read_bytes() if p.exists() else None)!=old:raise ValueError("Modification concurrente")
            atomic(p,new,mode);done.append((p,old,mode))
    except BaseException:
        for p,old,mode in reversed(done):
            if old is None:p.unlink(missing_ok=True)
            else:atomic(p,old,mode)
        raise
    return journal

def refresh(data,home,changes):
    if not changes:return
    roots=set()
    for p in changes:
        for root in (data/"icons",home/".icons"):
            if p.is_relative_to(root) and len(p.relative_to(root).parts)>2:roots.add(root/p.relative_to(root).parts[0])
    cmds=[["gtk-update-icon-cache","-f","-t",str(r)] for r in roots if not (r/"icon-theme.cache").is_symlink()]
    if (data/"applications").is_dir():cmds.append(["update-desktop-database",str(data/"applications")])
    for cmd in cmds:
        if not shutil.which(cmd[0]):continue
        try:subprocess.run(cmd,check=False,timeout=10,capture_output=True)
        except (OSError,subprocess.TimeoutExpired):pass

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument("--diagnostic",action="store_true");args=parser.parse_args()
    if os.getuid()==0:raise SystemExit("Ne pas exécuter avec sudo.")
    home=Path.home().resolve()
    data=Path(os.environ.get("XDG_DATA_HOME") or home/".local/share")
    state=Path(os.environ.get("XDG_STATE_HOME") or home/".local/state")/"pigosx-icons"
    if not safe(state/"lock",home) or not safe(data/"marker",home):raise SystemExit("Emplacement XDG extérieur ou non sûr")
    try:desktop_dir=Path(subprocess.check_output(["xdg-user-dir","DESKTOP"],text=True,timeout=4).strip())
    except (OSError,subprocess.SubprocessError):desktop_dir=None
    if args.diagnostic:
        for p in plan(home,data,desktop_dir):print("À actualiser :",p)
        return
    state.mkdir(parents=True,mode=0o700,exist_ok=True)
    fd=os.open(state/"lock",os.O_CREAT|os.O_NOFOLLOW|os.O_RDWR,0o600)
    with os.fdopen(fd,"a+") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        changes=plan(home,data,desktop_dir)
        backup=apply(home,state,changes);refresh(data,home,changes)
        print("pigOSx icônes :",len(changes),"ressource(s) actualisée(s).",flush=True)
        if backup:print("Sauvegarde :",backup,flush=True)
if __name__=="__main__":main()
