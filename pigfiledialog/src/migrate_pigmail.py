"""Opt-in, byte-preserving patch for the known pigMail 0.6.4 chooser only."""
import ast,hashlib,json,os,tempfile,time
from pathlib import Path

KNOWN_CHOOSE="5a7fb8b223d4f33a8e91424fedbad300d4efea9dc0c4d953ecec338ff1347a42"
MARK="# pigFileDialog direct adapter 0.1.1"
def digest(data):return hashlib.sha256(data).hexdigest()

def patch_code(raw):
    s=raw.decode("utf-8")
    if MARK in s:return raw
    tree=ast.parse(s)
    f=next((x for x in tree.body if isinstance(x,ast.FunctionDef) and x.name=="choose"),None)
    if f is None or digest(ast.get_source_segment(s,f).encode())!=KNOWN_CHOOSE:
        raise ValueError("Le sélecteur pigMail local est différent de la version 0.6.4 connue. Aucun changement.")
    lines=s.splitlines(keepends=True)
    i=f.body[0].lineno-1;indent=lines[i][:len(lines[i])-len(lines[i].lstrip())]
    addition=[
        MARK,
        "try:",
        " from pigfiledialog_ui.api import choose as pig_choose",
        "except ImportError:",
        " pig_choose=None",
        "if pig_choose is not None:",
        " return pig_choose(parent,title,save=save,name=name,folder=folder)",
    ]
    lines[i:i]=[indent+x+"\n" for x in addition]
    s="".join(lines)
    compile(s,"app.py","exec")
    return s.encode("utf-8")

def check_owned(p,directory=False):
    if p.is_symlink() or not (p.is_dir() if directory else p.is_file()) or p.stat().st_uid!=os.getuid():
        raise ValueError("Chemin non sûr : "+str(p))
def atomic(p,data,mode):
    fd,tmp=tempfile.mkstemp(prefix=".pigfiledialog-",dir=p.parent)
    try:
        os.fchmod(fd,mode)
        with os.fdopen(fd,"wb") as f:f.write(data);f.flush();os.fsync(f.fileno())
        os.replace(tmp,p)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)
def running(app):
    for p in Path("/proc").glob("[0-9]*/cmdline"):
        try:
            if p.parent.stat().st_uid==os.getuid() and os.fsencode(app) in p.read_bytes().split(b"\0"):return True
        except (OSError,ValueError):pass
    return False

def run(restore=False):
    if os.getuid()==0:raise ValueError("Lance cette commande sans sudo.")
    data=Path(os.environ.get("XDG_DATA_HOME") or Path.home()/".local/share")
    app=data/"pigmail-native/app/app.py"
    for p in (app.parent.parent,app.parent):check_owned(p,True)
    check_owned(app)
    if running(app):raise ValueError("Ferme pigMail complètement, y compris son icône de notification, puis relance la commande.")
    # Backup is private, separate from accounts, mail cache and app configuration.
    state=Path(os.environ.get("XDG_STATE_HOME") or Path.home()/".local/state")/"pigfiledialog"/"pigmail-backup"
    state.mkdir(parents=True,mode=0o700,exist_ok=True)
    check_owned(state,True);state.chmod(0o700)
    before=app.read_bytes();mode=app.stat().st_mode&0o777
    if restore:
        records=sorted(state.glob("*/record.json"),reverse=True)
        if not records:raise ValueError("Aucune sauvegarde disponible.")
        record=records[0];check_owned(record.parent,True);check_owned(record)
        meta=json.loads(record.read_text())
        backup=record.parent/"app.py";check_owned(backup)
        old=backup.read_bytes()
        if digest(before)!=meta["after"] or digest(old)!=meta["before"]:raise ValueError("Le code a évolué depuis le correctif : restauration annulée.")
        if running(app) or app.read_bytes()!=before:raise ValueError("pigMail a changé entre-temps.")
        atomic(app,old,meta["mode"])
        return "Ancien sélecteur restauré ; aucun compte modifié."
    after=patch_code(before)
    if before==after:return "pigMail utilise déjà pigFileDialog."
    backup=state/(time.strftime("%Y%m%d-%H%M%S")+"-"+os.urandom(4).hex());backup.mkdir(mode=0o700)
    atomic(backup/"app.py",before,0o600)
    atomic(backup/"record.json",json.dumps({"before":digest(before),"after":digest(after),"mode":mode}).encode(),0o600)
    if running(app) or app.read_bytes()!=before:raise ValueError("pigMail a changé entre-temps.")
    atomic(app,after,mode)
    return "pigFileDialog connecté à pigMail. Relance pigMail. Sauvegarde : "+str(backup)
