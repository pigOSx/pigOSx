#!/usr/bin/python3
import argparse
import datetime as dt
import json
import subprocess
import threading
from pathlib import Path
import sys
import core
import cerfa
import news_pdf
import catalogues
import pdfread
from stories import SECTORS

CSS = b"""
.zone-root, window.zone-window, .zone-root viewport { background-color:#0b1021; color:#f1f5ff; }
.zone-root label { color:#f1f5ff; text-shadow:none; }
.zone-root .command-header { background-color:#141e36; border:1px solid #354c77; border-radius:16px; padding:16px; }
.zone-root .zone-sidebar { background-color:#121b30; border:1px solid #2e4162; border-radius:14px; padding:12px; }
.zone-root .section { color:#b6c8ed; font-weight:bold; font-size:12px; }
.zone-root .brand { font-size:30px; font-weight:bold; color:#f6f7ff; }
.zone-root .heading { font-size:30px; font-weight:bold; color:#f6f7ff; }
.zone-root .story-title { font-size:25px; font-weight:bold; color:#ffffff; }
.zone-root .narrative { font-size:17px; color:#f1f5ff; }
.zone-root .dialogue { font-size:18px; font-weight:bold; color:#ffe3a5; }
.zone-root .speech { background-color:#30273d; border-left:4px solid #ffc96f; border-radius:8px; padding:15px; }
.zone-root .subtitle { color:#bdcae5; font-size:13px; }
.zone-root .warning { color:#ffc96f; font-weight:bold; font-size:14px; }
.zone-root .number { color:#9fefff; font-size:19px; font-weight:bold; }
.zone-root .status-panel { background-color:#172743; border:1px solid #456999; border-radius:12px; padding:13px 15px; }
.zone-root .panel { background-color:#19243a; border:1px solid #394d73; border-radius:15px; padding:20px; }
.zone-root .result { background-color:#2b2042; border:1px solid #b6a1ff; border-radius:14px; padding:17px; }
.zone-root button { background-image:none; background-color:#202e49; border:1px solid #476184; color:#f1f5ff; border-radius:9px; padding:11px 13px; text-shadow:none; box-shadow:none; }
.zone-root button label { color:#f1f5ff; font-weight:bold; font-size:14px; }
.zone-root button:hover { background-color:#354766; border-color:#9fefff; }
.zone-root button:focus { border-color:#f8eab9; }
.zone-root button:disabled { background-color:#202a3c; color:#aab8d2; }
.zone-root .primary { background-color:#a6e9ff; border-color:#a6e9ff; }
.zone-root .primary label { color:#0e2035; }
.zone-root .primary:hover { background-color:#d3f5ff; }
.zone-root .choice { background-color:#243654; border-color:#647fa5; padding:13px 15px; }
.zone-root .choice label { font-size:16px; }
.zone-root .choice:hover { background-color:#3a5074; border-color:#b4edff; }
.zone-root .active { background-color:#273d65; border-color:#a6e9ff; }
.zone-root .active label { color:#b9f1ff; }
.zone-root entry { background:#19243a; color:#f1f5ff; border:1px solid #547194; }
.zone-root list, .zone-root notebook, .zone-root notebook header, .zone-root notebook stack { background-color:#19243a; color:#f1f5ff; }
.zone-root row { border-bottom:1px solid #394d73; padding:8px; }
.zone-root row:selected { background:#354766; }
.zone-root scrollbar { background:#0d162a; }
.zone-root scrollbar slider { background:#7186ad; border:2px solid #0d162a; min-height:32px; min-width:8px; border-radius:8px; }
.zone-root expander { color:#bdcae5; }
"""

def gui(smoke=False):
    import gi
    gi.require_version("Gtk","3.0")
    from gi.repository import Gtk, Gdk, GLib, Gio, Pango
    if not Gtk.init_check()[0]:
        print("pigZone32 : aucune session graphique GTK accessible.",file=sys.stderr)
        return 2

    def label(text="",cls=None):
        w=Gtk.Label(label=text,xalign=0)
        w.set_line_wrap(True)
        w.set_line_wrap_mode(Pango.WrapMode.WORD_CHAR)
        w.set_max_width_chars(94 if cls in ("narrative","dialogue") else 70)
        if cls:w.get_style_context().add_class(cls)
        return w

    def box(spacing=10,cls=None,vertical=True):
        w=Gtk.Box(orientation=Gtk.Orientation.VERTICAL if vertical else Gtk.Orientation.HORIZONTAL,spacing=spacing)
        if cls:w.get_style_context().add_class(cls)
        return w

    def add(parent,child,expand=False):
        parent.pack_start(child,expand,expand,0);return child

    def button(text,cb,cls=None):
        w=Gtk.Button()
        child=label(text)
        child.set_xalign(0 if cls=="choice" else 0.5)
        w.add(child)
        if cls:w.get_style_context().add_class(cls)
        w.connect("clicked",cb);return w

    class Window(Gtk.ApplicationWindow):
        def __init__(self,app):
            super().__init__(application=app,title="pigZone32 — Centre de recherche")
            self.set_default_size(1220,820)
            self.set_size_request(760,490)
            self.get_style_context().add_class("zone-window")
            self.set_icon_name("pigzone32")
            self.feed,self.origin=core.latest_local()
            self.view="jour";self.story,self.story_origin=core.daily(self.feed)
            self.chosen=None;self.busy=False;self.closed=False;self.last_day=dt.date.today()
            self.nav={};self.canon_kind="characters";self.canon_query="";self.canon_page=0
            self.cerfa_query="";self.cerfa_page=0
            self.catalogue_page=0;self.catalogue_store=None
            self.provider=Gtk.CssProvider();self.provider.load_from_data(CSS)
            Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(),self.provider,Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
            root=box(10, "zone-root");root.set_border_width(14);self.add(root)
            head=box(14,"command-header",vertical=False)
            image=Gtk.Image.new_from_icon_name("pigzone32",Gtk.IconSize.DIALOG)
            image.set_pixel_size(64);add(head,image)
            title=box(3);add(title,label("pigZone32","brand"));add(title,label("Centre de Recherche Nucléaire et d’Insémination Porcine","subtitle"));add(title,label("ZONE 32  ·  CAUSSENS  ·  RECHERCHE","section"));add(head,title,True)
            add(head,button("À propos",self.about))
            add(root,head)
            main=box(14,vertical=False);add(root,main,True)
            side_scroll=Gtk.ScrolledWindow()
            side_scroll.set_policy(Gtk.PolicyType.NEVER,Gtk.PolicyType.AUTOMATIC)
            side_scroll.set_size_request(226,-1);add(main,side_scroll)
            sidebar=box(8,"zone-sidebar");side_scroll.add(sidebar)
            add(sidebar,label("POSTE DE CONTRÔLE","section"))
            menu=[("jour","Le bordel du jour"),("laboratoire","Labo des culs savants"),("antenne","S.O.S. Martiens"),("terrain","Purin & campagne"),("bureau","Bureau des conneries"),("cantine","Cantoche de l’enfer"),("canon","Registre officiel"),("catalogues","Catalogues d’État"),("cerfa","CERFA officiels"),("archives","Archives locales")]
            for key, name in menu:
                w=button(name,lambda _w,k=key:self.navigate(k))
                w.set_halign(Gtk.Align.FILL);self.nav[key]=w;add(sidebar,w)
            spacer=box();add(sidebar,spacer,True)
            add(sidebar,label("TRANSMISSION GITHUB","section"))
            self.sync=add(sidebar,button("Actualiser l’univers",lambda *_:self.refresh()))
            self.sync_status=add(sidebar,label(self.origin,"subtitle"))
            scroll=Gtk.ScrolledWindow();scroll.set_policy(Gtk.PolicyType.NEVER,Gtk.PolicyType.AUTOMATIC);add(main,scroll,True)
            self.scroll=scroll
            self.content=box(15);self.content.set_border_width(4);scroll.add(self.content)
            def limit_width(_widget,allocation):
                margin=max(4,(allocation.width-1050)//2)
                if self.content.get_margin_start()!=margin:
                    self.content.set_margin_start(margin);self.content.set_margin_end(margin)
            scroll.connect("size-allocate",limit_width)
            footer=box(8,vertical=False);footer.set_margin_top(10)
            self.footer=add(footer,label("Centre de recherche · Registre et scénarios.","subtitle"),True)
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
            elif key in SECTORS:self.story=core.random_story(key,self.feed["canon"]);self.story_origin="Nouveau dossier du jour";self.chosen=None
            for k, w in self.nav.items():
                c=w.get_style_context()
                if k==key:c.add_class("active")
                else:c.remove_class("active")
            self.render()

        def render(self):
            for child in self.content.get_children():self.content.remove(child)
            if self.view=="canon":self.canon_view()
            elif self.view=="archives":self.archive_view()
            elif self.view=="cerfa":self.cerfa_view()
            elif self.view=="catalogues":self.catalogues_view()
            else:self.story_view()
            self.content.show_all()
            self.scroll.get_vadjustment().set_value(0)

        def heading(self,title,subtitle):
            add(self.content,label(title,"heading"));add(self.content,label(subtitle,"subtitle"))

        def story_view(self):
            s=self.story
            self.heading("Le bordel du jour" if self.view=="jour" else SECTORS[self.view],self.story_origin+"  •  "+s["date"])
            metrics=box(10,vertical=False)
            status=box(5,"status-panel")
            add(status,label("NIVEAU D’ALERTE","section"))
            add(status,label(s["level"],"warning"));add(metrics,status,True)
            sector=box(5,"status-panel")
            add(sector,label("SECTEUR EN VRAC","section"))
            add(sector,label(SECTORS[s["sector"]],"number"));add(metrics,sector,True)
            add(self.content,metrics)
            add(self.content,button("Éditer cette actualité en PDF",lambda *_:self.export_news(story=s,choice=self.chosen),"primary"))
            report=box(14,"panel")
            add(report,label("DOSSIER "+s["id"].upper(),"section"))
            add(report,label(s["title"],"story-title"))
            scene, sep, reference = s["report"].partition("\n\nArchive officielle consultée")
            for paragraph in scene.split("\n\n"):
                cell=label(paragraph,"dialogue" if paragraph.startswith("—") else "narrative")
                cell.set_selectable(True)
                if paragraph.startswith("—"):
                    speech=box(4,"speech");add(speech,cell);add(report,speech)
                else:add(report,cell)
            if sep:
                details=Gtk.Expander(label="Liaisons avec les archives de Caussens")
                info=label("Archive officielle consultée"+reference,"subtitle")
                info.set_margin_top(8);details.add(info);add(report,details)
            add(self.content,report)
            if self.chosen is None:
                add(self.content,label("À toi de démerder cette cagade","story-title"))
                for i,c in enumerate(s["choices"]):
                    add(self.content,button(str(i+1)+"   "+c["label"],lambda _w,n=i:self.decide(n),"choice"))
            else:
                result=box(10,"result")
                add(result,label("ET MAINTENANT, LE BORDEL EST COMPLET…","warning"))
                add(result,label(s["choices"][self.chosen]["result"],"narrative"));add(self.content,result)
                add(self.content,button("Pousser le bordel plus loin",self.follow_story,"primary"))
            add(self.content,button("Générer le CERFA de ce dossier",lambda *_:self.cerfa_choice(cerfa.draft(story=s))))
            add(self.content,button("Déclencher une autre connerie",self.new_story))

        def follow_story(self,*_):
            if self.chosen is None:return
            self.story=core.followup(self.story,self.chosen,self.feed["canon"])
            self.story_origin="La suite du feuilleton";self.chosen=None;self.render()

        def new_story(self,*_):
            self.story=core.random_story(self.view if self.view in SECTORS else None,self.feed["canon"],self.story["title"])
            self.story_origin="Nouveau dossier du jour";self.chosen=None;self.render()

        def decide(self,n):
            if self.chosen is not None:return
            self.chosen=n
            try:
                core.record(self.story,n);self.footer.set_text("Décision enregistrée dans les archives locales.")
            except (OSError,ValueError,TypeError):
                self.footer.set_text("Impossible d’enregistrer la décision. Les archives n’ont pas été écrasées.")
            self.story=core.followup(self.story,n,self.feed["canon"])
            self.story_origin="La suite du feuilleton";self.chosen=None
            self.render()
        def open_register_pdf(self,widget):
            widget.set_sensitive(False)
            self.footer.set_text("Récupération du registre PDF officiel…")
            def worker():
                try: path,origin=core.register_pdf()
                except (OSError,ValueError): path,origin=None,"Registre PDF indisponible."
                GLib.idle_add(finish,path,origin)
            def finish(path,origin):
                if self.closed:return False
                widget.set_sensitive(True)
                self.footer.set_text(origin)
                if path is not None:
                    self.open_local_pdf(path)
                return False
            threading.Thread(target=worker,daemon=True).start()

        def canon_view(self):
            c=self.feed["canon"]
            self.heading("Registre officiel des habitants",self.origin)
            add(self.content,label(f"Population officielle : 700 habitants · Les {max(0,700-len(c['characters']))} autres n’ont rien foutu qui mérite une fiche.","subtitle"))
            bar=box(8,vertical=False)
            add(bar,label(str(len(c["characters"]))+" habitants répertoriés · "+str(len(c["events"]))+" faits","number"),True)
            add(bar,button("Lire et imprimer le registre PDF",self.open_register_pdf,"primary"))
            add(self.content,bar)
            tabs=box(8,vertical=False)
            query=Gtk.SearchEntry()
            query.set_placeholder_text("Chercher un nom, un métier, un âge, un fait…")
            query.set_text(self.canon_query)
            controls=box(8,vertical=False)
            count=label("","subtitle")
            add(controls,count,True)
            cards=box(9)
            # Render only a small page: GTK/X11 cannot safely lay out hundreds of
            # tall cards in one viewport, especially on older graphics drivers.
            def paginate(delta):
                self.canon_page=max(0,self.canon_page+delta);populate()
            prev=button("◀ Précédent",lambda *_:paginate(-1));nxt=button("Suivant ▶",lambda *_:paginate(1))
            add(controls,prev);add(controls,nxt)
            people=button("Habitants",lambda *_:switch("characters"))
            facts=button("Faits établis",lambda *_:switch("events"))
            add(tabs,people,True);add(tabs,facts,True)
            add(self.content,tabs);add(self.content,query);add(self.content,controls);add(self.content,cards)
            def switch(kind):
                self.canon_kind=kind;self.canon_page=0;populate()
            def populate(*_):
                items,total,page,last=core.register_page(c,self.canon_kind,self.canon_query,self.canon_page)
                self.canon_page=page
                for w,kind in ((people,"characters"),(facts,"events")):
                    ctx=w.get_style_context()
                    if kind==self.canon_kind:ctx.add_class("active")
                    else:ctx.remove_class("active")
                count.set_text(f"{total} résultat(s) · Page {page+1}/{last+1}")
                prev.set_sensitive(page>0);nxt.set_sensitive(page<last)
                for child in cards.get_children():cards.remove(child)
                if not items:add(cards,label("Aucun résultat pour cette recherche.","subtitle"))
                for item in items:
                    card=box(5,"panel")
                    if self.canon_kind=="characters":
                        add(card,label(item["name"],"story-title"))
                        # Structured age and role are already in the canonical note.
                        body=label(item["note"] if "Notice : " in item["note"] else item["role"]+"\n"+item["note"])
                        body.set_selectable(True);add(card,body)
                    else:
                        add(card,label(item["title"],"story-title"));add(card,label(item["date"] or "Date inconnue","subtitle"))
                        add(card,label(item["summary"]));add(card,label(item["source"],"subtitle"))
                        names={x["id"]:x["name"] for x in c["characters"]}
                        if item["characters"]:add(card,label("Habitants : "+", ".join(names[k] for k in item["characters"]),"subtitle"))
                        add(card,button("Éditer ce fait en PDF",lambda _w,e=item,names=names:self.export_news(event=e,names=[names[k] for k in e["characters"]])))
                    add(cards,card)
                cards.show_all()
            def changed(*_):
                self.canon_query=query.get_text();self.canon_page=0;populate()
            query.connect("search-changed",changed)
            populate()

        def export_news(self,**kwargs):
            try:path=news_pdf.export(**kwargs)
            except (OSError,ValueError,TypeError,ImportError) as e:
                self.footer.set_text("Création du bulletin impossible : "+str(e));return
            self.footer.set_text("Bulletin officiel enregistré : "+path.name)
            self.open_local_pdf(path)

        def open_local_pdf(self,path):
            try:
                path=Path(path)
                if path.is_dir():
                    Gtk.show_uri_on_window(self,path.resolve().as_uri(),Gdk.CURRENT_TIME)
                else:
                    pdfread.open_pdf(path)
                    self.footer.set_text("Document ouvert en lecture. Impression disponible dans le lecteur (Ctrl+P).")
            except (OSError,ValueError,GLib.Error) as e:
                self.footer.set_text("Ouverture impossible : "+str(e)+" Le document reste enregistré.")

        def cerfa_choice(self,draft):
            dlg=Gtk.MessageDialog(transient_for=self,modal=True,message_type=Gtk.MessageType.QUESTION,buttons=Gtk.ButtonsType.NONE,text=draft["title"])
            dlg.format_secondary_text("Formulaire présipautaire. Choisis comment le remplir. Chaque PDF créé sera gardé sur ce PC.")
            dlg.add_button("Annuler",Gtk.ResponseType.CANCEL);dlg.add_button("PDF vierge / imprimer",1);dlg.add_button("Remplir à l’écran",2)
            result=dlg.run();dlg.destroy()
            if result==1:self.save_cerfa(draft)
            elif result==2:self.fill_cerfa(draft)

        def fill_cerfa(self,draft):
            dlg=Gtk.Dialog(title="Remplir le CERFA · pigZone32",transient_for=self,modal=True)
            dlg.set_default_size(580,510)
            dlg.add_button("Annuler",Gtk.ResponseType.CANCEL)
            dlg.add_button("Enregistrer le PDF",Gtk.ResponseType.OK)
            content=dlg.get_content_area();content.set_border_width(14);content.set_spacing(8)
            add(content,label(draft["title"],"story-title"))
            add(content,label("Les informations restent sur cet ordinateur. Aucun champ n’est obligatoire.","subtitle"))
            widgets={}
            for key,caption,maximum in cerfa.FIELDS:
                add(content,label(caption))
                if key in ("motif","observations"):
                    view=Gtk.TextView();view.set_wrap_mode(Gtk.WrapMode.WORD_CHAR);view.set_accepts_tab(False)
                    scroll=Gtk.ScrolledWindow();scroll.set_size_request(-1,74);scroll.add(view);add(content,scroll)
                    widgets[key]=(view,True)
                else:
                    entry=Gtk.Entry();entry.set_max_length(maximum);add(content,entry);widgets[key]=(entry,False)
            warning=label("","warning");add(content,warning);dlg.show_all()
            while dlg.run()==Gtk.ResponseType.OK:
                values={}
                for key,(w,multi) in widgets.items():
                    if multi:
                        buf=w.get_buffer();values[key]=buf.get_text(buf.get_start_iter(),buf.get_end_iter(),True)
                    else:values[key]=w.get_text()
                try:cerfa.values_checked(values)
                except ValueError as e:warning.set_text(str(e));continue
                dlg.destroy();self.save_cerfa(draft,values);return
            dlg.destroy()

        def save_cerfa(self,draft,values=None):
            try:path,form=cerfa.create(draft,values)
            except (OSError,ValueError,TypeError,ImportError,cerfa.sqlite3.Error) as e:
                self.footer.set_text("Création du CERFA impossible : "+str(e));return
            self.footer.set_text(form["reference"]+" enregistré. Imprime-le ou conserve-le.")
            if self.view=="cerfa":
                self.cerfa_page=0;self.render()
            self.open_local_pdf(path)

        def cerfa_view(self):
            self.heading("Bureau des CERFA","Formulaires officiels de la Présipauté à remplir à l’écran ou à imprimer. Conservation locale sans quota logiciel.")
            form=box(9,"panel")
            add(form,label("Créer un formulaire","story-title"))
            selector=Gtk.ComboBoxText()
            for sector,titles in cerfa.TEMPLATES.items():
                for j,title in enumerate(titles):selector.append(sector+":"+str(j),title)
            selector.set_active(0);add(form,selector)
            def selected():
                sector,j=selector.get_active_id().split(":");return cerfa.draft(sector,title=cerfa.TEMPLATES[sector][int(j)])
            actions=box(8,vertical=False)
            add(actions,button("Remplir à l’écran",lambda *_:self.fill_cerfa(selected()),"primary"),True)
            add(actions,button("PDF vierge / imprimer",lambda *_:self.save_cerfa(selected())),True)
            add(form,actions);add(self.content,form)
            add(self.content,label("Tous les formulaires enregistrés","story-title"))
            search=Gtk.SearchEntry();search.set_placeholder_text("Chercher par référence, titre ou dossier…");search.set_text(self.cerfa_query);add(self.content,search)
            bar=box(8,vertical=False);status=label("","subtitle");add(bar,status,True)
            def move(delta):self.cerfa_page=max(0,self.cerfa_page+delta);populate()
            prev=button("◀ Précédent",lambda *_:move(-1));nxt=button("Suivant ▶",lambda *_:move(1))
            add(bar,prev);add(bar,nxt);add(self.content,bar)
            add(self.content,button("Ouvrir le dossier des PDF",lambda *_:self.open_local_pdf(cerfa.directory())))
            cards=box(9);add(self.content,cards)
            def open_saved(row):
                try:self.open_local_pdf(cerfa.pdf_path(row["id"]))
                except (OSError,ValueError) as e:self.footer.set_text(str(e))
            def copy_fill(row):
                d={"title":row["title"],"sector":row["sector"],"subject":row["subject"],"dossier":"Archives locales"};self.fill_cerfa(d)
            def populate(*_):
                for child in cards.get_children():cards.remove(child)
                try:rows,n,page,last=cerfa.list_forms(self.cerfa_query,self.cerfa_page)
                except (OSError,ValueError,cerfa.sqlite3.Error) as e:
                    status.set_text("Catalogue indisponible : "+str(e));return
                self.cerfa_page=page;status.set_text(f"{n} formulaire(s) · Page {page+1}/{last+1}")
                prev.set_sensitive(page>0);nxt.set_sensitive(page<last)
                if not rows:add(cards,label("Aucun formulaire enregistré pour cette recherche.","subtitle"))
                for row in rows:
                    card=box(5,"panel");add(card,label(row["title"],"story-title"))
                    add(card,label(row["reference"]+" · "+row["created"][:10]+" · "+row["state"]+" à la création","subtitle"))
                    add(card,label(row["subject"]));buttons=box(8,vertical=False)
                    add(buttons,button("Ouvrir / imprimer",lambda _w,row=row:open_saved(row)),True)
                    add(buttons,button("Remplir une copie",lambda _w,row=row:copy_fill(row)),True)
                    add(card,buttons);add(cards,card)
                cards.show_all()
            def changed(*_):self.cerfa_query=search.get_text();self.cerfa_page=0;populate()
            search.connect("search-changed",changed);populate()

        def catalogues_view(self):
            self.heading("Catalogues d’État","Crée un catalogue PDF des enseignes de la Présipauté, puis retrouve toutes les éditions sur ce PC.")
            form=box(9,"panel")
            add(form,label("Nouvelle édition","story-title"))
            selector=Gtk.ComboBoxText()
            for key,store in catalogues.STORES.items():selector.append(key,store[0])
            selector.set_active(0);add(form,selector)
            def generate(*_):
                try:path=catalogues.generate(selector.get_active_id())
                except (OSError,ValueError,TypeError,ImportError) as e:
                    self.footer.set_text("Création impossible : "+str(e));return
                self.catalogue_page=0;self.catalogue_store=None
                self.footer.set_text("Catalogue enregistré : "+path.name)
                self.render();self.open_local_pdf(path)
            add(form,button("Générer le catalogue PDF",generate,"primary"))
            add(self.content,form)
            add(self.content,label("Éditions enregistrées","story-title"))
            filtrer=Gtk.ComboBoxText();filtrer.append("all","Toutes les enseignes")
            for key,store in catalogues.STORES.items():filtrer.append(key,store[0])
            filtrer.set_active_id(self.catalogue_store or "all");add(self.content,filtrer)
            bar=box(8,vertical=False);status=label("","subtitle");add(bar,status,True)
            def move(delta):self.catalogue_page=max(0,self.catalogue_page+delta);populate()
            prev=button("◀ Précédent",lambda *_:move(-1));nxt=button("Suivant ▶",lambda *_:move(1))
            add(bar,prev);add(bar,nxt);add(self.content,bar)
            add(self.content,button("Ouvrir le dossier des catalogues",lambda *_:self.open_local_pdf(catalogues.directory())))
            cards=box(8);add(self.content,cards)
            def populate(*_):
                for child in cards.get_children():cards.remove(child)
                try:rows,n,page,last=catalogues.list_catalogues(self.catalogue_store,self.catalogue_page)
                except (OSError,ValueError) as e:
                    status.set_text("Archives indisponibles : "+str(e));return
                self.catalogue_page=page;status.set_text(f"{n} édition(s) · Page {page+1}/{last+1}")
                prev.set_sensitive(page>0);nxt.set_sensitive(page<last)
                if not rows:add(cards,label("Aucun catalogue enregistré pour cette enseigne.","subtitle"))
                for row in rows:
                    card=box(5,"panel");add(card,label(row["title"],"story-title"))
                    add(card,label(row["created"].strftime("%d/%m/%Y à %H:%M:%S")+" · "+row["reference"],"subtitle"))
                    add(card,button("Lire et imprimer le PDF",lambda _w,row=row:self.open_local_pdf(row["path"])))
                    add(cards,card)
                cards.show_all()
            def changed(*_):
                self.catalogue_store=filtrer.get_active_id()
                if self.catalogue_store=="all":self.catalogue_store=None
                self.catalogue_page=0;populate()
            filtrer.connect("changed",changed);populate()

        def archive_view(self):
            self.heading("Archives de la Zone","Décisions enregistrées sur cet ordinateur, jamais envoyées à GitHub.")
            try:rows=core.read_archive()
            except (OSError,ValueError,TypeError):rows=[];add(self.content,label("Archives illisibles. Aucun fichier ne sera écrasé.","warning"))
            add(self.content,button("Ouvrir les bulletins PDF enregistrés",lambda *_:self.open_local_pdf(news_pdf.directory())))
            if not rows:add(self.content,label("Aucune décision enregistrée. Le chaos n’a pas encore commencé."))
            for item in rows:
                s=item["story"];choice=s["choices"][item["choice"]]
                card=box(5,"panel");add(card,label(s["title"],"story-title"));add(card,label(item["saved"][:10]+" · "+SECTORS[s["sector"]],"subtitle"))
                add(card,label("Décision : "+choice["label"]));add(card,label(choice["result"]));add(card,button("Éditer le bulletin PDF",lambda _w,s=s,n=item["choice"]:self.export_news(story=s,choice=n)));add(card,button("CERFA de ce dossier",lambda _w,s=s:self.cerfa_choice(cerfa.draft(story=s))));add(self.content,card)

        def about(self,*_):
            dlg=Gtk.MessageDialog(transient_for=self,modal=True,message_type=Gtk.MessageType.INFO,buttons=Gtk.ButtonsType.CLOSE,text="pigZone32 "+core.VERSION)
            dlg.format_secondary_text("Version du "+core.VERSION_DATE+" · Éditeur : pigOSx\n\nCentre de recherche · Services de la Présipauté. Les documents présipautaires ne sont pas des documents de l’administration française.\nRenouvellement quotidien local ; édition GitHub hebdomadaire ; registre officiel synchronisé à l’ouverture puis toutes les heures.\n\nLes mises à jour du logiciel sont gérées séparément dans pigHub.")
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
                win.resize(900,600)
                for key in SECTORS:
                    win.navigate(key)
                    assert win.story["sector"]==key
                    win.decide(0)
                win.navigate("archives")
                assert len(core.read_archive())==len(SECTORS)
                win.navigate("canon")
                win.navigate("cerfa")
                win.navigate("catalogues")
                assert catalogues.list_catalogues()[1]==0
                catalogues.generate("pigloo")
                win.render()
                assert catalogues.list_catalogues()[1]==1
                win.navigate("jour")
                win.new_story()
                prior=win.story["id"]
                win.decide(1)
                assert win.chosen is None and win.story["id"]!=prior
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
    parser=argparse.ArgumentParser(description="Zone 32 · Centre de recherche caussensois")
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
