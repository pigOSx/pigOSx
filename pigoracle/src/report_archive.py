"""Explicit, profile-specific local copies. No upload or auto-archiving."""
import hashlib
import os
import re
import shutil
import stat
import tempfile
from pathlib import Path
KEY=re.compile(r"OR-[0-9]{8}-[A-F0-9]{8}\.pdf\Z")
def root(profile,base=None,create=False):
    if not isinstance(profile,str) or not profile.strip():raise ValueError("Ouvrez d’abord un profil enregistré.")
    base=Path(base or os.environ.get("XDG_DATA_HOME") or Path.home()/".local/share")
    dirs=(base/"pigOracle",base/"pigOracle"/"rapports",base/"pigOracle"/"rapports"/hashlib.sha256(profile.encode("utf-8")).hexdigest())
    for p in dirs:
        if p.is_symlink():raise ValueError("Dossier d’archives non sûr.")
        if create:p.mkdir(mode=0o700,parents=True,exist_ok=True)
        if p.exists():
            st=p.stat()
            if not stat.S_ISDIR(st.st_mode) or st.st_uid!=os.getuid() or st.st_mode&0o022:raise ValueError("Dossier d’archives non sûr.")
    return dirs[-1]
def list_reports(profile,base=None):
    p=root(profile,base)
    if not p.is_dir():return []
    return sorted((entry.name for entry in p.iterdir() if KEY.fullmatch(entry.name) and not entry.is_symlink() and entry.is_file()),reverse=True)
def get_report(profile,key,base=None):
    if not isinstance(key,str) or not KEY.fullmatch(key):raise ValueError("Référence de rapport invalide.")
    p=root(profile,base)/key
    if p.is_symlink() or not p.is_file():raise ValueError("Rapport introuvable.")
    return p
def archive(profile,ref,source,base=None):
    key=ref+".pdf"
    if not KEY.fullmatch(key):raise ValueError("Référence de rapport invalide.")
    src=Path(source)
    if src.is_symlink() or not src.is_file():raise ValueError("PDF indisponible.")
    with src.open("rb") as r:
        if r.read(5)!=b"%PDF-":raise ValueError("PDF invalide.")
    folder=root(profile,base,create=True);target=folder/key
    if target.exists() or target.is_symlink():raise ValueError("Ce rapport est déjà archivé.")
    fd,tmp=tempfile.mkstemp(dir=folder,prefix=".report-")
    try:
        with os.fdopen(fd,"wb") as w,src.open("rb") as r:shutil.copyfileobj(r,w)
        os.chmod(tmp,0o600)
        # link fails rather than overwriting a file of the same name.
        os.link(tmp,target)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)
    return target
def remove(profile,key,base=None):
    get_report(profile,key,base).unlink()
def remove_all(profile,base=None):
    for key in list_reports(profile,base):remove(profile,key,base)
