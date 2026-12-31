#!/usr/bin/env python3
"""Validate the explicitly approved fleet, then merge an immutable APT pool."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess

def metadata(path):
    release = json.loads(path.read_text())
    if set(release) != {"version","source_commit","packages"}:
        raise ValueError("Invalid release schema")
    if not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", release["version"]):
        raise ValueError("Invalid version")
    if not re.fullmatch(r"[0-9a-f]{40}", release["source_commit"]):
        raise ValueError("Use an immutable source commit")
    names = release["packages"]
    if not isinstance(names, list) or not names or len(set(names)) != len(names):
        raise ValueError("Empty or duplicate package list")
    if not all(re.fullmatch(r"pig[a-z0-9+.-]+", n) and n != "pigosx-suite" for n in names):
        raise ValueError("Unexpected package")
    return release

def field(path, key):
    return subprocess.check_output(["dpkg-deb","-f",str(path),key],text=True).strip()

def select(manifest, packages, output):
    release=metadata(manifest)
    actual={}
    for path in packages.glob("*.deb"):
        if path.is_symlink() or not path.is_file():
            raise ValueError("Invalid package")
        name=field(path,"Package")
        if name in actual:
            raise ValueError("Duplicate package")
        if field(path,"Architecture") not in ("all","amd64"):
            raise ValueError("Unexpected architecture")
        actual[name]=path
    pending=set(release["packages"])-actual.keys()
    if pending:
        raise ValueError("Missing selected packages: "+", ".join(sorted(pending)))
    output.mkdir(parents=True,exist_ok=False)
    for name in release["packages"]:
        shutil.copyfile(actual[name],output/actual[name].name)

def digest(path):
    return hashlib.sha256(path.read_bytes()).digest()

def compare(a, op, b):
    return subprocess.run(["dpkg","--compare-versions",a,op,b]).returncode==0

def publish(manifest, archive, dest):
    release=metadata(manifest)
    prior=dest/"fleet-release.json"
    if prior.exists():
        old=metadata(prior)
        if compare(release["version"],"lt",old["version"]):
            raise ValueError("Fleet downgrade refused")
        if release["version"]==old["version"] and release!=old:
            raise ValueError("A changed release needs a new version")
    pub=archive/"pigosx-archive-keyring.gpg"
    oldpub=dest/pub.name
    if oldpub.exists() and digest(pub)!=digest(oldpub):
        raise ValueError("Signing key changed; explicit rotation required")
    # Keep every previously published package. An identical version must be immutable.
    historical={}
    for deb in (dest/"pool").rglob("*.deb"):
        ident=(field(deb,"Package"),field(deb,"Version"),field(deb,"Architecture"))
        historical[ident]=deb
    for new in (archive/"pool").rglob("*.deb"):
        target=dest/new.relative_to(archive)
        ident=(field(new,"Package"),field(new,"Version"),field(new,"Architecture"))
        if ident in historical and digest(new)!=digest(historical[ident]):
            raise ValueError("Package changed without version bump: "+str(ident))
        if target.exists() and digest(new)!=digest(target):
            raise ValueError("Immutable pool collision: "+str(target))
        if any(name==ident[0] and compare(ver,"gt",ident[1]) for name,ver,arch in historical):
            raise ValueError("Package downgrade refused: "+ident[0])
    shutil.copytree(archive/"pool",dest/"pool",dirs_exist_ok=True)
    shutil.copytree(archive/"dists",dest/"dists",dirs_exist_ok=True)
    shutil.copyfile(pub,oldpub)
    shutil.copyfile(manifest,prior)

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("mode",choices=("select","publish"))
    p.add_argument("manifest",type=Path)
    p.add_argument("source",type=Path)
    p.add_argument("dest",type=Path)
    a=p.parse_args()
    (select if a.mode=="select" else publish)(a.manifest,a.source,a.dest)
