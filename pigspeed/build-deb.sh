#!/bin/sh
set -eu
cd "$(dirname "$0")"
stage="$(mktemp -d)"
chmod 755 "$stage"
trap 'rm -rf "$stage"' EXIT HUP INT TERM
mkdir -p "$stage/DEBIAN" "$stage/usr/bin" "$stage/usr/lib/pigspeed" "$stage/usr/share/applications" build
install -m 644 packaging/control "$stage/DEBIAN/control"
install -m 755 packaging/pigspeed "$stage/usr/bin/pigspeed"
install -m 644 src/main.py "$stage/usr/lib/pigspeed/main.py"
install -m 644 packaging/pigspeed.desktop "$stage/usr/share/applications/"
for n in 32 48 64 128 256; do
  dir="$stage/usr/share/icons/hicolor/${n}x${n}/apps"
  mkdir -p "$dir"
  install -m 644 "assets/${n}x${n}/pigspeed.png" "$dir/pigspeed.png"
done
export SOURCE_DATE_EPOCH="${SOURCE_DATE_EPOCH:-0}"
find "$stage" -exec touch -h -d "@$SOURCE_DATE_EPOCH" {} +
version="$(sed -n 's/^Version: //p' packaging/control)"
dpkg-deb --root-owner-group --build "$stage" "build/pigspeed_${version}_all.deb"
