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

ICON_MARKER = "# pigHub Central system icons v1"
ICON_BLOCK = """    # pigHub Central system icons v1
    # Keep explicit file icons and the user's Signature bank first.
    # Installed Debian packages provide their own artwork in system hicolor.
    for _pig_sys_root in (Path('/usr/share/icons/hicolor'), Path('/usr/local/share/icons/hicolor')):
        for _pig_sys_size in ('512x512', '256x256', '128x128', 'scalable', '96x96', '64x64', '48x48'):
            for _pig_sys_ext in ('.png', '.svg', '.webp'):
                yield _pig_sys_root / _pig_sys_size / 'apps' / (key + _pig_sys_ext)
"""

def patch_icons(source):
    tree=ast.parse(source)
    if ICON_MARKER in source:
        return source
    nodes=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=="icon_candidates"]
    if len(nodes)!=1:
        raise ValueError("Recherche des icônes de pigHub non reconnue")
    anchors=[n for n in nodes[0].body if isinstance(n,ast.Expr) and isinstance(n.value,ast.Yield) and ast.unparse(n.value.value)=="ASSETS / (key + '.png')"]
    if len(anchors)!=1:
        raise ValueError("Priorité des logos de pigHub non reconnue")
    lines=source.splitlines(keepends=True)
    index=anchors[0].lineno-1
    result="".join(lines[:index])+ICON_BLOCK+"".join(lines[index:])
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
    return "Bouton et recherche des logos des paquets système intégrés. Fermer puis rouvrir pigHub. Sauvegarde : " + str(backup)
