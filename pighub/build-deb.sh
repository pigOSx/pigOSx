#!/bin/sh
set -eu
cd "$(dirname "$0")"
stage="$(mktemp -d)"
chmod 755 "$stage"
trap 'rm -rf "$stage"' EXIT HUP INT TERM
mkdir -p "$stage/DEBIAN" "$stage/usr/bin" "$stage/usr/lib/pighub-central" "$stage/usr/share/applications" "$stage/usr/share/icons/hicolor/scalable/apps" build
install -m 644 packaging/control "$stage/DEBIAN/control"
install -m 755 packaging/pighub-central "$stage/usr/bin/pighub-central"
install -m 644 src/app.py src/core.py src/integrate.py src/pig_catalogue.py src/icon_migrate.py "$stage/usr/lib/pighub-central/"
install -m 644 src/managed_icons.py "$stage/usr/lib/pighub-central/"
install -m 644 install/pigHub-Icones-2.0.py "$stage/usr/lib/pighub-central/dynamic_icons.py"
install -m 644 catalogue-bootstrap.json "$stage/usr/lib/pighub-central/catalogue.json"
install -m 644 packaging/pighub-central.desktop "$stage/usr/share/applications/"
install -m 644 assets/pighub-central.svg "$stage/usr/share/icons/hicolor/scalable/apps/"
install -Dm644 assets/pighub.png "$stage/usr/share/pighub-central/pighub.png"
mkdir -p "$stage/usr/share/pighub-central/icon-bank"
python3 - "$stage/usr/share/pighub-central/icon-bank" <<'PYBANK'
import base64,json,re,sys
from pathlib import Path
bank=json.loads(Path("assets/icon-bank.json").read_text())
for name,value in bank.items():
    if not re.fullmatch(r"(?:pig[a-z0-9]+|nemo)\.png",name):raise ValueError(name)
    raw=base64.b64decode(value,validate=True)
    if not raw.startswith(b"\x89PNG\r\n\x1a\n"):raise ValueError(name)
    (Path(sys.argv[1])/name).write_bytes(raw)
PYBANK
install -Dm644 assets/pighub.png "$stage/usr/share/icons/hicolor/256x256/apps/pighub.png"
mkdir -p "$stage/usr/lib/systemd/user/timers.target.wants"
cat > "$stage/usr/lib/systemd/user/pighub-icon.service" <<'UNIT'
[Unit]
Description=pigHub — actualisation locale de l’icône et notifications
[Service]
Type=oneshot
ExecStart=/usr/bin/python3 /usr/lib/pighub-central/icon_migrate.py
ExecStart=/usr/bin/python3 /usr/lib/pighub-central/managed_icons.py
TimeoutStartSec=180
UNIT
cat > "$stage/usr/lib/systemd/user/pighub-icon.timer" <<'UNIT'
[Unit]
Description=pigHub — actualisation de la session
[Timer]
OnStartupSec=15s
OnUnitActiveSec=15min
OnCalendar=*-*-* 00:00:00
Persistent=true
AccuracySec=15s
[Install]
WantedBy=timers.target
UNIT
ln -s ../pighub-icon.timer "$stage/usr/lib/systemd/user/timers.target.wants/pighub-icon.timer"
cat > "$stage/DEBIAN/postinst" <<'SCRIPT'
#!/bin/sh
set -eu
[ "$1" = configure ] || exit 0
for d in /run/user/[0-9]*; do
    [ -S "$d/bus" ] || continue
    uid="${d##*/}"
    case "$uid" in *[!0-9]*|'') continue ;; esac
    [ "$uid" -ge 1000 ] || continue
    [ "$(stat -c %u "$d")" = "$uid" ] || continue
    name="$(getent passwd "$uid" | cut -d: -f1)"
    [ -n "$name" ] || continue
    runuser -u "$name" -- env XDG_RUNTIME_DIR="$d" DBUS_SESSION_BUS_ADDRESS="unix:path=$d/bus" systemctl --user daemon-reload || continue
    runuser -u "$name" -- env XDG_RUNTIME_DIR="$d" DBUS_SESSION_BUS_ADDRESS="unix:path=$d/bus" systemctl --user restart --no-block pighub-icon.timer || true
    runuser -u "$name" -- env XDG_RUNTIME_DIR="$d" DBUS_SESSION_BUS_ADDRESS="unix:path=$d/bus" systemctl --user start --no-block pighub-icon.service || true
done
SCRIPT
chmod 755 "$stage/DEBIAN/postinst"
export SOURCE_DATE_EPOCH="${SOURCE_DATE_EPOCH:-0}"
find "$stage" -exec touch -h -d "@$SOURCE_DATE_EPOCH" {} +
version="$(sed -n 's/^Version: //p' packaging/control)"
dpkg-deb --root-owner-group --build "$stage" "build/pighub-central_${version}_all.deb"

