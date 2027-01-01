#!/bin/sh
set -eu
cd "$(dirname "$0")"
stage="$(mktemp -d)"
chmod 755 "$stage"
trap 'rm -rf "$stage"' EXIT HUP INT TERM
mkdir -p "$stage/DEBIAN" "$stage/usr/bin" "$stage/usr/share/pigmeteo" "$stage/usr/share/applications" "$stage/etc/xdg/autostart" "$stage/usr/share/doc/pigmeteo" build
install -m 644 packaging/control "$stage/DEBIAN/control"
install -m 755 packaging/pigmeteo "$stage/usr/bin/pigmeteo"
install -m 644 src/pigmeteo.py src/index.html src/style.css src/app.js src/ipm-logo.png "$stage/usr/share/pigmeteo/"
install -m 644 packaging/pigmeteo.desktop "$stage/usr/share/applications/"
install -m 644 packaging/pigmeteo-desktop-autostart.desktop "$stage/etc/xdg/autostart/"
install -m 644 README.md "$stage/usr/share/doc/pigmeteo/README.md"
for n in 32 48 64 128 256; do
  dir="$stage/usr/share/icons/hicolor/${n}x${n}/apps"
  mkdir -p "$dir"
  name="pigmeteo-${n}.png"
  [ "$n" != 256 ] || name="pigmeteo.png"
  install -m 644 "assets/$name" "$dir/pigmeteo.png"
done
export SOURCE_DATE_EPOCH="${SOURCE_DATE_EPOCH:-0}"
find "$stage" -exec touch -h -d "@$SOURCE_DATE_EPOCH" {} +
version="$(sed -n 's/^Version: //p' packaging/control)"
dpkg-deb --root-owner-group --build "$stage" "build/pigmeteo_${version}_all.deb"
