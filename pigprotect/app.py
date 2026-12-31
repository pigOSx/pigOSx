#!/usr/bin/python3
"""pigProtect — scanner local sans privilèges, avec le moteur ClamAV."""
import collections
import os
import pathlib
import re
import shutil
import stat
import subprocess
import threading
from dataclasses import dataclass

VERSION = "0.1.0"
SCANNER = "/usr/bin/clamscan"

@dataclass
class Result:
    state: str
    message: str
    files: int | None
    alerts: int | None
    errors: int | None

def summarize(code, output, cancelled=False):
    def value(label):
        matches = re.findall(r"^" + label + r":\s*(\d+)\s*$", output, re.M)
        return int(matches[-1]) if matches else None
    files, alerts, errors = (value(x) for x in ("Scanned files", "Infected files", "Total errors"))
    if cancelled:
        state, message = "warning", "Analyse interrompue. Résultat incomplet."
    elif code == 1 or (alerts is not None and alerts > 0):
        state, message = "danger", "Alertes détectées : examine le rapport. Des limites d’analyse peuvent aussi déclencher une alerte."
    elif code != 0 or not files or alerts != 0 or (errors is not None and errors > 0) or re.search(r"(?im)^(?:ERROR:|WARNING:|LibClamAV Error:)|\b(?:Access denied|Permission denied|Can't access)\b", output):
        state, message = "warning", "Analyse incomplète ou moteur indisponible. Consulte le rapport."
    else:
        state, message = "success", "Aucune menace détectée dans les fichiers analysés."
    return Result(state, message, files, alerts, errors)

def scan_command(target, scanner=SCANNER):
    p = pathlib.Path(os.path.abspath(os.path.expanduser(os.fspath(target))))
    info = p.lstat()
    if not (stat.S_ISDIR(info.st_mode) or stat.S_ISREG(info.st_mode)):
        raise ValueError("Sélectionne un dossier ou un fichier ordinaire, pas un lien ni un périphérique.")
    return [scanner, "--recursive=yes", "--infected", "--follow-dir-symlinks=0",
            "--follow-file-symlinks=0", "--cross-fs=no", "--official-db-only=yes",
            "--fail-if-cvd-older-than=7", "--alert-exceeds-max=yes", str(p)]

def command_text(args):
    try:
        p = subprocess.run(args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=12, check=False)
        return p.returncode, p.stdout.strip()
    except (OSError, subprocess.TimeoutExpired) as exc:
        return 2, str(exc)

def engine_status():
    code, version = command_text([SCANNER, "--version"])
    fresh = command_text(["systemctl", "is-active", "clamav-freshclam.service"])[0] == 0
    timer = command_text(["systemctl", "is-active", "pigprotect-update.timer"])[0] == 0
    return (version if code == 0 else "Moteur non disponible : " + version, fresh, timer)

def default_downloads():
    code, result = command_text(["xdg-user-dir", "DOWNLOAD"])
    return result if code == 0 and result and os.path.isdir(result) else str(pathlib.Path.home() / "Téléchargements")

class Runner:
    def __init__(self):
        self.lock = threading.Lock()
        self.process = None
        self.cancelled = threading.Event()

    def cancel(self):
        self.cancelled.set()
        with self.lock:
            if self.process and self.process.poll() is None:
                self.process.terminate()
                proc = self.process
                def force_stop():
                    try:
                        proc.wait(timeout=4)
                    except subprocess.TimeoutExpired:
                        proc.kill()
                threading.Thread(target=force_stop, daemon=True).start()

    def run(self, target, on_line):
        lines = collections.deque(maxlen=4000)
        code = 2
        try:
            cmd = scan_command(target)
            with self.lock:
                if self.cancelled.is_set():
                    return summarize(2, "", True)
                self.process = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                                text=True, errors="replace", bufsize=1)
            with self.process.stdout as stream:
                for line in stream:
                    line = line.rstrip("\r\n")
                    lines.append(line)
                    on_line(line)
            code = self.process.wait()
        except (OSError, ValueError) as exc:
            on_line(str(exc))
            lines.append(str(exc))
        finally:
            with self.lock:
                self.process = None
        return summarize(code, "\n".join(lines), self.cancelled.is_set())

def main():
    import gi
    gi.require_version("Gtk", "3.0")
    from gi.repository import Gtk, Gdk, GLib

    class Window(Gtk.ApplicationWindow):
        def __init__(self, app):
            super().__init__(application=app, title="pigProtect — Sécurité")
            self.set_default_size(850, 620)
            self.set_size_request(650, 505)
            self.set_icon_name("pigprotect")
            self.runner = None
            self.controls = []
            self.report_lines = 0
            self.connect("delete-event", self.on_close)
            css = Gtk.CssProvider()
            css.load_from_data(b"""
                .protect-header { background: #10243b; color: #effbff; padding: 18px; border-radius: 12px; }
                .protect-title { font-size: 25px; font-weight: 800; color: #effbff; }
                .protect-subtitle { color: #b7d7e3; font-size: 13px; }
                .protect-card { border: 1px solid alpha(currentColor,.18); border-radius: 12px; padding: 13px; }
                .protect-label { font-weight: 700; font-size: 14px; }
                .protect-action { background-image: none; background-color: #087c87; color: white; font-weight: 700; border-radius: 8px; padding: 10px 12px; }
                .protect-action:hover { background-color: #096b75; }
                .protect-success { color: #16835d; font-weight: bold; }
                .protect-warning { color: #b07816; font-weight: bold; }
                .protect-danger { color: #d04c50; font-weight: bold; }
                .protect-footer { font-size: 11px; }
            """)
            Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
            root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12, margin=18)
            self.add(root)
            head = Gtk.Box(spacing=14)
            head.get_style_context().add_class("protect-header")
            head.pack_start(Gtk.Image.new_from_icon_name("pigprotect", Gtk.IconSize.DIALOG), False, False, 0)
            ht = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=3)
            ht.pack_start(self.label("pigProtect", "protect-title"), False, False, 0)
            ht.pack_start(self.label("Sécurité des fichiers • moteur ClamAV", "protect-subtitle"), False, False, 0)
            head.pack_start(ht, True, True, 0)
            root.pack_start(head, False, False, 0)
            status = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
            status.get_style_context().add_class("protect-card")
            line = Gtk.Box(spacing=8)
            line.pack_start(self.label("Moteur et mises à jour", "protect-label"), True, True, 0)
            refresh = Gtk.Button(label="Actualiser l’état")
            refresh.connect("clicked", lambda *_: self.refresh())
            line.pack_end(refresh, False, False, 0)
            status.pack_start(line, False, False, 0)
            self.engine = self.label("Vérification du moteur…")
            self.updates = self.label("")
            status.pack_start(self.engine, False, False, 0)
            status.pack_start(self.updates, False, False, 0)
            root.pack_start(status, False, False, 0)
            root.pack_start(self.label("Analyser à la demande", "protect-label"), False, False, 0)
            actions = Gtk.FlowBox(selection_mode=Gtk.SelectionMode.NONE, homogeneous=True, max_children_per_line=4)
            for title, target in [("Téléchargements", default_downloads), ("Dossier personnel", lambda: str(pathlib.Path.home())),
                                  ("Choisir un fichier…", lambda: self.choose(False)), ("Choisir un dossier…", lambda: self.choose(True))]:
                button = Gtk.Button(label=title)
                button.get_style_context().add_class("protect-action")
                button.connect("clicked", lambda b, f=target: self.start(f()))
                self.controls.append(button)
                actions.add(button)
            root.pack_start(actions, False, False, 0)
            line = Gtk.Box(spacing=8)
            self.result = self.label("Prêt pour une analyse.")
            self.result.set_line_wrap(True)
            line.pack_start(self.result, True, True, 0)
            self.spinner = Gtk.Spinner()
            line.pack_start(self.spinner, False, False, 0)
            self.stop = Gtk.Button(label="Arrêter")
            self.stop.set_sensitive(False)
            self.stop.connect("clicked", lambda *_: self.runner.cancel() if self.runner else None)
            line.pack_end(self.stop, False, False, 0)
            root.pack_start(line, False, False, 0)
            root.pack_start(self.label("Rapport d’analyse", "protect-label"), False, False, 0)
            sc = Gtk.ScrolledWindow()
            sc.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
            sc.set_shadow_type(Gtk.ShadowType.IN)
            self.view = Gtk.TextView(editable=False, cursor_visible=False, monospace=True, wrap_mode=Gtk.WrapMode.WORD_CHAR)
            self.view.set_left_margin(10)
            self.view.set_right_margin(10)
            self.view.set_top_margin(8)
            sc.add(self.view)
            root.pack_start(sc, True, True, 0)
            foot = self.label("Analyse locale, sans suppression automatique. Pas de protection en temps réel.", "protect-footer")
            root.pack_start(foot, False, False, 0)
            self.refresh()

        def label(self, text, style=None):
            lbl = Gtk.Label(label=text, xalign=0)
            lbl.set_line_wrap(True)
            if style:
                lbl.get_style_context().add_class(style)
            return lbl

        def refresh(self):
            self.engine.set_text("Vérification du moteur…")
            def worker():
                GLib.idle_add(self.show_status, *engine_status())
            threading.Thread(target=worker, daemon=True).start()

        def show_status(self, version, fresh, timer):
            self.engine.set_text(version)
            self.updates.set_text("Signatures : " + ("service actif" if fresh else "service inactif") +
                                  "  •  Moteur / application : " + ("planification active" if timer else "planification inactive"))
            return False

        def choose(self, directory):
            chooser = Gtk.FileChooserDialog(title="Choisir le dossier" if directory else "Choisir le fichier",
                        parent=self, action=Gtk.FileChooserAction.SELECT_FOLDER if directory else Gtk.FileChooserAction.OPEN)
            chooser.add_buttons("Annuler", Gtk.ResponseType.CANCEL, "Analyser", Gtk.ResponseType.OK)
            result = chooser.get_filename() if chooser.run() == Gtk.ResponseType.OK else None
            chooser.destroy()
            return result

        def append(self, text):
            buf = self.view.get_buffer()
            buf.insert(buf.get_end_iter(), text + "\n")
            if buf.get_line_count() > 2000:
                buf.delete(buf.get_start_iter(), buf.get_iter_at_line(200))
            return False

        def start(self, target):
            if not target or self.runner:
                return
            self.view.get_buffer().set_text("")
            self.append("Cible : " + target + "\nAnalyse en cours… Le moteur peut prendre du temps à charger.")
            self.set_result("Analyse en cours…")
            for b in self.controls:
                b.set_sensitive(False)
            self.stop.set_sensitive(True)
            self.spinner.start()
            self.runner = Runner()
            runner = self.runner
            def worker():
                outcome = runner.run(target, lambda line: GLib.idle_add(self.append, line))
                GLib.idle_add(self.finish, outcome)
            threading.Thread(target=worker, daemon=True).start()

        def set_result(self, message, state=None):
            ctx = self.result.get_style_context()
            for s in ("success", "warning", "danger"):
                ctx.remove_class("protect-" + s)
            if state:
                ctx.add_class("protect-" + state)
            self.result.set_text(message)

        def finish(self, result):
            self.runner = None
            self.spinner.stop()
            self.stop.set_sensitive(False)
            for b in self.controls:
                b.set_sensitive(True)
            def value(v):
                return "—" if v is None else str(v)
            self.set_result(result.message + "\n" + value(result.files) + " fichiers • " + value(result.alerts) + " alertes", result.state)
            return False

        def on_close(self, *_):
            if self.runner:
                self.runner.cancel()
            return False

    app = Gtk.Application(application_id="org.pigosx.pigprotect")
    def activate(application):
        win = application.get_active_window() or Window(application)
        win.show_all()
        win.present()
    app.connect("activate", activate)
    return app.run(None)

if __name__ == "__main__":
    raise SystemExit(main())
