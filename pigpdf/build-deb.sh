#!/bin/sh
set -eu
export SOURCE_DATE_EPOCH="${SOURCE_DATE_EPOCH:-1798675200}"
cd "$(dirname "$0")"
mkdir -p build
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
install -d "$work/DEBIAN" "$work/usr/lib/pigpdf"
install -m 644 payload/brandwatch.py payload/core.py payload/palettes.json payload/pigpdf.png payload/pigpdf.py engine_setup.py "$work/usr/lib/pigpdf/"
install -Dm644 pigpdf.desktop "$work/usr/share/applications/org.caussens.pigpdf.desktop"
install -Dm644 payload/pigpdf.png "$work/usr/share/icons/hicolor/512x512/apps/pigpdf.png"
install -d "$work/usr/bin"
cat > "$work/usr/bin/pigpdf" <<'EOF'
#!/bin/sh
exec /usr/bin/python3 /usr/lib/pigpdf/pigpdf.py "$@"
EOF
chmod 755 "$work/usr/bin/pigpdf"
install -m 644 packaging/control "$work/DEBIAN/control"
if command -v desktop-file-validate >/dev/null; then desktop-file-validate pigpdf.desktop; fi
python3 -m py_compile payload/*.py engine_setup.py
chmod 755 "$work"
find "$work" -exec touch -h -d "@${SOURCE_DATE_EPOCH:-1798675200}" {} +
dpkg-deb --root-owner-group --build "$work" build/pigpdf_1.3.0_all.deb
