"""Add one reversible button to supported legacy pigHub sources."""
import ast
import datetime
import os
from pathlib import Path
import stat
import tempfile

MARKER = "# pigHub Central integration v1"
BUTTON = """        # pigHub Central integration v1
        import subprocess as _pig_central_subprocess
        _pig_central_button = Gtk.Button(label="Versions et mises à jour")
        _pig_central_button.connect("clicked", lambda *_: _pig_central_subprocess.Popen(["/usr/bin/pighub-central"]))
        controls.pack_start(_pig_central_button, False, False, 0)
"""
def patch_source(source):
    tree = ast.parse(source)
    if MARKER in source:
        return source
    hubs = [n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == "Hub"]
    if len(hubs) != 1:
        raise ValueError("Structure de pigHub non reconnue")
    init = [n for n in hubs[0].body if isinstance(n, ast.FunctionDef) and n.name == "__init__"]
    if len(init) != 1:
        raise ValueError("Initialisation de pigHub non reconnue")
    anchors = [n for n in init[0].body if isinstance(n, ast.Expr) and isinstance(n.value, ast.Call) and isinstance(n.value.func, ast.Attribute) and ast.unparse(n.value.func) == "controls.pack_start" and n.value.args and ast.unparse(n.value.args[0]) == "self.hidden_count"]
    if len(anchors) != 1:
        raise ValueError("Barre de commandes non reconnue")
    lines = source.splitlines(keepends=True)
    anchor = anchors[0].end_lineno
    result = "".join(lines[:anchor]) + BUTTON + "".join(lines[anchor:])
    compile(result,"pighub.py","exec")
    return result

ICON_MARKER = "# pigHub Icones dynamiques 2.0"
ICON_FUNCTION = 'def icon_candidates(r):\n    # pigHub Icones dynamiques 2.0 : logo déclaré par l\'application avant la banque de secours.\n    # Aucune liste figée : les applications nouvelles (pigMétéo, pigAnticons...) sont incluses.\n    from pathlib import Path\n    import os, re, unicodedata\n    app=r.get("app")\n    icon=None\n    try:\n        if app: icon=app.get_icon()\n    except Exception: pass\n    def code(value):\n        s="".join(c for c in unicodedata.normalize("NFKD",str(value or "").casefold()) if not unicodedata.combining(c))\n        s=s.removeprefix("desktop:").removesuffix(".desktop")\n        for prefix in ("org.pigosx.","org.caussens.","fr.caussens.","pigapp-","pigosx-"):\n            if s.startswith(prefix): s=s[len(prefix):]\n        return s if re.fullmatch(r"pig[a-z0-9]+",s) else ""\n    raw=r.get("key","")\n    keys=[raw,r.get("name","")]\n    if app:\n        for method in ("get_name","get_id"):\n            try: keys.append(getattr(app,method)())\n            except Exception: pass\n    key=next((k for k in (code(v) for v in keys) if k),"")\n    if str(raw).startswith("custom:") and not code(r.get("name","")): key=""\n    root=Path(ASSETS).parent\n    data=Path(DATA)\n    home=Path(HOME)\n    def legacy(p):\n        try:\n            resolved=str(Path(p).resolve()).casefold()\n            return ("pighub/app/signature" in resolved or "pighub/app/assets" in resolved\n                    or "pigosx-integral-11/" in resolved)\n        except Exception: return False\n    def path_of(gicon):\n        try:\n            if isinstance(gicon,Gio.FileIcon):\n                p=gicon.get_file().get_path()\n                return Path(p) if p else None\n            if gicon:\n                t=Gtk.IconTheme.get_default()\n                info=t.lookup_by_gicon(gicon,96,0) if t else None\n                filename=info.get_filename() if info else None\n                return Path(filename) if filename else None\n        except Exception: pass\n        return None\n    def theme_file(name):\n        try:\n            t=Gtk.IconTheme.get_default()\n            info=t.lookup_icon(name,96,0) if t else None\n            p=info.get_filename() if info else None\n            return Path(p) if p else None\n        except Exception: return None\n    declared=path_of(icon)\n    # Le paquet pigAnticons possède son logo officiel, même si un ancien lanceur local subsiste.\n    if key=="piganticons":\n        yield Path("/usr/share/pixmaps/piganticons.png")\n        yield Path("/usr/lib/piganticons/piganticons.png")\n    # Le logo du raccourci réellement associé est notre source principale.\n    if declared and not legacy(declared):\n        if not key or isinstance(icon,Gio.FileIcon):\n            yield declared\n        else:\n            try: names=list(icon.get_names())\n            except Exception: names=[]\n            if any(code(n)==key or key in str(n).casefold() for n in names):\n                yield declared\n    if not key:\n        if declared: yield declared\n        return\n    # Application installée : ressources propres, dans XDG et dans les paquets système.\n    # Les dossiers portant un nom pig sont identifiés sans imposer de casse.\n    folders=[]\n    for parent in (data,data/"pigOSx",Path("/usr/lib"),Path("/usr/share")):\n        try:\n            folders.extend(p for p in parent.iterdir() if p.name.casefold()==key and p.is_dir())\n        except OSError: pass\n    for folder in dict.fromkeys(folders):\n        for sub in (folder,folder/"app",folder/"assets",folder/"app/assets",folder/"icons",folder/"resources"):\n            for name in (key,key+"-logo",key+"-icon"):\n                for ext in (".png",".svg",".webp"):\n                    yield sub/(name+ext)\n    # Les icônes du thème actif sont résolues par GTK, comme dans le menu Cinnamon.\n    for name in (key,"pigapp-"+key):\n        p=theme_file(name)\n        if p and not legacy(p): yield p\n    for icons in (data/"icons/hicolor",home/".icons/hicolor",Path("/usr/local/share/icons/hicolor"),Path("/usr/share/icons/hicolor")):\n        for size in ("512x512","256x256","128x128","scalable","64x64","48x48","32x32"):\n            for ext in (".png",".svg",".webp"):\n                yield icons/size/"apps"/(key+ext)\n    for ext in (".png",".svg",".webp"): yield Path("/usr/share/pixmaps")/(key+ext)\n    # Anciennes banques : seulement si aucune icône d\'application n\'est disponible.\n    if declared: yield declared\n    yield ASSETS/(key+".png")\n    for directory in (root/"signature04",root/"assets"):\n        for ext in (".png",".svg",".webp"):\n            yield directory/(key+ext)\n    for base in (home/".icons",data/"icons"):\n        for theme,folder in (("pigOSx-Integral-11","scalable/applications"),("pigOSx-Signature","scalable/apps")):\n            for name in (key,"pigapp-"+key):\n                for ext in (".svg",".png"): yield base/theme/folder/(name+ext)\n'

def patch_icons(source):
    tree=ast.parse(source)
    nodes=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=="icon_candidates"]
    if len(nodes)!=1 or len(nodes[0].args.args)!=1 or nodes[0].args.args[0].arg!="r":
        raise ValueError("Recherche des icônes de pigHub non reconnue")
    node=nodes[0]
    lines=source.splitlines(keepends=True)
    lines[node.lineno-1:node.end_lineno]=[ICON_FUNCTION]
    result="".join(lines)
    compile(result,"pighub.py","exec")
    return result

def integrate(path=None):
    path = Path(path or Path.home()/".local/share/pigHub/app/pighub.py")
    if not path.is_file() or path.is_symlink() or path.resolve() != path.absolute():
        raise ValueError("Fichier local absent ou lien symbolique")
    info = path.stat()
    if info.st_uid != os.getuid() or not stat.S_ISREG(info.st_mode):
        raise ValueError("Fichier non détenu par l'utilisateur")
    original = path.read_bytes()
    source = original.decode("utf-8")
    new = patch_icons(patch_source(source))
    if new == source:
        return "Déjà intégré."
    backup = path.with_name(path.name + ".avant-central-" + datetime.datetime.now().strftime("%Y%m%d-%H%M%S-%f"))
    with backup.open("xb") as out:
        out.write(original)
    os.chmod(backup, stat.S_IMODE(info.st_mode))
    fd, tmp = tempfile.mkstemp(dir=path.parent)
    try:
        with os.fdopen(fd,"w",encoding="utf-8") as out:
            out.write(new)
        os.chmod(tmp,stat.S_IMODE(info.st_mode))
        if path.read_bytes() != original:
            raise ValueError("pigHub a été modifié pendant l'intégration")
        os.replace(tmp,path)
    finally:
        if os.path.exists(tmp): os.unlink(tmp)
    return "Bouton et icônes actuelles des applications intégrés. Fermer puis rouvrir pigHub. Sauvegarde : " + str(backup)
