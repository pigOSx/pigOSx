#!/usr/bin/env python3
"""Install the French Firefox dictionary using Mozilla's supported policy API."""
import argparse
import copy
import datetime
import json
import os
from pathlib import Path
import tempfile

URL = "https://addons.mozilla.org/firefox/downloads/latest/dictionnaire-fran%C3%A7ais1/latest.xpi"
PREF = "spellchecker.dictionary"

def merge(document):
    result = copy.deepcopy(document)
    policies = result.setdefault("policies", {})
    if not isinstance(policies, dict):
        raise ValueError("policies doit être un objet JSON.")
    extensions = policies.setdefault("Extensions", {})
    if not isinstance(extensions, dict):
        raise ValueError("Extensions doit être un objet JSON.")
    settings = policies.get("ExtensionSettings", {})
    if not isinstance(settings, dict):
        raise ValueError("ExtensionSettings doit être un objet JSON.")
    for key in ("*", "fr-dicollecte@dictionaries.addons.mozilla.org"):
        if isinstance(settings.get(key), dict) and settings[key].get("installation_mode") == "blocked":
            raise ValueError("Une politique existante bloque les extensions ou le dictionnaire.")
    if "fr-dicollecte@dictionaries.addons.mozilla.org" in extensions.get("Uninstall", []):
        raise ValueError("Une politique existante désinstalle le dictionnaire.")
    items = extensions.setdefault("Install", [])
    if not isinstance(items, list):
        raise ValueError("Extensions.Install doit être une liste.")
    if URL not in items:
        items.append(URL)
    prefs = policies.setdefault("Preferences", {})
    if not isinstance(prefs, dict):
        raise ValueError("Preferences doit être un objet JSON.")
    prefs.setdefault(PREF, {"Value": "fr", "Status": "default"})
    return result

def policy_path():
    # Supported native Mint/Firefox installation only. No snap/Flatpak changes.
    roots = [Path("/usr/lib/firefox"), Path("/usr/lib64/firefox"), Path("/usr/lib/firefox-esr")]
    installed = [p for p in roots if (p / "firefox").is_file() or (p / "firefox-esr").is_file()]
    if not installed:
        raise RuntimeError("Firefox natif non détecté. Installer le paquet Firefox de Mint.")
    system = Path("/etc/firefox/policies/policies.json")
    candidates = [p / "distribution/policies.json" for p in installed]
    existing = {p.resolve() for p in [system, *candidates] if p.exists()}
    if len(existing) > 1:
        raise RuntimeError("Plusieurs fichiers de politiques Firefox existent ; fusion manuelle nécessaire.")
    return next(iter(existing), system)

def apply(path):
    if path.is_symlink():
        raise ValueError("Fichier symbolique non modifié.")
    old = path.read_bytes() if path.exists() else None
    document = json.loads(old) if old is not None else {}
    if not isinstance(document, dict):
        raise ValueError("Le fichier de politiques doit contenir un objet JSON.")
    result = merge(document)
    if result == document:
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    if old is not None:
        stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S-%f")
        backup = path.with_name(path.name + ".pigFirefox-" + stamp + ".bak")
        with backup.open("xb") as f:
            os.fchmod(f.fileno(), 0o600)
            f.write(old)
    fd, temp = tempfile.mkstemp(prefix=".pigFirefox-", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            os.fchmod(f.fileno(), 0o644)
            json.dump(result, f, ensure_ascii=False, indent=2)
            f.write("\n")
            f.flush()
            os.fsync(f.fileno())
        os.replace(temp, path)
    finally:
        if os.path.exists(temp):
            os.unlink(temp)
    return True

def main():
    parser = argparse.ArgumentParser(description="Dictionnaire français natif de pigFirefox (Mint)")
    parser.parse_args()
    if os.geteuid() != 0:
        parser.exit(1, "Exécuter uniquement ce module système avec sudo.\n")
    try:
        path = policy_path()
        changed = apply(path)
        print(f"Politique {'mise à jour' if changed else 'déjà configurée'} : {path}")
        print("Dictionnaire proposé automatiquement au prochain démarrage connecté de Firefox.")
    except (OSError, ValueError, RuntimeError) as error:
        parser.exit(1, f"Erreur : {error}\n")

if __name__ == "__main__":
    main()
