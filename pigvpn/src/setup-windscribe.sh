#!/bin/sh
set -eu
if [ "$(id -u)" = 0 ]; then echo 'Ne pas lancer ce script avec sudo.'; exit 1; fi
case "$(dpkg --print-architecture)" in
 amd64) arch=x64;; arm64) arch=arm64;; *) echo 'Architecture non prise en charge par cet assistant.'; exit 1;;
esac
printf '%s\n' 'Téléchargement du client CLI officiel Windscribe. Aucun compte payant nécessaire.'
work=$(mktemp -d); trap 'rm -rf "$work"' EXIT HUP INT TERM
curl --fail --show-error --location --proto '=https' --proto-redir '=https' --connect-timeout 15 --max-time 180 "https://windscribe.com/install/desktop/linux_deb_${arch}_cli" -o "$work/windscribe.deb"
[ "$(dpkg-deb -f "$work/windscribe.deb" Package)" = windscribe-cli ] || { echo 'Paquet inattendu : arrêté.'; exit 1; }
[ "$(dpkg-deb -f "$work/windscribe.deb" Architecture)" = "$(dpkg --print-architecture)" ] || { echo 'Architecture inattendue.'; exit 1; }
# HTTPS from vendor; no independent signature/checksum is published by this helper.
# Apt checks signed distribution dependencies; local vendor package explicitly approved.
chmod 755 "$work"; chmod 644 "$work/windscribe.deb"
sudo apt install "$work/windscribe.deb"
printf '\nMoteur installé. Revenez dans pigVPN puis cliquez Préparer, puis Compte.\nAppuyez sur Entrée pour fermer.'
read -r _
