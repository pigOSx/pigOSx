#!/usr/bin/env python3
"""Reconstruit l'installateur autonome de pigStyle 3.4.2 à partir des sources locales."""
import argparse,base64,hashlib,io,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parent
ap=argparse.ArgumentParser(description=__doc__)
ap.add_argument("--out",type=Path,default=ROOT/"build"/"pigStyle-3.4.2-Fonds.py")
args=ap.parse_args()
files={n:(ROOT/"src"/n).read_bytes() for n in ("patchstyle.py","pigwallpapers.py")}
for p in sorted((ROOT/"wallpapers").glob("*.jpg")):files["wallpapers/"+p.name]=p.read_bytes()
assert set(files)=={"patchstyle.py","pigwallpapers.py",*(f"wallpapers/{n}.jpg" for n in ("Glass","Pearl","Midnight","Fusion"))}
bio=io.BytesIO()
with zipfile.ZipFile(bio,"w",compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
    for name,data in files.items():
        entry=zipfile.ZipInfo(name,(2026,12,27,21,6,16))
        entry.create_system=3
        entry.external_attr=0o600<<16
        z.writestr(entry,data,compress_type=zipfile.ZIP_DEFLATED,compresslevel=6)
blob=bio.getvalue()
sha=lambda b:hashlib.sha256(b).hexdigest()
raw=(ROOT/"src"/"installer.py").read_text()
payload="BUNDLE_HASH="+repr(sha(blob))+"\nHASHES="+repr({n:sha(b) for n,b in files.items()})+"\nBUNDLE="+repr(base64.b64encode(blob).decode())+"\n"
output=raw.replace("# PAYLOAD",payload)
compile(output,str(args.out),"exec")
args.out.parent.mkdir(parents=True,exist_ok=True)
args.out.write_text(output)
print(args.out,sha(output.encode()))
