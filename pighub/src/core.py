"""Read-only central version inventory. No installation from remote metadata."""
import ast
import datetime as dt
import json
import os
from pathlib import Path
import re
import subprocess
import urllib.request
from urllib.parse import urlsplit
from pig_catalogue import discover, is_installed

VERSION = "0.1.11"
URL = "https://raw.githubusercontent.com/pigOSx/pigOSx/main/versions.json"
MAX_BYTES = 2_000_000
ID = re.compile(r"pig[a-z0-9]{1,80}\Z")
PKG = re.compile(r"[a-z0-9][a-z0-9+.-]{1,100}\Z")
VER = re.compile(r"[0-9][a-zA-Z0-9.+:~_-]{0,80}\Z")
def fleet_active():
    """Report the local timer, not a claim that every upgrade succeeded."""
    try:
        p = subprocess.run(["/usr/bin/systemctl","is-active","--quiet","pigosx-suite-sync.timer"],timeout=3,check=False)
        return p.returncode == 0
    except (OSError,subprocess.SubprocessError):
        return False

def version_ok(value):
    return isinstance(value, str) and bool(VER.fullmatch(value))

def validate(data):
    if not isinstance(data, dict) or data.get("schema_version") != 1 or not isinstance(data.get("applications"), list):
        raise ValueError("Catalogue non reconnu")
    seen = set()
    for item in data["applications"]:
        if not isinstance(item, dict):
            raise ValueError("Application invalide")
        key = item.get("id")
        if not isinstance(key, str) or not ID.fullmatch(key) or key in seen:
            raise ValueError("Identifiant invalide ou dupliqué")
        seen.add(key)
        for field in ("name", "description"):
            if not isinstance(item.get(field), str) or len(item[field]) > 2000:
                raise ValueError("Description invalide")
        for build in item.get("builds", []):
            if not isinstance(build, dict) or build.get("channel") not in ("pilot", "stable") or not version_ok(build.get("version")) or not PKG.fullmatch(str(build.get("package", ""))):
                raise ValueError("Version de construction invalide")
            for field in ("publisher", "date", "changelog", "component"):
                if not isinstance(build.get(field), str) or len(build[field]) > 4000:
                    raise ValueError("Métadonnée invalide")
    return data

def fetch():
    request = urllib.request.Request(URL, headers={"User-Agent": "pigHub-Central/" + VERSION})
    with urllib.request.urlopen(request, timeout=12) as response:
        if urlsplit(response.geturl()).hostname != "raw.githubusercontent.com" or urlsplit(response.geturl()).scheme != "https":
            raise ValueError("Hôte inattendu")
        raw = response.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError("Catalogue trop volumineux")
    return validate(json.loads(raw))

def package_version(package):
    if not PKG.fullmatch(package):
        return None
    try:
        p = subprocess.run(["/usr/bin/dpkg-query", "-W", "-f=${db:Status-Abbrev}\t${Version}", package], capture_output=True, text=True, timeout=3)
        status, _, version = p.stdout.partition("\t")
        if p.returncode == 0 and status.startswith("ii") and version_ok(version):
            return version
    except (OSError, subprocess.SubprocessError):
        pass
    return None

def static_version(path, hub=False):
    """Read an explicit literal version; never execute a discovered launcher."""
    try:
        if not path.is_file() or path.stat().st_size > 1_000_000:
            return None
        tree = ast.parse(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, SyntaxError, ValueError, RecursionError):
        return None
    values = []
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id in ("VERSION","APP_VERSION","__version__") for t in node.targets):
            if isinstance(node.value, ast.Constant) and version_ok(node.value.value):
                values.append(node.value.value)
    if hub:
        for node in ast.walk(tree):
            if isinstance(node, ast.keyword) and node.arg == "title" and isinstance(node.value, ast.Constant) and isinstance(node.value.value, str):
                match = re.match(r"^pigHub ([0-9]+(?:\.[0-9]+)+)(?:\s|$)", node.value.value)
                if match: values.append(match.group(1))
    return values[0] if values and len(set(values)) == 1 else None

def inventory(remote, home=None, local=None):
    home = Path(home or Path.home())
    xdg = Path(os.environ.get("XDG_DATA_HOME", str(home / ".local/share")))
    local = discover(home, xdg) if local is None else local
    catalog = {a["id"]: a for a in remote.get("applications", [])}
    keys = set(catalog) | set(local)
    keys.discard("pighubcentral")
    rows = []
    for key in sorted(keys):
        rec = local.get(key)
        official = catalog.get(key, {})
        builds = official.get("builds", [])
        installed = bool(rec and is_installed(rec))
        version = package_version(key)
        installed = installed or bool(version)
        icon = None
        if rec:
            for d in rec["desktops"]:
                e = d["entry"] or {}
                if d["usable"]:
                    icon = icon or e.get("Icon")
                    # The desktop specification's Version=1.0 is NOT an application version.
                    if version is None and version_ok(e.get("X-PigOSx-Version")):
                        version = e["X-PigOSx-Version"]
        if installed and version is None and rec and rec.get("launcher"):
            version = static_version(rec["launcher"])
        if installed and version is None and key == "pighub":
            version = static_version(home/".local/share/pigHub/app/pighub.py", hub=True)
        status = "Version locale inconnue" if installed and not version else "Installée" if installed else "Non installée"
        records = []
        for build in builds:
            found = package_version(build["package"])
            # A companion package is a separate component, not the legacy application's version.
            if build["package"] == key and found:
                version, installed, status = found, True, "Installée"
            records.append(dict(build, installed_version=found))
        rows.append({"id": key, "name":official.get("name") or rec["name"], "description": official.get("description") or (rec or {}).get("description",""), "installed": installed, "version": version, "status":status, "registered": bool(official), "builds": records, "icon":icon})
    return rows

def cache_file():
    return Path(os.environ.get("XDG_CACHE_HOME", str(Path.home()/".cache"))) / "pighub-central" / "versions.json"

def cached():
    p = cache_file()
    data = validate(json.loads(p.read_bytes()))
    date = dt.datetime.fromtimestamp(p.stat().st_mtime).astimezone().strftime("%d/%m/%Y %H:%M")
    return data, date

def save_cache(data):
    p = cache_file()
    p.parent.mkdir(parents=True, exist_ok=True)
    import tempfile
    fd, name = tempfile.mkstemp(dir=p.parent)
    try:
        with os.fdopen(fd,"w",encoding="utf-8") as f:
            json.dump(data,f,ensure_ascii=False)
        os.replace(name,p)
    finally:
        if os.path.exists(name): os.unlink(name)

def system_icon(name, roots=None):
    """Use packaged pig artwork even if a custom GTK theme omits hicolor."""
    if not isinstance(name,str) or not re.fullmatch(r"pig[a-z0-9-]{1,80}",name):
        return None
    roots=roots or (Path("/usr/share/icons/hicolor"),Path("/usr/local/share/icons/hicolor"))
    for root in roots:
        for size in ("512x512","256x256","128x128","scalable","96x96","64x64","48x48"):
            for ext in (".png",".svg",".webp"):
                p=Path(root)/size/"apps"/(name+ext)
                if p.is_file():return p
    return None


