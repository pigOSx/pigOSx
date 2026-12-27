#!/usr/bin/env python3
"""Build explicitly registered packages; never silently promote a pilot."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]

def recipes(root):
    data = json.loads((root / "packages.json").read_text())
    if data.get("schema_version") != 1 or not isinstance(data.get("packages"), list):
        raise ValueError("Invalid package registry")
    seen=set()
    for recipe in data["packages"]:
        if set(recipe) != {"id", "source", "package", "channel"}:
            raise ValueError("Invalid package recipe fields")
        for key in ("id", "source", "package"):
            if not isinstance(recipe[key], str) or not re.fullmatch(r"[a-z][a-z0-9-]+", recipe[key]):
                raise ValueError("Invalid package identifier")
        if recipe["id"] in seen or recipe["channel"] not in ("pilot", "stable"):
            raise ValueError("Duplicate or unknown channel")
        seen.add(recipe["id"])
        yield recipe

def field(deb, name):
    return subprocess.check_output(["dpkg-deb", "-f", str(deb), name], text=True).strip()

def build(root, out, channel=None):
    if out.exists() and any(out.iterdir()):
        raise ValueError("Output directory must be empty")
    out.mkdir(parents=True, exist_ok=True)
    selected=[r for r in recipes(root) if channel is None or r["channel"] == channel]
    if not selected:
        raise ValueError("No packages registered for channel")
    for row in selected:
        app=root / row["source"]
        if not (app / "build-deb.sh").is_file() or not (app / "tests").is_dir():
            raise ValueError("Missing build recipe or tests")
        subprocess.run(["python3","-m","unittest","discover","-s","tests","-v"], cwd=app, check=True)
        subprocess.run(["sh","build-deb.sh"], cwd=app, check=True)
        candidates=list((app / "build").glob("*.deb"))
        candidates=[p for p in candidates if field(p,"Package")==row["package"]]
        # Expected name determined by package control, not by old build files.
        control=(app/"packaging/control").read_text()
        version=re.search(r"^Version:\s*(\S+)$",control,re.M)
        if not version:
            raise ValueError("Missing package version")
        wanted=[p for p in candidates if field(p,"Version")==version.group(1)]
        if len(wanted)!=1:
            raise ValueError("Unexpected package build output")
        deb=wanted[0]
        if field(deb,"Architecture") not in ("all","amd64"):
            raise ValueError("Unsupported architecture")
        first=hashlib.sha256(deb.read_bytes()).digest()
        subprocess.run(["sh","build-deb.sh"], cwd=app, check=True)
        if hashlib.sha256(deb.read_bytes()).digest()!=first:
            raise ValueError("Non-reproducible package")
        target=out / row["channel"] / deb.name
        target.parent.mkdir(exist_ok=True)
        if target.exists():
            raise ValueError("Duplicate output filename")
        shutil.copyfile(deb,target)
    for sub in sorted(out.iterdir()):
        (sub/"SHA256SUMS").write_text("".join(
            f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.name}\n"
            for p in sorted(sub.glob("*.deb"))))
    return selected

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--channel", choices=("pilot","stable"))
    a=parser.parse_args()
    build(ROOT,a.out.resolve(),a.channel)
if __name__=="__main__":
    main()
