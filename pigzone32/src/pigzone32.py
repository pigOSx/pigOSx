#!/usr/bin/python3
import argparse
import datetime as dt
import json
import subprocess
import threading
from pathlib import Path
import sys
import core
from stories import SECTORS

CSS = b"""
.zone-root { background-color: #10191a; color: #e7f2ef; }
.zone-root label { color:#e7f2ef; }
.zone-sidebar { background-color:#172524; border-radius:14px; padding:16px; }
.zone-root .section { color:#a0c9b8; font-weight:bold; font-size:11px; }
.zone-root .brand { font-size:26px; font-weight:bold; color:#f0fff2; }
.zone-root .heading { font-size:30px; font-weight:bold; color:#f0fff2; }
.zone-root .story-title { font-size:23px; font-weight:bold; color:#effff0; }
.zone-root .narrative { font-size:15px; }
.zone-root .dialogue { font-size:15px; font-weight:bold; color:#b6f38b; }
.zone-root .subtitle { color:#9bb9ae; font-size:13px; }
.zone-root .warning { color:#ffb6ca; font-weight:bold; }
.zone-root .number { color:#b6f38b; font-size:21px; font-weight:bold; }
.zone-root .panel { background-color:#1a2d29; border:1px solid #315148; border-radius:14px; padding:18px; }
.zone-root .result { background-color:#3a2540; border:1px solid #a3698c; border-radius:12px; padding:14px; }
.zone-root button { background-image:none; background-color:#243c35; border:1px solid #41675a; color:#e7f2ef; border-radius:8px; padding:10px 12px; text-shadow:none; box-shadow:none; }
.zone-root button label { color:#e7f2ef; font-weight:bold; }
.zone-root button:hover { background-color:#365449; }
.zone-root button:disabled { background-color:#1c302c; color:#77948a; }
.zone-root .primary { background-color:#b6f38b; border-color:#b6f38b; }
.zone-root .primary label { color:#182c22; }
.zone-root .primary:hover { background-color:#d3fbb9; }
.zone-root entry { background:#1b2b28; color:#e7f2ef; border:1px solid #41675a; }
.zone-root list { background:#182925; }
.zone-root row { border-bottom:1px solid #355046; padding:8px; }
.zone-root row:selected { background:#365449; }
.zone-root .active { background-color:#3b5f50; border-color:#a6e990; }
.zone-root scrollbar { background:#172524; }
"""

def gui(smoke=False):
    import gi
    gi.require_version("Gtk","3.0")
    from gi.repository import Gtk, Gdk, GLib, Gio
    if not Gtk.init_check()[0]:
        print("pigZone32 : aucune session graphique GTK accessible.",file=sys.stderr)
        return 2

    def label(text="",cls=None):
        w=Gtk.Label(label=text,xalign=0)
        w.set_line_wrap(True)
        if cls:w.get_style_context().add_class(cls)
        return w

    def box(spacing=10,cls=None,vertical=True):
        w=Gtk.Box(orientation=Gtk.Orientation.VERTICAL if vertical else Gtk.Orientation.HORIZONTAL,spacing=spacing)
        if cls:w.get_style_context().add_class(cls)
        return w

    def add(parent,child,expand=False):
        parent.pack_start(child,expand,expand,0);return child

    def button(text,cb,cls=None):
        w=Gtk.Button(label=text)
        if cls:w.get_style_context().add_class(cls)
        w.connect("clicked",cb);return w

    class Window(Gtk.ApplicationWindow):
        def __init__(self,app):
            super().__init__(application=app,title="pigZone32 — Centre de recherche")
            self.set_default_size(1120,760)
            self.set_size_request(760,520)
            self.set_icon_name("pigzone32")
            self.feed,self.origin=core.latest_local()
            self.view="jour";self.story,self.story_origin=core.daily(self.feed)
            self.chosen=None;self.busy=False;self.closed=False;self.last_day=dt.date.today()
            self.nav={}
            self.provider=Gtk.CssProvider();self.provider.load_from_data(CSS)
            Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(),self.provider,Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
            root=box(0, "zone-root");root.set_border_width(14);self.add(root)
            head=box(13,vertical=False)
            image=Gtk.Image.new_from_icon_name("pigzone32",Gtk.IconSize.DIALOG)
            image.set_pixel_size(64);add(head,image)
            title=box(2);add(title,label("pigZone32","brand"));add(title,label("Centre de Recherche Nucléaire et d’Insémination Porcine","subtitle"));add(head,title,True)
            add(head,button("À propos",self.about))
            add(root,head)
            add(root,label("SIMULATION SATIRIQUE  •  PRÉSIPAUTÉ DE CAUSSENS  •  DOSSIERS FICTIFS","warning"))
            main=box(14,vertical=False);main.set_margin_top(12);add(root,main,True)
            sidebar=box(8,"zone-sidebar");sidebar.set_size_request(212,-1);add(main,sidebar)
            add(sidebar,label("POSTE DE CONTRÔLE","section"))
            menu=[("jour","Le bordel du jour"),("laboratoire","Laboratoire porcin"),("antenne","Antenne martienne"),("terrain","La campagne en folie"),("bureau","Bureau des conneries"),("cantine","Cantine contaminée"),("canon","Registre officiel"),("archives","Archives locales")]
            for key, name in menu:
                w=button(name,lambda _w,k=key:self.navigate(k))
                w.set_halign(Gtk.Align.FILL);self.nav[key]=w;add(sidebar,w)
            spacer=box();add(sidebar,spacer,True)
            add(sidebar,label("TRANSMISSION GITHUB","section"))
            self.sync=add(sidebar,button("Actualiser l’univers",lambda *_:self.refresh()))
            self.sync_status=add(sidebar,label(self.origin,"subtitle"))
            scroll=Gtk.ScrolledWindow();scroll.set_policy(Gtk.PolicyType.NEVER,Gtk.PolicyType.AUTOMATIC);add(main,scroll,True)
            self.content=box(12);self.content.set_border_width(3);scroll.add(self.content)
            footer=box(8,vertical=False);footer.set_margin_top(10)
            self.footer=add(footer,label("Contenus fictifs — aucune expérience réelle.","subtitle"),True)
            add(footer,label("v"+core.VERSION+"  •  "+core.VERSION_DATE,"subtitle"));add(root,footer)
            self.navigate("jour")
            if not smoke:self.refresh()
            self.tick_id=GLib.timeout_add_seconds(60,self.tick)
            self.refresh_id=GLib.timeout_add_seconds(3600,self.refresh)
            self.connect("destroy",self.destroyed)

        def destroyed(self,*_):
            self.closed=True
            GLib.source_remove(self.tick_id);GLib.source_remove(self.refresh_id)
            Gtk.StyleContext.remove_provider_for_screen(Gdk.Screen.get_default(),self.provider)

        def tick(self):
            if dt.date.today()!=self.last_day:
                self.last_day=dt.date.today()
                if self.view=="jour":
                    self.story,self.story_origin=core.daily(self.feed);self.chosen=None;self.render()
            return True

        def refresh(self):
            if self.busy or self.closed:return True
            self.busy=True;self.sync.set_sensitive(False)
            self.sync_status.set_text("Contact avec la Terre…")
            current=self.feed
            def worker():
                try: feed=core.fetch(current);message="GitHub reçu : "+dt.datetime.now().strftime("%H:%M")
                except (OSError,ValueError,TypeError,KeyError):feed=None;message="Hors ligne — édition conservée"
                GLib.idle_add(self.refreshed,feed,message)
            threading.Thread(target=worker,daemon=True).start()
            return True

        def refreshed(self,feed,message):
            if self.closed:return False
            self.busy=False;self.sync.set_sensitive(True);self.sync_status.set_text(message)
            if feed:
                self.feed=feed;self.origin="Édition GitHub "+feed["edition"]
                if self.view=="canon":self.render()
                elif self.view=="jour" and self.chosen is None and self.story_origin in ("Édition hebdomadaire","Génération locale du jour"):
                    self.story,self.story_origin=core.daily(feed);self.render()
            return False

        def navigate(self,key):
            self.view=key
            if key=="jour":self.story,self.story_origin=core.daily(self.feed);self.chosen=None
            elif key in SECTORS:self.story=core.random_story(key,self.feed["canon"]);self.story_origin="Simulation locale inédite";self.chosen=None
            for k, w in self.nav.items():
                c=w.get_style_context()
                if k==key:c.add_class("active")
                else:c.remove_class("active")
            self.render()

        def render(self):
            for child in self.content.get_children():self.content.remove(child)
            if self.view=="canon":self.canon_view()
            elif self.view=="archives":self.archive_view()
            else:self.story_view()
            self.content.show_all()

        def heading(self,title,subtitle):
            add(self.content,label(title,"heading"));add(self.content,label(subtitle,"subtitle"))

        def story_view(self):
            s=self.story
            self.heading("En direct de Caussens" if self.view=="jour" else SECTORS[self.view],self.story_origin+"  •  "+s["date"])
            add(self.content,label(s["level"]+"  ·  "+SECTORS[s["sector"]],"warning"))
            report=box(11,"panel")
            add(report,label(s["title"],"story-title"))
            scene, sep, reference = s["report"].partition("\n\nArchive officielle consultée")
            for paragraph in scene.split("\n\n"):
                cell=label(paragraph,"dialogue" if paragraph.startswith("—") else "narrative")
                cell.set_selectable(True)
                add(report,cell)
            if sep:
                add(report,label("Archive officielle consultée"+reference,"subtitle"))
            add(self.content,report)
            if self.chosen is None:
                add(self.content,label("Et maintenant, tu fais quoi ?","section"))
                for i,c in enumerate(s["choices"]):
                    add(self.content,button(c["label"],lambda _w,n=i:self.decide(n),"primary" if i==0 else None))
            else:
                result=box(9,"result")
                add(result,label("ET LÀ, C’EST LE BORDEL…","warning"))
                add(result,label(s["choices"][self.chosen]["result"],"narrative"));add(self.content,result)
                add(self.content,button("Pousser le bordel plus loin",self.follow_story,"primary"))
            add(self.content,button("Déclencher une autre connerie",self.new_story))

        def follow_story(self,*_):
            if self.chosen is None:return
            self.story=core.followup(self.story,self.chosen,self.feed["canon"])
            self.story_origin="La suite du feuilleton";self.chosen=None;self.render()

        def new_story(self,*_):
            self.story=core.random_story(self.view if self.view in SECTORS else None,self.feed["canon"],self.story["title"])
            self.story_origin="Simulation locale inédite";self.chosen=None;self.render()

        def decide(self,n):
            if self.chosen is not None:return
            self.chosen=n
            try:
                core.record(self.story,n);self.footer.set_text("Décision enregistrée dans les archives locales.")
            except (OSError,ValueError,TypeError):
                self.footer.set_text("Impossible d’enregistrer la décision. Les archives n’ont pas été écrasées.")
            self.render()

        def canon_view(self):
            c=self.feed["canon"]
            self.heading("Registre officiel","Révision "+str(c["revision"])+"  •  "+self.origin)
            add(self.content,label("Le registre contient les faits et personnages de la fiction caussensoise. Les incidents générés par le jeu ne deviennent jamais des faits officiels automatiquement.","subtitle"))
            bar=box(8,vertical=False)
            add(bar,label(str(len(c["characters"]))+" personnages · "+str(len(c["events"]))+" faits","number"),True)
            add(bar,button("Groupe Facebook",lambda *_:Gtk.show_uri_on_window(self,core.GROUP,Gdk.CURRENT_TIME)))
            add(self.content,bar)
            query=Gtk.SearchEntry();query.set_placeholder_text("Chercher un personnage ou un fait…");add(self.content,query)
            notebook=Gtk.Notebook();add(self.content,notebook)
            charlist=box(9);facts=box(9)
            notebook.append_page(charlist,Gtk.Label(label="Personnages"))
            notebook.append_page(facts,Gtk.Label(label="Faits établis"))
            def populate(*_):
                q=query.get_text().casefold().strip()
                for target,items,fields in [(charlist,c["characters"],("name","role","note")),(facts,c["events"],("title","date","summary","source"))]:
                    for old in target.get_children():target.remove(old)
                    for item in items:
                        value=" ".join(item[f] for f in fields)
                        if q not in value.casefold():continue
                        card=box(5,"panel");add(card,label(item[fields[0]],"story-title"))
                        for i,f in enumerate(fields[1:]):
                            if item[f]:add(card,label(item[f],"subtitle" if i==0 or f=="source" else None))
                        if "characters" in item:
                            names={x["id"]:x["name"] for x in c["characters"]}
                            if item["characters"]:add(card,label("Personnages : "+", ".join(names[k] for k in item["characters"]),"subtitle"))
                        add(target,card)
                    target.show_all()
            query.connect("search-changed",populate);populate()

        def archive_view(self):
            self.heading("Archives de la Zone","Décisions enregistrées sur cet ordinateur, jamais envoyées à GitHub.")
            try:rows=core.read_archive()
            except (OSError,ValueError,TypeError):rows=[];add(self.content,label("Archives illisibles. Aucun fichier ne sera écrasé.","warning"))
            if not rows:add(self.content,label("Aucune décision enregistrée. Le chaos n’a pas encore commencé."))
            for item in rows:
                s=item["story"];choice=s["choices"][item["choice"]]
                card=box(5,"panel");add(card,label(s["title"],"story-title"));add(card,label(item["saved"][:10]+" · "+SECTORS[s["sector"]],"subtitle"))
                add(card,label("Décision : "+choice["label"]));add(card,label(choice["result"]));add(self.content,card)

        def about(self,*_):
            dlg=Gtk.MessageDialog(transient_for=self,modal=True,message_type=Gtk.MessageType.INFO,buttons=Gtk.ButtonsType.CLOSE,text="pigZone32 "+core.VERSION)
            dlg.format_secondary_text("Version du "+core.VERSION_DATE+" · Éditeur : pigOSx\n\nUnivers entièrement fictif et satirique.\nRenouvellement quotidien local ; édition GitHub hebdomadaire ; registre officiel synchronisé à l’ouverture puis toutes les heures.\n\nLes mises à jour du logiciel sont gérées séparément dans pigHub.")
            if Path("/usr/bin/pighub-central").is_file():dlg.add_button("Versions dans pigHub",1)
            response=dlg.run();dlg.destroy()
            if response==1:
                try:subprocess.Popen(["/usr/bin/pighub-central"])
                except OSError:self.footer.set_text("pigHub Central est indisponible.")

    class Application(Gtk.Application):
        def __init__(self):super().__init__(application_id="org.pigosx.Zone32",flags=Gio.ApplicationFlags.FLAGS_NONE)
        def do_activate(self):
            win=self.get_active_window() or Window(self);win.show_all();win.present()
            if smoke:GLib.idle_add(self.exercise,win)
        def exercise(self,win):
            try:
                for key in SECTORS:
                    win.navigate(key)
                    assert win.story["sector"]==key
                    win.decide(0)
                win.navigate("archives")
                assert len(core.read_archive())==len(SECTORS)
                win.navigate("canon")
                win.navigate("jour")
                win.new_story()
                win.decide(1)
                win.follow_story()
                assert win.chosen is None
                win.decide(2)
                assert len(core.read_archive())==len(SECTORS)+2
                print("GUI smoke: five sectors, choices, archives, canon and daily report OK")
                self.smoke_result=0
            except Exception:
                import traceback
                traceback.print_exc()
                self.smoke_result=1
            win.destroy()
            self.quit()
            return False
    app=Application()
    app.smoke_result=1
    code=app.run([sys.argv[0]])
    return app.smoke_result if smoke else code

def main():
    parser=argparse.ArgumentParser(description="Zone 32 · simulation satirique caussensoise")
    parser.add_argument("--version",action="store_true");parser.add_argument("--rapport",action="store_true",help="Afficher le rapport du jour sans interface graphique")
    parser.add_argument("--smoke-test",action="store_true",help=argparse.SUPPRESS)
    args=parser.parse_args()
    if args.version:print(core.VERSION);return 0
    if args.rapport:
        feed,_=core.latest_local();story,origin=core.daily(feed);print(json.dumps(story,ensure_ascii=False,indent=2));return 0
    if args.smoke_test:
        # Never use the real profile when exercising buttons.
        import tempfile, os
        with tempfile.TemporaryDirectory() as d:
            os.environ["XDG_DATA_HOME"]=d
            os.environ["XDG_CACHE_HOME"]=d
            return gui(smoke=True)
    return gui()
if __name__=="__main__":sys.exit(main())
