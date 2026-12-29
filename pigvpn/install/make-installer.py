#!/usr/bin/env python3
"""Generate the self-contained pilot installer from the locally built package."""
from pathlib import Path
import base64
import hashlib

ROOT=Path(__file__).resolve().parents[1]
VERSION=next(line.split(':',1)[1].strip() for line in (ROOT/'packaging/control').read_text().splitlines() if line.startswith('Version:'))
DEB=(ROOT/'build'/f'pigvpn_{VERSION}_all.deb').read_bytes()
HEADER='''#!/usr/bin/env python3
"""pigVPN Globe Trotter — installateur pilote de pigOSx, sans connexion VPN automatique."""
import argparse
import base64
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

VERSION = "__VERSION__"
'''
BODY='''

def main():
    p=argparse.ArgumentParser(description="Installer pigVPN sur Linux Mint / pigOSx (pilote)")
    p.add_argument("--dry-run",action="store_true",help="Vérifier le paquet sans l’installer")
    p.add_argument("--no-launch",action="store_true",help="Installer sans ouvrir l’application")
    a=p.parse_args()
    payload=base64.b64decode(PACKAGE,validate=True)
    if hashlib.sha256(payload).hexdigest()!=SHA256:
        sys.exit("Paquet intégré corrompu : installation arrêtée.")
    if a.dry_run:
        print("pigVPN",VERSION,"— paquet vérifié SHA256",SHA256)
        return
    if os.geteuid()==0:
        sys.exit("Lancez cet installateur comme utilisateur normal, sans sudo.")
    if not shutil.which("apt") or not shutil.which("sudo"):
        sys.exit("Cet installateur nécessite Linux Mint / Debian / Ubuntu avec APT et sudo.")
    print("pigVPN",VERSION,"— Globe Trotter | pilote pigOSx")
    print("Installation du client et des dépendances signées de la distribution. Aucun VPN n’est connecté.",flush=True)
    with tempfile.TemporaryDirectory(prefix="pigvpn-install-") as temp:
        os.chmod(temp,0o755)
        package=Path(temp)/f"pigvpn_{VERSION}_all.deb"
        package.write_bytes(payload);package.chmod(0o644)
        try:
            subprocess.run(["sudo","apt","install",str(package)],check=True)
        except subprocess.CalledProcessError:
            sys.exit("Installation interrompue par APT. Conservez le message d’erreur pour le diagnostic.")
    print("pigVPN installé. Première ouverture : Sans compte, puis C’est parti !",flush=True)
    if not a.no_launch:
        try:subprocess.Popen(["/usr/bin/pigvpn"],start_new_session=True)
        except OSError:print("Ouvrez pigVPN depuis le menu Cinnamon.")

if __name__=="__main__":main()
'''
path=Path(__file__).with_name(f'pigVPN-{VERSION}.py')
path.write_text(HEADER.replace('__VERSION__',VERSION)+'SHA256 = '+repr(hashlib.sha256(DEB).hexdigest())+'\nPACKAGE = '+repr(base64.b64encode(DEB).decode('ascii'))+'\n'+BODY,encoding='utf-8')
print(path)
