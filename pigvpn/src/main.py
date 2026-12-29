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
gi.require_foreign('cairo')
from gi.repository import Gtk, Gdk, Gio, GLib, Pango
import cairo
from backend import (VERSION, COUNTRIES, FREE, PROTON, State, Windscribe, NMProfiles, VPNError,
                     config_ok, country_from_locations, nm_profiles, check_ip)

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
        w,h=self.get_allocated_width(),self.get_allocated_height();cx,cy=w/2,h/2;rad=min(h*.43,w*.34);t=time.monotonic()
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
        self.win=None;self.busy=False;self.state=State('setup',detail='Préparez le moteur officiel Windscribe.');self.selected='GB';self.source='wind';self.uuid=None;self.managed_uuid=None;self.ip_country='';self.ip='';self.locations_cache='';self.last_key=None;self.generation=0;self.light=False;self.held=False;self.quitting=False;self.wind=Windscribe();self.nm=NMProfiles();self.engine_ready=SMOKE or DEMO or config_ok();self.connection_owned=False
    def do_command_line(self,cmd):
        tray_only=cmd.get_options_dict().contains('tray');self.activate()
        if not tray_only or SMOKE or DEMO:self.win.show_all();self.update();self.win.present()
        return 0
    def do_activate(self):
        if self.win:return
        self.hold();self.held=True;self.build();self.create_tray();self.update()
        if SMOKE:GLib.timeout_add(450,self.smoke)
        elif DEMO:self.state=State('off',detail='Mode démonstration — aucun tunnel réseau.');self.update()
        else:GLib.timeout_add_seconds(5,self.poll);self.poll()
    def build(self):
        self.win=Gtk.ApplicationWindow(application=self,title=f'pigVPN · Globe Trotter {VERSION}');self.win.set_wmclass('org.pigosx.pigvpn','org.pigosx.pigvpn');self.win.set_default_size(875,570);self.win.set_position(Gtk.WindowPosition.CENTER);self.win.connect('delete-event',self.hide)
        self.win.set_icon_from_file(str(ASSETS/'pigvpn.svg'));self.provider=Gtk.CssProvider();Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(),self.provider,Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION);self.theme()
        root=box(True,10,'shell');self.win.add(root)
        head=box(False,10);fill(root,head);fill(head,Gtk.Image.new_from_pixbuf(self.icon_pix(50)))
        brand=box(True,0);fill(brand,label('pigVPN','brand'));fill(brand,label('Globe Trotter  /  pigOSx','tagline'));fill(head,brand,True)
        self.headstatus=label('●  Hors VPN','pill');fill(head,self.headstatus)
        fill(head,button('☀',self.toggle_theme));fill(head,button('⋯',self.about))
        body=box(False,10);fill(root,body,True)
        left=box(True,8,'panel');left.set_size_request(365,-1);fill(body,left)
        fill(left,label('Où allons-nous ?', 'section'))
        tabs=box(False,6);fill(left,tabs)
        self.windtab=button('🌍  Gratuit',lambda *_:self.switch('wind'));self.nmtab=button('🔗  Mes profils',lambda *_:self.switch('nm'))
        fill(tabs,self.windtab,True);fill(tabs,self.nmtab,True)
        self.deststack=Gtk.Stack();self.deststack.set_transition_type(Gtk.StackTransitionType.CROSSFADE);fill(left,self.deststack,True)
        countrybox=box(True,7);self.deststack.add_named(countrybox,'wind')
        fill(countrybox,label('Windscribe  ·  10 pays au choix','muted'))
        grid=Gtk.Grid(column_spacing=6,row_spacing=6,column_homogeneous=True);fill(countrybox,grid)
        self.countrybuttons={}
        for i,code in enumerate(FREE):
            flag,name,*_=COUNTRIES[code];b=button(f'{flag}  {name}',lambda w,c=code:self.pick(c),'country');self.countrybuttons[code]=b;grid.attach(b,i%2,i//2,1,1);b.set_hexpand(True)
        self.best=button('⚡  Serveur le plus rapide',lambda *_:self.pick('best'),'country');fill(countrybox,self.best);self.countrybuttons['best']=self.best
        fill(countrybox,label('10 Go/mois après validation de l’e-mail.','tiny'))
        profiles=box(True,9);self.deststack.add_named(profiles,'nm');fill(profiles,label('Profils WireGuard de NetworkManager','muted'))
        self.profiles=Gtk.ComboBoxText();self.profiles.connect('changed',self.profile_changed);fill(profiles,self.profiles)
        fill(profiles,button('↻  Actualiser mes profils',self.refresh_profiles));fill(profiles,button('＋  Importer via les paramètres réseau',self.editor))
        fill(profiles,button('Compte et fichiers Proton VPN',lambda *_:webbrowser.open('https://account.protonvpn.com/')))
        fill(profiles,button('Autres fournisseurs…',self.more))
        warning=label('Profil fourni par votre VPN : désactivez la connexion automatique. Ce mode ne dispose pas du firewall Windscribe.','muted');warning.set_line_wrap(True);warning.set_max_width_chars(40);fill(profiles,warning)
        self.provider_actions=box(False,6);fill(left,self.provider_actions)
        self.setupbtn=button('⚙  Préparer',self.setup);self.loginbtn=button('Compte',self.login);fill(self.provider_actions,self.setupbtn,True);fill(self.provider_actions,self.loginbtn,True);fill(self.provider_actions,button('＋ Pays',self.more))
        right=box(True,5,'hero');fill(body,right,True)
        self.glob=Globe(self);fill(right,self.glob,True)
        self.title=centered(ell(label('Prêt à décoller ?', 'status-title'),30));fill(right,self.title)
        self.destination=centered(ell(label('🇬🇧  Royaume-Uni','muted'),44));fill(right,self.destination)
        self.go=button('🚀  C’est parti !',self.action,'go');fill(right,self.go)
        self.detail=centered(ell(label('', 'tiny'),65));fill(right,self.detail)
        metrics=box(False,6);fill(right,metrics)
        self.protocol=ell(label('WireGuard','pill'),20);self.quota=ell(label('Quota —','pill'),28);fill(metrics,self.protocol,True);fill(metrics,self.quota,True)
        footer=box(False,8);fill(root,footer);self.iplab=ell(label('IP non vérifiée','muted'),48);fill(footer,self.iplab,True)
        self.ipbtn=button('⌖  Vérifier IP',self.verify_ip,'flat-alt');fill(footer,self.ipbtn);fill(footer,button('⚡  pigSpeed',self.speed,'flat-alt'))
        self.win.show_all();self.win.hide();self.deststack.set_visible_child_name('wind')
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
        for text,cb in [('Ouvrir pigVPN',self.show),('Déconnecter',self.disconnect),('Quitter pigVPN',self.quit_clicked)]:
            item=Gtk.MenuItem(label=text);item.connect('activate',lambda w,f=cb:f());menu.append(item)
        menu.show_all();menu.popup(None,None,Gtk.StatusIcon.position_menu,icon,button_,time_)
    def show(self,*_):self.win.show_all();self.update();self.win.present()
    def hide(self,*_):
        if not SMOKE and not DEMO and hasattr(self,'tray') and not self.tray.is_embedded():
            if self.state.mode not in ('off','setup') or self.busy:
                self.message('VPN encore actif','Déconnectez le VPN avant de fermer : aucune zone de notification n’a été détectée.');return True
            self.quit_clicked();return True
        self.win.hide();return True
    def message(self,title,detail,question=False):
        d=Gtk.MessageDialog(transient_for=self.win,modal=True,message_type=Gtk.MessageType.QUESTION if question else Gtk.MessageType.INFO,buttons=Gtk.ButtonsType.YES_NO if question else Gtk.ButtonsType.OK,text=title);d.format_secondary_text(detail);r=d.run();d.destroy();return r==Gtk.ResponseType.YES
    def pick(self,code):self.selected=code;self.update()
    def switch(self,source):
        if self.busy or self.state.mode not in ('off','setup'):return
        self.source=source;self.deststack.set_visible_child_name(source);self.ip='';self.ip_country=''
        if source=='nm':self.refresh_profiles()
        else:self.poll()
        self.update()
    def refresh_profiles(self,*_):
        if SMOKE or DEMO:return
        try:items=nm_profiles()
        except VPNError as e:self.message('Profils indisponibles',str(e));return
        self.profiles.remove_all()
        for uuid,name in items:self.profiles.append(uuid,name)
        if items:self.profiles.set_active(0)
        else:self.uuid=None
    def profile_changed(self,w):self.uuid=w.get_active_id();self.update()
    def editor(self,*_):
        if SMOKE or DEMO:return
        self.message('Ajouter un profil officiel','Téléchargez un fichier WireGuard auprès de votre fournisseur (Proton VPN, par exemple). Importez-le dans les paramètres réseau et désactivez la connexion automatique. Revenez ensuite dans pigVPN et actualisez les profils. Un profil importé peut être immédiatement activé : déconnectez-le avant de le sélectionner ici.')
        try:subprocess.Popen(['nm-connection-editor'])
        except OSError:self.message('Paramètres réseau','Ouvrez les paramètres réseau de Cinnamon pour importer le fichier.')
    def more(self,*_):
        d=Gtk.Dialog(title='Le monde en plus',transient_for=self.win,modal=True);d.add_button('Fermer',Gtk.ResponseType.CLOSE);c=d.get_content_area();c.set_spacing(12);c.set_border_width(18)
        fill(c,label('Proton VPN · données illimitées','section'));l=label('🇯🇵 Japon   🇸🇬 Singapour   🇲🇽 Mexique   🇵🇱 Pologne\nLes autres pays gratuits sont également possibles selon les fichiers disponibles.\nTéléchargez les profils autorisés par votre compte : aucun serveur n’est promis.','muted');l.set_line_wrap(True);fill(c,l)
        fill(c,button('Ouvrir mon compte Proton VPN',lambda *_:webbrowser.open('https://account.protonvpn.com/')))
        fill(c,label('hide.me · offre gratuite','section'));fill(c,label('🇫🇮 Finlande et autres emplacements · client officiel.\nAdaptateur natif hide.me non disponible dans ce pilote.','muted'));fill(c,button('Découvrir le client Linux officiel',lambda *_:webbrowser.open('https://hide.me/en/software/linux')))
        d.show_all();d.run();d.destroy()
    def terminal(self,args):
        term=shutil.which('x-terminal-emulator')
        if not term:self.message('Terminal nécessaire','Ouvrez votre terminal et suivez le guide Windscribe officiel.');return
        try:subprocess.Popen(['gnome-terminal','--',*args] if shutil.which('gnome-terminal') else [term,'-e',*args])
        except OSError:self.message('Terminal indisponible','Consultez le guide officiel.')
    def setup(self,*_):
        if SMOKE or DEMO:return
        if not self.wind.available():
            if self.message('Installer Windscribe CLI ?', 'Le paquet officiel sera téléchargé depuis windscribe.com par HTTPS. Votre gestionnaire de paquets demandera une confirmation et, si nécessaire, le mot de passe système. Aucun abonnement.',True):self.terminal(['/bin/sh',str(HERE/'setup-windscribe.sh')])
            return
        if self.busy:return
        if self.message('Mode session pigOSx','Déconnectez tout VPN avant de préparer Windscribe. pigVPN sauvegarde sa configuration, désactive l’auto-connexion et le split tunneling, utilise le DNS du fournisseur et le firewall automatique avant connexion. Rien n’est connecté à cette étape. Continuer ?',True):
            def prep():
                from backend import external_tunnels
                if external_tunnels():raise VPNError('Un tunnel est déjà actif. Déconnectez-le avant la préparation.')
                return self.wind.prepare()
            self.work(prep, 'Préparation…', self.prepared)
    def prepared(self,state):self.engine_ready=True;self.set_state(state)
    def login(self,*_):
        if SMOKE or DEMO:return
        if not self.wind.available() or not config_ok():self.setup();return
        d=Gtk.MessageDialog(transient_for=self.win,modal=True,message_type=Gtk.MessageType.INFO,buttons=Gtk.ButtonsType.NONE,text='Compte Windscribe');d.format_secondary_text('Créez un compte gratuit si nécessaire. L’identification se fait dans le programme officiel : pigVPN ne voit ni votre mot de passe ni votre code de double authentification.');d.add_button('Fermer',0);d.add_button('Créer un compte',1);d.add_button('Se connecter',2);r=d.run();d.destroy()
        if r==1:webbrowser.open('https://windscribe.com/signup')
        if r==2:self.terminal(['windscribe-cli','login'])
    def work(self,fn,caption,done=None,quiet=False):
        if self.busy:return
        self.busy=True;self.generation+=1
        if not quiet:self.detail.set_text(caption);self.detail.set_tooltip_text(caption)
        self.update()
        def worker():
            try:value=fn();error=None
            except Exception as e:value=None;error=str(e) if isinstance(e,VPNError) else 'Erreur du moteur : '+type(e).__name__
            GLib.idle_add(self.finish,value,error,done,quiet)
        threading.Thread(target=worker,daemon=True).start()
    def finish(self,value,error,done,quiet):
        self.busy=False
        if error:
            self.set_state(State('unknown',detail=error));self.ip='';self.ip_country=''
            if not quiet:self.message('Connexion non confirmée',error)
        elif done:done(value)
        elif isinstance(value,State):self.set_state(value)
        self.update();return False
    def set_state(self,state):
        key=(state.mode,state.location,state.protocol,self.source)
        if key!=self.last_key:self.ip='';self.ip_country='';self.last_key=key
        self.state=state
        self.update()
    def poll(self):
        if self.busy or SMOKE or DEMO:return True
        if self.source=='wind':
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
        if self.state.mode in ('active','caution','pending','unknown'):
            self.disconnect();return
        if self.source=='wind':
            if not self.wind.available() or not config_ok():self.setup();return
            if self.state.login.lower()!='logged in':self.login();return
            self.connection_owned=True;self.set_state(State('pending',detail='Ouverture du tunnel WireGuard…'))
            self.work(lambda:self.wind.connect(self.selected),'Connexion…',self.connected)
        elif self.uuid:
            uuid=self.uuid
            if not self.message('Connecter ce profil ?', 'Le trafic sera acheminé par les routes du profil. pigVPN vérifiera plusieurs routes IPv4/IPv6 après ouverture, mais ce mode ne dispose pas de kill switch intégré. En cas de coupure, Internet peut repasser en direct. Continuer ?',True):return
            self.managed_uuid=uuid;self.set_state(State('pending',detail='Ouverture du profil…'));self.work(lambda:self.nm.connect(uuid),'Connexion…')
        else:self.message('Aucun profil','Importez d’abord un profil WireGuard autorisé par votre fournisseur.')
    def connected(self,state):
        self.locations_cache='';self.set_state(state);GLib.timeout_add(250,lambda:(self.poll(),False)[1])
    def disconnect(self,*_):
        if self.busy or SMOKE or DEMO:return
        if self.source=='wind' and self.wind.available():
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
    def about(self,*_):self.message('pigVPN '+VERSION+' — Globe Trotter','Éditeur : pigOSx · Version pilote 29/12/2026\nWindscribe CLI officiel / profils WireGuard de NetworkManager.\nAucun VPN n’est démarré par pigVPN à l’ouverture.\nDépôt : github.com/pigOSx/pigOSx\nAucune garantie de déblocage de streaming. Les performances dépendent du fournisseur et du serveur.')
    def update(self):
        if not self.win or not hasattr(self,'go'):return
        s=self.state;mode=s.mode;active=mode in ('active','caution');locked=self.busy or mode not in ('off','setup')
        self.windtab.set_sensitive(not locked);self.nmtab.set_sensitive(not locked);self.profiles.set_sensitive(not locked)
        for code,b in self.countrybuttons.items():
            b.set_sensitive(not locked);ctx=b.get_style_context();ctx.add_class('selected') if self.selected==code else ctx.remove_class('selected')
        self.setupbtn.set_sensitive(not self.busy and (not locked or mode=='unknown'));self.loginbtn.set_sensitive(not self.busy and (not locked or mode=='unknown'))
        self.setupbtn.set_visible(self.source=='wind');self.loginbtn.set_visible(self.source=='wind')
        status_text={'active':'●  Tunnel actif','caution':'●  À vérifier','pending':'◉  En cours','unknown':'●  État inconnu','setup':'○  À préparer','off':'○  Hors pigVPN'}[mode]
        if (SMOKE or DEMO):status_text='DÉMO · '+status_text
        self.headstatus.set_text(status_text)
        title={'active':'Bon voyage !','caution':'Tunnel à vérifier','pending':'On décolle…','unknown':'État à contrôler','setup':'Prêt à décoller ?','off':'Prêt à décoller ?'}[mode];self.title.set_text(title)
        ctx=self.title.get_style_context()
        for x in ('status-active','status-caution','status-off','status-error'):ctx.remove_class(x)
        ctx.add_class('status-active' if mode=='active' else 'status-caution' if mode in ('caution','pending') else 'status-error' if mode=='unknown' else 'status-off')
        country=self.ip_country or s.country
        if active or s.location:
            prefix=' '.join(COUNTRIES[country][:2]) if country in COUNTRIES else country
            dest=f'{prefix} · {s.location}' if prefix and s.location else s.location or prefix or 'Pays non confirmé';self.destination.set_text(dest)
        elif self.source=='wind':self.destination.set_text('⚡  Automatique' if self.selected=='best' else '  '.join(COUNTRIES[self.selected][:2]))
        else:self.destination.set_text(self.profiles.get_active_text() or 'Sélectionnez un profil')
        self.destination.set_tooltip_text(self.destination.get_text());self.detail.set_text(s.detail);self.detail.set_tooltip_text(s.detail)
        self.protocol.set_text(s.protocol or 'WireGuard');self.quota.set_text(('Quota '+s.usage) if s.usage else ('Quota du fournisseur' if self.source=='wind' else 'Profil personnel'));self.quota.set_tooltip_text(self.quota.get_text())
        self.go.set_sensitive(not self.busy and (self.source=='wind' or bool(self.uuid) or active or bool(self.managed_uuid)));self.go.set_label('⏻  Déconnecter' if mode in ('active','caution','pending','unknown') else '✨  Préparer mon VPN' if self.source=='wind' and mode=='setup' and not (SMOKE or DEMO) else '🚀  C’est parti !')
        gc=self.go.get_style_context();gc.add_class('stop') if mode in ('active','caution','pending','unknown') else gc.remove_class('stop')
        self.ipbtn.set_sensitive(not self.busy);self.iplab.set_text(('IP '+self.ip+'  ·  '+(' '.join(COUNTRIES[self.ip_country][:2]) if self.ip_country in COUNTRIES else self.ip_country)) if self.ip else 'IP non vérifiée');self.iplab.set_tooltip_text(self.iplab.get_text())
        if hasattr(self,'tray'):
            ico={'active':'on','caution':'alert','pending':'wait','unknown':'alert','off':'off','setup':'off'}[mode];self.tray.set_from_file(str(ASSETS/f'tray-{ico}.svg'));self.tray.set_tooltip_text('pigVPN · '+status_text+'\n'+(self.destination.get_text() if active else s.detail))
    def smoke(self):
        # No subprocess/network or real VPN in smoke mode.
        try:
            assert self.state.mode=='setup';self.pick('CH');assert 'Suisse' in self.destination.get_text();self.action();assert self.state.mode=='active' and 'Royaume-Uni' in self.destination.get_text();self.action();assert self.state.mode=='off';self.switch('nm');assert self.deststack.get_visible_child_name()=='nm';self.switch('wind');self.toggle_theme();self.win.resize(875,570)
            w,h=self.win.get_size();print(f'GTK smoke OK · {w}x{h}',flush=True);self.quit()
        except Exception as e:print('SMOKE FAILED:',repr(e),flush=True);os._exit(1)
        return False

if __name__=='__main__':
    if os.geteuid()==0 and not SMOKE:sys.exit('Exécutez pigVPN comme utilisateur normal, sans sudo.')
    app=PigVPN();sys.exit(app.run(sys.argv if len(sys.argv)==1 else [sys.argv[0]] if (SMOKE or DEMO) else sys.argv))
