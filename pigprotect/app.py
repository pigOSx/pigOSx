#!/usr/bin/python3
"""pigProtect — centre de sécurité local GTK 3 et ClamAV."""
import collections
import datetime as dt
import json
import os
import pathlib
import re
import shutil
import socket
import stat
import subprocess
import tempfile
import threading
import time
from dataclasses import dataclass

VERSION = "0.2.1"
SCANNER = "/usr/bin/clamscan"
PSEUDO = re.compile(r"^/(?:proc|sys|dev|run)(?:/|$)")
ERROR_LINE = re.compile(r"(?im)^(?:ERROR:|WARNING:|LibClamAV Error:)|\b(?:Access denied|Permission denied|Can't access|Cannot open)\b")
LOCAL_FS = {"ext2", "ext3", "ext4", "btrfs", "xfs", "f2fs", "jfs", "reiserfs",
            "vfat", "exfat", "ntfs", "ntfs3", "fuseblk", "hfsplus", "zfs", "bcachefs"}

@dataclass
class Result:
    state: str
    message: str
    files: int | None
    alerts: int | None
    errors: int | None

@dataclass
class ScanPlan:
    name: str
    targets: list
    machine: bool = False

def summarize(code, output, cancelled=False):
    def value(label):
        matches = re.findall(r"^" + label + r":\s*(\d+)\s*$", output, re.M)
        return int(matches[-1]) if matches else None
    files, alerts, errors = (value(x) for x in ("Scanned files", "Infected files", "Total errors"))
    if cancelled:
        state, message = "warning", "Analyse interrompue. Résultat incomplet."
    elif code == 1 or (alerts is not None and alerts > 0):
        state, message = "danger", "Alertes signalées. Consulte le rapport avant d’agir ; une limite d’analyse peut aussi déclencher une alerte."
    elif code != 0 or not files or alerts != 0 or (errors is not None and errors > 0) or ERROR_LINE.search(output):
        state, message = "warning", "Analyse incomplète ou moteur indisponible. Consulte les détails."
    else:
        state, message = "success", "Aucune menace détectée dans les fichiers analysés."
    return Result(state, message, files, alerts, errors)

def command_text(args):
    try:
        p = subprocess.run(args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                           timeout=12, check=False, env={**os.environ, "LC_ALL":"C"})
        return p.returncode, p.stdout.strip()
    except (OSError, subprocess.TimeoutExpired) as exc:
        return 2, str(exc)

def normal_target(target):
    p = pathlib.Path(os.path.abspath(os.path.expanduser(os.fspath(target))))
    if PSEUDO.match(str(p)):
        raise ValueError("Les périphériques et systèmes virtuels ne sont pas analysés.")
    info = p.lstat()
    if not (stat.S_ISDIR(info.st_mode) or stat.S_ISREG(info.st_mode)):
        raise ValueError("Sélectionne un dossier ou fichier ordinaire, pas un lien ni un périphérique.")
    return str(p)

def scan_command(target, scanner=SCANNER):
    targets = [target] if isinstance(target, (str, os.PathLike)) else list(target)
    if not targets:
        raise ValueError("Aucune cible disponible.")
    paths = list(dict.fromkeys(normal_target(t) for t in targets))
    return [scanner, "--recursive=yes", "--infected", "--follow-dir-symlinks=0",
            "--follow-file-symlinks=0", "--cross-fs=no", "--official-db-only=yes",
            "--fail-if-cvd-older-than=7", "--alert-exceeds-max=yes",
            "--exclude-dir=^/(proc|sys|dev|run)(/|$)", *paths]

def local_mount_targets(data):
    """Inclure les volumes locaux, pas les partages réseau ni les pseudo-FS."""
    result = ["/"]
    for row in data.get("filesystems", []):
        target, fs, source = (row.get(k, "") or "" for k in ("target", "fstype", "source"))
        if not isinstance(target, str) or not target.startswith("/") or PSEUDO.match(target):
            continue
        if fs not in LOCAL_FS or not (source.startswith("/dev/") or fs == "zfs"):
            continue
        if target not in result:
            result.append(target)
    return result

def machine_plan():
    code, raw = command_text(["findmnt","--json","--list","--output","TARGET,FSTYPE,SOURCE"])
    targets = ["/"]
    if code == 0:
        try:
            targets = local_mount_targets(json.loads(raw))
        except (ValueError,TypeError,AttributeError):
            pass
    # Si /home est un volume distinct non remonté par findmnt, l'analyser séparément.
    home = pathlib.Path.home()
    try:
        if home.stat().st_dev != pathlib.Path("/").stat().st_dev and not any(
                p != "/" and home.is_relative_to(pathlib.Path(p)) for p in targets):
            targets.append(str(home))
    except OSError:
        pass
    return ScanPlan("Analyse de la machine", targets, True)

def user_dir(key, fallback):
    code, result = command_text(["xdg-user-dir", key])
    return result if code == 0 and result and os.path.isdir(result) else str(pathlib.Path.home() / fallback)

def default_downloads():
    return user_dir("DOWNLOAD", "Téléchargements")

def quick_plan():
    home = pathlib.Path.home()
    candidates = [default_downloads(), user_dir("DESKTOP", "Bureau"), home/".local/bin",
                  home/".config/autostart"]
    targets = []
    for path in candidates:
        try:
            p = normal_target(path)
            if p != str(home) and p not in targets:
                targets.append(p)
        except (OSError, ValueError):
            pass
    return ScanPlan("Analyse rapide", targets)

def engine_status():
    code, version = command_text([SCANNER, "--version"])
    fresh = command_text(["systemctl", "is-active", "clamav-freshclam.service"])[0] == 0
    timer = command_text(["systemctl", "is-active", "pigprotect-update.timer"])[0] == 0
    result = {"engine": "Indisponible", "version": version, "database": "Inconnue",
              "db_date": "", "db_ready": False, "fresh": fresh, "timer": timer}
    if code == 0 and version.startswith("ClamAV"):
        fields = version.split("/", 2)
        result["engine"] = fields[0]
        if len(fields) == 3 and fields[1].isdigit():
            result["database"] = "Base " + fields[1]
            result["db_date"] = fields[2]
            try:
                stamp = dt.datetime.strptime(fields[2].strip(), "%a %b %d %H:%M:%S %Y")
                age = (dt.datetime.now() - stamp).total_seconds() / 86400
                result["db_ready"] = -1 <= age <= 7
                result["db_date"] = stamp.strftime("%d/%m/%Y · %H:%M")
                result["database"] += " · " + ("récente" if result["db_ready"] else "date à vérifier")
            except ValueError:
                result["database"] += " · date inconnue"
        else:
            result["database"] = "Base non confirmée"
    return result

def state_dir():
    return pathlib.Path(os.environ.get("XDG_STATE_HOME", str(pathlib.Path.home()/".local/state"))) / "pigprotect"

def read_history():
    try:
        root=state_dir()
        p=root/"history.json"
        if root.is_symlink() or p.is_symlink():
            return []
        rows = json.loads(p.read_text(encoding="utf-8"))
        if not isinstance(rows,list):
            return []
        return [r for r in rows[:30] if isinstance(r,dict) and
                isinstance(r.get("name"),str) and isinstance(r.get("date"),str) and
                r.get("state") in ("success","warning","danger")]
    except (OSError,ValueError):
        return []

def add_history(name, result, duration):
    root=state_dir()
    root.mkdir(exist_ok=True,parents=True,mode=0o700)
    if root.is_symlink():
        raise OSError("Le dossier d’historique est un lien symbolique.")
    # Aucun nom de fichier ou identifiant compte enregistré.
    row={"name":name,"date":dt.datetime.now().strftime("%d/%m/%Y  %H:%M"),
         "state":result.state,"message":result.message,"files":result.files,
         "alerts":result.alerts,"errors":result.errors,"duration":duration}
    rows=[row,*read_history()][:30]
    fd,temp=tempfile.mkstemp(prefix=".history-",dir=root)
    try:
        with os.fdopen(fd,"w",encoding="utf-8") as f:
            json.dump(rows,f,ensure_ascii=False,indent=2)
        os.replace(temp,root/"history.json")
    finally:
        pathlib.Path(temp).unlink(missing_ok=True)

class Runner:
    def __init__(self):
        self.lock=threading.Lock()
        self.process=None
        self.cancelled=threading.Event()

    def cancel(self):
        self.cancelled.set()
        with self.lock:
            if self.process and self.process.poll() is None:
                try:
                    self.process.terminate()
                except ProcessLookupError:
                    return
                proc=self.process
                def force_stop():
                    try:
                        proc.wait(timeout=4)
                    except subprocess.TimeoutExpired:
                        try:
                            proc.kill()
                        except ProcessLookupError:
                            pass
                threading.Thread(target=force_stop,daemon=True).start()

    def run(self,target,on_line):
        plan = target if isinstance(target,ScanPlan) else ScanPlan("Analyse ciblée",[target])
        lines=collections.deque(maxlen=4000)
        code=2
        saw_error=False
        try:
            cmd=scan_command(plan.targets) if isinstance(target,ScanPlan) else scan_command(target)
            if plan.machine and shutil.which("nice"):
                cmd=["nice","-n","10",*cmd]
            with self.lock:
                if self.cancelled.is_set():
                    return summarize(2,"",True)
                self.process=subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
                    text=True,errors="replace",bufsize=1,env={**os.environ,"LC_ALL":"C"})
            with self.process.stdout as stream:
                for line in stream:
                    line=line.rstrip("\r\n")
                    saw_error=saw_error or bool(ERROR_LINE.search(line))
                    lines.append(line)
                    on_line(line)
            code=self.process.wait()
        except (OSError,ValueError) as exc:
            on_line(str(exc))
            lines.append(str(exc))
            saw_error=True
        finally:
            with self.lock:
                self.process=None
        summary="\n".join(lines)
        if saw_error:
            summary+="\nWARNING: erreur signalée pendant l’analyse"
        return summarize(code,summary,self.cancelled.is_set())

CSS = b"""
.protect-window { background-color: #0c1525; color: #eaf3ff; }
.protect-window label { color: #eaf3ff; }
.sidebar { background-color: #111f33; padding: 21px 14px; border-right: 1px solid #26384e; }
.brand { font-size: 24px; font-weight: 800; color: #f0fbff; }
.brand-sub, .muted { color: #8ea5be; font-size: 12px; }
.nav { background-image: none; background-color: transparent; border: 0; box-shadow: none; color: #afc4d9; padding: 12px 11px; border-radius: 9px; }
.nav:hover { background-color: #1c344b; }
.nav.active { background-color: #143f51; color: #6ae7d8; }
.nav.active label { color: #7deee0; font-weight: 700; }
.nav image { color: #8ac8cf; }
.content { background-color: #0c1525; padding: 23px 24px; }
.page-title { font-size: 27px; font-weight: 800; color: #f7fbff; }
.section-title { font-size: 15px; font-weight: 700; }
.hero { background-image: linear-gradient(125deg,#153b50,#102b40 60%,#173b4e); border: 1px solid #276075; border-radius: 15px; padding: 21px; }
.hero-title { font-size: 25px; font-weight: 800; color: #efffff; }
.hero-copy { color: #b6d5e0; font-size: 13px; }
.eyebrow { color: #78ebd9; font-size: 10px; font-weight: 800; letter-spacing: 1px; }
.panel { background-color: #142338; border: 1px solid #293e55; border-radius: 12px; padding: 15px; }
.card-value { font-size: 17px; font-weight: 700; }
.action { background-image: none; background-color: #1ab9b2; border: 1px solid #51d4c8; color: #071e2a; font-weight: 800; box-shadow: none; border-radius: 8px; padding: 10px 14px; }
.action label { color: #071e2a; }
.action:hover { background-color: #55ddd0; }
.action:disabled, .secondary:disabled { opacity: .46; }
.secondary { background-image: none; background-color: #1d344b; border: 1px solid #375571; color: #e3f3ff; box-shadow:none; border-radius: 8px; padding: 9px 13px; }
.secondary:hover { background-color: #28465c; }
.danger-button { background-image:none; background-color: #563749; border: 1px solid #925063; color: #fff1f4; border-radius:8px; padding: 9px 13px; }
.state-success, .state-success label { color: #65e5b7; font-weight: 700; }
.state-warning, .state-warning label { color: #ffc779; font-weight: 700; }
.state-danger, .state-danger label { color: #ff8293; font-weight: 700; }
.capsule { background-color: #1c3548; border-radius: 14px; padding: 5px 10px; font-size: 11px; }
.stat-number { font-size: 26px; font-weight:800; }
.log { background-color: #0d1b2b; color: #b5cbe0; font-size: 12px; border: 1px solid #29425a; }
progressbar trough { background-color:#26394b; min-height:7px; border:0; border-radius:9px; }
progressbar progress { background-image:linear-gradient(to right,#23bdb5,#85f1d8); border:0; border-radius:9px; }
"""

def main():
    import gi
    gi.require_version("Gtk","3.0")
    from gi.repository import Gtk,Gdk,GLib

    class Window(Gtk.ApplicationWindow):
        def __init__(self,app):
            super().__init__(application=app,title="pigProtect — Centre de sécurité")
            self.set_default_size(1100,735)
            self.set_size_request(760,560)
            self.set_icon_name("pigprotect")
            self.get_style_context().add_class("protect-window")
            self.runner=None
            self.plan=None
            self.t0=0
            self.controls=[]
            self.nav={}
            self.log_lines=collections.deque(maxlen=12000)
            self.connect("delete-event",self.on_close)
            css=Gtk.CssProvider()
            css.load_from_data(CSS)
            Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(),css,Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
            shell=Gtk.Box()
            self.add(shell)
            side=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=16)
            side.set_size_request(205,-1)
            side.get_style_context().add_class("sidebar")
            shell.pack_start(side,False,False,0)
            brand=Gtk.Box(spacing=10)
            brand.pack_start(self.logo(43),False,False,0)
            names=self.vbox(1)
            names.pack_start(self.label("pigProtect","brand"),False,False,0)
            names.pack_start(self.label("SÉCURITÉ LOCALE","brand-sub"),False,False,0)
            brand.pack_start(names,True,True,0)
            side.pack_start(brand,False,False,0)
            navbox=self.vbox(6)
            for key, title, icon in [("overview","Vue d’ensemble","view-grid-symbolic"),
                    ("scan","Analyses","system-search-symbolic"),
                    ("history","Historique","document-open-recent-symbolic"),
                    ("updates","Mises à jour","software-update-available-symbolic")]:
                b=Gtk.Button()
                b.get_style_context().add_class("nav")
                row=Gtk.Box(spacing=12)
                row.pack_start(Gtk.Image.new_from_icon_name(icon,Gtk.IconSize.BUTTON),False,False,0)
                row.pack_start(self.label(title),True,True,0)
                b.add(row)
                b.connect("clicked",lambda _,k=key:self.show_page(k))
                self.nav[key]=b
                navbox.pack_start(b,False,False,0)
            side.pack_start(navbox,False,False,0)
            bottom=self.vbox(8)
            bottom.pack_start(self.label("POSTE LOCAL","eyebrow"),False,False,0)
            bottom.pack_start(self.label(socket.gethostname(),"section-title"),False,False,0)
            bottom.pack_start(self.label("ClamAV · "+VERSION,"muted"),False,False,0)
            bottom.pack_start(self.label("Surveillance temps réel : non activée","muted"),False,False,0)
            side.pack_end(bottom,False,False,0)
            self.stack=Gtk.Stack(transition_type=Gtk.StackTransitionType.CROSSFADE,transition_duration=150)
            shell.pack_start(self.stack,True,True,0)
            self.build_overview()
            self.build_scan()
            self.build_history()
            self.build_updates()
            self.show_page("overview")
            self.refresh()
            GLib.timeout_add_seconds(1,self.tick)
            GLib.timeout_add_seconds(60,self.periodic_refresh)

        def label(self,text="",style=None):
            lbl=Gtk.Label(label=text,xalign=0)
            lbl.set_line_wrap(True)
            if style:
                lbl.get_style_context().add_class(style)
            return lbl
        def vbox(self,spacing=8):
            return Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=spacing)
        def panel(self,spacing=9):
            b=self.vbox(spacing)
            b.get_style_context().add_class("panel")
            return b
        def logo(self,size):
            try:
                from gi.repository import GdkPixbuf
                pix=GdkPixbuf.Pixbuf.new_from_file_at_scale("/usr/share/icons/hicolor/512x512/apps/pigprotect.png",size,size,True)
                return Gtk.Image.new_from_pixbuf(pix)
            except GLib.Error:
                obj=Gtk.Image.new_from_icon_name("security-high-symbolic",Gtk.IconSize.DIALOG)
                obj.set_pixel_size(size)
                return obj
        def btn(self,text,callback,style="secondary",scan=False):
            b=Gtk.Button(label=text)
            b.get_style_context().add_class(style)
            b.connect("clicked",lambda *_:callback())
            if scan:self.controls.append(b)
            return b
        def page(self,key,title,desc):
            sc=Gtk.ScrolledWindow()
            sc.set_policy(Gtk.PolicyType.NEVER,Gtk.PolicyType.AUTOMATIC)
            vp=self.vbox(16)
            vp.get_style_context().add_class("content")
            vp.pack_start(self.label(title,"page-title"),False,False,0)
            vp.pack_start(self.label(desc,"muted"),False,False,0)
            sc.add(vp)
            self.stack.add_named(sc,key)
            return vp
        def show_page(self,key):
            self.stack.set_visible_child_name(key)
            for k,b in self.nav.items():
                ctx=b.get_style_context()
                if k==key:ctx.add_class("active")
                else:ctx.remove_class("active")
            if key=="history":self.refresh_history()
            return False
        def state_style(self,label,state):
            ctx=label.get_style_context()
            for s in ("success","warning","danger"):ctx.remove_class("state-"+s)
            if state:ctx.add_class("state-"+state)
        def stat_card(self,title,initial="—",detail=""):
            c=self.panel(7)
            c.pack_start(self.label(title,"muted"),False,False,0)
            value=self.label(initial,"card-value")
            c.pack_start(value,False,False,0)
            sub=self.label(detail,"muted")
            c.pack_start(sub,False,False,0)
            return c,value,sub
        def grid_cards(self,cards):
            # Two columns survive the smaller desktop / HP display; rows wrap as needed.
            g=Gtk.FlowBox(selection_mode=Gtk.SelectionMode.NONE,homogeneous=True,
                          min_children_per_line=1,max_children_per_line=3,column_spacing=10,row_spacing=10)
            for c in cards:
                c.set_size_request(185,-1)
                g.add(c)
            return g
        def build_overview(self):
            p=self.page("overview","Centre de sécurité","Analyse antivirus de cet ordinateur et état des mises à jour.")
            hero=Gtk.Box(spacing=17)
            hero.get_style_context().add_class("hero")
            h=self.vbox(9)
            h.pack_start(self.label("MOTEUR CLAMAV","eyebrow"),False,False,0)
            self.hero_title=self.label("Vérification du moteur…","hero-title")
            h.pack_start(self.hero_title,False,False,0)
            self.hero_message=self.label("Les signatures et l’état du service sont en cours de vérification.","hero-copy")
            h.pack_start(self.hero_message,False,False,0)
            row=Gtk.Box(spacing=8)
            row.pack_start(self.btn("Analyser la machine",lambda:self.start(machine_plan()),"action",True),False,False,0)
            row.pack_start(self.btn("Analyse rapide",lambda:self.start(quick_plan()),scan=True),False,False,0)
            h.pack_start(row,False,False,0)
            hero.pack_start(h,True,True,0)
            hero.pack_end(self.logo(112),False,False,0)
            p.pack_start(hero,False,False,0)
            cards=[]
            c,self.db_value,self.db_detail=self.stat_card("SIGNATURES","Vérification…")
            cards.append(c)
            c,self.timer_value,self.timer_detail=self.stat_card("MISES À JOUR","Vérification…")
            cards.append(c)
            c,self.last_value,self.last_detail=self.stat_card("DERNIÈRE ANALYSE","Aucune analyse", "En attente d’un premier résultat")
            cards.append(c)
            p.pack_start(self.grid_cards(cards),False,False,0)
            p.pack_start(self.label("Lancer une analyse","section-title"),False,False,0)
            cards=[]
            for title,desc,action in [
                    ("Téléchargements","Fichiers reçus et téléchargés.",lambda:self.start(ScanPlan("Téléchargements",[default_downloads()]))),
                    ("Dossier personnel","Tous les fichiers accessibles de ton espace personnel.",lambda:self.start(ScanPlan("Dossier personnel",[str(pathlib.Path.home())]))),
                    ("Analyse personnalisée","Sélectionner un fichier ou un dossier.",lambda:self.show_page("scan"))]:
                c=self.panel()
                c.pack_start(self.label(title,"section-title"),False,False,0)
                c.pack_start(self.label(desc,"muted"),True,True,0)
                c.pack_start(self.btn("Ouvrir",action,scan=True),False,False,0)
                cards.append(c)
            p.pack_start(self.grid_cards(cards),False,False,0)
            p.pack_start(self.label("Analyses à la demande · aucune suppression automatique · aucune donnée envoyée","muted"),False,False,0)
            self.update_last()
        def build_scan(self):
            p=self.page("scan","Analyses","Choisis une portée adaptée. Les fichiers inaccessibles sont signalés dans le rapport.")
            modes=[]
            for title,desc,action in [
                    ("Machine","Volumes locaux accessibles. Peut prendre longtemps.",lambda:self.start(machine_plan())),
                    ("Rapide","Téléchargements, Bureau et démarrage utilisateur.",lambda:self.start(quick_plan())),
                    ("Fichier ou dossier","Cible libre, y compris un disque monté.",lambda:self.choose_scope())]:
                box=self.panel()
                box.pack_start(self.label(title,"section-title"),False,False,0)
                box.pack_start(self.label(desc,"muted"),True,True,0)
                box.pack_start(self.btn("Analyser" if title!="Fichier ou dossier" else "Sélectionner",action,"action" if title=="Machine" else "secondary",True),False,False,0)
                modes.append(box)
            p.pack_start(self.grid_cards(modes),False,False,0)
            self.scan_status=self.panel(10)
            row=Gtk.Box(spacing=10)
            self.scan_title=self.label("Prêt pour une analyse","section-title")
            row.pack_start(self.scan_title,True,True,0)
            self.stop=self.btn("Interrompre",self.cancel,"danger-button")
            self.stop.set_sensitive(False)
            row.pack_end(self.stop,False,False,0)
            self.scan_status.pack_start(row,False,False,0)
            self.scan_message=self.label("Le résultat apparaîtra ici après l’analyse.","muted")
            self.scan_status.pack_start(self.scan_message,False,False,0)
            self.progress=Gtk.ProgressBar()
            self.scan_status.pack_start(self.progress,False,False,0)
            numbers=Gtk.Box(spacing=19)
            self.metrics=[]
            for title in ("TEMPS ÉCOULÉ","FICHIERS ANALYSÉS","ALERTES"):
                b=self.vbox(2); n=self.label("—","stat-number")
                self.metrics.append(n)
                b.pack_start(n,False,False,0)
                b.pack_start(self.label(title,"muted"),False,False,0)
                numbers.pack_start(b,True,True,0)
            self.scan_status.pack_start(numbers,False,False,0)
            p.pack_start(self.scan_status,False,False,0)
            logheader=Gtk.Box(spacing=8)
            logheader.pack_start(self.label("Journal d’analyse","section-title"),True,True,0)
            logheader.pack_end(self.btn("Exporter le rapport",self.export_report),False,False,0)
            p.pack_start(logheader,False,False,0)
            sc=Gtk.ScrolledWindow()
            sc.set_min_content_height(145)
            sc.set_vexpand(True)
            sc.set_policy(Gtk.PolicyType.AUTOMATIC,Gtk.PolicyType.AUTOMATIC)
            self.view=Gtk.TextView(editable=False,cursor_visible=False,monospace=True,wrap_mode=Gtk.WrapMode.WORD_CHAR)
            self.view.get_style_context().add_class("log")
            self.view.set_left_margin(10);self.view.set_right_margin(10);self.view.set_top_margin(8)
            sc.add(self.view)
            p.pack_start(sc,True,True,0)
            p.pack_start(self.label("Analyse non privilégiée : les zones réservées à l’administrateur ne sont pas couvertes. Progression affichée uniquement si elle est mesurable.","muted"),False,False,0)
        def build_history(self):
            p=self.page("history","Historique","Les 30 derniers bilans sont conservés sur ce PC.")
            self.hist_list=self.vbox(9)
            p.pack_start(self.hist_list,False,False,0)
        def build_updates(self):
            p=self.page("updates","Mises à jour","Signatures ClamAV et versions du logiciel.")
            c=self.panel(11)
            c.pack_start(self.label("Moteur antivirus","section-title"),False,False,0)
            self.engine_label=self.label("Vérification…","card-value")
            c.pack_start(self.engine_label,False,False,0)
            self.engine_detail=self.label("","muted")
            c.pack_start(self.engine_detail,False,False,0)
            p.pack_start(c,False,False,0)
            c=self.panel(11)
            c.pack_start(self.label("Services automatiques","section-title"),False,False,0)
            self.fresh_label=self.label("Signatures : vérification…")
            self.apt_label=self.label("Mises à jour APT : vérification…")
            for x in (self.fresh_label,self.apt_label):c.pack_start(x,False,False,0)
            c.pack_start(self.label("Les signatures sont gérées par Freshclam. Le moteur et les versions APT disponibles sont vérifiés régulièrement. Les nouvelles applications pigOSx nécessitent le canal stable signé.","muted"),False,False,0)
            c.pack_start(self.btn("Actualiser l’état",self.refresh),False,False,0)
            p.pack_start(c,False,False,0)
        def refresh(self):
            if getattr(self,"refreshing",False):return
            self.refreshing=True
            def worker():GLib.idle_add(self.show_status,engine_status())
            threading.Thread(target=worker,daemon=True).start()
        def periodic_refresh(self):
            self.refresh()
            return True
        def show_status(self,s):
            self.refreshing=False
            good=s["db_ready"]
            self.hero_title.set_text("Moteur prêt à analyser" if good else "Signatures à vérifier")
            self.hero_message.set_text(("Base officielle détectée. Lance une analyse pour contrôler les fichiers." if good else "Vérifie le moteur et la base de signatures avant de conclure à l’état du PC."))
            self.db_value.set_text(s["database"])
            self.state_style(self.db_value,"success" if good else "warning")
            self.db_detail.set_text(s["db_date"] or "Date de signature non confirmée")
            active=s["fresh"] and s["timer"]
            self.timer_value.set_text("Services actifs" if active else "À vérifier")
            self.state_style(self.timer_value,"success" if active else "warning")
            self.timer_detail.set_text("Freshclam et APT" if active else "Un service de mise à jour est inactif")
            self.engine_label.set_text(s["engine"])
            self.engine_detail.set_text(s["version"])
            self.fresh_label.set_text("Signatures (Freshclam) : "+("actif" if s["fresh"] else "inactif"))
            self.apt_label.set_text("Planification APT : "+("active" if s["timer"] else "inactive"))
            self.state_style(self.fresh_label,"success" if s["fresh"] else "warning")
            self.state_style(self.apt_label,"success" if s["timer"] else "warning")
            return False
        def update_last(self):
            rows=read_history()
            if rows:
                r=rows[0];value={"success":"Aucune menace détectée","warning":"Analyse incomplète","danger":"Alertes détectées"}[r["state"]]
                self.last_value.set_text(value)
                self.state_style(self.last_value,r["state"])
                self.last_detail.set_text(r["name"]+" · "+r["date"])
        def refresh_history(self):
            for w in self.hist_list.get_children():w.destroy()
            rows=read_history()
            if not rows:
                c=self.panel();c.pack_start(self.label("Aucune analyse enregistrée."),False,False,0)
                self.hist_list.pack_start(c,False,False,0)
            for r in rows:
                c=self.panel(5)
                line=Gtk.Box(spacing=12)
                line.pack_start(self.label(r["name"],"section-title"),True,True,0)
                status=self.label({"success":"Sans menace détectée","warning":"Incomplète","danger":"Alertes"}[r["state"]])
                self.state_style(status,r["state"])
                line.pack_end(status,False,False,0)
                c.pack_start(line,False,False,0)
                c.pack_start(self.label(r["date"]+" · "+str(r.get("files") if r.get("files") is not None else "—")+" fichiers · "+str(r.get("alerts") if r.get("alerts") is not None else "—")+" alertes","muted"),False,False,0)
                self.hist_list.pack_start(c,False,False,0)
            self.hist_list.show_all()
        def choose(self,directory):
            dlg=Gtk.FileChooserDialog(title="Choisir le dossier" if directory else "Choisir le fichier",
                    parent=self,action=Gtk.FileChooserAction.SELECT_FOLDER if directory else Gtk.FileChooserAction.OPEN)
            dlg.add_buttons("Annuler",Gtk.ResponseType.CANCEL,"Analyser",Gtk.ResponseType.OK)
            path=dlg.get_filename() if dlg.run()==Gtk.ResponseType.OK else None
            dlg.destroy()
            if path:self.start(ScanPlan("Analyse personnalisée",[path]))
        def choose_scope(self):
            dlg=Gtk.MessageDialog(transient_for=self,modal=True,buttons=Gtk.ButtonsType.NONE,
                          message_type=Gtk.MessageType.QUESTION,text="Que souhaites-tu analyser ?")
            dlg.add_buttons("Annuler",Gtk.ResponseType.CANCEL,"Un fichier",1,"Un dossier",2)
            result=dlg.run();dlg.destroy()
            if result in (1,2):self.choose(result==2)
        def append(self,line):
            self.log_lines.append(line)
            buf=self.view.get_buffer()
            buf.insert(buf.get_end_iter(),line+"\n")
            if buf.get_line_count()>2500:
                buf.delete(buf.get_start_iter(),buf.get_iter_at_line(200))
            return False
        def start(self,plan):
            if self.runner or not plan:return
            if not plan.targets:
                self.show_page("scan")
                self.scan_message.set_text("Aucune cible disponible. Choisis un dossier.")
                return
            self.plan=plan
            self.t0=time.monotonic()
            self.log_lines.clear()
            self.view.get_buffer().set_text("")
            self.append(plan.name+" — "+socket.gethostname())
            for path in plan.targets:self.append("Cible : "+str(path))
            if plan.machine:self.append("Volumes locaux ; zones protégées non accessibles ; aucun système virtuel ni lien symbolique.")
            self.append("Chargement de la base ClamAV…")
            self.scan_title.set_text(plan.name+" en cours")
            self.scan_message.set_text("Analyse en cours. Les totaux seront disponibles à la fin.")
            self.state_style(self.scan_message,None)
            for n in self.metrics:n.set_text("—")
            self.progress.set_fraction(0)
            for b in self.controls:b.set_sensitive(False)
            self.stop.set_sensitive(True)
            self.show_page("scan")
            self.runner=Runner()
            runner=self.runner
            def worker():
                result=runner.run(plan,lambda line:GLib.idle_add(self.append,line))
                GLib.idle_add(self.finish,result)
            threading.Thread(target=worker,daemon=True).start()
        def tick(self):
            if self.runner:
                elapsed=int(time.monotonic()-self.t0)
                self.metrics[0].set_text(f"{elapsed//60:02d}:{elapsed%60:02d}")
                self.progress.pulse()
            return True
        def cancel(self):
            if self.runner:
                self.runner.cancel()
                self.stop.set_sensitive(False)
                self.scan_message.set_text("Interruption demandée…")
        def finish(self,result):
            duration=int(time.monotonic()-self.t0)
            self.runner=None
            self.stop.set_sensitive(False)
            self.progress.set_fraction(1 if result.state=="success" else 0)
            self.scan_title.set_text("Analyse terminée" if result.state!="warning" else "Analyse à vérifier")
            self.scan_message.set_text(result.message)
            self.state_style(self.scan_message,result.state)
            self.metrics[0].set_text(f"{duration//60:02d}:{duration%60:02d}")
            self.metrics[1].set_text(str(result.files) if result.files is not None else "—")
            self.metrics[2].set_text(str(result.alerts) if result.alerts is not None else "—")
            if self.plan.machine:
                self.append("Portée : volumes locaux et fichiers accessibles à cet utilisateur. Les zones réservées à root, systèmes virtuels et ressources réseau ne sont pas garanties analysées.")
            self.append(result.message)
            try:add_history(self.plan.name,result,duration)
            except OSError as exc:self.append("Historique non enregistré : "+str(exc))
            self.update_last()
            self.refresh_history()
            for b in self.controls:b.set_sensitive(True)
            return False
        def export_report(self):
            if not self.log_lines:
                self.scan_message.set_text("Aucun rapport à exporter.")
                return
            dlg=Gtk.FileChooserDialog(title="Exporter le rapport",parent=self,action=Gtk.FileChooserAction.SAVE)
            dlg.add_buttons("Annuler",Gtk.ResponseType.CANCEL,"Enregistrer",Gtk.ResponseType.OK)
            dlg.set_current_name("pigProtect-rapport.txt");dlg.set_do_overwrite_confirmation(True)
            if dlg.run()==Gtk.ResponseType.OK:
                try:pathlib.Path(dlg.get_filename()).write_text("\n".join(self.log_lines)+"\n",encoding="utf-8")
                except OSError as exc:self.scan_message.set_text("Export impossible : "+str(exc))
            dlg.destroy()
        def on_close(self,*_):
            if not self.runner:return False
            dlg=Gtk.MessageDialog(transient_for=self,modal=True,buttons=Gtk.ButtonsType.YES_NO,
                   message_type=Gtk.MessageType.QUESTION,text="Interrompre l’analyse et fermer pigProtect ?")
            response=dlg.run();dlg.destroy()
            if response==Gtk.ResponseType.YES:
                self.runner.cancel()
                return False
            return True

    app=Gtk.Application(application_id="org.pigosx.pigprotect")
    def activate(application):
        win=application.get_active_window() or Window(application)
        win.show_all();win.present()
    app.connect("activate",activate)
    return app.run(None)

if __name__=="__main__":
    raise SystemExit(main())
