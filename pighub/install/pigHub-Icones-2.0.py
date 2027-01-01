#!/usr/bin/python3
"""pigHub – actualisation dynamique des logos, sans sudo ; sauvegarde réversible."""
import argparse
import ast
import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import tempfile

MARK="pigHub Icones dynamiques 2.0"
FUNCTION = 'def icon_candidates(r):\n    # pigHub Icones dynamiques 2.0 : logo déclaré par l\'application avant la banque de secours.\n    # Aucune liste figée : les applications nouvelles (pigMétéo, pigAnticons...) sont incluses.\n    from pathlib import Path\n    import os, re, unicodedata\n    app=r.get("app")\n    icon=None\n    try:\n        if app: icon=app.get_icon()\n    except Exception: pass\n    def code(value):\n        s="".join(c for c in unicodedata.normalize("NFKD",str(value or "").casefold()) if not unicodedata.combining(c))\n        s=s.removeprefix("desktop:").removesuffix(".desktop")\n        for prefix in ("org.pigosx.","org.caussens.","fr.caussens.","pigapp-","pigosx-"):\n            if s.startswith(prefix): s=s[len(prefix):]\n        return s if re.fullmatch(r"pig[a-z0-9]+",s) else ""\n    raw=r.get("key","")\n    keys=[raw,r.get("name","")]\n    if app:\n        for method in ("get_name","get_id"):\n            try: keys.append(getattr(app,method)())\n            except Exception: pass\n    key=next((k for k in (code(v) for v in keys) if k),"")\n    if str(raw).startswith("custom:") and not code(r.get("name","")): key=""\n    root=Path(ASSETS).parent\n    data=Path(DATA)\n    home=Path(HOME)\n    def legacy(p):\n        try:\n            resolved=str(Path(p).resolve()).casefold()\n            return ("pighub/app/signature" in resolved or "pighub/app/assets" in resolved\n                    or "pigosx-integral-11/" in resolved)\n        except Exception: return False\n    def path_of(gicon):\n        try:\n            if isinstance(gicon,Gio.FileIcon):\n                p=gicon.get_file().get_path()\n                return Path(p) if p else None\n            if gicon:\n                t=Gtk.IconTheme.get_default()\n                info=t.lookup_by_gicon(gicon,96,0) if t else None\n                filename=info.get_filename() if info else None\n                return Path(filename) if filename else None\n        except Exception: pass\n        return None\n    def theme_file(name):\n        try:\n            t=Gtk.IconTheme.get_default()\n            info=t.lookup_icon(name,96,0) if t else None\n            p=info.get_filename() if info else None\n            return Path(p) if p else None\n        except Exception: return None\n    declared=path_of(icon)\n    # Le paquet pigAnticons possède son logo officiel, même si un ancien lanceur local subsiste.\n    if key=="piganticons":\n        yield Path("/usr/share/pixmaps/piganticons.png")\n        yield Path("/usr/lib/piganticons/piganticons.png")\n    # Le logo du raccourci réellement associé est notre source principale.\n    if declared and not legacy(declared):\n        if not key or isinstance(icon,Gio.FileIcon):\n            yield declared\n        else:\n            try: names=list(icon.get_names())\n            except Exception: names=[]\n            if any(code(n)==key or key in str(n).casefold() for n in names):\n                yield declared\n    if not key:\n        if declared: yield declared\n        return\n    # Application installée : ressources propres, dans XDG et dans les paquets système.\n    # Les dossiers portant un nom pig sont identifiés sans imposer de casse.\n    folders=[]\n    for parent in (data,data/"pigOSx",Path("/usr/lib"),Path("/usr/share")):\n        try:\n            folders.extend(p for p in parent.iterdir() if p.name.casefold()==key and p.is_dir())\n        except OSError: pass\n    for folder in dict.fromkeys(folders):\n        for sub in (folder,folder/"app",folder/"assets",folder/"app/assets",folder/"icons",folder/"resources"):\n            for name in (key,key+"-logo",key+"-icon"):\n                for ext in (".png",".svg",".webp"):\n                    yield sub/(name+ext)\n    # Les icônes du thème actif sont résolues par GTK, comme dans le menu Cinnamon.\n    for name in (key,"pigapp-"+key):\n        p=theme_file(name)\n        if p and not legacy(p): yield p\n    for icons in (data/"icons/hicolor",home/".icons/hicolor",Path("/usr/local/share/icons/hicolor"),Path("/usr/share/icons/hicolor")):\n        for size in ("512x512","256x256","128x128","scalable","64x64","48x48","32x32"):\n            for ext in (".png",".svg",".webp"):\n                yield icons/size/"apps"/(key+ext)\n    for ext in (".png",".svg",".webp"): yield Path("/usr/share/pixmaps")/(key+ext)\n    # Anciennes banques : seulement si aucune icône d\'application n\'est disponible.\n    if declared: yield declared\n    yield ASSETS/(key+".png")\n    for directory in (root/"signature04",root/"assets"):\n        for ext in (".png",".svg",".webp"):\n            yield directory/(key+ext)\n    for base in (home/".icons",data/"icons"):\n        for theme,folder in (("pigOSx-Integral-11","scalable/applications"),("pigOSx-Signature","scalable/apps")):\n            for name in (key,"pigapp-"+key):\n                for ext in (".svg",".png"): yield base/theme/folder/(name+ext)\n'

HOME=Path.home().resolve()
DATA=Path(os.environ.get("XDG_DATA_HOME") or HOME/".local/share").absolute()
STATE=Path(os.environ.get("XDG_STATE_HOME") or HOME/".local/state").absolute()/"pigHub-Icones-2.0"
HUB=DATA/"pigHub/app/pighub.py"
ANTI=Path("/usr/share/pixmaps/piganticons.png")

def safe(p):
    p=Path(p)
    return p.is_absolute() and p.resolve()==p and p.is_relative_to(HOME) and (not p.exists() or(p.is_file() and p.stat().st_uid==os.getuid()))

def atom(p,contents,mode):
    if not safe(p): raise RuntimeError("Chemin non modifiable : "+str(p))
    p.parent.mkdir(parents=True,exist_ok=True)
    fd,tmp=tempfile.mkstemp(prefix=".pig-icones-",dir=p.parent)
    try:
        with os.fdopen(fd,"wb") as w: w.write(contents)
        os.chmod(tmp,mode)
        os.replace(tmp,p)
    finally:
        Path(tmp).unlink(missing_ok=True)

def stopped():
    for proc in Path("/proc").iterdir():
        if not proc.name.isdigit():continue
        try:
            if proc.stat().st_uid!=os.getuid():continue
            args=(proc/"cmdline").read_bytes().split(b"\0")
        except OSError:continue
        if os.fsencode(HUB) in args:
            raise RuntimeError("Fermez pigHub, puis relancez la commande.")

def header_path(source, hub):
    tree=ast.parse(source)
    def evaluate(n):
        if isinstance(n,ast.Constant) and isinstance(n.value,str):return Path(n.value)
        if isinstance(n,ast.Name) and n.id=="ASSETS":return hub.parent/"assets"
        if isinstance(n,ast.BinOp) and isinstance(n.op,ast.Div):return evaluate(n.left)/str(evaluate(n.right))
        if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id in ("str","Path") and len(n.args)==1:return evaluate(n.args[0])
        raise ValueError("Expression inconnue")
    for n in ast.walk(tree):
        if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=="logo" for t in n.targets):
            for call in ast.walk(n.value):
                if isinstance(call,ast.Call) and isinstance(call.func,ast.Attribute) and call.func.attr=="new_from_file_at_scale" and call.args:
                    try:
                        p=evaluate(call.args[0])
                        if p.is_absolute() and p.is_file() and p.suffix.lower() in (".png",".svg",".webp"):
                            return p
                    except (ValueError,OSError):pass
    return None

def patch_hub(source,hub):
    tree=ast.parse(source)
    matches=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=="icon_candidates"]
    if len(matches)!=1 or len(matches[0].args.args)!=1 or matches[0].args.args[0].arg!="r":
        raise RuntimeError("Version de pigHub non reconnue ; aucune modification.")
    fun=matches[0]
    lines=source.splitlines(keepends=True)
    lines[fun.lineno-1:fun.end_lineno]=[FUNCTION]
    result="".join(lines)
    header=header_path(result,hub)
    if header:
        tree=ast.parse(result)
        calls=[]
        for cls in tree.body:
            if isinstance(cls,ast.ClassDef) and cls.name=="Hub":
                for n in ast.walk(cls):
                    if (isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and n.func.attr=="set_icon_from_file"
                        and isinstance(n.func.value,ast.Name) and n.func.value.id=="self" and len(n.args)==1):
                        calls.append(n.args[0])
        if len(calls)==1:
            raw=result.encode("utf-8")
            b=raw.splitlines(keepends=True)
            a=calls[0]
            lo=sum(len(x) for x in b[:a.lineno-1])+a.col_offset
            hi=sum(len(x) for x in b[:a.end_lineno-1])+a.end_col_offset
            result=(raw[:lo]+repr(str(header)).encode()+raw[hi:]).decode()
    compile(result,str(hub),"exec")
    return result,header

def desktop_patch(raw,icon):
    text=raw.decode("utf-8")
    match=re.search(r"(?m)^\[Desktop Entry\][ \t]*\r?$",text)
    if not match:return raw
    end=re.search(r"(?m)^\[",text[match.end():])
    stop=match.end()+end.start() if end else len(text)
    section=text[match.end():stop]
    if not re.search(r"(?mi)^Name\s*=\s*pig(?:hub|anticons)\s*\r?$",section):
        return raw
    line="Icon="+str(icon).replace("\\","\\\\")
    if re.search(r"(?m)^Icon=[^\r\n]*",section):
        section=re.sub(r"(?m)^Icon=[^\r\n]*",lambda _:line,section,count=1)
    else:
        section="\n"+line+section
    if icon==ANTI:
        section=re.sub(r"(?m)^X-PigOSx-Version=1\.2\.0\s*$","X-PigOSx-Version=1.2.1",section)
    return (text[:match.end()]+section+text[stop:]).encode()

def plan():
    if not safe(HUB) or not HUB.is_file():
        raise RuntimeError("pigHub local introuvable ; aucune modification du programme.")
    source=HUB.read_text(encoding="utf-8")
    new,header=patch_hub(source,HUB)
    changes={HUB:new.encode()}
    folders=[DATA/"applications"]
    try:
        desktop=Path(subprocess.check_output(["xdg-user-dir","DESKTOP"],text=True,timeout=4).strip())
        if desktop!=HOME and desktop.resolve().is_relative_to(HOME):folders.append(desktop)
    except (OSError,ValueError,subprocess.SubprocessError):pass
    for folder in folders:
        for filename,icon in (("pighub.desktop",header),("piganticons.desktop",ANTI if ANTI.is_file() else None)):
            p=folder/filename
            if icon and safe(p) and p.is_file():
                changes[p]=desktop_patch(p.read_bytes(),icon)
    return {p:b for p,b in changes.items() if p.read_bytes()!=b}

def digest(b):return hashlib.sha256(b).hexdigest()

def install():
    stopped()
    changes=plan()
    if not changes:
        print("pigHub : les icônes dynamiques sont déjà activées.")
        return
    if STATE.resolve()!=STATE or not STATE.is_relative_to(HOME):
        raise RuntimeError("Dossier de sauvegarde non sûr.")
    STATE.mkdir(parents=True,exist_ok=True,mode=0o700)
    backup=Path(tempfile.mkdtemp(prefix="avant-",dir=STATE));backup.chmod(0o700)
    journal=[]
    for i,(p,b) in enumerate(changes.items()):
        before=p.read_bytes()
        file=backup/f"{i}.original"
        file.write_bytes(before);file.chmod(0o600)
        journal.append({"path":str(p),"backup":file.name,"mode":stat.S_IMODE(p.stat().st_mode),"before":digest(before),"after":digest(b)})
    (backup/"journal.json").write_text(json.dumps(journal,ensure_ascii=False,indent=2))
    (backup/"journal.json").chmod(0o600)
    done=[]
    try:
        for row in journal:
            p=Path(row["path"])
            if digest(p.read_bytes())!=row["before"]:
                raise RuntimeError("Fichier modifié pendant la sauvegarde : "+str(p))
            atom(p,changes[p],row["mode"]);done.append(row)
    except Exception:
        for row in reversed(done):
            atom(Path(row["path"]),(backup/row["backup"]).read_bytes(),row["mode"])
        raise
    print("pigHub : icônes des applications installées prioritaires.")
    print("Sauvegarde :",backup)
    print("Relancez pigHub puis Actualiser. Favoris, configuration, thème et autres logiciels conservés.")

def rollback():
    stopped()
    if not STATE.exists():raise RuntimeError("Aucune sauvegarde disponible.")
    backups=sorted(STATE.glob("avant-*"),key=lambda p:p.stat().st_mtime,reverse=True)
    if not backups:raise RuntimeError("Aucune sauvegarde disponible.")
    backup=backups[0]
    rows=json.loads((backup/"journal.json").read_text())
    for row in rows:
        p=Path(row["path"]);copy=backup/row["backup"]
        if not safe(p) or not copy.is_file() or copy.resolve().parent!=backup or digest(p.read_bytes())!=row["after"] or digest(copy.read_bytes())!=row["before"]:
            raise RuntimeError("Fichier modifié depuis la correction ; retour refusé pour préserver les changements.")
    for row in rows:atom(Path(row["path"]),(backup/row["backup"]).read_bytes(),row["mode"])
    print("Retour aux fichiers précédents effectué. Relancez pigHub.")

if __name__=="__main__":
    if os.geteuid()==0:
        sys.exit("Lancez ce correctif en tant qu’utilisateur, pas avec sudo.")
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--retour",action="store_true",help="Restaurer la sauvegarde précédente")
    parser.add_argument("--diagnostic",action="store_true",help="Vérifier sans modifier")
    args=parser.parse_args()
    try:
        if args.retour:rollback()
        elif args.diagnostic:
            for p in plan():print("À actualiser :",p)
            print("Diagnostic terminé, aucun fichier modifié.")
        else:install()
    except Exception as exc:
        sys.exit("pigHub Icônes : "+str(exc))
