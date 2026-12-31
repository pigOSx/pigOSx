#!/usr/bin/env bash
# Enrollment uses the public fingerprint obtained independently from the signing administrator.
set -euo pipefail
if (( EUID == 0 )); then echo 'Exécute ce script avec ton compte habituel.' >&2; exit 1; fi
fingerprint="${1:-}"
fingerprint="${fingerprint^^}"
if [[ ! "$fingerprint" =~ ^[A-F0-9]{40}$ ]]; then echo 'Empreinte publique complète (40 caractères) nécessaire.' >&2; exit 1; fi
[[ "$(dpkg --print-architecture)" == amd64 ]] || { echo 'Architecture non prise en charge'; exit 1; }
for cmd in curl gpg gpgv; do command -v "$cmd" >/dev/null || { echo "Commande manquante : $cmd"; exit 1; }; done
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
base='https://raw.githubusercontent.com/pigOSx/pigOSx/apt-fleet'
curl --proto '=https' --tlsv1.2 -fsSL --retry 3 "$base/pigosx-archive-keyring.gpg" -o "$tmp/key.gpg"
curl --proto '=https' --tlsv1.2 -fsSL --retry 3 "$base/dists/stable/InRelease" -o "$tmp/InRelease"
export GNUPGHOME="$tmp/gnupg"
install -d -m 700 "$GNUPGHOME"
actual="$(gpg --batch --with-colons --show-keys "$tmp/key.gpg" | awk -F: '$1=="pub"{n++; need=1} $1=="fpr" && need{print $10;need=0} END{if(n!=1)exit 1}')"
[[ "$actual" == "$fingerprint" ]] || { echo 'Empreinte différente : installation refusée.' >&2; exit 1; }
gpgv --keyring "$tmp/key.gpg" "$tmp/InRelease"
grep -Fxq 'Origin: pigOSx' "$tmp/InRelease"
grep -Fxq 'Suite: stable' "$tmp/InRelease"
grep -Fxq 'Codename: stable' "$tmp/InRelease"
cat > "$tmp/pigosx.sources" <<SRC
Types: deb
URIs: $base
Suites: stable
Components: main
Architectures: amd64
Signed-By: /usr/share/keyrings/pigosx-fleet.gpg
SRC
cat > "$tmp/pigosx-fleet.pref" <<'PREF'
Package: pig*
Pin: release o=pigOSx,n=stable
Pin-Priority: 700

Package: *
Pin: release o=pigOSx,n=stable
Pin-Priority: -1
PREF
# Refuse to overwrite any preexisting administrator configuration.
for pair in "$tmp/key.gpg:/usr/share/keyrings/pigosx-fleet.gpg" "$tmp/pigosx.sources:/etc/apt/sources.list.d/pigosx.sources" "$tmp/pigosx-fleet.pref:/etc/apt/preferences.d/pigosx-fleet"; do
  src="${pair%%:*}"; dst="${pair#*:}"
  if [[ -e "$dst" ]] && ! cmp -s "$src" "$dst"; then echo "Configuration existante différente : $dst. Arrêt." >&2; exit 1; fi
done
sudo install -m 644 "$tmp/key.gpg" /usr/share/keyrings/pigosx-fleet.gpg
sudo install -m 644 "$tmp/pigosx-fleet.pref" /etc/apt/preferences.d/pigosx-fleet
sudo install -m 644 "$tmp/pigosx.sources" /etc/apt/sources.list.d/pigosx.sources
sudo apt-get -o APT::Update::Error-Mode=any update
sudo apt-get --no-remove --no-install-recommends -y install pigosx-suite
sudo systemctl enable --now pigosx-suite-sync.timer
systemctl is-active pigosx-suite-sync.timer
systemctl list-timers pigosx-suite-sync.timer --no-pager
