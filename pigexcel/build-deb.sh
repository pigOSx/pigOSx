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
cache="${XDG_CACHE_HOME:-$HOME/.cache}/pigexcel-build/0.1.0"
mkdir -p "$cache"
# Keep the download and Cargo cache, but extract a pristine source on each invocation.
archive="$cache/gridcraft-v0.20.0.tar.gz"
hash=5c1c5799716c3bd0ce7f4962329e7a750a1810fc2f60d0ee662960203d9b2b1a
if ! printf '%s  %s\n' "$hash" "$archive" | sha256sum -c --status; then
  curl -fL --retry 3 --proto '=https' -o "$archive.part" https://codeload.github.com/storytold/gridcraft/tar.gz/refs/tags/v0.20.0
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
export GRIDCRAFT_BUILD_CHANNEL=stable
(cd "$work/source" && cargo build --locked --release -p gridcraft)
bin="$CARGO_TARGET_DIR/release/gridcraft"
"$bin" --version | grep -Fx 'pigExcel 0.1.0'
bash "$here/package.sh" "$bin" "$out"
