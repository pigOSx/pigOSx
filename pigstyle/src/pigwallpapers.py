"""pigStyle 3.4 — fonds d’écran locaux et réglages Cinnamon."""
import json, os, tempfile
from pathlib import Path
from datetime import datetime
from gi.repository import Gio, GLib

HOME=Path.home()
ROOT=HOME/".local/share/pigOSx/wallpapers/pigStyle34"
PREF=HOME/".config/pigOSx/wallpapers.json"
BACKUP=HOME/".local/state/pigStyle30/reglages"
SCHEMA="org.cinnamon.desktop.background"
SLIDE=SCHEMA+".slideshow"
NAMES=("Glass","Midnight","Pearl","Fusion")
THEME_MAP={"Signature":"Glass","Glass":"Glass","Midnight":"Midnight","Pearl":"Pearl","Reveillon":"Fusion","Réveillon":"Fusion","Fusion":"Fusion"}

def settings(schema):
    src=Gio.SettingsSchemaSource.get_default()
    spec=src.lookup(schema,True) if src else None
    return Gio.Settings.new_full(spec,None,None) if spec else None

def has(s,key):
    return s is not None and s.props.settings_schema.has_key(key)

def load():
    if not PREF.exists():return {"mode":"auto"}
    d=json.loads(PREF.read_text())
    if not isinstance(d,dict) or d.get("mode") not in ("auto","off",*NAMES):
        raise ValueError("Préférences de fonds d’écran illisibles.")
    return d

def atomic(path,data):
    if path.is_symlink() or not path.resolve().is_relative_to(HOME.resolve()):
        raise RuntimeError("Chemin de préférences non sûr.")
    path.parent.mkdir(parents=True,exist_ok=True)
    fd,tmp=tempfile.mkstemp(dir=path.parent)
    try:
        with os.fdopen(fd,"wb") as file:file.write(data);file.flush();os.fsync(file.fileno())
        os.replace(tmp,path)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)

def wallpaper(mode,scheme="default",pref=None):
    pref=load() if pref is None else pref
    choice=pref["mode"]
    if choice=="off":return None
    if choice in NAMES:return ROOT/(choice+".jpg")
    if mode is None:return None
    # Préserve un thème saisonnier ou suivant les créations personnelles si elles existent.
    if mode not in THEME_MAP:
        if not isinstance(mode,str) or not mode or "/" in mode or "\\" in mode:return None
        custom=ROOT.parent/(mode+".jpg")
        if custom.is_file():return custom
    name=THEME_MAP.get(mode)
    if name is None:
        lower=mode.casefold()
        name="Pearl" if scheme=="prefer-light" or "noel" in lower else "Midnight" if scheme=="prefer-dark" or any(k in lower for k in ("dark","night","nuit")) else "Glass"
    return ROOT/(name+".jpg")

def dictionaries(value,uri):
    # GVariant aa{sv}: préserve connecteur, workspace et toute donnée inconnue.
    result=[]
    for i in range(value.n_children()):
        item=value.get_child_value(i)
        d={}
        for j in range(item.n_children()):
            entry=item.get_child_value(j)
            d[entry.get_child_value(0).get_string()]=entry.get_child_value(1).get_variant()
        d["picture-uri"]=GLib.Variant("s",uri)
        # Cinnamon récent peut enregistrer l’ajustement et la rotation par écran.
        for key in ("picture-options","picture-style"):
            if key in d and d[key].get_type_string()=="s":d[key]=GLib.Variant("s","zoom")
        # Ajout de picture-options s’il n’y a aucune valeur (même format que l’ancien schéma).
        if "picture-options" not in d and "picture-style" not in d:d["picture-options"]=GLib.Variant("s","zoom")
        for key in ("slideshow","slideshow-enabled"):
            if key in d and d[key].get_type_string()=="b":d[key]=GLib.Variant("b",False)
        result.append(d)
    return GLib.Variant("aa{sv}",result)

def plan(mode,scheme="default",pref=None):
    path=wallpaper(mode,scheme,pref)
    if path is None:return []
    if not path.is_file():raise RuntimeError("Image introuvable : "+str(path))
    uri=path.absolute().as_uri()
    bg=settings(SCHEMA)
    if bg is None:raise RuntimeError("Schéma d’arrière-plan Cinnamon introuvable.")
    changes=[]
    def add(s,schema,key,new):
        if not has(s,key):return
        old=s.get_value(key)
        if not isinstance(new,GLib.Variant):new=GLib.Variant(old.get_type_string(),new)
        if old.get_type_string()!=new.get_type_string():raise RuntimeError("Format non pris en charge : "+key)
        if not old.equal(new):
            if not s.is_writable(key):raise RuntimeError("Réglage verrouillé : "+key)
            changes.append((s,schema,key,old,new))
    has_uri=has(bg,"picture-uri")
    has_list=False
    if has(bg,"picture-uri-list"):
        value=bg.get_value("picture-uri-list")
        if value.get_type_string()=="aa{sv}" and value.n_children():
            add(bg,SCHEMA,"picture-uri-list",dictionaries(value,uri))
            has_list=True
        elif value.n_children():
            raise RuntimeError("Format multiécran Cinnamon non reconnu (aucun changement).")
    if not has_uri and not has_list:raise RuntimeError("Aucun réglage de fond Cinnamon compatible.")
    # Régler la rotation avant l’image, puis s’assurer qu’elle remplit l’écran.
    add(settings(SLIDE),SLIDE,"slideshow-enabled",False)
    add(bg,SCHEMA,"slideshow-enabled",False)
    if has_uri:
        add(bg,SCHEMA,"picture-uri",uri)
        if has(bg,"picture-options"):add(bg,SCHEMA,"picture-options","zoom")
    return changes

def apply(mode,scheme="default",pref=None):
    changes=plan(mode,scheme,pref)
    if not changes:return
    stamp=BACKUP/(datetime.now().strftime("%Y%m%d-%H%M%S-%f")+"-fonds.json")
    atomic(stamp,json.dumps([{"schema":schema,"key":key,"type":old.get_type_string(),"old":old.print_(True)} for _,schema,key,old,_ in changes],ensure_ascii=False,indent=2).encode())
    done=[]
    try:
        for s,schema,key,old,new in changes:
            if not s.set_value(key,new):raise RuntimeError("Réglage refusé : "+key)
            done.append((s,key,old))
        Gio.Settings.sync()
        for s,schema,key,old,new in changes:
            if not s.get_value(key).equal(new):raise RuntimeError("Réglage non confirmé : "+key)
    except BaseException:
        for s,key,old in reversed(done):s.set_value(key,old)
        Gio.Settings.sync()
        raise

def select(choice,mode,scheme):
    if choice not in ("auto","off",*NAMES):raise ValueError("Choix de fond inconnu.")
    prev=PREF.read_bytes() if PREF.exists() else None
    pref={"mode":choice}
    atomic(PREF,(json.dumps(pref,indent=2)+"\n").encode())
    try:apply(mode,scheme,pref)
    except BaseException:
        if prev is None:PREF.unlink(missing_ok=True)
        else:atomic(PREF,prev)
        raise
    return choice
