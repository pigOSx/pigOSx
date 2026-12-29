#!/usr/bin/env python3
"""pigVPN Globe Trotter – native GTK 3 desktop, no privileged application code."""
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys
import threading
import time
import webbrowser
import gi
gi.require_version('Gtk','3.0')
gi.require_version('Vte','2.91')
gi.require_foreign('cairo')
from gi.repository import Gtk, Gdk, Gio, GLib, Pango, Vte
import cairo
from backend import (VERSION, COUNTRIES, FREE, PROTON, State, Windscribe, Riseup, Nord, NMProfiles, VPNError, get_catalogue,
                     config_ok, country_from_locations, nm_profiles, check_ip, check_updates, nord_server_id, nord_country_label, nord_destination_label, nord_connect_args, load_profile_providers, save_profile_provider, provider_name)

HERE=Path(__file__).resolve().parent
ASSETS=HERE/'assets' if (HERE/'assets').exists() else HERE.parent/'assets'
SMOKE='--smoke-test' in sys.argv
DEMO='--demo' in sys.argv

DARK='''
window {background: #0e1627; color:#e7edf8;}
label {color:#e7edf8;} .muted {color:#9eafcb;} .brand {font-size:27px;font-weight:800;letter-spacing:-.7px;} .tagline {font-size:12px;color:#99b2ce;}
.shell {padding:16px;} .panel {background:#151f34;border:1px solid #293852;border-radius:20px;padding:14px;}
.hero {background:#111c32;border:1px solid #304361;border-radius:22px;padding:12px;} .section {font-size:17px;font-weight:700;}
.status-title {font-size:23px;font-weight:800;} .status-active {color:#6aefc5;} .status-caution {color:#ffcf80;} .status-off {color:#b9c9e2;} .status-error {color:#ff91ad;}
button {background:#20314a;color:#f0f3ff;border:1px solid #344a67;border-radius:11px;padding:7px 10px;box-shadow:none;text-shadow:none;}
button:hover {background:#2c4363;border-color:#7899ba;} button:disabled {background:#20283c;color:#7889a3;border-color:#27354d;}
button.country {padding:6px 9px;min-height:29px;font-weight:600;} button.country.selected {background:#4b3355;border-color:#e9a1c7;color:#ffe4f2;}
button.go {background-image:linear-gradient(110deg,#ff96c7,#cb75d5);color:#281735;font-weight:900;font-size:21px;border:0;border-radius:18px;padding:12px;min-height:42px;}
button.go:hover {background-image:linear-gradient(110deg,#ffbadb,#e1a3ed);} button.go:disabled {background:#26324b;color:#8aa0b7;}
button.stop {background-image:linear-gradient(110deg,#395b76,#2f8e93);color:white;}
button.flat-alt {background:#1b2840;border-color:#314660;} .tiny {font-size:11px;color:#a8bad4;} .pill {background:#21364c;border-radius:10px;padding:6px 9px;}
button.go label {color:#281735;font-weight:900;} button.stop label {color:#fff;} button.go:disabled label {color:#a1b5d0;}
.pigvpn-dialog, .pigvpn-dialog box, .pigvpn-dialog .dialog-vbox, .pigvpn-dialog .dialog-action-area {background-color:#18263e;color:#eef3ff;}
.pigvpn-dialog label {color:#eef3ff;} .pigvpn-dialog .muted {color:#c3d1e8;} .pigvpn-dialog .section {color:#ffd7e8;} .pigvpn-dialog button {background:#29415e;color:#fff;border:1px solid #546e8c;} .pigvpn-dialog button label {color:#fff;} .pigvpn-dialog button:disabled label {color:#91a5bd;}
.pigvpn-dialog button.suggested-action {background:#a64e86;border-color:#efb6d7;color:#fff;}
combobox button {padding:5px 8px;} entry {background:#182942;color:#f1f3fc;border:1px solid #38516d;border-radius:8px;}
'''
LIGHT='''
window {background:#f0f3fa;color:#192841;} label {color:#21314b;} .muted,.tagline,.tiny {color:#586c89;} .panel {background:#ffffff;border-color:#d5dfea;} .hero {background:#e5edf8;border-color:#c3d4e9;} .pill {background:#dce7f4;} button,button.flat-alt {background:#eaf0f9;border-color:#c5d2e3;color:#233c58;} button:hover {background:#d5e5f8;} button:disabled {background:#edf1f7;color:#9aa8bb;border-color:#dee4ee;} button.country.selected {background:#ffe5f1;color:#873567;border-color:#d77eac;} .status-active {color:#147e60;} .status-caution {color:#9b5b13;} .status-off {color:#4a6686;} .status-error {color:#a63659;} button.go {color:#371c40;} entry {background:white;color:#243651;border-color:#c5d2e3;}
'''

def label(text='', cls=None):
    w=Gtk.Label(label=text);w.set_xalign(0)
    if cls:w.get_style_context().add_class(cls)
    return w

def ell(w,max_chars=36):
    w.set_ellipsize(Pango.EllipsizeMode.END);w.set_max_width_chars(max_chars);return w

def button(text, cb, cls=None):
    b=Gtk.Button(label=text);b.connect('clicked',cb)
    if cls:b.get_style_context().add_class(cls)
    return b

def box(vertical=False, spacing=8, cls=None):
    b=Gtk.Box(orientation=Gtk.Orientation.VERTICAL if vertical else Gtk.Orientation.HORIZONTAL,spacing=spacing)
    if cls:b.get_style_context().add_class(cls)
    return b

def fill(b,w,expand=False):b.pack_start(w,expand,expand,0);return w

def centered(w):w.set_halign(Gtk.Align.CENTER);return w

# Simplified continent silhouettes, intentionally illustrative, not a geographical service.
LAND=[ [(-169,68),(-140,62),(-128,54),(-123,46),(-117,31),(-103,23),(-92,17),(-83,24),(-80,31),(-72,42),(-60,47),(-57,57),(-80,66),(-101,72),(-128,73)],
[(-82,11),(-63,10),(-46,1),(-35,-8),(-42,-22),(-56,-36),(-68,-54),(-75,-35),(-72,-15)],
[(-54,59),(-43,60),(-22,76),(-42,84),(-66,80)],
[(-11,36),(-10,45),(4,50),(20,58),(29,70),(48,69),(65,60),(82,64),(105,71),(135,55),(161,59),(177,66),(169,48),(141,42),(129,29),(112,20),(108,5),(100,12),(90,22),(77,8),(68,22),(48,30),(36,41),(23,37),(12,44)],
[(-17,35),(5,37),(25,32),(36,22),(44,11),(51,3),(40,-16),(30,-34),(15,-35),(4,-18),(-1,4),(-15,12)],
[(113,-22),(124,-15),(138,-17),(151,-25),(152,-39),(135,-43),(114,-34)],[(166,-35),(179,-43),(172,-48)]]
POINTS={'GB':(-1,52),'CH':(8,47),'US':(-98,39),'FR':(2,46),'CA':(-105,57),'DE':(10,51),'NL':(5,52),'NO':(10,63),'RO':(25,46),'HK':(114,22)}
class Globe(Gtk.DrawingArea):
    def __init__(self, owner):
        super().__init__();self.owner=owner;self.set_size_request(350,216);self.connect('draw',self.draw)
        GLib.timeout_add(45,self.tick)
    def tick(self):
        if self.get_mapped():self.queue_draw()
        return True
    def draw(self,_,cr):
        w,h=self.get_allocated_width(),self.get_allocated_height();cx,cy=w/2,h/2;rad=min(h*.43,w*.34,225);t=time.monotonic()
        active=self.owner.state.mode in ('active','caution');pending=self.owner.busy or self.owner.state.mode=='pending'
        code=self.owner.ip_country or self.owner.state.country or self.owner.selected
        longitude=POINTS.get(code,(5,0))[0] if active else (t*9)%360-180 if pending else 10
        tilt=math.radians(18);lon0=math.radians(longitude)
        def project(lon,lat):
            a,b=math.radians(lon)-lon0,math.radians(lat);x=math.cos(b)*math.sin(a); y=math.sin(b)*math.cos(tilt)-math.cos(b)*math.cos(a)*math.sin(tilt);z=math.sin(b)*math.sin(tilt)+math.cos(b)*math.cos(a)*math.cos(tilt)
            return cx+rad*x,cy-rad*y,z
        for i in range(4):
            cr.set_source_rgba(.40,.75,.93,.06);cr.set_line_width(1);cr.arc(cx,cy,rad+8+i*7,0,math.tau);cr.stroke()
        halo=cairo.RadialGradient(cx,cy,rad*.81,cx,cy,rad*1.35);halo.add_color_stop_rgba(0,.35,.72,.95,.18);halo.add_color_stop_rgba(1,.35,.72,.95,0)
        cr.set_source(halo);cr.arc(cx,cy,rad*1.35,0,math.tau);cr.fill()
        cr.save();cr.arc(cx,cy,rad,0,math.tau);cr.clip();ocean=cairo.RadialGradient(cx-rad*.35,cy-rad*.45,0,cx,cy,rad*1.2);ocean.add_color_stop_rgb(0,.21,.38,.54);ocean.add_color_stop_rgb(1,.045,.10,.20);cr.set_source(ocean);cr.paint()
        def line(points):
            open_=False
            for lon,lat in points:
                x,y,z=project(lon,lat)
                if z>=0:
                    if open_:cr.line_to(x,y)
                    else:cr.move_to(x,y);open_=True
                else:open_=False
            cr.stroke()
        cr.set_source_rgba(.48,.72,.85,.25);cr.set_line_width(.75)
        for a in range(-180,180,30):line([(a,b) for b in range(-90,91,3)])
        for b in range(-60,61,30):line([(a,b) for a in range(-180,181,4)])
        for poly in LAND:
            # Dense edge interpolation and horizon clipping; draw visible segments.
            pts=[]
            for i,(a,b) in enumerate(poly):
                c,d=poly[(i+1)%len(poly)];n=max(2,int(max(abs(c-a),abs(d-b))/3))
                pts += [(a+(c-a)*j/n,b+(d-b)*j/n) for j in range(n)]
            visible=[project(a,b) for a,b in pts if project(a,b)[2]>=0]
            if len(visible)>2:
                cr.move_to(visible[0][0],visible[0][1]);[cr.line_to(x,y) for x,y,z in visible[1:]];cr.close_path();cr.set_source_rgba(.39,.66,.72,.78);cr.fill_preserve();cr.set_source_rgba(.65,.91,.91,.34);cr.set_line_width(.8);cr.stroke()
        cr.restore();cr.set_source_rgba(.57,.82,.92,.72);cr.set_line_width(1.4);cr.arc(cx,cy,rad,0,math.tau);cr.stroke()
        cr.save();cr.translate(cx,cy);cr.rotate(-.43);cr.scale(1,.40);cr.set_source_rgba(.95,.60,.81,.76 if active or pending else .35);cr.set_line_width(3);cr.arc(0,0,rad*1.24,.15,math.tau-.22);cr.stroke();cr.restore()
        a=(t*(2.3 if pending else .55))%(math.tau);u=rad*1.24*math.cos(a);v=rad*.40*math.sin(a)*1.24;x=cx+u*math.cos(-.43)-v*math.sin(-.43);y=cy+u*math.sin(-.43)+v*math.cos(-.43)
        cr.set_source_rgba(.98,.67,.87,.20);cr.arc(x,y,10,0,math.tau);cr.fill();cr.set_source_rgb(1,.75,.90);cr.arc(x,y,3.8,0,math.tau);cr.fill()
        if active and code in POINTS:
            x,y,z=project(*POINTS[code]);pulse=5+3*(1+math.sin(t*4))
            if z>=0:
                cr.set_source_rgba(.35,1,.75,.23);cr.arc(x,y,pulse+4,0,math.tau);cr.fill();cr.set_source_rgb(.50,1,.80);cr.arc(x,y,4.4,0,math.tau);cr.fill()
        return False

class PigVPN(Gtk.Application):
    def __init__(self):
        super().__init__(application_id='org.pigosx.pigvpn'+('.Test' if SMOKE or DEMO else ''),flags=Gio.ApplicationFlags.HANDLES_COMMAND_LINE)
        self.add_main_option('tray',0,GLib.OptionFlags.NONE,GLib.OptionArg.NONE,'Afficher seulement l’indicateur',None)
        self.win=None;self.busy=False;self.setup_open=False;self.work_caption='';self.state=State('setup',detail='Accès direct sans compte.');self.selected='GB';self.source='direct';self.uuid=None;self.managed_uuid=None;self.ip_country='';self.ip='';self.locations_cache='';self.last_key=None;self.generation=0;self.light=False;self.held=False;self.quitting=False;self.wind=Windscribe();self.riseup=Riseup();self.nord=Nord();self.nm=NMProfiles();self.nord_country='best';self.nord_city='';self.nord_server='';self.nord_country_cache=[];self.profilevendor='';self.saved_vendors,self.profilelabels=([],{}) if SMOKE or DEMO else load_profile_providers();self.auto_country=False;self.auto_checked=False;self.engine_ready=SMOKE or DEMO or config_ok();self.connection_owned=False;self.nord_auth_url='';self.profile_account_url='https://account.protonvpn.com/';self.update_available=None;self.update_checking=False;self.update_checked=False;self.update_error=''
    def do_command_line(self,cmd):
        tray_only=cmd.get_options_dict().contains('tray');self.activate()
        if not tray_only or SMOKE or DEMO:self.win.show_all();self.update();self.win.present()
        return 0
    def do_activate(self):
        if self.win:return
        self.hold();self.held=True;self.build();self.create_tray();self.update()
        if SMOKE:GLib.timeout_add(450,self.smoke)
        elif DEMO:self.state=State('off',detail='Mode démonstration — aucun tunnel réseau.');self.update()
        else:
            GLib.timeout_add_seconds(5,self.poll);self.poll()
            GLib.timeout_add_seconds(35,lambda:(self.refresh_updates(),False)[1])
            GLib.timeout_add_seconds(6*3600,self.schedule_update_check)
    def build(self):
        self.win=Gtk.ApplicationWindow(application=self,title=f'pigVPN · Globe Trotter {VERSION}');self.win.set_wmclass('org.pigosx.pigvpn','org.pigosx.pigvpn');self.win.set_default_size(880,635);self.win.set_position(Gtk.WindowPosition.CENTER);self.win.connect('delete-event',self.hide)
        self.win.set_icon_from_file(str(ASSETS/'pigvpn.svg'));self.provider=Gtk.CssProvider();Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(),self.provider,Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION);self.theme()
        root=box(True,10,'shell');self.win.add(root)
        head=box(False,10);fill(root,head);fill(head,Gtk.Image.new_from_pixbuf(self.icon_pix(50)))
        brand=box(True,0);fill(brand,label('pigVPN','brand'));fill(brand,label('Globe Trotter  /  pigOSx','tagline'));fill(head,brand,True)
        self.headstatus=label('●  Hors VPN','pill');fill(head,self.headstatus)
        fill(head,button('État du moteur',self.diagnostics));fill(head,button('☀',self.toggle_theme));fill(head,button('⋯',self.about))
        body=box(False,10);fill(root,body,True)
        left=box(True,8,'panel');left.set_size_request(365,-1);left.set_hexpand(False);left.set_halign(Gtk.Align.FILL);body.pack_start(left,False,True,0);self.left=left
        fill(left,label('Où allons-nous ?', 'section'))
        tabs=box(False,6);fill(left,tabs)
        self.directtab=button('⚡  Direct',lambda *_:self.switch('direct'));self.windtab=button('🌍  Fournisseurs',self.more);self.nmtab=button('🔗  Profils',lambda *_:self.switch('nm'))
        fill(tabs,self.directtab,True);fill(tabs,self.windtab,True);fill(tabs,self.nmtab,True)
        self.deststack=Gtk.Stack();self.deststack.set_transition_type(Gtk.StackTransitionType.CROSSFADE)
        # Keep every provider action reachable on compact displays without forcing
        # the entire window to grow to the tallest provider panel.
        provider_scroll=Gtk.ScrolledWindow();provider_scroll.set_policy(Gtk.PolicyType.NEVER,Gtk.PolicyType.AUTOMATIC);provider_scroll.set_min_content_height(260);provider_scroll.set_propagate_natural_height(False);provider_scroll.add(self.deststack);fill(left,provider_scroll,True)
        direct=box(True,12);self.deststack.add_named(direct,'direct')
        fill(direct,label('✨  Embarquement immédiat','section'))
        fill(direct,label('RiseupVPN  ·  0 €  ·  sans compte','pill'))
        l=label('Une connexion pour tout le PC, sans formulaire ni abonnement. Le moteur Riseup choisit un serveur ; son réseau est plus restreint que les offres premium.','muted');l.set_line_wrap(True);l.set_max_width_chars(38);fill(direct,l)
        fill(direct,label('🌐  Destination automatique','pill'))
        l=label('Choix de pays : utilisez aussi l’icône du moteur Riseup. Pour davantage de destinations, explorez les offres avec compte.','tiny');l.set_line_wrap(True);l.set_max_width_chars(38);fill(direct,l)
        self.countrycheck=Gtk.CheckButton(label='Pays de sortie automatique');self.countrycheck.connect('toggled',self.country_toggle);fill(direct,self.countrycheck)
        fill(direct,button('Découvrir RiseupVPN',lambda *_:webbrowser.open('https://riseup.net/fr/vpn')))
        nordbox=box(True,10);self.deststack.add_named(nordbox,'nord')
        fill(nordbox,label('NordVPN  ·  abonnement personnel','pill'))
        fill(nordbox,label('Destination','muted'))
        self.norddestbtn=button('⚡  Serveur recommandé',self.choose_nord);fill(nordbox,self.norddestbtn)
        self.nord_server_label=label('Serveur actif : —','pill');self.nord_server_label.set_line_wrap(True);fill(nordbox,self.nord_server_label)
        fill(nordbox,button('Icône du fournisseur…',self.provider_tray))
        self.nord_account_label=label('État du compte : à vérifier','pill');fill(nordbox,self.nord_account_label)
        fill(nordbox,button('Ouvrir mon espace NordVPN',lambda *_:webbrowser.open('https://my.nordaccount.com/')))
        l=label('Utilisez votre abonnement existant. Identifiez-vous une fois auprès du fournisseur, puis pilotez le tunnel ici.','muted');l.set_line_wrap(True);l.set_max_width_chars(38);fill(nordbox,l)
        countrybox=box(True,7);self.deststack.add_named(countrybox,'wind')
        fill(countrybox,label('Windscribe  ·  10 pays au choix','muted'))
        grid=Gtk.Grid(column_spacing=6,row_spacing=6,column_homogeneous=True);fill(countrybox,grid)
        self.countrybuttons={}
        for i,code in enumerate(FREE):
            flag,name,*_=COUNTRIES[code];b=button(f'{flag}  {name}',lambda w,c=code:self.pick(c),'country');self.countrybuttons[code]=b;grid.attach(b,i%2,i//2,1,1);b.set_hexpand(True)
        self.best=button('⚡  Serveur le plus rapide',lambda *_:self.pick('best'),'country');fill(countrybox,self.best);self.countrybuttons['best']=self.best
        fill(countrybox,label('10 Go/mois après validation de l’e-mail.','tiny'))
        profiles=box(True,9);self.deststack.add_named(profiles,'nm');fill(profiles,label('Profils WireGuard de NetworkManager','muted'));self.profile_vendor_label=label('Fournisseur personnalisé','pill');fill(profiles,self.profile_vendor_label);fill(profiles,button('Mes fournisseurs…',self.custom_vendor_dialog))
        self.profiles=Gtk.ComboBoxText();self.profiles.connect('changed',self.profile_changed);fill(profiles,self.profiles)
        fill(profiles,button('Associer le profil sélectionné',self.associate_profile));fill(profiles,button('↻  Actualiser mes profils',self.refresh_profiles));fill(profiles,button('＋  Importer via les paramètres réseau',self.editor))
        self.profile_account_btn=button('Associer un compte / profil officiel',self.profile_account);fill(profiles,self.profile_account_btn)
        fill(profiles,button('Autres fournisseurs…',self.more))
        warning=label('Profil fourni par votre VPN : désactivez la connexion automatique. Ce mode ne dispose pas du firewall Windscribe.','muted');warning.set_line_wrap(True);warning.set_max_width_chars(40);fill(profiles,warning)
        self.provider_actions=box(False,6);fill(left,self.provider_actions)
        self.setupbtn=button('⚙  Installation',self.setup);self.loginbtn=button('Compte',self.login);fill(self.provider_actions,self.setupbtn,True);fill(self.provider_actions,self.loginbtn,True)
        right=box(True,5,'hero');right.set_hexpand(True);right.set_halign(Gtk.Align.FILL);body.pack_start(right,True,True,0)
        self.glob=Globe(self);fill(right,self.glob,True)
        self.title=centered(ell(label('Prêt à décoller ?', 'status-title'),30));fill(right,self.title)
        self.active_provider=centered(ell(label('RiseupVPN · Sans compte','pill'),48));fill(right,self.active_provider)
        self.destination=centered(ell(label('🇬🇧  Royaume-Uni','muted'),44));fill(right,self.destination)
        self.go=button('🚀  C’est parti !',self.action,'go');fill(right,self.go)
        self.detail=centered(ell(label('', 'tiny'),65));fill(right,self.detail)
        metrics=box(False,6);fill(right,metrics)
        self.protocol=ell(label('WireGuard','pill'),20);self.quota=ell(label('Quota —','pill'),28);fill(metrics,self.protocol,True);fill(metrics,self.quota,True)
        footer=box(False,8);fill(root,footer);self.iplab=ell(label('IP non vérifiée','muted'),48);fill(footer,self.iplab,True)
        self.ipbtn=button('⌖  Vérifier IP',self.verify_ip,'flat-alt');fill(footer,self.ipbtn);self.updatebtn=button('↻  Mises à jour',self.show_updates,'flat-alt');fill(footer,self.updatebtn);fill(footer,button('⚡  pigSpeed',self.speed,'flat-alt'))
        self.win.show_all();self.win.hide();self.deststack.set_visible_child_name('direct')
    def icon_pix(self,size):
        from gi.repository import GdkPixbuf
        return GdkPixbuf.Pixbuf.new_from_file_at_scale(str(ASSETS/'pigvpn.svg'),size,size,True)
    def theme(self):self.provider.load_from_data((DARK+(LIGHT if self.light else '')).encode())
    def toggle_theme(self,*_):self.light=not self.light;self.theme()
    def create_tray(self):
        if SMOKE or DEMO:return
        self.tray=Gtk.StatusIcon.new_from_file(str(ASSETS/'tray-off.svg'));self.tray.set_visible(True);self.tray.set_title('pigVPN');self.tray.connect('activate',lambda *_:self.show());self.tray.connect('popup-menu',self.tray_menu)
    def tray_menu(self,icon,button_,time_):
        menu=Gtk.Menu()
        for text,cb in [('Ouvrir pigVPN',self.show),('Déconnecter',self.disconnect),('Icônes de notification',self.provider_tray),('Quitter pigVPN',self.quit_clicked)]:
            item=Gtk.MenuItem(label=text);item.connect('activate',lambda w,f=cb:f());menu.append(item)
        menu.show_all();menu.popup(None,None,Gtk.StatusIcon.position_menu,icon,button_,time_)
    def show(self,*_):self.win.show_all();self.update();self.win.present()
    def hide(self,*_):
        if not SMOKE and not DEMO and hasattr(self,'tray') and not self.tray.is_embedded():
            if self.state.mode not in ('off','setup') or self.busy:
                self.message('VPN encore actif','Déconnectez le VPN avant de fermer : aucune zone de notification n’a été détectée.');return True
            self.quit_clicked();return True
        self.win.hide();return True
    def dialog(self,title,detail='',width=560):
        d=Gtk.Dialog(title=title,transient_for=self.win,modal=True, use_header_bar=0)
        d.get_style_context().add_class('pigvpn-dialog')
        d.set_default_size(width,-1);d.set_resizable(True)
        c=d.get_content_area();c.set_spacing(12);c.set_border_width(18)
        head=box(False,12);fill(head,Gtk.Image.new_from_pixbuf(self.icon_pix(40)))
        heading=label(title,'section');heading.set_line_wrap(True);fill(head,heading,True);fill(c,head)
        if detail:
            l=label(detail,'muted');l.set_line_wrap(True);l.set_max_width_chars(64);fill(c,l)
        return d,c
    def message(self,title,detail,question=False):
        d,c=self.dialog(title,detail)
        if question:
            d.add_button('Annuler',Gtk.ResponseType.NO);b=d.add_button('Continuer',Gtk.ResponseType.YES);b.get_style_context().add_class('suggested-action')
        else:d.add_button('OK',Gtk.ResponseType.OK)
        d.show_all();r=d.run();d.destroy();return r==Gtk.ResponseType.YES
    def pick(self,code):self.selected=code;self.update()
    def switch(self,source):
        if self.busy or self.state.mode not in ('off','setup'):return
        self.source=source;self.deststack.set_visible_child_name(source);self.ip='';self.ip_country='';self.auto_checked=False
        self.state=State('off',detail='Fournisseur sélectionné.')
        if source=='nm':self.refresh_profiles()
        self.poll()
        self.update()
    def refresh_profiles(self,*_):
        if SMOKE or DEMO:return
        try:items=nm_profiles()
        except VPNError as e:self.message('Profils indisponibles',str(e));return
        old=self.uuid;self.profiles.remove_all();visible=[]
        for uuid,name in items:
            vendor=self.profilelabels.get(uuid,'')
            if self.profilevendor and vendor and vendor!=self.profilevendor:continue
            self.profiles.append(uuid,name+(' · '+vendor if vendor else ' · non associé'));visible.append(uuid)
        if visible:
            if not old or not self.profiles.set_active_id(old):self.profiles.set_active(0)
        else:self.uuid=None
        self.update()
    def profile_changed(self,w):self.uuid=w.get_active_id();self.update()
    def custom_vendor_dialog(self,*_):
        if SMOKE or DEMO or self.busy or self.setup_open:return
        if self.state.mode not in ('off','setup'):self.message('Tunnel actif','Déconnectez le tunnel avant de changer de fournisseur.');return
        d,c=self.dialog('Mes fournisseurs','Ajoutez un fournisseur, même absent du catalogue. Téléchargez ses profils WireGuard officiels, importez-les dans le gestionnaire réseau, puis associez un profil à son nom. pigVPN ne simule pas de moteur ni d’authentification.')
        choose=Gtk.ComboBoxText()
        for name in self.saved_vendors:choose.append(name,name)
        if self.saved_vendors:choose.set_active(0)
        fill(c,label('Fournisseurs enregistrés','section'));fill(c,choose)
        entry=Gtk.Entry();entry.set_placeholder_text('Nom du nouveau fournisseur');fill(c,entry)
        d.add_button('Annuler',0);use=d.add_button('Utiliser',1);use.set_sensitive(bool(self.saved_vendors));d.add_button('Ajouter',2)
        self.setup_open=True;d.show_all();r=d.run();name=entry.get_text() if r==2 else choose.get_active_id();d.destroy();self.setup_open=False
        if r not in (1,2) or not name:return
        try:
            if r==2:name=save_profile_provider(name)
        except (OSError,VPNError) as e:self.message('Fournisseur non enregistré',str(e));return
        self.saved_vendors,self.profilelabels=load_profile_providers()
        self.profilevendor=name;self.profile_account_url=''
        if self.source!='nm':self.switch('nm')
        else:self.refresh_profiles();self.update()
        if r==2:self.message('Fournisseur ajouté',name+' apparaît désormais dans Mes fournisseurs. Importez un profil WireGuard officiel puis associez-le à ce fournisseur.')
    def associate_profile(self,*_):
        if SMOKE or DEMO or self.busy or self.state.mode not in ('off','setup'):return
        if not self.profilevendor:self.custom_vendor_dialog();return
        if not self.uuid:self.message('Aucun profil','Importez d’abord un profil WireGuard officiel.');return
        if not self.message('Associer ce profil ?', 'Associer le profil réseau sélectionné au fournisseur déclaré '+self.profilevendor+' ?',True):return
        try:
            save_profile_provider(self.profilevendor,self.uuid)
            self.saved_vendors,self.profilelabels=load_profile_providers()
        except (OSError,VPNError) as e:self.message('Association non enregistrée',str(e));return
        self.refresh_profiles();self.update()
    def editor(self,*_):
        if SMOKE or DEMO:return
        self.message('Ajouter un profil officiel','Téléchargez un fichier WireGuard auprès de votre fournisseur (Proton VPN, par exemple). Importez-le dans les paramètres réseau et désactivez la connexion automatique. Revenez ensuite dans pigVPN et actualisez les profils. Un profil importé peut être immédiatement activé : déconnectez-le avant de le sélectionner ici.')
        try:subprocess.Popen(['nm-connection-editor'])
        except OSError:self.message('Paramètres réseau','Ouvrez les paramètres réseau de Cinnamon pour importer le fichier.')
    def profile_account(self,*_):
        if SMOKE or DEMO or self.busy:return
        vendor=self.profilevendor or 'votre fournisseur VPN'
        d,c=self.dialog('Associer '+vendor,'Identifiez-vous dans l’espace officiel, téléchargez un profil WireGuard autorisé par votre offre, puis importez-le dans le gestionnaire de connexions. Les clés restent gérées par NetworkManager.')
        d.add_button('Fermer',0)
        if self.profile_account_url:d.add_button('Espace officiel',1)
        d.add_button('Importer / gérer mes profils',2);d.add_button('Actualiser',3)
        self.setup_open=True;d.show_all();r=d.run();d.destroy();self.setup_open=False
        if r==1 and self.profile_account_url:webbrowser.open(self.profile_account_url)
        if r==2:self.editor()
        if r==3:self.refresh_profiles()
    def country_toggle(self,w):
        if w.get_active() and not (SMOKE or DEMO):
            if not self.message('Détecter automatiquement le pays ?', 'Une requête HTTPS vers ipwho.is sera envoyée après la connexion. Le service verra votre IP de sortie ; pigVPN ne la conservera pas sur disque.',True):
                w.set_active(False);return
        self.auto_country=w.get_active();self.auto_checked=False
    def choose_nord(self,*_):
        if SMOKE or DEMO or self.busy or self.setup_open:return
        if self.state.mode not in ('off','active','caution'):return
        d,c=self.dialog('Choisir un serveur NordVPN','Sélectionnez le pays et, si vous le souhaitez, une ville. Le meilleur serveur de cette destination est choisi par NordVPN.',560)
        country=Gtk.ComboBoxText();city=Gtk.ComboBoxText();entry=Gtk.Entry()
        entry.set_placeholder_text('Ex. fr123 ou uk715 (facultatif)')
        fill(c,label('Pays','section'));fill(c,country)
        fill(c,label('Ville','section'));fill(c,city)
        fill(c,label('Serveur précis','section'));fill(c,entry)
        helptext=label('Un identifiant de serveur renseigné a priorité sur le pays et la ville.','tiny');helptext.set_line_wrap(True);fill(c,helptext)
        info=label('Chargement du catalogue NordVPN…','muted');info.set_line_wrap(True);fill(c,info)
        d.add_button('Annuler',0);d.add_button('Utiliser cette destination',1)
        alive={'value':True,'generation':0}
        def populate_countries(rows):
            old=country.get_active_id() or self.nord_country
            country.remove_all();country.append('best','⚡  Serveur recommandé')
            for item in rows:country.append(item,nord_country_label(item))
            if not country.set_active_id(old):
                alias=next((x for x in rows if nord_country_label(x)==nord_country_label(old)),None)
                if not country.set_active_id(alias or 'best'):country.set_active(0)
        def cities_done(gen,rows,error):
            if not alive['value'] or gen!=alive['generation']:return False
            city.remove_all();city.append('','Meilleur serveur de ce pays')
            for item in rows:city.append(item,item.replace('_',' '))
            if not city.set_active_id(self.nord_city if country.get_active_id()==self.nord_country else ''):city.set_active(0)
            city.set_sensitive(bool(rows));info.set_text(error or ('Villes proposées par le moteur NordVPN.' if rows else 'Choix automatique dans le pays.'))
            return False
        def country_changed(*_):
            if not alive['value']:return
            alive['generation']+=1;gen=alive['generation'];target=country.get_active_id()
            city.remove_all();city.append('','Meilleur serveur de ce pays');city.set_active(0);city.set_sensitive(False)
            if not target or target=='best':info.set_text('Le serveur recommandé sera choisi automatiquement.');return
            info.set_text('Recherche des villes…')
            def worker():
                try:rows=self.nord.cities(target);error=''
                except VPNError as e:rows=[];error=str(e)
                GLib.idle_add(cities_done,gen,rows,error)
            threading.Thread(target=worker,daemon=True).start()
        def countries_done(rows,error):
            if not alive['value']:return False
            if rows:self.nord_country_cache=rows;populate_countries(rows)
            else:info.set_text(error+' Pays habituels disponibles en secours ; liste non confirmée.')
            return False
        populate_countries(self.nord_country_cache or list(COUNTRIES))
        country.connect('changed',country_changed)
        country_changed();entry.set_text(self.nord_server)
        self.setup_open=True;d.show_all()
        def worker():
            try:rows=self.nord.countries();error=''
            except VPNError as e:rows=[];error=str(e)
            GLib.idle_add(countries_done,rows,error)
        threading.Thread(target=worker,daemon=True).start()
        r=d.run()
        target=country.get_active_id() or 'best';selected_city=city.get_active_id() or '';server=entry.get_text().strip()
        alive['value']=False;d.destroy();self.setup_open=False
        if r!=1:return
        try:
            if server:server=nord_server_id(server)
            nord_connect_args(target,selected_city,server)
        except VPNError as e:self.message('Serveur non valide',str(e));return
        if self.state.mode in ('active','caution'):
            if not self.message('Changer de serveur maintenant ?', 'Le tunnel actuel sera déconnecté puis reconnecté. Sans kill switch, du trafic pourrait passer en direct pendant cette transition. Continuer ?',True):return
            self.nord_country,self.nord_city,self.nord_server=target,selected_city,server
            self.work(lambda:self.nord.change_server(target,selected_city,server),'Changement de serveur NordVPN…')
        else:
            self.nord_country,self.nord_city,self.nord_server=target,selected_city,server
            self.update()
    def provider_tray(self,*_):
        if SMOKE or DEMO or self.busy or self.setup_open:return
        d,c=self.dialog('Icônes de notification','pigVPN conserve sa propre icône dans Cinnamon. NordVPN permet de masquer son icône sans arrêter son moteur. Windscribe CLI et les profils WireGuard n’ajoutent pas d’indicateur de fournisseur dédié. Pour RiseupVPN, le contrôle du masquage n’est pas confirmé : son indicateur reste disponible pour la sécurité.')
        d.add_button('Fermer',0)
        if self.nord.available():
            d.add_button('Afficher NordVPN',1);d.add_button('Masquer NordVPN',2)
        d.show_all();r=d.run();d.destroy()
        if r in (1,2):
            def done(visible):
                self.message('Indicateur NordVPN','Icône fournisseur '+('affichée' if visible else 'masquée')+' selon NordVPN. Le moteur VPN n’a pas été arrêté.')
            self.work(lambda:self.nord.set_tray(r==1),'Réglage de l’indicateur NordVPN…',done)
    def more(self,*_):
        if self.busy or self.state.mode not in ('off','setup'):return
        d,c=self.dialog('Votre passeport VPN',width=570)
        d.add_button('Fermer',Gtk.ResponseType.CLOSE);d.add_button('Mes fournisseurs…',43)
        tabs=Gtk.ComboBoxText();tabs.append('free','🌱 Gratuit avec compte');tabs.append('premium','👑 Abonnements premium');tabs.set_active(0);fill(c,tabs)
        chooser=Gtk.ComboBoxText();fill(c,chooser)
        desc=label('','muted');desc.set_line_wrap(True);desc.set_max_width_chars(56);fill(c,desc)
        stamp=label('','tiny');fill(c,stamp)
        actions=box(False,6);fill(c,actions)
        def selected():return next((r for r in data['providers'] if r['id']==chooser.get_active_id()),None)
        def link(k):
            row=selected()
            if row:webbrowser.open(row[k])
        fill(actions,button('Créer un compte',lambda *_:link('signup')),True)
        fill(actions,button('Mon espace',lambda *_:link('account')),True)
        fill(actions,button('Guide Linux',lambda *_:link('linux')),True)
        use=button('Utiliser dans pigVPN',lambda *_:d.response(42),'go');fill(c,use)
        data=get_catalogue()
        def detail(*_):
            row=selected()
            if row:
                methods={'wind':'Pilotage du CLI Windscribe · destinations gratuites intégrées.', 'nord':'Pilotage direct du CLI NordVPN.', 'nm':'Pilotage via votre profil WireGuard officiel importé.', 'guide':'Guide uniquement · pilotage non disponible.'}
                desc.set_text(row['note']+'\n\n'+methods[row['method']]);use.set_sensitive(row['method']!='guide')
            else:desc.set_text('Aucun fournisseur disponible.');use.set_sensitive(False)
        def populate(*_):
            old=chooser.get_active_id();chooser.remove_all()
            for row in data['providers']:
                if tabs.get_active_id() in row['tiers']:chooser.append(row['id'],row['name'])
            if not old or not chooser.set_active_id(old):chooser.set_active(0)
            stamp.set_text('Offres vérifiées : '+data['reviewed']);detail()
        def loaded(obj):
            nonlocal data
            if d.get_visible():data=obj;populate()
            return False
        chooser.connect('changed',detail);tabs.connect('changed',populate);populate()
        self.setup_open=True;d.show_all()
        if not (SMOKE or DEMO):threading.Thread(target=lambda:GLib.idle_add(loaded,get_catalogue(refresh=True)),daemon=True).start()
        r=d.run();row=selected();d.hide();d.destroy();self.setup_open=False
        if r==43:self.custom_vendor_dialog();return
        if r==42 and row and row['method']!='guide':
            if row['method']=='nm':
                self.profilevendor=row['name'];self.profile_account_url=row['account'];self.switch('nm')
                if self.message('Relier '+row['name'], '1. Ouvrez votre espace et téléchargez un fichier WireGuard officiel.\n2. Importez-le dans les paramètres réseau, désactivez la connexion automatique.\n3. Choisissez ce profil dans pigVPN.\nVoulez-vous ouvrir votre espace maintenant ?',True):webbrowser.open(row['account'])
            else:self.switch(row['method'])
    def terminal(self,args,title,description,auto_close=False):
        # A local PTY owned by this window, no launch through a desktop terminal.
        # Never read, save, or send terminal contents (password / MFA stay with the official CLI).
        d,c=self.dialog(title,description,680);d.set_default_size(680,460)
        terminal=Vte.Terminal();terminal.set_size(75,13);terminal.set_scrollback_lines(200)
        terminal.set_font(Pango.FontDescription.from_string('Monospace 11'))
        fg=Gdk.RGBA();fg.parse('#e9f1fb');bg=Gdk.RGBA();bg.parse('#0c1424');terminal.set_color_foreground(fg);terminal.set_color_background(bg)
        terminal.set_size_request(500,245)
        frame=Gtk.ScrolledWindow();frame.set_policy(Gtk.PolicyType.NEVER,Gtk.PolicyType.AUTOMATIC);frame.add(terminal);fill(c,frame,True)
        status=label('En cours… La sortie du programme reste visible ici.','muted');status.set_line_wrap(True);fill(c,status)
        close=d.add_button('Fermer',Gtk.ResponseType.CLOSE);close.set_sensitive(False)
        result={'code':None};self.setup_open=True
        def complete(code):
            if result['code'] is not None:return
            result['code']=code;status.set_text('✓ Commande terminée.' if code==0 else f'⚠ Commande interrompue (code {code}). Lisez le message ci-dessus.');close.set_sensitive(True)
            if auto_close:d.response(Gtk.ResponseType.CLOSE)
        def exited(_terminal,wait_status):
            try:code=os.waitstatus_to_exitcode(wait_status)
            except ValueError:code=1
            complete(code)
        def delete(*_):return result['code'] is None
        def timeout():
            if result['code'] is None:complete(125)
            return False
        terminal.connect('child-exited',exited);d.connect('delete-event',delete);d.show_all();terminal.grab_focus()
        # spawn_sync returns after launching the child; the child continues asynchronously in the PTY.
        try:
            launched,pid=terminal.spawn_sync(Vte.PtyFlags.DEFAULT,str(Path.home()),args,None,GLib.SpawnFlags.SEARCH_PATH,None,None,None)
            if not launched:complete(126)
        except (GLib.Error,TypeError) as e:
            status.set_text('Impossible d’ouvrir le programme : '+str(e)[:250]);result['code']=126;close.set_sensitive(True)
            if auto_close:d.destroy();self.setup_open=False;return 126
        timeout_id=GLib.timeout_add_seconds(8,timeout) if auto_close else None
        if not auto_close or result['code'] is None:
            while True:
                d.run()
                if result['code'] is not None:break
        if timeout_id and result['code']!=125:GLib.source_remove(timeout_id)
        d.destroy();self.setup_open=False
        return result['code'] if result['code'] is not None else 130
    def prepare_now(self):
        def prep():
            from backend import external_tunnels
            found=external_tunnels()
            if found:raise VPNError('Un autre tunnel est actif ('+', '.join(found)+'). Déconnectez-le avant la préparation de pigVPN.')
            return self.wind.prepare()
        self.work(prep,'Préparation du mode session…',self.prepared)
    def setup(self,*_):
        if SMOKE or DEMO or self.busy or self.setup_open:return
        if self.source=='direct':
            if not self.riseup.available():
                rc=self.terminal(['sudo','apt','install','riseup-vpn'],'Installer RiseupVPN','Paquet signé de votre distribution. Aucun compte n’est demandé ; aucune connexion lancée.')
                if rc!=0 or not self.riseup.available():self.message('Installation non confirmée','Consultez la console. Le paquet riseup-vpn doit être disponible dans APT.');return
            self.poll();return
        if self.source=='nord':
            if not self.nord.available():
                webbrowser.open('https://nordvpn.com/fr/download/linux/');self.message('Installer NordVPN','Installez le client officiel, puis revenez ici et cliquez sur Compte.');return
            if self.state.login!='logged in':self.login();return
            if self.message('Mode session NordVPN','Désactiver la connexion automatique de NordVPN pour que le PC redémarre sans tunnel. Les autres paramètres sont conservés.',True):self.work(self.nord.prepare,'Préparation du mode session…')
            return
        if not self.wind.available():
            if not self.message('Installer le moteur gratuit','Windscribe CLI est nécessaire pour établir le tunnel. Le paquet officiel sera téléchargé en HTTPS. Une console intégrée affichera la progression et demandera le mot de passe système si nécessaire. Ensuite, pigVPN préparera le mode session sans lancer de connexion. Déconnectez NordVPN ou tout autre VPN avant de continuer.',True):return
            rc=self.terminal(['/bin/sh',str(HERE/'setup-windscribe.sh')],'Installation · Windscribe','Confirmez l’installation d’APT si elle est demandée. Le mot de passe Linux ne s’affiche pas pendant la saisie : c’est normal.')
            if rc==0 and self.wind.available():self.prepare_now()
            else:
                self.set_state(State('setup',detail='Installation du moteur non confirmée. Réessayez ou consultez les messages affichés.'))
                self.message('Moteur non installé','L’installation n’a pas abouti. Réessayez via Installation ou utilisez le paquet officiel de Windscribe.')
            return
        if self.message('Mode session pigOSx','pigVPN sauvegarde les préférences Windscribe et désactive la connexion automatique, le split tunneling et le partage proxy. Le DNS du fournisseur et le firewall automatique sont utilisés. Un VPN déjà actif ou un firewall permanent ne seront pas modifiés.',True):self.prepare_now()
    def prepared(self,state):
        self.engine_ready=True;self.set_state(state)
        if state.mode=='off' and state.login.lower()!='logged in':
            self.login()
        elif state.mode=='unknown':
            self.message('Windscribe prêt, état non confirmé','La configuration de session est écrite, mais le moteur n’a pas encore répondu avec un état exploitable. Cliquez sur État du moteur ou sur Compte pour poursuivre.')
    def nord_privacy(self):
        d,c=self.dialog('Confidentialité NordVPN','NordVPN propose de partager des données limitées sur les performances de son application. Ce choix est indépendant du trafic VPN. Aucun identifiant ne transite par pigVPN.')
        d.add_button('Annuler',0)
        d.add_button('Données essentielles uniquement',1)
        d.add_button('Partager les diagnostics',2)
        self.setup_open=True;d.show_all();r=d.run();d.destroy();self.setup_open=False
        return None if r not in (1,2) else r==2
    def nord_login_done(self,url):
        if not url:self.nord_auth_url='';self.poll();return
        self.nord_auth_url=url
        try:Gio.AppInfo.launch_default_for_uri(url,None)
        except GLib.Error:
            self.message('Navigateur indisponible','Cliquez sur Compte pour rouvrir le lien auprès de NordVPN.')
        self.set_state(State('off',login='logged out',detail='Identification en cours dans le navigateur. Retournez ici ensuite.'))
        self.message('Identification NordVPN','Identifiez-vous sur le site officiel dans votre navigateur, puis autorisez le retour à l’application NordVPN. pigVPN détectera le compte sans saisir ni conserver votre mot de passe.')
        self.poll()
    def nord_login(self):
        if not self.nord.available():self.setup();return
        if self.state.mode not in ('off','setup','unknown'):return
        if self.state.login=='subscription':
            self.message('Abonnement NordVPN','Vérifiez votre abonnement dans votre espace officiel.');webbrowser.open('https://my.nordaccount.com/');return
        if self.state.login=='logged in':
            d,c=self.dialog('Compte NordVPN','Votre compte est identifié. Vous pouvez gérer le consentement, ouvrir votre compte ou le retirer de ce PC. Aucun identifiant affiché ni conservé par pigVPN.')
            d.add_button('Fermer',0);d.add_button('Confidentialité',1);d.add_button('Espace officiel',2);d.add_button('Retirer le compte',3)
            self.setup_open=True;d.show_all();r=d.run();d.destroy();self.setup_open=False
            if r==1:
                allow=self.nord_privacy()
                if allow is not None:self.work(lambda:(self.nord.set_analytics(allow),self.nord.status())[1],'Confidentialité NordVPN…')
            if r==2:webbrowser.open('https://my.nordaccount.com/')
            if r==3 and self.message('Retirer le compte ?', 'Votre abonnement ne sera pas annulé. Vous devrez vous identifier à nouveau sur ce PC.',True):
                self.nord_auth_url='';self.work(self.nord.logout,'Retrait du compte…')
            return
        if self.nord_auth_url:
            d,c=self.dialog('Identification NordVPN','Si vous avez terminé dans le navigateur, vérifiez le compte. Sinon, rouvrez le lien ou recommencez si le lien a expiré.')
            d.add_button('Fermer',0);d.add_button('Vérifier mon compte',1);d.add_button('Rouvrir le lien',2);d.add_button('Recommencer',3)
            self.setup_open=True;d.show_all();r=d.run();d.destroy();self.setup_open=False
            if r==1:self.work(self.nord.status,'Vérification du compte…');return
            if r==2:
                try:Gio.AppInfo.launch_default_for_uri(self.nord_auth_url,None)
                except GLib.Error:self.message('Navigateur indisponible','Vérifiez que votre navigateur par défaut fonctionne.')
                return
            if r!=3:return
            self.nord_auth_url=''
        allow=self.nord_privacy()
        if allow is not None:self.work(lambda:self.nord.begin_login(allow),'Préparation de l’identification…',self.nord_login_done)
    def login(self,*_):
        if SMOKE or DEMO or self.setup_open or self.busy:return
        if self.source=='nord':self.nord_login();return
        if self.source=='nm':self.profile_account();return
        if self.source!='wind':return
        if not self.wind.available() or not config_ok():self.setup();return
        d,c=self.dialog('Compte Windscribe','Comptes gratuits et payants : saisissez vos identifiants. Ils sont transmis uniquement au client Windscribe local, sans fichier ni journal pigVPN.')
        user=Gtk.Entry();user.set_placeholder_text('Nom d’utilisateur Windscribe');fill(c,user)
        password=Gtk.Entry();password.set_visibility(False);password.set_input_purpose(Gtk.InputPurpose.PASSWORD);password.set_placeholder_text('Mot de passe');fill(c,password)
        code=Gtk.Entry();code.set_visibility(False);code.set_placeholder_text('Code 2FA (si activé)');fill(c,code)
        d.add_button('Fermer',0);d.add_button('Créer un compte',1);d.add_button('Me connecter',2)
        self.setup_open=True;d.show_all();r=d.run()
        credentials=(user.get_text(),password.get_text(),code.get_text()) if r==2 else None
        password.set_text('');code.set_text('');user.set_text('');d.destroy();self.setup_open=False
        if r==1:webbrowser.open('https://windscribe.com/signup')
        if credentials:self.work(lambda:self.wind.login(*credentials),'Identification Windscribe…')
    def diagnostics(self,*_):
        if SMOKE or DEMO or self.busy or self.setup_open:return
        def display(st):
            self.set_state(st)
            self.message('État du moteur',st.detail+'\n\nÉtat du tunnel : '+{'off':'Déconnecté','caution':'À vérifier','active':'Actif','pending':'En cours','setup':'À préparer','unknown':'Inconnu'}.get(st.mode,st.mode))
        if self.source=='nord':self.work(self.nord.status,'Diagnostic NordVPN…',display)
        elif self.source=='wind':
            if not self.wind.available() or not config_ok():self.setup();return
            self.work(self.wind.status,'Diagnostic Windscribe…',display)
        elif self.source=='direct':self.work(self.riseup.status,'Diagnostic RiseupVPN…',display)
        elif self.managed_uuid:self.work(lambda:self.nm.status(self.managed_uuid),'Diagnostic WireGuard…',display)
        else:self.message('État du moteur','Aucun profil WireGuard sélectionné.')
    def work(self,fn,caption,done=None,quiet=False):
        if self.busy or self.setup_open:return
        self.busy=True;self.generation+=1;self.work_caption=caption if not quiet else ''
        self.update()
        def worker():
            try:value=fn();error=None
            except Exception as e:value=None;error=str(e) if isinstance(e,VPNError) else 'Erreur du moteur : '+type(e).__name__
            GLib.idle_add(self.finish,value,error,done,quiet)
        threading.Thread(target=worker,daemon=True).start()
    def finish(self,value,error,done,quiet):
        self.busy=False;self.work_caption=''
        if error:
            if done!=self.auto_ip:self.set_state(State('unknown',detail=error));self.ip='';self.ip_country=''
            if not quiet:self.message('Opération non confirmée',error)
            if self.source=='nord' and not quiet:GLib.timeout_add(100,lambda:(self.poll(),False)[1])
        elif done:done(value)
        elif isinstance(value,State):self.set_state(value)
        self.update()
        if self.source=='direct' and self.auto_country and not self.auto_checked and self.state.mode=='caution' and not self.busy and not error:
            self.auto_checked=True;self.work(check_ip,'Détection du pays…',self.auto_ip,quiet=True)
        return False
    def auto_ip(self,value):
        self.ip,self.ip_country,_=value;self.update()
    def set_state(self,state):
        key=(state.mode,state.location,state.protocol,self.source)
        if key!=self.last_key:self.ip='';self.ip_country='';self.last_key=key
        self.state=state
        if self.source=='nord' and state.login=='logged in':self.nord_auth_url=''
        self.update()
    def direct_status(self):
        st=self.riseup.status()
        if st.mode in ('off','setup') and not self.riseup.process:
            try:
                from backend import external_tunnels
                if external_tunnels():
                    if self.nord.available():
                        nord=self.nord.status()
                        if nord.mode in ('active','caution'):return ('nord',nord)
                    if self.wind.available() and config_ok():
                        wind=self.wind.status()
                        if wind.mode in ('active','caution') and wind.location:return ('wind',wind)
            except VPNError:pass
        return ('direct',st)
    def direct_status_done(self,value):
        source,state=value
        if source!='direct':
            self.source=source;self.deststack.set_visible_child_name(source)
        self.set_state(state)
    def poll(self):
        if self.busy or self.setup_open or SMOKE or DEMO:return True
        if self.source=='direct':
            self.work(self.direct_status,'',self.direct_status_done,quiet=True)
        elif self.source=='nord':
            self.work(self.nord.status,'',quiet=True)
        elif self.source=='wind':
            if not self.wind.available():self.set_state(State('setup',detail='Installer le moteur officiel Windscribe.'));return True
            if not config_ok():self.set_state(State('setup' if not self.connection_owned else 'unknown',detail='Préférences session à préparer ou modifiées.'));return True
            def status():
                from dataclasses import replace
                s=self.wind.status()
                if s.location:
                    if not self.locations_cache:
                        try:self.locations_cache=self.wind.locations()
                        except VPNError:pass
                    code=country_from_locations(s.location,self.locations_cache)
                    if code:s=replace(s,country=code)
                return s
            self.work(status,'',quiet=True)
        elif self.managed_uuid:self.work(lambda:self.nm.status(self.managed_uuid),'',quiet=True)
        else:self.set_state(State('off',detail='Choisissez un profil officiel.'))
        return True
    def action(self,*_):
        if self.busy:return
        if SMOKE or DEMO:
            self.set_state(State('off',detail='Simulation terminée.') if self.state.mode=='active' else State('active','London - Demo','WireGuard','On','0 / 10 Go','Logged in','Simulation uniquement : aucun trafic.', 'GB'));return
        if self.state.mode in ('active','caution','pending'):
            self.disconnect();return
        if self.state.mode=='unknown':
            if self.source in ('wind','nord'):self.diagnostics()
            else:self.disconnect()
            return
        if self.source=='direct':
            if not self.riseup.available():self.setup();return
            self.auto_checked=False;self.work(self.riseup.connect,'Ouverture de RiseupVPN…')
        elif self.source=='nord':
            if not self.nord.available():self.setup();return
            if self.state.login!='logged in':self.login();return
            def nord_connect():
                self.nord.prepare()
                return self.nord.connect(self.nord_country,self.nord_city,self.nord_server)
            self.work(nord_connect,'Connexion NordVPN…')
        elif self.source=='wind':
            if not self.wind.available() or not config_ok():self.setup();return
            if self.state.login.lower()!='logged in':self.login();return
            self.connection_owned=True;self.set_state(State('pending',detail='Ouverture du tunnel WireGuard…'))
            self.work(lambda:self.wind.connect(self.selected),'Connexion…',self.connected)
        elif self.uuid:
            uuid=self.uuid
            if not self.message('Connecter ce profil ?', 'Le trafic sera acheminé par les routes du profil. pigVPN vérifiera plusieurs routes IPv4/IPv6 après ouverture, mais ce mode ne dispose pas de kill switch intégré. En cas de coupure, Internet peut repasser en direct. Continuer ?',True):return
            if self.profilevendor and uuid not in self.profilelabels:
                try:
                    save_profile_provider(self.profilevendor,uuid);self.saved_vendors,self.profilelabels=load_profile_providers()
                except (OSError,VPNError) as e:self.message('Association non enregistrée',str(e));return
            self.managed_uuid=uuid;self.set_state(State('pending',detail='Ouverture du profil…'));self.work(lambda:self.nm.connect(uuid),'Connexion…')
        else:self.message('Aucun profil','Importez d’abord un profil WireGuard autorisé par votre fournisseur.')
    def connected(self,state):
        self.locations_cache='';self.set_state(state);GLib.timeout_add(250,lambda:(self.poll(),False)[1])
    def disconnect(self,*_):
        if self.busy or SMOKE or DEMO:return
        if self.source=='direct':self.work(self.riseup.disconnect,'Fermeture de RiseupVPN…',self.disconnected)
        elif self.source=='nord' and self.nord.available():self.work(self.nord.disconnect,'Fermeture de NordVPN…',self.disconnected)
        elif self.source=='wind' and self.wind.available():
            if not config_ok() and not self.connection_owned:self.message('Moteur non préparé','Utilisez le client officiel pour déconnecter un VPN déjà actif.');return
            self.work(self.wind.disconnect,'Fermeture du tunnel…',self.disconnected)
        elif self.managed_uuid:self.work(lambda:self.nm.disconnect(self.managed_uuid),'Fermeture…',self.disconnected)
    def disconnected(self,state):
        self.set_state(state)
        if state.mode=='off':self.connection_owned=False;self.managed_uuid=None
        if self.quitting and state.mode=='off':self.quit()
        elif self.quitting:self.quitting=False;self.message('Vérification nécessaire','Le moteur n’a pas confirmé le retour au réseau normal. pigVPN reste ouvert.')
    def verify_ip(self,*_):
        if SMOKE or DEMO or self.busy:return
        if not self.message('Vérifier l’IP publique ?', 'Une requête HTTPS sera envoyée à ipwho.is, qui verra l’adresse de sortie de votre connexion. Le résultat reste en mémoire. Ce contrôle ne remplace pas un audit de fuites DNS/IPv6.',True):return
        def done(value):
            self.ip,self.ip_country,name=value;self.update()
        self.work(check_ip,'Vérification de la sortie…',done)
    def schedule_update_check(self):
        self.refresh_updates()
        return True
    def refresh_updates(self):
        if SMOKE or DEMO or self.update_checking:return
        self.update_checking=True
        def worker():
            try:result=check_updates();error=''
            except VPNError as e:result=None;error=str(e)
            GLib.idle_add(self.finish_updates,result,error)
        threading.Thread(target=worker,daemon=True).start()
    def finish_updates(self,result,error):
        self.update_checking=False;self.update_checked=True;self.update_error=error
        if not error:self.update_available=result
        self.updatebtn.set_label('↻  '+self.update_available[0]+' disponible' if self.update_available else '↻  Mises à jour')
        self.updatebtn.set_tooltip_text(error or 'Catalogue commun pigOSx : vérification automatique toutes les 6 heures.')
        return False
    def show_updates(self,*_):
        if SMOKE or DEMO:return
        text='Version installée : '+VERSION+'\n'
        if self.update_available:
            version,channel=self.update_available
            text+='Nouvelle version '+('pilote' if channel=='pilot' else 'stable')+' : '+version+'\n'
        elif self.update_error:text+=self.update_error+'\n'
        elif self.update_checked:text+='Aucune version plus récente annoncée dans le catalogue.\n'
        else:text+='Recherche des versions en cours ou non terminée.\n'
        text+='Le catalogue est consulté automatiquement. Les mises à jour stables passent par le gestionnaire de mises à jour de Linux Mint et un dépôt APT pigOSx signé. Les pilotes doivent être installés volontairement, VPN déconnecté.'
        d,c=self.dialog('Versions et mises à jour',text)
        d.add_button('Fermer',0);d.add_button('Actualiser',1);d.add_button('Paquets pilotes',2);d.add_button('Gestionnaire Mint',3)
        d.show_all();r=d.run();d.destroy()
        if r==1:self.refresh_updates()
        if r==2:webbrowser.open('https://github.com/pigOSx/pigOSx/tree/main/pigvpn/pilot')
        if r==3:
            try:subprocess.Popen(['mintupdate'],start_new_session=True)
            except OSError:self.message('Gestionnaire de mises à jour','Ouvrez le gestionnaire de mises à jour depuis Cinnamon.')
    def speed(self,*_):
        if SMOKE or DEMO:return
        p=shutil.which('pigspeed') or str(Path.home()/'.local/bin/pigspeed')
        if not os.path.isfile(p):self.message('pigSpeed','Installez pigSpeed depuis pigHub ou le dépôt pigOSx.');return
        if self.message('Mesurer le débit ?', 'Un test de débit peut consommer une quantité importante de votre quota VPN gratuit. pigSpeed ne lancera aucun test tant que vous n’aurez pas cliqué sur GO.',True):subprocess.Popen([p])
    def quit_clicked(self,*_):
        if self.busy:return
        if self.state.mode not in ('off','setup'):
            if not self.message('Quitter pigVPN ?', 'Déconnecter le moteur avant de quitter ?',True):return
            self.quitting=True;self.disconnect();return
        self.quit()
    def about(self,*_):self.message('pigVPN '+VERSION+' — Globe Trotter','Éditeur : pigOSx · Version pilote 29/12/2026\nRiseupVPN sans compte / Windscribe / NordVPN / profils WireGuard de NetworkManager.\nAucun VPN n’est démarré par pigVPN à l’ouverture.\nDépôt : github.com/pigOSx/pigOSx\nAucune garantie de déblocage de streaming. Les performances dépendent du fournisseur et du serveur.')
    def update(self):
        if not self.win or not hasattr(self,'go'):return
        s=self.state;mode=s.mode;active=mode in ('active','caution');locked=self.busy or mode not in ('off','setup')
        self.directtab.set_sensitive(not locked);self.windtab.set_sensitive(not locked);self.nmtab.set_sensitive(not locked);self.profiles.set_sensitive(not locked);self.norddestbtn.set_sensitive(not self.busy and mode in ('off','active','caution'))
        for code,b in self.countrybuttons.items():
            b.set_sensitive(not locked);ctx=b.get_style_context();ctx.add_class('selected') if self.selected==code else ctx.remove_class('selected')
        self.setupbtn.set_sensitive(not self.busy and (not locked or mode=='unknown'));self.loginbtn.set_sensitive(not self.busy and (not locked or mode=='unknown'))
        self.setupbtn.set_label('⚙  Mode session' if self.source=='nord' and self.nord.available() else '⚙  Installation');self.setupbtn.set_visible(self.source in ('direct','wind','nord'));self.loginbtn.set_visible(self.source in ('wind','nord','nm'));self.loginbtn.set_label('S’identifier' if self.source=='nord' and s.login=='logged out' else 'Compte / profil' if self.source=='nm' else 'Compte')
        nord_status={'logged in':'Compte identifié','logged out':'Attente du navigateur' if self.nord_auth_url else 'Identification nécessaire','subscription':'Abonnement à vérifier','unknown':'Compte à vérifier'}
        self.norddestbtn.set_label(nord_destination_label(self.nord_country,self.nord_city,self.nord_server))
        self.nord_server_label.set_text('Serveur actif : '+(s.server if self.source=='nord' and s.mode in ('active','caution') and s.server else '—'))
        self.nord_account_label.set_text('NordVPN · '+nord_status.get(s.login,'Compte à vérifier') if self.source=='nord' else 'État du compte : à vérifier')
        status_text={'active':'●  Tunnel actif','caution':'●  À vérifier','pending':'◉  En cours','unknown':'●  État inconnu','setup':'○  À préparer','off':'○  Hors pigVPN'}[mode]
        if (SMOKE or DEMO):status_text='DÉMO · '+status_text
        self.headstatus.set_text(status_text)
        title={'active':'Bon voyage !','caution':'Tunnel à vérifier','pending':'On décolle…','unknown':'État à contrôler','setup':'Prêt à décoller ?','off':'Prêt à décoller ?'}[mode];self.title.set_text(title)
        ctx=self.title.get_style_context()
        for x in ('status-active','status-caution','status-off','status-error'):ctx.remove_class(x)
        ctx.add_class('status-active' if mode=='active' else 'status-caution' if mode in ('caution','pending') else 'status-error' if mode=='unknown' else 'status-off')
        self.profile_vendor_label.set_text('Fournisseur déclaré : '+self.profilevendor if self.profilevendor else 'Tous les profils WireGuard')
        names={'direct':'RiseupVPN · Sans compte','wind':'Windscribe · Compte','nord':'NordVPN · Abonnement','nm':'Profil WireGuard'}
        provider=names[self.source]
        if self.source=='nm':
            vendor=self.profilelabels.get(self.managed_uuid or self.uuid,'') or self.profilevendor
            if vendor:provider=vendor+' · Profil déclaré'
            elif self.profiles.get_active_text():provider='WireGuard · '+self.profiles.get_active_text()
        self.active_provider.set_text(('Fournisseur actif : ' if active else 'Fournisseur sélectionné : ')+provider);self.active_provider.set_tooltip_text(self.active_provider.get_text())
        country=self.ip_country or s.country
        if active or s.location:
            prefix=' '.join(COUNTRIES[country][:2]) if country in COUNTRIES else country
            dest=f'{prefix} · {s.location}' if prefix and s.location else s.location or prefix or 'Pays non confirmé';self.destination.set_text(dest)
        elif self.source=='wind':self.destination.set_text('⚡  Automatique' if self.selected=='best' else '  '.join(COUNTRIES[self.selected][:2]))
        elif self.source=='direct':self.destination.set_text('🌐  Serveur automatique')
        elif self.source=='nord':self.destination.set_text(nord_destination_label(self.nord_country,self.nord_city,self.nord_server))
        else:self.destination.set_text(self.profiles.get_active_text() or 'Sélectionnez un profil')
        self.destination.set_tooltip_text(self.destination.get_text());detail=self.work_caption or s.detail;self.detail.set_text(detail);self.detail.set_tooltip_text(detail)
        self.protocol.set_text(s.protocol or ('OpenVPN' if self.source=='direct' else 'NordLynx / OpenVPN' if self.source=='nord' else 'WireGuard'));self.quota.set_text(('Quota '+s.usage) if s.usage else ('Sans compte' if self.source=='direct' else 'Abonnement personnel' if self.source=='nord' else 'Quota du fournisseur' if self.source=='wind' else 'Profil personnel'));self.quota.set_tooltip_text(self.quota.get_text())
        self.go.set_sensitive(not self.busy and (self.source!='nm' or bool(self.uuid) or active or bool(self.managed_uuid)))
        if mode in ('active','caution','pending') or (mode=='unknown' and self.source in ('direct','nm')):go='⏻  Déconnecter'
        elif mode=='unknown':go='⚠  État du moteur'
        elif mode=='setup' and not (SMOKE or DEMO):go='✨  Installer / préparer le VPN' if self.source!='nord' or not self.nord.available() else '👤  Connecter mon compte'
        elif self.source=='nord' and s.login!='logged in' and not (SMOKE or DEMO):go='👤  Vérifier mon compte' if self.nord_auth_url else '👤  S’identifier' if s.login!='subscription' else '👤  Vérifier mon abonnement'
        elif self.source=='wind' and s.login.lower()!='logged in' and not (SMOKE or DEMO):go='👤  Connecter mon compte'
        else:go='🚀  C’est parti !'
        self.go.set_label(go)
        gc=self.go.get_style_context();gc.add_class('stop') if mode in ('active','caution','pending') else gc.remove_class('stop')
        self.ipbtn.set_sensitive(not self.busy);self.iplab.set_text(('IP '+self.ip+'  ·  '+(' '.join(COUNTRIES[self.ip_country][:2]) if self.ip_country in COUNTRIES else self.ip_country)) if self.ip else 'IP non vérifiée');self.iplab.set_tooltip_text(self.iplab.get_text())
        if hasattr(self,'tray'):
            ico={'active':'on','caution':'alert','pending':'wait','unknown':'alert','off':'off','setup':'off'}[mode];self.tray.set_from_file(str(ASSETS/f'tray-{ico}.svg'));self.tray.set_tooltip_text('pigVPN · '+provider+'\n'+status_text+'\n'+(self.destination.get_text() if active else s.detail))
    def smoke(self):
        # No subprocess/network or real VPN in smoke mode.
        try:
            assert self.state.mode=='setup';assert self.source=='direct';self.switch('wind');self.pick('CH');assert 'Suisse' in self.destination.get_text();self.action();assert self.state.mode=='active' and 'Royaume-Uni' in self.destination.get_text();self.action();assert self.state.mode=='off';self.switch('nm');assert self.deststack.get_visible_child_name()=='nm';self.switch('wind');self.switch('direct');assert self.deststack.get_visible_child_name()=='direct';self.switch('nord');assert 'NordVPN' in self.active_provider.get_text();self.nord_country='FR';self.nord_city='Paris';self.update();assert 'Paris' in self.norddestbtn.get_label();self.set_state(State('caution',location='France · Paris',server='France #123'));assert 'France #123' in self.nord_server_label.get_text() and self.norddestbtn.get_sensitive();self.set_state(State('off'));self.toggle_theme();self.win.resize(875,570)
            w,h=self.win.get_size();assert w<=950 and h<=730,(w,h);self.win.resize(1440,820)
            # This calls the same terminal method as real installation, with inert commands.
            assert self.terminal(['/bin/sh','-c','echo installation-test; exit 0'],'Test installation','Simulation sans réseau.',auto_close=True)==0
            assert self.terminal(['/bin/sh','-c','exit 7'],'Test échec','Simulation sans réseau.',auto_close=True)==7
            print(f'GTK smoke OK · {w}x{h} · VTE succès et échec vérifiés',flush=True);self.quit()
        except Exception as e:print('SMOKE FAILED:',repr(e),flush=True);os._exit(1)
        return False

if __name__=='__main__':
    if os.geteuid()==0 and not SMOKE:sys.exit('Exécutez pigVPN comme utilisateur normal, sans sudo.')
    app=PigVPN();sys.exit(app.run(sys.argv if len(sys.argv)==1 else [sys.argv[0]] if (SMOKE or DEMO) else sys.argv))

