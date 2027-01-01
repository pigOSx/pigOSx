"""Private temporary report, immediately opened in installed/default PDF viewer."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
from report import create_pdf

def create_and_open(profile,chart,reading="",transits="",games=""):
    # mkdtemp prevents other users reading private birth data. /tmp is cleaned
    # by the system; never delete while an asynchronous viewer may still read it.
    directory=Path(tempfile.mkdtemp(prefix="pigoracle-"))
    path=directory/"pigOracle-consultation.pdf"
    try:
        ref=create_pdf(path,profile,chart,reading,transits,games=games)
        viewer=shutil.which("pigpdf")
        subprocess.Popen([viewer or "xdg-open",str(path)],start_new_session=True)
    except Exception:
        shutil.rmtree(directory,ignore_errors=True)
        raise
    return ref,path
