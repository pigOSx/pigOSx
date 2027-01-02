#!/usr/bin/env python3
"""Build a signed-channel suite metapackage from the exact stable release set.

This package gets authenticated by the APT archive, never by a JSON catalogue.
It is intentionally not built for pilot releases.
"""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile

PACKAGE = "pigosx-suite"
SERVICE = """[Unit]
Description=pigOSx — Installer les nouvelles applications et mises à jour stables
Wants=network-online.target
After=network-online.target
ConditionPathExists=/etc/apt/sources.list.d/pigosx.sources
[Service]
Type=oneshot
ExecStart=/usr/lib/pigosx-suite/sync
TimeoutStartSec=45min
"""
TIMER = """[Unit]
Description=pigOSx — Synchronisation automatique du catalogue stable
[Timer]
OnBootSec=2min
OnCalendar=*-*-* *:00/30:00
RandomizedDelaySec=1min
Persistent=true
[Install]
WantedBy=timers.target
"""
SYNC = """#!/bin/sh
set -eu
export DEBIAN_FRONTEND=noninteractive
# APT verifies signed repositories using the keys provisioned by the installer.
# No unsigned catalogue, remote script, forced reinstall or package removals.
# Refresh only the authenticated pigOSx source. An unrelated repository (e.g.
# a browser provider) must not prevent the distribution of pigOSx releases.
# Preserve the other package indexes for ordinary dependency resolution.
/usr/bin/apt-get -o Dir::Etc::sourcelist=/etc/apt/sources.list.d/pigosx.sources -o Dir::Etc::sourceparts=- -o APT::Get::List-Cleanup=0 -o APT::Update::Error-Mode=any -o Acquire::Retries=2 -o DPkg::Lock::Timeout=60 update
/usr/bin/apt-get -o DPkg::Lock::Timeout=60 -o Dpkg::Options::=--force-confdef -o Dpkg::Options::=--force-confold --no-remove --no-install-recommends -y install pigosx-suite
"""
POSTINST = """#!/bin/sh
set -e
if [ "$1" = configure ] && [ -d /run/systemd/system ]; then
    systemctl daemon-reload
    # Preserve a deliberately disabled timer during subsequent upgrades.
    if [ -z "${2:-}" ]; then
        systemctl enable --now pigosx-suite-sync.timer || echo "pigOSx : vérifier le service de synchronisation" >&2
    else
        systemctl try-restart pigosx-suite-sync.timer || true
    fi
fi
"""
PRERM = """#!/bin/sh
set -e
if [ "$1" = remove ] && [ -d /run/systemd/system ]; then
    systemctl disable --now pigosx-suite-sync.timer || true
fi
"""
POSTRM = """#!/bin/sh
set -e
if [ -d /run/systemd/system ]; then systemctl daemon-reload || true; fi
"""

def field(path, name):
    return subprocess.check_output(["dpkg-deb", "-f", str(path), name], text=True).strip()

def dependencies(stable):
    stable = Path(stable)
    if stable.name != "stable" or not stable.is_dir():
        raise ValueError("A stable package directory is required")
    result = {}
    for deb in sorted(stable.glob("*.deb")):
        if deb.is_symlink() or not deb.is_file():
            raise ValueError("Invalid archive")
        name, version, arch = [field(deb, key) for key in ("Package", "Version", "Architecture")]
        if not re.fullmatch(r"pig[a-z0-9+.-]+", name) or name == PACKAGE:
            raise ValueError("Unexpected package in the stable set: " + name)
        if not re.fullmatch(r"[0-9][0-9A-Za-z.+:~\-]*", version) or arch not in ("all", "amd64"):
            raise ValueError("Invalid package metadata")
        if name in result:
            raise ValueError("Duplicate stable package: " + name)
        result[name] = version
    if not result:
        raise ValueError("Refusing to build an empty suite")
    return result

def write(root, path, text, mode=0o644):
    target = root / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")
    target.chmod(mode)

def build(stable, destination, version):
    if not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", version):
        raise ValueError("Use a monotonically increasing release number X.Y.Z")
    packages = dependencies(stable)
    out = Path(destination)
    out.mkdir(parents=True, exist_ok=True)
    destination = out / f"{PACKAGE}_{version}_all.deb"
    if destination.exists():
        raise ValueError("Do not overwrite a release")
    with tempfile.TemporaryDirectory() as work:
        root = Path(work)
        root.chmod(0o755)
        deps = ", ".join(f"{p} (>= {v})" for p, v in packages.items())
        write(root, "DEBIAN/control", f"""Package: {PACKAGE}
Version: {version}
Architecture: all
Section: metapackages
Priority: optional
Maintainer: pigOSx <contact@pigosx.invalid>
Depends: systemd, python3, python3-gi, {deps}
Description: Ensemble des applications stables pigOSx
 Installe et actualise automatiquement les applications du canal stable.
 La nouvelle version du paquet collectif fait installer les nouvelles dépendances.
""")
        write(root, "usr/lib/pigosx-suite/sync", SYNC, 0o755)
        write(root, "usr/lib/systemd/system/pigosx-suite-sync.service", SERVICE)
        write(root, "usr/lib/systemd/system/pigosx-suite-sync.timer", TIMER)
        # Legacy locally installed pigWord is eligible immediately; the other
        # applications are eligible only in the authenticated stable package set.
        office = ["pigword"] + [p for p in ("pigexcel", "pigslides", "pigpdf") if p in packages]
        write(root, "usr/lib/pigosx-suite/office-apps.json", json.dumps(office) + "\n")
        write(root, "usr/lib/pigosx-suite/office-defaults.py",
              Path(__file__).with_name("office_defaults.py").read_text(), 0o755)
        write(root, "etc/xdg/autostart/pigosx-office-defaults.desktop", """[Desktop Entry]
Type=Application
Name=pigOSx — applications bureautiques par défaut
Exec=/usr/bin/python3 /usr/lib/pigosx-suite/office-defaults.py
NoDisplay=true
Terminal=false
""")
        write(root, "usr/lib/systemd/user/pigosx-office-defaults.service", """[Unit]
Description=pigOSx — associations bureautiques
[Service]
Type=oneshot
Environment=XDG_CURRENT_DESKTOP=X-Cinnamon
ExecStart=/usr/bin/python3 /usr/lib/pigosx-suite/office-defaults.py
""")
        write(root, "usr/lib/systemd/user/pigosx-office-defaults.timer", """[Unit]
Description=pigOSx — vérifier les nouvelles applications bureautiques
[Timer]
OnStartupSec=2min
OnUnitInactiveSec=15min
[Install]
WantedBy=timers.target
""")
        wants = root / "usr/lib/systemd/user/timers.target.wants"
        wants.mkdir(parents=True, exist_ok=True)
        (wants / "pigosx-office-defaults.timer").symlink_to("../pigosx-office-defaults.timer")
        for name, script in (("postinst", POSTINST), ("prerm", PRERM), ("postrm", POSTRM)):
            write(root, "DEBIAN/" + name, script, 0o755)
        epoch = int(os.environ.get("SOURCE_DATE_EPOCH", "1798675200"))
        for path in [root, *root.rglob("*")]:
            os.utime(path, (epoch, epoch), follow_symlinks=False)
        subprocess.run(["dpkg-deb", "--root-owner-group", "--build", str(root), str(destination)], check=True)
    return destination

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stable", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--version", required=True)
    args = parser.parse_args()
    build(args.stable, args.out, args.version)

if __name__ == "__main__":
    main()
