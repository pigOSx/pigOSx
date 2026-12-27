#!/bin/sh
set -eu
cd "$(dirname "$0")"
stage="$(mktemp -d)"
chmod 755 "$stage"
trap 'rm -rf "$stage"' EXIT HUP INT TERM
mkdir -p "$stage/DEBIAN" "$stage/usr/bin" "$stage/usr/lib/pigprofil" "$stage/usr/share/applications" "$stage/etc/xdg/autostart" build
install -m 644 packaging/control "$stage/DEBIAN/control"
install -m 755 packaging/pigprofil "$stage/usr/bin/pigprofil"
install -m 644 src/core.py src/pigprofil.py "$stage/usr/lib/pigprofil/"
install -m 644 packaging/pigprofil.desktop "$stage/usr/share/applications/pigprofil.desktop"
install -m 644 packaging/pigprofil-first-run.desktop "$stage/etc/xdg/autostart/pigprofil-first-run.desktop"
export SOURCE_DATE_EPOCH="${SOURCE_DATE_EPOCH:-0}"
find "$stage" -exec touch -h -d "@$SOURCE_DATE_EPOCH" {} +
dpkg-deb --root-owner-group --build "$stage" build/pigprofil_0.1.0_all.deb
