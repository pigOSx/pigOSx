#!/bin/sh
set -eu
cd "$(dirname "$0")"
stage="$(mktemp -d)"
chmod 755 "$stage"
trap 'rm -rf "$stage"' EXIT HUP INT TERM
mkdir -p "$stage/DEBIAN" "$stage/usr/bin" "$stage/usr/lib/pigvpn/assets" "$stage/usr/share/applications" "$stage/usr/share/icons/hicolor/scalable/apps" "$stage/etc/xdg/autostart" build
install -m 644 packaging/control "$stage/DEBIAN/control"
install -m 755 packaging/pigvpn "$stage/usr/bin/pigvpn"
install -m 644 src/main.py src/backend.py src/providers.json "$stage/usr/lib/pigvpn/"
install -m 755 src/setup-windscribe.sh "$stage/usr/lib/pigvpn/"
install -m 644 packaging/pigvpn.desktop "$stage/usr/share/applications/"
install -m 644 packaging/pigvpn-tray.desktop "$stage/etc/xdg/autostart/"
install -m 644 assets/*.svg "$stage/usr/lib/pigvpn/assets/"
install -m 644 assets/pigvpn.svg "$stage/usr/share/icons/hicolor/scalable/apps/pigvpn.svg"
export SOURCE_DATE_EPOCH="${SOURCE_DATE_EPOCH:-0}"
find "$stage" -exec touch -h -d "@$SOURCE_DATE_EPOCH" {} +
version="$(sed -n 's/^Version: //p' packaging/control)"
dpkg-deb --root-owner-group --build "$stage" "build/pigvpn_${version}_all.deb"
