#!/bin/sh
# Preserve the exact existing release; do not silently rebuild or change its content.
set -eu
cd "$(dirname "$0")"
out="${1:-build}"
mkdir -p "$out"
printf '%s  %s\n' ba5d3232f7afbf144b4cebba93d04c685d095681f4358315a0c6475d5527e8bd pigtv_0.1.15_all.deb | sha256sum -c -
cp pigtv_0.1.15_all.deb "$out/pigtv_0.1.15_all.deb"
