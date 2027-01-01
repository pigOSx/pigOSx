#!/usr/bin/python3
import math
import os
import sys
import threading
import time
import json
from pathlib import Path
import shutil
import gi
gi.require_version("Gtk","3.0")
from gi.repository import Gtk, Gdk, GLib, Pango
from engine import Cleaner, Unsafe, LABELS, VERSION

APP_ID="org.caussens.pigaspiro"

def human(n):
    n=float(n)
    for u in ("o","Ko","Mo","Go","To"):
        if n<1024 or u=="To":
            return f"{n:.0f} {u}" if n<10 and u=="o" else f"{n:.1f} {u}".replace(".",",") if u!="o" else f"{n:.0f} {u}"
        n/=1024

def label(text="",cls=None):
    l=Gtk.Label(label=text,xalign=0)
    if cls: l.get_style_context().add_class(cls)
    return l

def button(text,style=None):
    b=Gtk.Button(label=text)
    if style:b.get_style_context().add_class(style)
    return b

def card(vertical=True,spacing=8):
    b=Gtk.Box(orientation=Gtk.Orientation.VERTICAL if vertical else Gtk.Orientation.HORIZONTAL,spacing=spacing)
    b.get_style_context().add_class("module");b.set_margin_top(2);b.set_margin_bottom(2)
    return b

def circle(cr,x,y,r):
    cr.arc(x,y,r,0,2*math.pi)

class Turbine(Gtk.DrawingArea):
    def __init__(self):
        super().__init__();self.set_size_request(280,245);self.active=False;self.done=False;self.phase=0.0
        self.connect("draw",self.draw);GLib.timeout_add(45,self.tick)
    def tick(self):
        if self.active:self.phase=(self.phase+.045)%1;self.queue_draw()
        return True
    def draw(self,w,cr):
        import cairo
        width=self.get_allocated_width();height=self.get_allocated_height()
        cr.save();scale=min(width/320,height/260);cr.translate(width/2,height/2);cr.scale(scale,scale)
        # Quiet glowing ring and moving particles, independent of the desktop theme.
        for r,a in [(119,.027),(111,.055),(102,.11)]:
            cr.set_source_rgba(.15,.64,.98,a);circle(cr,0,0,r);cr.fill()
        cr.set_source_rgba(.10,.30,.42,.18);cr.save();cr.scale(1,.7);circle(cr,0,28,101);cr.fill();cr.restore()
        cr.set_source_rgb(.075,.12,.19);circle(cr,0,0,93);cr.fill()
        metal=cairo.LinearGradient(-65,-100,65,90);metal.add_color_stop_rgb(0,.82,.9,.95);metal.add_color_stop_rgb(.27,.29,.40,.48);metal.add_color_stop_rgb(.63,.08,.14,.21);metal.add_color_stop_rgb(1,.66,.82,.89)
        cr.set_source(metal);circle(cr,0,0,91);cr.fill()
        cr.set_source_rgb(.055,.105,.15);circle(cr,0,0,83);cr.fill()
        face=cairo.RadialGradient(-23,-30,4,0,0,79);face.add_color_stop_rgb(0,.31,.48,.60);face.add_color_stop_rgb(.42,.12,.25,.35);face.add_color_stop_rgb(1,.032,.075,.11)
        cr.set_source(face);circle(cr,0,0,79);cr.fill()
        # Turbine blades.
        cr.save();cr.rotate(self.phase*2*math.pi if self.active else .15)
        for k in range(7):
            cr.save();cr.rotate(k*2*math.pi/7);cr.move_to(10,-11);cr.curve_to(31,-31,65,-29,66,-6);cr.curve_to(46,-8,26,1,13,16);cr.close_path()
            cr.set_source_rgba(.30,.75,.91,.72 if self.active else .37);cr.fill();cr.restore()
        cr.restore()
        cr.set_source_rgb(.06,.14,.23);circle(cr,0,0,26);cr.fill()
        cr.set_source_rgb(.25,.91,.77) if self.done else cr.set_source_rgb(.20,.65,.99)
        cr.set_line_width(3);circle(cr,0,0,24);cr.stroke()
        # Pig-nose power badge
        cr.set_source_rgb(.80,.92,.99);cr.save();cr.scale(1,.70);circle(cr,0,0,17);cr.fill();cr.restore()
        cr.set_source_rgb(.05,.16,.22);circle(cr,-6,0,3.8);cr.fill();circle(cr,6,0,3.8);cr.fill()
        for k in range(12):
            a=k*2*math.pi/12;f=(self.phase+k/12)%1
            r=(126-31*f) if self.active else 115
            cr.set_source_rgba(.27,.86,1,(.25+.6*(1-f)) if self.active else .14)
            circle(cr,math.cos(a+f*.4)*r,math.sin(a+f*.4)*r,2.1+(k%3));cr.fill()
        cr.restore()
        return False

class Window(Gtk.ApplicationWindow):
    def __init__(self,application):
        super().__init__(application=application,title="pigAspiro · La puissance propre")
        self.set_default_size(900,690);self.set_size_request(720,580)
        try:self.set_icon_name("pigaspiro")
        except Exception:pass
        self.cleaner=None;self.report=None;self.cancel_flag=threading.Event();self.busy=False;self.generation=0;self.closing=False
        self.connect("delete-event",self.close_requested)
        css=Gtk.CssProvider()
        css.load_from_data(b"""
            .shell {padding: 20px;}
            .module {padding: 16px; border-radius: 16px; border: 1px solid alpha(@theme_fg_color,0.12); background: alpha(@theme_fg_color,0.035);}
            .hero {border-radius: 18px; padding: 18px; background: #101f30; color: #e8f5ff;}
            .hero label {color: #e8f5ff;}
            .hero .subtle {color: #a4c4d9;}
            .brand {font-size: 31px; font-weight: 800;}
            .section {font-size: 17px; font-weight: 700;}
            .metric {font-size: 38px; font-weight: 800; color: #62ddff;}
            .subtle {opacity: .82; }
            .status-text {font-weight: 600;}
            .boost {background: linear-gradient(120deg,#0676df,#145fc8);color: white;border: none;box-shadow:none;border-radius: 12px;padding: 12px 20px;font-weight: 800;}
            .boost:disabled {background: alpha(@theme_fg_color,.10);color: alpha(@theme_fg_color,.45);}
            .soft {border-radius: 10px;padding: 10px 15px;}
            progressbar trough {min-height: 7px; border-radius: 8px;}
            progressbar progress {background: #26c9d9;border-radius: 8px; border: none;}
            .protect {color: @theme_fg_color;font-weight: 600;}
        """)
        Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(),css,Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        scroll=Gtk.ScrolledWindow();scroll.set_policy(Gtk.PolicyType.NEVER,Gtk.PolicyType.AUTOMATIC);self.add(scroll)
        body=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=13);body.get_style_context().add_class("shell");scroll.add(body)
        header=Gtk.Box(spacing=10)
        name=label("pigAspiro","brand");header.pack_start(name,False,False,0)
        brand=label("●  SÉCURITÉ ACTIVE","protect");header.pack_end(brand,False,False,0)
        body.pack_start(header,False,False,0)
        hero=Gtk.Box(spacing=10);hero.get_style_context().add_class("hero");body.pack_start(hero,False,False,0)
        self.turbine=Turbine();hero.pack_start(self.turbine,False,False,0)
        hs=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=7);hs.set_valign(Gtk.Align.CENTER);hero.pack_start(hs,True,True,0)
        hs.pack_start(label("ESPACE RÉCUPÉRABLE","subtle"),False,False,0)
        self.amount=label("—","metric");hs.pack_start(self.amount,False,False,0)
        self.status=label("Préparation du diagnostic…","status-text");self.status.set_line_wrap(True);hs.pack_start(self.status,False,False,0)
        self.sub=label("Fichiers vérifiés uniquement. Aucun accès administrateur.","subtle");self.sub.set_line_wrap(True);hs.pack_start(self.sub,False,False,0)
        self.progress=Gtk.ProgressBar();hs.pack_start(self.progress,False,False,8)
        row=Gtk.Box(spacing=9);hs.pack_start(row,False,False,0)
        self.clean_button=button("◉  ASPIRER","boost");self.clean_button.set_sensitive(False);self.clean_button.connect("clicked",self.confirm_clean);row.pack_start(self.clean_button,True,True,0)
        self.stop_button=button("Arrêter","soft");self.stop_button.connect("clicked",self.stop);self.stop_button.set_sensitive(False);row.pack_start(self.stop_button,False,False,0)
        controls=Gtk.Box(spacing=12);body.pack_start(controls,False,False,0)
        controls.pack_start(label("Ancienneté minimale"),False,False,0)
        self.age=Gtk.ComboBoxText()
        for n in (7,30,90):self.age.append(str(n),f"{n} jours")
        self.age.set_active_id("30");self.age.connect("changed",lambda *_:self.begin_scan());controls.pack_start(self.age,False,False,0)
        self.rescan=button("Ré-analyser","soft");self.rescan.connect("clicked",lambda *_:self.begin_scan());controls.pack_end(self.rescan,False,False,0)
        panels=Gtk.Box(spacing=12);body.pack_start(panels,False,False,0)
        eligible=card();protected=card();panels.pack_start(eligible,True,True,0);panels.pack_start(protected,True,True,0)
        eligible.pack_start(label("Prêt pour l’aspiration","section"),False,False,0)
        self.choices={};self.counts={}
        for kind,name2 in LABELS.items():
            r=Gtk.Box(spacing=5);check=Gtk.CheckButton(label=name2);check.set_active(True);check.connect("toggled",lambda *_:self.selection());r.pack_start(check,True,True,0)
            count=label("—","subtle");r.pack_end(count,False,False,0);eligible.pack_start(r,False,False,5);self.choices[kind]=check;self.counts[kind]=count
        self.eligible_note=label("Les caches de polices doivent dater d’au moins 30 jours.","subtle");self.eligible_note.set_line_wrap(True);eligible.pack_start(self.eligible_note,False,False,0)
        protected.pack_start(label("Intouchables","section"),False,False,0)
        for t in ("✓  Documents, images et téléchargements","✓  Comptes, mots de passe et profils","✓  Système, applications et sauvegardes","✓  Corbeille, doublons et fichiers incertains"):
            q=label(t);q.set_line_wrap(True);protected.pack_start(q,False,False,1)
        self.observe=label("Autres caches : observation uniquement.","subtle");self.observe.set_line_wrap(True);body.pack_start(self.observe,False,False,0)
        self.warning=label("","subtle");self.warning.set_line_wrap(True);self.warning.set_selectable(True);body.pack_start(self.warning,False,False,0)
        GLib.idle_add(self.begin_scan)

    def close_requested(self,*_):
        if self.busy:
            self.closing=True;self.stop();self.status.set_text("Arrêt en sécurité avant fermeture…");return True
        return False
    def stop(self,*_):
        self.cancel_flag.set();self.stop_button.set_sensitive(False)
    def finish_close(self):
        if self.closing:self.destroy()
    def set_busy(self,yes):
        self.busy=yes;self.turbine.active=yes
        self.rescan.set_sensitive(not yes);self.age.set_sensitive(not yes);self.stop_button.set_sensitive(yes)
        for b in self.choices.values():b.set_sensitive(not yes)
        if yes:self.clean_button.set_sensitive(False)
        self.turbine.queue_draw()
    def begin_scan(self):
        if self.busy or self.closing:return False
        self.report=None;self.generation+=1;g=self.generation
        self.cancel_flag=threading.Event();self.set_busy(True);self.turbine.done=False
        self.amount.set_text("…");self.status.set_text("Analyse des caches connus…");self.sub.set_text("Lecture seule · aucune modification en cours")
        self.warning.set_text("");self.observe.set_text("Autres caches : observation uniquement.")
        self.progress.set_fraction(0);age=int(self.age.get_active_id())
        def progress(n):GLib.idle_add(self.scan_progress,g,n)
        def run():
            try:
                cleaner=Cleaner();report=cleaner.scan(age,self.cancel_flag.is_set,progress)
                GLib.idle_add(self.scan_finished,g,cleaner,report,None)
            except Exception as e:GLib.idle_add(self.scan_finished,g,None,None,str(e))
        threading.Thread(target=run,daemon=False).start()
        return False
    def scan_progress(self,g,n):
        if g==self.generation and self.busy:self.progress.pulse();self.sub.set_text(f"{n:,} éléments contrôlés".replace(","," "))
        return False
    def scan_finished(self,g,cleaner,report,error):
        if g!=self.generation:return False
        self.set_busy(False)
        if self.cancel_flag.is_set():
            self.status.set_text("Analyse arrêtée");self.amount.set_text("—");self.progress.set_fraction(0)
            self.sub.set_text("Relance l’analyse pour obtenir un nouveau diagnostic.")
        elif error:
            self.status.set_text("Analyse bloquée par sécurité");self.amount.set_text("—");self.warning.set_text(error)
        else:
            self.cleaner,self.report=cleaner,report
            for kind in LABELS:
                items=[c for c in report.found if c.kind==kind]
                self.counts[kind].set_text(f"{len(items)} · {human(sum(c.allocated for c in items))}")
            self.observe.set_text("Observation seule  ·  "+"  ·  ".join(f"{k} : {'≥ ' if bounded else ''}{human(size)}" for k,(size,bounded) in report.observed.items()))
            self.warning.set_text(" ".join(report.warnings+["Analyse plafonnée : seule la sélection vérifiée est proposée."] if report.limit else report.warnings))
            self.progress.set_fraction(1);self.selection()
        self.finish_close();return False
    def selected(self):
        return [c for c in self.report.found if self.choices[c.kind].get_active()] if self.report else []
    def selection(self):
        if self.busy or self.report is None:return
        entries=self.selected();amount=sum(c.allocated for c in entries)
        self.amount.set_text(human(amount));self.status.set_text("Prêt à nettoyer" if entries else "Rien à aspirer en toute confiance")
        self.sub.set_text(f"{len(entries)} fichiers vérifiés · {self.report.protected} éléments laissés intacts")
        self.clean_button.set_sensitive(bool(entries))
    def confirm_clean(self,*_):
        entries=self.selected()
        if not entries or self.busy:return
        d=Gtk.MessageDialog(transient_for=self,modal=True,message_type=Gtk.MessageType.QUESTION,buttons=Gtk.ButtonsType.NONE,text="Lancer l’aspiration sécurisée ?")
        d.format_secondary_text(f"{len(entries)} caches régénérables vérifiés ({human(sum(c.allocated for c in entries))} d’espace alloué estimé).\nIls seront supprimés définitivement. Tout fichier modifié, non reconnu ou douteux sera laissé intact.")
        d.add_button("Annuler",Gtk.ResponseType.CANCEL);d.add_button("Aspirer",Gtk.ResponseType.YES);d.set_default_response(Gtk.ResponseType.CANCEL)
        response=d.run();d.destroy()
        if response!=Gtk.ResponseType.YES:return
        self.cancel_flag=threading.Event();self.set_busy(True);self.generation+=1;g=self.generation
        self.status.set_text("Aspiration en cours…");self.progress.set_fraction(0);self.amount.set_text("0 o");self.warning.set_text("")
        age=int(self.age.get_active_id());total=len(entries)
        def progress(n,result):
            if n==total or n%10==0:GLib.idle_add(self.clean_progress,g,n,total,result.removed,result.bytes,result.skipped)
        def run():
            try:result=self.cleaner.clean(entries,age,self.cancel_flag.is_set,progress);GLib.idle_add(self.clean_finished,g,result,None)
            except Exception as e:GLib.idle_add(self.clean_finished,g,None,str(e))
        threading.Thread(target=run,daemon=False).start()
    def clean_progress(self,g,n,total,removed,bytes_,skipped):
        if g==self.generation:
            self.progress.set_fraction(n/total);self.amount.set_text(human(bytes_));self.sub.set_text(f"{removed} aspirés · {skipped} ignorés")
        return False
    def clean_finished(self,g,result,error):
        if g!=self.generation:return False
        self.report=None;self.set_busy(False);self.clean_button.set_sensitive(False)
        for count in self.counts.values():count.set_text("À ré-analyser")
        if error:self.status.set_text("Opération interrompue");self.warning.set_text(error)
        else:
            self.turbine.done=True;self.turbine.queue_draw();self.status.set_text("Aspiration arrêtée" if result.cancelled else "Mission accomplie")
            self.amount.set_text(human(result.bytes));self.sub.set_text(f"{result.removed} fichiers aspirés · {result.skipped} ignorés · espace alloué estimé")
            self.warning.set_text("\n".join(result.warnings));self.progress.set_fraction(0 if result.cancelled else 1)
        self.finish_close();return False

class App(Gtk.Application):
    def __init__(self):super().__init__(application_id=APP_ID)
    def do_activate(self):
        w=self.get_active_window()
        if not w:w=Window(self);w.show_all()
        w.present()

if __name__=="__main__":
    if "--version" in sys.argv: print("pigAspiro "+VERSION);sys.exit(0)
    if "--scan-only" in sys.argv:
        try:
            r=Cleaner().scan(observe=False)
            print(json.dumps({"eligible":len(r.found),"estimated_allocated_bytes":r.total,"protected":r.protected,"warnings":r.warnings},ensure_ascii=False));sys.exit(0)
        except (OSError,Unsafe) as e:print(str(e),file=sys.stderr);sys.exit(1)
    sys.exit(App().run(sys.argv))
