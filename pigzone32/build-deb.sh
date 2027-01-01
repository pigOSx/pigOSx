#!/bin/sh
set -eu
cd "$(dirname "$0")"
stage="$(mktemp -d)"
chmod 755 "$stage"
trap 'rm -rf "$stage"' EXIT HUP INT TERM
mkdir -p "$stage/DEBIAN" "$stage/usr/bin" "$stage/usr/lib/pigzone32" "$stage/usr/share/applications" "$stage/usr/share/icons/hicolor/scalable/apps" build
install -m 644 packaging/control "$stage/DEBIAN/control"
install -m 755 packaging/pigzone32 "$stage/usr/bin/pigzone32"
install -m 644 src/*.py "$stage/usr/lib/pigzone32/"
install -m 644 content/bootstrap.json "$stage/usr/lib/pigzone32/live.json"
install -m 644 content/registre.pdf "$stage/usr/lib/pigzone32/registre.pdf"
install -m 644 assets/registre-banniere.webp "$stage/usr/lib/pigzone32/registre-banniere.webp"
install -m 644 assets/registre-embleme.webp "$stage/usr/lib/pigzone32/registre-embleme.webp"
install -m 644 packaging/pigzone32.desktop "$stage/usr/share/applications/"
install -m 644 assets/pigzone32.svg "$stage/usr/share/icons/hicolor/scalable/apps/"
export SOURCE_DATE_EPOCH="${SOURCE_DATE_EPOCH:-0}"
find "$stage" -exec touch -h -d "@$SOURCE_DATE_EPOCH" {} +
version="$(sed -n 's/^Version: //p' packaging/control)"
dpkg-deb --root-owner-group --build "$stage" "build/pigzone32_${version}_all.deb"

