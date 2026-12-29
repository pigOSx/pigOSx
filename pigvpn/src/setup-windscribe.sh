#!/bin/sh
# Run under a visible terminal, never from a silent disconnected process.
set -eu
if [ "$(id -u)" = 0 ]; then echo 'Ne pas lancer ce script avec sudo.'; exit 1; fi
if command -v windscribe-cli >/dev/null 2>&1; then
    printf '%s\n' 'Le moteur Windscribe CLI est déjà installé.'
    exit 0
fi
case "$(dpkg --print-architecture)" in
 amd64) arch=x64;; arm64) arch=arm64;; *) echo 'Architecture non prise en charge par cet assistant.'; exit 1;;
esac
printf '%s\n' '1/3 · Téléchargement du client CLI officiel Windscribe (gratuit).'
work=$(mktemp -d); trap 'rm -rf "$work"' EXIT; trap 'exit 130' INT; trap 'exit 143' TERM HUP
if ! curl --fail --show-error --location --proto '=https' --proto-redir '=https' --connect-timeout 15 --max-time 180 "https://windscribe.com/install/desktop/linux_deb_${arch}_cli" -o "$work/windscribe.deb"; then
    echo 'Téléchargement impossible. Vérifiez Internet ou le site officiel Windscribe.'; exit 1
fi
printf '%s\n' '2/3 · Vérification du nom et de l’architecture du paquet.'
if [ "$(dpkg-deb -f "$work/windscribe.deb" Package)" != windscribe-cli ]; then echo 'Paquet inattendu : arrêté.'; exit 1; fi
if [ "$(dpkg-deb -f "$work/windscribe.deb" Architecture)" != "$(dpkg --print-architecture)" ]; then echo 'Architecture inattendue.'; exit 1; fi
# HTTPS from vendor; no independent signature/checksum is published by this helper.
chmod 755 "$work"; chmod 644 "$work/windscribe.deb"
printf '%s\n' '3/3 · Installation APT. Confirmez si demandé. Le mot de passe système reste invisible.'
if ! sudo apt-get install "$work/windscribe.deb"; then echo 'APT a refusé l’installation. Consultez le message ci-dessus.'; exit 1; fi
if ! command -v windscribe-cli >/dev/null 2>&1; then echo 'APT a terminé mais windscribe-cli reste introuvable.'; exit 1; fi
printf '\nMoteur installé. Fermez cette fenêtre pour préparer le mode session. Aucun VPN n’a été démarré par pigVPN.\n'
