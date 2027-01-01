#!/usr/bin/python3
import sys
import json
import threading
import subprocess
from pathlib import Path
import core
from integrate import integrate

if "--version" in sys.argv:
    print(core.VERSION); sys.exit(0)
if "--integrate" in sys.argv:
    try: print(integrate())
    except (OSError, ValueError, SyntaxError) as e:
        print("Intégration non effectuée : " + str(e), file=sys.stderr); sys.exit(1)
    sys.exit(0)

import gi
gi.require_version("Gtk","3.0")
from gi.repository import Gtk, GLib, Gio

class Window(Gtk.ApplicationWindow):
    def __init__(self, app):
        super().__init__(application=app,title="pigHub — Versions et mises à jour")
        self.set_default_size(1010,690)
        self.set_icon_name("pighub-central")
        box=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=12,margin=16)
        self.add(box)
        heading=Gtk.Box(spacing=12)
        heading.pack_start(Gtk.Image.new_from_icon_name("pighub-central",Gtk.IconSize.DIALOG),False,False,0)
        title=Gtk.Label(label="Versions et mises à jour")
        title.get_style_context().add_class("title")
        heading.pack_start(title,False,False,0)
        heading.pack_end(Gtk.Label(label="pigHub Central "+core.VERSION+""),False,False,0)
        box.pack_start(heading,False,False,0)
        self.status=Gtk.Label(xalign=0,label="Lecture du catalogue…")
        self.status.set_line_wrap(True)
        box.pack_start(self.status,False,False,0)
        controls=Gtk.Box(spacing=8)
        self.query=Gtk.SearchEntry()
        self.query.set_placeholder_text("Rechercher une application…")
        self.query.connect("search-changed",lambda *_:self.render())
        controls.pack_start(self.query,True,True,0)
        self.refresh_button=Gtk.Button(label="Actualiser")
        self.refresh_button.connect("clicked",lambda *_:self.refresh())
        controls.pack_start(self.refresh_button,False,False,0)
        mint=Gtk.Button(label="Mises à jour Linux Mint")
        mint.connect("clicked",self.mint)
        mint.set_sensitive(Path("/usr/bin/mintupdate").exists())
        controls.pack_end(mint,False,False,0)
        box.pack_start(controls,False,False,0)
        scroll=Gtk.ScrolledWindow()
        self.list=Gtk.ListBox(selection_mode=Gtk.SelectionMode.NONE)
        scroll.add(self.list)
        box.pack_start(scroll,True,True,0)
        box.pack_start(Gtk.Label(label="Les constructions pilotes ne sont pas installées automatiquement. Le canal stable utilise APT signé.",xalign=0,wrap=True),False,False,0)
        self.rows=[]
        self.busy=False
        self.refresh()
        self.timer=GLib.timeout_add_seconds(900,self.refresh)
        self.connect("destroy",lambda *_:GLib.source_remove(self.timer))
    def mint(self,*_):
        try: subprocess.Popen(["/usr/bin/mintupdate"])
        except OSError as e: self.status.set_text("Gestionnaire indisponible : "+str(e))
    def refresh(self):
        if self.busy: return True
        self.busy=True
        self.refresh_button.set_sensitive(False)
        def work():
            try:
                data=core.fetch()
                try: core.save_cache(data)
                except OSError: pass
                note="GitHub : catalogue actualisé. Synchronisation APT " + ("active." if core.fleet_active() else "non active.")
            except (OSError, ValueError, TypeError, KeyError):
                try:
                    data,date=core.cached()
                    note="Hors ligne — dernier catalogue GitHub du "+date
                except (OSError,ValueError,TypeError):
                    data=json.loads(Path(__file__).with_name("catalogue.json").read_text())
                    note="Hors ligne — catalogue fourni avec le paquet, versions distantes non vérifiées."
            try:
                rows=core.inventory(data)
                note+=" "+core.local_sync_status()
            except Exception:
                rows=[]
                note="Inventaire indisponible. Réessayer."
            GLib.idle_add(self.finish,rows,note)
        threading.Thread(target=work,daemon=True).start()
        return True
    def finish(self,rows,note):
        self.rows=rows
        self.status.set_text(note)
        self.busy=False
        self.refresh_button.set_sensitive(True)
        self.render()
        return False
    def render(self):
        for child in self.list.get_children(): self.list.remove(child)
        query=self.query.get_text().casefold().strip()
        fleet=core.fleet_active()
        for row in self.rows:
            if query not in (row["name"]+" "+row["id"]).casefold(): continue
            line=Gtk.Box(spacing=12,margin=10)
            icon=row["icon"] or row["id"]
            packaged=core.system_icon(icon)
            if packaged:icon=str(packaged)
            theme=Gtk.IconTheme.get_default()
            image=Gtk.Image()
            try:
                if icon.startswith("/") and Path(icon).is_file():
                    from gi.repository import GdkPixbuf
                    image.set_from_pixbuf(GdkPixbuf.Pixbuf.new_from_file_at_scale(icon,48,48,True))
                else: image.set_from_icon_name(icon if theme.has_icon(icon) else "application-x-executable",Gtk.IconSize.DIALOG)
            except Exception: image.set_from_icon_name("application-x-executable",Gtk.IconSize.DIALOG)
            line.pack_start(image,False,False,0)
            details=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=3)
            def add(text):
                label=Gtk.Label(label=text,xalign=0,wrap=True)
                label.set_selectable(True)
                details.pack_start(label,False,False,0)
            add(row["name"]+" — "+row["description"])
            add("Sur cet ordinateur : "+(row["version"] or row["status"]))
            if not row["registered"]: add("Application locale — pas encore enregistrée sur GitHub.")
            elif not row["builds"]: add("GitHub : aucune construction validée annoncée.")
            for package,version in sorted(row["stable_components"].items()):add("Canal stable APT : "+package+" "+version)
            if row["registered"] and not row["stable_components"]:add("Aucune version stable détectée dans l’index APT local.")
            for b in row["builds"]:
                add("GitHub : "+b["component"]+" "+b["version"]+" · "+("construction pilote" if b["channel"]=="pilot" else "construction annoncée ; voir le canal APT ci-dessus"))
                add("Composant installé : "+(b["installed_version"] or "non détecté")+" · "+b["publisher"]+" · "+b["date"])
                add(b["changelog"])
            add("Distribution stable : timer actif" if fleet else "Distribution stable : timer inactif")
            line.pack_start(details,True,True,0)
            if row["installed"] and row["launch_id"]:
                launch=Gtk.Button(label="Ouvrir")
                launch.connect("clicked",self.launch_application,row["launch_id"])
                line.pack_end(launch,False,False,0)
            self.list.add(line)
        self.list.show_all()

    def launch_application(self,_,desktop_id):
        try:
            application=Gio.DesktopAppInfo.new(desktop_id)
            if not application:raise ValueError("Lanceur indisponible.")
            application.launch([],None)
        except (ValueError,GLib.Error) as e:self.status.set_text("Ouverture impossible : "+str(e))

class App(Gtk.Application):
    def __init__(self): super().__init__(application_id="org.pigosx.HubCentral")
    def do_activate(self):
        win=self.get_active_window() or Window(self)
        win.show_all(); win.present()

if __name__=="__main__": sys.exit(App().run([sys.argv[0]]))

