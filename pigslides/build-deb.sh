#!/bin/bash
set -Eeuo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
out="$(realpath -m "${1:-$PWD}")"
mkdir -p "$out"
[[ "$(uname -s)" == Linux ]] || { echo "Linux requis."; exit 1; }
arch="$(dpkg --print-architecture)"
[[ "$arch" == amd64 || "$arch" == arm64 ]] || { echo "Architecture non prise en charge : $arch"; exit 1; }
export PATH="$HOME/.cargo/bin:$PATH"
command -v cargo >/dev/null || { echo "Rust/Cargo 1.95 ou supérieur requis."; exit 1; }
cache="${XDG_CACHE_HOME:-$HOME/.cache}/pigslides-build/0.1.0"
mkdir -p "$cache"
# Keep the download and Cargo cache, but extract a pristine source on each invocation.
archive="$cache/deckcraft-v0.21.0.tar.gz"
hash=059190a8972cf7f4954cec6d0903422e571fb7ea71717fe2ca426d18fdd6b124
if ! printf '%s  %s\n' "$hash" "$archive" | sha256sum -c --status; then
  curl -fL --retry 3 --proto '=https' -o "$archive.part" https://codeload.github.com/storytold/deckcraft/tar.gz/refs/tags/v0.21.0
  printf '%s  %s\n' "$hash" "$archive.part" | sha256sum -c
  mv "$archive.part" "$archive"
fi
work="$(mktemp -d "$cache/work.XXXXXXXX")"
trap 'rm -rf "$work"' EXIT
mkdir "$work/source"
tar -xzf "$archive" -C "$work/source" --strip-components=1
python3 "$here/rebrand.py" "$work/source"
export CARGO_TARGET_DIR="$cache/target"
export CARGO_BUILD_JOBS="${CARGO_BUILD_JOBS:-2}"
export CARGO_NET_GIT_FETCH_WITH_CLI=true
export DECKCRAFT_BUILD_CHANNEL=stable
(cd "$work/source" && cargo build --locked --release -p deckcraft)
bin="$CARGO_TARGET_DIR/release/deckcraft"
"$bin" --version | grep -Fx 'pigslides 0.1.0'
bash "$here/package.sh" "$bin" "$out"
