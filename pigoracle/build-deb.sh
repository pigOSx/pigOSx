#!/bin/sh
set -eu
cd "$(dirname "$0")"
stage="$(mktemp -d)"
trap 'rm -rf "$stage"' EXIT HUP INT TERM
chmod 755 "$stage"
mkdir -p build "$stage/DEBIAN" "$stage/usr/bin" "$stage/usr/lib/pigoracle/src" "$stage/usr/lib/pigoracle/assets"
install -m 644 packaging/control "$stage/DEBIAN/control"
install -m 755 packaging/pigoracle "$stage/usr/bin/pigoracle"
install -m 644 src/*.py "$stage/usr/lib/pigoracle/src/"
install -m 644 assets/*.png "$stage/usr/lib/pigoracle/assets/"
if [ -f assets/cosmic-background.jpg ]; then install -m 644 assets/cosmic-background.jpg "$stage/usr/lib/pigoracle/assets/"; fi
if [ -f assets/ambience.ogg ]; then install -m 644 assets/ambience.ogg "$stage/usr/lib/pigoracle/assets/"; fi
install -Dm644 assets/icon.png "$stage/usr/share/icons/hicolor/256x256/apps/pigoracle.png"
install -Dm644 packaging/pigoracle.desktop "$stage/usr/share/applications/pigoracle.desktop"
install -Dm644 README.md "$stage/usr/share/doc/pigoracle/README.md"
export SOURCE_DATE_EPOCH="${SOURCE_DATE_EPOCH:-1798675200}"
find "$stage" -exec touch -h -d "@$SOURCE_DATE_EPOCH" {} +
version="$(sed -n 's/^Version: //p' packaging/control)"
dpkg-deb --root-owner-group --build "$stage" "build/pigoracle_${version}_all.deb"

