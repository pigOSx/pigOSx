#!/bin/sh
set -eu
cd "$(dirname "$0")"
stage="$(mktemp -d)"
chmod 755 "$stage"
trap 'rm -rf "$stage"' EXIT HUP INT TERM
mkdir -p "$stage/DEBIAN" "$stage/usr/bin" "$stage/usr/lib/pigfiledialog" "$stage/usr/share/applications" "$stage/usr/share/icons/hicolor/scalable/apps" "$stage/usr/share/xdg-desktop-portal/portals" "$stage/usr/share/dbus-1/services" build
install -m 644 packaging/control "$stage/DEBIAN/control"
install -m 755 packaging/pigfiledialog "$stage/usr/bin/pigfiledialog"
install -m 644 src/*.py "$stage/usr/lib/pigfiledialog/"
mkdir -p "$stage/usr/lib/python3/dist-packages/pigfiledialog_ui"
for f in __init__.py api.py core.py dialog.py; do
    install -m 644 "src/$f" "$stage/usr/lib/python3/dist-packages/pigfiledialog_ui/"
done
install -m 644 packaging/pigfiledialog.desktop "$stage/usr/share/applications/"
install -m 644 assets/pigfiledialog.svg "$stage/usr/share/icons/hicolor/scalable/apps/"
install -m 644 packaging/pigfiledialog.portal "$stage/usr/share/xdg-desktop-portal/portals/"
install -m 644 packaging/org.freedesktop.impl.portal.desktop.pigfiledialog.service "$stage/usr/share/dbus-1/services/"
export SOURCE_DATE_EPOCH="${SOURCE_DATE_EPOCH:-0}"
find "$stage" -exec touch -h -d "@$SOURCE_DATE_EPOCH" {} +
version="$(sed -n 's/^Version: //p' packaging/control)"
dpkg-deb --root-owner-group --build "$stage" "build/pigfiledialog_${version}_all.deb"
