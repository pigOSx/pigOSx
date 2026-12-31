#!/bin/sh
set -eu
cd "$(dirname "$0")"
out="${1:-build}"
case "$out" in /*) ;; *) out="$PWD/$out";; esac
mkdir -p "$out"
root="$(mktemp -d)"
chmod 755 "$root"
trap 'rm -rf "$root"' EXIT HUP INT TERM
install -Dm644 packaging/control "$root/DEBIAN/control"
install -Dm755 app.py "$root/usr/bin/pigprotect"
mkdir -p "$root/usr/share/icons/hicolor/512x512/apps" "$root/usr/share/applications" "$root/usr/lib/pigprotect" "$root/usr/lib/systemd/system"
base64 -d icon.b64 > "$root/usr/share/icons/hicolor/512x512/apps/pigprotect.png"
cat > "$root/usr/share/applications/pigprotect.desktop" <<'EOF'
[Desktop Entry]
Type=Application
Name=pigProtect
Comment=Antivirus local et mises à jour ClamAV
Exec=/usr/bin/pigprotect
Icon=pigprotect
Terminal=false
Categories=System;Security;
X-PigOSx-Version=0.2.0
EOF
cat > "$root/usr/lib/pigprotect/update-engine" <<'EOF'
#!/bin/sh
set -eu
export DEBIAN_FRONTEND=noninteractive
/usr/bin/apt-get -o DPkg::Lock::Timeout=30 update
/usr/bin/apt-get -o DPkg::Lock::Timeout=30 --no-remove --only-upgrade --no-install-recommends -y install clamav clamav-freshclam pigprotect
EOF
chmod 755 "$root/usr/lib/pigprotect/update-engine"
cat > "$root/usr/lib/systemd/system/pigprotect-update.service" <<'EOF'
[Unit]
Description=pigProtect — mises à jour APT du moteur et de l’application
After=network-online.target
Wants=network-online.target
[Service]
Type=oneshot
ExecStart=/usr/lib/pigprotect/update-engine
TimeoutStartSec=45min
EOF
cat > "$root/usr/lib/systemd/system/pigprotect-update.timer" <<'EOF'
[Unit]
Description=pigProtect — mises à jour automatiques quotidiennes
[Timer]
OnCalendar=daily
RandomizedDelaySec=1h
Persistent=true
[Install]
WantedBy=timers.target
EOF
cat > "$root/DEBIAN/postinst" <<'EOF'
#!/bin/sh
set -e
if [ "$1" = configure ] && [ -d /run/systemd/system ]; then
    systemctl daemon-reload
    systemctl enable --now clamav-freshclam.service || echo "pigProtect : vérifier le service freshclam" >&2
    systemctl enable --now pigprotect-update.timer || echo "pigProtect : vérifier le timer de mise à jour" >&2
fi
EOF
cat > "$root/DEBIAN/prerm" <<'EOF'
#!/bin/sh
set -e
if [ "$1" = remove ] && [ -d /run/systemd/system ]; then
    systemctl disable --now pigprotect-update.timer || true
fi
EOF
cat > "$root/DEBIAN/postrm" <<'EOF'
#!/bin/sh
set -e
if [ -d /run/systemd/system ]; then systemctl daemon-reload || true; fi
EOF
chmod 755 "$root"/DEBIAN/postinst "$root"/DEBIAN/prerm "$root"/DEBIAN/postrm
version="$(sed -n 's/^Version: //p' packaging/control)"
export SOURCE_DATE_EPOCH="${SOURCE_DATE_EPOCH:-1798675200}"
find "$root" -exec touch -h -d "@$SOURCE_DATE_EPOCH" {} +
dpkg-deb --root-owner-group --build "$root" "$out/pigprotect_${version}_all.deb"
