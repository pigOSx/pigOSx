#!/bin/bash
set -Eeuo pipefail
[[ "$EUID" != 0 ]] || { echo "Ne lancez pas cet installateur avec sudo."; exit 1; }
here="$(cd "$(dirname "$0")" && pwd)"
echo "pigSlides 0.1.0 — pilote pigOSx. Compilation Rust : plusieurs dizaines de minutes, prévoir 20 Go."
read -r -p "Continuer ? [o/N] " answer
[[ "$answer" =~ ^([oO]|oui)$ ]] || exit 0
deps=(build-essential git curl ca-certificates pkg-config python3 libasound2-dev libxkbcommon-dev libwayland-dev libx11-dev libxcursor-dev libxrandr-dev libxi-dev libgtk-3-dev libfontconfig1-dev libfreetype-dev libdbus-1-dev libssl-dev libgl1-mesa-dev mesa-vulkan-drivers libcups2-dev desktop-file-utils)
missing=()
for pkg in "${deps[@]}"; do
  [[ "$(dpkg-query -W -f='${Status}' "$pkg" 2>/dev/null || true)" == "install ok installed" ]] || missing+=("$pkg")
done
if (( ${#missing[@]} )); then
  sudo apt-get update
  sudo apt-get install "${missing[@]}"
fi
export PATH="$HOME/.cargo/bin:$PATH"
if ! command -v cargo >/dev/null; then
  read -r -p "Installer Rustup depuis le site officiel de Rust ? [o/N] " answer
  [[ "$answer" =~ ^([oO]|oui)$ ]] || exit 1
  tmp="$(mktemp)"
  curl -fL --proto '=https' --tlsv1.2 https://sh.rustup.rs -o "$tmp"
  sh "$tmp" -y --profile minimal --default-toolchain stable --no-modify-path
  rm -f "$tmp"
fi
if command -v rustup >/dev/null; then rustup update stable; export RUSTUP_TOOLCHAIN=stable; fi
out="${XDG_CACHE_HOME:-$HOME/.cache}/pigslides-build/packages"
bash "$here/build-deb.sh" "$out"
sudo apt-get install "$out/pigslides_0.1.0_$(dpkg --print-architecture).deb"
echo "pigSlides est installé. Ouvrez-le depuis le menu Bureautique."
