"""Filesystem selection only. No uploading, execution, or file mutation on accept."""
import datetime
import fnmatch
import json
import mimetypes
import os
from pathlib import Path
import tempfile
from dataclasses import dataclass

VERSION="0.1.0"
VERSION_DATE="2026-12-27"
VIEWS=("grid","list","details")
SORTS=("name","date","size","type")
LIMIT=10000

def cfg():
    return Path(os.environ.get("XDG_CONFIG_HOME", str(Path.home()/".config")))/"pigfiledialog"

def atomic(path,data,mode=0o600):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    if path.is_symlink():raise OSError("Lien symbolique refusé : "+str(path))
    fd,tmp=tempfile.mkstemp(prefix=".pigfiledialog-",dir=path.parent)
    try:
        os.fchmod(fd,mode)
        with os.fdopen(fd,"wb") as stream:stream.write(data);stream.flush();os.fsync(stream.fileno())
        os.replace(tmp,path)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)

def load_preferences():
    result={"view":"grid","hidden":False,"sort":"name","descending":False,"favorites":[]}
    try:
        path=cfg()/"preferences.json"
        if path.stat().st_size>100_000:return result
        data=json.loads(path.read_text())
        if data.get("view") in VIEWS:result["view"]=data["view"]
        if data.get("sort") in SORTS:result["sort"]=data["sort"]
        for key in ("hidden","descending"):
            if type(data.get(key)) is bool:result[key]=data[key]
        if isinstance(data.get("favorites"),list):
            result["favorites"]=[s for s in data["favorites"][:100] if isinstance(s,str) and os.path.isabs(s) and "\x00" not in s]
    except (OSError,ValueError,TypeError,AttributeError):pass
    return result

def save_preferences(prefs):
    atomic(cfg()/"preferences.json",(json.dumps(prefs,ensure_ascii=True,indent=2)+"\n").encode())

def display(s):
    return str(s).encode("utf-8","replace").decode("utf-8")

def byte_path(value):
    if not value:return None
    try:
        if isinstance(value,str):return None
        raw=bytes(value)
        if raw.endswith(b"\0"):raw=raw[:-1]
        if not raw or b"\0" in raw:return None
        return Path(os.fsdecode(raw))
    except (ValueError,TypeError,OverflowError):return None

def byte_name(value):
    try:
        raw=bytes(value)
        if raw.endswith(b"\0"):raw=raw[:-1]
        name=os.fsdecode(raw)
        return name if good_name(name) else ""
    except (ValueError,TypeError,OverflowError):return ""

def good_name(name):
    return isinstance(name,str) and bool(name) and name not in (".","..") and "/" not in name and "\0" not in name

def as_uri(p):
    p=Path(p)
    if not p.is_absolute():raise ValueError("Chemin non absolu")
    # Path.as_uri preserves the exact filesystem bytes, including non-UTF8 names.
    return p.as_uri()

def initial_location(options,home=None):
    home=Path(home or Path.home())
    file=byte_path(options.get("current_file"))
    folder=byte_path(options.get("current_folder"))
    if file and file.is_absolute() and file.parent.is_dir():
        return file.parent,options.get("current_name") or file.name
    if folder and folder.is_absolute() and folder.is_dir():
        return folder, options.get("current_name","")
    return home,options.get("current_name","")

@dataclass
class Entry:
    path:Path
    directory:bool
    size:int
    mtime:float
    mime:str

    @property
    def name(self):return self.path.name

    @property
    def type_name(self):
        if self.directory:return "Dossier"
        group=self.mime.split("/",1)[0]
        if group in ("image","audio","video","text"):return {"image":"Image","audio":"Audio","video":"Vidéo","text":"Texte"}[group]
        if self.mime=="application/pdf":return "PDF"
        return self.path.suffix[1:].upper() or "Fichier"

def matches(entry,filter_spec):
    if entry.directory or not filter_spec:return True
    try:
        for kind,rule in filter_spec[1]:
            if kind==0 and fnmatch.fnmatchcase(entry.name,rule):return True
            if kind==1 and (entry.mime==rule or fnmatch.fnmatchcase(entry.mime,rule)):return True
        return not filter_spec[1]
    except (TypeError,ValueError,IndexError):return False

def scan(path,show_hidden=False,query="",filter_spec=None,only_dirs=False,sort="name",descending=False):
    found=[]
    query=query.casefold()
    with os.scandir(path) as iterator:
        for item in iterator:
            if (not show_hidden and item.name.startswith(".")) or (query and query not in item.name.casefold()):continue
            try:
                directory=item.is_dir()
                if only_dirs and not directory:continue
                if not directory and not item.is_file():continue
                st=item.stat()
                mime="inode/directory" if directory else mimetypes.guess_type(item.name,strict=False)[0] or "application/octet-stream"
                entry=Entry(Path(item.path),directory,st.st_size,st.st_mtime,mime)
                if matches(entry,filter_spec):found.append(entry)
            except OSError:continue
    def key(e):
        v={"name":e.name.casefold(),"date":e.mtime,"size":e.size,"type":e.type_name.casefold()}[sort]
        return v,e.name.casefold()
    found=sorted((e for e in found if e.directory),key=key,reverse=descending)+sorted((e for e in found if not e.directory),key=key,reverse=descending)
    return found[:LIMIT],len(found)

def check_open(paths,directory=False,multiple=False):
    if not paths or (len(paths)>1 and not multiple):raise ValueError("Choisis un seul élément." if not multiple else "Sélectionne un élément.")
    for p in paths:
        if not p.is_absolute() or not (p.is_dir() if directory else p.is_file()):
            raise ValueError("Cet élément n’est plus disponible.")
    return [as_uri(p) for p in paths]

def save_target(folder,name):
    if not good_name(name):raise ValueError("Saisis un nom de fichier, sans barre oblique.")
    if not folder.is_dir():raise ValueError("Le dossier n’existe plus.")
    p=folder/name
    if p.is_dir():raise ValueError("Un dossier porte déjà ce nom.")
    if os.path.lexists(p) and not p.is_file():raise ValueError("Cet emplacement n’est pas un fichier ordinaire.")
    return p

def save_multiple(folder,names):
    if not folder.is_dir():raise ValueError("Le dossier n’existe plus.")
    if not names or len(names)>10000:raise ValueError("Liste de fichiers invalide.")
    used=set()
    out=[]
    for name in names:
        if not good_name(name):raise ValueError("Nom de fichier non valide.")
        p=folder/name
        stem=Path(name).stem;suffix=Path(name).suffix;n=1
        while os.path.lexists(p) or p in used:
            p=folder/(stem+" ("+str(n)+")"+suffix);n+=1
        used.add(p);out.append(p)
    return out

def size_text(n):
    for unit in ("o","Ko","Mo","Go","To"):
        if n<1024 or unit=="To":
            return f"{n:.0f} {unit}" if unit=="o" else f"{n:.1f} {unit}".replace(".",",")
        n/=1024

def date_text(t):
    try:return datetime.datetime.fromtimestamp(t).strftime("%d/%m/%Y · %H:%M")
    except (ValueError,OverflowError,OSError):return "—"
