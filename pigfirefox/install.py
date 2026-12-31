#!/usr/bin/env python3
"""Common pigFirefox installation entry point, used by future pigInstall."""
import argparse
import locale
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent

def main():
    parser = argparse.ArgumentParser(description="pigFirefox — Smart Glass et dictionnaire")
    parser.add_argument("--langue", default=None, help="Langue choisie lors de l'installation, ex. fr_FR")
    parser.add_argument("--dictionnaire-seul", action="store_true", help="Préparer seulement le dictionnaire système")
    args = parser.parse_args()
    language = args.langue or locale.getlocale()[0] or os.environ.get("LANG", "")
    french = language.lower().replace("-", "_").split("_")[0].split(".")[0] == "fr"
    if os.geteuid() == 0:
        parser.exit(1, "Lancer install.py depuis le compte utilisateur, sans sudo.\n")
    if french:
        subprocess.run(["sudo", "/usr/bin/python3", str(HERE / "install_dictionary.py")], check=True)
    else:
        print("Langue non francophone : dictionnaire français non imposé.")
    if not args.dictionnaire_seul:
        subprocess.run([sys.executable, str(HERE / "pigFirefox-3.4.py")], check=True)

if __name__ == "__main__":
    main()
