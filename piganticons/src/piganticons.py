#!/usr/bin/python3
"""A local parody of an overconfident antivirus. No file/network scanning."""
import gi
gi.require_version("Gtk","3.0")
gi.require_version("GdkPixbuf","2.0")
from gi.repository import Gtk,Gdk,Gio,GLib,GdkPixbuf,Pango
import cairo,os,math,time,json,random,tempfile,shutil,subprocess,unicodedata
from datetime import datetime
from pathlib import Path
import diagnostics as db
import report
BASE=Path(__file__).parent
CONFIG=Path(os.environ.get("XDG_CONFIG_HOME",Path.home()/".config"))/"pigAnticons"
STATE=CONFIG/"fictional-history.json"
PALETTES=json.loads((BASE/"palettes.json").read_text())
TITLE="pigAnticons 1.2.3"
def theme_key(name,gtk=""):
    name="".join(c for c in unicodedata.normalize("NFKD",name.casefold()) if not unicodedata.combining(c))
    for k in ("reveillon","noel","midnight","pearl"):
        if k in name:return k
    return "midnight" if "glass" not in name and "dark" in gtk.casefold() else "champagne"

def load_state():
    try:
        if STATE.stat().st_size>1024000:return {}
        raw=json.loads(STATE.read_text())
        if not isinstance(raw,dict):return {}
        return {k:min(v,9998) for k,v in raw.items() if k in db.ALL_IDS and type(v)==int and 0<v}
    except (OSError,ValueError,TypeError):return {}

def store_state(history):
    CONFIG.mkdir(parents=True,exist_ok=True)
    fd,tmp=tempfile.mkstemp(prefix=".history-",dir=CONFIG)
    try:
        with os.fdopen(fd,"w") as f:json.dump(history,f,ensure_ascii=False)
        os.chmod(tmp,0o600);os.replace(tmp,STATE)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)

def label(t="",cls=None,x=0,wrap=False):
    a=Gtk.Label(label=t,xalign=x)
    if cls:a.get_style_context().add_class(cls)
    if wrap:a.set_line_wrap(True);a.set_line_wrap_mode(Pango.WrapMode.WORD_CHAR);a.set_max_width_chars(40)
    return a
def vbox(spacing=10):return Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=spacing)
def hbox(spacing=10):return Gtk.Box(spacing=spacing)
def button(t,icon=None,primary=False):
    b=Gtk.Button(label=t)
    if icon:b.set_image(Gtk.Image.new_from_icon_name(icon,Gtk.IconSize.BUTTON));b.set_always_show_image(True)
    if primary:b.get_style_context().add_class("primary")
    return b
def scrolled(child,height=-1):
    s=Gtk.ScrolledWindow();s.set_policy(Gtk.PolicyType.AUTOMATIC,Gtk.PolicyType.AUTOMATIC)
    s.set_propagate_natural_width(False);s.set_propagate_natural_height(False)
    if height>0:s.set_min_content_height(height)
    s.add(child);return s

def rgba(c):return tuple(int(c[i:i+2],16)/255 for i in (1,3,5))
def color(c,hexa,alpha=1):c.set_source_rgba(*rgba(hexa),alpha)
def circle(c,x,y,r):c.arc(x,y,r,0,2*math.pi)

class LocationPicker(Gtk.MenuButton):
    """Explicit, themed list, independent of the platform ComboBox menu rendering."""
    def __init__(self):
        super().__init__()
        self.get_style_context().add_class("scope-picker")
        self.names=list(dict.fromkeys(n.strip() for n in db.SCOPE_NAMES if n and n.strip()))
        self.current=db.DEFAULT_SCOPE
        content=hbox(6)
        self.caption=label(self.current)
        self.caption.set_ellipsize(Pango.EllipsizeMode.END)
        self.caption.set_max_width_chars(24)
        content.pack_start(self.caption,True,True,0)
        content.pack_end(Gtk.Image.new_from_icon_name("pan-down-symbolic",Gtk.IconSize.BUTTON),False,False,0)
        default_child=self.get_child()
        if default_child is not None:self.remove(default_child)
        self.add(content)
        self.set_tooltip_text(self.current)
        self.pop=Gtk.Popover.new(self)
        self.pop.set_position(Gtk.PositionType.TOP)
        self.pop.get_style_context().add_class("scope-popover")
        self.set_popover(self.pop)
        panel=vbox(5);panel.set_border_width(7);self.pop.add(panel)
        title=label("Choisir un lieu à inspecter","scope-heading");panel.pack_start(title,False,False,0)
        self.list=Gtk.ListBox()
        self.list.set_selection_mode(Gtk.SelectionMode.SINGLE)
        self.list.set_activate_on_single_click(True)
        self.rows={}
        for name in self.names:
            row=Gtk.ListBoxRow()
            row.location=name
            item=label(name,wrap=True);item.set_max_width_chars(40)
            item.set_margin_start(10);item.set_margin_end(10);item.set_margin_top(7);item.set_margin_bottom(7)
            row.add(item);self.list.add(row);self.rows[name]=row
        scroll=Gtk.ScrolledWindow()
        scroll.set_policy(Gtk.PolicyType.NEVER,Gtk.PolicyType.AUTOMATIC)
        scroll.set_size_request(350,300)
        scroll.set_propagate_natural_height(False)
        scroll.add(self.list);panel.pack_start(scroll,True,True,0)
        self.list.connect("row-activated",self.choose)
        self.list.select_row(self.rows[self.current])
        panel.show_all()
    def choose(self,_,row):
        if row is None:return
        self.current=row.location
        self.caption.set_text(self.current)
        self.set_tooltip_text(self.current)
        self.pop.popdown()
    def get_active_text(self):
        return self.current

class Radar(Gtk.DrawingArea):
    def __init__(self):
        super().__init__();self.phase=0.;self.running=False;self.n=0;self.points=[]
        self.set_size_request(220,207);self.connect("draw",self.draw_radar)
    def draw_radar(self,widget,c):
        a=self.get_allocation();w,h=a.width,a.height
        c.save();c.rectangle(0,0,w,h);c.clip()
        bg=cairo.LinearGradient(0,0,w,h);bg.add_color_stop_rgb(0,.026,.067,.12);bg.add_color_stop_rgb(1,.035,.16,.205);c.set_source(bg);c.paint()
        x=w/2;y=h/2+2;r=min(w,h)*.42
        g=cairo.RadialGradient(x,y,0,x,y,r*1.12)
        g.add_color_stop_rgba(0,.02,.66,.65,.16);g.add_color_stop_rgba(1,.01,.15,.25,0)
        c.set_source(g);circle(c,x,y,r*1.12);c.fill()
        for f in (.25,.5,.75,1):
            color(c,"#3e94a9",.40 if f==1 else .27);c.set_line_width(1);circle(c,x,y,r*f);c.stroke()
        c.set_line_width(1);color(c,"#3e94a9",.32)
        for k in range(8):
            ang=k*math.pi/4;c.move_to(x,y);c.line_to(x+r*math.cos(ang),y+r*math.sin(ang))
        c.stroke()
        for k in range(60):
            a=k*math.pi/30;ln=5 if k%5==0 else 2
            color(c,"#65c7ce",.7 if k%5==0 else .30);c.move_to(x+(r-ln)*math.cos(a),y+(r-ln)*math.sin(a));c.line_to(x+r*math.cos(a),y+r*math.sin(a));c.stroke()
        angle=self.phase*2*math.pi
        for k in range(32):
            aa=angle-k*.028;alpha=(1-k/32)**2*.12 if self.running else .025*(1-k/32)
            color(c,"#39ffd5",alpha);c.move_to(x,y);c.arc(x,y,r,aa-.029,aa+.008);c.close_path();c.fill()
        color(c,"#59ffdf",.92 if self.running else .45);c.set_line_width(1.7)
        c.move_to(x,y);c.line_to(x+r*math.cos(angle),y+r*math.sin(angle));c.stroke()
        for n in range(self.n):
            radial,ang=self.points[n] if n<len(self.points) else (.7,n*3.1)
            px=x+r*radial*math.cos(ang);py=y+r*radial*math.sin(ang)
            c.new_path();color(c,"#ff735c",.22);circle(c,px,py,8);c.fill()
            color(c,"#ffcf74",.97);circle(c,px,py,3.8);c.fill()
        color(c,"#91faee");circle(c,x,y,3);c.fill()
        c.restore();return False
    def advance(self,phase,n):
        self.phase=phase;self.n=n;self.queue_draw()
    def reset(self):
        rng=random.SystemRandom();self.points=[(rng.uniform(.24,.91),rng.uniform(0,2*math.pi)) for _ in range(20)];self.phase=0.;self.n=0;self.queue_draw()

class Anticons(Gtk.ApplicationWindow):
    def __init__(self,application):
        super().__init__(application=application,title=TITLE+" — Ultra Infinity")
        self.set_default_size(1200,785);self.set_size_request(910,600)
        self.set_icon_from_file(str(BASE/"piganticons.png"))
        self.get_style_context().add_class("av");self.history=load_state();self.results=[];self.pending=[];self.busy=False;self.timer=0;self.proc=None;self.player=next((shutil.which(x) for x in ("paplay","pw-play","aplay") if shutil.which(x)),None)
        self.selected=None;self.scan_id=0;self.last_scan=None;self.alive=True;self.scan_scope=db.DEFAULT_SCOPE;self.cancelled=False
        self.connect("destroy",self.destroyed)
        # Isolate every changing natural-size request from the top-level window.
        # Scrolling absorbs long result text and small screens; user resizing remains enabled.
        self.shell=Gtk.ScrolledWindow()
        self.shell.set_policy(Gtk.PolicyType.AUTOMATIC,Gtk.PolicyType.AUTOMATIC)
        self.shell.set_propagate_natural_width(False);self.shell.set_propagate_natural_height(False)
        self.shell.set_hexpand(True);self.shell.set_vexpand(True)
        root=vbox(13);root.set_border_width(18);self.shell.add(root);self.add(self.shell)
        # Brand and compact, persistent disclaimer.
        header=hbox(15);header.get_style_context().add_class("hero");root.pack_start(header,False,False,0)
        logo=Gtk.Image.new_from_pixbuf(GdkPixbuf.Pixbuf.new_from_file_at_scale(str(BASE/"piganticons.png"),83,83,True));header.pack_start(logo,False,False,0)
        brand=vbox(3);brand.set_valign(Gtk.Align.CENTER);header.pack_start(brand,True,True,0)
        brand.pack_start(label("pigAnticons","brand"),False,False,0)
        brand.pack_start(label("ULTRA INFINITY  ·  Laboratoire présipautaire de détection","subtitle"),False,False,0)
        brand.pack_start(label("Bureau des conneries · Pour la sécurité informatique : pigProtect","small"),False,False,0)
        statusbox=vbox(4);statusbox.set_valign(Gtk.Align.CENTER);header.pack_end(statusbox,False,False,0)
        self.engine_status=label("●  MOTEUR PRÊT","ready",1);statusbox.pack_start(self.engine_status,False,False,0)
        statusbox.pack_start(label(f"Base officielle : {len(db.ALL_IDS):,}".replace(","," ")+" dossiers","small",1),False,False,0)
        main=hbox(13);root.pack_start(main,True,True,0)
        # The scanner.
        left=vbox(10);left.get_style_context().add_class("panel");left.set_size_request(270,-1);main.pack_start(left,False,False,0)
        left.pack_start(label("Analyse universelle","section"),False,False,0)
        self.radar=Radar();left.pack_start(self.radar,False,False,0)
        self.radar.reset()
        self.status=label("En attente d'une mission.", "section",.5,True)
        self.status.set_max_width_chars(24);self.status.set_lines(2);self.status.set_ellipsize(Pango.EllipsizeMode.END);self.status.set_size_request(-1,43)
        left.pack_start(self.status,False,False,0)
        self.stage=label("Choisissez un secteur à examiner.","small",.5,True)
        self.stage.set_max_width_chars(26);self.stage.set_lines(2);self.stage.set_ellipsize(Pango.EllipsizeMode.END);self.stage.set_size_request(-1,36)
        left.pack_start(self.stage,False,False,0)
        self.verdict=label("En attente de bilan","summary",.5,True)
        self.verdict.set_max_width_chars(24);self.verdict.set_lines(2);self.verdict.set_ellipsize(Pango.EllipsizeMode.END);self.verdict.set_size_request(-1,46)
        left.pack_start(self.verdict,False,False,0)
        self.progress=Gtk.ProgressBar();self.progress.set_show_text(True);self.progress.set_text("0 %");left.pack_start(self.progress,False,False,0)
        left.pack_start(label("Où allons-nous fouiner ?","small"),False,False,0)
        self.scope=LocationPicker()
        left.pack_start(self.scope,False,False,0)
        self.scan=button("Lancer l’analyse","system-search-symbolic",True);self.scan.connect("clicked",self.start_scan);left.pack_start(self.scan,False,False,0)
        self.stop=button("Annuler l’analyse","process-stop-symbolic");self.stop.connect("clicked",self.cancel_scan);self.stop.set_sensitive(False);left.pack_start(self.stop,False,False,0)
        self.sound=Gtk.CheckButton(label="Effets sonores");self.sound.set_active(bool(self.player));self.sound.set_sensitive(bool(self.player));self.sound.connect("toggled",lambda b:self.stop_sound() if not b.get_active() else None);left.pack_end(self.sound,False,False,0)
        right=vbox(12);main.pack_start(right,True,True,0)
        stats=hbox(10);right.pack_start(stats,False,False,0)
        self.metrics={}
        for key,title,sub,cls in (("alerts","Alertes","Conneries recensées","red"),("repeat","Récidives","Je vous l’avais dit !","amber"),("fixed","Neutralisées","Dossiers traités","green")):
            tile=vbox(4);tile.get_style_context().add_class("metric");stats.pack_start(tile,True,True,0)
            n=label("00","metric-value");n.get_style_context().add_class(cls);tile.pack_start(n,False,False,0);self.metrics[key]=n
            tile.pack_start(label(title,"metric-title",wrap=True),False,False,0);tile.pack_start(label(sub,"small",wrap=True),False,False,0)
        bar=hbox();right.pack_start(bar,False,False,0)
        bar.pack_start(label("Rapport de détection","section"),True,True,0)
        self.copy=button("Copier","edit-copy-symbolic");self.copy.set_tooltip_text("Copier le rapport officiel");self.copy.connect("clicked",self.copy_report);self.copy.set_sensitive(False);bar.pack_end(self.copy,False,False,0)
        self.pdf=button("Rapport PDF","document-open-symbolic");self.pdf.set_tooltip_text("Lire, enregistrer ou imprimer le rapport officiel");self.pdf.connect("clicked",self.export_pdf);self.pdf.set_sensitive(False);bar.pack_end(self.pdf,False,False,0)
        split=Gtk.Paned(orientation=Gtk.Orientation.HORIZONTAL);right.pack_start(split,True,True,0)
        listpanel=vbox(7);listpanel.get_style_context().add_class("panel");listpanel.set_size_request(278,-1)
        self.listbox=Gtk.ListBox();self.listbox.set_selection_mode(Gtk.SelectionMode.SINGLE);self.listbox.connect("row-selected",self.select)
        self.listbox.set_placeholder(label("Aucune alerte générée.\nLancez une analyse.","small",.5,True))
        listpanel.pack_start(scrolled(self.listbox,150),True,True,0);split.pack1(listpanel,True,True)
        detail=vbox(9);detail.get_style_context().add_class("panel");detail.set_size_request(290,-1);split.pack2(detail,True,True)
        ds=vbox(11);ds.set_border_width(2)
        self.level=label("DIAGNOSTIC EN ATTENTE","small",wrap=True);ds.pack_start(self.level,False,False,0)
        self.detail_title=label("Sélectionnez une alerte","detail-title",wrap=True);ds.pack_start(self.detail_title,False,False,0)
        self.place=label("Sélectionnez un dossier dans le registre.","small",wrap=True);ds.pack_start(self.place,False,False,0)
        self.why=label("",wrap=True);ds.pack_start(self.why,False,False,0)
        self.comment=label("", "comment",wrap=True);ds.pack_start(self.comment,False,False,0)
        self.solution_label=label("Solution présipautaire","section");ds.pack_start(self.solution_label,False,False,0)
        self.solution=label("Aucune correction à proposer.",wrap=True);ds.pack_start(self.solution,False,False,0)
        self.method=label("","small",wrap=True);ds.pack_start(self.method,False,False,0)
        self.outcome=label("","small",wrap=True);ds.pack_start(self.outcome,False,False,0)
        detail.pack_start(scrolled(ds,140),True,True,0)
        self.fix=button("Classer la solution","emblem-ok-symbolic",True);self.fix.connect("clicked",self.fix_selected);self.fix.set_sensitive(False);detail.pack_end(self.fix,False,False,0)
        self.fixall=button("Classer tous les dossiers","emblem-default-symbolic",True);self.fixall.connect("clicked",self.fix_all);self.fixall.set_sensitive(False);right.pack_end(self.fixall,False,False,0)
        footer=hbox(10);footer.get_style_context().add_class("footer");root.pack_end(footer,False,False,0)
        self.footer=label("Les dossiers ne contrôlent ni fichiers ni appareils. Sécurité : pigProtect.","small");self.footer.set_ellipsize(Pango.EllipsizeMode.END);footer.pack_start(self.footer,True,True,0)
        footer.pack_end(label("Présipauté de Caussens  •  v1.2.2","small",1),False,False,0)
        self.provider=Gtk.CssProvider();Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(),self.provider,Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        self.cinnamon=None
        try:
            schema=Gio.SettingsSchemaSource.get_default().lookup("org.cinnamon.theme",True)
            if schema:self.cinnamon=Gio.Settings.new_full(schema,None,None);self.cinnamon.connect("changed::name",lambda *_:self.style())
        except Exception:pass
        Gtk.Settings.get_default().connect("notify::gtk-theme-name",lambda *_:self.style());self.style()
    def style(self):
        gtk=Gtk.Settings.get_default().get_property("gtk-theme-name") or ""
        p=PALETTES[theme_key(self.cinnamon.get_string("name") if self.cinnamon else gtk,gtk)]
        self.provider.load_from_data(f"""
.av {{background-image:linear-gradient(145deg,{p['bg']},{p['bg2']});color:{p['ink']};}}
.av label {{color:{p['ink']};}}
.av .hero {{background-image:linear-gradient(110deg,#081b30,#103b4c,#1c4066);border:1px solid #457b99;border-radius:20px;padding:13px 17px;}}
.av .hero label {{color:#eafaff;}}
.av .hero .subtitle {{color:#aee4e9;font-size:12px;font-weight:bold;}}
.av .hero .small {{color:#b4d2de;}}
.av .brand {{font-size:37px;font-weight:800;}}
.av .hero .ready {{color:#83f3c1;font-size:14px;font-weight:bold;}}
.av .hero .running {{color:#ffc86b;font-size:14px;font-weight:bold;}}
.av .panel {{background-image:linear-gradient(145deg,{p['card']},{p['card2']});border:1px solid {p['line']};border-radius:16px;padding:11px;}}
.av .metric {{border:1px solid {p['line']};border-radius:16px;background-image:linear-gradient(130deg,{p['card']},{p['card2']});padding:10px 14px;}}
.av .metric-value {{font-size:33px;font-weight:800;}}
.av .red {{color:#b52f48;}}
.av .amber {{color:#945517;}}
.av .green {{color:#16846f;}}
.av .metric-title {{font-size:14px;font-weight:bold;}}
.av .section {{font-size:16px;font-weight:bold;}}
.av .detail-title {{font-size:21px;font-weight:800;}}
.av .small {{color:{p['muted']};font-size:12px;}}
.av .comment {{padding:10px;background-color:{p['well']};border:1px solid {p['line']};border-radius:9px;font-weight:bold;}}
.av button {{border-radius:10px;padding:8px 11px;background-image:none;background-color:{p['card']};border:1px solid {p['line']};box-shadow:none;text-shadow:none;color:{p['ink']};}}
.av button:hover {{border-color:{p['glow']};box-shadow:0 0 7px alpha({p['glow']},.44);}}
.av button.primary {{background-image:linear-gradient(100deg,#127d83,#1d647f);border-color:#0d798b;}}
.av button.primary label {{color:white;font-weight:bold;}}
.av button:disabled {{opacity:.50;}}
.av list,.av row,.av viewport,.av scrolledwindow {{background-color:transparent;background-image:none;}}
.av row {{padding:7px;border-radius:11px;border:1px solid transparent;}}
.av row:hover {{border-color:{p['line']};}}
.av row:selected {{background-color:{p['well']};border:1px solid {p['line']};}}
.av .severity {{font-size:11px;font-weight:800;padding:3px 7px;border-radius:8px;}}
.av .severity.critical {{color:#972942;background-color:#f9dbe0;}}
.av .severity.major {{color:#905315;background-color:#ffe8bd;}}
.av .severity.moderate {{color:#155a39;background-color:#d7f0e2;}}
.av .severity.done {{color:#155a39;background-color:#cfeee0;}}
.av .summary {{font-size:13px;font-weight:bold;padding:6px;border-radius:9px;border:1px solid {p['line']};background-color:{p['well']};}}
.av .summary.green {{color:#155a39;background-color:#d7f0e2;border-color:#85bba1;}}
.av .summary.amber {{color:#905315;background-color:#ffe8bd;border-color:#d3a153;}}
.av .summary.red {{color:#972942;background-color:#f9dbe0;border-color:#d17a89;}}
.av .assessment.green {{color:#155a39;background-color:#d7f0e2;padding:5px;border-radius:7px;}}
.av .assessment.amber {{color:#905315;background-color:#ffe8bd;padding:5px;border-radius:7px;}}
.av .assessment.red {{color:#972942;background-color:#f9dbe0;padding:5px;border-radius:7px;}}
.av progressbar trough {{border:1px solid {p['line']};border-radius:8px;min-height:8px;background-color:{p['well']};}}
.av progressbar progress {{background-image:linear-gradient(90deg,#0b8d8a,#55d9c0);border-radius:8px;min-height:8px;}}
/* Force readable foreground/background pairs in the detached GTK popover. */
.scope-popover {{background-color:{p['card']};background-image:none;color:{p['ink']};border:1px solid {p['line']};border-radius:12px;}}
.scope-popover list,.scope-popover viewport,.scope-popover scrolledwindow {{background-color:{p['card']};background-image:none;}}
.scope-popover label {{color:{p['ink']};font-size:13px;text-shadow:none;}}
.scope-popover .scope-heading {{font-size:14px;font-weight:bold;padding:6px;}}
.scope-popover row {{background-color:{p['card']};background-image:none;color:{p['ink']};border:1px solid transparent;border-radius:6px;padding:0;}}
.scope-popover row:hover,.scope-popover row:selected,.scope-popover row:focus {{background-color:{p['well']};background-image:none;border-color:{p['line']};}}
.scope-popover row:hover label,.scope-popover row:selected label,.scope-popover row:focus label {{color:{p['ink']};}}
.av .footer {{border-top:1px solid {p['line']};padding:5px 0;}}
""".replace("#b52f48","#fd9bad" if p is PALETTES["midnight"] else "#b52f48").replace("#945517","#ffcf7e" if p is PALETTES["midnight"] else "#945517").replace("#16846f","#81ebc5" if p is PALETTES["midnight"] else "#16846f").encode())
    def stop_sound(self):
        if self.proc is not None:
            if self.proc.poll() is None:
                try:self.proc.terminate()
                except OSError:pass
            self.proc=None
    def play(self,name):
        if not self.player or not self.sound.get_active():return
        self.stop_sound()
        try:self.proc=subprocess.Popen([self.player,str(BASE/(name+".wav"))],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        except OSError:pass
    def set_running(self,on):
        self.busy=on;self.radar.running=on
        self.scan.set_sensitive(not on);self.scope.set_sensitive(not on);self.stop.set_sensitive(on)
        c=self.engine_status.get_style_context()
        c.remove_class("ready");c.remove_class("running");c.add_class("running" if on else "ready")
        self.engine_status.set_text("●  ANALYSE EN COURS" if on else "●  MOTEUR PRÊT")
        self.sync()
    def start_scan(self,*_):
        if self.busy:return
        self.scan_scope=self.scope.get_active_text() or db.DEFAULT_SCOPE
        self.pending=db.generate(self.scan_scope,self.history)
        self.cancelled=False;self.set_verdict("Analyse en cours…")
        self.results=[];self.selected=None
        for row in self.listbox.get_children():
            if isinstance(row,Gtk.ListBoxRow):self.listbox.remove(row)
        self.radar.reset();self.last_scan=datetime.now()
        self.start_time=time.monotonic();self.duration=9.0+len(self.pending)*.16
        self.progress.set_fraction(0);self.progress.set_text("0 %")
        self.status.set_text("Analyse en cours…");self.stage.set_text(self.scan_scope)
        self.set_running(True);self.detail(None);self.play("scan")
        self.timer=GLib.timeout_add(45,self.tick)
    def tick(self):
        if not self.busy:return False
        elapsed=time.monotonic()-self.start_time
        fraction=min(1.,elapsed/self.duration)
        total=len(self.results)+len(self.pending)
        # Reveal one diagnosis per milestone, never reading any real data.
        limit=int(max(0,(fraction-.10)/.88)*total)
        if fraction>=1:limit=total
        while self.pending and len(self.results)<limit:
            item=self.pending.pop(0);self.reveal(item)
        self.progress.set_fraction(fraction);self.progress.set_text(f"{round(100*fraction)} %")
        self.radar.advance((elapsed/2.5)%1,len(self.results))
        if self.pending:
            self.stage.set_text("Examen du dossier : "+self.pending[0]["zone"]+"…")
        if fraction>=1:
            self.timer=0;self.finish(False);return False
        return True
    def reveal(self,item):
        self.results.append(item)
        key=item["id"];self.history[key]=min(9998,self.history.get(key,0)+1)
        try:store_state(self.history)
        except OSError:self.footer.set_text("Historique non enregistré cette fois.")
        row=Gtk.ListBoxRow();row.item=item
        box=vbox(4);line=hbox(7)
        severity=label(item["verdict"],"severity");severity.set_ellipsize(Pango.EllipsizeMode.END);severity.set_max_width_chars(23);severity.set_tooltip_text(item["level"]+" · "+item["verdict"]);severity.get_style_context().add_class({"Critique":"critical","Majeur":"major","Modéré":"moderate"}[item["level"]]);row.severity=severity
        line.pack_start(severity,True,True,0)
        zone=label("RÉCIDIVE" if item["repeat"] else item["level"],"small");zone.set_ellipsize(Pango.EllipsizeMode.END);line.pack_start(zone,True,True,0)
        box.pack_start(line,False,False,0)
        title=label(item["title"],"metric-title",wrap=True);box.pack_start(title,False,False,0)
        location=label(item["place"],"small");location.set_ellipsize(Pango.EllipsizeMode.END);box.pack_start(location,False,False,0)
        row.add(box);self.listbox.add(row);row.show_all()
        if self.listbox.get_selected_row() is None or item["repeat"]:self.listbox.select_row(row)
        self.status.set_text("ENCORE ÇA ?!" if item["repeat"] else "Nouvelle connerie recensée !")
        self.play("repeat" if item["repeat"] else "alert");self.sync()
    def set_verdict(self,message,tone=None):
        c=self.verdict.get_style_context()
        for cls in ("green","amber","red"):c.remove_class(cls)
        if tone:c.add_class(tone)
        self.verdict.set_text(message);self.verdict.set_tooltip_text(message)
    def finish(self,cancelled):
        self.cancelled=cancelled;self.pending=[];self.set_running(False)
        self.status.set_text("Analyse interrompue" if cancelled else "Analyse terminée")
        self.stage.set_text(f"{len(self.results)} dossier(s) enregistré(s).")
        if not cancelled:
            self.progress.set_fraction(1);self.progress.set_text("100 %")
            grade=db.grade(self.results)
            self.set_verdict(random.choice(db.SUMMARY[grade]),grade)
            self.play("finish-"+grade)
        else:self.set_verdict("Bilan partiel" if self.results else "Analyse annulée")
        self.radar.queue_draw()
    def cancel_scan(self,*_):
        if self.timer:GLib.source_remove(self.timer);self.timer=0
        self.stop_sound();self.finish(True)
    def select(self,_,row):
        self.selected=row.item if row else None;self.detail(self.selected);self.sync()
    def detail(self,item):
        ctx=self.level.get_style_context()
        for cls in ("green","amber","red","assessment"):ctx.remove_class(cls)
        if not item:
            self.level.set_text("DIAGNOSTIC EN ATTENTE")
            self.detail_title.set_text("Sélectionnez une alerte");self.place.set_text("Sélectionnez un dossier dans le registre.")
            self.why.set_text("");self.comment.set_text("");self.solution.set_text("Aucune correction à proposer.");self.method.set_text("");self.outcome.set_text("");return
        ctx.add_class("assessment")
        ctx.add_class("green" if item["fixed"] else {"Critique":"red","Majeur":"amber","Modéré":"green"}[item["level"]])
        self.level.set_text(("DOSSIER CLASSÉ" if item["fixed"] else item["verdict"].upper()+" · "+item["level"])+(" · RÉCIDIVE" if item["repeat"] else ""))
        self.detail_title.set_text(item["title"]);self.place.set_text(item["zone"]+"  •  "+item["place"]);self.why.set_text(item["why"])
        self.comment.set_text(item["comment"]);self.solution.set_text(item["solution"])
        self.method.set_text(item["code"]+"  •  "+item["method"])
        self.outcome.set_text(item["result"] if item["fixed"] else "")
    def sync(self):
        self.metrics["alerts"].set_text(f"{len(self.results):02d}")
        self.metrics["repeat"].set_text(f"{sum(x['repeat'] for x in self.results):02d}")
        self.metrics["fixed"].set_text(f"{sum(x['fixed'] for x in self.results):02d}")
        self.copy.set_sensitive(bool(self.results));self.pdf.set_sensitive(not self.busy and self.last_scan is not None)
        self.fix.set_sensitive(not self.busy and self.selected is not None and not self.selected["fixed"])
        self.fixall.set_sensitive(not self.busy and any(not x["fixed"] for x in self.results))
    def mark(self,item):
        item["fixed"]=True
        for row in self.listbox.get_children():
            if getattr(row,"item",None) is item:
                context=row.severity.get_style_context()
                for k in ("critical","major","moderate"):context.remove_class(k)
                context.add_class("done");row.severity.set_text("RÉSOLU")
                break
    def fix_selected(self,*_):
        if self.busy or not self.selected or self.selected["fixed"]:return
        self.mark(self.selected);self.detail(self.selected);self.sync();self.status.set_text("Correction enregistrée au dossier.")
        self.stage.set_text("Dossier classé ; aucun fichier modifié.");self.play("repair")
    def fix_all(self,*_):
        if self.busy:return
        for item in self.results:self.mark(item)
        self.detail(self.selected);self.sync();self.status.set_text("Gravement rassuré !")
        self.stage.set_text("Toutes les absurdités sont classées.");self.set_verdict("Dossier classé","green");self.play("repair")
    def copy_report(self,*_):
        lines=["pigAnticons • RAPPORT OFFICIEL DU BUREAU DES CONNERIES","Sécurité informatique : pigProtect. pigAnticons ne contrôle pas les appareils.","Date : "+(self.last_scan.strftime("%d/%m/%Y %H:%M") if self.last_scan else "—"),""]
        for i in self.results:
            lines.extend([f"{i['title']} — {i['zone']} ({i['verdict']} · {i['level']})",i["place"],i["why"],i["comment"],"Solution prescrite : "+i["solution"],"État : "+("Classé" if i["fixed"] else "En attente"),""])
        Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD).set_text("\n".join(lines),-1)
        self.footer.set_text("Rapport officiel copié dans le presse-papiers.")
    def report_name(self):
        return "pigAnticons-rapport-"+self.last_scan.strftime("%Y%m%d-%H%M%S")+".pdf"
    def export_pdf(self,*_):
        if self.busy or self.last_scan is None:return
        dialog=Gtk.MessageDialog(transient_for=self,modal=True,message_type=Gtk.MessageType.INFO,buttons=Gtk.ButtonsType.NONE,text="Rapport officiel de la Présipauté")
        dialog.format_secondary_text("Choisissez comment utiliser votre rapport A4 du Bureau des conneries.")
        dialog.add_button("Fermer",Gtk.ResponseType.CANCEL)
        dialog.add_button("Lire le PDF",1)
        dialog.add_button("Enregistrer le PDF",2)
        dialog.add_button("Imprimer…",3)
        choice=dialog.run();dialog.destroy()
        if choice==1:self.preview_report()
        elif choice==2:self.save_report()
        elif choice==3:self.print_report()
    def write_report(self,path):
        report.write_pdf(path,self.results,self.scan_scope,self.last_scan,self.cancelled)
    def save_report(self):
        chooser=Gtk.FileChooserDialog(title="Enregistrer le rapport officiel",parent=self,action=Gtk.FileChooserAction.SAVE)
        chooser.add_buttons("Annuler",Gtk.ResponseType.CANCEL,"Enregistrer",Gtk.ResponseType.ACCEPT)
        chooser.set_do_overwrite_confirmation(True)
        chooser.set_current_name(self.report_name())
        response=chooser.run();name=chooser.get_filename();chooser.destroy()
        if response!=Gtk.ResponseType.ACCEPT or not name:return
        path=Path(name)
        if path.suffix.lower()!=".pdf":
            self.message("Nom du document","Choisissez un nom terminé par .pdf.")
            return
        tmp=None
        try:
            fd,tmp=tempfile.mkstemp(prefix=".pigAnticons-",suffix=".pdf",dir=path.parent)
            os.close(fd)
            self.write_report(tmp)
            os.replace(tmp,path)
            self.footer.set_text("Rapport PDF enregistré : "+path.name)
            self.footer.set_tooltip_text(str(path))
        except Exception as e:self.message("Rapport non enregistré",str(e))
        finally:
            if tmp and os.path.exists(tmp):os.unlink(tmp)
    def preview_report(self):
        directory=None
        try:
            directory=Path(tempfile.mkdtemp(prefix="pigAnticons-"))
            path=directory/self.report_name()
            self.write_report(path);path.chmod(0o600)
        except Exception as e:
            if directory is not None:shutil.rmtree(directory,ignore_errors=True)
            self.message("Rapport non créé",str(e));return
        try:
            if not Gio.AppInfo.launch_default_for_uri(path.as_uri(),None):
                raise RuntimeError("Aucun lecteur PDF par défaut.")
        except Exception as e:
            self.message("Impossible d’ouvrir le PDF",f"{e}\n\nLe rapport est disponible ici :\n{path}")
            return
        self.footer.set_text("Rapport PDF ouvert.")
        self.footer.set_tooltip_text(str(path))
    def print_report(self):
        try:
            pages=report.render_pages(self.results,self.scan_scope,self.last_scan,self.cancelled)
            operation=Gtk.PrintOperation()
            operation.set_job_name(self.report_name())
            operation.set_unit(Gtk.Unit.POINTS)
            setup=Gtk.PageSetup()
            setup.set_paper_size(Gtk.PaperSize.new(Gtk.PAPER_NAME_A4))
            operation.set_default_page_setup(setup)
            operation.set_n_pages(len(pages))
            def draw(_,context,number):
                c=context.get_cairo_context()
                w,h=context.get_width(),context.get_height()
                scale=min(w/report.W,h/report.H)
                c.save()
                c.translate((w-report.W*scale)/2,(h-report.H*scale)/2)
                c.scale(scale,scale)
                c.set_source_surface(pages[number],0,0);c.paint();c.restore()
            operation.connect("draw-page",draw)
            result=operation.run(Gtk.PrintOperationAction.PRINT_DIALOG,self)
            if result==Gtk.PrintOperationResult.ERROR:raise RuntimeError("Le système d’impression a signalé une erreur.")
            if result==Gtk.PrintOperationResult.APPLY:self.footer.set_text("Rapport transmis à l’impression.")
        except Exception as e:self.message("Impression impossible",str(e))
    def message(self,title,body):
        d=Gtk.MessageDialog(transient_for=self,modal=True,message_type=Gtk.MessageType.INFO,buttons=Gtk.ButtonsType.OK,text=title)
        d.format_secondary_text(body);d.run();d.destroy()
    def destroyed(self,*_):
        self.alive=False;self.stop_sound()
        if self.timer:GLib.source_remove(self.timer);self.timer=0

class Application(Gtk.Application):
    def __init__(self):super().__init__(application_id="fr.caussens.pigAnticons")
    def do_activate(self):
        w=self.get_active_window()
        if not w:w=Anticons(self);w.show_all()
        w.present()
if __name__=="__main__":
    GLib.set_prgname("piganticons")
    Application().run()
