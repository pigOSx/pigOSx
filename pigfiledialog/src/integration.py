"""Reversible per-user portal selection. No system libraries are replaced."""
import configparser
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import core

KEY="org.freedesktop.impl.portal.FileChooser"
BLOCK="# BEGIN pigFileDialog\nexport GTK_USE_PORTAL=1\n# END pigFileDialog\n"
ENV="# pigFileDialog — géré par pigfiledialog --enable\nGTK_USE_PORTAL=1\n".encode()

def conf_home():return Path(os.environ.get("XDG_CONFIG_HOME",str(Path.home()/".config")))
def state_file():return core.cfg()/"integration.json"

def desktop_names():
    return [x.lower() for x in os.environ.get("XDG_CURRENT_DESKTOP","X-Cinnamon").split(":") if re.fullmatch(r"[a-zA-Z0-9_-]+",x)]

def config_dirs():
    return [conf_home(),*map(Path,os.environ.get("XDG_CONFIG_DIRS","/etc/xdg").split(":")),Path("/etc"),
            Path(os.environ.get("XDG_DATA_HOME",str(Path.home()/".local/share"))),
            *map(Path,os.environ.get("XDG_DATA_DIRS","/usr/local/share:/usr/share").split(":")),Path("/usr/share")]

def effective_conf():
    for d in config_dirs():
        for filename in [*(n+"-portals.conf" for n in desktop_names()),"portals.conf"]:
            p=d/"xdg-desktop-portal"/filename
            if p.is_file():return p
    return None

def target_conf():
    names=desktop_names()
    return conf_home()/"xdg-desktop-portal"/(((names[0]+"-") if names else "")+"portals.conf")

def update_config(original):
    parser=configparser.ConfigParser(interpolation=None,strict=True)
    parser.optionxform=str
    parser.read_string(original or "[preferred]\ndefault=gtk;*;\n")
    if not parser.has_section("preferred"):parser.add_section("preferred")
    if not parser.has_option("preferred","default"):parser.set("preferred","default","gtk;*;")
    previous=parser.get("preferred",KEY,fallback="gtk;")
    # Keep the pre-existing fallback choices for the FileChooser only.
    fallbacks=[x for x in previous.split(";") if x and x not in ("pigfiledialog","none")]
    if not fallbacks:fallbacks=["gtk"]
    parser.set("preferred",KEY,";".join(["pigfiledialog",*fallbacks])+";")
    from io import StringIO
    out=StringIO();parser.write(out,space_around_delimiters=False)
    return out.getvalue().encode()

def digest(data):return hashlib.sha256(data).hexdigest()

def snapshot(path,new):
    if path.is_symlink():raise OSError("Lien symbolique refusé : "+str(path))
    original=path.read_bytes() if path.exists() else None
    if original is not None and len(original)>1_000_000:raise OSError("Fichier de configuration trop volumineux.")
    return {"path":str(path),"original":None if original is None else original.hex(),"mode":(path.stat().st_mode&0o777) if original is not None else 0o600,"updated":digest(new)}

def enable():
    if state_file().exists():
        state=json.loads(state_file().read_text())
        if all(Path(x["path"]).is_file() and digest(Path(x["path"]).read_bytes())==x["updated"] for x in state):
            return "pigFileDialog est déjà activé pour cette session utilisateur."
        raise OSError("Configuration modifiée depuis activation. Consulte pigfiledialog --status avant d’intervenir.")
    if not Path("/usr/share/xdg-desktop-portal/portals/pigfiledialog.portal").is_file():
        raise OSError("Installe d’abord le paquet pigfiledialog.")
    found=effective_conf()
    target=target_conf()
    orig=found.read_text() if found else ""
    envfile=conf_home()/"environment.d/90-pigfiledialog.conf"
    profile=Path.home()/".profile"
    content=profile.read_text() if profile.exists() else ""
    if envfile.exists() and envfile.read_bytes()!=ENV:raise OSError("Un fichier d’environnement porte déjà ce nom.")
    if re.search(r"(?m)^[^#\n]*GTK_USE_PORTAL\s*=",content) and BLOCK not in content:
        raise OSError("Une règle GTK_USE_PORTAL existe déjà dans .profile ; aucune modification effectuée.")
    if BLOCK not in content:content=content.rstrip("\n")+"\n\n"+BLOCK
    writes=[(target,update_config(orig)),(envfile,ENV),(profile,content.encode())]
    states=[snapshot(p,b) for p,b in writes]
    core.atomic(state_file(),(json.dumps(states,indent=2)+"\n").encode())
    applied=[]
    try:
        for (p,b),state in zip(writes,states):
            core.atomic(p,b,state["mode"]);applied.append(state)
    except OSError:
        for s in reversed(applied):restore(s)
        state_file().unlink(missing_ok=True)
        raise
    return "Activé. Ferme et rouvre ta session Cinnamon pour appliquer les changements aux applications."

def restore(s):
    p=Path(s["path"])
    if p.is_symlink():raise OSError("Lien symbolique refusé : "+str(p))
    if s["original"] is None:p.unlink(missing_ok=True)
    else:core.atomic(p,bytes.fromhex(s["original"]),s["mode"])

def disable():
    if not state_file().exists():return "pigFileDialog n’est pas activé."
    states=json.loads(state_file().read_text())
    for s in states:
        p=Path(s["path"])
        if p.is_symlink() or not p.is_file() or digest(p.read_bytes())!=s["updated"]:
            raise OSError("Le fichier "+str(p)+" a été modifié. Restauration automatique suspendue pour préserver tes modifications.")
    for s in reversed(states):restore(s)
    state_file().unlink()
    return "Réglages antérieurs restaurés. Déconnecte-toi puis reconnecte-toi."

def status():
    found=effective_conf()
    return ("Activation sauvegardée : "+("oui" if state_file().exists() else "non")+
            "\nConfiguration effective : "+str(found or "aucune")+
            "\nGTK_USE_PORTAL : "+os.environ.get("GTK_USE_PORTAL","non défini")+
            "\nVersion : "+core.VERSION)
