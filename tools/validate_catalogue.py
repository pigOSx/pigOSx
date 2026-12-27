#!/usr/bin/env python3
"""Vérification du catalogue informatif de préparation, sans accès réseau."""
import argparse
import json
import re
from pathlib import Path

def validate(data):
    if not isinstance(data, dict) or set(data) != {
        "schema_version", "channel", "distribution_status", "applications"
    }:
        raise ValueError("Champs du catalogue inattendus.")
    if type(data["schema_version"]) is not int or data["schema_version"] != 1:
        raise ValueError("Version de schéma non prise en charge.")
    if data["channel"] != "stable" or data["distribution_status"] != "preparation":
        raise ValueError("Cette version du validateur est réservée au catalogue de préparation.")
    if not isinstance(data["applications"], list):
        raise ValueError("Liste d'applications invalide.")
    ids = set()
    for app in data["applications"]:
        if not isinstance(app, dict) or set(app) != {"id", "name", "description", "status", "stable"}:
            raise ValueError("Entrée d'application invalide.")
        if not isinstance(app["id"], str) or not re.fullmatch(r"[a-z][a-z0-9-]*", app["id"]):
            raise ValueError("Identifiant invalide.")
        if app["id"] in ids:
            raise ValueError("Identifiant dupliqué.")
        ids.add(app["id"])
        for key in ("name", "description"):
            if not isinstance(app[key], str) or not app[key].strip():
                raise ValueError(f"{key} invalide.")
        if app["status"] != "not_published" or app["stable"] is not None:
            raise ValueError("Aucune publication active n'est autorisée à ce stade.")
    return len(ids)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("catalogue", nargs="?", type=Path,
                        default=Path(__file__).resolve().parents[1] / "catalogue.json")
    args = parser.parse_args()
    try:
        count = validate(json.loads(args.catalogue.read_text(encoding="utf-8")))
    except (OSError, ValueError) as err:
        parser.exit(1, f"Catalogue invalide : {err}\n")
    print(f"Catalogue valide : {count} projets, aucune version publique active.")

if __name__ == "__main__":
    main()
