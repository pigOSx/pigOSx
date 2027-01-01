"""Repair this application's logo in known user-local shortcuts and the old pigHub."""
import ast
import datetime
import os
from pathlib import Path
import re
import shlex
import stat
import subprocess
import tempfile

ICON=Path("/usr/share/icons/hicolor/256x256/apps/pigprofil.png")
IDS={"pigprofil.desktop","pigapp-pigprofil.desktop","org.pigosx.pigprofil.desktop","org.caussens.pigprofil.desktop","fr.caussens.pigprofil.desktop","pigprofil-first-run.desktop"}

def checked(path,home):
    p=Path(path).absolute()
    if not p.is_relative_to(home) or p.resolve()!=p or p.is_symlink():
        raise ValueError("Chemin non modifié : "+str(p))
    if p.exists() and (not p.is_file() or p.stat().st_uid!=os.getuid()):
        raise ValueError("Fichier non modifié : "+str(p))
    return p

def atomic(path,content,home):
    p=checked(path,home)
    original=p.read_bytes() if p.exists() else None
    if original==content:return False
    mode=stat.S_IMODE(p.stat().st_mode) if original is not None else 0o644
    p.parent.mkdir(parents=True,exist_ok=True)
    checked(p,home)
    if original is not None:
        stamp=datetime.datetime.now().strftime("%Y%m%d-%H%M%S-%f")
        backup=checked(p.with_name(p.name+".avant-logo-"+stamp),home)
        with backup.open("xb") as f:f.write(original)
        os.chmod(backup,mode)
    fd,tmp=tempfile.mkstemp(dir=p.parent)
    try:
        with os.fdopen(fd,"wb") as f:f.write(content)
        os.chmod(tmp,mode)
        if p.exists() and p.read_bytes()!=original:
            raise ValueError("Modification simultanée : "+str(p))
        os.replace(tmp,p)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)
    return True

def desktop_rewrite(path,icon):
    text=path.read_text(encoding="utf-8")
    main=re.search(r"(?m)^\[Desktop Entry\][ \t]*\r?\n",text)
    if not main:return None
    tail=re.search(r"(?m)^\[",text[main.end():])
    end=main.end()+tail.start() if tail else len(text)
    section=text[main.end():end]
    name=re.search(r"(?m)^Name=(.*)$",section)
    exec_line=re.search(r"(?m)^Exec=(.*)$",section)
    command=None
    if exec_line:
        try:
            args=shlex.split(exec_line.group(1))
            if args:command=Path(args[0]).name.casefold()
        except ValueError:pass
    if path.name.casefold() not in IDS and not (name and name.group(1).strip().casefold()=="pigprofil" and command=="pigprofil"):
        return None
    value="Icon="+str(icon)
    if re.search(r"(?m)^Icon=.*$",section):
        changed=re.sub(r"(?m)^Icon=.*$",lambda _:value,section,count=1)
    else:changed=value+"\n"+section
    return (text[:main.end()]+changed+text[end:]).encode("utf-8")

def desktop_roots(home,data,desktop_dir=None):
    roots=[data/"applications",home/".local/share/applications",home/".config/autostart",home/"Bureau",home/"Desktop"]
    if desktop_dir is None:
        try:
            result=subprocess.run(["xdg-user-dir","DESKTOP"],capture_output=True,text=True,timeout=2,check=True)
            folder=Path(result.stdout.strip())
            if folder.is_absolute() and folder!=home:roots.append(folder)
        except (OSError,ValueError,subprocess.SubprocessError):pass
    else:roots.append(Path(desktop_dir))
    return list(dict.fromkeys(roots))

def hub_rewrite(path,icon):
    """Prioritize the official PNG for pigProfil only; leave all other keys intact."""
    src=path.read_text(encoding="utf-8")
    mark="# pigProfil official icon 0.1.3"
    if mark in src:return None
    tree=ast.parse(src)
    functions=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=="icon_candidates"]
    if len(functions)!=1:return None
    f=functions[0]
    if not f.args.args or f.args.args[0].arg!="r":return None
    if not any(isinstance(n,ast.ImportFrom) and n.module=="pathlib" and any(a.name=="Path" and a.asname is None for a in n.names) for n in tree.body):return None
    body=f.body
    if isinstance(body[0],ast.Expr) and isinstance(body[0].value,ast.Constant) and isinstance(body[0].value.value,str):body=body[1:]
    if not body:return None
    lines=src.splitlines(keepends=True)
    pos=body[0].lineno-1
    indent=lines[pos][:len(lines[pos])-len(lines[pos].lstrip())]
    if not indent:return None
    block=[
        mark,
        "_profil_names = [r.get('key', ''), r.get('name', '')]",
        "_profil_app = r.get('app')",
        "if _profil_app is not None:",
        "    for _method in ('get_id', 'get_name'):",
        "        try: _profil_names.append(getattr(_profil_app, _method)())",
        "        except (AttributeError, TypeError): pass",
        "for _profil_name in _profil_names:",
        "    if not isinstance(_profil_name,str): continue",
        "    _profil_key = _profil_name.strip().casefold().removeprefix('desktop:').removesuffix('.desktop')",
        "    for _prefix in ('org.pigosx.', 'org.caussens.', 'fr.caussens.', 'pigapp-'):",
        "        _profil_key = _profil_key.removeprefix(_prefix)",
        "    if _profil_key == 'pigprofil':",
        "        from pathlib import Path as _pigprofil_Path",
        "        _profil_icon = _pigprofil_Path("+repr(str(icon))+")",
        "        if _profil_icon.is_file(): yield _profil_icon",
        "        break",
        "# Fin pigProfil official icon",
    ]
    lines[pos:pos]=[indent+line+"\n" for line in block]
    out="".join(lines)
    compile(out,str(path),"exec")
    return out.encode("utf-8")

def repair(home=None,data=None,icon=ICON,desktop_dir=None):
    home=Path(home or Path.home()).resolve()
    data=Path(data or os.environ.get("XDG_DATA_HOME",str(home/".local/share"))).absolute()
    icon=Path(icon).absolute()
    raw=icon.read_bytes()
    if len(raw)>1_000_000 or not raw.startswith(b"\x89PNG\r\n\x1a\n"):
        raise ValueError("Logo du paquet invalide")
    changed=[]
    skipped=[]
    paths=[root/"icons/hicolor/256x256/apps"/n for root in (data,home/".local/share") for n in ("pigprofil.png","pigapp-pigprofil.png")]
    for root in (data,home/".local/share"):
        hub=root/"pigHub/app"
        if (hub/"pighub.py").is_file():
            paths.extend([hub/"assets/pigprofil.png",hub/"signature04/pigprofil.png"])
            try:
                p=checked(hub/"pighub.py",home)
                result=hub_rewrite(p,icon)
                if result is not None and atomic(p,result,home):changed.append(str(p))
            except (OSError,ValueError,SyntaxError,UnicodeError) as e:skipped.append(str(e))
    for p in dict.fromkeys(paths):
        try:
            if atomic(p,raw,home):changed.append(str(p))
        except (OSError,ValueError) as e:skipped.append(str(e))
    for root in desktop_roots(home,data,desktop_dir):
        if not root.is_dir() or root.resolve()!=root.absolute() or not root.is_relative_to(home) or root==home:
            continue
        for p in root.glob("*.desktop"):
            try:
                checked(p,home)
                if p.stat().st_size>100_000:continue
                result=desktop_rewrite(p,icon)
                if result is not None and atomic(p,result,home):changed.append(str(p))
            except (OSError,ValueError,UnicodeError) as e:
                if p.name.casefold() in IDS:skipped.append(str(e))
    return changed,skipped

