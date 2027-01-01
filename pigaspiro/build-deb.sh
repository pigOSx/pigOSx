#!/bin/sh
set -eu
cd "$(dirname "$0")"
stage="$(mktemp -d)"
chmod 755 "$stage"
trap 'rm -rf "$stage"' EXIT HUP INT TERM
mkdir -p build
install -Dm644 packaging/control "$stage/DEBIAN/control"
install -Dm755 packaging/pigaspiro "$stage/usr/bin/pigaspiro"
install -Dm644 src/engine.py "$stage/usr/lib/pigaspiro/engine.py"
install -Dm644 src/app.py "$stage/usr/lib/pigaspiro/app.py"
install -Dm644 packaging/pigaspiro.desktop "$stage/usr/share/applications/pigaspiro.desktop"
install -Dm644 assets/pigaspiro.png "$stage/usr/share/icons/hicolor/512x512/apps/pigaspiro.png"
if command -v desktop-file-validate >/dev/null; then desktop-file-validate packaging/pigaspiro.desktop; fi
export SOURCE_DATE_EPOCH="${SOURCE_DATE_EPOCH:-1798761600}"
find "$stage" -exec touch -h -d "@$SOURCE_DATE_EPOCH" {} +
version="$(sed -n 's/^Version: //p' packaging/control)"
dpkg-deb --root-owner-group --build "$stage" "build/pigaspiro_${version}_all.deb"
