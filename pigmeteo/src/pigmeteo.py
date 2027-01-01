#!/usr/bin/python3
"""pigMétéo : application météo locale pigOSx."""
import argparse
import datetime as dt
import json
import math
import re
import os
import secrets
import subprocess
import sys
import threading
import time
import urllib.parse
import urllib.request
from html.parser import HTMLParser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

VERSION = "0.1.3"
ROOT = Path(__file__).resolve().parent
DATA = Path(os.environ.get("XDG_CONFIG_HOME", str(Path.home() / ".config"))) / "pigmeteo"
CACHE = Path(os.environ.get("XDG_CACHE_HOME", str(Path.home() / ".cache"))) / "pigmeteo"
CAUSSENS = {"name": "Caussens", "region": "Gers, France", "latitude": 43.94303, "longitude": 0.42398}
DEFAULTS = {"default": CAUSSENS, "places": [CAUSSENS], "theme": "auto", "wind": "kmh", "temperature": "c", "days": 7}
FORECAST = "https://api.open-meteo.com/v1/forecast"
NOMINIS = "https://nominis.cef.fr/json/saintdujour.php"
GEOCODING = "https://geocoding-api.open-meteo.com/v1/search"
CURRENT = "temperature_2m,relative_humidity_2m,apparent_temperature,is_day,precipitation,weather_code,cloud_cover,pressure_msl,wind_speed_10m,wind_direction_10m,wind_gusts_10m"
HOURLY = "temperature_2m,apparent_temperature,relative_humidity_2m,precipitation_probability,precipitation,weather_code,is_day,wind_speed_10m,wind_direction_10m,wind_gusts_10m,pressure_msl,cloud_cover"
DAILY = "weather_code,temperature_2m_max,temperature_2m_min,apparent_temperature_max,apparent_temperature_min,sunrise,sunset,uv_index_max,precipitation_sum,precipitation_probability_max,wind_speed_10m_max,wind_gusts_10m_max,wind_direction_10m_dominant"
LOCK = threading.RLock()


def read_json(path, fallback):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return fallback


def save_json(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    tmp = path.with_name(path.name + "." + secrets.token_hex(5) + ".tmp")
    try:
        tmp.write_text(json.dumps(obj, ensure_ascii=False), encoding="utf-8")
        tmp.chmod(0o600)
        os.replace(tmp, path)
    finally:
        if tmp.exists():
            tmp.unlink()


def place(obj):
    if not isinstance(obj, dict):
        raise ValueError("Lieu invalide.")
    name = str(obj.get("name", "")).strip()[:100]
    region = str(obj.get("region", "")).strip()[:150]
    try:
        lat = float(obj["latitude"])
        lon = float(obj["longitude"])
    except (KeyError, TypeError, ValueError):
        raise ValueError("Coordonnées incorrectes.") from None
    if not name or not math.isfinite(lat) or not math.isfinite(lon) or not -90 <= lat <= 90 or not -180 <= lon <= 180:
        raise ValueError("Lieu invalide.")
    return {"name": name, "region": region, "latitude": round(lat, 6), "longitude": round(lon, 6)}


def key(p):
    return f'{p["latitude"]:.5f}_{p["longitude"]:.5f}'


def settings(obj=None):
    if obj is None:
        obj = read_json(DATA / "settings.json", DEFAULTS)
    if not isinstance(obj, dict):
        obj = {}
    try:
        default = place(obj.get("default", CAUSSENS))
    except ValueError:
        default = CAUSSENS
    places = [default]
    for item in (obj.get("places") if isinstance(obj.get("places"), list) else [])[:25]:
        try:
            p = place(item)
            if not any(key(x) == key(p) for x in places):
                places.append(p)
        except ValueError:
            continue
    return {"default": default, "places": places[:15],
            "theme": obj.get("theme") if obj.get("theme") in ("auto","light","dark") else "auto",
            "wind": obj.get("wind") if obj.get("wind") in ("kmh","ms") else "kmh",
            "temperature": obj.get("temperature") if obj.get("temperature") in ("c","f") else "c",
            "days": obj.get("days") if obj.get("days") in (7,14,16) else 7}


def remote(url, params):
    req = urllib.request.Request(url + "?" + urllib.parse.urlencode(params),
                                 headers={"User-Agent": "pigMeteo/" + VERSION, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=15) as result:
        content = result.read(2_000_001)
    if len(content) > 2_000_000:
        raise ValueError("Réponse trop volumineuse.")
    data = json.loads(content)
    if not isinstance(data, dict) or data.get("error"):
        raise ValueError("Le service météo est momentanément indisponible.")
    return data


def search(query):
    if len(query.strip()) < 2:
        return {"places": []}
    q = query.strip()[:120]
    local = [CAUSSENS] if q.casefold().startswith("causs") or q == "32100" else []
    try:
        raw = remote(GEOCODING, {"name": q, "count": 12, "language": "fr", "format": "json"})
        found = []
        for r in raw.get("results", []):
            details = list(dict.fromkeys(str(r.get(k, "")) for k in ("admin2","admin1","country") if r.get(k)))
            try:
                p = place({"name": r.get("name"), "region": ", ".join(details),
                           "latitude": r.get("latitude"), "longitude": r.get("longitude")})
                found.append(p)
            except ValueError:
                pass
        for p in reversed(local):
            if not any(x["name"].casefold() == p["name"].casefold() and abs(x["latitude"] - p["latitude"]) < .05 and abs(x["longitude"] - p["longitude"]) < .05 for x in found):
                found.insert(0, p)
        return {"places": found}
    except Exception:
        if local:
            return {"places": local, "warning": "Recherche en ligne indisponible. Lieu local disponible."}
        raise RuntimeError("La recherche de lieux est indisponible. Vérifiez votre connexion Internet.") from None



class BiographyText(HTMLParser):
    """Treat the provider's HTML as text, never as executable markup."""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []
        self.skip = 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"):
            self.skip += 1
        if tag in ("p", "br", "div", "li"):
            self.parts.append(" ")

    def handle_endtag(self, tag):
        if tag in ("script", "style"):
            self.skip = max(0, self.skip - 1)
        if tag in ("p", "div", "li"):
            self.parts.append(" ")

    def handle_data(self, data):
        if not self.skip:
            self.parts.append(data)


def plain_text(value):
    parser = BiographyText()
    parser.feed(value if isinstance(value, str) else "")
    parser.close()
    return " ".join("".join(parser.parts).split())


def ephemeris(date):
    if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", date):
        raise ValueError("Date invalide.")
    day = dt.date.fromisoformat(date)
    path = CACHE / "ephemeris" / (date + ".json")
    cached = read_json(path, None)
    if isinstance(cached, dict) and cached.get("date") == date and cached.get("name"):
        return cached
    try:
        raw = remote(NOMINIS, {"jour": day.day, "mois": day.month, "annee": day.year})
        result = raw["response"]
        query = result["query"]
        if tuple(int(query[k]) for k in ("annee", "mois", "jour")) != (day.year, day.month, day.day):
            raise ValueError("Date inattendue.")
        saint = result["saintdujour"]
        name = plain_text(saint["nom"])[:150]
        if not name:
            raise ValueError("Fête indisponible.")
        description = plain_text(saint.get("description"))[:180]
        biography = plain_text(saint.get("contenu"))
        words = biography.split()
        # Prefer a complete short sentence; otherwise an explicitly marked excerpt.
        sentence = re.split(r"(?<=[.!?])\s+", biography, maxsplit=1)[0]
        if sentence and len(sentence.split()) <= 24 and len(sentence) <= 180:
            excerpt = sentence
        else:
            excerpt = " ".join(words[:24])[:177].rsplit(" ", 1)[0] + "…" if words else ""
        link = urllib.parse.urlsplit(str(saint.get("lien", "")))
        url = "https://nominis.cef.fr/"
        if link.hostname == "nominis.cef.fr" and link.path.startswith("/contenus/saint/"):
            url = url.rstrip("/") + link.path
        answer = {"date": date, "name": name, "description": description,
                  "excerpt": excerpt, "url": url}
        try:
            with LOCK:
                save_json(path, answer)
                files = sorted(path.parent.glob("*.json"), key=lambda f: f.stat().st_mtime, reverse=True)
                for f in files[90:]:
                    f.unlink()
        except OSError:
            pass
        return answer
    except Exception:
        raise RuntimeError("Éphéméride momentanément indisponible.") from None


def valid_forecast(data):
    return (isinstance(data, dict) and isinstance(data.get("current"), dict)
            and isinstance(data.get("daily"), dict) and isinstance(data["daily"].get("time"), list)
            and bool(data["daily"]["time"]) and isinstance(data.get("hourly"), dict)
            and isinstance(data["hourly"].get("time"), list) and bool(data["hourly"]["time"]))


def trim_cache():
    try:
        files = sorted(CACHE.glob("*.json"), key=lambda f: f.stat().st_mtime, reverse=True)
        for f in files[15:]:
            f.unlink()
    except OSError:
        pass


def forecast(p, force=False):
    p = place(p)
    path = CACHE / (key(p) + ".json")
    previous = read_json(path, None)
    if not isinstance(previous, dict) or not valid_forecast(previous.get("data")):
        previous = None
    try:
        age = max(0, time.time() - float(previous["downloaded_at"])) if previous else math.inf
    except (KeyError, ValueError, TypeError):
        previous, age = None, math.inf
    if not force and previous and age < 600:
        return {**previous, "source": "cache"}
    try:
        data = remote(FORECAST, {"latitude": p["latitude"], "longitude": p["longitude"],
            "current": CURRENT, "hourly": HOURLY, "daily": DAILY,
            "timezone": "auto", "forecast_days": 16, "temperature_unit": "celsius",
            "wind_speed_unit": "kmh", "precipitation_unit": "mm"})
        if not valid_forecast(data):
            raise ValueError("Prévisions incomplètes")
        result = {"data": data, "downloaded_at": time.time()}
        try:
            with LOCK:
                save_json(path, result)
                trim_cache()
        except OSError:
            pass
        return {**result, "source": "live"}
    except Exception:
        if previous:
            return {**previous, "source": "stale", "warning": "Connexion indisponible : dernières données enregistrées. Elles peuvent ne plus être à jour."}
        raise RuntimeError("Impossible de charger la météo. Vérifiez votre connexion Internet puis réessayez.") from None


class LocalServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = False


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass

    def send_content(self, status, content, mime):
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(content)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Security-Policy", "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'; object-src 'none'")
        self.end_headers()
        try:
            self.wfile.write(content)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def send_json(self, status, obj):
        self.send_content(status, json.dumps(obj, ensure_ascii=False, allow_nan=False).encode(), "application/json; charset=utf-8")

    def route(self):
        if self.headers.get("Host") != f"127.0.0.1:{self.server.server_port}":
            raise ValueError("Adresse locale incorrecte.")
        path = urllib.parse.urlsplit(self.path)
        prefix = "/" + self.server.token + "/"
        if not path.path.startswith(prefix):
            raise ValueError("Session locale invalide.")
        return path.path[len(prefix):], urllib.parse.parse_qs(path.query)

    def do_GET(self):
        try:
            route, query = self.route()
            if route in ("", "index.html", "style.css", "app.js"):
                filename = "index.html" if not route else route
                mime = {"index.html":"text/html; charset=utf-8","style.css":"text/css; charset=utf-8","app.js":"text/javascript; charset=utf-8"}[filename]
                self.send_content(200, (ROOT / filename).read_bytes(), mime)
            elif route == "api/settings":
                with LOCK:
                    self.send_json(200, settings())
            elif route == "api/search":
                self.send_json(200, search(query.get("q", [""])[0]))
            elif route == "api/ephemeris":
                self.send_json(200, ephemeris(query.get("date", [""])[0]))
            elif route == "api/forecast":
                p = {k: query.get(k, [""])[0] for k in ("name", "region", "latitude", "longitude")}
                self.send_json(200, forecast(p, query.get("force", ["0"])[0] == "1"))
            else:
                self.send_json(404, {"error":"Page introuvable."})
        except ValueError as exc:
            self.send_json(400, {"error": str(exc)})
        except RuntimeError as exc:
            self.send_json(503, {"error": str(exc)})
        except Exception:
            self.send_json(500, {"error":"Une erreur inattendue est survenue."})

    def do_POST(self):
        try:
            route, _ = self.route()
            expected = f"http://127.0.0.1:{self.server.server_port}"
            if route != "api/settings" or self.headers.get("Origin") != expected:
                self.send_json(403, {"error":"Accès refusé."})
                return
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= 30_000:
                raise ValueError("Réglages invalides.")
            new = settings(json.loads(self.rfile.read(size)))
            with LOCK:
                save_json(DATA / "settings.json", new)
            self.send_json(200, new)
        except (ValueError, TypeError):
            self.send_json(400, {"error":"Réglages invalides."})
        except Exception:
            self.send_json(500, {"error":"Impossible d’enregistrer les réglages."})


def start_server():
    server = LocalServer(("127.0.0.1", 0), Handler)
    server.token = secrets.token_urlsafe(24)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, f"http://127.0.0.1:{server.server_port}/{server.token}/index.html"


DESKTOP_ENTRY = """[Desktop Entry]
Type=Application
Name=pigMétéo
Comment=Météo locale — Service Présipautaire de Météorologie
Exec=/usr/bin/pigmeteo
Icon=pigmeteo
Terminal=false
StartupNotify=true
StartupWMClass=pigmeteo
Categories=Utility;
"""


def safe_user_path(path, home):
    """Only use ordinary paths strictly inside the user's home."""
    if not path.is_absolute() or path == home or not path.is_relative_to(home):
        return False
    return all(not p.is_symlink() for p in (path, *path.parents) if p != home and p.is_relative_to(home))


def seed_desktop_shortcut(home, desktop, config):
    marker = config / "desktop-shortcut-initialized"
    if not safe_user_path(desktop, home) or not desktop.is_dir() or not safe_user_path(marker, home):
        return False
    if marker.is_file():
        return False
    target = desktop / "pigmeteo.desktop"
    # Respect existing launchers, including a previous installation or a manual link.
    for entry in desktop.glob("*.desktop"):
        if entry.is_symlink() or not entry.is_file():
            continue
        try:
            if entry.stat().st_size > 100_000:
                continue
            content = entry.read_text(encoding="utf-8")
        except (OSError, UnicodeError):
            continue
        if re.search(r"(?m)^Exec=(?:/usr/bin/)?pigmeteo(?:[ \t]|$)", content):
            save_json(marker, {"initialized": True})
            return False
    if target.exists() or target.is_symlink():
        return False
    try:
        # Atomic exclusive creation; never replace any existing user file.
        fd = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o755)
        with os.fdopen(fd, "w", encoding="utf-8") as file:
            file.write(DESKTOP_ENTRY)
            os.fchmod(file.fileno(), 0o755)
        try:
            subprocess.run(["gio", "set", "-t", "string", str(target), "metadata::trusted", "true"],
                           check=False, capture_output=True, timeout=5)
        except (OSError, subprocess.SubprocessError):
            pass
        save_json(marker, {"initialized": True})
        return True
    except OSError:
        return False


def ensure_desktop_shortcut():
    if os.geteuid() == 0:
        return False
    try:
        home = Path.home().resolve()
        value = subprocess.check_output(["xdg-user-dir", "DESKTOP"], text=True, timeout=5).strip()
        if not value:
            return False
        return seed_desktop_shortcut(home, Path(value), DATA)
    except (OSError, ValueError, subprocess.SubprocessError):
        return False


def main():
    parser = argparse.ArgumentParser(description="pigMétéo — application météo pigOSx")
    parser.add_argument("--version", action="version", version=VERSION)
    parser.add_argument("--browser", action="store_true", help="Mode de secours dans votre navigateur")
    parser.add_argument("--desktop-shortcut", action="store_true", help="Initialiser le raccourci de bureau une seule fois")
    args = parser.parse_args()
    if args.desktop_shortcut:
        ensure_desktop_shortcut()
        return 0
    ensure_desktop_shortcut()
    if args.browser:
        import webbrowser
        server, url = start_server()
        print("pigMétéo est ouvert dans votre navigateur. Ctrl+C pour fermer.")
        webbrowser.open(url)
        try:
            threading.Event().wait()
        except KeyboardInterrupt:
            server.shutdown()
        return
    try:
        import gi
        gi.require_version("Gtk", "3.0")
        try:
            gi.require_version("WebKit2", "4.1")
        except ValueError:
            gi.require_version("WebKit2", "4.0")
        from gi.repository import Gtk, Gio, WebKit2, Gdk, GLib
    except (ImportError, ValueError):
        print("Composants graphiques manquants. Installez le paquet pigmeteo avec APT.", file=sys.stderr)
        return 1

    class Application(Gtk.Application):
        def __init__(self):
            super().__init__(application_id="org.pigosx.pigmeteo")
            self.window = None
            self.server = None

        def do_activate(self):
            if self.window:
                self.window.present()
                return
            self.server, url = start_server()
            self.window = Gtk.ApplicationWindow(application=self)
            self.window.set_title("pigMétéo")
            self.window.set_wmclass("pigmeteo", "pigmeteo")
            self.window.set_icon_name("pigmeteo")
            self.window.set_default_size(1200, 800)
            self.window.set_size_request(650, 540)
            web = WebKit2.WebView()
            web.get_settings().set_enable_developer_extras(False)
            self.window.add(web)
            gtk_settings = Gtk.Settings.get_default()

            def theme_info():
                theme = str(gtk_settings.get_property("gtk-theme-name") or "").lower()
                is_dark = bool(gtk_settings.get_property("gtk-application-prefer-dark-theme")) or any(x in theme for x in ("dark","midnight","night","nuit"))
                context = self.window.get_style_context()
                for name in ("theme_bg_color", "window_bg_color"):
                    found, color = context.lookup_color(name)
                    if found:
                        luminance = .2126 * color.red + .7152 * color.green + .0722 * color.blue
                        if luminance < .42:
                            is_dark = True
                        break
                accent = ""
                found, color = context.lookup_color("theme_selected_bg_color")
                if found:
                    accent = "#%02x%02x%02x" % tuple(round(max(0, min(1, v)) * 255) for v in (color.red, color.green, color.blue))
                return is_dark, accent

            def sync_theme(*unused):
                is_dark, accent = theme_info()
                script = "window.setSystemTheme && window.setSystemTheme(" + json.dumps(is_dark) + "," + json.dumps(accent) + ");"
                try:
                    web.run_javascript(script, None, None, None)
                except (AttributeError, TypeError):
                    try:
                        web.evaluate_javascript(script, -1, None, None, None, None, None)
                    except (AttributeError, TypeError):
                        pass

            def policy(view, decision, kind):
                if kind in (WebKit2.PolicyDecisionType.NAVIGATION_ACTION, WebKit2.PolicyDecisionType.NEW_WINDOW_ACTION):
                    uri = decision.get_navigation_action().get_request().get_uri()
                    if uri.startswith(url.rsplit("/", 1)[0] + "/"):
                        return False
                    decision.ignore()
                    if uri.startswith(("https://open-meteo.com/", "https://www.geonames.org/", "https://creativecommons.org/", "https://nominis.cef.fr/")):
                        try:
                            Gio.AppInfo.launch_default_for_uri(uri, None)
                        except GLib.Error:
                            pass
                    return True
                return False

            web.connect("decide-policy", policy)
            web.connect("load-changed", lambda v, event: sync_theme() if event == WebKit2.LoadEvent.FINISHED else None)
            gtk_settings.connect("notify::gtk-theme-name", sync_theme)
            gtk_settings.connect("notify::gtk-application-prefer-dark-theme", sync_theme)
            is_dark, accent = theme_info()
            web.load_uri(url + "?system_dark=" + ("1" if is_dark else "0") + "&system_accent=" + urllib.parse.quote(accent))
            self.window.show_all()

        def do_shutdown(self):
            if self.server:
                self.server.shutdown()
                self.server.server_close()
            Gtk.Application.do_shutdown(self)

    return Application().run([])


if __name__ == "__main__":
    sys.exit(main() or 0)
