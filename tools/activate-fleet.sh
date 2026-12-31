#!/usr/bin/env bash
# Run as the GitHub repository administrator, NOT as root.
set -euo pipefail
umask 077
repo=pigOSx/pigOSx
if (( EUID == 0 )); then echo 'Exécute ce script avec ton compte habituel.' >&2; exit 1; fi
if ! command -v gh >/dev/null || ! command -v gpg >/dev/null; then
  sudo apt-get update
  sudo apt-get install -y gh gnupg
fi
if ! gh auth status --hostname github.com >/dev/null 2>&1; then
  gh auth login --hostname github.com --web --git-protocol https
fi
# Do not create or rotate a remote secret when the repository already has a key.
existing_vars="$(gh variable list --repo "$repo")"
existing_secrets="$(gh secret list --repo "$repo")"
remote_fp="$(awk '$1=="PIGOSX_APT_FINGERPRINT"{print $2}' <<<"$existing_vars")"
export GNUPGHOME="${XDG_DATA_HOME:-$HOME/.local/share}/pigosx-release-signing/gnupg"
install -d -m 700 "$GNUPGHOME"
chmod 700 "$GNUPGHOME"
fingerprint="$(gpg --batch --with-colons --list-secret-keys 2>/dev/null | awk -F: '$1=="fpr" && !seen++{print $10}')"
if [[ -z "$fingerprint" ]]; then
  if [[ -n "$remote_fp" ]] || grep -q '^PIGOSX_APT_PRIVATE_KEY[[:space:]]' <<<"$existing_secrets"; then
    echo 'Une clé de publication existe déjà : aucune rotation automatique.' >&2
    exit 1
  fi
  gpg --batch --pinentry-mode loopback --passphrase '' --quick-generate-key 'pigOSx Fleet Signing' ed25519 sign 0
  fingerprint="$(gpg --batch --with-colons --list-secret-keys | awk -F: '$1=="fpr" && !seen++{print $10}')"
fi
[[ "$fingerprint" =~ ^[0-9A-F]{40}$ ]]
if [[ -n "$remote_fp" && "$remote_fp" != "$fingerprint" ]]; then
  echo 'La clé locale ne correspond pas à la clé GitHub. Arrêt.' >&2; exit 1
fi
if grep -q '^PIGOSX_APT_PRIVATE_KEY[[:space:]]' <<<"$existing_secrets" && [[ -z "$remote_fp" ]]; then
  echo 'Secret sans empreinte publiée : vérifier la configuration avant de continuer.' >&2; exit 1
fi
if [[ -z "$remote_fp" ]]; then
  gh variable set PIGOSX_APT_FINGERPRINT --repo "$repo" --body "$fingerprint"
fi
if ! grep -q '^PIGOSX_APT_PRIVATE_KEY[[:space:]]' <<<"$existing_secrets"; then
  gpg --batch --armor --export-secret-keys "$fingerprint" | gh secret set PIGOSX_APT_PRIVATE_KEY --repo "$repo"
fi
gh variable set PIGOSX_APT_READY --repo "$repo" --body true
gh workflow run publish-fleet.yml --repo "$repo" --ref main
printf '\nEmpreinte PUBLIQUE à conserver : %s\n' "$fingerprint"
printf 'La clé privée reste dans %s et dans le secret GitHub. Ne la communique pas.\n' "$GNUPGHOME"
printf 'Publication déclenchée : https://github.com/%s/actions/workflows/publish-fleet.yml\n' "$repo"
