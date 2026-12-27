"""pigOSx : overlay d'icônes et habillage local, sans réécriture des thèmes."""
import json, os, re, tempfile, stat
from pathlib import Path
HOME=Path.home()
CONFIG=HOME/".config/pigOSx/explorer.json"
CSS=HOME/".config/gtk-3.0/gtk.css"
ROOT=HOME/".local/share/icons"
NAMES={"light":"pigOSx-Files-Clair","dark":"pigOSx-Files-Sombre"}
BEGIN=b"/* pigOSx Explorer begin */"
END=b"/* pigOSx Explorer end */"
DIRS=("scalable/places","scalable/devices","scalable/mimetypes","48x48/apps","256x256/apps")
def safe(p):
    p=Path(p)
    if p.is_symlink() or not p.resolve().is_relative_to(HOME.resolve()) or (p.exists() and (not p.is_file() or p.stat().st_uid!=os.getuid())):
        raise ValueError("Chemin non modifiable : "+str(p))
    return p
def put(p,b):
    p=safe(p)
    if p.exists() and p.read_bytes()==b:return
    p.parent.mkdir(parents=True,exist_ok=True)
    fd,tmp=tempfile.mkstemp(dir=p.parent)
    try:
        with os.fdopen(fd,"wb") as f:f.write(b);f.flush();os.fsync(f.fileno())
        os.chmod(tmp,stat.S_IMODE(p.stat().st_mode) if p.exists() else 0o644)
        os.replace(tmp,p)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)
def base_name(value):
    if not isinstance(value,str) or not re.fullmatch(r"[\w .+@-]{1,120}",value) or value in NAMES.values():return "hicolor"
    return value
def load():
    if not CONFIG.exists():return {"mode":"auto","base":"hicolor"}
    d=json.loads(safe(CONFIG).read_text())
    if not isinstance(d,dict) or d.get("mode") not in ("auto","light","dark","off"):raise ValueError("Préférences Explorateur invalides")
    return {"mode":d["mode"],"base":base_name(d.get("base"))}
def save(d):put(CONFIG,(json.dumps(d,ensure_ascii=False,indent=2)+"\n").encode())
def index(variant,base):
    name=NAMES[variant]; base=base_name(base)
    inherits=base if base=="hicolor" else base+",hicolor"
    out=f"[Icon Theme]\nName={name}\nComment=Explorateur pigOSx adaptatif\nInherits={inherits}\nDirectories="+",".join(DIRS)+"\n"
    for d in DIRS:
        context={"places":"Places","mimetypes":"MimeTypes","devices":"Devices","apps":"Applications"}[d.split("/")[-1]]
        if d.startswith("scalable"):out+=f"\n[{d}]\nSize=64\nMinSize=16\nMaxSize=512\nType=Scalable\nContext={context}\n"
        else:out+=f"\n[{d}]\nSize={d.split('x')[0]}\nType=Fixed\nContext={context}\n"
    return out.encode()
def classify(theme,scheme="default",css=""):
    if scheme=="prefer-dark":return "dark"
    if scheme=="prefer-light":return "light"
    # Les futurs thèmes peuvent déclarer leur couleur de fond GTK3.
    m=re.search(r"@define-color\s+(?:theme_base_color|base_color|theme_bg_color)\s+(#[0-9a-fA-F]{6}|#[0-9a-fA-F]{3})\s*;",css)
    if m:
        c=m.group(1)[1:];c="".join(x*2 for x in c) if len(c)==3 else c
        r,g,b=[int(c[i:i+2],16) for i in (0,2,4)]
        return "dark" if .2126*r+.7152*g+.0722*b<128 else "light"
    return "dark" if any(k in theme.casefold() for k in ("dark","midnight","nuit","sombre","reveillon","réveillon")) else "light"
def palette(theme):
    for root in (HOME/".themes",HOME/".local/share/themes",Path("/usr/share/themes")):
        p=root/theme/"gtk-3.0/gtk.css"
        if p.is_file():
            try:return p.read_text(errors="replace")[:2000000]
            except OSError:pass
    return ""
def css_block(v):
    bg,side,bar,fg,selection,line,accent=("#f7f8fb","#e9edf3","#e6ebf2","#202a38","#f2d9a6","#cfd6e0","#ad650d") if v=="light" else ("#202731","#29323e","#1a2028","#edf1f7","#66502f","#414d5c","#efb45e")
    button,hover,muted=("#f8fafd","#dce6f1","#526779") if v=="light" else ("#303d4b","#415269","#b1c2d3")
    return f"""/* pigOSx Explorer begin */
.nemo-window, .nemo-window .view, .nemo-window iconview, .nemo-window treeview.view,
.nemo-window scrolledwindow, .nemo-window viewport {{
 background-image:none; background-color: {bg}; color: {fg};
}}
.nemo-window .view label, .nemo-window .sidebar label, .nemo-window .sidebar image {{
 color:{fg}; opacity:1;
}}
.nemo-window .sidebar, .nemo-window .sidebar .view, .nemo-window .places-sidebar,
.nemo-window .sidebar viewport, .nemo-window .sidebar scrolledwindow,
filechooser .sidebar, filechooser .sidebar .view {{
 background-image:none; background-color: {side}; color: {fg};
}}
.nemo-window .sidebar {{ min-width:190px; }}
.nemo-window toolbar, .nemo-window .primary-toolbar, .nemo-window menubar,
.nemo-window statusbar, .nemo-window .statusbar, .nemo-window .path-bar,
.nemo-window .location-bar, .nemo-window headerbar {{
 background-image:none; background-color: {bar}; color: {fg}; border-color:{line}; box-shadow:none;
}}
.nemo-window toolbar, .nemo-window .primary-toolbar {{
 padding:3px 4px; border-bottom:1px solid {line};
}}
.nemo-window toolbar button, .nemo-window .primary-toolbar button,
.nemo-window .path-bar button, .nemo-window .location-bar button,
.nemo-window statusbar button, .nemo-window .statusbar button, .nemo-window headerbar button {{
 background-image:none; background-color:{button}; color:{fg};
 border:1px solid {line}; border-radius:7px; padding:4px 6px; min-height:20px; box-shadow:none;
}}
.nemo-window toolbar button label, .nemo-window toolbar button image,
.nemo-window .primary-toolbar button label, .nemo-window .primary-toolbar button image,
.nemo-window .path-bar button label, .nemo-window .path-bar button image,
.nemo-window statusbar label, .nemo-window .statusbar label, .nemo-window menubar menuitem,
.nemo-window menubar menuitem label {{ color:{fg}; opacity:1; }}
.nemo-window toolbar button:hover, .nemo-window .primary-toolbar button:hover,
.nemo-window .path-bar button:hover, .nemo-window menubar menuitem:hover {{
 background-image:none; background-color:{hover}; color:{fg};
}}
.nemo-window toolbar button:checked, .nemo-window .primary-toolbar button:checked,
.nemo-window .path-bar button:checked {{
 background-image:none;background-color:{selection}; border-color:{accent};color:{fg};
}}
.nemo-window toolbar button:disabled, .nemo-window .primary-toolbar button:disabled {{opacity:.50;}}
.nemo-window .view:selected, .nemo-window .view:selected:focus,
.nemo-window treeview.view:selected, .nemo-window iconview:selected,
.nemo-window .sidebar row:selected, filechooser .sidebar .view:selected {{
 background-image:none; background-color: {selection}; color: {fg};
}}
.nemo-window .sidebar row:hover, .nemo-window treeview.view:hover {{
 background-color:{hover};color:{fg};
}}
.nemo-window .view:selected label, .nemo-window .sidebar row:selected label {{color:{fg};}}
.nemo-window .view:selected {{ outline-color: {accent}; }}
.nemo-window entry, .nemo-window entry text {{background-image:none;background-color:{button};color:{fg};border-color:{line};}}
.nemo-window entry:focus {{border-color:{accent};}}
.nemo-window entry placeholder {{color:{muted};}}
.nemo-window scale trough {{background-color:{line};}}
.nemo-window scale slider {{background-image:none;background-color:{accent};border:0;box-shadow:none;}}
.nemo-window paned separator {{background-image:none;background-color:{line};}}
filechooser .sidebar row:selected, filechooser .sidebar row:selected label {{background-color:{selection};color:{fg};}}
/* pigOSx Explorer end */""".encode()
def merge_css(data,variant):
    if data.count(BEGIN)!=data.count(END) or data.count(BEGIN)>1:raise ValueError("Bloc CSS Explorateur incohérent")
    if BEGIN in data:
        start=data.index(BEGIN);end=data.index(END)+len(END)
        if end<start:raise ValueError("Bloc CSS Explorateur inversé")
        return data[:start]+(css_block(variant) if variant else b"")+data[end:]
    if not variant:return data
    return data+(b"\n" if data and not data.endswith(b"\n") else b"")+css_block(variant)+b"\n"
def settings():
    from gi.repository import Gio
    s=Gio.Settings.new("org.cinnamon.desktop.interface")
    source=Gio.SettingsSchemaSource.get_default()
    g=Gio.Settings.new("org.gnome.desktop.interface") if source.lookup("org.gnome.desktop.interface",True) else None
    return s,g
def sync_current(mode=None):
    from gi.repository import Gio
    s,g=settings(); current=s.get_string("icon-theme"); theme=s.get_string("gtk-theme")
    d=load()
    if mode is not None:
        if mode not in ("auto","light","dark","off"):raise ValueError("Mode inconnu")
        d["mode"]=mode
    if current not in NAMES.values():d["base"]=base_name(current)
    variant=None if d["mode"]=="off" or not theme.lower().startswith("pigosx-") else (classify(theme,g.get_string("color-scheme") if g and g.props.settings_schema.has_key("color-scheme") else "default",palette(theme)) if d["mode"]=="auto" else d["mode"])
    desired=NAMES[variant] if variant else d["base"]
    # Ne pas changer le thème extérieur à pigOSx s'il n'est pas déjà géré.
    if not variant and current not in NAMES.values():desired=current
    for v,n in NAMES.items():
        p=ROOT/n/"index.theme"
        if not p.is_file():raise RuntimeError("Thème d'icônes absent : "+n)
        put(p,index(v,d["base"]))
    old=CSS.read_bytes() if CSS.exists() else b""
    new=merge_css(old,variant)
    if new!=old:put(CSS,new)
    save(d)
    if current!=desired:
        if not s.is_writable("icon-theme") or not s.set_string("icon-theme",desired):raise RuntimeError("Thème d'icônes verrouillé")
        Gio.Settings.sync()
        if s.get_string("icon-theme")!=desired:raise RuntimeError("Thème d'icônes non confirmé")
    report=sync_custom_icons(variant,force=mode is not None)
    return "Explorateur : "+({"light":"clair","dark":"sombre",None:"icônes d'origine"}[variant])+report


# Only migrate icons installed by the older pigOSx folder scripts, never arbitrary user icons.
CUSTOM=HOME/".config/pigOSx/explorer-custom.json"
CUSTOM_KEY="metadata::custom-icon"
KNOWN={"folder-pigosx","folder-pigosx-backup","folder-pigosx-code","folder-pigosx-audio","folder-pigosx-boot","folder-pigosx-sync"}
def known_icon(uri):
    from urllib.parse import urlsplit,unquote
    if not isinstance(uri,str):return None
    try:
        u=urlsplit(uri)
        if u.scheme!="file" or u.netloc not in ("","localhost") or u.query or u.fragment:return None
        p=Path(unquote(u.path))
        if p.suffix.lower()!=".svg" or p.stem not in KNOWN:return None
        for root in (HOME/".icons",HOME/".local/share/icons"):
            try:rel=p.relative_to(root)
            except ValueError:continue
            if len(rel.parts)==4 and rel.parts[0].lower().startswith("pigosx-") and rel.parts[1:3]==("scalable","places"):return p.stem
    except (ValueError,OSError):pass
    return None

def _journal():
    if not CUSTOM.exists():return {"variant":"uninitialised","records":{}}
    d=json.loads(safe(CUSTOM).read_text())
    if not isinstance(d,dict) or not isinstance(d.get("records"),dict):raise ValueError("Journal d’icônes invalide.")
    return d

def _save_journal(d):
    put(CUSTOM,(json.dumps(d,ensure_ascii=False,indent=2)+"\n").encode())
    os.chmod(CUSTOM,0o600)

def sync_custom_icons(variant,force=False):
    from gi.repository import Gio
    state=_journal();records=state["records"]
    if not force and state.get("variant")==variant:return ""
    if not variant and not records:return ""
    flags=Gio.FileQueryInfoFlags.NOFOLLOW_SYMLINKS
    errors=0;changed=0
    paths=set(records)
    if variant:paths.update(str(p) for p in HOME.iterdir() if p.is_dir() and not p.is_symlink() and not p.name.startswith("."))
    for name in sorted(paths):
        p=Path(name)
        if p.parent!=HOME or p.is_symlink() or not p.is_dir():continue
        try:
            f=Gio.File.new_for_path(str(p))
            info=f.query_info(CUSTOM_KEY+",metadata::custom-icon-name",flags,None)
            current=info.get_attribute_string(CUSTOM_KEY)
            # Ignore a separate icon-name preference or any user replacement.
            if info.get_attribute_string("metadata::custom-icon-name"):continue
            rec=records.get(name)
            if rec is None:
                kind=known_icon(current)
                if not variant or not kind:continue
                rec={"original":current,"kind":kind,"last":current};records[name]=rec;_save_journal(state)
            elif not isinstance(rec,dict) or rec.get("kind") not in KNOWN or known_icon(rec.get("original"))!=rec["kind"]:continue
            if current not in (rec["original"],rec.get("last"),rec.get("pending")):continue
            target=(ROOT/NAMES[variant]/"scalable/places"/(rec["kind"]+".svg")).as_uri() if variant else rec["original"]
            if current==target:
                rec["last"]=target;rec.pop("pending",None);continue
            # Journal the intent before touching Nemo's metadata.
            rec["pending"]=target;_save_journal(state)
            f.set_attribute_string(CUSTOM_KEY,target,flags,None)
            if f.query_info(CUSTOM_KEY,flags,None).get_attribute_string(CUSTOM_KEY)!=target:raise RuntimeError("Icône non confirmée")
            rec["last"]=target;rec.pop("pending",None);_save_journal(state);changed+=1
        except Exception:errors+=1
    # Retry on next explicit Apply or theme change, not continuously on inaccessible metadata.
    state["variant"]=variant;_save_journal(state)
    return (f" · {changed} dossier(s) personnalisé(s)" if changed else "")+(f" · {errors} personnalisation(s) non traitée(s)" if errors else "")
