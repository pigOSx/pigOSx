#!/bin/sh
set -eu
cd "$(dirname "$0")"
stage="$(mktemp -d)"
chmod 755 "$stage"
trap 'rm -rf "$stage"' EXIT HUP INT TERM
mkdir -p "$stage/DEBIAN" "$stage/usr/bin" "$stage/usr/lib/pighub-central" "$stage/usr/share/applications" "$stage/usr/share/icons/hicolor/scalable/apps" build
install -m 644 packaging/control "$stage/DEBIAN/control"
install -m 755 packaging/pighub-central "$stage/usr/bin/pighub-central"
install -m 644 src/*.py "$stage/usr/lib/pighub-central/"
install -m 644 catalogue-bootstrap.json "$stage/usr/lib/pighub-central/catalogue.json"
install -m 644 packaging/pighub-central.desktop "$stage/usr/share/applications/"
install -m 644 assets/pighub-central.svg "$stage/usr/share/icons/hicolor/scalable/apps/"
export SOURCE_DATE_EPOCH="${SOURCE_DATE_EPOCH:-0}"
find "$stage" -exec touch -h -d "@$SOURCE_DATE_EPOCH" {} +
version="$(sed -n 's/^Version: //p' packaging/control)"
dpkg-deb --root-owner-group --build "$stage" "build/pighub-central_${version}_all.deb"
