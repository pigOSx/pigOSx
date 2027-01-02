"""Install the official portable PdfCraft engine only when needed."""
import hashlib
import os
import platform
import re
import shutil
import subprocess
import tarfile
import tempfile
import urllib.parse
import urllib.request
from pathlib import Path

VERSION = "0.23.2"
RELEASE = f"https://github.com/storytold/pdfcraft/releases/download/v{VERSION}/"
PINNED = {"x86_64": "82285d45bd9ca450ac4531328d45bb25f1a6063ce9a8ef3e80ca76578ea4857e", "aarch64": "77a7de0e073891b60b47f114aca292762fcd98e78b4cdb4eb06fa742284ef5f3"}
MAX_DOWNLOAD = 1024**3
MAX_EXPANDED = 3 * 1024**3

def download(name, target, limit):
    request = urllib.request.Request(RELEASE + name, headers={"User-Agent": "pigPDF/1.3.0"})
    with urllib.request.urlopen(request, timeout=60) as response:
        url = urllib.parse.urlparse(response.geturl())
        if url.scheme != "https" or url.hostname not in (
            "github.com", "release-assets.githubusercontent.com", "objects.githubusercontent.com"
        ):
            raise RuntimeError("Redirection du téléchargement inattendue.")
        total = 0
        h = hashlib.sha256()
        with target.open("wb") as out:
            while True:
                chunk = response.read(1024 * 1024)
                if not chunk:
                    break
                total += len(chunk)
                if total > limit:
                    raise RuntimeError("Téléchargement trop volumineux.")
                h.update(chunk)
                out.write(chunk)
    return h.hexdigest()

def checksum(manifest, name):
    matches = []
    for line in manifest.read_text(encoding="utf-8").splitlines():
        m = re.fullmatch(r"([0-9a-fA-F]{64})\s+\*?(.+?)\s*", line)
        if m and m[2] in (name, "./"+name):
            matches.append(m[1].lower())
    if len(matches) != 1:
        raise RuntimeError("Empreinte SHA-256 officielle absente ou ambiguë.")
    return matches[0]

def usable(path):
    return path.is_file() and os.access(path, os.X_OK)

def ensure(data):
    existing = shutil.which("pdfcraft") or ("/usr/bin/pdfcraft" if usable(Path("/usr/bin/pdfcraft")) else None)
    if existing:
        print("PdfCraft déjà installé :", existing, flush=True)
        return existing
    parent = data / "pigPDF" / "engine"
    target = parent / VERSION
    binary = target / "bin" / "pdfcraft"
    if not parent.resolve().is_relative_to(Path.home().resolve()) or target.is_symlink():
        raise RuntimeError("Dossier moteur inattendu.")
    if usable(binary):
        print("Moteur officiel local déjà installé.", flush=True)
        return str(binary)
    if target.exists():
        raise RuntimeError("Dossier moteur incomplet : " + str(target) + ". Vérification nécessaire.")
    arch = {"x86_64": "x86_64", "amd64": "x86_64", "aarch64": "aarch64", "arm64": "aarch64"}.get(platform.machine().lower())
    if not arch:
        raise RuntimeError("Architecture non prise en charge par cet installateur.")
    name = f"pdfcraft-{VERSION}-linux-{arch}.tar.gz"
    print(f"PdfCraft absent : téléchargement officiel du moteur {VERSION} ({arch}), sans sudo.", flush=True)
    parent.mkdir(parents=True, exist_ok=True)
    try:
        with tempfile.TemporaryDirectory(prefix=".download-", dir=parent) as tmp:
            stage = Path(tmp)
            sums = stage / "SHA256SUMS.txt"
            archive = stage / name
            download("SHA256SUMS.txt", sums, 256*1024)
            expected = checksum(sums, name)
            if expected != PINNED[arch]:
                raise RuntimeError("Empreinte officielle différente de celle fixée par pigOSx.")
            digest = download(name, archive, MAX_DOWNLOAD)
            if digest != expected:
                raise RuntimeError("Empreinte SHA-256 incorrecte : installation annulée.")
            print("Empreinte SHA-256 vérifiée. Installation du moteur…", flush=True)
            out = stage / "unpacked"
            out.mkdir()
            with tarfile.open(archive, "r:gz") as tar:
                members = []
                size = 0
                for member in tar:
                    size += member.size
                    if size > MAX_EXPANDED or len(members) >= 100000:
                        raise RuntimeError("Archive trop volumineuse.")
                    members.append(member)
                tar.extractall(out, members=members, filter="data")
            roots = [p.parent.parent for p in out.rglob("bin/pdfcraft") if usable(p) and p.resolve().is_relative_to(out.resolve())]
            if len(roots) != 1:
                raise RuntimeError("Moteur introuvable dans l’archive officielle.")
            root = roots[0]
            exe = root / "bin" / "pdfcraft"
            check = subprocess.run([str(exe), "--version"], capture_output=True, text=True, timeout=30)
            if check.returncode or VERSION not in check.stdout + check.stderr:
                raise RuntimeError("Le moteur officiel n’a pas démarré : " + (check.stderr or check.stdout)[-400:])
            root.rename(target)
    except Exception as e:
        raise RuntimeError(f"Installation du moteur impossible : {e}. Vérifiez la connexion Internet ou installez PdfCraft officiel.") from e
    print("Moteur PdfCraft officiel installé dans :", target, flush=True)
    return str(binary)
