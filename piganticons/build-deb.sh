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
mkdir -p "$root/usr/lib/piganticons" "$root/usr/bin" "$root/usr/share/applications" "$root/usr/share/pixmaps" "$root/etc/xdg/autostart"
for f in src/*.py src/*.json; do install -m644 "$f" "$root/usr/lib/piganticons/$(basename "$f")"; done
# Les ressources d'origine sont fournies sous forme d'archive texte pour GitHub.
cat assets/bundle.b64 | base64 -d > "$root/assets.zip"
python3 - "$root/assets.zip" "$root/usr/lib/piganticons" <<'PY'
import pathlib,sys,zipfile
dest=pathlib.Path(sys.argv[2])
with zipfile.ZipFile(sys.argv[1]) as z:
    expected={"piganticons.png","scan.wav","alert.wav","repeat.wav","repair.wav","finish-green.wav","finish-amber.wav","finish-red.wav"}
    assert set(z.namelist()) == expected
    for name in sorted(expected):
        (dest/name).write_bytes(z.read(name))
PY
rm "$root/assets.zip"
# Le logo validé du commissaire supplante le dessin hérité, sans modifier les sons.
install -m644 assets/piganticons.png "$root/usr/lib/piganticons/piganticons.png"
install -m644 assets/piganticons.png "$root/usr/share/pixmaps/piganticons.png"
for n in 32 48 64 128 256; do
    install -Dm644 "assets/piganticons-$n.png" "$root/usr/share/icons/hicolor/${n}x${n}/apps/piganticons.png"
done
cat > "$root/usr/bin/piganticons" <<'EOF'
#!/bin/sh
if [ "${1:-}" = --migrate ]; then exec /usr/bin/python3 /usr/lib/piganticons/migrate.py; fi
/usr/bin/python3 /usr/lib/piganticons/migrate.py
exec /usr/bin/python3 /usr/lib/piganticons/piganticons.py "$@"
EOF
chmod 755 "$root/usr/bin/piganticons"
cat > "$root/usr/share/applications/piganticons.desktop" <<'EOF'
[Desktop Entry]
Type=Application
Name=pigAnticons
Comment=Bureau présipautaire de détection des conneries
Exec=/usr/bin/piganticons
Icon=/usr/share/pixmaps/piganticons.png
Terminal=false
Categories=Game;Amusement;
StartupNotify=true
StartupWMClass=piganticons
X-PigOSx-Version=1.2.3
EOF
cat > "$root/etc/xdg/autostart/piganticons-migrate.desktop" <<'EOF'
[Desktop Entry]
Type=Application
Name=pigAnticons — migration du lanceur
Exec=/usr/bin/piganticons --migrate
OnlyShowIn=X-Cinnamon;Cinnamon;
NoDisplay=true
Terminal=false
EOF
version="$(sed -n 's/^Version: //p' packaging/control)"
export SOURCE_DATE_EPOCH="${SOURCE_DATE_EPOCH:-1798675200}"
find "$root" -exec touch -h -d "@$SOURCE_DATE_EPOCH" {} +
dpkg-deb --root-owner-group --build "$root" "$out/piganticons_${version}_all.deb"
