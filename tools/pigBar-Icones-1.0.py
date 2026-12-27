#!/usr/bin/env python3
"""pigOSx — Icônes de barre 1.0.0 (pigMail et Nemo uniquement).
Aucun sudo, aucun changement de thème, aucune interruption des applications.
"""
import argparse
import base64
import datetime
import hashlib
import json
import os
import re
import shutil
import stat
import subprocess
import tempfile
from pathlib import Path

VERSION = "1.0.0"
# Images Signature originales, dessin agrandi de 20 %, dimensions inchangées.
ASSETS = {'pigmail-48': {'data': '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',
                'sha256': '600739083d25199c129a9df3aa4056aac2f72179915fac0d36d769bd0b9e527e'},
 'pigmail-256': {'data': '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',
                 'sha256': '9ef741cc089d1a989ded0a8793962c761900e62326b1d85af696986d65e366d1'},
 'nemo-48': {'data': 'iVBORw0KGgoAAAANSUhEUgAAADAAAAAwCAMAAABg3Am1AAADAFBMVEUAAADuqDH1tDtRVFv4vEJGSlL7w0bnmiXk29LmlxzWiRjXlCzq4tvvqzXsyHQuMTfVyrs9QUnMii5vZViwahDMl08qLjbDtqbw0YHt5+DGexX0tzxDSE/c08aSeVHky6rjmSXpqDbyukZYWmFpaWuqYwuvag+viEixp5vPhxzTqXPsqDL1ukKBfnyFgH6OiISZkou7chKlnJPQhRnNiiTRjCbWlSvduYvupiwcHSQoLDN1c3OYVQWOZjS+eRa9dBGodzG8saTIfxbOgxrekB3ZmS/YzsDilyLsoyrxsjvhwpzv0H/l0bk0OEA7P0g3O0M4PUU7P0g6P0g/Q0tXUk1qKwBrTCRgXFmXWhCYWQ2egFGkXwmybxSnbiq6cRG9eBi7gCyvgDu+lmbGfBXYjh/ckBzelCPAn3nfoDbXoT7apknilh/omiPkmyjgmSf1tT70tz/nvGgAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA3uFpaAAABAHRSTlMA+/z8/Pn8/Pz99fH8MPws/Ob9/Pv9LP39/PswU/39/dbZ2f39LVH9/R/9FC79/f399/3TH1Me/rYDFf0J8Rs88v0aqf0g/Qhu2f79/ClJfIjP5FJUAS39Lv39Jh79QthT/f3ZVNnR/R/Y/do8TrgFkP0AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAhKPAIAAAAeFJREFUeNrtlWlT2kAYgA1JGmFBMNmQNrYQhVZEuVvAq95n1bbaet9XtZf6/7+4m4W8uxrFr874TDKzmTzPTj68s2lre+FZczVA6GL0P8Hvul6QPOqRln5/XZKCgPO3VTDP68FQyJmP3EX4zrk6uB5I5P+/OQiqTkPWG5iUbDZbq9UWk8nkom7bdugUgr4/wWmim+Td0lI7I8xgD8e4VLIrkxCcEd3WY43X97GyJsalMQgqto3N9vCbJmEBmsT2MP7gBZMnGONfbLN3jNnZmIA1usUFnw+QonS8dvlC74573PxGXLB7+coHhRJwcQcAQVDteUBvBGxitE9eEIFAAbfpN0fML1BEArwvBori54o+OoRh7QmABi6no96EYfzwgouFgC+cnZJl+a0XzHQ/5FJ925BT1H8kAFsyE4bcBIJqt+QP4nQ++OgfoF6qp4r5dLqQaxVokmYm2MZla2LCyquqygXOXV3T2PaUokUYFoI+R9M8k6HDx2cyhaKVI8EajPe5JoISG0wmmprPlMuZNFmseMHIFLjkNEBHBjFd2WW4kKO+ugynwFiFqq4+rY8b4PJ8G4Tg5/4UO4zs8VFZ7WRCJ8/q969Dwtk3svOesLkejcejUXJF3QWs4kODL3+sZ80tiPZFDMQeQukAAAAASUVORK5CYII=',
             'sha256': 'f288d7973fa60014f681734bf09a79d36dd5454394a7da7eed0d381d507f1422'},
 'nemo-256': {'data': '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',
              'sha256': 'f6e2ea543ead64d04db6136069c552bb5e0934bb1097ac9d9dc1987067f6f99c'}}
ALIASES = {
    "pigmail": ("pigmail", "pigMail", "pigmail-native", "org.pigosx.pigmail"),
    "nemo": ("nemo", "org.cinnamon.Nemo", "system-file-manager"),
}
DESKTOP_IDS = {
    "pigmail": {"pigmail.desktop", "pigmail-native.desktop", "org.pigosx.pigmail.desktop"},
    "nemo": {"nemo.desktop", "org.cinnamon.nemo.desktop", "nemo-home.desktop",
             "nemo-file-manager.desktop", "nemo-folder-handler.desktop"},
}


def asset(app, size):
    rec = ASSETS[f"{app}-{size}"]
    data = base64.b64decode(rec["data"], validate=True)
    if hashlib.sha256(data).hexdigest() != rec["sha256"]:
        raise ValueError("Image endommagée")
    if data[:8] != b"\x89PNG\r\n\x1a\n" or int.from_bytes(data[16:20], "big") != size or int.from_bytes(data[20:24], "big") != size:
        raise ValueError("Dimensions incorrectes")
    return data


def home_path(home, value, default):
    p = Path(value) if value else home / default
    if not p.is_absolute() or not p.resolve().is_relative_to(home):
        raise ValueError("Emplacement XDG extérieur au dossier personnel : " + str(p))
    return p


def check(home, path):
    if path.is_symlink() or not path.resolve().is_relative_to(home):
        raise ValueError("Chemin non modifiable : " + str(path))
    if path.exists() and (not path.is_file() or path.stat().st_uid != os.getuid()):
        raise ValueError("Fichier non modifiable : " + str(path))
    return path


def put(home, path, data, mode=0o644):
    check(home, path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".pigbar-", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        os.chmod(tmp, mode)
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def desktop_main(data):
    m = re.search(r"(?m)^\[Desktop Entry\][ \t]*\r?\n", data)
    if not m:
        return None
    n = re.search(r"(?m)^\[", data[m.end():])
    return (m.end(), m.end() + n.start() if n else len(data))


def identify_desktop(name, data):
    block = desktop_main(data)
    if not block:
        return None
    main = data[slice(*block)]
    # Only existing launchers for the two actual applications, not helpers.
    cmd = re.search(r"(?m)^Exec=([^\r\n]+)", main)
    if not cmd:
        return None
    for app, ids in DESKTOP_IDS.items():
        if name.casefold() not in ids:
            continue
        if app == "nemo" and re.search(r"(?:^|[/\s\"])(?:nemo)(?=[\s\"]|$)", cmd[1]):
            return app
        if app == "pigmail" and re.search(r"(?:^|[/\s\"])(?:pigmail(?:[-_][\w.-]+)?(?:\.py)?)(?=[\s\"]|$)", cmd[1], re.I):
            return app
    return None


def set_icon(data, icon):
    a, b = desktop_main(data)
    main = data[a:b]
    line = "Icon=" + str(icon).replace("\\", "\\\\")
    if re.search(r"(?m)^Icon=", main):
        main = re.sub(r"(?m)^Icon=[^\r\n]*", lambda _: line, main, count=1)
    else:
        newline = "\r\n" if "\r\n" in data else "\n"
        main = line + newline + main
    return data[:a] + main + data[b:]


def plan(home, data, system_dirs):
    paths = {}
    local = data / "applications"
    art = data / "pigOSx" / "bar-icons"
    for app in ALIASES:
        paths[art / f"{app}.png"] = asset(app, 256)
    # Update both existing adaptive overlays; the separate, dedicated launcher
    # images also work on earlier pigOSx releases without these overlays.
    for root in (data / "icons", home / ".icons"):
        for name in ("pigOSx-Files-Clair", "pigOSx-Files-Sombre"):
            theme = root / name
            if not (theme / "index.theme").is_file() or theme.is_symlink():
                continue
            for app, aliases in ALIASES.items():
                for size in (48, 256):
                    for alias in aliases:
                        dst = theme / f"{size}x{size}" / "apps" / f"{alias}.png"
                        if not dst.is_symlink():
                            paths[dst] = asset(app, size)
    # Preserve the Desktop Entry ID and every option except its main Icon key.
    # User entries take priority over the installed system entries.
    seen = set()
    launchers = set()
    for root in [local] + [d / "applications" for d in system_dirs]:
        for src in sorted(root.glob("*.desktop")):
            if src.name in seen:
                continue
            seen.add(src.name)
            if not any(src.name.casefold() in ids for ids in DESKTOP_IDS.values()):
                continue
            try:
                content = src.read_bytes().decode("utf-8")
            except (OSError, UnicodeError):
                continue
            app = identify_desktop(src.name, content)
            if app:
                dst = local / src.name
                if dst.is_symlink():
                    print("Lanceur lié laissé intact :", dst.name)
                    continue
                paths[dst] = set_icon(content, art / f"{app}.png").encode("utf-8")
                launchers.add(app)
    return paths, launchers


def refresh(data, home):
    executable = shutil.which("gtk-update-icon-cache")
    if executable:
        for root in (data / "icons", home / ".icons"):
            for name in ("pigOSx-Files-Clair", "pigOSx-Files-Sombre"):
                theme = root / name
                if (theme / "index.theme").is_file() and not theme.is_symlink():
                    if theme.resolve().is_relative_to(home) and not (theme / "icon-theme.cache").is_symlink():
                        subprocess.run([executable, "-f", str(theme)], check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    executable = shutil.which("update-desktop-database")
    if executable and (data / "applications").is_dir():
        subprocess.run([executable, str(data / "applications")], check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def apply(home, paths, backup):
    # Preflight and create a recoverable journal before making any changes.
    rows = []
    for path, content in paths.items():
        check(home, path)
        previous = path.read_bytes() if path.exists() else None
        if previous == content:
            continue
        if previous is not None and len(previous) > 4000000:
            raise ValueError("Fichier anormalement grand : " + str(path))
        rows.append({"path": str(path.relative_to(home)), "before": None if previous is None else base64.b64encode(previous).decode(),
                     "after": sha(content), "mode": stat.S_IMODE(path.stat().st_mode) if path.exists() else 0o644})
    if not rows:
        return 0
    put(home, backup, json.dumps(rows, indent=2).encode(), 0o600)
    applied = []
    try:
        for row in rows:
            path = home / row["path"]
            put(home, path, paths[path], row["mode"])
            applied.append(row)
    except Exception:
        restore(home, applied)
        raise
    return len(rows)


def restore(home, rows):
    restored = 0
    for row in reversed(rows):
        path = check(home, home / row["path"])
        if not path.exists() or sha(path.read_bytes()) != row["after"]:
            print("Fichier modifié depuis : laissé intact :", path)
            continue
        old = row["before"]
        if old is None:
            path.unlink()
        else:
            put(home, path, base64.b64decode(old, validate=True), row["mode"])
        restored += 1
    return restored


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", action="version", version=VERSION)
    parser.add_argument("--verify", action="store_true", help="Contrôler les images incluses")
    parser.add_argument("--rollback", action="store_true", help="Annuler la dernière intervention")
    args = parser.parse_args()
    for app in ALIASES:
        for size in (48, 256):
            asset(app, size)
    if args.verify:
        print("Images intégrées vérifiées.")
        return
    if os.getuid() == 0:
        raise SystemExit("À lancer sans sudo, depuis ta session Cinnamon.")
    home = Path.home().resolve()
    data = home_path(home, os.environ.get("XDG_DATA_HOME"), ".local/share")
    state = home_path(home, os.environ.get("XDG_STATE_HOME"), ".local/state")
    folder = state / "pigOSx/bar-icons"
    system_dirs = [Path(p) for p in (os.environ.get("XDG_DATA_DIRS") or "/usr/local/share:/usr/share").split(":") if p.startswith("/")]
    if args.rollback:
        journals = sorted(folder.glob("*.json"))
        if not journals:
            raise SystemExit("Aucune sauvegarde disponible.")
        journal = check(home, journals[-1])
        count = restore(home, json.loads(journal.read_text()))
        print(f"{count} fichier(s) restauré(s).")
        refresh(data, home)
        return
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    backup = folder / (stamp + ".json")
    paths, launchers = plan(home, data, system_dirs)
    count = apply(home, paths, backup)
    refresh(data, home)
    print(f"pigOSx — Icônes de barre {VERSION} : {count} fichier(s) modifié(s).")
    if count:
        print("Sauvegarde :", backup)
    for app in ALIASES:
        print(("Lanceur reconnu : " if app in launchers else "Aucun lanceur reconnu pour : ") + app)
    print("Ouvre de nouveau les applications ; si la barre garde les anciennes icônes, déconnecte-toi puis reconnecte-toi.")
    print("Aucun compte mail, document, thème ou réglage de la barre n'a été changé.")


if __name__ == "__main__":
    main()
