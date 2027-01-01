#!/bin/sh
set -eu
cd "$(dirname "$0")"
out="${1:-build}"
case "$out" in /*) ;; *) out="$PWD/$out";; esac
mkdir -p "$out"
root="$(mktemp -d)"
trap 'rm -rf "$root"' EXIT HUP INT TERM
chmod 755 "$root"
install -Dm644 packaging/control "$root/DEBIAN/control"
install -Dm644 assets/pigfirefox.png "$root/usr/share/pigfirefox-icon/pigfirefox.png"
for item in royal-blue royal-pink; do
    install -Dm644 "assets/$item.png" "$root/usr/share/pigfirefox-icon/$item.png"
done
install -Dm755 choose.py "$root/usr/lib/pigfirefox-icon/choose.py"
install -Dm644 packaging/pigfirefox-logo-settings.desktop "$root/usr/share/applications/pigfirefox-logo-settings.desktop"
install -Dm644 assets/pigfirefox.png "$root/usr/share/icons/hicolor/256x256/apps/pigfirefox.png"
install -Dm755 sync.py "$root/usr/lib/pigfirefox-icon/sync.py"
mkdir -p "$root/usr/lib/systemd/user/timers.target.wants"
cat > "$root/usr/lib/systemd/user/pigfirefox-icon.service" <<'UNIT'
[Unit]
Description=pigFirefox — actualisation locale du logo
[Service]
Type=oneshot
ExecStart=/usr/bin/python3 /usr/lib/pigfirefox-icon/sync.py
TimeoutStartSec=90
UNIT
cat > "$root/usr/lib/systemd/user/pigfirefox-icon.timer" <<'UNIT'
[Unit]
Description=pigFirefox — contrôle du logo de la session
[Timer]
OnStartupSec=10s
OnUnitActiveSec=15min
[Install]
WantedBy=timers.target
UNIT
ln -s ../pigfirefox-icon.timer "$root/usr/lib/systemd/user/timers.target.wants/pigfirefox-icon.timer"
cat > "$root/DEBIAN/postinst" <<'SCRIPT'
#!/bin/sh
set -eu
[ "$1" = configure ] || exit 0
# Activate existing user managers without writing to their homes as root.
for d in /run/user/[0-9]*; do
    [ -S "$d/bus" ] || continue
    uid="${d##*/}"
    case "$uid" in *[!0-9]*|'') continue ;; esac
    [ "$uid" -ge 1000 ] || continue
    [ "$(stat -c %u "$d")" = "$uid" ] || continue
    name="$(getent passwd "$uid" | cut -d: -f1)"
    [ -n "$name" ] || continue
    runuser -u "$name" -- env XDG_RUNTIME_DIR="$d" DBUS_SESSION_BUS_ADDRESS="unix:path=$d/bus" systemctl --user daemon-reload || continue
    runuser -u "$name" -- env XDG_RUNTIME_DIR="$d" DBUS_SESSION_BUS_ADDRESS="unix:path=$d/bus" systemctl --user start --no-block pigfirefox-icon.timer pigfirefox-icon.service || true
done
SCRIPT
chmod 755 "$root/DEBIAN/postinst"
export SOURCE_DATE_EPOCH="${SOURCE_DATE_EPOCH:-1798675200}"
find "$root" -exec touch -h -d "@$SOURCE_DATE_EPOCH" {} +
dpkg-deb --root-owner-group --build "$root" "$out/pigfirefox-icon_1.1.0_all.deb"

