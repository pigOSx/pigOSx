"""Explicit reader route; never use the default PDF MIME handler or modify a document."""
import os
from pathlib import Path
import shutil
import subprocess
ENGINE_VERSION="0.23.2"

def reader_commands(path,which=shutil.which,data_home=None):
    target=Path(path).resolve(strict=True)
    if not target.is_file() or target.suffix.casefold()!=".pdf":
        raise ValueError("Le document PDF est introuvable.")
    with target.open("rb") as f:
        if f.read(5)!=b"%PDF-":
            raise ValueError("Le fichier n’est pas un PDF reconnu.")
    data=Path(data_home or os.environ.get("XDG_DATA_HOME") or Path.home()/".local/share")
    installed=data/"pigPDF"/"engine"/ENGINE_VERSION/"bin/pdfcraft"
    engine=which("pdfcraft")
    if not engine and installed.is_file() and os.access(installed,os.X_OK):
        engine=str(installed)
    commands=[]
    if engine:commands.append([engine,"--new-window","--language","fr","--mode","read",str(target)])
    for name in ("xreader","evince","atril","okular"):
        exe=which(name)
        if exe:commands.append([exe,str(target)])
    return commands

def open_pdf(path,popen=subprocess.Popen,which=shutil.which,data_home=None):
    for args in reader_commands(path,which,data_home):
        try:return popen(args,stdin=subprocess.DEVNULL,start_new_session=True)
        except OSError:continue
    raise OSError("Aucun lecteur PDF disponible. Installe pigPDF ou Xreader.")
