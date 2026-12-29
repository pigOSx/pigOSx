"""Publish a CI-built pilot package immutably, for registered pilot recipes."""
import argparse
import hashlib
from pathlib import Path
import re
import shutil
from build_packages import ROOT, recipes, field

def publish(root,artifact,app_id):
    recipe=next((x for x in recipes(root) if x["id"]==app_id),None)
    if not recipe or recipe["channel"]!="pilot":raise ValueError("A pilot recipe is required")
    source=root/recipe["source"]
    version=re.search(r"^Version: (\S+)$",(source/"packaging/control").read_text(),re.M).group(1)
    matches=[p for p in (artifact/"pilot").glob("*.deb") if field(p,"Package")==recipe["package"] and field(p,"Version")==version]
    if len(matches)!=1:raise ValueError("Exactly one tested artifact must match")
    built=matches[0]
    target=source/"pilot"/built.name;target.parent.mkdir(exist_ok=True)
    if target.exists() and target.read_bytes()!=built.read_bytes():
        raise ValueError("Version already published with different bytes. Increment the version; never rewrite a published package.")
    if not target.exists():shutil.copyfile(built,target)
    sums="".join(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.name}\n" for p in sorted(target.parent.glob("*.deb")))
    (target.parent/"SHA256SUMS").write_text(sums)
    print("Validated pilot published:",target.relative_to(root))
    return target

def publish_all(root, artifact):
    """Publish every registered pilot, not stable packages or unknown artifacts."""
    results=[]
    for recipe in recipes(root):
        if recipe["channel"]=="pilot":
            results.append(publish(root,artifact,recipe["id"]))
    return results

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--packages",type=Path,required=True)
    mode=p.add_mutually_exclusive_group(required=True)
    mode.add_argument("--id")
    mode.add_argument("--all",action="store_true")
    args=p.parse_args()
    if args.all:
        publish_all(ROOT,args.packages.resolve())
    else:
        publish(ROOT,args.packages.resolve(),args.id)
