#!/usr/bin/env python3
"""pigHub Signature — logo à quatre points. Correction locale réversible, sans sudo."""
import argparse
import base64
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import tempfile
import fcntl

SVG = b"""<svg xmlns="http://www.w3.org/2000/svg" width="128" height="128" viewBox="0 0 128 128">
  <title>pigHub - Signature quatre points</title>
  <g id="cochon">
    <path fill="#ed598c" d="M16 45 Q12 43 4 15 Q2 9 9 9 Q30 8 45 18 Q64 10 83 18 Q98 8 119 9 Q126 9 124 15 Q116 43 112 45 C139 88 108 115 64 115 S-11 88 16 45"/>
    <g fill="#55062e"><circle cx="43" cy="51" r="6.6"/><circle cx="85" cy="51" r="6.6"/></g>
    <rect x="39" y="67" width="50" height="35" rx="18" fill="#ffc9d3"/>
    <g id="applications" fill="#55062e">
      <rect x="53" y="74" width="9" height="9" rx="2.6"/>
      <rect x="66" y="74" width="9" height="9" rx="2.6"/>
      <rect x="53" y="87" width="9" height="9" rx="2.6"/>
      <rect x="66" y="87" width="9" height="9" rx="2.6"/>
    </g>
  </g>
</svg>
"""

IDS = {"pighub", "pighub-central", "pighubcentral", "pigapp-pighub",
       "org.caussens.pighub", "fr.caussens.pighub", "org.pigosx.hubcentral",
       "org.pigosx.pighub", "pigosx-pighub", "pighub-logo", "pighub-icon",
       "pighub_logo", "pighub_icon", "pigosx-pighub-logo"}
LAUNCHER_NAMES = {"pighub", "pighub central", "versions et mises à jour — pighub",
                  "versions et mises à jour - pighub"}


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def read(path):
    return path.read_bytes() if path.is_file() else None


def render_png(size):
    import gi
    gi.require_version("GdkPixbuf", "2.0")
    from gi.repository import GdkPixbuf
    with tempfile.TemporaryDirectory() as tmp:
        source = Path(tmp) / "pighub.svg"
        source.write_bytes(SVG)
        pix = GdkPixbuf.Pixbuf.new_from_file_at_scale(str(source), size, size, True)
        ok, data = pix.save_to_bufferv("png", [], [])
        if not ok:
            raise RuntimeError("Impossible de convertir le logo.")
        return bytes(data)


def desktop_patch(raw, icon, filename):
    text = raw.decode("utf-8")
    match = re.search(r"(?m)^\[Desktop Entry\][ \t]*\r?\n", text)
    if not match:
        return None
    end = re.search(r"(?m)^\[", text[match.end():])
    stop = match.end() + end.start() if end else len(text)
    section = text[match.end():stop]
    name = re.search(r"(?m)^Name=(.*)$", section)
    if filename.casefold().removesuffix(".desktop") not in IDS and not (
        name and name.group(1).strip().casefold() in LAUNCHER_NAMES
    ):
        return None
    if not re.search(r"(?m)^Exec=.+", section):
        return None
    newline = "\r\n" if "\r\n" in section else "\n"
    section = re.sub(r"(?m)^Icon=[^\r\n]*", lambda _: "Icon=" + str(icon), section)
    if not re.search(r"(?m)^Icon=", section):
        section = "Icon=" + str(icon) + newline + section
    return (text[:match.end()] + section + text[stop:]).encode("utf-8")


class Installer:
    def __init__(self, home=None, data=None, state=None, system_apps=Path("/usr/share/applications")):
        self.home = Path(home or Path.home()).resolve()
        self.data = Path(data or os.environ.get("XDG_DATA_HOME") or self.home/".local/share")
        self.state = Path(state or os.environ.get("XDG_STATE_HOME") or self.home/".local/state") / "pigHub-logo-1.0"
        self.journal = self.state/"sauvegarde.json"
        if not self.data.is_absolute() or not self.state.is_absolute():
            raise ValueError("Les dossiers XDG doivent être absolus.")
        self.icon = self.data/"icons/hicolor/scalable/apps/pighub-signature-four.svg"
        self.system_apps = Path(system_apps)
        self.plan = {}
        self.png_cache = {}

    def safe(self, path):
        p = Path(path)
        if not p.is_absolute() or p.is_symlink() or p.resolve() != p.absolute() or not p.resolve().is_relative_to(self.home):
            return False
        return not p.exists() or (p.is_file() and p.stat().st_uid == os.getuid())

    def atomic(self, path, raw, mode):
        if not self.safe(path):
            raise ValueError(f"Chemin non modifiable : {path}")
        path.parent.mkdir(mode=0o700 if path == self.journal else 0o755, parents=True, exist_ok=True)
        fd, tmp = tempfile.mkstemp(dir=path.parent)
        try:
            with os.fdopen(fd,"wb") as out:
                out.write(raw)
            os.chmod(tmp,mode)
            os.replace(tmp,path)
        finally:
            Path(tmp).unlink(missing_ok=True)

    def add(self, path, raw, create=False):
        if not self.safe(path) or not path.is_file() and not create:
            return
        old = read(path)
        # Protection contre une icône ou un lanceur inhabituellement volumineux.
        if old is not None and len(old)>4_000_000:
            return
        if old == raw:
            return
        mode = stat.S_IMODE(path.stat().st_mode) if old is not None else 0o644
        self.plan[path] = (old,raw,mode)

    def asset(self,path):
        if not self.safe(path) or not path.is_file():
            return
        if path.suffix.casefold()==".svg":
            self.add(path,SVG)
        elif path.suffix.casefold()==".png":
            import gi
            gi.require_version("GdkPixbuf", "2.0")
            from gi.repository import GdkPixbuf
            info,w,h=GdkPixbuf.Pixbuf.get_file_info(str(path))
            if info is None or min(w,h)<16 or max(w,h)>1024 or not 0.75<=w/h<=1.33:
                print("Image inhabituelle, conservée :",path)
                return
            size=max(w,h)
            if size not in self.png_cache:
                self.png_cache[size]=render_png(size)
            self.add(path,self.png_cache[size])

    def desktop_folder(self,directory):
        if not directory.is_dir():
            return False
        found=False
        for p in directory.glob("*.desktop"):
            if not self.safe(p) or p.stat().st_size>100_000:
                continue
            try:
                new=desktop_patch(p.read_bytes(),self.icon,p.name)
            except (OSError,UnicodeError):
                continue
            if new is not None:
                found=True
                self.add(p,new)
        return found

    def prepare(self,desktop=None):
        self.plan={}
        self.add(self.icon,SVG,create=True)
        found=self.desktop_folder(self.data/"applications")
        if desktop is not None:
            found=self.desktop_folder(Path(desktop)) or found
        # Le lanceur du paquet est recopié comme surcharge utilisateur, sans
        # modifier /usr/share ni l'identifiant épinglé par Cinnamon.
        for filename in ("pighub-central.desktop","pighub.desktop"):
            installed=self.system_apps/filename
            dest=self.data/"applications"/filename
            if installed.is_file() and not dest.exists() and self.safe(dest):
                raw=installed.read_bytes()
                if len(raw)<100_000:
                    new=desktop_patch(raw,self.icon,filename)
                    if new is not None:
                        found=True
                        self.add(dest,new,create=True)
        roots=list(dict.fromkeys([self.home/".icons",self.data/"icons",self.home/".local/share/icons"]))
        for root in roots:
            if not root.is_dir():
                continue
            # Remplacer uniquement les fichiers d'icône nommés pigHub.
            for theme in root.iterdir():
                if not theme.is_dir() or not (theme.name.casefold().startswith("pigosx") or theme.name=="hicolor"):
                    continue
                for pattern in ("*/apps/*","scalable/applications/*"):
                    for p in theme.glob(pattern):
                        if p.stem.casefold() in IDS:
                            found=True
                            self.asset(p)
            for p in root.iterdir():
                if p.stem.casefold() in IDS:
                    found=True
                    self.asset(p)
        for root in (self.data/"pigHub",self.data/"pighub",self.data/"pigOSx/pigHub",self.data/"pigOSx/pighub"):
            for folder in (root,root/"app",root/"assets",root/"icons",root/"resources",
                           root/"app/assets",root/"app/signature04",root/"app/icons",root/"app/resources"):
                if not folder.is_dir():
                    continue
                for p in folder.iterdir():
                    if p.stem.casefold() in IDS:
                        found=True
                        self.asset(p)
        if not found:
            raise RuntimeError("Aucune installation ou icône pigHub reconnue. Aucun changement.")
        if not self.safe(self.icon):
            raise RuntimeError("Emplacement de l'icône inaccessible.")
        # Valider la conversion SVG avant toute intervention.
        render_png(32)
        return self.plan

    def load(self):
        if not self.safe(self.journal):
            raise RuntimeError("Sauvegarde inaccessible.")
        return json.loads(self.journal.read_text()) if self.journal.exists() else {}

    def save(self,state):
        self.atomic(self.journal,json.dumps(state,indent=2,ensure_ascii=False).encode(),0o600)

    def commit(self):
        if not self.plan:
            return
        saved=self.load()
        for p,(old,new,mode) in self.plan.items():
            if read(p)!=old:
                raise RuntimeError(f"Modification simultanée : {p}")
            key=str(p)
            if key in saved:
                rec=saved[key]
                if old is None or digest(old)!=rec["after"]:
                    raise RuntimeError(f"Fichier modifié depuis le correctif : {p}")
                rec["after"]=digest(new)
            else:
                saved[key]={"before":None if old is None else base64.b64encode(old).decode(),
                            "after":digest(new),"mode":mode}
        # Sauvegarde durable avant le premier fichier modifié.
        self.save(saved)
        done=[]
        try:
            for p,(old,new,mode) in self.plan.items():
                if read(p)!=old:
                    raise RuntimeError(f"Modification simultanée : {p}")
                self.atomic(p,new,mode)
                done.append(p)
        except BaseException:
            for p in reversed(done):
                old,new,mode=self.plan[p]
                if read(p)==new:
                    if old is None:
                        p.unlink()
                    else:
                        self.atomic(p,old,mode)
            raise

    def restore(self):
        saved=self.load()
        pending={}
        for key,rec in reversed(list(saved.items())):
            p=Path(key)
            try:
                if not self.safe(p):
                    raise ValueError("chemin non modifiable")
                old=base64.b64decode(rec["before"],validate=True) if rec["before"] is not None else None
                now=read(p)
                if old==now:
                    continue
                if now is None or digest(now)!=rec["after"]:
                    raise ValueError("fichier changé depuis")
                if old is None:
                    p.unlink()
                else:
                    self.atomic(p,old,rec["mode"])
            except (OSError,ValueError) as exc:
                pending[key]=rec
                print("Conservé :",p,exc)
        if pending:
            self.save(pending)
        else:
            self.journal.unlink(missing_ok=True)
        return not pending


def desktop_path():
    try:
        p=subprocess.check_output(["xdg-user-dir","DESKTOP"],text=True,timeout=5).strip()
        folder=Path(p)
        if folder.is_absolute() and folder!=Path.home():
            return folder
    except (OSError,subprocess.SubprocessError):
        pass
    return None


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",nargs="?",choices=("diagnostic","retour"),default=None)
    args=parser.parse_args()
    if os.getuid()==0:
        raise RuntimeError("Lancer sans sudo.")
    installer=Installer()
    if args.action=="diagnostic":
        installer.prepare(desktop_path())
        for p in installer.plan:
            print("À modifier :",p)
        print("Diagnostic seul ; aucun fichier modifié.")
        return
    if not installer.safe(installer.journal) or not installer.safe(installer.state/"verrou"):
        raise RuntimeError("Sauvegarde inaccessible.")
    installer.state.mkdir(mode=0o700,parents=True,exist_ok=True)
    with (installer.state/"verrou").open("a") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        if args.action=="retour":
            ok=installer.restore()
            print("Retour terminé." if ok else "Retour partiel : fichiers modifiés depuis préservés.")
            return
        installer.prepare(desktop_path())
        for p in installer.plan:
            print("Logo pigHub :",p)
        installer.commit()
        print(f"pigHub Signature : {len(installer.plan)} fichier(s) actualisé(s).")
        print("Ferme et rouvre pigHub. Déconnecte/reconnecte la session si le panneau garde l'ancien logo en cache.")
        print("Sauvegarde :",installer.journal)
        print("Aucun thème, autre logo, compte, ni disposition du panneau modifié.")


if __name__=="__main__":
    try:
        main()
    except Exception as exc:
        sys.exit("pigHub Logo — "+str(exc))

