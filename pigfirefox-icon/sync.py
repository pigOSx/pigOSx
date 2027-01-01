#!/usr/bin/env python3
"""Install the approved pigFirefox artwork as the logged-in user."""
import base64, hashlib, json, os, re, shutil, subprocess, sys, tempfile
from pathlib import Path
import fcntl

ASSET=Path("/usr/share/pigfirefox-icon/pigfirefox.png")
CHOICES={"original":"pigfirefox.png","royal-blue":"royal-blue.png","royal-pink":"royal-pink.png"}
ALIASES={"firefox","firefox-esr","org.mozilla.firefox","firefox_firefox","pigfirefox","pigosx-pigfirefox-smartglass"}
PNG_MAGIC=b"\x89PNG\r\n\x1a\n"

def digest(data): return hashlib.sha256(data).hexdigest()

def safe(path,home):
    if not path.is_absolute() or not path.is_relative_to(home): return False
    current=home
    for part in path.relative_to(home).parts[:-1]:
        current=current/part
        if current.is_symlink() or (current.exists() and not current.is_dir()): return False
    return not path.exists() or path.is_symlink() or (path.is_file() and path.stat().st_uid==os.getuid())

def selection(home,data):
    p=data/"pigFirefox/icon-choice"
    if safe(p,home) and not p.is_symlink() and p.is_file():
        try:
            if p.stat().st_size<128:
                value=p.read_text().strip()
                if value in CHOICES:return value
        except (OSError,UnicodeError):pass
    return "original"

def selected_asset(home,data,root=ASSET.parent):
    return root/CHOICES[selection(home,data)]

def select(home,data,value):
    if os.getuid()==0 or value not in CHOICES:raise ValueError("Choix non valide")
    p=data/"pigFirefox/icon-choice"
    if not safe(p,home) or p.is_symlink():raise ValueError("Emplacement non sûr")
    atomic(p,(value+"\n").encode(),0o600)

def svg(png):
    encoded=base64.b64encode(png).decode()
    return ('<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 256 256" width="256" height="256"><!-- pigFirefox — logo 2027 --><image width="256" height="256" xlink:href="data:image/png;base64,'+encoded+'"/></svg>\n').encode()

def atomic(p,data,mode=0o644):
    p.parent.mkdir(parents=True,exist_ok=True)
    fd,tmp=tempfile.mkstemp(prefix=".pigfirefox-",dir=p.parent)
    try:
        with os.fdopen(fd,"wb") as w:w.write(data)
        os.chmod(tmp,mode)
        os.replace(tmp,p)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)

def calls(args,timeout=10):
    try:return subprocess.run(args,capture_output=True,text=True,timeout=timeout,check=False)
    except (OSError,subprocess.TimeoutExpired):return None

def icon_paths(home,data):
    master=data/"icons/pigosx-pigfirefox-minimal.png"
    yield master
    for n in ("pigosx-pigfirefox-flame.png","pigosx-pigfirefox-smartglass.png"):
        p=data/"icons"/n
        if p.exists() or p.is_symlink():yield p
    if (data/"pigIdentity").is_dir():
        yield data/"pigIdentity/pigfirefox-flame.svg"
    for base in (data/"icons",home/".icons"):
        if not base.is_dir() or base.is_symlink():continue
        for theme in base.iterdir():
            if theme.is_symlink() or not theme.is_dir():continue
            if theme.name.lower()!="hicolor" and not theme.name.lower().startswith("pigosx"):continue
            for folder in theme.rglob("*"):
                if not folder.is_dir() or folder.is_symlink() or folder.name not in ("apps","applications"):continue
                for p in folder.iterdir():
                    if p.stem.lower() in ALIASES and p.suffix.lower() in (".png",".svg"):yield p
    hub=data/"pigHub/app"
    if (hub/"signature04").is_dir():
        yield hub/"signature04/pigfirefox.png"
    if (hub/"assets/pigfirefox.png").exists():
        yield hub/"assets/pigfirefox.png"

def sync(home,data,state,png):
    if os.getuid()==0:raise RuntimeError("Run as the user, not root")
    if not png.startswith(PNG_MAGIC):raise ValueError("Invalid icon")
    if not safe(state/"marker",home):raise ValueError("Unsafe state directory")
    master=data/"icons/pigosx-pigfirefox-minimal.png"
    # Only migrate an existing pigFirefox installation, never a plain Firefox profile.
    if not (master.exists() or master.is_symlink() or (data/"pigFirefox").is_dir() or (data/"pigIdentity").is_dir()):
        return []
    state.mkdir(parents=True,mode=0o700,exist_ok=True)
    backup=state/"originals"
    if backup.is_symlink():raise ValueError("Unsafe backup directory")
    backup.mkdir(mode=0o700,exist_ok=True)
    artwork={".png":png,".svg":svg(png)}
    changed=[]
    for p in dict.fromkeys(icon_paths(home,data)):
        if not safe(p,home):continue
        new=artwork[p.suffix.lower()]
        try:
            if p.is_symlink() and (p.resolve()==master or p.resolve()==data/"pigIdentity/pigfirefox-flame.svg"):
                # The canonical master is replaced below, keeping the alias intact.
                if p!=master and p!=data/"pigIdentity/pigfirefox-flame.svg":continue
            if p.is_file() and not p.is_symlink() and p.read_bytes()==new:continue
            if p.exists() and not p.is_file() and not p.is_symlink():continue
            key=digest(str(p).encode())
            receipt=backup/(key+".json")
            if not receipt.exists():
                if p.is_symlink():old={"link":os.readlink(p)}
                elif p.is_file():old={"data":base64.b64encode(p.read_bytes()).decode()}
                else:old={"absent":True}
                atomic(receipt,json.dumps({"path":str(p),**old}).encode(),0o600)
            atomic(p,new);changed.append(p)
        except (OSError,RuntimeError,ValueError) as e:
            print("Icône conservée :",p,e,file=sys.stderr)
    return changed

def restart_identity(data,state,changed):
    # The historical watcher caches the window image on startup. Restart that
    # specific user-owned watcher gracefully once, never stop Firefox.
    if not changed:return
    folder=data/"pigIdentity"
    helper=folder/"pigidentity-helper.py"
    enabled=folder/"enabled"
    lockpath=folder/"watch.lock"
    if not (helper.is_file() and enabled.is_file() and lockpath.is_file()):return
    if any(p.is_symlink() for p in (folder,helper,enabled,lockpath)):return
    try:
        if b"pigIdentity" not in helper.read_bytes()[:512]:return
        with lockpath.open("a+") as lock:
            try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB);return
            except BlockingIOError:pass
            import time
            marker=enabled.read_bytes()
            # Verify the systemd user manager before pausing a running watcher.
            if not shutil.which("systemd-run"):return
            r=calls(["systemctl","--user","show-environment"])
            if not r or r.returncode:return
            enabled.unlink()
            acquired=False
            try:
                until=time.monotonic()+22
                while time.monotonic()<until:
                    try:
                        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB);acquired=True;break
                    except BlockingIOError:time.sleep(.4)
            finally:atomic(enabled,marker,0o600)
        if acquired:
            r=calls(["systemd-run","--user","--quiet","--collect","--unit=pigfirefox-identity-"+str(os.getpid()),"/usr/bin/python3",str(helper),"--watch"])
            if not r or r.returncode:print("Le veilleur se réactivera à la prochaine connexion.",file=sys.stderr)
    except OSError as e:print("Veilleur historique conservé :",e,file=sys.stderr)

def refresh_windows(asset):
    if not os.environ.get("DISPLAY"):return
    try:
        import gi
        gi.require_version("GdkPixbuf","2.0")
        from gi.repository import GdkPixbuf
        im=GdkPixbuf.Pixbuf.new_from_file_at_scale(str(asset),64,64,True)
        pixels=im.get_pixels();w,h=im.get_width(),im.get_height();stride=im.get_rowstride();ch=im.get_n_channels()
        values=[w,h]
        for y in range(h):
            for x in range(w):
                i=y*stride+x*ch;r,g,b=pixels[i:i+3];a=pixels[i+3] if ch==4 else 255
                values.append(a<<24|r<<16|g<<8|b)
        raw=",".join(map(str,values))
        r=calls(["xprop","-root","_NET_CLIENT_LIST"])
        if not r:return
        for ident in set(re.findall(r"0x[0-9a-fA-F]+",r.stdout)):
            cls=calls(["xprop","-id",ident,"WM_CLASS"])
            if cls and re.search(r'"(?:firefox(?:-esr)?|org\.mozilla\.firefox|firefox_firefox)"',cls.stdout,re.I):
                calls(["xprop","-id",ident,"-f","_NET_WM_ICON","32c","-set","_NET_WM_ICON",raw])
    except Exception as e:print("Fenêtres actualisées à la prochaine connexion :",e,file=sys.stderr)

def main():
    home=Path.home()
    data=Path(os.environ.get("XDG_DATA_HOME") or home/".local/share")
    base=Path(os.environ.get("XDG_STATE_HOME") or home/".local/state")
    state=base/"pigfirefox-icon"
    if not data.is_absolute() or not base.is_absolute():return 1
    if not safe(state/"lock",home):return 1
    state.mkdir(parents=True,mode=0o700,exist_ok=True)
    with (state/"lock").open("a+") as lock:
        try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:return 0
        asset=selected_asset(home,data)
        changed=sync(home,data,state,asset.read_bytes())
        if changed:
            roots=set()
            for p in changed:
                for root in (data/"icons",home/".icons"):
                    if p.is_relative_to(root) and len(p.relative_to(root).parts)>2:
                        roots.add(root/p.relative_to(root).parts[0])
            for root in roots:calls(["gtk-update-icon-cache","-f","-t",str(root)])
            calls(["update-desktop-database",str(data/"applications")])
            restart_identity(data,state,changed)
            print("pigFirefox : logo 2027 actualisé :",len(changed),"ressources.")
        if (data/"icons/pigosx-pigfirefox-minimal.png").is_file():refresh_windows(asset)
    return 0

if __name__=="__main__":sys.exit(main())

