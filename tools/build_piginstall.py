#!/usr/bin/env python3
"""Construire un unique fichier Python pilote à partir de paquets déjà validés."""
import argparse
import base64
import hashlib
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "piginstall"))
from pigInstall import PACKAGE_RE, PACKAGE_NAMES, manifest_rows


def build(packages, output):
    expected = {}
    for line in (packages / "SHA256SUMS").read_text().splitlines():
        if not line.strip():
            continue
        match = re.fullmatch(r"([0-9a-f]{64})\s+[ *]?([^/\s]+)", line.strip())
        if not match or not PACKAGE_RE.fullmatch(match[2]) or match[2] in expected:
            raise ValueError(f"Ligne SHA256SUMS inattendue : {line}")
        expected[match[2]] = match[1]
    if set(expected) != {p.name for p in packages.glob("*.deb")}:
        raise ValueError("Le dossier et SHA256SUMS ne contiennent pas les mêmes fichiers.")
    entries = []
    for filename, digest in sorted(expected.items()):
        data = (packages / filename).read_bytes()
        entries.append({"filename": filename, "sha256": digest,
                        "base64": base64.b64encode(data).decode("ascii")})
    manifest_rows(entries)
    source = (ROOT / "piginstall" / "pigInstall.py").read_text()
    marker = "PAYLOAD = []"
    if source.count(marker) != 1:
        raise ValueError("Marqueur du bundle absent ou ambigu.")
    source = source.replace(marker, "PAYLOAD = " + json.dumps(entries, indent=2))
    compile(source, str(output), "exec")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(source)
    output.chmod(0o644)
    print(f"{output} — {len(entries)} pilotes, {output.stat().st_size} octets")
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--packages", type=Path, default=ROOT / "validated-packages/pilot")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    build(args.packages, args.output)
