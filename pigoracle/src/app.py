#!/usr/bin/env python3
"""pigOracle — a local astronomy and symbolic reading companion."""
from datetime import datetime, timezone, timedelta, date
from zoneinfo import ZoneInfo
import math
import os
import subprocess
import threading
import locations
import insights
import chinese
import biorhythm
import report_archive
import membership
import ephemeris
import daily_door
import pdf_open
from pathlib import Path
import gi
gi.require_version("Gtk","3.0")
from gi.repository import Gtk, Gdk, GdkPixbuf, Pango, GObject, GLib
import oracle as o
import horoscope
from report import create_pdf
import documents as docs
import games
from ambience import Ambience
CSS=b"""
window {background:#090f24;color:#f4f0e9;font-size:15px;}
label {color:#eee9fb;}
headerbar {background:#111b34;color:#f5dc9b;border-bottom:1px solid #334668;}
.header {font-size:29px;font-weight:700;color:#f8df9f;}
.sub {color:#aaa5c9;}
.card {background:#141e38;border:1px solid #344565;border-radius:16px;padding:18px;}
.daily {background-image:linear-gradient(125deg,#162541,#202946,#312b47);border:1px solid #af945a;border-radius:16px;padding:15px;}
.daily-date {font-size:16px;color:#d9c18a;font-weight:600;}
.hero {background-image:linear-gradient(125deg,#101934,#292044,#0b142d);background-size:cover;background-position:center;border:1px solid #9a8050;border-radius:20px;padding:26px;}
.hero-title {font-family:serif;font-size:39px;font-weight:700;color:#ffe5ad;}
.kicker {font-size:13px;font-weight:700;color:#d9b675;}
.tile-title {font-size:23px;font-weight:700;color:#f7d99a;}
.tile {background-image:linear-gradient(145deg,#1d2b4a,#151d37);border:1px solid #354970;border-radius:15px;padding:16px;}
.tile:hover {background-image:linear-gradient(145deg,#2b4165,#30294d);border-color:#e4c487;}
.tile-symbol {font-size:33px;color:#d7b777;}
entry {min-height:39px;padding:6px 12px;border-radius:9px;}
button {min-height:34px;}
button.link {color:#ebc67a;}
button.link label {color:#ebc67a;}
notebook tab label {font-size:14px;}
notebook tab:checked label {color:#f7da94;}
textview text {font-size:16px;}
.status {color:#dccdf1;padding:7px;}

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
.brand-panel {background:#fffaf0;border:1px solid #d5aa45;border-radius:12px;padding:8px;}
.ball {background:#d6b66e;color:#171923;font-size:23px;font-weight:700;border-radius:26px;padding:12px;min-width:28px;}
.bonus {background:#a98cdb;color:#171923;}
"""
def label(text="",cls=None):
    v=Gtk.Label(label=text);v.set_xalign(0);v.set_line_wrap(True)
    if cls:v.get_style_context().add_class(cls)
    return v
def brand(size=80, shield=False):
    path=Path(__file__).resolve().parents[1]/"assets"/("icon.png" if shield else "craacnpc.png")
    panel=Gtk.Box();panel.get_style_context().add_class("brand-panel")
    if path.is_file():
        panel.add(Gtk.Image.new_from_pixbuf(GdkPixbuf.Pixbuf.new_from_file_at_scale(str(path),size,size,True)))
    else:panel.add(label(membership.ACRONYM,"kicker"))
    panel.set_halign(Gtk.Align.CENTER);panel.set_valign(Gtk.Align.CENTER)
    return panel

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

class BioPlot(Gtk.DrawingArea):
    def __init__(self):
        super().__init__();self.set_size_request(440,240);self.samples=[];self.connect("draw",self.draw)
    def draw(self,_,cr):
        w,h=self.get_allocated_width(),self.get_allocated_height();cr.set_source_rgb(.10,.08,.18);cr.paint()
        left,right,top,bottom=48,w-24,28,h-42
        cr.set_source_rgb(.55,.48,.66);cr.set_line_width(1)
        for val in (-100,0,100):
            y=top+(100-val)*(bottom-top)/200;cr.move_to(left,y);cr.line_to(right,y);cr.stroke()
            cr.set_font_size(11);cr.move_to(6,y+4);cr.show_text(str(val)+"%")
        if not self.samples:return False
        colors=((.39,.86,.75),(.98,.65,.79),(.97,.80,.41))
        for (name,_),col in zip(biorhythm.CYCLES,colors):
            cr.set_source_rgb(*col);cr.set_line_width(2.5)
            for i,(_,vals) in enumerate(self.samples):
                x=left+(right-left)*i/max(1,len(self.samples)-1);y=top+(100-vals[name])*(bottom-top)/200
                if i:cr.line_to(x,y)
                else:cr.move_to(x,y)
            cr.stroke()
        cr.set_font_size(12)
        for i,((name,_),col) in enumerate(zip(biorhythm.CYCLES,colors)):
            cr.set_source_rgb(*col);cr.move_to(left+i*(right-left)/3,bottom+23);cr.show_text(name)
        return False

class App(Gtk.Window):
    def __init__(self, smoke=False):
        super().__init__(title="pigOracle")
        self.set_default_size(1200,820);self.set_icon_name("pigoracle");self.connect("destroy",Gtk.main_quit)
        header=Gtk.HeaderBar(title="pigOracle",subtitle="Le lien entre le vrai et le Caussens");header.set_show_close_button(True);self.set_titlebar(header)
        header.pack_start(brand(31,True))
        header.pack_start(button("⌂  Accueil",lambda _:self.go_home()))
        header.pack_start(button("Mon espace",lambda _:self.show_profile()))
        header.pack_end(button("Lire le PDF",self.export))
        header.pack_end(button("Carte de membre",self.issue_card))
        header.pack_end(button("Bilan complet",lambda w:self.export(w,"bilan")))
        self.sound_button=button("♫ Activer l’ambiance",self.toggle_music);header.pack_end(self.sound_button)
        self.music=Ambience(Path(__file__).resolve().parents[1]/"assets/ambience.ogg",self.sound_error)
        self.connect("destroy",lambda *_:self.music.stop())
        if smoke and self.music.player:
            self.music.player.set_property("audio-sink",self.music.Gst.ElementFactory.make("fakesink"))
        if not self.music.play():self.sound_error(self.music.failure or "Lecture audio indisponible.")
        else:self.sound_button.set_label("♫ Couper la musique")
        outer=box(spacing=10);outer.set_border_width(18);self.add(outer)
        self.portal=Gtk.Stack()
        self.portal.set_hhomogeneous(False);self.portal.set_vhomogeneous(False)
        self.portal.set_transition_type(Gtk.StackTransitionType.CROSSFADE);self.portal.set_transition_duration(230)
        outer.pack_start(self.portal,True,True,0)
        self.status=label("","status");outer.pack_start(self.status,False,False,0)
        self.fields={}
        for key in ("name","first","last","day","hour","city","lat","lon","zone"):
            self.fields[key]=Gtk.Entry()
        self.fields["zone"].set_text("Europe/Paris")
        self.profiles=ChoiceBar(columns=3,empty="Aucun profil enregistré")
        try:self.saved=o.load_profiles()
        except (OSError,ValueError):self.saved={}
        self.active_profile=None;self.last_report=None
        self.remember_topics=Gtk.CheckButton(label="Mémoriser les sujets consultés")
        self.save_profile_check=Gtk.CheckButton(label="Conserver ce profil sur cet ordinateur")
        self.fold=combo(["Automatique","Première occurrence","Seconde occurrence"],3)
        self.city_generation=0;self.place_rows=[];self.city_loading=False
        self.profile_ui()
        self.reload_profiles()
        right=Gtk.Notebook();right.set_scrollable(True);self.portal.add_named(right,"consultations")
        natal=box(spacing=12);natal.set_border_width(12);natal.get_style_context().add_class("card");self.summary=label("Calculez votre thème pour afficher vos signes et vos angles.","header");natal.pack_start(self.summary,False,False,0);natal.pack_start(button("Renseigner ou modifier ma naissance",lambda _:self.show_profile(),True),False,False,0)
        center=box(False,12);natal.pack_start(center,True,True,0);self.wheel=Wheel();center.pack_start(self.wheel,True,True,0)
        self.table=Gtk.ListStore(str,str,str)
        view=Gtk.TreeView(model=self.table)
        for i,title in enumerate(("Astre / angle","Position tropicale","Maison / mouvement")):
            r=Gtk.CellRendererText();col=Gtk.TreeViewColumn(title,r,text=i);view.append_column(col)
        sc=Gtk.ScrolledWindow();sc.set_min_content_width(300);sc.add(view);center.pack_start(sc,True,True,0)
        self.details=label("Maisons égales à partir de l'ascendant ; positions géocentriques, zodiaque tropical.","sub");natal.pack_start(self.details,False,False,0);natal.pack_start(button("PDF récapitulatif du thème natal",lambda w:self.export(w,"theme")),False,False,0)
        natal.pack_start(self.web_link("Comparer mon thème sur Astro-Seek","https://fr.astro-seek.com/theme-astral-calcul-du-theme-natal-gratuit"),False,False,0)
        self.natal_insights=label("","sub");natal.pack_start(self.natal_insights,False,False,0)
        right.append_page(page_scroll(natal),Gtk.Label(label="Thème astral"))
        consult=box(spacing=15);consult.set_border_width(18);consult.get_style_context().add_class("card")
        consult.pack_start(label("Votre horoscope","header"),False,False,0)
        consult.pack_start(label("Choisissez une lecture générale ou personnalisée. Les positions célestes sont calculées ; leur interprétation reste symbolique."),False,False,0)
        consult.pack_start(button("Créer mon thème personnalisé",lambda _:self.show_profile()),False,False,0)
        self.horoscope_mode=combo(["Horoscope par signe","Horoscope personnalisé"],2);consult.pack_start(self.horoscope_mode,False,False,0)
        self.horoscope_hint=label("Sélectionnez votre signe, sans renseigner de profil.","sub");consult.pack_start(self.horoscope_hint,False,False,0)
        self.horoscope_sign=combo(list(o.SIGNS),4);consult.pack_start(self.horoscope_sign,False,False,0)
        self.horoscope_mode.connect("changed",self.horoscope_mode_changed)
        self.when=combo(["Aujourd’hui","Semaine","Mois","Trimestre","Année"],5);consult.pack_start(self.when,False,False,0)
        self.horoscope_submit=button("Afficher mon horoscope",self.transit,True);consult.pack_start(self.horoscope_submit,False,False,0);self.transit_text=self.output(consult, min_height=360);self.horoscope_ready=False;self.horoscope_sign.connect("changed",self.horoscope_sign_changed);self.horoscope_sign.connect("reselected",self.horoscope_sign_changed);self.when.connect("changed",self.clear_horoscope);consult.pack_start(button("PDF récapitulatif de l’horoscope",lambda w:self.export(w,"horoscope")),False,False,0)
        consult_page=page_scroll(consult);right.append_page(consult_page,Gtk.Label(label="Horoscope"));right.reorder_child(consult_page,0);right.set_current_page(0)
        oracle=box(spacing=15);oracle.set_border_width(18);oracle.get_style_context().add_class("card");oracle.pack_start(label("L'Oracle vous écoute","header"),False,False,0)
        self.mode=combo(["Tarot","Nature","Zone 32"],3);oracle.pack_start(self.mode,False,False,0)
        scope=box(True,8);self.domain=combo(list(o.QUICK_TOPICS),4);scope.pack_start(self.domain,False,False,0)
        self.quick=ChoiceBar(columns=3);scope.pack_start(self.quick,False,False,0);oracle.pack_start(scope,False,False,0)
        self.domain.connect("changed",self.quick_topics);self.quick.connect("changed",self.choose_topic)
        self.topic=Gtk.Entry();self.topic.set_placeholder_text("Votre question ou le sujet qui vous préoccupe");oracle.pack_start(self.topic,False,False,0);self.oracle_submit=button("Consultation guidée",self.ask,True);oracle.pack_start(self.oracle_submit,False,False,0);self.instant_button=button("✧  Tirage immédiat de trois cartes",self.instant_reading);oracle.pack_start(self.instant_button,False,False,0);self.question=label("Posez votre question, ou laissez les cartes vous inspirer.")
        oracle.pack_start(self.question,False,False,0)
        self.reply=Gtk.Entry();self.reply.set_placeholder_text("Votre réponse");self.reply.set_sensitive(False);oracle.pack_start(self.reply,False,False,0)
        responses=box(False,8)
        self.next=button("Répondre et continuer",self.follow,True);self.next.set_sensitive(False);responses.pack_start(self.next,True,True,0)
        self.skip=button("Passer cette question",self.skip_question);self.skip.set_sensitive(False);responses.pack_start(self.skip,False,False,0);oracle.pack_start(responses,False,False,0)
        self.drawn_cards=box(False,8);oracle.pack_start(self.drawn_cards,False,False,0)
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
        self.game.connect("changed",self.clear_game);self.keno.connect("value-changed",self.clear_game)
        chance.pack_start(button("PDF de la grille",lambda w:self.export(w,"jeux")),False,False,0)
        chance.pack_start(self.web_link("Consulter le site officiel FDJ (règles et résultats)","https://www.fdj.fr/"),False,False,0)
        chance.pack_start(label(games.NOTICE,"sub"),False,False,0)
        right.append_page(page_scroll(chance),Gtk.Label(label="Jeux et nombres"))
        institutions=box(spacing=16);institutions.set_border_width(20);institutions.get_style_context().add_class("card")
        institutions.pack_start(label("Les institutions de pigOracle","header"),False,False,0)
        institutions.pack_start(label("Le lien entre le vrai et le Caussens."),False,False,0)
        institutions.pack_start(label("Sous le regard de Dieu et des âmes transverses : une devise de spiritualité, d’harmonie et de hasard."),False,False,0)
        institutions.pack_start(label("Galaxie FDJ 37-789 — relais intergalactique de la Zone 32 (univers caussensois). Distribution réelle : dépôt GitHub pigOSx.", "sub"),False,False,0)
        logos=box(False,14);institutions.pack_start(logos,False,False,0)
        assets=Path(__file__).resolve().parents[1]/"assets"
        for filename,name,role in (
            ("craacnpc.png",membership.CENTRE,"Adhésion volontaire · "+membership.MOTTO),
            ("zone32.png","Comité Extra Terrestre de la Zone 32","Exploration des mystères caussensois"),
            ("jlv.png","JLV — Je L’ai V !","Oracle et observations symboliques"),
        ):
            tile=box(spacing=8);tile.set_hexpand(True)
            if filename=="craacnpc.png":tile.pack_start(brand(145),False,False,0)
            elif (assets/filename).is_file():
                img=Gtk.Image.new_from_pixbuf(GdkPixbuf.Pixbuf.new_from_file_at_scale(str(assets/filename),145,145,True));tile.pack_start(img,False,False,0)
            tile.pack_start(label(name),False,False,0);tile.pack_start(label(role,"sub"),False,False,0);logos.pack_start(tile,True,True,0)
        institutions.pack_start(button("Adhérer ou consulter ma carte de membre",lambda _:self.show_profile(),True),False,False,0)
        institutions.pack_start(Gtk.Separator(),False,False,0)
        institutions.pack_start(label("Calculs : Astronomy Engine (Don Cross, licence MIT), fuseaux horaires IANA, géométrie de l'horizon. Maisons égales. Les sceaux sont les identités présipautaires de l'application et ne constituent pas une certification scientifique indépendante. Les oracles sont des lectures symboliques."),False,False,0)
        right.append_page(institutions,Gtk.Label(label="Institutions"))
        external=box(spacing=15);external.set_border_width(18);external.get_style_context().add_class("card")
        external.pack_start(label("Thème astral externe","header"),False,False,0)
        external.pack_start(label("Consultez librement un calculateur externe. Saisissez vous-même les informations de naissance, puis imprimez la page en PDF avec le navigateur. Aucune donnée n'est envoyée automatiquement."),False,False,0)
        external.pack_start(label("Référence principale : Astrodienst, créateur de Swiss Ephemeris. Certaines analyses gratuites nécessitent un compte ; les rapports complets peuvent être payants.","sub"),False,False,0)
        external.pack_start(self.web_link("Astrodienst — thème et calculs de référence","https://www.astro.com/free/free_chart_f.htm?lang=f"),False,False,0)
        external.pack_start(self.web_link("Astrodienst — analyse AstroClick Portrait","https://www.astro.com/cgi/aclch.cgi?btyp=ack&lang=f"),False,False,0)
        external.pack_start(self.web_link("Astro-Seek — calculateur gratuit","https://fr.astro-seek.com/theme-astral-calcul-du-theme-natal-gratuit"),False,False,0)
        external.pack_start(self.web_link("Astrotheme — thème, portrait et compatibilité","https://www.astrotheme.fr/"),False,False,0)
        external.pack_start(button("Copier mes données de naissance",self.copy_birth),False,False,0)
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
        self.add_insights()
        self.add_zodiac_pages()
        self.history_ui()
        self.home_ui()
        self.portal.show_all()
        self.go_home()
        self.ephemeris_day=None;self.ephemeris_pending=False;self.ephemeris_retry=0;self.ephemeris_smoke=smoke
        self.refresh_ephemeris()
        self.ephemeris_timer=GLib.timeout_add_seconds(60,self.refresh_ephemeris)
        self.connect("destroy",lambda *_:GLib.source_remove(self.ephemeris_timer))
        for e in self.fields.values():e.connect("changed",self.invalidate)
        self.fold.connect("changed",self.invalidate)
        self.fields["city"].connect("changed",self.city_edited)
        self.fields["city"].connect("activate",lambda _:self.lookup_city(False))
        self.fields["day"].connect("changed",lambda *_:self.clear_insights())
        self.fields["first"].connect("changed",lambda *_:self.clear_insights())
    def go_home(self):
        self.portal.set_visible_child_name("home")
        self.update_home()

    def show_profile(self):
        self.portal.set_visible_child_name("profile")

    def navigate(self,index,mode=None):
        self.portal.set_visible_child_name("consultations")
        self.tabs.set_current_page(index)
        if index==6 and self.fields["day"].get_text() and not self.num_date.get_text():self.fill_insights(6)
        if index==7 and self.fields["day"].get_text() and not self.compat_date.get_text():self.fill_insights(7)
        if index==2 and mode is not None:self.mode.set_active(mode)
        if index==8 and self.fields["day"].get_text() and not self.chinese_day.get_text():self.chinese_day.set_text(self.fields["day"].get_text())
        if index==9 and self.fields["day"].get_text() and not self.bio_day.get_text():self.bio_day.set_text(self.fields["day"].get_text())

    def home_ui(self):
        content=box(spacing=16)
        hero=box(False,22);hero.get_style_context().add_class("hero")
        background=Path(__file__).resolve().parents[1]/"assets/cosmic-background.jpg"
        if background.is_file():
            provider=Gtk.CssProvider()
            provider.load_from_data(('.hero {background-image:url("'+background.as_uri()+'");background-size:cover;background-position:center;}').encode())
            hero.get_style_context().add_provider(provider,Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION+1)
            self.hero_background=provider
        words=box(spacing=12)
        words.pack_start(label("✦  LE SANCTUAIRE DES ASTRES · pigOracle","kicker"),False,False,0)
        words.pack_start(label("À la porte de l’infini","hero-title"),False,False,0)
        words.pack_start(label("Explorez les couloirs du temps, de la vie, des âmes, de la connaissance et de l’amour de l’infini.","tile-title"),False,False,0)
        self.home_greeting=label("Choisissez une porte. Explorez votre ciel, vos questions et les mystères du hasard.","sub")
        words.pack_start(self.home_greeting,False,False,0)
        row=box(False,9);row.pack_start(button("✦  Interroger l’Oracle",lambda _:self.navigate(2),True),False,False,0)
        row.pack_start(button("Découvrir mon ciel",lambda _:self.navigate(1) if self.chart else self.show_profile()),False,False,0)
        words.pack_start(row,False,False,0);hero.pack_start(words,True,True,0)
        hero.pack_end(brand(180),False,False,0)
        content.pack_start(hero,False,False,0)
        daily=box(spacing=7);daily.get_style_context().add_class("daily")
        daily.pack_start(label("✦  ÉPHÉMÉRIDE DU JOUR","kicker"),False,False,0)
        self.ephemeris_date=label("","daily-date");daily.pack_start(self.ephemeris_date,False,False,0)
        self.ephemeris_name=label("","tile-title");daily.pack_start(self.ephemeris_name,False,False,0)
        self.ephemeris_notice=label("");daily.pack_start(self.ephemeris_notice,False,False,0)
        row=box(False,8);self.ephemeris_source=label("","sub");row.pack_start(self.ephemeris_source,True,True,0)
        self.ephemeris_button=Gtk.LinkButton.new_with_label(ephemeris.HOME,"Lire l’histoire du saint");row.pack_end(self.ephemeris_button,False,False,0);daily.pack_start(row,False,False,0)
        content.pack_start(daily,False,False,0)
        door=box(spacing=10);door.get_style_context().add_class("tile")
        doorhead=box(False,12);doorhead.pack_start(label("✧  La Porte de l’infini","tile-title"),True,True,0)
        self.door_button=button("Ouvrir la porte du jour",self.open_daily_door,True);doorhead.pack_end(self.door_button,False,False,0);door.pack_start(doorhead,False,False,0)
        self.door_reveal=Gtk.Revealer();self.door_reveal.set_transition_type(Gtk.RevealerTransitionType.SLIDE_DOWN);self.door_reveal.set_transition_duration(430)
        doorwords=box(spacing=7);self.door_heading=label("","tile-title");doorwords.pack_start(self.door_heading,False,False,0)
        self.door_thought=label("");doorwords.pack_start(self.door_thought,False,False,0)
        self.door_action=label("","sub");doorwords.pack_start(self.door_action,False,False,0)
        doorwords.pack_start(button("Lire la porte du jour en PDF",self.daily_pdf),False,False,0)
        self.door_reveal.add(doorwords);door.pack_start(self.door_reveal,False,False,0)
        content.pack_start(door,False,False,0)
        session=box(spacing=8);session.get_style_context().add_class("card")
        self.session_banner=label("Visite libre · aucun profil enregistré utilisé.","tile-title")
        session.pack_start(self.session_banner,False,False,0)
        actions=box(False,8)
        self.solo_button=button("Entrer en solo",self.new_visitor,True);actions.pack_start(self.solo_button,True,True,0)
        self.registered_button=button("Ouvrir ou créer un profil",lambda _:self.show_profile());actions.pack_start(self.registered_button,True,True,0)
        actions.pack_start(button("Mes rapports PDF",lambda _:self.show_history()),True,True,0)
        actions.pack_start(button("Ma carte de membre",self.issue_card),True,True,0)
        session.pack_start(actions,False,False,0);content.pack_start(session,False,False,0)
        content.pack_start(label("Les portes de l’Oracle","header"),False,False,0)
        cards=Gtk.FlowBox();cards.set_selection_mode(Gtk.SelectionMode.NONE);cards.set_min_children_per_line(1);cards.set_max_children_per_line(3);cards.set_homogeneous(True);cards.set_row_spacing(12);cards.set_column_spacing(12)
        options=(
            ("☉","Horoscope","Votre signe, aujourd’hui et aux dates à venir.",0,None),
            ("☾","Carte du ciel","Soleil, Lune, ascendant et planètes.",1,None),
            ("✧","Tarot & avenir","Posez une question et découvrez une lecture symbolique.",2,0),
            ("♧","Chance & Loto","Grilles aléatoires : Loto, EuroMillions, EuroDreams, Keno.",3,None),
            ("⑨","Numérologie","Chemin de vie et année personnelle.",6,None),
            ("☯","Zodiaques","Douze signes occidentaux, douze animaux chinois et leur symbolique.",8,None),
            ("∿","Biorythmes","Courbes symboliques des cycles personnels.",9,None),
            ("♡","Affinités","Explorer la rencontre de deux dates de naissance.",7,None),
            ("✷","Zone 32","Interroger l’oracle des mystères caussensois.",2,2),
            ("↗","Observatoires","Astrodienst, Astro-Seek, Astrotheme et vos PDF.",5,None),
            ("♜","Institutions","Rencontrer les trois organismes de pigOracle.",4,None),
        )
        for symbol,title,desc,index,mode in options:
            tile=Gtk.Button();tile.get_style_context().add_class("tile")
            inner=box(spacing=5);inner.pack_start(label(symbol,"tile-symbol"),False,False,0)
            inner.pack_start(label(title,"tile-title"),False,False,0);inner.pack_start(label(desc,"sub"),False,False,0)
            tile.add(inner);tile.connect("clicked",lambda _,i=index,m=mode:self.navigate(i,m));cards.add(tile)
        content.pack_start(cards,False,False,0)
        content.pack_start(label(membership.CENTRE+" · "+membership.MOTTO,"kicker"),False,False,0)
        content.pack_start(label("Sous le regard de Dieu et des âmes transverses — devise spirituelle de pigOracle.","kicker"),False,False,0)
        content.pack_start(label("Un espace ouvert à tous • gratuit • sans compte obligatoire • vos consultations restent sur cet ordinateur.","sub"),False,False,0)
        content.pack_start(label("Lectures symboliques, calculs astronomiques et hasard : aucun événement ni gain n’est garanti.","sub"),False,False,0)
        self.portal.add_named(page_scroll(content),"home")

    def open_daily_door(self,_):
        result=daily_door.reading(date.today())
        self.door_heading.set_text(result["title"])
        self.door_thought.set_text(result["thought"])
        self.door_action.set_text(result["action"]+"  ·  Sceau symbolique "+result["seal"])
        self.door_reveal.set_reveal_child(True);self.door_button.set_label("Porte révélée")
        self.status.set_text("Une pensée de réflexion pour aujourd’hui, pas une prédiction.")

    def daily_pdf(self,_):
        result=daily_door.reading(date.today())
        reading=ephemeris.french_date(date.today())+"\n"+self.ephemeris_name.get_text()+"\n"+self.ephemeris_notice.get_text()+"\n"+self.ephemeris_source.get_text()+"\n\n"+result["title"]+"\n"+result["thought"]+"\n"+result["action"]+"\nSceau symbolique "+result["seal"]+" — un texte de réflexion, non une prédiction."
        profile={"name":self.active_profile} if self.active_profile else {}
        member=self.saved.get(self.active_profile,{})
        if membership.valid(member):profile.update(member="Membre volontaire du Centre",member_id=member["member_id"])
        try:
            ref,path=pdf_open.create_report(profile,None,reading,kind="ephemeride")
            self.present_document(ref,path)
        except (OSError,ValueError,RuntimeError) as err:self.status.set_text(str(err))

    def show_ephemeris(self,info):
        if info["date"]!=date.today().isoformat():return False
        self.ephemeris_name.set_text(info["name"]);self.ephemeris_notice.set_text(info["notice"])
        self.ephemeris_source.set_text(info["source"]);self.ephemeris_button.set_uri(info["url"])
        return False

    def refresh_ephemeris(self):
        day=date.today()
        if day!=self.ephemeris_day:
            self.ephemeris_day=day;self.ephemeris_retry=0
            self.ephemeris_date.set_text(ephemeris.french_date(day))
            self.door_reveal.set_reveal_child(False);self.door_button.set_label("Ouvrir la porte du jour")
            self.show_ephemeris(ephemeris.cached(day))
        if self.ephemeris_smoke or self.ephemeris_pending or self.ephemeris_retry>GLib.get_monotonic_time():return True
        self.ephemeris_pending=True
        def finish(info):
            self.ephemeris_pending=False
            if day==date.today():
                self.show_ephemeris(info)
                self.ephemeris_retry=GLib.get_monotonic_time()+(15 if "indisponible" in info["source"] or "locale" in info["source"] or "cache" in info["source"] else 360)*60*1000000
            return False
        def work():
            try:info=ephemeris.fetch(day)
            except (OSError,ValueError,KeyError,TypeError,AttributeError):info=ephemeris.cached(day)
            GLib.idle_add(finish,info)
        threading.Thread(target=work,daemon=True).start()
        return True

    def update_home(self):
        if not hasattr(self,"home_greeting"):return
        if hasattr(self,"session_banner"):
            profile=self.saved.get(self.active_profile,{})
            self.session_banner.set_text(("Profil local : "+self.active_profile+(" · membre CRAACNPC" if membership.valid(profile) else "")) if self.active_profile else "Visite libre · aucun compte ni sauvegarde obligatoire.")
        if hasattr(self,"member_status"):
            profile=self.saved.get(self.active_profile,{})
            self.member_status.set_text(("Membre du Centre • "+profile["member_id"]) if membership.valid(profile) else "Adhésion gratuite, volontaire et enregistrée uniquement sur cet ordinateur.")
        first=self.fields["first"].get_text().strip()
        if self.chart:
            sign=o.SIGNS[o.sign(self.chart["positions"]["Soleil"])]
            self.home_greeting.set_text(("Bienvenue "+first+" · " if first else "Votre ciel · ")+sign+" — votre carte du ciel est prête.")
        else:self.home_greeting.set_text("Choisissez une porte. Explorez votre ciel, vos questions et les mystères du hasard.")

    def profile_ui(self):
        page=box(spacing=14);page.set_border_width(5)
        intro=box(False,14);intro.pack_start(brand(85),False,False,0);intro.pack_start(label("Votre ciel commence ici","hero-title"),True,True,0);page.pack_start(intro,False,False,0)
        page.pack_start(label("Une date, une ville et, si vous la connaissez, une heure de naissance. Le reste se calcule pour vous.","sub"),False,False,0)
        def section(title):
            v=box(spacing=10);v.get_style_context().add_class("card");v.pack_start(label(title,"tile-title"),False,False,0);page.pack_start(v,False,False,0);return v
        def add_field(parent,key,title,hint):
            v=box(spacing=4);v.pack_start(label(title),False,False,0);e=self.fields[key];e.set_placeholder_text(hint);v.pack_start(e,False,False,0);parent.pack_start(v,True,True,0)
        access=section("Votre espace facultatif")
        add_field(access,"name","Nom du profil","Ex. Jean ou un pseudonyme")
        access.pack_start(self.profiles,False,False,0)
        row=box(False,8)
        self.load_button=button("Ouvrir le profil choisi",self.load,True);row.pack_start(self.load_button,True,True,0)
        self.save_button=button("Enregistrer ce profil",self.save);row.pack_start(self.save_button,True,True,0)
        row.pack_start(button("Supprimer",self.delete),True,True,0)
        access.pack_start(row,False,False,0)
        access.pack_start(self.remember_topics,False,False,0)
        self.membership=Gtk.CheckButton(label="Adhérer librement au Centre (facultatif)")
        access.pack_start(label(membership.CENTRE,"sub"),False,False,0)
        access.pack_start(self.membership,False,False,0)
        self.member_status=label("Adhésion gratuite et volontaire.","sub");access.pack_start(self.member_status,False,False,0)
        access.pack_start(button("Créer / lire / imprimer ma carte de membre",self.issue_card),False,False,0)
        access.pack_start(label("Un nom suffit pour créer un profil. Les données de naissance sont facultatives et restent sur cet ordinateur.","sub"),False,False,0)
        first=section("01  Faisons connaissance")
        row=box(False,12);add_field(row,"first","Prénom (facultatif)","Votre prénom");add_field(row,"last","Nom (facultatif)","Votre nom");first.pack_start(row,False,False,0)
        second=section("02  Quand êtes-vous né ?")
        row=box(False,12);add_field(row,"day","Date de naissance","JJ/MM/AAAA");add_field(row,"hour","Heure locale (facultative)","HH:MM");second.pack_start(row,False,False,0)
        unknown=Gtk.CheckButton(label="Je ne connais pas mon heure de naissance");unknown.connect("toggled",lambda w:(self.fields["hour"].set_text("") if w.get_active() else None,self.fields["hour"].set_sensitive(not w.get_active())));second.pack_start(unknown,False,False,0);self.unknown_hour=unknown
        third=section("03  Où votre histoire a-t-elle commencé ?")
        add_field(third,"city","Ville de naissance","Ex. Condom, Auch, Paris…")
        actions=box(False,8);actions.pack_start(button("Chercher dans les villes locales",lambda _:self.lookup_city(False)),True,True,0);self.online_button=button("Trouver ma ville en ligne",lambda _:self.lookup_city(True),True);actions.pack_start(self.online_button,True,True,0);third.pack_start(actions,False,False,0)
        self.city_hint=label("Recherche en ligne : seul le nom de la ville est envoyé à Open-Meteo / GeoNames. Sélectionnez ensuite le lieu correspondant.","sub");third.pack_start(self.city_hint,False,False,0)
        self.place_choices=ChoiceBar(columns=2,empty="");self.place_choices.connect("changed",self.place_selected);third.pack_start(self.place_choices,False,False,0)
        advanced=Gtk.Expander(label="Préciser le lieu ou résoudre une heure ambiguë (facultatif)")
        adv=box(spacing=8);row=box(False,8);add_field(row,"lat","Latitude","48.8566");add_field(row,"lon","Longitude","2.3522");add_field(row,"zone","Fuseau horaire IANA","Europe/Paris");adv.pack_start(row,False,False,0)
        adv.pack_start(label("Si l’heure est répétée lors du changement d’heure, choisissez son occurrence.","sub"),False,False,0);adv.pack_start(self.fold,False,False,0);advanced.add(adv);third.pack_start(advanced,False,False,0);self.advanced=advanced
        page.pack_start(self.save_profile_check,False,False,0);page.pack_start(button("✦  Révéler ma carte du ciel",self.finish_profile,True),False,False,0)
        page.pack_start(button("Revenir à la visite libre",self.new_visitor),False,False,0)
        self.portal.add_named(page_scroll(page),"profile")

    def city_edited(self,*_):
        if self.city_loading:return
        self.city_generation+=1
        self.online_button.set_sensitive(True)
        self.place_rows=[];self.place_choices.remove_all()
        for k in ("lat","lon"):self.fields[k].set_text("")
        self.city_hint.set_text("Choisissez une ville dans les résultats, ou précisez le lieu manuellement.")

    def lookup_city(self,online):
        query=self.fields["city"].get_text().strip()
        if len(query)<2:
            self.city_hint.set_text("Indiquez au moins deux lettres.");return
        self.city_generation+=1;generation=self.city_generation
        if not online:
            self.show_places(generation,locations.local_search(query),None);return
        self.online_button.set_sensitive(False);self.city_hint.set_text("Recherche de la ville…")
        def worker():
            try:rows=locations.online_search(query);error=None
            except Exception:rows=[];error="Recherche indisponible. Essayez les villes locales ou le réglage manuel."
            GLib.idle_add(self.show_places,generation,rows,error)
        threading.Thread(target=worker,daemon=True).start()

    def show_places(self,generation,rows,error):
        self.online_button.set_sensitive(True)
        if generation!=self.city_generation:return False
        self.place_choices.remove_all();self.place_rows=rows
        for place in rows:self.place_choices.append_text(place.title)
        self.city_hint.set_text(error or ("Sélectionnez le bon lieu ci-dessous." if rows else "Aucun résultat. Essayez la recherche en ligne ou les réglages avancés."))
        return False

    def place_selected(self,widget):
        i=widget.get_active()
        if not 0<=i<len(self.place_rows):return
        place=self.place_rows[i];self.city_loading=True
        try:
            for k,v in (("city",place.name),("lat",str(place.latitude)),("lon",str(place.longitude)),("zone",place.timezone)):self.fields[k].set_text(v)
        finally:self.city_loading=False
        self.city_hint.set_text("Lieu sélectionné : "+place.title+" · "+place.source+" (centre de ville).")

    def finish_profile(self,_):
        p=self.values()
        if not p["city"] or not p["lat"] or not p["lon"] or not p["zone"]:
            rows=locations.local_search(p["city"])
            exact=[r for r in rows if locations.normalized(r.name.split(",")[0])==locations.normalized(p["city"])]
            if len(exact)==1:
                self.city_generation+=1;self.show_places(self.city_generation,exact,None);self.place_choices.set_active(0)
            else:
                self.status.set_text("Recherchez puis sélectionnez votre ville ; le fuseau et les coordonnées se rempliront automatiquement.");return
        self.compute(None)
        if self.chart:
            if self.save_profile_check.get_active():
                if not self.save(None):return
            self.navigate(1)
        elif "ambigu" in self.status.get_text().lower():self.advanced.set_expanded(True)

    def add_insights(self):
        for index,title,desc in ((6,"Numérologie","Découvrez votre chemin de vie et votre année personnelle."),(7,"Affinités","Explorez deux dates de naissance, sans score de compatibilité.")):
            page=box(spacing=12);page.get_style_context().add_class("card")
            page.pack_start(label(title,"hero-title"),False,False,0);page.pack_start(label(desc,"sub"),False,False,0)
            entry=Gtk.Entry();entry.set_placeholder_text("Votre date de naissance · JJ/MM/AAAA")
            page.pack_start(entry,False,False,0)
            if index==6:
                self.num_date=entry;self.num_name=Gtk.Entry();self.num_name.set_placeholder_text("Prénom (facultatif)");page.pack_start(self.num_name,False,False,0)
                page.pack_start(button("Utiliser mon profil",lambda _:self.fill_insights(6)),False,False,0);page.pack_start(button("Révéler mes nombres",lambda _:self.run_insight(6),True),False,False,0);self.num_buffer=self.output(page);self.num_date.connect("changed",lambda *_:self.num_buffer.set_text(""));self.num_name.connect("changed",lambda *_:self.num_buffer.set_text(""))
            else:
                self.compat_date=entry;self.second_date=Gtk.Entry();self.second_date.set_placeholder_text("Seconde date · JJ/MM/AAAA");page.pack_start(self.second_date,False,False,0)
                page.pack_start(button("Utiliser mon profil",lambda _:self.fill_insights(7)),False,False,0);page.pack_start(button("Explorer nos affinités",lambda _:self.run_insight(7),True),False,False,0);self.compat_buffer=self.output(page);self.compat_date.connect("changed",lambda *_:self.compat_buffer.set_text(""));self.second_date.connect("changed",lambda *_:self.compat_buffer.set_text(""))
            kind="numerologie" if index==6 else "compatibilite"
            page.pack_start(button("Lire le compte rendu PDF",lambda _,k=kind:self.export(_,k)),False,False,0)
            self.tabs.append_page(page_scroll(page),Gtk.Label(label=title))

    def add_zodiac_pages(self):
        page=box(spacing=12);page.get_style_context().add_class("card")
        page.pack_start(label("Les deux zodiaques","hero-title"),False,False,0)
        self.chinese_day=Gtk.Entry();self.chinese_day.set_placeholder_text("Date de naissance · JJ/MM/AAAA");page.pack_start(self.chinese_day,False,False,0)
        row=box(False,8);row.pack_start(button("Utiliser mon profil",lambda _:self.chinese_day.set_text(self.fields["day"].get_text())),True,True,0);row.pack_start(button("Découvrir mon signe chinois",self.run_chinese,True),True,True,0);page.pack_start(row,False,False,0)
        self.chinese_buffer=self.output(page);self.chinese_day.connect("changed",lambda *_:self.chinese_buffer.set_text(""))
        page.pack_start(button("Lire mon portrait chinois en PDF",lambda w:self.export(w,"chinois")),False,False,0)
        for title,signs,glyphs in (("Zodiaque occidental",o.SIGNS,o.GLYPHS),("Zodiaque chinois",chinese.ANIMALS,("🐀","🐂","🐅","🐇","🐉","🐍","🐎","🐐","🐒","🐓","🐕","🐖"))):
            page.pack_start(label(title,"tile-title"),False,False,0)
            flow=Gtk.FlowBox();flow.set_selection_mode(Gtk.SelectionMode.NONE);flow.set_min_children_per_line(3);flow.set_max_children_per_line(6);flow.set_homogeneous(True);flow.set_row_spacing(7);flow.set_column_spacing(7)
            for name,glyph in zip(signs,glyphs):
                tile=box(spacing=3);tile.get_style_context().add_class("tile");tile.pack_start(label(glyph,"tile-symbol"),False,False,0);tile.pack_start(label(name),False,False,0);flow.add(tile)
            page.pack_start(flow,False,False,0)
        self.tabs.append_page(page_scroll(page),Gtk.Label(label="Zodiaques"))
        b=box(spacing=12);b.get_style_context().add_class("card");b.pack_start(label("Mes biorythmes","hero-title"),False,False,0)
        self.bio_day=Gtk.Entry();self.bio_day.set_placeholder_text("Naissance · JJ/MM/AAAA");self.bio_target=Gtk.Entry();self.bio_target.set_text(date.today().strftime("%d/%m/%Y"));self.bio_target.set_placeholder_text("Jour observé · JJ/MM/AAAA")
        row=box(False,8);row.pack_start(self.bio_day,True,True,0);row.pack_start(self.bio_target,True,True,0);b.pack_start(row,False,False,0)
        row=box(False,8);row.pack_start(button("Utiliser mon profil",lambda _:self.bio_day.set_text(self.fields["day"].get_text())),True,True,0);row.pack_start(button("Afficher les cycles",self.run_biorhythm,True),True,True,0);b.pack_start(row,False,False,0)
        self.bio_plot=BioPlot();b.pack_start(self.bio_plot,False,False,0)
        self.bio_buffer=self.output(b)
        for e in (self.bio_day,self.bio_target):e.connect("changed",self.clear_bio)
        b.pack_start(button("Lire le biorythme en PDF",lambda w:self.export(w,"biorythme")),False,False,0)
        self.tabs.append_page(page_scroll(b),Gtk.Label(label="Biorythmes"))
    def run_chinese(self,_):
        try:self.chinese_buffer.set_text(chinese.reading(insights.birth_date(self.chinese_day.get_text())));self.status.set_text("Signe chinois calculé selon le Nouvel An lunaire.")
        except ValueError as e:self.chinese_buffer.set_text("");self.status.set_text(str(e))
    def clear_bio(self,*_):
        self.bio_buffer.set_text("");self.bio_plot.samples=[];self.bio_plot.queue_draw()
    def run_biorhythm(self,_):
        try:
            birth=insights.birth_date(self.bio_day.get_text());target=insights.birth_date(self.bio_target.get_text())
            self.bio_buffer.set_text(biorhythm.summary(birth,target));self.bio_plot.samples=biorhythm.series(birth,target);self.bio_plot.queue_draw()
            self.status.set_text("Courbes symboliques prêtes.")
        except ValueError as e:self.clear_bio();self.status.set_text(str(e))

    def clear_insights(self):
        if hasattr(self,"num_buffer"):
            self.num_buffer.set_text("");self.compat_buffer.set_text("")

    def fill_insights(self,index):
        if index==6:
            self.num_date.set_text(self.fields["day"].get_text());self.num_name.set_text(self.fields["first"].get_text())
        else:self.compat_date.set_text(self.fields["day"].get_text())

    def run_insight(self,index):
        buffer=self.num_buffer if index==6 else self.compat_buffer
        try:
            result=insights.numerology(self.num_date.get_text(),self.num_name.get_text()) if index==6 else insights.compatibility(self.compat_date.get_text(),self.second_date.get_text())
            buffer.set_text(result);self.status.set_text("Votre lecture est prête.")
        except ValueError:
            buffer.set_text("");self.status.set_text("Vérifiez les dates : JJ/MM/AAAA.")

    def web_link(self,title,url):
        def open_link(_):
            try:subprocess.Popen(["xdg-open",url],start_new_session=True)
            except OSError as err:self.status.set_text("Impossible d’ouvrir le navigateur : "+str(err))
        return button(title,open_link)

    def copy_birth(self,_):
        p=self.values()
        text="\n".join(f"{k} : {p[v]}" for k,v in (("Date","day"),("Heure","hour"),("Lieu","city")) if p[v])
        if not text:self.status.set_text("Renseignez votre profil pour copier la date, l’heure et le lieu.");return
        Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD).set_text(text,-1)
        self.status.set_text("Informations copiées. Collez-les volontairement dans le calculateur de votre choix.")

    def sound_error(self,message):
        self.sound_button.set_label("♫ Son indisponible");self.sound_button.set_tooltip_text(message);self.sound_button.set_sensitive(False)
    def toggle_music(self,_):
        if self.music.active:
            self.music.stop();self.sound_button.set_label("♫ Activer la musique")
        elif self.music.play():self.sound_button.set_label("♫ Couper la musique")
        else:self.sound_error(self.music.failure or "Lecture audio indisponible.")
    def clear_game(self,*_):
        self.game_summary="";self.game_result.set_text("")
        for child in self.game_numbers.get_children():self.game_numbers.remove(child)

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
        self.last_report=None
        if hasattr(self,"report_hint"):self.report_hint.set_text("Aucun rapport créé dans cette session.")
        if self.chart:
            self.chart=None;self.snapshot=None;self.wheel.chart=None;self.wheel.queue_draw();self.table.clear();self.summary.set_text("Données modifiées — recalculez le thème.");self.details.set_text("");self.natal_insights.set_text("");self.update_home()
            self.transit_text.set_text("");self.horoscope_ready=False;self.answers=[];self.answer.set_text("");self.show_drawn_cards();self.reading_ready=False;self.reply.set_sensitive(False);self.next.set_sensitive(False);self.skip.set_sensitive(False)
    def output(self,parent,min_height=190):
        v=Gtk.TextView();v.set_editable(False);v.set_wrap_mode(Gtk.WrapMode.WORD_CHAR);v.set_left_margin(12);v.set_right_margin(12);v.set_top_margin(12)
        sc=Gtk.ScrolledWindow();sc.set_min_content_height(min_height);sc.add(v);parent.pack_start(sc,True,True,0);return v.get_buffer()
    def values(self):return {k:v.get_text().strip() for k,v in self.fields.items()}
    def compute(self,_):
        p=self.values();f=self.fold.get_active()
        try:
            self.chart=o.chart(p["day"],p["hour"],p["zone"],p["lat"],p["lon"],f-1 if f else None);c=self.chart;self.snapshot=dict(p);self.transit_text.set_text("");self.horoscope_ready=False;self.answers=[];self.answer.set_text("");self.show_drawn_cards();self.reading_ready=False;self.reply.set_sensitive(False);self.next.set_sensitive(False);self.skip.set_sensitive(False)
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
            self.wheel.chart=c;self.wheel.queue_draw();self.natal_insights.set_text(insights.natal_text(c)+"\n\n"+chinese.reading(insights.birth_date(p["day"])));self.update_home()
        except (ValueError,TypeError,OverflowError) as err:
            self.chart=None;self.snapshot=None;self.table.clear();self.wheel.chart=None;self.wheel.queue_draw();self.summary.set_text("Calcul non disponible");self.details.set_text("");self.natal_insights.set_text("");self.status.set_text(str(err))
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
        # Noon on the selected local calendar date provides a stable daily reading,
        # including across daylight-saving transitions.
        horizon=(0,7,30,90,365)[self.when.get_active()]
        target=date.today()
        try:
            with open("/etc/localtime","rb") as zone_file:
                zone=ZoneInfo.from_file(zone_file)
            dt=datetime(target.year,target.month,target.day,12,tzinfo=zone)
        except (OSError,ValueError):
            dt=datetime(target.year,target.month,target.day,12).astimezone()
        self.horoscope_ready=False
        natal=None
        if self.horoscope_mode.get_active()==0:
            sign_index=self.horoscope_sign.get_active()
        elif not self.chart:
            self.transit_text.set_text("Calculez d'abord votre thème astral.");return
        else:
            natal=self.chart
            sign_index=o.sign(natal["positions"]["Soleil"])
        text=horoscope.period_reading(sign_index,dt,horizon,natal) if horizon else horoscope.reading(sign_index,dt,natal)
        self.transit_text.set_text(text)
        # Style section headings without sacrificing plain-text PDF export.
        tag=self.transit_text.get_tag_table().lookup("horoscope-heading")
        if tag is None:
            tag=self.transit_text.create_tag("horoscope-heading",weight=Pango.Weight.BOLD,scale=1.1)
        offset=0
        for paragraph in text.split("\n\n"):
            if "\n" in paragraph:
                length=len(paragraph.split("\n",1)[0])
                self.transit_text.apply_tag(tag,self.transit_text.get_iter_at_offset(offset),
                                            self.transit_text.get_iter_at_offset(offset+length))
            offset+=len(paragraph)+2
        self.horoscope_ready=True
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
    def show_drawn_cards(self,reading=""):
        for child in self.drawn_cards.get_children():self.drawn_cards.remove(child)
        roles=("Ce qui vous accompagne","Ce qui demande votre attention","Une piste à explorer")
        for role in roles:
            line=next((x for x in reading.splitlines() if x.startswith(role+" — ")),None)
            if line:
                tile=box(spacing=8);tile.get_style_context().add_class("tile")
                tile.pack_start(label("✦","tile-symbol"),False,False,0);tile.pack_start(label(line.split(" — ",1)[1],"tile-title"),False,False,0);tile.pack_start(label(role,"sub"),False,False,0);self.drawn_cards.pack_start(tile,True,True,0)
        self.drawn_cards.show_all()

    def instant_reading(self,_):
        topic=self.topic.get_text().strip() or "Réflexion générale"
        self.session_topic=topic;self.session_mode=self.mode.get_active_text();self.answers=[]
        reading=o.draw_oracle(self.session_mode,topic,self.chart)
        if o.category(topic) in ("argent","sante"):reading+="\n\n"+o.REFLECTION[o.category(topic)]
        self.answer.set_text(reading);self.show_drawn_cards(reading);self.question.set_text("Votre tirage est prêt.");self.reading_ready=True;self.reply.set_sensitive(False);self.next.set_sensitive(False);self.skip.set_sensitive(False);self.remember()

    def ask(self,_):
        topic=self.topic.get_text().strip()
        if not topic:self.answer.set_text("Précisez votre question pour commencer.");return
        self.session_topic=topic;self.session_mode=self.mode.get_active_text();self.answers=[];self.reading_ready=False;self.show_drawn_cards()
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
            reading=o.interpret(self.session_mode,self.session_topic,self.answers,self.chart);self.answer.set_text(reading);self.show_drawn_cards(reading)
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
        if kind is None:
            kind={0:"horoscope",1:"theme",2:"voyance",3:"jeux",6:"numerologie",7:"compatibilite",8:"chinois",9:"biorythme"}.get(self.tabs.get_current_page()) if self.portal.get_visible_child_name()=="consultations" else "bilan"
            if kind is None:self.status.set_text("Ouvrez une consultation avant de lire son PDF.");return
        chart=self.chart
        profile=dict(self.snapshot or self.values())
        if self.active_profile:profile["name"]=self.active_profile
        reading=contents(self.answer) if self.reading_ready else ""
        transits=contents(self.transit_text) if self.horoscope_ready else ""
        games=self.game_summary if kind in ("jeux","bilan") else ""
        if kind=="bilan":
            pieces=[]
            if reading:pieces.append("CONSULTATION DE L’ORACLE\n"+reading)
            if chart:pieces.append("PORTRAIT ASTROLOGIQUE\n"+insights.natal_text(chart))
            if profile.get("day"):
                try:
                    dob=insights.birth_date(profile["day"])
                    pieces.append("NUMÉROLOGIE\n"+insights.numerology(profile["day"],profile.get("first","")))
                    if dob<=date.today():pieces.append("BIORYTHMES\n"+biorhythm.summary(dob,date.today()))
                except ValueError:pass
            for title,buffer in (("AFFINITÉS",self.compat_buffer),("ZODIAQUE CHINOIS CONSULTÉ",self.chinese_buffer),("BIORYTHMES CONSULTÉS",self.bio_buffer)):
                t=contents(buffer)
                if t:pieces.append(title+"\n"+t)
            reading="\n\n".join(pieces)
        elif kind=="theme":
            if not chart:self.status.set_text("Calculez d’abord votre thème astral.");return
            reading=insights.natal_text(chart);transits=""
        elif kind in ("numerologie","compatibilite","chinois","biorythme"):
            buffer={"numerologie":self.num_buffer,"compatibilite":self.compat_buffer,"chinois":self.chinese_buffer,"biorythme":self.bio_buffer}[kind]
            reading=contents(buffer);transits="";chart=None
            profile={"name":self.active_profile} if self.active_profile else {}
            if not reading:self.status.set_text("Lancez d’abord la consultation.");return
        elif kind=="horoscope":
            reading=""
            if not transits:self.status.set_text("Générez d’abord l’horoscope.");return
            if self.horoscope_mode.get_active()==0:chart=None;profile={"name":self.active_profile} if self.active_profile else {}
        elif kind=="voyance":
            transits=""
            if not chart:profile={"name":self.active_profile} if self.active_profile else {}
            if not reading:self.status.set_text("Terminez d’abord la consultation.");return
        elif kind=="jeux":
            chart=None;profile={"name":self.active_profile} if self.active_profile else {};reading="";transits=""
            if not games:self.status.set_text("Générez d’abord une grille.");return
        member=self.saved.get(self.active_profile,{})
        if membership.valid(member):
            profile["member"]="Membre volontaire du Centre"
            profile["member_id"]=member["member_id"]
        if not chart and not reading and not transits and not games:self.status.set_text("Effectuez d’abord un calcul ou une consultation.");return
        try:
            ref,path=pdf_open.create_report(profile,chart,reading,transits,games=games,kind=kind)
            self.present_document(ref,path)
        except (OSError,ValueError,RuntimeError) as e:
            self.status.set_text("Impossible de générer le PDF : "+str(e))

    def present_document(self,ref,path):
        self.last_report=(ref,path,self.active_profile)
        self.report_hint.set_text("Dernier PDF : "+ref+" — vous pouvez le rouvrir, enregistrer une copie ou l’archiver.")
        try:
            pdf_open.open_report(path)
            self.status.set_text("PDF généré : "+ref+" • lecture et impression dans le lecteur PDF.")
        except (OSError,ValueError) as err:
            self.status.set_text("PDF généré, lecteur indisponible : "+str(err)+" • Mes rapports permet de l’enregistrer.")

    def issue_card(self,_):
        profile=self.saved.get(self.active_profile,{})
        if not membership.valid(profile) or not self.membership.get_active():
            self.show_profile()
            self.status.set_text("Ouvrez ou créez un profil, cochez l’adhésion volontaire puis enregistrez-le pour obtenir la carte.")
            return
        try:
            ref,path=pdf_open.create_member_card(profile)
            self.present_document(ref,path)
        except (OSError,ValueError,RuntimeError) as e:
            self.status.set_text("Impossible de générer la carte : "+str(e))

    def history_ui(self):
        page=box(spacing=12);page.get_style_context().add_class("card")
        intro=box(False,14);intro.pack_start(brand(76),False,False,0);intro.pack_start(label("Mes rapports officiels et cartes","hero-title"),True,True,0);page.pack_start(intro,False,False,0)
        self.report_hint=label("Aucun rapport créé dans cette session.","sub");page.pack_start(self.report_hint,False,False,0)
        row=box(False,8)
        for t,cb in (("Lire / imprimer le dernier PDF",self.read_last),("Enregistrer une copie",self.save_last),("Archiver dans mon profil",self.archive_last)):
            row.pack_start(button(t,cb),True,True,0)
        page.pack_start(row,False,False,0)
        self.archive_hint=label("Ouvrez un profil pour accéder à ses archives.","sub");page.pack_start(self.archive_hint,False,False,0)
        self.archives=ChoiceBar(columns=2,empty="Aucun rapport archivé.");page.pack_start(self.archives,False,False,0)
        row=box(False,8);row.pack_start(button("Lire le rapport sélectionné",self.open_archived),True,True,0);row.pack_start(button("Supprimer ce rapport",self.delete_archived),True,True,0);page.pack_start(row,False,False,0)
        page.pack_start(label("Sans profil, aucun rapport n’est archivé automatiquement. Les PDF temporaires ne sont pas conservés dans le registre du Centre.","sub"),False,False,0)
        self.portal.add_named(page_scroll(page),"history")
    def show_history(self):
        self.refresh_archives();self.portal.set_visible_child_name("history")
    def refresh_archives(self):
        self.archives.remove_all()
        if not self.active_profile:self.archive_hint.set_text("Visite solo : pas d’archives de profil.");return
        self.archive_hint.set_text("Archives privées de "+self.active_profile)
        try:
            for k in report_archive.list_reports(self.active_profile):self.archives.append_text(k)
        except (OSError,ValueError) as e:self.archive_hint.set_text(str(e))
    def read_last(self,_):
        if not self.last_report:self.status.set_text("Créez un rapport avant de le lire.");return
        try:pdf_open.open_report(self.last_report[1])
        except (OSError,ValueError) as e:self.status.set_text(str(e))
    def save_last(self,_):
        if not self.last_report:self.status.set_text("Créez un rapport avant de l’enregistrer.");return
        d=Gtk.FileChooserDialog(title="Enregistrer une copie du rapport",transient_for=self,action=Gtk.FileChooserAction.SAVE)
        d.add_buttons("Annuler",Gtk.ResponseType.CANCEL,"Enregistrer",Gtk.ResponseType.OK);d.set_do_overwrite_confirmation(True);d.set_current_name(self.last_report[0]+".pdf")
        if d.run()==Gtk.ResponseType.OK:
            try:
                import shutil
                shutil.copyfile(self.last_report[1],d.get_filename());self.status.set_text("Copie PDF enregistrée.")
            except OSError as e:self.status.set_text(str(e))
        d.destroy()
    def archive_last(self,_):
        if not self.active_profile or not self.last_report or self.last_report[2]!=self.active_profile:
            self.status.set_text("Ouvrez un profil et générez son rapport avant de l’archiver.");return
        try:
            ref,path,_=self.last_report;report_archive.archive(self.active_profile,ref,path);self.refresh_archives();self.status.set_text("Rapport archivé localement.")
        except (OSError,ValueError) as e:self.status.set_text(str(e))
    def open_archived(self,_):
        k=self.archives.get_active_text()
        if not self.active_profile or not k:return
        try:pdf_open.open_report(report_archive.get_report(self.active_profile,k))
        except (OSError,ValueError) as e:self.status.set_text(str(e))
    def delete_archived(self,_):
        k=self.archives.get_active_text()
        if not self.active_profile or not k:return
        d=Gtk.MessageDialog(transient_for=self,modal=True,message_type=Gtk.MessageType.QUESTION,buttons=Gtk.ButtonsType.OK_CANCEL,text="Retirer ce rapport des archives locales ?");r=d.run();d.destroy()
        if r==Gtk.ResponseType.OK:
            try:report_archive.remove(self.active_profile,k);self.refresh_archives();self.status.set_text("Rapport supprimé.")
            except (OSError,ValueError) as e:self.status.set_text(str(e))

    def reset_session(self):
        self.active_profile=None;self.last_report=None
        self.remember_topics.set_active(False);self.save_profile_check.set_active(False);self.membership.set_active(False);self.unknown_hour.set_active(False)
        self.num_date.set_text("");self.num_name.set_text("");self.compat_date.set_text("");self.second_date.set_text("");self.chinese_day.set_text("");self.bio_day.set_text("");self.bio_target.set_text(date.today().strftime("%d/%m/%Y"))
        self.clear_game();self.horoscope_mode.set_active(0)
        self.city_generation+=1;self.place_rows=[];self.place_choices.remove_all();self.city_loading=True
        try:
            for k,v in self.fields.items():v.set_text("Europe/Paris" if k=="zone" else "")
        finally:self.city_loading=False
        self.fold.set_active(0);self.chart=None;self.snapshot=None;self.wheel.chart=None;self.wheel.queue_draw();self.table.clear();self.summary.set_text("Nouvelle visite");self.details.set_text("");self.natal_insights.set_text("")
        self.transit_text.set_text("");self.horoscope_ready=False;self.answers=[];self.session_topic="";self.reading_ready=False;self.answer.set_text("");self.show_drawn_cards();self.reply.set_text("");self.reply.set_sensitive(False);self.next.set_sensitive(False);self.skip.set_sensitive(False);self.topic.set_text("");self.question.set_text("Posez votre question, ou laissez les cartes vous inspirer.")
        self.recent_topics();self.clear_insights();self.chinese_buffer.set_text("");self.bio_buffer.set_text("");self.bio_plot.samples=[];self.bio_plot.queue_draw()
        self.report_hint.set_text("Aucun rapport créé dans cette session.");self.refresh_archives()
        self.city_hint.set_text("Renseignez le lieu de naissance ; seul le nom de ville est envoyé en ligne.");self.update_home()
    def new_visitor(self,_):
        self.reset_session();self.status.set_text("Visite solo · aucune donnée de profil enregistrée.");self.go_home()
    def reload_profiles(self):
        self.profiles.remove_all()
        for k in sorted(self.saved):self.profiles.append_text(k)
        if self.saved:self.profiles.set_active(0)
    def load(self,_):
        n=self.profiles.get_active_text()
        if not n:return
        val=dict(self.saved[n]);self.reset_session()
        self.city_loading=True
        try:
            for k,v in self.fields.items():v.set_text(str(val.get(k,"") or ""))
        finally:self.city_loading=False
        self.fields["name"].set_text(n);self.unknown_hour.set_active(not bool(val.get("hour")));self.fold.set_active(val.get("fold",0));self.active_profile=n
        self.membership.set_active(bool(val.get("member",False)));self.remember_topics.set_active(bool(val.get("remember_topics",False)))
        if all(val.get(k) for k in ("day","lat","lon","zone")):self.compute(None)
        self.recent_topics();self.refresh_archives();self.update_home();self.status.set_text("Profil local ouvert : "+n);self.go_home()
    def save(self,_):
        p=self.values();n=(p["name"] or (p["first"]+" "+p["last"]).strip()).strip()
        if not n:self.status.set_text("Indiquez un prénom ou un pseudonyme pour enregistrer le profil.");return False
        if n in self.saved and n!=self.active_profile:self.status.set_text("Ce nom existe déjà. Ouvrez ce profil ou donnez un autre nom.");return False
        if self.active_profile and n!=self.active_profile:self.status.set_text("Pour un autre profil, commencez une visite solo afin d’éviter de mélanger les données.");return False
        if p["day"]:
            try:insights.birth_date(p["day"])
            except ValueError:self.status.set_text("Date de naissance invalide.");return False
        p["name"]=n;p["fold"]=self.fold.get_active();p["remember_topics"]=self.remember_topics.get_active()
        membership.update(p,self.saved.get(n,{}),self.membership.get_active())
        p["recent_topics"]=self.saved.get(n,{}).get("recent_topics",[]) if p["remember_topics"] else []
        try:
            updated=dict(self.saved);updated[n]=p;o.save_profiles(updated);self.saved=updated;self.active_profile=n;self.last_report=None;self.report_hint.set_text("Aucun rapport créé depuis l’enregistrement du profil.");self.reload_profiles();self.profiles.set_active(sorted(self.saved).index(n));self.recent_topics();self.update_home();self.refresh_archives();self.status.set_text("Profil enregistré localement : "+n);return True
        except (ValueError,OSError) as e:self.status.set_text(str(e));return False
    def delete(self,_):
        n=self.profiles.get_active_text()
        if not n:return
        d=Gtk.MessageDialog(transient_for=self,modal=True,message_type=Gtk.MessageType.QUESTION,buttons=Gtk.ButtonsType.OK_CANCEL,text="Supprimer le profil « "+n+" » et ses rapports archivés ?");r=d.run();d.destroy()
        if r==Gtk.ResponseType.OK:
            try:report_archive.remove_all(n);updated=dict(self.saved);del updated[n];o.save_profiles(updated);self.saved=updated;self.reload_profiles();self.reset_session();self.status.set_text("Profil et archives supprimés.")
            except (ValueError,OSError) as e:self.status.set_text(str(e))

def main():
    if os.getuid()==0:raise SystemExit("Exécuter en session utilisateur.")
    provider=Gtk.CssProvider();provider.load_from_data(CSS);Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(),provider,Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
    win=App();win.show_all();Gtk.main()
if __name__=="__main__":main()


