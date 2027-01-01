#!/bin/bash
set -Eeuo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
bin="$(realpath "$1")"
out="$(realpath -m "$2")"
arch="$(dpkg --print-architecture)"
mkdir -p "$out"
stage="$(mktemp -d)"
trap 'rm -rf "$stage"' EXIT
install -Dm755 "$bin" "$stage/usr/bin/pigexcel"
install -Dm644 "$here/pigexcel.desktop" "$stage/usr/share/applications/org.caussens.pigexcel.desktop"
for size in 16 24 32 48 64 128 256 512; do
  install -Dm644 "$here/branding/pigexcel-$size.png" "$stage/usr/share/icons/hicolor/${size}x${size}/apps/org.caussens.pigexcel.png"
done
for f in LICENSE-MIT LICENSE-APACHE NOTICE ATTRIBUTION.md; do
  install -Dm644 "$here/$f" "$stage/usr/share/doc/pigexcel/$f"
done
mkdir -p "$stage/DEBIAN"
cat > "$stage/DEBIAN/control" <<EOF
Package: pigexcel
Version: 0.1.0
Architecture: $arch
Maintainer: pigOSx
Section: office
Priority: optional
Depends: libc6 (>= 2.35), libgcc-s1, libxkbcommon0, libvulkan1 | libegl1
Recommends: mesa-vulkan-drivers, libx11-6, libwayland-client0, xdg-desktop-portal
Description: pigExcel - tableur de pigOSx basé sur GridCraft
 Edition pilote indépendante, avec identité visuelle pigOSx.
EOF
command -v desktop-file-validate >/dev/null && desktop-file-validate "$stage/usr/share/applications/org.caussens.pigexcel.desktop"
dpkg-deb --root-owner-group --build "$stage" "$out/pigexcel_0.1.0_$arch.deb"
