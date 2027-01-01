#!/usr/bin/env python3
"""Refresh the expiry of an unchanged, authenticated fleet without rebuilding it."""
import argparse
from datetime import datetime, timedelta, timezone
from email.utils import format_datetime
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def refresh(manifest, previous, output, fingerprint):
    if not re.fullmatch(r"[A-F0-9]{40}", fingerprint):
        raise ValueError("Invalid signing fingerprint")
    if json.loads(manifest.read_text()) != json.loads((previous / "fleet-release.json").read_text()):
        raise ValueError("Only an unchanged fleet can be refreshed")
    if output.exists():
        raise ValueError("Output already exists")

    key = previous / "pigosx-archive-keyring.gpg"
    exported = subprocess.check_output(["gpg", "--batch", "--export-options", "export-minimal",
                                        "--export", fingerprint])
    if not exported or key.read_bytes() != exported:
        raise ValueError("Signing key changed")
    dist = previous / "dists/stable"
    release = dist / "Release"
    subprocess.run(["gpgv", "--keyring", str(key.resolve()), str(dist / "Release.gpg"),
                    str(release)], check=True)
    data = release.read_text(encoding="utf-8")
    if not all(line in data.splitlines() for line in
               ("Origin: pigOSx", "Suite: stable", "Codename: stable")):
        raise ValueError("Unexpected release origin")
    hashes = {}
    in_sha = False
    for line in data.splitlines():
        if line == "SHA256:":
            in_sha = True
            continue
        if in_sha:
            match = re.fullmatch(r" ([0-9a-f]{64}) ([0-9]+) (main/binary-amd64/Packages(?:\.gz)?)", line)
            if not match:
                raise ValueError("Unexpected signed index entry")
            digest, size, name = match.groups()
            hashes[name] = (digest, int(size))
    expected = {"main/binary-amd64/Packages", "main/binary-amd64/Packages.gz"}
    if set(hashes) != expected:
        raise ValueError("Missing signed package index")
    for name, (digest, size) in hashes.items():
        path = dist / name
        if path.is_symlink() or path.stat().st_size != size or sha(path) != digest:
            raise ValueError("Invalid signed package index: " + name)
    # Verify every current package against the authenticated index before copying.
    packages = (dist / "main/binary-amd64/Packages").read_text(encoding="utf-8")
    names = set()
    current_paths = []
    for entry in packages.strip().split("\n\n"):
        fields = dict(re.findall(r"^([A-Za-z0-9-]+): (.*)$", entry, re.M))
        name = fields.get("Filename", "")
        if not re.fullmatch(r"pool/main/[a-z0-9+.-]+/[A-Za-z0-9_.+~-]+\.deb", name):
            raise ValueError("Unsafe package path")
        path = previous / name
        if path.is_symlink() or path.stat().st_size != int(fields["Size"]) or sha(path) != fields["SHA256"]:
            raise ValueError("Invalid published package: " + name)
        names.add(fields["Package"])
        current_paths.append(name)
    if names != set(json.loads(manifest.read_text())["packages"]) | {"pigosx-suite"}:
        raise ValueError("Signed package set does not match manifest")

    output.mkdir()
    for name in current_paths:
        target = output / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(previous / name, target)
    shutil.copytree(previous / "dists", output / "dists")
    shutil.copyfile(key, output / key.name)
    target = output / "dists/stable"
    now = datetime.now(timezone.utc)
    for field, stamp in (("Date", now), ("Valid-Until", now + timedelta(days=7))):
        data, count = re.subn(r"^" + field + r": .*$", field + ": " + format_datetime(stamp, usegmt=True), data, flags=re.M)
        if count != 1:
            raise ValueError("Malformed release date")
    (target / "Release").write_text(data, encoding="utf-8")
    for name in ("InRelease", "Release.gpg"):
        (target / name).unlink()
    for args in (["--output", str(target / "InRelease"), "--clearsign", str(target / "Release")],
                 ["--armor", "--output", str(target / "Release.gpg"), "--detach-sign", str(target / "Release")]):
        subprocess.run(["gpg", "--batch", "--local-user", fingerprint, "--digest-algo", "SHA256", *args], check=True)
    subprocess.run(["gpgv", "--keyring", str(key.resolve()), str(target / "InRelease")], check=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("previous", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("fingerprint")
    args = parser.parse_args()
    refresh(args.manifest, args.previous, args.output, args.fingerprint)
