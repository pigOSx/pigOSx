#!/usr/bin/python3
import gi
gi.require_version('Gtk','3.0')
gi.require_version('GdkPixbuf','2.0')
from gi.repository import Gtk,Gdk,Gio,GLib,GdkPixbuf
import sys,os,subprocess,threading,json,re
from pathlib import Path
import core
import brandwatch
BASE=Path(__file__).parent
STATE=Path(os.environ.get('XDG_CONFIG_HOME',str(Path.home()/'.config')))/'pigPDF'/'atelier.json'

def label(s,cls=None):
    w=Gtk.Label(label=s,xalign=0)
    if cls:w.get_style_context().add_class(cls)
    return w
def box(vertical=False,spacing=10):
    return Gtk.Box(orientation=Gtk.Orientation.VERTICAL if vertical else Gtk.Orientation.HORIZONTAL,spacing=spacing)
def button(s,icon,fn,primary=False):
    w=Gtk.Button(label=s)
    if icon:
        w.set_image(Gtk.Image.new_from_icon_name(icon,Gtk.IconSize.BUTTON));w.set_always_show_image(True)
    if primary:w.get_style_context().add_class('primary')
    w.connect('clicked',fn);return w
def panel():
    w=box(True,10);w.get_style_context().add_class('panel');return w
def read_recent():
    try:return [str(p) for p in json.loads(STATE.read_text()).get('recent',[]) if isinstance(p,str) and Path(p).is_file()][:30]
    except (OSError,ValueError,TypeError,AttributeError):return []

def desktop_theme():
    gtk=Gtk.Settings.get_default().get_property('gtk-theme-name') or ''
    schema=Gio.SettingsSchemaSource.get_default()
    theme=schema.lookup('org.cinnamon.theme', True) if schema else None
    name=Gio.Settings.new_full(theme,None,None).get_string('name') if theme else gtk
    return core.theme_key(name,gtk)

def start_editor(action,paths,theme):
    if any(not Path(p).is_file() for p in paths):
        raise RuntimeError('Un fichier sélectionné est introuvable.')
    proc=subprocess.Popen(core.command(action,paths,theme),stdin=subprocess.DEVNULL,
                        stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,start_new_session=True)
    identity=brandwatch.token(proc.pid)
    if identity and os.environ.get('DISPLAY') and os.environ.get('XDG_SESSION_TYPE')!='wayland':
        try:
            subprocess.Popen(['/usr/bin/python3',str(BASE/'brandwatch.py'),str(proc.pid),identity],
                             stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,
                             stderr=subprocess.DEVNULL,start_new_session=True)
        except OSError:
            pass
    return proc

class Atelier(Gtk.ApplicationWindow):
    def __init__(self,application):
        super().__init__(application=application,title='pigPDF '+core.VERSION+' — Glass Signature')
        self.set_default_size(1280,790);self.set_size_request(900,620)
        self.set_icon_from_file(str(BASE/'pigpdf.png'));self.get_style_context().add_class('pigpdf')
        self.recent=read_recent();self.file=None;self.page=1;self.pages=0;self.request=0;self.running=True;self.pix=None;self.zoom=1.0;self.working=False;self.meta_data={}
        self.connect('destroy',lambda *_:setattr(self,'running',False))
        root=box(True,11);root.set_border_width(16);self.add(root)
        hero=box(False,16);hero.get_style_context().add_class('hero');root.pack_start(hero,False,False,0)
        hero.pack_start(Gtk.Image.new_from_pixbuf(GdkPixbuf.Pixbuf.new_from_file_at_scale(str(BASE/'pigpdf.png'),76,76,True)),False,False,0)
        titles=box(True,3);titles.set_valign(Gtk.Align.CENTER);titles.pack_start(label('pigPDF '+core.VERSION,'brand'),False,False,0)
        titles.pack_start(label('Atelier documentaire · Présipauté de Caussens','quiet'),False,False,0)
        hero.pack_start(titles,True,True,0)
        self.engine_label=label('Moteur PDF','quiet');self.engine_label.set_tooltip_text('Moteur officiel PdfCraft');self.engine_label.set_valign(Gtk.Align.CENTER);hero.pack_end(self.engine_label,False,False,0)
        bar=box();root.pack_start(bar,False,False,0)
        bar.pack_start(button('Ouvrir un PDF','document-open-symbolic',lambda *_:self.pick('open'),True),False,False,0)
        bar.pack_start(button('Fusionner','list-add-symbolic',lambda *_:self.pick('combine')),False,False,0)
        bar.pack_start(button('Images → PDF','image-x-generic-symbolic',lambda *_:self.pick('images')),False,False,0)
        bar.pack_end(button('Modifier le PDF','document-edit-symbolic',lambda *_:self.launch('edit',[self.file] if self.file else []),True),False,False,0)
        bar.pack_end(button('Lire / imprimer','document-print-symbolic',lambda *_:self.launch('read',[self.file] if self.file else [])),False,False,0)
        content=box(False,13);root.pack_start(content,True,True,0)
        left=panel();left.set_size_request(200,-1);content.pack_start(left,False,False,0)
        left.pack_start(label('Documents récents','heading'),False,False,0)
        self.recents=Gtk.ListBox();self.recents.set_selection_mode(Gtk.SelectionMode.NONE);self.recents.connect('row-activated',lambda _l,row:self.select(row.path))
        sc=Gtk.ScrolledWindow();sc.set_policy(Gtk.PolicyType.NEVER,Gtk.PolicyType.AUTOMATIC);sc.add(self.recents);left.pack_start(sc,True,True,0)
        left.pack_end(button('Effacer la liste','edit-clear-symbolic',lambda *_:self.clear_recent()),False,False,0)
        middle=panel();content.pack_start(middle,True,True,0)
        self.filename=label('Aucun document ouvert','heading');self.filename.set_ellipsize(3);middle.pack_start(self.filename,False,False,0)
        self.meta=label('Choisissez un fichier ou déposez-le ici.','quiet');self.meta.set_line_wrap(True);middle.pack_start(self.meta,False,False,0)
        searchbar=box(False,6)
        self.search=Gtk.SearchEntry();self.search.set_placeholder_text('Rechercher dans le texte du PDF…');self.search.connect('activate',lambda *_:self.find_text())
        searchbar.pack_start(self.search,True,True,0)
        self.findbutton=button('Chercher','edit-find-symbolic',lambda *_:self.find_text());searchbar.pack_end(self.findbutton,False,False,0)
        middle.pack_start(searchbar,False,False,0)
        self.preview_area=Gtk.ScrolledWindow();self.preview_area.get_style_context().add_class('preview');self.preview_area.set_policy(Gtk.PolicyType.AUTOMATIC,Gtk.PolicyType.AUTOMATIC)
        previewbox=box(True,8);previewbox.set_halign(Gtk.Align.CENTER);previewbox.set_valign(Gtk.Align.CENTER)
        self.image=Gtk.Image.new_from_icon_name('application-pdf',Gtk.IconSize.DIALOG);self.image.set_pixel_size(95);previewbox.pack_start(self.image,False,False,0)
        self.hint=label('Votre document apparaîtra ici.','quiet');self.hint.set_line_wrap(True);previewbox.pack_start(self.hint,False,False,0)
        self.preview_area.add(previewbox);middle.pack_start(self.preview_area,True,True,0)
        self.preview_area.connect('size-allocate',lambda *_:self.fit())
        pages=box();middle.pack_end(pages,False,False,0)
        self.prev=button('','go-previous-symbolic',lambda *_:self.change_page(-1));pages.pack_start(self.prev,False,False,0)
        self.pageentry=Gtk.Entry();self.pageentry.set_width_chars(4);self.pageentry.set_alignment(.5);self.pageentry.set_input_purpose(Gtk.InputPurpose.DIGITS);self.pageentry.connect('activate',self.goto_page);pages.pack_start(self.pageentry,False,False,0)
        self.pageno=label('—','quiet');pages.pack_start(self.pageno,False,False,0)
        self.next=button('','go-next-symbolic',lambda *_:self.change_page(1));pages.pack_start(self.next,False,False,0)
        self.zoomchoice=Gtk.ComboBoxText()
        for txt in ('Ajuster','125 %','150 %','200 %','250 %'):self.zoomchoice.append_text(txt)
        self.zoomchoice.set_active(0);self.zoomchoice.connect('changed',self.change_zoom);pages.pack_end(self.zoomchoice,False,False,0)
        self.toolswitch=Gtk.ToggleButton(label='Outils');self.toolswitch.set_active(True);pages.pack_end(self.toolswitch,False,False,0)
        self.right_reveal=Gtk.Revealer();self.right_reveal.set_transition_type(Gtk.RevealerTransitionType.SLIDE_LEFT);self.right_reveal.set_reveal_child(True)
        self.toolswitch.connect('toggled',lambda b:self.right_reveal.set_reveal_child(b.get_active()))
        right=panel();right.set_size_request(230,-1);self.right_reveal.add(right);content.pack_end(self.right_reveal,False,False,0)
        right.pack_start(label('Outils documentaires','heading'),False,False,0)
        tools_scroll=Gtk.ScrolledWindow();tools_scroll.set_policy(Gtk.PolicyType.NEVER,Gtk.PolicyType.AUTOMATIC);right.pack_start(tools_scroll,True,True,0)
        tools=box(True,8);tools_scroll.add(tools)
        tools.pack_start(label('Édition avancée','quiet'),False,False,0)
        self.actions=[]
        for title,desc,ico,action in [
           ('Lire et imprimer','Lecture, recherche, impression','document-print-symbolic','read'),
           ('Modifier et annoter','Texte, commentaires et outils','document-edit-symbolic','edit'),
           ('Organiser les pages','Réordonner et gérer les pages','view-grid-symbolic','organize'),
           ('Convertir','Export et conversion','document-save-as-symbolic','convert'),
           ('Remplir et signer','Formulaires et signatures','document-send-symbolic','sign')]:
            b=Gtk.Button();b.get_style_context().add_class('task')
            row=box(False,9);row.pack_start(Gtk.Image.new_from_icon_name(ico,Gtk.IconSize.DND),False,False,0)
            col=box(True,3);col.pack_start(label(title,'task-title'),False,False,0);d=label(desc,'quiet');d.set_line_wrap(True);d.set_max_width_chars(23);col.pack_start(d,False,False,0);row.pack_start(col,True,True,0);b.add(row)
            b.connect('clicked',lambda _,a=action:self.launch(a,[self.file]));tools.pack_start(b,False,False,0);self.actions.append(b)
        tools.pack_start(Gtk.Separator(orientation=Gtk.Orientation.HORIZONTAL),False,False,0)
        tools.pack_start(label('Outils locaux','quiet'),False,False,0)
        for t,ico,fn in [('Extraire des pages','edit-copy-symbolic',self.extract),('Exporter la page en PNG','image-x-generic-symbolic',self.export_png),('Exporter le texte','document-save-as-symbolic',self.export_txt),('Propriétés du PDF','dialog-information-symbolic',self.properties)]:
            b=button(t,ico,fn);tools.pack_start(b,False,False,0);self.actions.append(b)
        footer=box();footer.get_style_context().add_class('footer');root.pack_end(footer,False,False,0)
        self.status=label('Prêt.','quiet');self.status.set_ellipsize(3);footer.pack_start(self.status,True,True,0)
        footer.pack_end(label('Glass Signature · '+core.VERSION,'quiet'),False,False,0)
        self.css=Gtk.CssProvider();Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(),self.css,Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        self.theme=None
        try:
            schema=Gio.SettingsSchemaSource.get_default().lookup('org.cinnamon.theme',True)
            if schema:self.theme=Gio.Settings.new_full(schema,None,None);self.theme.connect('changed::name',lambda *_:self.style())
        except Exception:pass
        Gtk.Settings.get_default().connect('notify::gtk-theme-name',lambda *_:self.style());self.style()
        self.drag_dest_set(Gtk.DestDefaults.ALL,[Gtk.TargetEntry.new('text/uri-list',0,0)],Gdk.DragAction.COPY);self.connect('drag-data-received',self.drop)
        self.refresh_recent();self.sync();self.connect('key-press-event',self.keys)
        if core.engine():threading.Thread(target=self.version,daemon=True).start()
        else:self.engine_label.set_text('Moteur PDF absent')
    def version(self):
        try:
            s=subprocess.check_output([core.engine(),'--version'],text=True,timeout=5).strip()
            m=re.search(r'\b\d+\.\d+(?:\.\d+)?\b',s)
            GLib.idle_add(self.engine_label.set_text,'Moteur '+m[0] if m else 'Moteur PDF actif')
        except (OSError,subprocess.SubprocessError,TypeError):pass
    def style(self):
        gtk=Gtk.Settings.get_default().get_property('gtk-theme-name') or ''
        self.key=core.theme_key(self.theme.get_string('name') if self.theme else gtk,gtk)
        self.css.load_from_data(core.css(self.key).encode())
    def error(self,text):
        dlg=Gtk.MessageDialog(transient_for=self,modal=True,message_type=Gtk.MessageType.INFO,buttons=Gtk.ButtonsType.OK,text=text);dlg.run();dlg.destroy()
    def remember(self,p):
        p=str(p);self.recent=[p]+[x for x in self.recent if x!=p][:29]
        self.save_recent();self.refresh_recent()
    def save_recent(self):
        try:
            STATE.parent.mkdir(parents=True,exist_ok=True)
            tmp=STATE.with_suffix('.tmp');tmp.write_text(json.dumps({'recent':self.recent},ensure_ascii=False));os.replace(tmp,STATE)
        except OSError:self.status.set_text('Historique non enregistré.')
    def clear_recent(self):
        self.recent=[];self.save_recent();self.refresh_recent()
    def refresh_recent(self):
        for row in self.recents.get_children():self.recents.remove(row)
        for p in self.recent:
            if not Path(p).is_file():continue
            row=Gtk.ListBoxRow();row.path=p;col=box(True,2)
            n=label(Path(p).name);n.set_ellipsize(3);col.pack_start(n,False,False,0)
            loc=label(str(Path(p).parent),'quiet');loc.set_ellipsize(3);col.pack_start(loc,False,False,0);row.add(col);self.recents.add(row)
        self.recents.show_all()
    def pick(self,action):
        title={'open':'Ouvrir un document PDF','combine':'Choisir les PDF à fusionner','images':'Choisir les images'}[action]
        d=Gtk.FileChooserDialog(title=title,transient_for=self,action=Gtk.FileChooserAction.OPEN)
        d.add_buttons('Annuler',Gtk.ResponseType.CANCEL,'Choisir',Gtk.ResponseType.OK)
        d.set_select_multiple(action!='open');d.set_local_only(True)
        f=Gtk.FileFilter();f.set_name('Images' if action=='images' else 'Documents PDF')
        if action=='images':f.add_pixbuf_formats()
        else:f.add_mime_type('application/pdf');f.add_pattern('*.pdf');f.add_pattern('*.PDF')
        d.add_filter(f);paths=d.get_filenames() if d.run()==Gtk.ResponseType.OK else [];d.destroy()
        if not paths:return
        if action=='open':self.get_application().open_direct(paths)
        else:self.launch(action,paths)
    def drop(self,widget,ctx,x,y,data,info,time):
        files=[]
        for uri in data.get_uris() or []:
            p=Gio.File.new_for_uri(uri).get_path()
            if p and Path(p).is_file() and Path(p).suffix.lower()=='.pdf':files.append(p)
        if files:self.select(files[0])
        ctx.finish(bool(files),False,time)
    def select(self,p):
        p=Path(p)
        if not p.is_file():self.error('Ce fichier n’est plus disponible.');return
        self.file=p;self.page=1;self.pages=0;self.meta_data={};self.filename.set_text(p.name);self.meta.set_text('Lecture des informations…')
        self.remember(p);self.render(True);self.sync()
    def change_page(self,d):
        if self.file and 1<=self.page+d<=self.pages:self.page+=d;self.render(False);self.sync()
    def render(self,info):
        self.request+=1;token=self.request;p=self.file;page=self.page
        self.pix=None;self.image.clear();self.hint.set_text('Chargement…');self.hint.show()
        def work():
            data,msg=core.metadata(p) if info else ({},'')
            png,err=core.preview(p,page)
            GLib.idle_add(self.received,token,info,data,msg,png,err)
        threading.Thread(target=work,daemon=True).start()
    def received(self,token,info,data,msg,png,err):
        if not self.running or token!=self.request:return False
        if info:
            self.meta_data=data
            try:self.pages=int(data.get('Pages','0'))
            except ValueError:self.pages=0
            self.meta.set_text(f"{self.pages} page(s)  ·  {self.file.stat().st_size/1024:.1f} Kio" if self.pages and self.file.is_file() else msg or 'Document PDF')
        if png:
            try:
                loader=GdkPixbuf.PixbufLoader.new_with_type('png');loader.write(png);loader.close();self.pix=loader.get_pixbuf()
                self.hint.hide();self.fit()
            except GLib.Error:self.hint.set_text('Aperçu illisible.')
        else:self.hint.set_text(err or 'Aperçu indisponible.')
        self.sync();return False
    def fit(self):
        if not self.pix:return
        a=self.preview_area.get_allocation()
        w,h=self.pix.get_width(),self.pix.get_height()
        if a.width<50 or a.height<50:return
        ratio=min((a.width-28)/w,(a.height-28)/h,1.0)*self.zoom
        target=(max(1,int(w*ratio)),max(1,int(h*ratio)))
        existing=self.image.get_pixbuf()
        if existing and (existing.get_width(),existing.get_height())==target:return
        self.image.set_from_pixbuf(self.pix.scale_simple(*target,GdkPixbuf.InterpType.BILINEAR))
    def sync(self):
        self.prev.set_sensitive(self.page>1);self.next.set_sensitive(self.page<self.pages)
        self.pageno.set_text(f'/ {self.pages}' if self.pages else '—')
        self.pageentry.set_text(str(self.page) if self.file else '')
        self.pageentry.set_sensitive(self.pages>0)
        self.findbutton.set_sensitive(self.file is not None and not self.working)
        self.search.set_sensitive(self.file is not None)
        for b in self.actions:b.set_sensitive(self.file is not None and not self.working)
    def change_zoom(self,w):
        self.zoom=(1.0,1.25,1.5,2.0,2.5)[max(0,w.get_active())];self.fit()
    def goto_page(self,w):
        try:n=int(w.get_text())
        except ValueError:n=self.page
        if 1<=n<=self.pages and n!=self.page:
            self.page=n;self.render(False)
        self.sync()
    def keys(self,w,event):
        ctrl=bool(event.state&Gdk.ModifierType.CONTROL_MASK)
        if ctrl and event.keyval in (Gdk.KEY_o,Gdk.KEY_O):self.pick('open');return True
        if ctrl and event.keyval in (Gdk.KEY_f,Gdk.KEY_F):self.search.grab_focus();return True
        return False
    def task(self,title,work,done=None):
        if self.working:return
        self.working=True;self.status.set_text(title+'…');self.sync()
        def execute():
            result=None;err=None
            try:result=work()
            except Exception as e:err=str(e)
            GLib.idle_add(finish,result,err)
        def finish(result,err):
            if not self.running:return False
            self.working=False;self.sync()
            self.status.set_text('Opération interrompue.' if err else 'Terminé.')
            if err:self.error(err)
            elif done:done(result)
            return False
        threading.Thread(target=execute,daemon=True).start()
    def find_text(self):
        if not self.file or not self.search.get_text().strip():return
        p=self.file;q=self.search.get_text()
        def present(hits):
            if p!=self.file:return
            if not hits:self.error('Aucun résultat dans le texte extractible. Un PDF numérisé peut nécessiter un OCR dans PdfCraft.');return
            d=Gtk.Dialog(title='Résultats de recherche',transient_for=self,modal=True);d.set_default_size(690,460)
            d.add_buttons('Fermer',Gtk.ResponseType.CANCEL,'Aller à la page',Gtk.ResponseType.OK)
            store=Gtk.ListStore(int,str)
            for page,line in hits:store.append([page,line])
            tree=Gtk.TreeView(model=store);tree.append_column(Gtk.TreeViewColumn('Page',Gtk.CellRendererText(),text=0))
            col=Gtk.TreeViewColumn('Extrait du texte',Gtk.CellRendererText(),text=1);col.set_expand(True);tree.append_column(col)
            tree.connect('row-activated',lambda *_:d.response(Gtk.ResponseType.OK))
            scroll=Gtk.ScrolledWindow();scroll.add(tree);d.get_content_area().pack_start(scroll,True,True,10);d.show_all()
            if d.run()==Gtk.ResponseType.OK:
                model,it=tree.get_selection().get_selected()
                if it is not None:
                    num=model[it][0]
                    if 1<=num<=self.pages:self.page=num;self.render(False);self.sync()
            d.destroy()
        self.task('Recherche du texte',lambda:core.search_text(p,q),present)
    def save_to(self,title,suffix,stem):
        d=Gtk.FileChooserDialog(title=title,transient_for=self,action=Gtk.FileChooserAction.SAVE)
        d.set_do_overwrite_confirmation(True);d.set_current_name(stem+suffix)
        d.add_buttons('Annuler',Gtk.ResponseType.CANCEL,'Enregistrer',Gtk.ResponseType.OK)
        path=d.get_filename() if d.run()==Gtk.ResponseType.OK else None;d.destroy()
        if path and not path.casefold().endswith(suffix):
            self.error('Le nom doit se terminer par '+suffix+' ; choisissez un nom complet.');return None
        return Path(path) if path else None
    def export_png(self,*_):
        if not self.file:return
        p=self.file;page=self.page
        dest=self.save_to('Exporter la page en PNG','.png',p.stem+'-page-'+str(page))
        if dest:self.task('Export de la page',lambda:core.export_image(p,page,dest),lambda _:self.status.set_text('Image enregistrée : '+dest.name))
    def export_txt(self,*_):
        if not self.file:return
        p=self.file;dest=self.save_to('Exporter le texte','.txt',p.stem)
        if dest:self.task('Export du texte',lambda:core.export_text(p,dest),lambda _:self.status.set_text('Texte enregistré : '+dest.name))
    def extract(self,*_):
        if not self.file or not self.pages:self.error('Le nombre de pages est indisponible. Utilisez l’éditeur PdfCraft.');return
        p=self.file
        d=Gtk.Dialog(title='Extraire une plage de pages',transient_for=self,modal=True)
        d.add_buttons('Annuler',Gtk.ResponseType.CANCEL,'Continuer',Gtk.ResponseType.OK)
        area=d.get_content_area();area.set_border_width(14);area.set_spacing(12)
        notice=label('Création d’une copie PDF, sans modifier l’original. Les signatures numériques et certains éléments interactifs ne sont pas préservés.');notice.set_line_wrap(True);notice.set_max_width_chars(55);area.pack_start(notice,False,False,0)
        controls=box();area.pack_start(controls,False,False,0)
        first=Gtk.SpinButton.new_with_range(1,self.pages,1);first.set_value(self.page)
        last=Gtk.SpinButton.new_with_range(1,self.pages,1);last.set_value(self.page)
        controls.pack_start(label('De'),False,False,0);controls.pack_start(first,True,True,0);controls.pack_start(label('à'),False,False,0);controls.pack_start(last,True,True,0)
        d.show_all();ok=d.run()==Gtk.ResponseType.OK;a,b=first.get_value_as_int(),last.get_value_as_int();d.destroy()
        if not ok:return
        if not 1<=a<=b<=self.pages or b-a>=200:self.error('Choisissez une plage de 1 à 200 pages dans le bon ordre.');return
        dest=self.save_to('Enregistrer les pages extraites','.pdf',p.stem+f'-pages-{a}-{b}')
        if dest:self.task('Extraction des pages',lambda:core.extract_range(p,a,b,dest),lambda _:self.status.set_text('PDF créé : '+dest.name))
    def properties(self,*_):
        if not self.file:return
        data=self.meta_data
        fields=(('Title','Titre'),('Author','Auteur'),('Pages','Pages'),('Page size','Format'),('PDF version','Version PDF'),('Encrypted','Chiffré'),('File size','Taille'))
        text='\n'.join(f'{name} : {data[k]}' for k,name in fields if k in data)
        self.error(text or 'Informations indisponibles pour ce document.')
    def launch(self,action,paths):
        try:
            paths=[p for p in paths if p is not None]
            proc=start_editor(action,paths,self.key)
            self.status.set_text('Ouverture de l’éditeur…')
            GLib.timeout_add(500,self.watch,proc)
        except (OSError,RuntimeError) as e:self.error(str(e))
    def watch(self,proc):
        if not self.running:return False
        rc=proc.poll()
        if rc is None:return True
        self.status.set_text('Éditeur fermé.' if rc==0 else f'PdfCraft s’est arrêté (code {rc}).')
        return False

class App(Gtk.Application):
    def __init__(self):super().__init__(application_id='fr.caussens.pigPDF',flags=Gio.ApplicationFlags.HANDLES_OPEN)
    def window(self):
        w=self.get_active_window()
        if not w:w=Atelier(self);w.show_all()
        w.present();return w
    def do_activate(self):self.window()
    def do_open(self,files,n,hint):
        paths=[f.get_path() for f in files]
        paths=[p for p in paths if p and Path(p).is_file()]
        if not paths:
            self.window()
            return
        self.open_direct(paths)
    def open_direct(self,paths):
        if not core.engine():
            self.prepare_engine(paths)
            return
        try:
            proc=start_editor('edit',paths,desktop_theme())
        except (OSError,RuntimeError) as error:
            self.fallback(paths,error)
            return
        # The atelier is not opened unless the editor fails immediately.
        self.hold()
        def verify_start():
            if proc.poll() not in (None,0):
                self.fallback(paths,RuntimeError('Le moteur PDF n’a pas pu ouvrir le document.'))
            self.release()
            return False
        GLib.timeout_add(900,verify_start)
    def fallback(self,paths,error):
        w=self.window()
        for p in reversed(paths[1:]):w.remember(p)
        w.select(paths[0]);w.error(str(error))
    def prepare_engine(self,paths):
        if getattr(self,'_installing',False):
            self._pending_paths.extend(paths)
            return
        self._installing=True
        self._pending_paths=list(paths)
        self.hold()
        dialog=Gtk.MessageDialog(modal=True,message_type=Gtk.MessageType.INFO,buttons=Gtk.ButtonsType.NONE,
            text='Préparation du moteur PDF')
        dialog.format_secondary_text('Premier lancement uniquement : téléchargement du moteur libre PdfCraft si nécessaire. Aucun abonnement requis.')
        dialog.set_deletable(False);dialog.show_all()
        def finish(error):
            dialog.destroy()
            self._installing=False
            pending=self._pending_paths
            if error:self.fallback(pending,error)
            elif core.engine():self.open_direct(pending)
            else:self.fallback(pending,RuntimeError('Le moteur PDF reste indisponible.'))
            self.release()
            return False
        def worker():
            try:
                from engine_setup import ensure
                ensure(Path(os.environ.get('XDG_DATA_HOME') or Path.home()/'.local/share'))
                GLib.idle_add(finish,None)
            except Exception as error:
                GLib.idle_add(finish,error)
        threading.Thread(target=worker,daemon=True).start()
if __name__=='__main__':
    GLib.set_prgname('pigpdf');Gdk.set_program_class('pigpdf');App().run(sys.argv)
