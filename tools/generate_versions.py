#!/usr/bin/env python3
"""Generate the public read-only version catalogue from tested .deb files."""
import argparse
import datetime
import json
from pathlib import Path
import re
from build_packages import recipes, field, ROOT

def generate(root, packages):
    catalog=json.loads((root/"catalogue.json").read_text())
    rows={a["id"]:dict(a,builds=[]) for a in catalog["applications"]}
    for recipe in recipes(root):
        app=root/recipe["source"]
        meta=json.loads((app/"application.json").read_text())
        required={"name","component","description","publisher","date","changelog"}
        if set(meta)!=required or any(not isinstance(x,str) or not x.strip() or len(x)>2000 for x in meta.values()):
            raise ValueError("Invalid application metadata")
        datetime.date.fromisoformat(meta["date"])
        matches=[p for p in (packages/recipe["channel"]).glob("*.deb") if field(p,"Package")==recipe["package"]]
        if len(matches)!=1:
            raise ValueError("Expected exactly one tested package")
        package=matches[0]
        version=field(package,"Version")
        control=(app/"packaging/control").read_text()
        if not re.search(r"^Version: "+re.escape(version)+r"$",control,re.M):
            raise ValueError("Package version mismatch")
        row=rows.setdefault(recipe["id"],{"id":recipe["id"],"name":meta["name"],"description":meta["description"],"status":"not_published","stable":None,"builds":[]})
        row["builds"].append({"package":recipe["package"],"component":meta["component"],"version":version,"channel":recipe["channel"],"date":meta["date"],"publisher":meta["publisher"],"changelog":meta["changelog"]})
    return {"schema_version":1,"distribution_status":catalog["distribution_status"],"applications":list(rows.values())}

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--packages",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    args=p.parse_args()
    args.out.write_text(json.dumps(generate(ROOT,args.packages),ensure_ascii=False,indent=2)+"\n")
