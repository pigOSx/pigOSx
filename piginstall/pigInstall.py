#!/usr/bin/env python3
"""pigInstall Couenne — assistant pilote, diagnostic sans modification par défaut."""
import argparse
import base64
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone

VERSION = "0.1.0-pilot"
# Le constructeur remplace cette ligne par les paquets vérifiés.
PAYLOAD = []
PACKAGE_NAMES = {
    "pigfiledialog", "pighub-central", "pigprofil", "pigspeed", "pigvpn", "pigzone32"
}
PACKAGE_RE = re.compile(r"([a-z0-9][a-z0-9+.-]*)_([0-9][a-zA-Z0-9.+~:-]*)_all\.deb")
GPU_VENDORS = {"0x8086": "Intel", "0x1002": "AMD", "0x10de": "NVIDIA",
               "0x106b": "Apple", "0x1af4": "Virtio", "0x15ad": "VMware"}


def read(path):
    try:
        return Path(path).read_text(errors="replace").strip()
    except OSError:
        return ""


def command(args, timeout=15):
    try:
        return subprocess.run(args, text=True, capture_output=True,
                              timeout=timeout, env={**os.environ, "LC_ALL": "C"})
    except (OSError, subprocess.TimeoutExpired):
        return None


def output(args):
    result = command(args)
    return result.stdout.strip() if result and result.returncode == 0 else ""


def os_release(data):
    result = {}
    for line in data.splitlines():
        key, sep, value = line.partition("=")
        if sep and key in ("ID", "VERSION_ID", "PRETTY_NAME"):
            result[key] = value.strip().strip('"').strip("'")
    return result


def parse_xrandr(data):
    displays = []
    for line in data.splitlines():
        m = re.match(r"^(\S+) connected(?: primary)?(?: (\d+)x(\d+)([+-]\d+)([+-]\d+))?", line)
        if not m:
            continue
        name, width, height, x, y = m.groups()
        size = re.search(r"(\d+)mm x (\d+)mm", line)
        mm_w, mm_h = (map(int, size.groups()) if size else (0, 0))
        w, h = int(width or 0), int(height or 0)
        displays.append({"connector": name, "active": bool(w and h),
                         "primary": " connected primary" in line,
                         "width": w, "height": h, "x": int(x or 0), "y": int(y or 0),
                         "width_mm": mm_w, "height_mm": mm_h})
    return displays


def drm_displays(root=Path("/sys/class/drm")):
    displays = []
    for status in sorted(root.glob("card*-*/status")):
        if read(status) != "connected":
            continue
        modes = read(status.parent / "modes").splitlines()
        match = re.fullmatch(r"(\d+)x(\d+)", modes[0]) if modes else None
        w, h = (map(int, match.groups()) if match else (0, 0))
        displays.append({"connector": status.parent.name, "active": None,
                         "primary": None, "width": w, "height": h,
                         "width_mm": 0, "height_mm": 0, "mode_source": "drm-preferred"})
    return displays


def disk_summary():
    try:
        rows = json.loads(output(["lsblk", "-J", "-b", "-d", "-o",
                                  "TYPE,SIZE,ROTA,TRAN,RM"]))["blockdevices"]
    except (ValueError, KeyError, TypeError):
        return []
    return [{"size_bytes": row.get("size"), "rotational": row.get("rota"),
             "transport": row.get("tran"), "removable": row.get("rm")}
            for row in rows if row.get("type") == "disk"]


def probe():
    dmi = Path("/sys/class/dmi/id")
    vendor = read(dmi / "sys_vendor")
    model = read(dmi / "product_name")
    chassis = read(dmi / "chassis_type")
    mem = re.search(r"^MemTotal:\s+(\d+)", read("/proc/meminfo"), re.M)
    battery = any(read(p / "type") == "Battery"
                  for p in Path("/sys/class/power_supply").glob("*"))
    gpus = []
    for dev in sorted(Path("/sys/bus/pci/devices").glob("*")):
        if read(dev / "class").startswith("0x03"):
            ident = read(dev / "vendor")
            gpus.append({"vendor": GPU_VENDORS.get(ident, ident or "inconnu"),
                         "device_id": read(dev / "device"),
                         "driver": (dev / "driver").resolve().name
                         if (dev / "driver").is_symlink() else None})
    desktop = os.environ.get("XDG_CURRENT_DESKTOP", "")
    session = os.environ.get("XDG_SESSION_TYPE", "")
    displays = parse_xrandr(output(["xrandr", "--query"])) if session == "x11" else []
    if not displays:
        displays = drm_displays()
    live = ("boot=casper" in read("/proc/cmdline").split()
            or Path("/rofs").is_mount())
    return {
        "os": os_release(read("/etc/os-release")), "arch": platform.machine(),
        "desktop": desktop, "session": session, "live": live,
        "firmware": "UEFI" if Path("/sys/firmware/efi").exists() else "BIOS ou inconnu",
        "vendor": vendor, "model": model, "chassis": chassis,
        "ram_mib": int(mem.group(1)) // 1024 if mem else None,
        "cpu_threads": os.cpu_count(),
        "battery": battery, "gpus": gpus, "displays": displays,
        "disks": disk_summary(),
        "wifi_detected": any((p / "wireless").is_dir() or (p / "phy80211").exists()
                             for p in Path("/sys/class/net").glob("*")),
        "virtualization": output(["systemd-detect-virt"]) or "inconnue",
        "audio_detected": Path("/proc/asound/cards").is_file()
            and "no soundcards" not in read("/proc/asound/cards").lower(),
    }


def plan(hw):
    name = hw.get("model", "")
    vendor = hw.get("vendor", "").lower()
    apple = "apple" in vendor or name.lower().startswith(("imac", "macbook", "macmini", "macpro"))
    laptop = hw.get("battery", False) or hw.get("chassis") in {"8", "9", "10", "14", "30", "31", "32"}
    screens = [d for d in hw.get("displays", []) if d.get("active") is not False]
    multi = len(screens) > 1
    ram = hw.get("ram_mib")
    old_disk = any(d.get("rotational") in (True, 1, "1") and
                   d.get("removable") not in (True, 1, "1") for d in hw.get("disks", []))
    light = (ram is not None and ram < 8000) or old_disk
    target = ("apple-imac" if apple and name.lower().startswith("imac") else
              "apple-portable" if apple and laptop else "apple-autre" if apple else
              "portable" if laptop else "poste-fixe")
    display_mode = "multi-ecrans" if multi else "mono-ecran" if screens else "a-detecter"
    screen_plans = []
    for d in screens:
        w, h, mm_w = d.get("width", 0), d.get("height", 0), d.get("width_mm", 0)
        ppi = round(w * 25.4 / mm_w) if mm_w and w else None
        # Pas de modification de la résolution ou du DPI : recommandation à confirmer
        # sur le vrai écran, notamment quand les densités diffèrent.
        scale = ("tester 2×" if ppi and ppi >= 180 else
                 "tester 1,25× à 1,5×" if ppi and ppi >= 130 else
                 "tester 1× ou 2× (taille physique inconnue)" if not ppi and w >= 3840 and h >= 2160 else
                 "tester 1×" if w and h else "inconnue")
        screen_plans.append({"connector": d["connector"], "pixels": [w, h],
                             "approx_ppi": ppi, "scale_suggestion": scale})
    notes = ["Conserver le choix du thème et les réglages Cinnamon existants.",
             "Tester son, réseau, veille et affichage avant installation sur disque.",
             "Installer gnome-screenshot pour les captures ; préserver les raccourcis personnalisés.",
             "Installer gnome-online-accounts-gtk pour proposer les comptes Google dans pigCalendar ; connexion volontaire."]
    if apple:
        notes.append("Apple Intel : vérifier le modèle exact, l'EFI, le Wi-Fi et le pilote graphique en session live.")
    if multi:
        notes.append("Vérifier l'ordre, l'écran principal et la densité de chaque écran dans Cinnamon.")
    if laptop:
        notes.append("Vérifier batterie, luminosité, pavé tactile et reprise après veille.")
    if light:
        notes.append("Privilégier les animations légères ; proposer la désactivation des effets lourds.")
    if any(g.get("vendor") == "NVIDIA" for g in hw.get("gpus", [])):
        notes.append("Vérifier le pilote NVIDIA proposé par le gestionnaire de pilotes Mint.")
    arch = hw.get("arch")
    mint = hw.get("os", {}).get("ID") == "linuxmint"
    cinnamon = "cinnamon" in hw.get("desktop", "").lower()
    eligible = arch == "x86_64" and mint and cinnamon and not hw.get("live")
    return {"machine": target, "display": display_mode, "performance": "leger" if light else "standard",
            "screens": screen_plans, "pilot_install_eligible": eligible,
            "notes": notes}


def manifest_rows(payload):
    rows = []
    seen = set()
    for entry in payload:
        name, digest = entry["filename"], entry["sha256"]
        match = PACKAGE_RE.fullmatch(name)
        if not match or match[1] not in PACKAGE_NAMES or match[1] in seen:
            raise ValueError(f"Paquet inconnu ou en double : {name}")
        seen.add(match[1])
        data = base64.b64decode(entry["base64"], validate=True)
        if hashlib.sha256(data).hexdigest() != digest:
            raise ValueError(f"Empreinte invalide : {name}")
        rows.append((match[1], match[2], name, data))
    if seen != PACKAGE_NAMES:
        raise ValueError("Bundle incomplet : reconstruire depuis les six paquets pilotes validés.")
    return rows


def show(hw, p):
    print(f"pigInstall {VERSION} — Couenne\n")
    print(f"Système : {hw['os'].get('PRETTY_NAME', 'inconnu')} | {hw['arch']} | {hw['firmware']}")
    print(f"Machine : {hw['vendor']} {hw['model']} | {hw['ram_mib']} Mio RAM")
    print(f"Profil conseillé : {p['machine']} / {p['display']} / {p['performance']}")
    for d in p["screens"]:
        print(f"  {d['connector']} : {d['pixels'][0]} × {d['pixels'][1]} — {d['scale_suggestion']}")
    for note in p["notes"]:
        print(" • " + note)
    print("\nPilote uniquement : six applications embarquées, pas une ISO ni la suite complète.")
    print("Aucun disque, pilote, thème, DPI ou compte ne sera modifié par ce diagnostic.")


def backup_state(report):
    """Trace locale des paramètres, non présentée comme une restauration complète."""
    root = Path(os.environ.get("XDG_STATE_HOME", str(Path.home() / ".local/state"))) / "pigosx" / "piginstall"
    root.mkdir(mode=0o700, parents=True, exist_ok=True)
    backup = Path(tempfile.mkdtemp(prefix="avant-", dir=root))
    for filename, args in [("cinnamon.dconf", ["dconf", "dump", "/org/cinnamon/"]),
                           ("paquets.txt", ["dpkg-query", "-W", "-f", "${Package}\t${Version}\n"])]:
        result = command(args, 60)
        if not result or result.returncode != 0:
            raise RuntimeError(f"Sauvegarde impossible : {filename}. Arrêt avant installation.")
        (backup / filename).write_text(result.stdout)
    (backup / "rapport.json").write_text(json.dumps(report, ensure_ascii=False, indent=2))
    print("Trace locale avant installation :", backup)
    return backup


def save_hardware_profile(plan_data, config_root=None):
    """Profil matériel initial, distinct du choix de l'utilisateur, jamais écrasé."""
    if config_root is None:
        config_root = Path(os.environ.get("XDG_CONFIG_HOME", str(Path.home() / ".config")))
    directory = Path(config_root) / "pigosx"
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    path = directory / "hardware-profile.json"
    try:
        # O_EXCL évite d'écraser une préférence existante ou de suivre un lien final.
        fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump({"schema_version": 1, "origin": VERSION, "plan": plan_data,
                       "applied": False}, handle, ensure_ascii=False, indent=2)
    except FileExistsError:
        return False
    return True


def screenshot_dependencies():
    """Installer l'outil de capture sans toucher aux raccourcis existants."""
    state = output(["dpkg-query", "-W", "-f", "${Status}", "gnome-screenshot"])
    return [] if state == "install ok installed" else ["gnome-screenshot"]


def calendar_dependencies():
    """Préparer les comptes en ligne ; ne jamais connecter ni modifier un compte."""
    state = output(["dpkg-query", "-W", "-f", "${Status}", "gnome-online-accounts-gtk"])
    return [] if state == "install ok installed" else ["gnome-online-accounts-gtk"]


def install_pilot(report):
    if os.geteuid() == 0:
        raise RuntimeError("Lancer sans sudo dans votre session Cinnamon.")
    if not report["plan"]["pilot_install_eligible"]:
        raise RuntimeError("Installation pilote réservée à Linux Mint Cinnamon x86_64 installé (pas live).")
    if not all(shutil.which(x) for x in ("sudo", "apt-get", "dpkg", "dpkg-deb", "dpkg-query", "dconf")):
        raise RuntimeError("Outils de gestion de paquets ou dconf manquants.")
    rows = manifest_rows(PAYLOAD)
    with tempfile.TemporaryDirectory(prefix="piginstall-") as directory:
        paths = []
        for package, version, name, data in rows:
            path = Path(directory) / name
            path.write_bytes(data)
            if (output(["dpkg-deb", "-f", str(path), "Package"]) != package or
                output(["dpkg-deb", "-f", str(path), "Version"]) != version or
                output(["dpkg-deb", "-f", str(path), "Architecture"]) != "all"):
                raise RuntimeError(f"Identité de paquet incohérente : {name}")
            installed = output(["dpkg-query", "-W", "-f", "${Status}\t${Version}", package])
            if installed.startswith("install ok installed\t"):
                current = installed.split("\t", 1)[1]
                newer = command(["dpkg", "--compare-versions", current, "ge", version])
                if newer and newer.returncode == 0:
                    print(f"{package} {current} conservé (déjà à jour ou plus récent).")
                    continue
            paths.append(str(path))
        paths.extend(screenshot_dependencies())
        paths.extend(calendar_dependencies())
        if not paths:
            print("Aucune installation nécessaire.")
            return
        apt = ["apt-get", "--no-remove", "--no-install-recommends"]
        simulated = command([*apt, "--simulate", "install", *paths], 120)
        if simulated:
            print(simulated.stdout, simulated.stderr, sep="\n")
        if not simulated or simulated.returncode != 0 or re.search(r"^Remv ", simulated.stdout, re.M):
            raise RuntimeError("Simulation APT non concluante ou suppression proposée. Arrêt.")
        print("Pilote : dépendances éventuelles via les dépôts APT déjà configurés.")
        print("Les empreintes embarquées vérifient l'intégrité, pas une signature de publication.")
        print("Le journal local n'est PAS une sauvegarde complète. Utiliser uniquement sur un poste de test sauvegardé.")
        if input("Confirmer en saisissant INSTALLER PILOTE : ").strip() != "INSTALLER PILOTE":
            print("Installation annulée.")
            return
        backup_state(report)
        subprocess.run(["sudo", *apt, "install", *paths], check=True)
    print("Installation des composants pilotes terminée. Aucun réglage d'écran imposé.")
    try:
        if save_hardware_profile(report["plan"]):
            print("Profil matériel conseillé enregistré localement ; il n'est pas appliqué.")
        else:
            print("Profil matériel local existant conservé.")
    except OSError as exc:
        print(f"Paquets installés, mais profil matériel non enregistré : {exc}", file=sys.stderr)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--json", action="store_true", help="rapport local JSON sur stdout")
    action.add_argument("--verify-bundle", action="store_true", help="vérifier le bundle embarqué")
    action.add_argument("--install-pilot", action="store_true", help="simuler puis proposer l'installation des six pilotes")
    args = parser.parse_args()
    try:
        if args.verify_bundle:
            for package, version, name, data in manifest_rows(PAYLOAD):
                print(f"{name} : OK ({len(data)} octets)")
            return 0
        hw = probe()
        report = {"version": VERSION, "hardware": hw, "plan": plan(hw)}
        if args.json:
            print(json.dumps(report, ensure_ascii=False, indent=2))
        else:
            show(hw, report["plan"])
        if args.install_pilot:
            install_pilot(report)
        return 0
    except (ValueError, RuntimeError, OSError, subprocess.CalledProcessError, EOFError) as e:
        print(f"Arrêt : {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
