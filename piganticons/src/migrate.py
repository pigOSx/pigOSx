#!/usr/bin/python3
"""Migration de l'ancienne application humoristique pigAntivirus, sans privilèges."""
import ast
import datetime
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import tempfile

OLD_ID="pigantivirus.desktop"
NEW_ID="piganticons.desktop"

def safe_regular(path,home):
    try:
        if path.is_symlink() or not path.is_file() or not path.resolve().is_relative_to(home.resolve()):
            return False
        return path.stat().st_uid==os.getuid()
    except OSError:
        return False

def atomic(path,data,mode=0o600):
    path.parent.mkdir(parents=True,exist_ok=True)
    fd,tmp=tempfile.mkstemp(prefix=".piganticons-",dir=path.parent)
    try:
        with os.fdopen(fd,"wb") as file:file.write(data)
        os.chmod(tmp,mode);os.replace(tmp,path)
    finally:
        Path(tmp).unlink(missing_ok=True)

def replace_ids(items):
    if not isinstance(items,list):return items
    mapping={"pigantivirus":"piganticons",OLD_ID:NEW_ID,"desktop:"+OLD_ID:"desktop:"+NEW_ID}
    out=[]
    for item in items:
        new=mapping.get(item.casefold(),item) if isinstance(item,str) else item
        if new not in out:out.append(new)
    return out

def backup_target(source,home,backup):
    if not safe_regular(source,home):
        return None
    target=backup/source.relative_to(home)
    if not target.exists():
        target.parent.mkdir(parents=True,exist_ok=True)
        shutil.copy2(source,target)
    return target

def migrate(home=None,data=None,config=None,state=None,desktop=None,settings=True):
    home=Path(home or Path.home()).resolve()
    data=Path(data or os.environ.get("XDG_DATA_HOME",home/".local/share"))
    config=Path(config or os.environ.get("XDG_CONFIG_HOME",home/".config"))
    state=Path(state or os.environ.get("XDG_STATE_HOME",home/".local/state"))
    for p in (data,config,state):
        if not p.is_absolute() or not p.resolve().is_relative_to(home):
            raise ValueError("Dossier utilisateur hors du domicile ; migration ignorée.")
    if desktop is None:
        try:desktop=Path(subprocess.check_output(["xdg-user-dir","DESKTOP"],text=True,timeout=4).strip())
        except (OSError,subprocess.SubprocessError):desktop=home/"Bureau"
    else:desktop=Path(desktop)
    old_cfg=config/"pigAntivirus"/"fictional-history.json"
    new_cfg=config/"pigAnticons"/"fictional-history.json"
    old_bin=home/".local/bin/pigantivirus"
    old_menu=data/"applications"/OLD_ID
    new_desktop=desktop/NEW_ID
    old_desktop=desktop/OLD_ID
    old_app=data/"pigAntivirus/app/pigantivirus.py"
    if not any(safe_regular(p,home) for p in (old_bin,old_menu,old_desktop,old_cfg,old_app)):
        return []
    backup=state/"piganticons/migration"/datetime.datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    if backup.exists():raise RuntimeError("Sauvegarde déjà présente")
    changed=[]
    # Historique : copier uniquement s'il n'existe pas déjà sous le nouveau nom.
    if safe_regular(old_cfg,home) and not new_cfg.exists() and not new_cfg.is_symlink():
        if old_cfg.stat().st_size<=1024000 and new_cfg.parent.resolve().is_relative_to(home):
            raw=old_cfg.read_bytes()
            try:
                payload=json.loads(raw)
                if isinstance(payload,dict):
                    backup_target(old_cfg,home,backup)
                    atomic(new_cfg,raw);changed.append("Historique transféré")
            except (ValueError,TypeError):
                pass
    # Anciennes entrées utilisateur : sauvegarder avant retrait, sans toucher à pigProtect.
    for p in (old_menu,old_desktop,old_bin):
        if not safe_regular(p,home):continue
        if p.stat().st_size>100_000:continue
        raw=p.read_text(errors="replace")
        if "pigantivirus" not in raw.casefold():continue
        backup_target(p,home,backup)
        if p==old_desktop and desktop!=home and desktop.resolve().is_relative_to(home) and not new_desktop.exists() and not new_desktop.is_symlink():
            entry=Path("/usr/share/applications/piganticons.desktop")
            if entry.is_file():atomic(new_desktop,entry.read_bytes(),0o755)
        p.unlink();changed.append("Ancienne entrée retirée : "+p.name)
    # pigHub : préserver précisément favoris, historique et masquage de l'application.
    hub=config/"pigHub/preferences.json"
    if safe_regular(hub,home) and hub.stat().st_size<=1_000_000:
        try:
            raw=json.loads(hub.read_text())
            if isinstance(raw,dict):
                new=dict(raw)
                for key in ("favorites","recent","hidden"):
                    if key in raw:new[key]=replace_ids(raw[key])
                if raw!=new:
                    backup_target(hub,home,backup)
                    atomic(hub,json.dumps(new,ensure_ascii=False,indent=2).encode(),hub.stat().st_mode & 0o777)
                    changed.append("Favoris pigHub transférés")
        except (ValueError,TypeError,OSError):pass
    if settings:
        try:
            schema="org.cinnamon";key="favorite-apps"
            raw=subprocess.check_output(["gsettings","get",schema,key],text=True,timeout=5).strip()
            old=ast.literal_eval(raw.removeprefix("@as ").strip())
            new=replace_ids(old)
            if new!=old:
                backup.mkdir(parents=True,exist_ok=True)
                atomic(backup/"cinnamon-favorite-apps.txt",raw.encode())
                subprocess.run(["gsettings","set",schema,key,repr(new)],check=True,timeout=5)
                changed.append("Favoris Cinnamon transférés")
        except (OSError,ValueError,SyntaxError,subprocess.SubprocessError):pass
    # Les anciens fichiers d'application et réglages sources sont conservés.
    return changed

def main():
    if os.geteuid()==0:
        raise SystemExit("Ne pas lancer la migration en tant que root.")
    try:
        for msg in migrate():print(msg)
    except Exception as exc:
        print("Migration pigAnticons à vérifier :",exc)
        return 1
    return 0

if __name__=="__main__":
    raise SystemExit(main())
