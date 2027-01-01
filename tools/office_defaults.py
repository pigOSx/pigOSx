#!/usr/bin/python3
"""Migrate office associations once per file type, only when a permitted app is installed."""
import fcntl
import json
import os
from pathlib import Path
import shutil
import tempfile
from datetime import datetime

APPS = {
    "pigword": (("org.caussens.pigword.desktop", "pigword.desktop"), (
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "application/msword", "application/vnd.oasis.opendocument.text", "application/rtf", "text/rtf")),
    "pigexcel": (("org.caussens.pigexcel.desktop",), (
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        "application/vnd.ms-excel", "application/vnd.oasis.opendocument.spreadsheet",
        "text/csv", "text/tab-separated-values")),
    "pigslides": (("org.caussens.pigslides.desktop",), (
        "application/vnd.openxmlformats-officedocument.presentationml.presentation",
        "application/vnd.ms-powerpoint",
        "application/vnd.openxmlformats-officedocument.presentationml.slideshow",
        "application/vnd.openxmlformats-officedocument.presentationml.template")),
    "pigpdf": (("org.caussens.pigpdf.desktop",), ("application/pdf",)),
}

def migrate(enabled, done, lookup, current, assign, checkpoint):
    """Dependency-injected to test missing files, repeated runs and user overrides."""
    for name in enabled:
        if name not in APPS:
            continue
        ids, types = APPS[name]
        app = next((candidate for id_ in ids if (candidate := lookup(id_)) is not None), None)
        if app is None:
            continue
        for mime in types:
            if mime in done or mime not in app.get_supported_types():
                continue
            if current(mime) != app.get_id():
                if not assign(app, mime) or current(mime) != app.get_id():
                    continue
            done[mime] = app.get_id()
            checkpoint(done)

def atomic_json(path, data):
    fd, temp = tempfile.mkstemp(dir=path.parent, prefix=".office-")
    try:
        with os.fdopen(fd, "w") as f:
            json.dump(data, f, indent=2)
            f.write("\n")
        os.replace(temp, path)
    finally:
        if os.path.exists(temp):
            os.unlink(temp)

def main():
    if os.geteuid() == 0:
        return
    from gi.repository import Gio
    home = Path.home()
    config = Path(os.environ.get("XDG_CONFIG_HOME") or home/".config")
    data = Path(os.environ.get("XDG_DATA_HOME") or home/".local/share")
    state = Path(os.environ.get("XDG_STATE_HOME") or home/".local/state")/"pigosx"/"office-defaults"
    state.mkdir(parents=True, exist_ok=True, mode=0o700)
    path = state/"applied.json"
    enabled = json.loads(Path("/usr/lib/pigosx-suite/office-apps.json").read_text())
    with (state/"lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        # Corrupted state must not reset a user's preferences.
        done = json.loads(path.read_text()) if path.exists() else {}
        if not isinstance(done, dict):
            raise ValueError("État des associations inattendu")
        backup = None
        def lookup(id_):
            app = Gio.DesktopAppInfo.new(id_)
            if app is None or app.get_is_hidden():
                return None
            if not shutil.which(app.get_executable() or ""):
                return None
            # The old pigWord bootstrap installs the launcher before compiling.
            if id_ == "org.caussens.pigword.desktop" and str(home) in app.get_executable():
                if not os.access(home/".local/share/pigword/current/pigword", os.X_OK):
                    return None
            return app
        def current(mime):
            current_app = Gio.AppInfo.get_default_for_type(mime, False)
            return current_app.get_id() if current_app else None
        def assign(app, mime):
            nonlocal backup
            if backup is None:
                backup = state/"backups"/datetime.now().strftime("%Y%m%d-%H%M%S-%f")
                backup.mkdir(parents=True, mode=0o700)
                for folder, prefix in ((config,"config"),(data/"applications","applications")):
                    for p in folder.glob("*mimeapps.list"):
                        if p.is_file() and not p.is_symlink():
                            shutil.copy2(p, backup/(prefix+"-"+p.name))
            try:
                return app.set_as_default_for_type(mime)
            except Exception as e:
                print(f"pigOSx : association {mime} différée ({e})")
                return False
        migrate(enabled, done, lookup, current, assign, lambda d: atomic_json(path,d))

if __name__ == "__main__":
    main()
