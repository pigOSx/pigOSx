"""Private, explicitly imported third-party PDF charts; no automatic upload."""
from pathlib import Path
from datetime import datetime
import os,json,uuid,tempfile,shutil
import oracle as o
SOURCES=("Astrodienst","Astro-Seek","Autre source")
def directory():
    p=Path(os.environ.get("XDG_DATA_HOME") or Path.home()/".local/share")/"pigOracle/documents"
    if p.is_symlink() or p.parent.is_symlink():raise ValueError("Dossier documentaire non sûr.")
    p.mkdir(parents=True,mode=0o700,exist_ok=True)
    return p
def records(root=None):
    root=Path(root or directory());return o.load_profiles(root/"index.json")
def add_pdf(source,provider,root=None):
    if provider not in SOURCES:raise ValueError("Source inconnue.")
    root=Path(root or directory());src=Path(source)
    if not src.is_file() or src.stat().st_size>50*1024*1024:raise ValueError("PDF absent ou supérieur à 50 Mo.")
    with src.open("rb") as f:
        if not f.read(5)==b"%PDF-":raise ValueError("Format PDF non reconnu.")
    key=uuid.uuid4().hex;target=root/(key+".pdf")
    fd,tmp=tempfile.mkstemp(dir=root,prefix=".import-",suffix=".pdf")
    try:
        with os.fdopen(fd,"wb") as w,src.open("rb") as r:shutil.copyfileobj(r,w)
        os.chmod(tmp,0o600);os.replace(tmp,target)
        all_docs=records(root);all_docs[key]={"name":src.name,"provider":provider,"date":datetime.now().isoformat(timespec="seconds")}
        try:o.save_profiles(all_docs,root/"index.json")
        except Exception:target.unlink(missing_ok=True);raise
    finally:
        if os.path.exists(tmp):os.unlink(tmp)
    return key
def get_pdf(key,root=None):
    root=Path(root or directory())
    if not isinstance(key,str) or len(key)!=32 or any(c not in "0123456789abcdef" for c in key) or key not in records(root):raise ValueError("Document inconnu.")
    p=root/(key+".pdf")
    if p.is_symlink() or not p.is_file():raise ValueError("Document inaccessible.")
    return p
def delete_pdf(key,root=None):
    root=Path(root or directory());p=get_pdf(key,root);all_docs=records(root);del all_docs[key]
    o.save_profiles(all_docs,root/"index.json");p.unlink()
