#!/usr/bin/python3
# pigStyle 3.4.2 — quatre fonds d’écran, installateur autonome et réversible.
import argparse, base64, datetime, hashlib, io, json, os, re, shutil, signal, stat, subprocess, sys, tempfile, time, types, zipfile
from pathlib import Path
HOME=Path.home().resolve()
STYLE=HOME/".local/bin/pigstyle"
DATA=HOME/".local/share/pigOSx"
STATE=HOME/".local/state/pigStyle30"
BACKUPS=STATE/"installation34-fonds"
AUTO=HOME/".config/autostart/pigStyle34-fonds.desktop"
GTKCSS=HOME/".config/gtk-3.0/gtk.css"
LOG=STATE/"adaptive.log"
SCHEMA="org.cinnamon.desktop.background"
KEYS={SCHEMA:("picture-uri","picture-uri-list","picture-options","slideshow-enabled"),SCHEMA+".slideshow":("slideshow-enabled",)}
NAMES=("Glass","Midnight","Pearl","Fusion")

def sha(data):return hashlib.sha256(data).hexdigest()
def note(msg):print(msg,flush=True)
def safe(p):
    p=Path(p)
    if not p.is_absolute() or p.is_symlink() or not p.resolve().is_relative_to(HOME):
        raise RuntimeError("Chemin non sûr : "+str(p))
    if p.exists() and (not p.is_file() or p.stat().st_uid!=os.getuid()):
        raise RuntimeError("Fichier non modifiable : "+str(p))
    return p
def read(p):
    p=safe(p);return p.read_bytes() if p.exists() else None
def write(p,b,mode=0o600):
    p=safe(p)
    if b is None:p.unlink(missing_ok=True);return
    p.parent.mkdir(parents=True,exist_ok=True)
    fd,tmp=tempfile.mkstemp(dir=p.parent)
    try:
        with os.fdopen(fd,"wb") as file:file.write(b);file.flush();os.fsync(file.fileno())
        os.chmod(tmp,mode);os.replace(tmp,p)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)
def asjson(d):return json.dumps(d,ensure_ascii=False,indent=2).encode()+b"\n"
def bundle():
    blob=base64.b64decode(BUNDLE,validate=True)
    if sha(blob)!=BUNDLE_HASH:raise RuntimeError("Archive intégrée non conforme.")
    with zipfile.ZipFile(io.BytesIO(blob)) as z:
        if len(z.namelist())!=len(HASHES) or set(z.namelist())!=set(HASHES):raise RuntimeError("Inventaire de l’archive non conforme.")
        res={n:z.read(n) for n in HASHES}
    for n,b in res.items():
        if sha(b)!=HASHES[n]:raise RuntimeError("Fichier intégré endommagé : "+n)
    for name in NAMES:
        b=res["wallpapers/"+name+".jpg"]
        if not b.startswith(b"\xff\xd8") or not b.endswith(b"\xff\xd9"):raise RuntimeError("JPEG non conforme : "+name)
    return res
def module(files,name):
    mod=types.ModuleType(name)
    exec(compile(files[name+".py"],name+".py","exec"),mod.__dict__)
    return mod
def proc():
    gui=[];worker=[]
    for p in Path("/proc").glob("[0-9]*/cmdline"):
        try:
            if p.parent.stat().st_uid!=os.getuid():continue
            args=[os.fsdecode(x) for x in p.read_bytes().split(b"\0") if x]
            if str(STYLE) not in args:continue
            if "--adaptive" in args:worker.append(int(p.parent.name))
            elif not any(x.startswith("--") for x in args):gui.append(int(p.parent.name))
        except (OSError,ValueError):pass
    return gui,worker
def close_gui():
    if proc()[0]:
        input("Ferme seulement pigStyle puis appuie sur Entrée… ")
        if proc()[0]:raise RuntimeError("pigStyle est encore ouvert. Installation annulée.")
def stop_workers():
    pids=proc()[1]
    for pid in pids:
        try:os.kill(pid,signal.SIGTERM)
        except ProcessLookupError:pass
    for _ in range(50):
        if not proc()[1]:return bool(pids)
        time.sleep(.1)
    raise RuntimeError("Service adaptatif encore actif.")
def start_worker():
    safe(LOG);LOG.parent.mkdir(parents=True,exist_ok=True)
    with LOG.open("a") as out:
        p=subprocess.Popen(["/usr/bin/python3",str(STYLE),"--adaptive"],stdin=subprocess.DEVNULL,stdout=out,stderr=out,start_new_session=True)
    time.sleep(.35)
    if p.poll() is not None and not proc()[1]:raise RuntimeError("Le service adaptatif n’a pas démarré.")
def refresh_desktop():
    # Seulement le processus des icônes du bureau, pas les fenêtres Nemo.
    def pids():
        out=[]
        for p in Path("/proc").glob("[0-9]*/comm"):
            try:
                if p.parent.stat().st_uid==os.getuid() and p.read_text().strip()=="nemo-desktop":
                    out.append(int(p.parent.name))
            except OSError:pass
        return out
    before=pids()
    if not before:
        note("Nemo Desktop non détecté. La règle sera utilisée à la prochaine ouverture du bureau.")
        return
    for pid in before:
        try:os.kill(pid,signal.SIGTERM)
        except ProcessLookupError:pass
    for _ in range(25):
        time.sleep(.1)
        if not set(before).intersection(pids()):break
    else:
        note("Nemo Desktop n’a pas confirmé le rechargement ; reconnecte ta session si nécessaire.")
        return
    time.sleep(.5)
    if not pids() and shutil.which("nemo-desktop"):
        safe(LOG);LOG.parent.mkdir(parents=True,exist_ok=True)
        with LOG.open("a") as out:
            subprocess.Popen(["nemo-desktop"],stdin=subprocess.DEVNULL,stdout=out,stderr=out,start_new_session=True)
    note("✓ Bureau Nemo rechargé ; les fenêtres de fichiers ne sont pas fermées.")

def cmd(args,check=True):
    return subprocess.run(args,capture_output=True,text=True,check=check)
def snapshot():
    res=[]
    for schema,keys in KEYS.items():
        r=cmd(["gsettings","list-keys",schema],False)
        if r.returncode:continue
        for key in keys:
            if key not in r.stdout.splitlines():continue
            if cmd(["gsettings","writable",schema,key]).stdout.strip()!="true":continue
            res.append([schema,key,cmd(["gsettings","get",schema,key]).stdout.strip()])
    if not any(s==SCHEMA and k in ("picture-uri","picture-uri-list") for s,k,v in res):
        raise RuntimeError("Réglage du fond Cinnamon introuvable ou verrouillé.")
    return res
def restore_settings(values):
    errors=[]
    for schema,key,value in values:
        try:
            if cmd(["gsettings","get",schema,key]).stdout.strip()!=value:
                cmd(["gsettings","set",schema,key,value])
        except Exception as e:errors.append(str(e))
    if errors:raise RuntimeError("Restauration GSettings partielle : "+" ; ".join(errors))
def autostart():
    for path in AUTO.parent.glob("*.desktop"):
        try:
            t=path.read_text()
            if re.search(r"(?im)^Exec=.*pigstyle.*--adaptive",t) and not re.search(r"(?im)^Hidden=true\s*$",t) and not re.search(r"(?im)^X-GNOME-Autostart-enabled=false\s*$",t):
                return {}
        except (OSError,UnicodeError):pass
    old=read(AUTO)
    if old is not None and b"X-PigStyle34=true" not in old:raise RuntimeError("Lanceur déjà utilisé : "+str(AUTO))
    line=str(STYLE)
    for ch in ('\\','"','$','`'):line=line.replace(ch,'\\'+ch)
    line=line.replace("%","%%")
    return {AUTO:('[Desktop Entry]\nType=Application\nName=pigStyle — Fonds et thèmes adaptatifs\nExec=/usr/bin/python3 "'+line+'" --adaptive\nOnlyShowIn=X-Cinnamon;Cinnamon;\nTerminal=false\nX-PigStyle34=true\n').encode()}
def make_backup(plan,settings):
    folder=BACKUPS/datetime.datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    rec={"settings":settings,"files":[],"worker":bool(proc()[1])}
    for i,(p,b) in enumerate(plan.items()):
        old=read(p)
        mode=stat.S_IMODE(p.stat().st_mode) if old is not None else (0o755 if p==STYLE else 0o644)
        item={"path":str(p.relative_to(HOME)),"present":old is not None,"mode":mode,"new_sha":sha(b),"old_sha":None if old is None else sha(old)}
        if old is not None:write(folder/(str(i)+".bak"),old,0o600)
        rec["files"].append(item)
    write(folder/"manifest.json",asjson(rec))
    return folder,rec
def restore_files(folder,rec,check_current=False):
    items=[]
    for i,entry in enumerate(rec["files"]):
        p=safe(HOME/entry["path"])
        old=read(folder/(str(i)+".bak")) if entry["present"] else None
        if entry["present"] and (old is None or sha(old)!=entry["old_sha"]):raise RuntimeError("Sauvegarde altérée : "+str(p))
        now=read(p)
        if check_current and (now is None or sha(now)!=entry["new_sha"]):raise RuntimeError("Fichier modifié depuis l’installation : "+str(p)+". Retour annulé.")
        items.append((p,old,entry["mode"]))
    for p,b,mode in reversed(items):write(p,b,mode)
def self_test(files):
    import gi;gi.require_version("GdkPixbuf","2.0")
    from gi.repository import GdkPixbuf
    patcher=module(files,"patchstyle")
    import gi;gi.require_version("Gtk","3.0")
    from gi.repository import Gtk
    Gtk.CssProvider().load_from_data(patcher.CSS_GUARD)
    test=b"/* configuration personnelle */\n.background { background-color: #202731; }\n"
    patched=patcher.css_guard(test)
    assert patched.startswith(test) and patched==patcher.css_guard(patched)
    assert patched.count(patcher.CSS_BEGIN)==1
    assert b".nemo-desktop.nemo-canvas-item" in patched and b"color: #ffffff" in patched
    compile(files["pigwallpapers.py"],"pigwallpapers.py","exec")
    with tempfile.TemporaryDirectory() as td:
        for name in NAMES:
            p=Path(td)/(name+".jpg");p.write_bytes(files["wallpapers/"+name+".jpg"])
            pix=GdkPixbuf.Pixbuf.new_from_file(str(p))
            if (pix.get_width(),pix.get_height())!=(3840,2160):raise RuntimeError("Dimensions JPEG incorrectes.")
    if STYLE.is_file():patcher.patch(STYLE.read_text())
    note("✓ Archive, syntaxe et décodage des quatre JPEG 3840 × 2160 validés.")
def install(files):
    if not STYLE.is_file():raise RuntimeError("pigStyle installé introuvable : "+str(STYLE))
    old=read(STYLE)
    patcher=module(files,"patchstyle")
    new=patcher.patch(old.decode("utf-8")).encode()
    compile(new,str(STYLE),"exec")
    self_test(files)
    # Ne pas écrire dans dconf sans une session graphique appartenant à l’utilisateur.
    if not os.environ.get("DBUS_SESSION_BUS_ADDRESS") or not (os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")):
        raise RuntimeError("Lance cette commande dans le terminal de ta session Cinnamon graphique.")
    settings=snapshot()
    close_gui()
    plan={STYLE:new,DATA/"pigwallpapers.py":files["pigwallpapers.py"],GTKCSS:patcher.css_guard(read(GTKCSS))}
    for name in NAMES:plan[DATA/"wallpapers/pigStyle34"/(name+".jpg")]=files["wallpapers/"+name+".jpg"]
    plan.update(autostart())
    # Sauvegarde de tous les fichiers que l’on va remplacer, et des réglages de fond.
    folder,rec=make_backup(plan,settings)
    stopped=False
    try:
        stopped=stop_workers()
        if read(STYLE)!=old:raise RuntimeError("pigStyle a changé simultanément.")
        for p,b in plan.items():
            previous=read(p)
            if previous!=b:write(p,b,0o755 if p==STYLE else 0o644)
        r=cmd(["/usr/bin/python3",str(STYLE),"--fonds-sync"],False)
        if r.returncode:raise RuntimeError(r.stderr.strip() or r.stdout.strip() or "Fond non confirmé.")
        start_worker()
        write(BACKUPS/"latest.json",asjson({"folder":folder.name}))
    except BaseException:
        try:stop_workers()
        except Exception:pass
        restore_files(folder,rec)
        restore_settings(settings)
        if rec["worker"]:start_worker()
        raise
    note("✓ pigStyle 3.4.2 installé. Quatre nouveaux fonds disponibles.")
    note(r.stdout.strip() or "✓ Réglages du fond vérifiés.")
    note("✓ Changement automatique actif selon ta préférence — aucun redémarrage nécessaire.")
    note("Ouvre pigStyle → Fonds d’écran pour choisir un fond fixe ou automatique.")
    note("Sauvegarde : "+str(folder))
    refresh_desktop()
def rollback():
    folder=BACKUPS/json.loads(read(BACKUPS/"latest.json"))["folder"]
    rec=json.loads(read(folder/"manifest.json"))
    # Vérifier toutes les identités avant de modifier le moindre fichier.
    for i,entry in enumerate(rec["files"]):
        p=safe(HOME/entry["path"]);now=read(p)
        if now is None or sha(now)!=entry["new_sha"]:raise RuntimeError("Fichier modifié depuis l’installation : "+str(p))
        if entry["present"]:
            old=read(folder/(str(i)+".bak"))
            if old is None or sha(old)!=entry["old_sha"]:raise RuntimeError("Sauvegarde altérée.")
    close_gui();stop_workers()
    restore_files(folder,rec)
    restore_settings(rec["settings"])
    if rec["worker"]:start_worker()
    note("✓ Version précédente de pigStyle et ancien fond restaurés.")
    refresh_desktop()
def main():
    parser=argparse.ArgumentParser(description="pigStyle 3.4.2 — fonds d’écran")
    group=parser.add_mutually_exclusive_group()
    group.add_argument("--self-test",action="store_true")
    group.add_argument("--rollback",action="store_true")
    args=parser.parse_args()
    if args.self_test:self_test(bundle());return
    if os.getuid()==0:raise RuntimeError("Ne pas lancer avec sudo.")
    if args.rollback:rollback()
    else:install(bundle())

# PAYLOAD
if __name__=="__main__":
    try:main()
    except (Exception,KeyboardInterrupt) as e:
        note("ÉCHEC : "+str(e));sys.exit(1)
