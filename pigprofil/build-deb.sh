#!/bin/sh
set -eu
cd "$(dirname "$0")"
stage="$(mktemp -d)"
chmod 755 "$stage"
trap 'rm -rf "$stage"' EXIT HUP INT TERM
mkdir -p "$stage/DEBIAN" "$stage/usr/bin" "$stage/usr/lib/pigprofil" "$stage/usr/share/applications" "$stage/etc/xdg/autostart" build
install -m 644 packaging/control "$stage/DEBIAN/control"
install -m 755 packaging/pigprofil "$stage/usr/bin/pigprofil"
install -m 644 src/core.py src/pigprofil.py src/logo.py "$stage/usr/lib/pigprofil/"
install -m 644 packaging/pigprofil.desktop "$stage/usr/share/applications/pigprofil.desktop"
install -m 644 packaging/pigprofil-first-run.desktop "$stage/etc/xdg/autostart/pigprofil-first-run.desktop"
mkdir -p "$stage/usr/share/icons/hicolor/256x256/apps" "$stage/usr/share/icons/hicolor/48x48/apps"
install -m 644 assets/pigprofil.png "$stage/usr/share/icons/hicolor/256x256/apps/pigprofil.png"
install -m 644 assets/pigprofil-48.png "$stage/usr/share/icons/hicolor/48x48/apps/pigprofil.png"
export SOURCE_DATE_EPOCH="${SOURCE_DATE_EPOCH:-0}"
find "$stage" -exec touch -h -d "@$SOURCE_DATE_EPOCH" {} +
version="$(sed -n 's/^Version: //p' packaging/control)"
dpkg-deb --root-owner-group --build "$stage" "build/pigprofil_${version}_all.deb"
