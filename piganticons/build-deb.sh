#!/bin/sh
set -eu
cd "$(dirname "$0")"
stage="$(mktemp -d)"
chmod 755 "$stage"
trap 'rm -rf "$stage"' EXIT HUP INT TERM
mkdir -p "$stage/DEBIAN" "$stage/usr/bin" "$stage/usr/lib/piganticons" "$stage/usr/share/applications" "$stage/usr/share/pixmaps" "$stage/etc/xdg/autostart" build
install -m 644 packaging/control "$stage/DEBIAN/control"
install -m 755 packaging/piganticons "$stage/usr/bin/piganticons"
install -m 644 src/*.py src/*.json assets/*.wav assets/piganticons.png "$stage/usr/lib/piganticons/"
install -m 644 packaging/piganticons.desktop "$stage/usr/share/applications/"
install -m 644 packaging/piganticons-migrate.desktop "$stage/etc/xdg/autostart/"
install -m 644 assets/piganticons.png "$stage/usr/share/pixmaps/"
for n in 32 48 64 128 256; do
  dir="$stage/usr/share/icons/hicolor/${n}x${n}/apps"
  mkdir -p "$dir"
  install -m 644 "assets/piganticons-$n.png" "$dir/piganticons.png"
done
export SOURCE_DATE_EPOCH="${SOURCE_DATE_EPOCH:-0}"
find "$stage" -exec touch -h -d "@$SOURCE_DATE_EPOCH" {} +
version="$(sed -n 's/^Version: //p' packaging/control)"
dpkg-deb --root-owner-group --build "$stage" "build/piganticons_${version}_all.deb"
