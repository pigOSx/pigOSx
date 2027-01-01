"""Private temporary report and immediate viewer launch."""
from pathlib import Path
import shutil
import subprocess
import tempfile
from report import create_pdf

def create_report(profile,chart,reading="",transits="",games="",kind=""):
    directory=Path(tempfile.mkdtemp(prefix="pigoracle-"))
    path=directory/"pigOracle-consultation.pdf"
    try:
        ref=create_pdf(path,profile,chart,reading,transits,games=games,kind=kind)
    except Exception:
        shutil.rmtree(directory,ignore_errors=True)
        raise
    return ref,path

def open_report(path):
    path=Path(path)
    if not path.is_file():raise ValueError("Rapport PDF introuvable.")
    for viewer in ("pigpdf","xreader","evince","atril","okular"):
        executable=shutil.which(viewer)
        if executable:
            try:return subprocess.Popen([executable,str(path)],start_new_session=True)
            except OSError:continue
    return subprocess.Popen(["xdg-open",str(path)],start_new_session=True)

def create_and_open(profile,chart,reading="",transits="",games="",kind=""):
    ref,path=create_report(profile,chart,reading,transits,games,kind)
    open_report(path)
    return ref,path

def create_member_card(profile):
    from member_card import create_card
    directory=Path(tempfile.mkdtemp(prefix="pigoracle-"))
    path=directory/"CRAACNPC-carte-de-membre.pdf"
    try:
        ref=create_card(path,profile)
    except Exception:
        shutil.rmtree(directory,ignore_errors=True)
        raise
    return ref,path
