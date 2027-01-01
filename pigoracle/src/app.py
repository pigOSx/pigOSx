#!/usr/bin/env python3
"""pigOracle — a local astronomy and symbolic reading companion."""
from datetime import datetime, timezone, timedelta
import math
import os
import subprocess
from pathlib import Path
import gi
gi.require_version("Gtk","3.0")
from gi.repository import Gtk, Gdk, GdkPixbuf, Pango, GObject
import oracle as o
from report import create_pdf
import documents as docs
import games
from ambience import Ambience
CSS=b"""
window {background:#121322;color:#eee9fb;}
label {color:#eee9fb;}
headerbar {background:#191b2e;color:#f5dc9b;border-bottom:1px solid #34354e;}
.header {font-size:29px;font-weight:700;color:#f8df9f;}
.sub {color:#aaa5c9;}
.card {background:#1b1d32;border:1px solid #373951;border-radius:16px;padding:20px;}
.entry,entry,combobox button,textview,textview text {background:#22243a;color:#f3eefc;border-color:#494967;}
button {background:#2b2e47;color:#f0eafa;border-radius:8px;border-color:#444663;padding:8px;}
button.suggested-action {background:#d6b66e;color:#151523;border-color:#e6c881;}
notebook, notebook > stack, viewport {background:#121322;color:#eee9fb;}
notebook header {background:#191b2e;}
.choice-bar button {min-height:26px;padding:7px 10px;}
.choice-bar button:checked {background:#d6b66e;color:#151523;border-color:#e6c881;}
.choice-bar button:checked label, button.suggested-action label {color:#151523;}
.choice-bar button:disabled label {color:#a7a4b7;}
notebook tab:checked {background:#30314c;}
treeview {background:#1a1b30;color:#f0ecfc;}
treeview:selected {background:#59456f;}
.error {color:#ffb1b1;}
.ball {background:#d6b66e;color:#171923;font-size:23px;font-weight:700;border-radius:26px;padding:12px;min-width:28px;}
.bonus {background:#a98cdb;color:#171923;}
"""
def label(text="",cls=None):
    v=Gtk.Label(label=text);v.set_xalign(0);v.set_line_wrap(True)
    if cls:v.get_style_context().add_class(cls)
    return v
def box(vertical=True,spacing=12):
    return Gtk.Box(orientation=Gtk.Orientation.VERTICAL if vertical else Gtk.Orientation.HORIZONTAL,spacing=spacing)
def button(text,cb,primary=False):
    v=Gtk.Button(label=text);v.connect("clicked",cb)
    if primary:v.get_style_context().add_class("suggested-action")
    return v
class ChoiceBar(Gtk.Box):
    """Inline single-selection buttons; no GTK popup or native menu grab."""
    __gsignals__ = {"changed": (GObject.SignalFlags.RUN_FIRST, None, ()),
                    "reselected": (GObject.SignalFlags.RUN_FIRST, None, ())}

    def __init__(self, items=(), columns=4, empty="Aucun choix disponible"):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        self.get_style_context().add_class("choice-bar")
        self.items=[]; self.buttons=[]; self.active=-1; self.updating=False
        self.empty=label(empty, "sub")
        self.empty.set_no_show_all(True)
        self.pack_start(self.empty,False,False,0)
        self.flow=Gtk.FlowBox()
        self.flow.set_selection_mode(Gtk.SelectionMode.NONE)
        self.flow.set_activate_on_single_click(False)
        self.flow.set_homogeneous(True)
        self.flow.set_min_children_per_line(1)
        self.flow.set_max_children_per_line(columns)
        self.flow.set_row_spacing(5);self.flow.set_column_spacing(5)
        self.pack_start(self.flow,False,False,0)
        for item in items:self.append_text(item)
        if self.items:self.set_active(0)
        else:self.empty.show()

    def append_text(self, text):
        index=len(self.items);self.items.append(str(text))
        b=Gtk.ToggleButton()
        b.add(Gtk.Label(label=str(text),wrap=True))
        b.set_tooltip_text(str(text))
        b.connect("clicked",self._clicked,index)
        self.buttons.append(b);self.flow.add(b);self.empty.hide()
        self.flow.show_all()

    def _clicked(self, button, index):
        if not self.updating:
            same=index==self.active
            self.set_active(index)
            if same:self.emit("reselected")

    def set_active(self, index):
        index=index if 0<=index<len(self.items) else -1
        changed=index!=self.active
        self.active=index
        self.updating=True
        try:
            for i,b in enumerate(self.buttons):b.set_active(i==index)
        finally:self.updating=False
        if changed:self.emit("changed")

    def get_active(self):return self.active

    def get_active_text(self):
        return self.items[self.active] if self.active>=0 else None

    def remove_all(self):
        old=self.active
        for child in self.flow.get_children():self.flow.remove(child)
        self.items.clear();self.buttons.clear();self.active=-1;self.empty.show()
        if old!=-1:self.emit("changed")

def combo(items,columns=4):
    return ChoiceBar(items,columns)

def page_scroll(page):
    scroll=Gtk.ScrolledWindow()
    scroll.set_policy(Gtk.PolicyType.NEVER,Gtk.PolicyType.AUTOMATIC)
    scroll.add(page)
    return scroll

class Wheel(Gtk.DrawingArea):
    def __init__(self):
        super().__init__();self.set_size_request(320,320);self.chart=None;self.connect("draw",self.draw)
    def draw(self,_,cr):
        w,h=self.get_allocated_width(),self.get_allocated_height();cx,cy=w/2,h/2;r=min(w,h)*.43
        cr.set_source_rgb(.075,.08,.14);cr.paint()
        def pos(a,rad):
            a=math.radians(a-90);return cx+rad*math.cos(a),cy-rad*math.sin(a)
        for radius in (r,r*.79,r*.55):
            cr.set_source_rgb(.59,.5,.31);cr.arc(cx,cy,radius,0,2*math.pi);cr.set_line_width(1);cr.stroke()
        cr.select_font_face("DejaVu Sans");cr.set_font_size(17)
        for i in range(12):
            a=i*30;cr.set_source_rgb(.47,.42,.3);cr.move_to(*pos(a,r));cr.line_to(*pos(a,r*.79));cr.stroke()
            x,y=pos(a+15,r*.89);cr.set_source_rgb(.94,.83,.57);cr.move_to(x-8,y+5);cr.show_text(o.GLYPHS[i])
        if self.chart:
            c=self.chart
            for i,(name,angle) in enumerate(c["positions"].items()):
                col=(.93,.75,.44) if name=="Soleil" else (.65,.64,.94)
                cr.set_source_rgb(*col);x,y=pos(angle,r*.7);cr.arc(x,y,3,0,2*math.pi);cr.fill()
                x2,y2=pos(angle,r*(.5-(i%3)*.10));cr.move_to(x,y);cr.line_to(x2,y2);cr.set_line_width(.6);cr.stroke()
                cr.set_font_size(9);cr.move_to(x2-8,y2);cr.show_text(name[:2])
            if c["asc"] is not None:
                for i,a in enumerate(c["houses"]):
                    cr.set_source_rgba(.75,.55,.88,.36);cr.move_to(*pos(a,r*.79));cr.line_to(*pos(a,r*.55));cr.stroke()
                for n,a in (("ASC",c["asc"]),("MC",c["mc"])):
                    x,y=pos(a,r*.63);cr.set_source_rgb(.94,.71,.86);cr.set_font_size(11);cr.move_to(x-9,y);cr.show_text(n)
        else:
            cr.set_source_rgb(.82,.72,.92);cr.set_font_size(20);cr.move_to(cx-38,cy+6);cr.show_text("✦")
        return False

class App(Gtk.Window):
    def __init__(self, smoke=False):
        super().__init__(title="pigOracle")
        self.set_default_size(1200,820);self.set_icon_name("pigoracle");self.connect("destroy",Gtk.main_quit)
        header=Gtk.HeaderBar(title="pigOracle",subtitle="Le lien entre le vrai et le Caussens");header.set_show_close_button(True);self.set_titlebar(header)
        header.pack_end(button("Exporter PDF",self.export))
        self.sound_button=button("♫ Couper la musique",self.toggle_music);header.pack_end(self.sound_button)
        self.music=Ambience(Path(__file__).resolve().parents[1]/"assets/ambience.ogg",self.sound_error)
        self.connect("destroy",lambda *_:self.music.stop())
        if smoke and self.music.player:
            self.music.player.set_property("audio-sink",self.music.Gst.ElementFactory.make("fakesink"))
        if not self.music.play():self.sound_error(self.music.failure or "Lecture audio indisponible.")
        outer=box(spacing=15);outer.set_border_width(20);self.add(outer)
        hero=box(False,18);hero.get_style_context().add_class("card")
        icon_path=Path(__file__).resolve().parents[1]/"assets/pigoracle.png"
        if icon_path.is_file():
            hero.pack_start(Gtk.Image.new_from_pixbuf(GdkPixbuf.Pixbuf.new_from_file_at_scale(str(icon_path),80,80,True)),False,False,0)
        top=box(spacing=5);top.pack_start(label("Votre ciel, votre chemin","header"),False,False,0);top.pack_start(label("Le lien entre le vrai et le Caussens. Calculs astronomiques, thème de référence et consultations symboliques.","sub"),False,False,0);hero.pack_start(top,True,True,0);outer.pack_start(hero,False,False,0)
        paned=Gtk.Paned(orientation=Gtk.Orientation.HORIZONTAL);outer.pack_start(paned,True,True,0)
        left=box(spacing=11);left.get_style_context().add_class("card");left.set_size_request(300,-1)
        scroll=Gtk.ScrolledWindow();scroll.set_policy(Gtk.PolicyType.NEVER,Gtk.PolicyType.AUTOMATIC);scroll.add(left);paned.pack1(scroll,False,False)
        left.pack_start(label("Votre naissance","header"),False,False,0)
        self.fields={}
        for key,title,hint in (("name","Nom du profil","Facultatif"),("first","Prénom","Facultatif"),("last","Nom de famille","Facultatif"),("day","Date de naissance","JJ/MM/AAAA"),("hour","Heure locale exacte","HH:MM ou vide si inconnue"),("city","Lieu de naissance","Nom de la ville"),("lat","Latitude (nord positif)","Ex. 48.8566"),("lon","Longitude (est positif)","Ex. 2.3522"),("zone","Fuseau historique IANA","Europe/Paris")):
            left.pack_start(label(title),False,False,0);e=Gtk.Entry();e.set_placeholder_text(hint);left.pack_start(e,False,False,0);self.fields[key]=e
        self.fields["zone"].set_text("Europe/Paris")
        left.pack_start(Gtk.LinkButton.new_with_label("https://www.openstreetmap.org","Vérifier le lieu et ses coordonnées"),False,False,0)
        left.pack_start(label("Heure répétée lors du changement d'heure"),False,False,0)
        self.fold=combo(["Automatique (erreur si ambiguë)","Première occurrence","Seconde occurrence"]);left.pack_start(self.fold,False,False,0)
        left.pack_start(button("Calculer mon thème astral",self.compute,True),False,False,0)
        self.status=label("Coordonnées et heure exactes nécessaires pour un ascendant fiable.","sub");left.pack_start(self.status,False,False,0)
        profile_group=box(spacing=6)
        profile_group.pack_start(label("Retrouver un visiteur"),False,False,0);self.profiles=ChoiceBar(columns=2,empty="Aucun profil enregistré");profile_group.pack_start(self.profiles,False,False,0)
        try:self.saved=o.load_profiles()
        except (OSError,ValueError):self.saved={}
        self.active_profile=None
        self.remember_topics=Gtk.CheckButton(label="Mémoriser les sujets consultés");profile_group.pack_start(self.remember_topics,False,False,0)
        self.reload_profiles();actions=box(False,4)
        for text,cb in (("Ouvrir",self.load),("Enregistrer",self.save),("Supprimer",self.delete)):
            actions.pack_start(button(text,cb),True,True,0)
        profile_group.pack_start(actions,False,False,0)
        profile_group.pack_start(button("Nouvelle visite sans profil",self.new_visitor),False,False,0)
        profile_group.pack_start(label("Les profils sont facultatifs et restent sur ce PC.","sub"),False,False,0)
        profile_group.pack_start(Gtk.Separator(),False,False,0)
        left.pack_start(profile_group,False,False,0);left.reorder_child(profile_group,1)
        right=Gtk.Notebook();paned.pack2(right,True,False)
        natal=box(spacing=12);natal.set_border_width(12);natal.get_style_context().add_class("card");self.summary=label("Calculez votre thème pour afficher vos signes et vos angles.","header");natal.pack_start(self.summary,False,False,0)
        center=box(False,12);natal.pack_start(center,True,True,0);self.wheel=Wheel();center.pack_start(self.wheel,True,True,0)
        self.table=Gtk.ListStore(str,str,str)
        view=Gtk.TreeView(model=self.table)
        for i,title in enumerate(("Astre / angle","Position tropicale","Maison / mouvement")):
            r=Gtk.CellRendererText();col=Gtk.TreeViewColumn(title,r,text=i);view.append_column(col)
        sc=Gtk.ScrolledWindow();sc.set_min_content_width(300);sc.add(view);center.pack_start(sc,True,True,0)
        self.details=label("Maisons égales à partir de l'ascendant ; positions géocentriques, zodiaque tropical.","sub");natal.pack_start(self.details,False,False,0);natal.pack_start(button("PDF récapitulatif du thème natal",lambda w:self.export(w,"theme")),False,False,0)
        natal.pack_start(Gtk.LinkButton.new_with_label("https://fr.astro-seek.com/theme-astral-calcul-du-theme-natal-gratuit","Faire établir le thème et son analyse externe en français"),False,False,0)
        right.append_page(natal,Gtk.Label(label="Thème astral"))
        consult=box(spacing=15);consult.set_border_width(18);consult.get_style_context().add_class("card")
        consult.pack_start(label("Votre horoscope","header"),False,False,0)
        consult.pack_start(label("Choisissez une lecture générale ou personnalisée. Les positions célestes sont calculées ; leur interprétation reste symbolique."),False,False,0)
        self.horoscope_mode=combo(["Horoscope par signe","Horoscope personnalisé"],2);consult.pack_start(self.horoscope_mode,False,False,0)
        self.horoscope_hint=label("Sélectionnez votre signe, sans renseigner de profil.","sub");consult.pack_start(self.horoscope_hint,False,False,0)
        self.horoscope_sign=combo(list(o.SIGNS),4);consult.pack_start(self.horoscope_sign,False,False,0)
        self.horoscope_mode.connect("changed",self.horoscope_mode_changed)
        self.when=combo(["Aujourd'hui","Dans 7 jours","Dans 30 jours","Dans 90 jours","Dans 365 jours"],5);consult.pack_start(self.when,False,False,0)
        self.horoscope_submit=button("Afficher mon horoscope",self.transit,True);consult.pack_start(self.horoscope_submit,False,False,0);self.transit_text=self.output(consult);self.horoscope_ready=False;self.horoscope_sign.connect("changed",self.horoscope_sign_changed);self.horoscope_sign.connect("reselected",self.horoscope_sign_changed);self.when.connect("changed",self.clear_horoscope);consult.pack_start(button("PDF récapitulatif de l’horoscope",lambda w:self.export(w,"horoscope")),False,False,0)
        consult_page=page_scroll(consult);right.append_page(consult_page,Gtk.Label(label="Horoscope"));right.reorder_child(consult_page,0);right.set_current_page(0)
        oracle=box(spacing=15);oracle.set_border_width(18);oracle.get_style_context().add_class("card");oracle.pack_start(label("L'Oracle vous écoute","header"),False,False,0)
        self.mode=combo(["Tarot","Nature","Zone 32"],3);oracle.pack_start(self.mode,False,False,0)
        scope=box(True,8);self.domain=combo(list(o.QUICK_TOPICS),4);scope.pack_start(self.domain,False,False,0)
        self.quick=ChoiceBar(columns=3);scope.pack_start(self.quick,False,False,0);oracle.pack_start(scope,False,False,0)
        self.domain.connect("changed",self.quick_topics);self.quick.connect("changed",self.choose_topic)
        self.topic=Gtk.Entry();self.topic.set_placeholder_text("Votre question ou le sujet qui vous préoccupe");oracle.pack_start(self.topic,False,False,0);self.oracle_submit=button("Consulter l'Oracle",self.ask,True);oracle.pack_start(self.oracle_submit,False,False,0);self.question=label("Commencez par préciser le sujet de votre consultation.")
        oracle.pack_start(self.question,False,False,0)
        self.reply=Gtk.Entry();self.reply.set_placeholder_text("Votre réponse");self.reply.set_sensitive(False);oracle.pack_start(self.reply,False,False,0)
        responses=box(False,8)
        self.next=button("Répondre et continuer",self.follow,True);self.next.set_sensitive(False);responses.pack_start(self.next,True,True,0)
        self.skip=button("Passer cette question",self.skip_question);self.skip.set_sensitive(False);responses.pack_start(self.skip,False,False,0);oracle.pack_start(responses,False,False,0)
        self.answer=self.output(oracle)
        oracle.pack_start(button("PDF récapitulatif de la consultation",lambda w:self.export(w,"voyance")),False,False,0)
        self.answers=[];self.session_topic="";self.session_mode="";self.reading_ready=False
        self.quick_topics(None)
        self.previous=ChoiceBar(columns=2);self.previous.append_text("Aucun sujet mémorisé");self.previous.set_active(0);self.previous.connect("changed",self.resume_topic);oracle.pack_start(self.previous,False,False,0)
        oracle.pack_start(label("Tirages aléatoires et lectures symboliques. Les signaux de la Zone 32 relèvent de l'imaginaire, pas de mesures scientifiques.","sub"),False,False,0)
        right.append_page(page_scroll(oracle),Gtk.Label(label="Voyance"))
        self.tabs=right
        chance=box(spacing=15);chance.set_border_width(18);chance.get_style_context().add_class("card")
        chance.pack_start(label("Jeux et nombres","header"),False,False,0)
        chance.pack_start(label("Des grilles aléatoires au format des principaux jeux FDJ."),False,False,0)
        self.game=combo(list(games.GAMES));chance.pack_start(self.game,False,False,0)
        self.keno=Gtk.SpinButton.new_with_range(4,10,1);self.keno.set_value(6)
        krow=box(False,8);krow.pack_start(label("Nombre de numéros Keno"),False,False,0);krow.pack_start(self.keno,False,False,0);chance.pack_start(krow,False,False,0);krow.set_sensitive(False)
        self.game.connect("changed",lambda w:krow.set_sensitive(w.get_active_text()=="Keno"))
        chance.pack_start(button("Générer une grille aléatoire",self.draw_game,True),False,False,0)
        self.game_numbers=Gtk.FlowBox();self.game_numbers.set_selection_mode(Gtk.SelectionMode.NONE);self.game_numbers.set_max_children_per_line(10);self.game_numbers.set_min_children_per_line(1);self.game_numbers.set_row_spacing(8);self.game_numbers.set_column_spacing(8)
        chance.pack_start(self.game_numbers,False,False,0)
        self.game_result=label("");chance.pack_start(self.game_result,False,False,0)
        self.game_summary=""
        chance.pack_start(button("PDF de la grille",lambda w:self.export(w,"jeux")),False,False,0)
        chance.pack_start(Gtk.LinkButton.new_with_label("https://www.fdj.fr/","Consulter le site officiel FDJ (règles et résultats)"),False,False,0)
        chance.pack_start(label(games.NOTICE,"sub"),False,False,0)
        right.append_page(page_scroll(chance),Gtk.Label(label="Jeux et nombres"))
        institutions=box(spacing=16);institutions.set_border_width(20);institutions.get_style_context().add_class("card")
        institutions.pack_start(label("Les institutions de pigOracle","header"),False,False,0)
        institutions.pack_start(label("Le lien entre le vrai et le Caussens."),False,False,0)
        institutions.pack_start(label("Galaxie FDJ 37-789 — relais intergalactique de la Zone 32 (univers caussensois). Distribution réelle : dépôt GitHub pigOSx.", "sub"),False,False,0)
        logos=box(False,14);institutions.pack_start(logos,False,False,0)
        assets=Path(__file__).resolve().parents[1]/"assets"
        for filename,name,role in (
            ("centre.png","Centre de Recherche Nucléaire et Porcin","Référentiel et démarche de vérification"),
            ("zone32.png","Comité Extra Terrestre de la Zone 32","Exploration des mystères caussensois"),
            ("jlv.png","JLV — Je L’ai V !","Oracle et observations symboliques"),
        ):
            tile=box(spacing=8);tile.set_hexpand(True)
            if (assets/filename).is_file():
                img=Gtk.Image.new_from_pixbuf(GdkPixbuf.Pixbuf.new_from_file_at_scale(str(assets/filename),145,145,True));tile.pack_start(img,False,False,0)
            tile.pack_start(label(name),False,False,0);tile.pack_start(label(role,"sub"),False,False,0);logos.pack_start(tile,True,True,0)
        institutions.pack_start(Gtk.Separator(),False,False,0)
        institutions.pack_start(label("Calculs : Astronomy Engine (Don Cross, licence MIT), fuseaux horaires IANA, géométrie de l'horizon. Maisons égales. Les sceaux sont les identités présipautaires de l'application et ne constituent pas une certification scientifique indépendante. Les oracles sont des lectures symboliques."),False,False,0)
        right.append_page(institutions,Gtk.Label(label="Institutions"))
        external=box(spacing=15);external.set_border_width(18);external.get_style_context().add_class("card")
        external.pack_start(label("Thème astral externe","header"),False,False,0)
        external.pack_start(label("Consultez librement un calculateur externe. Saisissez vous-même les informations de naissance, puis imprimez la page en PDF avec le navigateur. Aucune donnée n'est envoyée automatiquement."),False,False,0)
        external.pack_start(label("Référence principale : Astrodienst, créateur de Swiss Ephemeris. Certaines analyses gratuites nécessitent un compte ; les rapports complets peuvent être payants.","sub"),False,False,0)
        external.pack_start(Gtk.LinkButton.new_with_label("https://www.astro.com/free/free_chart_f.htm?lang=f","Astrodienst — thème et calculs de référence"),False,False,0)
        external.pack_start(Gtk.LinkButton.new_with_label("https://www.astro.com/cgi/aclch.cgi?btyp=ack&lang=f","Astrodienst — analyse AstroClick Portrait"),False,False,0)
        external.pack_start(Gtk.LinkButton.new_with_label("https://fr.astro-seek.com/theme-astral-calcul-du-theme-natal-gratuit","Astro-Seek — calculateur gratuit"),False,False,0)
        external.pack_start(label("Les fichiers gratuits imprimés via le navigateur peuvent différer des offres PDF premium. L'import n'atteste pas d'une certification indépendante.","sub"),False,False,0)
        self.provider=combo(list(docs.SOURCES));external.pack_start(self.provider,False,False,0)
        external.pack_start(button("Importer le PDF du thème externe",self.import_external,True),False,False,0)
        self.external_docs=Gtk.ListStore(str,str,str)
        view=Gtk.TreeView(model=self.external_docs)
        for i,name in ((1,"Document"),(2,"Source")):
            view.append_column(Gtk.TreeViewColumn(name,Gtk.CellRendererText(),text=i))
        self.external_view=view;sc=Gtk.ScrolledWindow();sc.add(view);external.pack_start(sc,True,True,0)
        actions=box(False,8);actions.pack_start(button("Ouvrir le PDF",self.open_external),False,False,0);actions.pack_start(button("Supprimer",self.delete_external),False,False,0);external.pack_start(actions,False,False,0)
        self.external_status=label("Documents conservés localement.","sub");external.pack_start(self.external_status,False,False,0)
        self.reload_external();right.append_page(external,Gtk.Label(label="Thèmes externes"))
        self.chart=None
        self.snapshot=None
        for e in self.fields.values():e.connect("changed",self.invalidate)
        self.fold.connect("changed",self.invalidate)
    def sound_error(self,message):
        self.sound_button.set_label("♫ Son indisponible");self.sound_button.set_tooltip_text(message);self.sound_button.set_sensitive(False)
    def toggle_music(self,_):
        if self.music.active:
            self.music.stop();self.sound_button.set_label("♫ Activer la musique")
        elif self.music.play():self.sound_button.set_label("♫ Couper la musique")
        else:self.sound_error(self.music.failure or "Lecture audio indisponible.")
    def draw_game(self,_):
        game=self.game.get_active_text();numbers,bonus,name=games.generate(game,self.keno.get_value_as_int())
        for child in self.game_numbers.get_children():self.game_numbers.remove(child)
        for group,cls in ((numbers,"ball"),(bonus,"bonus")):
            for n in group:
                item=Gtk.Label(label=str(n));item.get_style_context().add_class("ball")
                if cls=="bonus":item.get_style_context().add_class("bonus")
                self.game_numbers.add(item)
        self.game_numbers.show_all()
        self.game_result.set_text(game+" • "+(name+" : "+", ".join(map(str,bonus)) if bonus else "numéros"))
        self.game_summary=games.summary(game,numbers,bonus,name)
    def invalidate(self,*_):
        if self.active_profile and any(self.values().get(k)!=self.saved.get(self.active_profile,{}).get(k) for k in ("day","first","last")):self.active_profile=None;self.recent_topics()
        if self.chart:
            self.chart=None;self.snapshot=None;self.wheel.chart=None;self.wheel.queue_draw();self.table.clear();self.summary.set_text("Données modifiées — recalculez le thème.");self.details.set_text("")
            self.transit_text.set_text("");self.horoscope_ready=False;self.answers=[];self.answer.set_text("");self.reading_ready=False;self.reply.set_sensitive(False);self.next.set_sensitive(False);self.skip.set_sensitive(False)
    def output(self,parent):
        v=Gtk.TextView();v.set_editable(False);v.set_wrap_mode(Gtk.WrapMode.WORD_CHAR);v.set_left_margin(12);v.set_right_margin(12);v.set_top_margin(12)
        sc=Gtk.ScrolledWindow();sc.set_min_content_height(190);sc.add(v);parent.pack_start(sc,True,True,0);return v.get_buffer()
    def values(self):return {k:v.get_text().strip() for k,v in self.fields.items()}
    def compute(self,_):
        p=self.values();f=self.fold.get_active()
        try:
            self.chart=o.chart(p["day"],p["hour"],p["zone"],p["lat"],p["lon"],f-1 if f else None);c=self.chart;self.snapshot=dict(p);self.transit_text.set_text("");self.horoscope_ready=False;self.answers=[];self.answer.set_text("");self.reading_ready=False;self.reply.set_sensitive(False);self.next.set_sensitive(False);self.skip.set_sensitive(False)
            self.status.set_text("Calcul réalisé • "+("heure inconnue : positions au midi local" if c["approx"] else "heure UTC : "+c["utc"]));self.table.clear()
            for a,x in c["positions"].items():
                h="" if c["asc"] is None else f"M{int(o.norm(x-c['asc'])//30)+1}"
                if c["retro"].get(a):h+=" · R"
                self.table.append([a,o.label(x),h])
            for a,x in (("Ascendant",c["asc"]),("Milieu du ciel",c["mc"])):
                self.table.append([a,o.label(x) if x is not None else "Indéterminé",""])
            for a,x in c["points"].items():self.table.append([a,o.label(x),"Convention" if a=="Part de Fortune" else ""])
            self.summary.set_text("Soleil "+o.SIGNS[o.sign(c["positions"]["Soleil"])]+"  •  Lune "+o.SIGNS[o.sign(c["positions"]["Lune"])]+("  •  Asc. "+o.SIGNS[o.sign(c["asc"])] if c["asc"] is not None else "  •  Asc. inconnu"))
            a="\n".join(f"{n} {kind.lower()} {b} (orbe {err:.1f}°)" for err,n,kind,b in c["aspects"][:6]);self.details.set_text(("Positions indicatives à midi, ascendant et aspects non déterminés." if c["approx"] else "Maisons égales • rétrogradation R • "+c["phase"]+" • "+o.ELEMENTS[o.sign(c["positions"]["Soleil"])]+" • "+o.MODALITIES[o.sign(c["positions"]["Soleil"])]+" • décan "+str(int(c["positions"]["Soleil"]%30//10)+1)+"\n"+a))
            self.wheel.chart=c;self.wheel.queue_draw()
        except (ValueError,TypeError,OverflowError) as err:
            self.chart=None;self.table.clear();self.wheel.chart=None;self.wheel.queue_draw();self.summary.set_text("Calcul non disponible");self.details.set_text("");self.status.set_text(str(err))
    def clear_horoscope(self,*_):
        self.horoscope_ready=False
        self.transit_text.set_text("")

    def horoscope_mode_changed(self,mode):
        self.horoscope_hint.set_text("Sélectionnez votre signe, sans renseigner de profil." if mode.get_active()==0 else "Calculez votre thème natal pour cette lecture ; choisissez un signe pour revenir au mode général.")
        self.clear_horoscope()

    def horoscope_sign_changed(self,*_):
        self.horoscope_mode.set_active(0)
        self.clear_horoscope()

    def transit(self,_):
        dt=datetime.now(timezone.utc)+timedelta(days=(0,7,30,90,365)[self.when.get_active()])
        if self.horoscope_mode.get_active()==0:
            self.transit_text.set_text(o.horoscope_general(self.horoscope_sign.get_active(),dt));self.horoscope_ready=True;return
        self.horoscope_ready=False
        if not self.chart:self.transit_text.set_text("Calculez d'abord votre thème astral.");return
        if self.chart["approx"]:self.transit_text.set_text("Heure de naissance inconnue : saisissez l'heure exacte pour une comparaison précise.");return
        sky,rows=o.transits(self.chart,dt)
        text=dt.astimezone().strftime("%d/%m/%Y %H:%M")+"\n\nPositions calculées :\n"+"\n".join(k+" : "+o.label(v) for k,v in sky.items())+"\n\nTransits vers votre thème (orbes) :\n"+"\n".join(f"{a} {kind.lower()} {b} natal — {err:.2f}°" for err,a,kind,b in rows[:12])
        self.horoscope_ready=True
        self.transit_text.set_text(text+"\n\nInterprétation symbolique : observez ce que ces configurations vous invitent à explorer ; elles ne garantissent aucun événement.")
    def quick_topics(self,_):
        self.quick.remove_all();self.quick.append_text("Choisir un sujet…")
        for topic in o.QUICK_TOPICS.get(self.domain.get_active_text(),()):self.quick.append_text(topic)
        self.quick.set_active(0)
    def choose_topic(self,w):
        if w.get_active()>0:self.topic.set_text(w.get_active_text())
    def resume_topic(self,w):
        if w.get_active()>0:self.topic.set_text(w.get_active_text())
    def recent_topics(self):
        self.previous.remove_all();self.previous.append_text("Reprendre un sujet précédent…")
        for topic in self.saved.get(self.active_profile,{}).get("recent_topics",[]):self.previous.append_text(topic)
        self.previous.set_active(0)
    def remember(self):
        if not self.active_profile or not self.remember_topics.get_active():return
        try:
            updated=dict(self.saved);profile=dict(updated[self.active_profile])
            recent=[self.session_topic]+[x for x in profile.get("recent_topics",[]) if x!=self.session_topic]
            profile["recent_topics"]=recent[:8];profile["remember_topics"]=True;updated[self.active_profile]=profile
            o.save_profiles(updated);self.saved=updated;self.recent_topics()
        except (ValueError,OSError) as e:self.status.set_text("Sujet non enregistré : "+str(e))
    def ask(self,_):
        topic=self.topic.get_text().strip()
        if not topic:self.answer.set_text("Précisez votre question pour commencer.");return
        self.session_topic=topic;self.session_mode=self.mode.get_active_text();self.answers=[];self.reading_ready=False
        self.question.set_text(o.next_question(topic,self.answers));self.reply.set_text("");self.reply.set_sensitive(True);self.next.set_sensitive(True);self.skip.set_sensitive(True);self.reply.grab_focus()
        self.answer.set_text("Prenons un instant pour comprendre votre situation. Vos réponses ne sont pas enregistrées.")
    def skip_question(self,_):self.advance("Non précisé")
    def follow(self,_):
        response=self.reply.get_text().strip()
        if not response:self.question.set_text("Vous pouvez passer cette question si vous le souhaitez.");return
        self.advance(response)
    def advance(self,response):
        self.answers.append(response);self.reply.set_text("")
        question=o.next_question(self.session_topic,self.answers)
        if question:self.question.set_text(question);self.reply.grab_focus()
        else:
            self.answer.set_text(o.interpret(self.session_mode,self.session_topic,self.answers,self.chart))
            self.question.set_text("Votre lecture est prête.");self.reading_ready=True;self.reply.set_sensitive(False);self.next.set_sensitive(False);self.skip.set_sensitive(False);self.remember()
    def reload_external(self):
        self.external_docs.clear()
        try:
            for k,v in docs.records().items():self.external_docs.append([k,v["name"],v["provider"]])
        except (OSError,ValueError) as e:
            if hasattr(self,"external_status"):self.external_status.set_text(str(e))
    def import_external(self,_):
        chooser=Gtk.FileChooserDialog(title="Importer un thème astral PDF",transient_for=self,action=Gtk.FileChooserAction.OPEN)
        chooser.add_buttons("Annuler",Gtk.ResponseType.CANCEL,"Importer",Gtk.ResponseType.OK)
        f=Gtk.FileFilter();f.set_name("Documents PDF");f.add_pattern("*.pdf");f.add_pattern("*.PDF");chooser.add_filter(f)
        if chooser.run()==Gtk.ResponseType.OK:
            try:docs.add_pdf(chooser.get_filename(),self.provider.get_active_text());self.reload_external();self.external_status.set_text("PDF importé avec sa provenance déclarée.")
            except (OSError,ValueError) as e:self.external_status.set_text(str(e))
        chooser.destroy()
    def selected_external(self):
        model,it=self.external_view.get_selection().get_selected()
        return model[it][0] if it is not None else None
    def open_external(self,_):
        k=self.selected_external()
        if k:
            try:subprocess.Popen(["xdg-open",str(docs.get_pdf(k))],start_new_session=True)
            except (OSError,ValueError) as e:self.external_status.set_text(str(e))
    def delete_external(self,_):
        k=self.selected_external()
        if not k:return
        dlg=Gtk.MessageDialog(transient_for=self,modal=True,message_type=Gtk.MessageType.QUESTION,buttons=Gtk.ButtonsType.OK_CANCEL,text="Retirer ce PDF des documents locaux ?");r=dlg.run();dlg.destroy()
        if r==Gtk.ResponseType.OK:
            try:docs.delete_pdf(k);self.reload_external()
            except (OSError,ValueError) as e:self.external_status.set_text(str(e))
    def export(self,_,kind=None):
        def contents(buf):return buf.get_text(buf.get_start_iter(),buf.get_end_iter(),True)
        if kind is None and self.tabs.get_current_page()==3:kind="jeux"
        game_text=""
        if kind=="jeux":
            if not self.game_summary:self.game_result.set_text("Générez d’abord une grille.");return
            game_text=self.game_summary
        reading=contents(self.answer) if self.reading_ready else ""
        transits=contents(self.transit_text) if self.horoscope_ready else ""
        chart=self.chart
        profile=self.snapshot or self.values()
        if kind=="theme":reading="";transits=""
        if kind=="horoscope":
            reading=""
            if not transits:self.status.set_text("Générez d'abord l'horoscope.");return
            if self.horoscope_mode.get_active()==0:chart=None;profile={}
        if kind=="voyance":
            transits=""
            if not reading:self.status.set_text("Terminez d'abord la consultation.");return
        if kind=="jeux":chart=None;profile={};reading="";transits=""
        if not chart and not reading and not transits and not game_text:self.status.set_text("Effectuez d'abord un calcul ou une consultation.");return
        dialog=Gtk.FileChooserDialog(title="Enregistrer le compte rendu officiel",transient_for=self,action=Gtk.FileChooserAction.SAVE)
        dialog.add_buttons("Annuler",Gtk.ResponseType.CANCEL,"Enregistrer",Gtk.ResponseType.OK)
        dialog.set_do_overwrite_confirmation(True);dialog.set_current_name("pigOracle-grille.pdf" if kind=="jeux" else "pigOracle-consultation.pdf")
        if dialog.run()==Gtk.ResponseType.OK:
            filename=dialog.get_filename()
            try:
                if not filename.lower().endswith(".pdf"):raise ValueError("Le nom doit se terminer par .pdf.")
                ref=create_pdf(filename,profile,chart,reading,transits,games=game_text)
                self.status.set_text("PDF généré : "+ref)
            except (OSError,ValueError) as e:self.status.set_text("Export impossible : "+str(e))
        dialog.destroy()
    def new_visitor(self,_):
        self.active_profile=None;self.remember_topics.set_active(False)
        self.horoscope_mode.set_active(0)
        for k,v in self.fields.items():v.set_text("Europe/Paris" if k=="zone" else "")
        self.fold.set_active(0);self.chart=None;self.snapshot=None;self.wheel.chart=None;self.wheel.queue_draw();self.table.clear();self.summary.set_text("Nouvelle visite");self.details.set_text("")
        self.transit_text.set_text("");self.horoscope_ready=False;self.answers=[];self.reading_ready=False;self.answer.set_text("");self.reply.set_sensitive(False);self.next.set_sensitive(False);self.skip.set_sensitive(False);self.topic.set_text("");self.recent_topics();self.status.set_text("Consultation sans profil ouvert.")
    def reload_profiles(self):
        self.profiles.remove_all()
        for k in sorted(self.saved):self.profiles.append_text(k)
        if self.saved:self.profiles.set_active(0)
    def load(self,_):
        n=self.profiles.get_active_text()
        if n:
            val=self.saved[n];self.active_profile=None
            self.remember_topics.set_active(bool(val.get("remember_topics",False)))
            for k,v in self.fields.items():v.set_text(val.get(k,""))
            self.fold.set_active(val.get("fold",0));self.active_profile=n;self.status.set_text("Profil chargé ; recalculer le thème.")
            self.chart=None;self.table.clear();self.wheel.chart=None;self.wheel.queue_draw();self.summary.set_text("Profil chargé");self.details.set_text("");self.compute(None);self.recent_topics()
    def save(self,_):
        p=self.values();n=p["name"] or (p["first"]+" "+p["last"]).strip()
        if not n:self.status.set_text("Choisissez un nom de profil ou indiquez prénom et nom.");return
        p["name"]=n;p["fold"]=self.fold.get_active()
        p["remember_topics"]=self.remember_topics.get_active()
        p["recent_topics"]=self.saved.get(n,{}).get("recent_topics",[]) if p["remember_topics"] else []
        try:
            updated=dict(self.saved);updated[n]=p;o.save_profiles(updated);self.saved=updated;self.active_profile=n;self.reload_profiles();self.recent_topics();self.status.set_text("Profil enregistré localement.")
        except (ValueError,OSError) as e:self.status.set_text(str(e))
    def delete(self,_):
        n=self.profiles.get_active_text()
        if not n:return
        d=Gtk.MessageDialog(transient_for=self,modal=True,message_type=Gtk.MessageType.QUESTION,buttons=Gtk.ButtonsType.OK_CANCEL,text="Supprimer le profil « "+n+" » ?");r=d.run();d.destroy()
        if r==Gtk.ResponseType.OK:
            try:updated=dict(self.saved);del updated[n];o.save_profiles(updated);self.saved=updated;self.active_profile=None;self.reload_profiles();self.recent_topics();self.status.set_text("Profil supprimé.")
            except (ValueError,OSError) as e:self.status.set_text(str(e))

def main():
    if os.getuid()==0:raise SystemExit("Exécuter en session utilisateur.")
    provider=Gtk.CssProvider();provider.load_from_data(CSS);Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(),provider,Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
    win=App();win.show_all();Gtk.main()
if __name__=="__main__":main()
