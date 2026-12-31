#!/usr/bin/env python3
"""Build a signed APT repository from an explicitly selected package channel.

Does not create, discover, import, upload, or expose a private signing key.
"""
import argparse
from datetime import datetime, timedelta, timezone
from email.utils import format_datetime
import gzip
import hashlib
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def gpg(*args, **kwargs):
    return subprocess.run(["gpg","--batch","--no-tty",*args],check=True,**kwargs)

def build(packages, out, fingerprint, channel, fleet_version=None):
    if not re.fullmatch(r"[A-Fa-f0-9]{40,64}", fingerprint):
        raise ValueError("Use the full trusted OpenPGP fingerprint")
    if out.exists():
        raise ValueError("Output path already exists")
    if channel not in ("pilot","stable") or packages.name!=channel:
        raise ValueError("Package channel mismatch")
    if channel == "stable" and not fleet_version:
        raise ValueError("A stable release requires a new monotonically increasing fleet version")
    if channel == "pilot" and fleet_version:
        raise ValueError("Fleet installation is not available for pilots")
    debs=sorted(packages.glob("*.deb"))
    if not debs:
        raise ValueError("No packages to publish")
    gpg("--list-secret-keys",fingerprint,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent,prefix=".apt-build-") as work:
        if channel == "stable":
            from build_fleet_bundle import build as build_fleet
            debs.append(build_fleet(packages, Path(work)/"suite", fleet_version))
        root=Path(work)/"repository"
        root.mkdir()
        entries=[]
        seen=set()
        for deb in debs:
            if deb.is_symlink() or not deb.is_file() or not re.fullmatch(r"[a-zA-Z0-9_.+~-]+\.deb",deb.name):
                raise ValueError("Invalid package filename")
            control=subprocess.check_output(["dpkg-deb","-f",str(deb)],text=True).rstrip()
            fields=dict(re.findall(r"^([\w-]+):\s*([^\n]*)",control,re.M))
            name=fields.get("Package","")
            version=fields.get("Version","")
            arch=fields.get("Architecture","")
            if not re.fullmatch(r"[a-z0-9][a-z0-9+.-]+",name) or arch not in ("all","amd64") or not version or set(fields)&{"Filename","Size","MD5sum","SHA1","SHA256","SHA512"}:
                raise ValueError("Invalid package control metadata")
            if (name,version,arch) in seen:
                raise ValueError("Duplicate package version")
            seen.add((name,version,arch))
            relative=f"pool/main/{name}/{deb.name}"
            dest=root/relative
            dest.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(deb,dest)
            entries.append(control+f"\nFilename: {relative}\nSize: {dest.stat().st_size}\nSHA256: {sha(dest)}\n")
        dist=root/"dists"/channel
        index=dist/"main/binary-amd64/Packages"
        index.parent.mkdir(parents=True,exist_ok=True)
        text=("\n".join(entries)+"\n").encode()
        index.write_bytes(text)
        gz=index.with_suffix(".gz")
        gz.write_bytes(gzip.compress(text,mtime=0))
        now=datetime.now(timezone.utc)
        release=dist/"Release"
        release.write_text("\n".join([
            "Origin: pigOSx",
            f"Label: pigOSx {channel}",
            f"Suite: {channel}",
            f"Codename: {channel}",
            "Architectures: amd64",
            "Components: main",
            f"Date: {format_datetime(now,usegmt=True)}",
            f"Valid-Until: {format_datetime(now+timedelta(days=7),usegmt=True)}",
            "Description: pigOSx signed package repository",
            "SHA256:"
        ])+"\n"+"".join(f" {sha(p)} {p.stat().st_size} {p.relative_to(dist)}\n" for p in (index,gz)))
        gpg("--local-user",fingerprint,"--digest-algo","SHA256","--output",str(dist/"InRelease"),"--clearsign",str(release))
        gpg("--local-user",fingerprint,"--digest-algo","SHA256","--armor","--output",str(dist/"Release.gpg"),"--detach-sign",str(release))
        gpg("--verify",str(dist/"Release.gpg"),str(release),stdout=subprocess.DEVNULL)
        gpg("--verify",str(dist/"InRelease"),stdout=subprocess.DEVNULL)
        public=root/"pigosx-archive-keyring.gpg"
        with public.open("wb") as file:
            gpg("--export-options","export-minimal","--export",fingerprint,stdout=file)
        if not public.stat().st_size:
            raise ValueError("No public key exported")
        root.rename(out)
    print(f"Signed {channel} APT repository: {out}")

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--packages",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--fingerprint",required=True)
    p.add_argument("--channel",required=True,choices=("pilot","stable"))
    p.add_argument("--fleet-version", help="New increasing X.Y.Z suite version for a stable release")
    a=p.parse_args()
    build(a.packages.resolve(),a.out.resolve(),a.fingerprint,a.channel,a.fleet_version)
if __name__=="__main__":
    main()
