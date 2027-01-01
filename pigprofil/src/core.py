"""pigProfil : préférences de profil locales, sans réseau ni télémétrie."""
from dataclasses import dataclass
import json
import os
from pathlib import Path
import tempfile
import shutil

VERSION = "0.1.4"
COMMON = ("pigHub", "pigUpdate", "pigRepair", "pigBackup")
OFFICE = ("pigMail", "pigWord", "pigPDF", "pigOffice")

@dataclass(frozen=True)
class Profile:
    id: str
    name: str
    summary: str
    applications: tuple[str, ...]

PROFILES = (
    Profile("general", "Général", "Usage quotidien, sans spécialisation.", COMMON + ("pigStyle", "pigMail", "pigWord", "pigChronos")),
    Profile("public", "Administration et collectivités", "Documents, communications et démarches administratives.", COMMON + OFFICE + ("pigArchive", "pigChronos")),
    Profile("commerce", "Commerces", "Organisation commerciale, administration et communication.", COMMON + OFFICE + ("pigChronos",)),
    Profile("artisan", "Artisans", "Organisation des chantiers, documents et sauvegardes.", COMMON + OFFICE + ("pigChronos",)),
    Profile("liberal", "Professions libérales", "Documents professionnels, correspondance et confidentialité.", COMMON + OFFICE + ("pigAntivirus", "pigArchive")),
    Profile("confidentiel", "Activités indépendantes et confidentialité", "Pour toute activité nécessitant une organisation discrète. Le profil reste local.", COMMON + OFFICE + ("pigAntivirus", "pigArchive")),
    Profile("agriculture", "Agriculture et monde rural", "Documents, échanges et suivi du quotidien.", COMMON + OFFICE + ("pigChronos",)),
    Profile("defense", "Défense et services de sécurité", "Bureautique, documentation et administration, sans fonctionnalités opérationnelles sensibles.", COMMON + OFFICE + ("pigAntivirus", "pigDiagnostic", "pigArchive")),
    Profile("education", "Enseignement et formation", "Cours, supports, documents et échanges.", COMMON + OFFICE + ("pigChronos", "pigArchive")),
    Profile("etudes", "Études", "Rédaction, lecture de documents et organisation.", COMMON + OFFICE + ("pigChronos",)),
    Profile("creation", "Création et loisirs", "Personnalisation, écriture et divertissement.", COMMON + ("pigStyle","pigWord","pigSpotify","pigChronos","pigArchive")),
    Profile("simple", "Quotidien simplifié", "Mail, documents et essentiels, avec peu de recommandations.", COMMON + ("pigMail", "pigPDF", "pigChronos", "pigStyle")),
)
BY_ID = {p.id:p for p in PROFILES}

def profile_path():
    root = os.environ.get("XDG_CONFIG_HOME", "")
    base = Path(root) if root and Path(root).is_absolute() else Path.home() / ".config"
    return base / "pigosx" / "profile.json"

def read_profile(path=None):
    path = Path(path) if path is not None else profile_path()
    if path.is_symlink():
        raise ValueError("Le fichier de profil ne doit pas être un lien symbolique.")
    try:
        if path.stat().st_size > 16384:
            raise ValueError("Fichier de profil trop volumineux.")
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return None
    if not isinstance(data, dict) or type(data.get("schema_version")) is not int or data["schema_version"] != 1:
        raise ValueError("Format de profil non reconnu.")
    selected = data.get("profile")
    if not isinstance(selected, str) or selected not in BY_ID:
        raise ValueError("Profil inconnu.")
    return BY_ID[selected]

def save_profile(profile_id, path=None):
    if not isinstance(profile_id, str) or profile_id not in BY_ID:
        raise ValueError("Profil inconnu.")
    path = Path(path) if path is not None else profile_path()
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    if path.is_symlink():
        raise ValueError("Le fichier de profil ne doit pas être un lien symbolique.")
    data = {"schema_version": 1, "profile": profile_id}
    fd, temp = tempfile.mkstemp(prefix=".profile-", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as file:
            os.fchmod(file.fileno(), 0o600)
            json.dump(data, file, ensure_ascii=False, indent=2)
            file.write("\n")
            file.flush()
            os.fsync(file.fileno())
        os.replace(temp, path)
    finally:
        if os.path.exists(temp):
            os.unlink(temp)
    return BY_ID[profile_id]

def detected(app):
    """Indique seulement si un exécutable est repéré ; n'exécute rien."""
    return shutil.which(app.lower()) is not None

