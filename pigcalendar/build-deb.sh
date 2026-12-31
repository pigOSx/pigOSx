#!/bin/sh
# Preserve the exact existing release; do not silently rebuild or change its content.
set -eu
cd "$(dirname "$0")"
out="${1:-build}"
mkdir -p "$out"
printf '%s  %s\n' 574317ab6eb40ec966bdc621e044c913206705fe77ca9bcba0e347b864c083b5 pigcalendar_0.2.1_all.deb | sha256sum -c -
cp pigcalendar_0.2.1_all.deb "$out/pigcalendar_0.2.1_all.deb"
