#!/usr/bin/env python3
"""Refresh approved artwork in a user session and report genuine reboot requests."""
import ast, base64, datetime, hashlib, json, os, re, shutil, stat, subprocess, tempfile
from pathlib import Path
import fcntl

DYNAMIC=Path(__file__).with_name("dynamic_icons.py")

def migrate_dynamic(home,data,script=DYNAMIC):
    app=data/"pigHub/app/pighub.py"
    if not safe(app,home) or not app.is_file() or app.is_symlink():return False
    try:
        if "pigHub Icones dynamiques 2.0" in app.read_text(encoding="utf-8"):return False
        if not script.is_file():raise RuntimeError("Correctif dynamique non installé")
        # Le correctif garde les raccourcis et les préférences, et refuse un Hub ouvert.
        result=subprocess.run(["/usr/bin/python3",str(script)],timeout=45,check=False)
        if result.returncode==0 and shutil.which("update-desktop-database") and (data/"applications").is_dir():
            subprocess.run(["update-desktop-database",str(data/"applications")],timeout=10,check=False)
        return result.returncode==0
    except (OSError,ValueError,RuntimeError,subprocess.TimeoutExpired) as e:
        print("Migration dynamique à réessayer :",e)
        return False


ASSET=Path("/usr/share/pighub-central/pighub.png")
ALIASES={"pighub","pighub-central","pighubcentral","pigapp-pighub"}

def safe(p,home):
    if not p.is_absolute() or not p.is_relative_to(home):return False
    here=home
    for part in p.relative_to(home).parts[:-1]:
        here=here/part
        if here.is_symlink() or (here.exists() and not here.is_dir()):return False
    return not p.exists() or p.is_symlink() or (p.is_file() and p.stat().st_uid==os.getuid())

def atomic(p,data,mode=0o644,expected=None):
    p.parent.mkdir(parents=True,exist_ok=True)
    fd,tmp=tempfile.mkstemp(prefix=".pighub-",dir=p.parent)
    try:
        with os.fdopen(fd,"wb") as w:w.write(data)
        os.chmod(tmp,mode)
        if expected is not None and (p.is_symlink() or p.read_bytes()!=expected):raise ValueError("Modification simultanée : "+str(p))
        os.replace(tmp,p)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)

def repair_profil_scope(home,data):
    """Repair only the known pigProfil injection, never rewrite the Hub."""
    app=data/"pigHub/app/pighub.py"
    if not safe(app,home) or app.is_symlink() or not app.is_file():return False
    try:
        if app.stat().st_size>2_000_000:return False
        original=app.read_bytes()
        source=original.decode("utf-8")
        if source.count("# pigProfil official icon 0.1.3")!=1 or source.count("# Fin pigProfil official icon")!=1:return False
        funcs=[n for n in ast.parse(source).body if isinstance(n,ast.FunctionDef) and n.name=="icon_candidates"]
        if len(funcs)!=1:return False
        f=funcs[0]
        lines=source.splitlines(keepends=True)
        start=next(i for i,line in enumerate(lines) if line.strip()=="# pigProfil official icon 0.1.3")
        end=next(i for i,line in enumerate(lines) if line.strip()=="# Fin pigProfil official icon")
        if not (f.lineno-1<start<end<=f.end_lineno):return False
        matches=[i for i in range(start+1,end) if re.fullmatch(r"[ \t]+_profil_icon = Path\(.+\)\s*",lines[i])]
        if len(matches)!=1:return False
        i=matches[0]
        indent=lines[i][:len(lines[i])-len(lines[i].lstrip())]
        lines[i:i+1]=[indent+"from pathlib import Path as _pigprofil_Path\n",lines[i].replace("_profil_icon = Path(","_profil_icon = _pigprofil_Path(",1)]
        fixed="".join(lines)
        compile(fixed,str(app),"exec")
        mode=stat.S_IMODE(app.stat().st_mode)
        backup=app.with_name(app.name+".avant-profil-scope-"+datetime.datetime.now().strftime("%Y%m%d-%H%M%S-%f"))
        if app.read_bytes()!=original:return False
        with backup.open("xb") as out:out.write(original)
        os.chmod(backup,mode)
        atomic(app,fixed.encode("utf-8"),mode,expected=original)
        print("pigHub : conflit d'import pigProfil corrigé. Sauvegarde :",backup)
        return True
    except (OSError,ValueError,SyntaxError,UnicodeError,StopIteration) as e:
        print("Correctif pigHub à réessayer :",e)
        return False

def paths(home,data):
    app=data/"pigHub/app"
    if (app/"pighub.py").is_file():
        yield app/"assets/pighub.png"
        if (app/"signature04").is_dir():yield app/"signature04/pighub.png"
        yield data/"icons/hicolor/512x512/apps/pighub.png"
    for base in (data/"icons",home/".icons"):
        if not base.is_dir() or base.is_symlink():continue
        for theme in base.iterdir():
            if theme.is_symlink() or not theme.is_dir() or not (theme.name.lower()=="hicolor" or theme.name.lower().startswith("pigosx")):continue
            for folder in theme.rglob("*"):
                if not folder.is_dir() or folder.is_symlink() or folder.name not in ("apps","applications"):continue
                for p in folder.iterdir():
                    if p.stem.lower() in ALIASES and p.suffix.lower() in (".png",".svg"):yield p

def svg(png):
    return ('<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 256 256" width="256" height="256"><title>pigHub 2027</title><image width="256" height="256" xlink:href="data:image/png;base64,'+base64.b64encode(png).decode()+'"/></svg>\n').encode()

def sync(home,data,state,png):
    if os.getuid()==0 or not png.startswith(b"\x89PNG\r\n\x1a\n"):raise ValueError("Not a user session or invalid image")
    if not safe(state/"marker",home):raise ValueError("Unsafe state path")
    # Une identité graphique volontairement actualisée par l'utilisateur
    # ne doit pas être remplacée périodiquement par une ancienne banque.
    current=data/"pigHub/app/pighub.py"
    if safe(current,home) and current.is_file() and not current.is_symlink():
        try:
            if "pigHub Icones dynamiques 2.0" in current.read_text(encoding="utf-8"):
                return []
        except (OSError,UnicodeError):
            return []
    backup=state/"originals"
    if backup.is_symlink():raise ValueError("Unsafe backup directory")
    backup.mkdir(parents=True,mode=0o700,exist_ok=True)
    images={".png":png,".svg":svg(png)}
    changed=[]
    for p in dict.fromkeys(paths(home,data)):
        if not safe(p,home):continue
        try:
            new=images[p.suffix.lower()]
            if p.is_file() and not p.is_symlink() and p.read_bytes()==new:continue
            receipt=backup/(hashlib.sha256(str(p).encode()).hexdigest()+".json")
            if not receipt.exists():
                old={"link":os.readlink(p)} if p.is_symlink() else {"data":base64.b64encode(p.read_bytes()).decode()} if p.is_file() else {"absent":True}
                atomic(receipt,json.dumps({"path":str(p),**old}).encode(),0o600)
            atomic(p,new);changed.append(p)
        except (OSError,ValueError,RuntimeError) as e:print("Icône conservée :",p,e)
    return changed

def notify_reboot(home,state,required=Path("/run/reboot-required"),bootid=Path("/proc/sys/kernel/random/boot_id")):
    if not required.is_file() or not shutil.which("notify-send"):return False
    marker=state/"reboot-notified"
    if not safe(marker,home) or marker.is_symlink():return False
    try:
        token=bootid.read_text().strip()
        if marker.is_file() and marker.read_text()==token:return False
        p=subprocess.run(["notify-send","--app-name=pigOSx","--icon=system-reboot","Redémarrage recommandé","Des mises à jour système ont été installées. Redémarre quand cela te convient."],timeout=10,check=False)
        if p.returncode==0:
            atomic(marker,token.encode(),0o600)
            return True
    except (OSError,subprocess.TimeoutExpired):pass
    return False

def main():
    home=Path.home()
    data=Path(os.environ.get("XDG_DATA_HOME") or home/".local/share")
    state=Path(os.environ.get("XDG_STATE_HOME") or home/".local/state")/"pighub-central"
    if not safe(state/"lock",home):return 1
    state.mkdir(parents=True,mode=0o700,exist_ok=True)
    with (state/"lock").open("a+") as lock:
        try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:return 0
        repair_profil_scope(home,data)
        changed=sync(home,data,state,ASSET.read_bytes())
        if changed:
            roots=set()
            for p in changed:
                for root in (data/"icons",home/".icons"):
                    if p.is_relative_to(root) and len(p.relative_to(root).parts)>2:roots.add(root/p.relative_to(root).parts[0])
            for root in roots:
                if shutil.which("gtk-update-icon-cache") and not (root/"icon-theme.cache").is_symlink():subprocess.run(["gtk-update-icon-cache","-f","-t",str(root)],capture_output=True,check=False,timeout=10)
        migrate_dynamic(home,data)
        notify_reboot(home,state)
    return 0
if __name__=="__main__":raise SystemExit(main())


