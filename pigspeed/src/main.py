#!/usr/bin/env python3
"""pigSpeed — interface native GTK de LibreSpeed."""
import csv
import datetime as dt
import json
import math
import os
from pathlib import Path
import re
import shutil
import signal
import subprocess
import sys
import threading
import time
import tempfile

VERSION = "2.1.0"
# Graphical integration tests are isolated from the real user's data and never use the Internet.
SMOKE = "--smoke-test" in sys.argv
SMOKE_DIR = tempfile.TemporaryDirectory(prefix="pigspeed-test-") if SMOKE else None
if SMOKE_DIR:
    os.environ["XDG_DATA_HOME"] = SMOKE_DIR.name + "/data"
    os.environ["XDG_CONFIG_HOME"] = SMOKE_DIR.name + "/config"
DATA = Path(os.environ.get("XDG_DATA_HOME", str(Path.home() / ".local/share"))) / "pigspeed"
CONFIG = Path(os.environ.get("XDG_CONFIG_HOME", str(Path.home() / ".config"))) / "pigspeed"
HISTORY = DATA / "historique.json"


def number(value):
    if isinstance(value, bool):
        raise ValueError("Mesure invalide")
    result = float(value)
    if not math.isfinite(result) or result < 0:
        raise ValueError("Mesure invalide")
    return result


def isp_name(value):
    """Use only the operator returned by the test. Never infer it from a Wi-Fi name."""
    raw = re.sub(r"^AS\d+\s+", "", str(value or "").strip(), flags=re.I)
    raw = " ".join(raw.split())[:100]
    if not raw or re.fullmatch(r"AS\d+",raw,re.I):
        return "Non identifié"
    for pattern,name in ((r"\borange\b","Orange"),(r"\bsfr\b|societe francaise du radiotelephone","SFR"),
            (r"\bbouygues\b","Bouygues Telecom"),(r"\bfree(?: sas| mobile)?\b|\bproxad\b","Free")):
        if re.search(pattern,raw,re.I):
            return name
    return raw

def test_command(server="auto", profile="fibre"):
    # All flags are supported by LibreSpeed CLI 1.0.12; keep the engine in Mbps.
    duration, streams, payload = (15, 8, 4096) if profile == "fibre" else (8, 4, 1024)
    cmd = ["librespeed-cli", "--json", "--simple", "--secure", "--no-icmp",
           "--duration", str(duration), "--concurrent", str(streams), "--upload-size", str(payload)]
    if server != "auto":
        if not re.fullmatch(r"[0-9]+", str(server)):
            raise ValueError("Identifiant de serveur invalide")
        cmd += ["--server", str(server)]
    return cmd


def parse_result(raw, elapsed=None):
    """JSON values are Mbps (despite misleading help in older versions).
    If --simple output is present, validate the explicitly labelled Mbps values.
    Do not guess missing rates or silently rescale units.
    """
    candidates = []
    try:
        candidates.append(json.loads(raw.strip()))
    except (ValueError, TypeError):
        decoder = json.JSONDecoder()
        for match in re.finditer(r'[\[{]', raw):
            try:
                obj, _ = decoder.raw_decode(raw, match.start())
                candidates.append(obj)
            except ValueError:
                pass
    for candidate in candidates:
        for record in candidate if isinstance(candidate, list) else [candidate]:
            if not isinstance(record, dict):
                continue
            try:
                result = {k: number(record[k]) for k in ("download", "upload", "ping", "jitter")}
            except (TypeError, KeyError, ValueError):
                continue
            if result["download"] <= 0 or result["upload"] <= 0:
                continue
            server = record.get("server") or {}
            client = record.get("client") or {}
            result.update({
                "date": dt.datetime.now().astimezone().isoformat(timespec="seconds"),
                "server": str(server.get("name", "Serveur LibreSpeed")) if isinstance(server, dict) else str(server),
                "isp": str(client.get("org", "")) if isinstance(client, dict) else "",
                "bytes_sent": int(max(0, number(record.get("bytes_sent") or 0))),
                "bytes_received": int(max(0, number(record.get("bytes_received") or 0))),
            })
            # Compare the same run's two representations, not a second speed test.
            for field, english, byte_field in (("download","Download","bytes_received"),("upload","Upload","bytes_sent")):
                matches = re.findall(r"(?i)"+english+r"\s+rate:\s*([0-9]+(?:[.,][0-9]+)?)\s*(?:Mbps|Mbit/s)\b", raw)
                if matches:
                    explicit = float(matches[-1].replace(",","."))
                    if abs(explicit-result[field]) > max(.08,.02*explicit):
                        raise ValueError("Le moteur a fourni deux débits incohérents dans le même test. Essayez un autre serveur.")
                # Total process time makes this only a conservative lower-bound check.
                # A reported throughput much lower than bytes actually moved over the whole run is inconsistent.
                if elapsed and result[byte_field] > 0:
                    minimum = result[byte_field]*8/elapsed/1e6
                    if minimum > max(result[field]*1.8,result[field]+2):
                        raise ValueError("Débit incohérent avec le volume réellement transféré. Essayez un autre serveur.")
            if elapsed:
                result["seconds"] = round(elapsed,1)
            return result
    raise ValueError("Le serveur n’a retourné aucune mesure complète et exploitable.")


def parse_servers(raw):
    servers = []
    for line in raw.splitlines():
        # LibreSpeed releases commonly use "12: Paris, France (...) (https://...)".
        match = re.match(r'^\s*(\d+)\s*[:)]\s*(.+?)\s*$', line)
        if match:
            name = re.split(r'\s+\(https?://|\s*\[Sponsor:', match.group(2), maxsplit=1)[0].strip()
            servers.append((match.group(1), name))
    return list(dict(servers).items())


def load_history():
    try:
        entries = json.loads(HISTORY.read_text(encoding="utf-8"))
        if not isinstance(entries, list):
            return []
        validated = []
        for r in entries:
            if not isinstance(r, dict) or not all(k in r for k in ("date","download","upload","ping","jitter","server")):
                continue
            try:
                clean = {k: number(r[k]) for k in ("download","upload","ping","jitter")}
                clean.update(date=str(r["date"]),server=str(r["server"]),isp=str(r.get("isp","")),
                    bytes_sent=int(number(r.get("bytes_sent",0))), bytes_received=int(number(r.get("bytes_received",0))))
                if r.get("seconds"):
                    clean["seconds"]=number(r["seconds"])
                if r.get("profile"):
                    clean["profile"]=str(r["profile"])
                validated.append(clean)
            except (TypeError, ValueError, OverflowError):
                continue
        return validated[:500]
    except (OSError, ValueError):
        return []


def save_history(entries):
    DATA.mkdir(parents=True, exist_ok=True)
    tmp = HISTORY.with_suffix(".tmp")
    tmp.write_text(json.dumps(entries[:500], ensure_ascii=False, indent=2), encoding="utf-8")
    os.chmod(tmp, 0o600)
    tmp.replace(HISTORY)


def readable_date(value):
    try:
        return dt.datetime.fromisoformat(value).astimezone().strftime("%d/%m/%Y · %H:%M")
    except (ValueError, TypeError):
        return str(value)


def fr_number(value, digits=1):
    try:
        return f"{float(value):,.{digits}f}".replace(",", " ").replace(".", ",")
    except (ValueError, TypeError):
        return "—"


def gauge_scale(value):
    for limit in (100,250,500,1000,2500,5000,10000,25000,50000,100000):
        if value <= limit:
            return float(limit)
    return math.ceil(value/100000)*100000.0

def network_interface():
    try:
        for family in (["ip","route","show","default"],["ip","-6","route","show","default"]):
            p = subprocess.run(family, capture_output=True, text=True, timeout=3)
            m = re.search(r"\bdev\s+(\S+)",p.stdout)
            if m and re.fullmatch(r"[a-zA-Z0-9_.:-]+",m.group(1)):
                return m.group(1)
    except (OSError,subprocess.SubprocessError):
        pass
    return None

def link_description():
    try:
        p = subprocess.run(["ip", "route", "show", "default"], capture_output=True, text=True, timeout=3)
        m = re.search(r"\bdev\s+(\S+)", p.stdout)
        if not m:
            return "Connexion active non identifiée"
        iface = m.group(1)
        if not re.fullmatch(r"[a-zA-Z0-9_.:-]+", iface):
            return "Connexion active"
        sysfs = Path("/sys/class/net") / iface
        wifi = (sysfs / "wireless").is_dir()
        speed = ""
        try:
            v = int((sysfs / "speed").read_text().strip())
            if v > 0 and not wifi:
                speed = f" · lien local {v} Mbit/s"
        except (ValueError, OSError):
            pass
        return ("Wi-Fi" if wifi else "Réseau") + f" · {iface}" + speed
    except (OSError, subprocess.SubprocessError):
        return "Interface réseau non identifiée"


def self_test():
    record = {"download": 946.21, "upload": 618.3, "ping": 8.2, "jitter": 1.1,
              "server": {"name": "Test"}, "client": {"org": "Exemple", "ip":"192.0.2.1"},
              "bytes_sent": 1000, "bytes_received": 1200}
    for raw in [json.dumps(record), json.dumps([record]), "Log\n" + json.dumps([record])]:
        p = parse_result(raw)
        assert p["download"] == 946.21 and p["server"] == "Test" and "ip" not in p
    assert parse_servers("Liste\n12: Paris, France (Test) (https://test.example) [Sponsor: X]\n3: Lyon, France") == [("12","Paris, France (Test)"),("3","Lyon, France")]
    try:
        parse_result('{"download":0,"upload":2,"ping":1,"jitter":1}')
        raise AssertionError("Zero value accepted")
    except ValueError:
        pass
    assert fr_number(1234.5) == "1 234,5"
    assert gauge_scale(1) == 100 and gauge_scale(1001) == 2500
    assert isp_name("AS3215 Orange S.A.")=="Orange"
    assert isp_name("SFR SA")=="SFR"
    assert isp_name("AS12345")=="Non identifié"
    assert "--concurrent" in test_command() and test_command()[test_command().index("--concurrent")+1] == "8"
    assert test_command("42","quick")[-2:] == ["--server","42"]
    coherent = json.dumps(record) + "\nDownload rate: 946.21 Mbps\nUpload rate: 618.30 Mbps"
    assert parse_result(coherent)["upload"] == 618.3
    try:
        parse_result(json.dumps(record) + "\nDownload rate: 0.05 Mbps")
        raise AssertionError("Inconsistent Mbps value accepted")
    except ValueError:
        pass
    try:
        bad=dict(record,download=.05,bytes_received=1000000000)
        parse_result(json.dumps(bad),30)
        raise AssertionError("Inconsistent bytes/s accepted")
    except ValueError:
        pass
    print("Autotests pigSpeed : OK")


if "--self-test" in sys.argv:
    self_test()
    sys.exit(0)

import gi
gi.require_version("Gtk", "3.0")
gi.require_foreign("cairo")
from gi.repository import Gtk, Gdk, GLib, Pango

CSS = b"""
window.pigspeed.dark {background-color:#101520;color:#f4f6fb;}
window.pigspeed.light {background-color:#f0f3f9;color:#182234;}
.pig-card {border-radius:18px;padding:10px;}
.dark .pig-card {background-image:linear-gradient(145deg,#202b3e,#151d2b);border:1px solid #34445d;color:#eef3fc;}
.light .pig-card {background-image:linear-gradient(145deg,#ffffff,#f9fbfe);border:1px solid #d5deeb;color:#17233a;}
.pig-title {font-size:23px;font-weight:800;}
.pig-sub {font-size:11px;}
.dark .pig-sub,.dark .pig-unit {color:#b4c3d9;}
.light .pig-sub,.light .pig-unit {color:#506078;}
.pig-value {font-size:35px;font-weight:800;letter-spacing:-1px;}
.pig-value-sm {font-size:24px;font-weight:800;}
.pig-unit {font-size:11px;}
.pig-meter-title {font-size:12px;font-weight:800;letter-spacing:1px;}
.dark .pig-download {color:#48d6ec;}
.dark .pig-upload {color:#ff91c8;}
.light .pig-download {color:#007b9a;}
.light .pig-upload {color:#ac326c;}
.pig-live {font-size:13px;font-weight:700;}
.pig-start {background-image:linear-gradient(145deg,#f83c92,#a537e0 58%,#5636c5);color:white;border:3px solid #ffc0e4;border-radius:86px;padding:8px;box-shadow:0 0 16px rgba(238,76,176,.38);}
.pig-start:hover {background-image:linear-gradient(145deg,#ff82b7,#bf52ff 58%,#6947dc);border-color:#ffffff;box-shadow:0 0 24px rgba(238,76,176,.55);}
.pig-start:active {background-image:linear-gradient(145deg,#db338b,#8735d1);border-color:#eeacff;}
.pig-start:disabled {background-image:none;background-color:alpha(@theme_fg_color,.10);color:alpha(@theme_fg_color,.52);border-color:transparent;box-shadow:none;}
.pig-start.running {background-image:linear-gradient(145deg,#ff5c77,#bc2855);border-color:#ffb6c8;}
.pig-go-word {font-size:38px;font-weight:900;letter-spacing:1px;color:#ffffff;}
.pig-go-hint {font-size:11px;font-weight:800;letter-spacing:1px;color:#ffe9f7;}
.pig-go-spark {font-size:27px;font-weight:800;color:#fff4ab;}
.pig-summary {font-size:12px;font-weight:700;}
.pig-status {font-size:13px;font-weight:700;}
.pig-section {font-size:16px;font-weight:800;}
 .pig-operator {border-radius:11px;padding:6px 10px;font-size:12px;font-weight:700;}
.dark .pig-operator {background-color:#26334a;color:#c5eafb;border:1px solid #40536d;}
.light .pig-operator {background-color:#dbe9f4;color:#214a71;border:1px solid #c5d6e5;}
button.pig-control {border-radius:9px;padding:7px 12px;}
.pig-tabs button {padding:7px 12px;font-weight:700;}
"""


def label(text="", cls=None, align=0):
    w = Gtk.Label(label=text)
    w.set_xalign(align)
    if cls:
        w.get_style_context().add_class(cls)
    return w


def box(vertical=True, spacing=8):
    return Gtk.Box(orientation=Gtk.Orientation.VERTICAL if vertical else Gtk.Orientation.HORIZONTAL, spacing=spacing)


def card():
    b = box(True, 8)
    b.get_style_context().add_class("pig-card")
    return b


def button(text, cb, cls="pig-control"):
    b = Gtk.Button(label=text)
    b.get_style_context().add_class(cls)
    b.connect("clicked", cb)
    return b


def clipped(w, max_chars=90):
    w.set_ellipsize(Pango.EllipsizeMode.END)
    w.set_max_width_chars(max_chars)
    return w


class PigSpeed(Gtk.ApplicationWindow):
    def __init__(self, app):
        super().__init__(application=app, title="pigSpeed")
        self.get_style_context().add_class("pigspeed")
        self.set_default_size(960, 600)
        self.set_size_request(760, 500)
        self.set_icon_name("pigspeed")
        self.history = load_history()
        self.process = None
        self.lock = threading.Lock()
        self.cancel = threading.Event()
        self.busy = False
        self.listing = False
        self.closed = False
        self.active_result = None
        self.started_at = 0
        try:
            self.dark = (CONFIG/"theme.txt").read_text().strip() != "light"
        except OSError:
            self.dark = True
        self.finished_session = False
        self.connect("delete-event", self.on_close)
        self.create_ui()
        self.apply_theme()
        self.refresh_history()
        self.show_result(None)
        self.status.set_text("PRÊT · aucun test lancé")
        GLib.timeout_add(80, self.tick)
        threading.Thread(target=self.refresh_link, daemon=True).start()

    def create_ui(self):
        top = Gtk.HeaderBar(title="pigSpeed")
        top.set_show_close_button(True)
        self.set_titlebar(top)
        top.pack_end(button("À propos", self.about))
        self.theme_button = button("◐", self.toggle_theme)
        self.theme_button.set_tooltip_text("Changer le thème clair / sombre")
        top.pack_end(self.theme_button)

        root = box(True, 12)
        root.set_margin_start(18); root.set_margin_end(18)
        root.set_margin_top(12); root.set_margin_bottom(12)
        self.add(root)
        nav = box(False, 10)
        icon = Gtk.Image.new_from_icon_name("pigspeed", Gtk.IconSize.DIALOG)
        icon.set_pixel_size(36)
        nav.pack_start(icon, False, False, 0)
        brand = box(True, 0)
        brand.pack_start(label("pigSpeed", "pig-title"), False, False, 0)
        self.link = clipped(label("Détection du réseau…", "pig-sub"), 40)
        brand.pack_start(self.link, False, False, 0)
        nav.pack_start(brand, True, True, 0)
        self.stack = Gtk.Stack()
        self.stack.set_transition_type(Gtk.StackTransitionType.CROSSFADE)
        self.stack.set_transition_duration(180)
        switch = Gtk.StackSwitcher()
        switch.set_stack(self.stack)
        switch.get_style_context().add_class("pig-tabs")
        nav.pack_end(switch, False, False, 0)
        self.operator_label = clipped(label("Opérateur : —","pig-operator",.5), 27)
        self.operator_label.set_tooltip_text("Opérateur Internet retourné pendant la mesure (peut être la sortie d’un VPN)")
        nav.pack_end(self.operator_label,False,False,0)
        root.pack_start(nav, False, False, 0)
        root.pack_start(self.stack, True, True, 0)

        dashboard = box(True, 10)
        self.stack.add_titled(dashboard, "dashboard", "Mesure")
        line = box(False, 8)
        self.servers = Gtk.ComboBoxText()
        self.servers.append("auto", "Serveur automatique")
        self.servers.set_active_id("auto")
        self.servers.set_hexpand(True)
        line.pack_start(self.servers, True, True, 0)
        self.refresh_button = button("↻ Serveurs", self.list_servers)
        self.refresh_button.set_tooltip_text("Actualiser la liste des serveurs")
        line.pack_start(self.refresh_button, False, False, 0)
        self.mode = Gtk.ComboBoxText()
        self.mode.append("fibre", "Fibre · Turbo")
        self.mode.append("quick", "Rapide")
        self.mode.set_active_id("fibre")
        self.mode.set_tooltip_text("Fibre : 15 s par débit, 8 flux parallèles. Rapide : 8 s, 4 flux.")
        line.pack_end(self.mode, False, False, 0)
        dashboard.pack_start(line, False, False, 0)

        meters = Gtk.Grid(column_spacing=11, row_spacing=0, column_homogeneous=False)
        self.metrics = {}
        self.gauges = {}
        self.visual = {"download":0.0, "upload":0.0}
        self.targets = {"download":0.0, "upload":0.0}
        self.scale = {"download":1000.0, "upload":1000.0}
        for col, key, title, unit, css in ((0,"download","↓   RÉCEPTION","Mbit/s","pig-download"),
                (2,"upload","↑   ENVOI","Mbit/s","pig-upload")):
            metric = card()
            metric.set_hexpand(True)
            caption = label(title,"pig-meter-title",0.5)
            caption.get_style_context().add_class(css)
            metric.pack_start(caption,False,False,0)
            overlay = Gtk.Overlay()
            drawing = Gtk.DrawingArea()
            drawing.set_size_request(192, 176)
            drawing.connect("draw", self.draw_meter, key)
            overlay.add(drawing)
            center = box(True,0)
            center.set_halign(Gtk.Align.CENTER); center.set_valign(Gtk.Align.CENTER)
            value = label("—", "pig-value", 0.5)
            center.pack_start(value,False,False,0)
            center.pack_start(label(unit,"pig-unit",0.5),False,False,0)
            overlay.add_overlay(center)
            metric.pack_start(overlay,True,True,0)
            self.metrics[key] = value
            self.gauges[key] = drawing
            meters.attach(metric,col,0,1,1)
        # A central physical-looking start control, keyboard accessible.
        launch = box(True,5)
        launch.set_valign(Gtk.Align.CENTER)
        launch.set_halign(Gtk.Align.CENTER)
        self.start = Gtk.Button()
        self.start.get_style_context().add_class("pig-start")
        self.start.set_size_request(142,142)
        self.start.connect("clicked",self.start_or_stop)
        self.start.set_tooltip_text("Lancer une vraie mesure de débit")
        content = box(True,0)
        content.set_halign(Gtk.Align.CENTER);content.set_valign(Gtk.Align.CENTER)
        self.go_spark = label("⚡","pig-go-spark",.5)
        self.go_word = label("GO","pig-go-word",.5)
        self.go_hint = label("TURBO","pig-go-hint",.5)
        for w in (self.go_spark,self.go_word,self.go_hint):
            content.pack_start(w,False,False,0)
        self.start.add(content)
        launch.pack_start(self.start,False,False,0)
        self.go_below=label("Démarrer le test","pig-sub",.5)
        launch.pack_start(self.go_below,False,False,0)
        meters.attach(launch,1,0,1,1)
        dashboard.pack_start(meters,True,True,0)

        stats = Gtk.Grid(column_spacing=10, row_spacing=0, column_homogeneous=True)
        for col,key,title in ((0,"ping","LATENCE"),(1,"jitter","GIGUE")):
            c = card()
            c.pack_start(label(title,"pig-sub",0.5),False,False,0)
            metric = label("—","pig-value-sm",0.5)
            self.metrics[key] = metric
            c.pack_start(metric,False,False,0)
            c.pack_start(label("ms","pig-unit",0.5),False,False,0)
            stats.attach(c,col,0,1,1)
        c = card()
        c.pack_start(label("DONNÉES TRANSFÉRÉES","pig-sub",0.5),False,False,0)
        self.traffic_label = label("—","pig-value-sm",.5)
        c.pack_start(self.traffic_label,False,False,0)
        c.pack_start(label("Mo","pig-unit",.5),False,False,0)
        stats.attach(c,2,0,1,1)
        dashboard.pack_start(stats,False,False,0)

        footer = box(False,10)
        info = box(True,1)
        self.status = clipped(label("Prêt pour la mesure","pig-status"),65)
        self.server_label = clipped(label("Serveur : automatique","pig-sub"),65)
        self.result_label = clipped(label("","pig-sub"),64)
        self.progress = Gtk.ProgressBar()
        self.progress.set_no_show_all(True)
        for widget in (self.status,self.server_label,self.result_label,self.progress):
            info.pack_start(widget,False,False,0)
        footer.pack_start(info,True,True,0)
        self.copy_button=button("Copier",self.copy_result)
        self.copy_button.set_sensitive(False)
        footer.pack_end(self.copy_button,False,False,0)
        dashboard.pack_start(footer,False,False,0)

        history = box(True,10)
        self.stack.add_titled(history,"history","Historique")
        chart = card()
        htop = box(False,8)
        htop.pack_start(label("Évolution des débits","pig-section"),True,True,0)
        htop.pack_end(button("CSV",self.export),False,False,0)
        htop.pack_end(button("Effacer",self.clear_history),False,False,0)
        chart.pack_start(htop,False,False,0)
        self.graph = Gtk.DrawingArea()
        self.graph.set_size_request(-1,152)
        self.graph.connect("draw",self.draw_graph)
        chart.pack_start(self.graph,True,True,0)
        legend = label("","pig-sub")
        legend.set_markup('<span foreground="#32c9e2">●</span> Réception   <span foreground="#f278b2">●</span> Envoi · Mbit/s')
        chart.pack_start(legend,False,False,0)
        history.pack_start(chart,True,True,0)
        self.model = Gtk.ListStore(str,str,str,str,str,str)
        tree = Gtk.TreeView(model=self.model)
        for i,t in enumerate(("Date","Réception","Envoi","Latence","Gigue","Serveur")):
            renderer = Gtk.CellRendererText()
            renderer.props.ellipsize = Pango.EllipsizeMode.END
            column = Gtk.TreeViewColumn(t,renderer,text=i)
            if i==5: column.set_expand(True)
            else: column.set_min_width(70 if i else 135)
            tree.append_column(column)
        ht=Gtk.ScrolledWindow()
        ht.set_policy(Gtk.PolicyType.AUTOMATIC,Gtk.PolicyType.AUTOMATIC)
        ht.set_min_content_height(100)
        ht.add(tree); history.pack_start(ht,True,True,0)
        histfoot = box(False,8)
        histfoot.pack_start(label("Historique local · Mbit/s et ms","pig-sub"),True,True,0)
        histfoot.pack_end(button("Copier le résultat",self.copy_result),False,False,0)
        history.pack_start(histfoot,False,False,0)
        self.stack.set_visible_child_name("dashboard")

    def toggle_theme(self, _=None):
        self.dark = not self.dark
        self.apply_theme()
        try:
            CONFIG.mkdir(parents=True,exist_ok=True)
            (CONFIG/"theme.txt").write_text("dark" if self.dark else "light",encoding="utf-8")
        except OSError:
            pass

    def apply_theme(self):
        ctx=self.get_style_context()
        ctx.remove_class("dark"); ctx.remove_class("light")
        ctx.add_class("dark" if self.dark else "light")
        Gtk.Settings.get_default().set_property("gtk-application-prefer-dark-theme",self.dark)
        for gauge in getattr(self,"gauges",{}).values():
            gauge.queue_draw()

    def draw_meter(self, widget, cr, key):
        w,h=widget.get_allocated_width(),widget.get_allocated_height()
        cx,cy=w/2,h/2+5
        radius=min(w/2-9,h/2-10,104)
        if radius<15:return False
        start=math.radians(144); span=math.radians(252)
        accent=(.18,.78,.88) if key=="download" else (.94,.37,.65)
        cr.set_line_cap(1)
        cr.set_line_width(13)
        cr.set_source_rgba(1,1,1,.10) if self.dark else cr.set_source_rgba(.12,.20,.32,.11)
        cr.arc(cx,cy,radius,start,start+span); cr.stroke()
        # Fine tick marks, deliberately low contrast; values remain central.
        for i in range(13):
            a=start+span*i/12
            cr.set_source_rgba(.55,.65,.78,.28) if self.dark else cr.set_source_rgba(.20,.30,.40,.22)
            cr.set_line_width(1.3)
            cr.move_to(cx+math.cos(a)*(radius-15),cy+math.sin(a)*(radius-15))
            cr.line_to(cx+math.cos(a)*(radius-20),cy+math.sin(a)*(radius-20));cr.stroke()
        v=max(0,self.visual[key])
        f=min(1,v/max(1,self.scale[key]))
        if self.busy:
            # A scanning arc denotes activity; it is not a fabricated Mbps value.
            p=(math.sin(time.monotonic()*3.2+(0 if key=="download" else math.pi))+1)/2
            arc_start=start+p*span*.77
            arc_end=min(start+span,arc_start+span*.23)
        else:
            arc_start=start
            arc_end=start+span*f
        if arc_end>arc_start+.005:
            for width,alpha in ((23,.07),(17,.15),(12,1)):
                cr.set_line_width(width); cr.set_source_rgba(*accent,alpha)
                cr.arc(cx,cy,radius,arc_start,arc_end);cr.stroke()
        # Small scale label is truthful and adapts to fast links.
        fg=(.58,.65,.75) if self.dark else (.29,.36,.45)
        cr.set_source_rgb(*fg);cr.set_font_size(10)
        txt="TEST EN COURS" if self.busy else (f"0   /   {self.scale[key]:.0f}" if self.active_result else "PRÊT")
        ext=cr.text_extents(txt); cr.move_to(cx-ext.width/2,min(h-3,cy+radius*.80));cr.show_text(txt)
        return False

    def message(self, title, body, error=False):
        dialog = Gtk.MessageDialog(transient_for=self, modal=True,
            message_type=Gtk.MessageType.ERROR if error else Gtk.MessageType.INFO,
            buttons=Gtk.ButtonsType.OK, text=title)
        dialog.format_secondary_text(body)
        dialog.run(); dialog.destroy()

    def refresh_link(self):
        # This is local routing metadata, not a speed test or network transfer.
        txt = link_description()
        GLib.idle_add(self.link.set_text,txt)

    def set_busy(self, state):
        self.busy = state
        self.start.set_sensitive(not self.listing)
        self.servers.set_sensitive(not state and not self.listing)
        self.mode.set_sensitive(not state)
        self.refresh_button.set_sensitive(not state and not self.listing)
        self.copy_button.set_sensitive(not state and self.active_result is not None)
        ctx=self.start.get_style_context()
        if state:
            ctx.add_class("running")
            self.go_word.set_text("STOP")
            self.go_hint.set_text("ARRÊTER")
            self.go_spark.set_text("◼")
            self.go_below.set_text("Mesure active")
        else:
            ctx.remove_class("running")
            self.go_word.set_text("GO")
            self.go_hint.set_text("TURBO")
            self.go_spark.set_text("⚡")
            self.go_below.set_text("Relancer le test" if self.finished_session else "Démarrer le test")

    def start_or_stop(self, button):
        if self.busy:
            self.cancel_test()
        else:
            self.start_test(button)

    def list_servers(self, _):
        if self.busy or self.listing:
            return
        self.listing = True
        self.start.set_sensitive(False); self.refresh_button.set_sensitive(False)
        self.servers.set_sensitive(False)
        self.status.set_text("Recherche des serveurs…")
        def worker():
            try:
                r = subprocess.run(["librespeed-cli", "--list", "--secure"], text=True, capture_output=True, timeout=35)
                if r.returncode != 0:
                    raise RuntimeError("Liste indisponible")
                servers = parse_servers(r.stdout + "\n" + r.stderr)
                if not servers:
                    raise RuntimeError("Aucun serveur identifié")
                GLib.idle_add(self.finish_list, servers, None)
            except Exception:
                GLib.idle_add(self.finish_list, [], "Impossible d’obtenir la liste des serveurs. Vous pouvez essayer la sélection automatique.")
        threading.Thread(target=worker, daemon=True).start()

    def finish_list(self, servers, error):
        if self.closed:
            return False
        self.listing = False
        self.set_busy(False)
        if error:
            self.status.set_text("Liste indisponible")
            self.message("Serveurs indisponibles", error, True)
        else:
            current = self.servers.get_active_id() or "auto"
            self.servers.remove_all()
            self.servers.append("auto", "Sélection automatique")
            for sid, name in servers:
                self.servers.append(sid, name)
            if not self.servers.set_active_id(current):
                self.servers.set_active_id("auto")
            self.status.set_text(f"{len(servers)} serveurs disponibles")
        return False

    def start_test(self, _):
        if self.busy or self.listing:
            return
        if not shutil.which("librespeed-cli"):
            self.message("Moteur de test manquant", "Réinstallez pigSpeed pour installer LibreSpeed.", True)
            return
        server = self.servers.get_active_id() or "auto"
        profile = self.mode.get_active_id() or "fibre"
        cmd = test_command(server,profile)
        self.cancel.clear()
        self.started_at = time.monotonic()
        self.active_result = None
        self.operator_label.set_text("Opérateur : recherche…")
        self.set_busy(True)
        self.status.set_text("Mesure Fibre en cours…" if profile=="fibre" else "Mesure rapide en cours…")
        self.traffic_label.set_text("—")
        for key in ("download","upload"):
            self.targets[key]=0.0
            self.visual[key]=0.0
            self.scale[key]=1000.0
        threading.Thread(target=self.refresh_link,daemon=True).start()
        self.progress.set_fraction(0)
        for v in self.metrics.values():
            v.set_text("—")
        self.server_label.set_text("Serveur : sélection ou mesure en cours")
        self.result_label.set_text("Résultat : en attente du moteur")
        def worker():
            proc = None
            try:
                if self.cancel.is_set():
                    raise InterruptedError()
                proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, start_new_session=True)
                with self.lock:
                    self.process = proc
                if self.cancel.is_set():
                    self.terminate(proc)
                try:
                    out, err = proc.communicate(timeout=150)
                except subprocess.TimeoutExpired:
                    self.terminate(proc, force=True)
                    proc.communicate()
                    raise RuntimeError("Le délai de 150 secondes a été dépassé.")
                if self.cancel.is_set():
                    raise InterruptedError()
                if proc.returncode != 0:
                    raise RuntimeError("LibreSpeed n’a pas pu terminer le test. Vérifiez la connexion ou sélectionnez un autre serveur.")
                result = parse_result(out + "\n" + err, max(.001,time.monotonic()-self.started_at))
                result["profile"] = profile
                GLib.idle_add(self.finish_test, result, None, False)
            except InterruptedError:
                GLib.idle_add(self.finish_test, None, None, True)
            except Exception as exc:
                GLib.idle_add(self.finish_test, None, str(exc), False)
            finally:
                with self.lock:
                    if self.process is proc:
                        self.process = None
        threading.Thread(target=worker, daemon=True).start()

    @staticmethod
    def terminate(proc, force=False):
        try:
            if proc.poll() is None:
                os.killpg(proc.pid, signal.SIGKILL if force else signal.SIGTERM)
        except (ProcessLookupError, PermissionError):
            pass

    def cancel_test(self, _=None):
        self.cancel.set()
        self.start.set_sensitive(False)
        self.status.set_text("Arrêt du test…")
        with self.lock:
            proc = self.process
        if proc:
            self.terminate(proc, force=True)

    def tick(self):
        if self.closed:
            return False
        if self.busy and not self.cancel.is_set():
            elapsed = int(time.monotonic() - self.started_at)
            self.status.set_text(f"Test en cours · {elapsed} s")
        for key in ("download","upload"):
            delta=self.targets[key]-self.visual[key]
            if abs(delta)>.04:
                self.visual[key]+=delta*.22
            else:
                self.visual[key]=self.targets[key]
            if self.busy or abs(delta)>.04:
                self.gauges[key].queue_draw()
        return True

    def finish_test(self, result, error, cancelled):
        if self.closed:
            return False
        self.set_busy(False)
        self.progress.set_fraction(0 if error or cancelled else 1)
        if cancelled:
            self.status.set_text("Test arrêté")
        elif error:
            self.status.set_text("Échec du test")
            self.message("Mesure indisponible", error, True)
        else:
            self.finished_session=True
            self.show_result(result)
            self.go_below.set_text("Relancer le test")
            if min(result["download"],result["upload"]) < 10:
                self.status.set_text("Débit mesuré faible · essayez un autre serveur")
            else:
                self.status.set_text("✓  Mesure LibreSpeed terminée")
            self.history.insert(0, result)
            self.history = self.history[:500]
            self.refresh_history()
            try:
                save_history(self.history)
            except OSError:
                self.message("Historique non enregistré", "Le résultat reste visible, mais l’écriture locale a échoué.", True)
            return False
        self.show_result(None)
        return False

    def show_result(self, r):
        self.active_result = r
        self.operator_label.set_text("Opérateur : "+isp_name(r.get("isp")) if r else "Opérateur : —")
        self.copy_button.set_sensitive(r is not None and not self.busy)
        self.traffic_label.set_text(fr_number((r.get("bytes_sent",0)+r.get("bytes_received",0))/1e6,0) if r else "—")
        for key in ("download","upload"):
            self.targets[key]=number(r[key]) if r else 0.0
            self.scale[key]=gauge_scale(self.targets[key]) if r else 1000.0
            self.gauges[key].queue_draw()
        for key, widget in self.metrics.items():
            widget.set_text(fr_number(r.get(key), 2 if key in ("ping","jitter") else 1) if r else "—")
        if not r:
            self.server_label.set_text("Serveur : —")
            self.result_label.set_text("Aucune mesure dans cette session")
            return
        srv = str(r.get("server","—"))
        self.server_label.set_text("Serveur : " + srv)
        elapsed = f" · {fr_number(r['seconds'],0)} s" if r.get("seconds") else ""
        self.result_label.set_text(f"Mesure : {readable_date(r['date'])}{elapsed}")

    def refresh_history(self):
        self.model.clear()
        for r in self.history:
            self.model.append([readable_date(r["date"]), fr_number(r["download"]), fr_number(r["upload"]),
                fr_number(r["ping"],2), fr_number(r["jitter"],2), str(r["server"])])
        self.graph.queue_draw()

    def draw_graph(self, widget, cr):
        w = widget.get_allocated_width(); h = widget.get_allocated_height()
        fg = widget.get_style_context().get_color(Gtk.StateFlags.NORMAL)
        rows = list(reversed(self.history[:12]))
        if not rows:
            cr.set_source_rgba(fg.red,fg.green,fg.blue,0.70)
            cr.set_font_size(13)
            msg = "Les mesures précédentes apparaîtront ici."
            ext = cr.text_extents(msg)
            cr.move_to(max(10,(w-ext.width)/2),h/2); cr.show_text(msg)
            return False
        maximum = max(1.0, *(number(r[k]) for r in rows for k in ("download","upload")))
        step = 10 ** math.floor(math.log10(maximum))
        maximum = math.ceil(maximum / step) * step
        left,right,top,bottom = 58, w-15, 11, h-16
        if right <= left:
            return False
        for i in range(3):
            y = bottom - (bottom-top)*i/2
            cr.set_source_rgba(fg.red,fg.green,fg.blue,0.14)
            cr.move_to(left,y); cr.line_to(right,y); cr.stroke()
            cr.set_source_rgba(fg.red,fg.green,fg.blue,0.75)
            cr.set_font_size(10); cr.move_to(3,y+3); cr.show_text(f"{maximum*i/2:.0f}")
        for key, color in (("download",(0.18,0.70,0.82)),("upload",(0.85,0.36,0.66))):
            points = [(left+(right-left)*i/max(1,len(rows)-1), bottom-(bottom-top)*number(r[key])/maximum) for i,r in enumerate(rows)]
            if len(points)==1:
                points=[((left+right)/2,points[0][1])]
            cr.set_source_rgb(*color); cr.set_line_width(2.5)
            for i,(x,y) in enumerate(points):
                (cr.move_to if i==0 else cr.line_to)(x,y)
            cr.stroke()
            for x,y in points:
                cr.arc(x,y,3.8,0,2*math.pi); cr.fill()
        return False

    def clear_history(self, _):
        if self.busy:
            self.message("Test en cours", "Attendez la fin du test avant d’effacer l’historique.")
            return
        d = Gtk.MessageDialog(transient_for=self, modal=True, message_type=Gtk.MessageType.QUESTION,
            buttons=Gtk.ButtonsType.YES_NO, text="Effacer tout l’historique ?")
        d.format_secondary_text("Cette opération supprimera les mesures enregistrées localement.")
        answer = d.run(); d.destroy()
        if answer == Gtk.ResponseType.YES:
            try:
                save_history([])
                self.history = []
                self.refresh_history()
                self.show_result(None)
                self.status.set_text("Historique effacé")
            except OSError as exc:
                self.message("Impossible d’effacer l’historique", str(exc), True)

    def export(self, _):
        if not self.history:
            self.message("Aucune mesure", "Lancez un test pour obtenir un résultat.")
            return
        dialog = Gtk.FileChooserDialog(title="Exporter les mesures", transient_for=self,
            action=Gtk.FileChooserAction.SAVE)
        dialog.add_buttons("Annuler", Gtk.ResponseType.CANCEL, "Enregistrer", Gtk.ResponseType.ACCEPT)
        dialog.set_current_name("pigSpeed-historique.csv"); dialog.set_do_overwrite_confirmation(True)
        response = dialog.run()
        name = dialog.get_filename() if response == Gtk.ResponseType.ACCEPT else None
        dialog.destroy()
        if name:
            try:
                with open(name,"w",encoding="utf-8-sig",newline="") as f:
                    writer = csv.writer(f, delimiter=";")
                    writer.writerow(["Date","Réception (Mbit/s)","Envoi (Mbit/s)","Latence (ms)","Gigue (ms)","Serveur","Opérateur"])
                    for r in self.history:
                        safe = lambda v: ("'" + str(v)) if str(v).lstrip().startswith(("=","+","-","@")) else str(v)
                        writer.writerow([r["date"], fr_number(r["download"],2),fr_number(r["upload"],2),
                            fr_number(r["ping"],2),fr_number(r["jitter"],2),safe(r["server"]),safe(r.get("isp",""))])
                self.message("Export terminé", "Les mesures ont été enregistrées en CSV.")
            except OSError as exc:
                self.message("Échec de l’export", str(exc), True)

    def copy_result(self, _):
        r = self.active_result or (self.history[0] if self.history else None)
        if self.busy or not r:
            self.message("Aucun résultat disponible", "Attendez la fin d’une mesure.")
            return
        text = f"pigSpeed — {readable_date(r['date'])}\nRéception : {fr_number(r['download'])} Mbit/s\nEnvoi : {fr_number(r['upload'])} Mbit/s\nLatence : {fr_number(r['ping'],2)} ms · Gigue : {fr_number(r['jitter'],2)} ms\nServeur : {r['server']}\nVolume transféré : {fr_number((r.get('bytes_sent',0)+r.get('bytes_received',0))/1e6)} Mo\nProfil : {r.get('profile','—')}\nOpérateur détecté : {isp_name(r.get('isp'))}"
        Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD).set_text(text,-1)
        self.status.set_text("Résultat copié")

    def about(self, _):
        self.message("pigSpeed " + VERSION, "Application réseau indépendante pour pigOSx.\n\n"
            "Moteur : LibreSpeed CLI (LGPL-3.0), sur serveurs publics. Le test communique avec le serveur sélectionné "
            "qui voit nécessairement votre adresse IP. Aucun partage public n’est demandé par pigSpeed.\n\n"
            "Les résultats dépendent du serveur, de votre réseau local et du trafic en cours. "
            "L’opérateur est celui retourné par le serveur de test (éventuellement celui du VPN). La latence est une mesure HTTP, pas un ping ICMP. L’historique reste local. Les cadrans restent au repos avant GO. Pendant la mesure, les arcs animés indiquent seulement que le moteur travaille ; seuls les résultats LibreSpeed validés sont affichés. Profil Fibre : huit flux, quinze secondes par débit.")

    def on_close(self, *_):
        self.closed = True
        if self.busy:
            self.cancel_test()
        return False


class App(Gtk.Application):
    def __init__(self):
        super().__init__(application_id="org.pigosx.pigspeed")
    def do_activate(self):
        if not self.get_active_window():
            provider = Gtk.CssProvider()
            provider.load_from_data(CSS)
            Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
            window = PigSpeed(self)
            window.show_all()
        self.get_active_window().present()


if __name__ == "__main__":
    app=App()
    if SMOKE:
        testdir=Path(SMOKE_DIR.name)
        fake=testdir/"librespeed-cli"
        marker=testdir/"called"
        record={"download":940.5,"upload":880.2,"ping":15.0,"jitter":1.3,
                "server":{"name":"Fixture hors-ligne"},"client":{"org":"AS3215 Orange S.A."},"bytes_received":1000,"bytes_sent":200}
        fake.write_text("#!/usr/bin/env python3\nimport sys,time,pathlib\n"
            +"pathlib.Path("+repr(str(marker))+").write_text(' '.join(sys.argv[1:]))\n"
            +"time.sleep(.4)\nprint("+repr(json.dumps([record]))+")\n"
            +"print('Download rate: 940.50 Mbps\\nUpload rate: 880.20 Mbps',file=sys.stderr)\n")
        fake.chmod(0o755)
        os.environ["PATH"]=str(testdir)+os.pathsep+os.environ.get("PATH","")
        # A saved *old* result must remain in History, not appear as a fresh launch-time test.
        save_history([dict(record,date=dt.datetime.now().astimezone().isoformat(),server="Ancien test")])
        failures=[]
        def stop(error=None):
            if error: failures.append(str(error))
            window=app.get_active_window()
            if window:window.close()
            app.quit()
            return False
        def verify_result():
            try:
                window=app.get_active_window()
                assert marker.exists(),"Engine was not launched after GO"
                assert not window.busy and window.active_result["download"] == 940.5
                assert window.active_result["upload"] == 880.2
                assert window.metrics["download"].get_text()=="940,5"
                assert window.operator_label.get_text()=="Opérateur : Orange"
                assert "--concurrent 8" in marker.read_text()
                width,height=window.get_size()
                assert width<=1050 and height<=660, f"Cadrage inattendu: {width}x{height}"
                window.stack.set_visible_child_name("history")
                window.stack.set_visible_child_name("dashboard")
                window.toggle_theme();window.toggle_theme()
                print("Smoke test : repos, clic GO, moteur simulé, débit exact, cadrage et thèmes OK")
                return stop()
            except Exception as exc:
                return stop(exc)
        def click():
            try:
                window=app.get_active_window()
                assert window is not None
                assert not marker.exists() and not window.busy, "Engine started before GO"
                assert window.active_result is None and window.metrics["download"].get_text()=="—","Old result shown at startup"
                assert window.operator_label.get_text()=="Opérateur : —"
                window.start.clicked()
                assert window.busy and window.metrics["download"].get_text()=="—"
                GLib.timeout_add(1800,verify_result)
                return False
            except Exception as exc:
                return stop(exc)
        app.connect("activate",lambda *_:GLib.timeout_add(750,click))
        app.run([sys.argv[0]])
        if failures: raise AssertionError("; ".join(failures))
    else:
        app.run(sys.argv)
