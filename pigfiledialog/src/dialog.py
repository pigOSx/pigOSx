"""One theme-native selector for files, folders and images."""
import os
from pathlib import Path
import threading
import gi
gi.require_version("Gtk","3.0")
from gi.repository import Gtk, Gdk, Gio, GLib, GdkPixbuf, Pango
if __package__:
    from . import core
else:
    import core

class FileDialog(Gtk.Dialog):
    def __init__(self,mode="open",title="Ouvrir un fichier",options=None,app_id="",parent_window="",done=None,parent=None):
        super().__init__(title=title or "Choisir un fichier")
        if parent is not None:
            self.set_transient_for(parent);self.set_destroy_with_parent(True)
        self.set_default_size(1120,700);self.set_size_request(740,480)
        self.set_icon_name("pigfiledialog")
        self.mode=mode;self.opts=options or {};self.done=done;self.app_id=app_id;self.parent_window=parent_window
        self.set_modal(bool(self.opts.get("modal",True)))
        self.directory=mode=="savefiles" or (mode=="open" and self.opts.get("directory",False))
        self.multiple=mode=="open" and self.opts.get("multiple",False)
        self.prefs=core.load_preferences()
        self.current,name=core.initial_location(self.opts)
        self.query="";self.filter=None;self.entries=[];self.token=0;self.dead=False;self.back=[];self.forward=[]
        self.icons={};self.selected=[];self.thumb_token=0;self.thumb_requested=set();self.thumb_timer=0
        self.set_border_width(0)
        self.add_button("Annuler",Gtk.ResponseType.CANCEL)
        accept=self.opts.get("accept_label") or ("Enregistrer" if mode!="open" else ("Choisir ce dossier" if self.directory else "Ouvrir"))
        self.accept=self.add_button(accept,Gtk.ResponseType.OK)
        self.accept.get_style_context().add_class("suggested-action")
        self.accept.set_sensitive(False)
        self.connect("response",self.response)
        self.connect("destroy",self.destroyed)
        self.connect("key-press-event",self.key_pressed)
        self.connect("realize",self.attach_parent)
        self.set_default_response(Gtk.ResponseType.OK)
        self.build(name)
        self.show_all()
        self.apply_view(self.prefs["view"])
        self.navigate(self.current,record=False)

    def label(self,text="",cls=None):
        w=Gtk.Label(label=text,xalign=0)
        if cls:w.get_style_context().add_class(cls)
        return w

    def button(self,icon,tooltip,callback,text=None):
        w=Gtk.Button(label=text) if text else Gtk.Button.new_from_icon_name(icon,Gtk.IconSize.BUTTON)
        w.set_tooltip_text(tooltip);w.connect("clicked",callback)
        return w

    def pack(self,box,child,expand=False,pad=0):
        box.pack_start(child,expand,expand,pad)
        return child

    def build(self,name):
        root=self.get_content_area()
        root.set_spacing(12);root.set_border_width(14)
        top=Gtk.Box(spacing=10)
        icon=Gtk.Image.new_from_icon_name("pigfiledialog",Gtk.IconSize.DIALOG);icon.set_pixel_size(46)
        self.pack(top,icon)
        brand=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=2)
        heading=self.label("pigFileDialog","title");heading.set_markup("<span size='large' weight='bold'>pigFileDialog</span>")
        self.pack(brand,heading)
        title_label=self.label(core.display(self.get_title()))
        title_label.set_ellipsize(Pango.EllipsizeMode.END);self.pack(brand,title_label)
        if self.app_id:self.pack(brand,self.label("Application : "+core.display(self.app_id),"dim-label"))
        self.pack(top,brand,True)
        version=self.label("v"+core.VERSION,"dim-label");self.pack(top,version)
        self.pack(root,top)
        toolbar=Gtk.Box(spacing=6)
        self.backward=self.pack(toolbar,self.button("go-previous-symbolic","Dossier précédent",lambda *_:self.go_back()))
        self.next=self.pack(toolbar,self.button("go-next-symbolic","Dossier suivant",lambda *_:self.go_forward()))
        self.up=self.pack(toolbar,self.button("go-up-symbolic","Dossier parent",lambda *_:self.navigate(self.current.parent)))
        self.path=Gtk.Entry();self.path.set_placeholder_text("Chemin du dossier (Ctrl+L)")
        self.path.connect("activate",self.path_entered);self.pack(toolbar,self.path,True)
        self.pack(toolbar,self.button("view-refresh-symbolic","Actualiser",lambda *_:self.reload()))
        self.favorite=self.pack(toolbar,self.button("starred-symbolic","Ajouter ou retirer ce dossier des favoris",lambda *_:self.toggle_favorite()))
        self.pack(root,toolbar)
        main=Gtk.Box(spacing=14);self.pack(root,main,True)
        sidebar=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=8);sidebar.set_size_request(168,-1)
        self.pack(main,sidebar)
        self.pack(sidebar,self.label("EMPLACEMENTS","dim-label"))
        sidebar_scroll=Gtk.ScrolledWindow();sidebar_scroll.set_policy(Gtk.PolicyType.NEVER,Gtk.PolicyType.AUTOMATIC);self.pack(sidebar,sidebar_scroll,True)
        self.places=Gtk.ListBox();self.places.set_selection_mode(Gtk.SelectionMode.NONE)
        self.places.connect("row-activated",lambda _l,r:self.navigate(r.location))
        sidebar_scroll.add(self.places);self.refresh_places()
        self.pack(main,Gtk.Separator(orientation=Gtk.Orientation.VERTICAL))
        center=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=8);self.pack(main,center,True)
        controls=Gtk.Box(spacing=6);self.pack(center,controls)
        self.search=Gtk.SearchEntry();self.search.set_placeholder_text("Rechercher dans ce dossier");self.search.connect("search-changed",self.search_changed);self.pack(controls,self.search,True)
        self.view_buttons={}
        group=Gtk.Box(spacing=0);group.get_style_context().add_class("linked")
        for mode,ico,caption in (("grid","view-grid-symbolic","Grille"),("list","view-list-symbolic","Liste"),("details","view-list-details-symbolic","Détails")):
            b=Gtk.ToggleButton(label=caption)
            b.set_tooltip_text(caption);b.connect("toggled",lambda btn,v=mode:self.set_view(btn,v));self.pack(group,b);self.view_buttons[mode]=b
        self.pack(controls,group)
        self.sort=Gtk.ComboBoxText()
        for k,v in (("name","Nom"),("date","Date"),("size","Taille"),("type","Type")):self.sort.append(k,v)
        self.sort.set_active_id(self.prefs["sort"]);self.sort.connect("changed",self.sort_changed);self.pack(controls,self.sort)
        self.desc=Gtk.ToggleButton(label="↓");self.desc.set_tooltip_text("Ordre décroissant");self.desc.set_active(self.prefs["descending"]);self.desc.connect("toggled",self.sort_changed);self.pack(controls,self.desc)
        self.hidden=Gtk.CheckButton(label="Cachés");self.hidden.set_active(self.prefs["hidden"]);self.hidden.connect("toggled",self.hidden_changed);self.pack(controls,self.hidden)
        self.stack=Gtk.Stack();self.pack(center,self.stack,True)
        # Shared row index in both models; paths stay as Python objects so a non-UTF8 filename is safe.
        self.gridstore=Gtk.ListStore(GdkPixbuf.Pixbuf,str,int)
        self.grid=Gtk.IconView.new_with_model(self.gridstore);self.grid.set_pixbuf_column(0);self.grid.set_text_column(1)
        self.grid.set_item_width(140);self.grid.set_margin(8);self.grid.set_row_spacing(10);self.grid.set_column_spacing(10)
        self.grid.set_activate_on_single_click(False);self.grid.connect("item-activated",self.grid_activate)
        self.grid.connect("selection-changed",lambda *_:self.selection_changed("grid"))
        self.lststore=Gtk.ListStore(GdkPixbuf.Pixbuf,str,str,str,str,int)
        self.list=Gtk.TreeView.new_with_model(self.lststore);self.list.set_enable_search(False)
        self.list.connect("row-activated",self.list_activate)
        self.list.get_selection().connect("changed",lambda *_:self.selection_changed("list"))
        col=Gtk.TreeViewColumn("Nom");pix=Gtk.CellRendererPixbuf();col.pack_start(pix,False);col.add_attribute(pix,"pixbuf",0)
        namecell=Gtk.CellRendererText();namecell.set_property("ellipsize",Pango.EllipsizeMode.END);col.pack_start(namecell,True);col.add_attribute(namecell,"text",1)
        col.set_expand(True);col.set_resizable(True);col.set_min_width(210);self.list.append_column(col)
        self.extra_cols=[]
        for i,n in ((2,"Taille"),(3,"Type"),(4,"Modifié")):
            col=Gtk.TreeViewColumn(n,Gtk.CellRendererText(),text=i);col.set_resizable(True);self.list.append_column(col);self.extra_cols.append(col)
        sel=Gtk.SelectionMode.MULTIPLE if self.multiple else Gtk.SelectionMode.SINGLE
        self.grid.set_selection_mode(sel);self.list.get_selection().set_mode(sel)
        for key,w in (("grid",self.grid),("list",self.list)):
            sw=Gtk.ScrolledWindow();sw.set_policy(Gtk.PolicyType.AUTOMATIC,Gtk.PolicyType.AUTOMATIC)
            sw.set_shadow_type(Gtk.ShadowType.IN);sw.add(w);self.stack.add_named(sw,key)
            if key=="grid":
                sw.get_vadjustment().connect("value-changed",lambda *_:self.schedule_thumbs())
                sw.connect("size-allocate",lambda *_:self.schedule_thumbs())
        bottom=Gtk.Box(spacing=8);self.pack(center,bottom)
        self.status=self.pack(bottom,self.label("Chargement…","dim-label"),True)
        if self.mode!="open" or self.directory:
            self.pack(bottom,self.button("folder-new-symbolic","Créer un dossier",self.new_folder,"Nouveau dossier"))
        self.preview_box=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=10);self.preview_box.set_size_request(188,-1)
        self.pack(main,Gtk.Separator(orientation=Gtk.Orientation.VERTICAL));self.pack(main,self.preview_box)
        self.pack(self.preview_box,self.label("APERÇU","dim-label"))
        self.preview=Gtk.Image.new_from_icon_name("document-open-symbolic",Gtk.IconSize.DIALOG);self.preview.set_pixel_size(84)
        self.pack(self.preview_box,self.preview)
        self.preview_title=self.label("Aucune sélection");self.preview_title.set_line_wrap(True);self.preview_title.set_max_width_chars(23)
        self.pack(self.preview_box,self.preview_title)
        self.preview_info=self.label("Sélectionne un élément pour voir ses informations.","dim-label");self.preview_info.set_line_wrap(True);self.preview_info.set_max_width_chars(23);self.pack(self.preview_box,self.preview_info)
        self.name=None
        if self.mode=="save":
            row=Gtk.Box(spacing=8);self.pack(root,row)
            self.pack(row,self.label("Nom du fichier :"))
            self.name=Gtk.Entry();self.name.set_text(core.display(name));self.name.connect("changed",lambda *_:self.update_accept());self.name.connect("activate",lambda *_:self.response(self,Gtk.ResponseType.OK))
            self.pack(row,self.name,True)
        if self.mode=="savefiles":
            count=len(self.opts.get("files",[]))
            self.pack(root,self.label(str(count)+" fichier(s) à enregistrer. Les noms existants seront conservés sans écrasement.","dim-label"))
        self.filters=self.opts.get("filters",[])
        self.filter_combo=None
        if self.filters:
            row=Gtk.Box(spacing=8);self.pack(root,row)
            self.pack(row,self.label("Type de fichier :"))
            self.filter_combo=Gtk.ComboBoxText()
            for f in self.filters:self.filter_combo.append_text(core.display(f[0]))
            active=next((i for i,f in enumerate(self.filters) if f==self.opts.get("current_filter")),0)
            self.filter_combo.set_active(active);self.filter=self.filters[active]
            self.filter_combo.connect("changed",self.filter_changed);self.pack(row,self.filter_combo,True)
        self.choice_widgets=[]
        for ident,caption,items,initial in self.opts.get("choices",[]):
            row=Gtk.Box(spacing=8);self.pack(root,row)
            if items:
                self.pack(row,self.label(core.display(caption)));w=Gtk.ComboBoxText()
                for val,label in items:w.append(val,core.display(label))
                w.set_active_id(initial)
                if w.get_active()<0:w.set_active(0)
                self.pack(row,w,True)
            else:
                w=Gtk.CheckButton(label=core.display(caption));w.set_active(initial=="true");self.pack(row,w)
            self.choice_widgets.append((ident,w,items))
        self.writable=None
        if self.mode=="open" and not self.opts.get("local_client"):
            self.writable=Gtk.CheckButton(label="Autoriser l’application à modifier les éléments sélectionnés")
            self.pack(root,self.writable)
        # The CSS only adjusts our widgets; theme colours and dark mode come from GTK.
        css=Gtk.CssProvider()
        css.load_from_data(b".pig-file-dialog .title { font-weight: bold; } .pig-file-dialog iconview { padding: 6px; } .pig-file-dialog treeview { padding: 3px; }")
        self.get_style_context().add_class("pig-file-dialog")
        Gtk.StyleContext.add_provider_for_screen(self.get_screen(),css,Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        self.css=css

    def save_pref(self):
        try:core.save_preferences(self.prefs)
        except OSError:pass

    def refresh_places(self):
        for row in self.places.get_children():self.places.remove(row)
        values=[("Dossier personnel",Path.home(),"user-home-symbolic")]
        for key,caption,icon in [(GLib.UserDirectory.DIRECTORY_DESKTOP,"Bureau","user-desktop-symbolic"),(GLib.UserDirectory.DIRECTORY_DOCUMENTS,"Documents","folder-documents-symbolic"),(GLib.UserDirectory.DIRECTORY_DOWNLOAD,"Téléchargements","folder-download-symbolic"),(GLib.UserDirectory.DIRECTORY_PICTURES,"Images","folder-pictures-symbolic"),(GLib.UserDirectory.DIRECTORY_MUSIC,"Musique","folder-music-symbolic"),(GLib.UserDirectory.DIRECTORY_VIDEOS,"Vidéos","folder-videos-symbolic")]:
            p=GLib.get_user_special_dir(key)
            if p:values.append((caption,Path(p),icon))
        values += [(Path(p).name or p,Path(p),"starred-symbolic") for p in self.prefs["favorites"]]
        values.append(("Système de fichiers",Path("/"),"drive-harddisk-symbolic"))
        # Bookmarks are imported read-only from GTK, preserving Nemo/GTK shared favorites.
        try:
            from urllib.parse import urlsplit,unquote_to_bytes
            bookmarks=Path(GLib.get_user_config_dir())/"gtk-3.0/bookmarks"
            for line in bookmarks.read_text().splitlines()[:100]:
                uri,_,caption=line.partition(" ");u=urlsplit(uri)
                if u.scheme=="file" and u.netloc in ("","localhost"):
                    p=Path(os.fsdecode(unquote_to_bytes(u.path)))
                    values.append((caption or p.name,p,"folder-symbolic"))
        except (OSError,ValueError):pass
        seen=set()
        for title,path,icon in values:
            if path in seen or not path.is_dir():continue
            seen.add(path);r=Gtk.ListBoxRow();r.location=path
            row=Gtk.Box(spacing=8);row.set_border_width(7)
            self.pack(row,Gtk.Image.new_from_icon_name(icon,Gtk.IconSize.MENU))
            text=self.label(core.display(title));text.set_ellipsize(Pango.EllipsizeMode.END);self.pack(row,text,True)
            r.add(row);self.places.add(r)
        self.places.show_all()

    def toggle_favorite(self):
        p=str(self.current)
        if p in self.prefs["favorites"]:self.prefs["favorites"].remove(p)
        elif len(self.prefs["favorites"])<100:self.prefs["favorites"].append(p)
        self.save_pref();self.refresh_places()

    def set_view(self,button,mode):
        if button.get_active() and self.prefs["view"]!=mode:
            self.apply_view(mode);self.save_pref()
        elif not button.get_active() and self.prefs["view"]==mode:button.set_active(True)

    def apply_view(self,mode):
        previous={e.path for e in self.selected}
        self.prefs["view"]=mode
        for key,b in self.view_buttons.items():
            if b.get_active()!=(key==mode):b.set_active(key==mode)
        self.stack.set_visible_child_name("grid" if mode=="grid" else "list")
        for col in self.extra_cols:col.set_visible(mode=="details")
        if mode=="grid":self.grid.unselect_all()
        else:self.list.get_selection().unselect_all()
        for i,e in enumerate(self.entries):
            if e.path in previous:
                path=Gtk.TreePath.new_from_indices([i])
                if mode=="grid":self.grid.select_path(path)
                else:self.list.get_selection().select_path(path)
        self.selection_changed("grid" if mode=="grid" else "list")
        if mode=="grid":self.schedule_thumbs()

    def navigate(self,path,record=True):
        path=Path(path).absolute()
        if not path.is_dir():
            self.error("Ce dossier n’est pas accessible.");return
        if record and path!=self.current:
            self.back.append(self.current);self.forward=[]
        self.current=path;self.path.set_text(core.display(path));self.query="";self.search.set_text("")
        self.backward.set_sensitive(bool(self.back));self.next.set_sensitive(bool(self.forward));self.up.set_sensitive(path!=path.parent)
        self.reload()

    def go_back(self):
        if self.back:self.forward.append(self.current);self.navigate(self.back.pop(),False)

    def go_forward(self):
        if self.forward:self.back.append(self.current);self.navigate(self.forward.pop(),False)

    def path_entered(self,*_):
        p=Path(os.path.expanduser(self.path.get_text())).absolute()
        if p.is_file():
            if self.mode=="save":
                self.navigate(p.parent);self.name.set_text(core.display(p.name))
            elif not self.directory:
                self.finish_open([p])
        else:self.navigate(p)

    def search_changed(self,*_):
        self.query=self.search.get_text();self.reload()

    def hidden_changed(self,*_):
        self.prefs["hidden"]=self.hidden.get_active();self.save_pref();self.reload()

    def sort_changed(self,*_):
        self.prefs["sort"]=self.sort.get_active_id() or "name";self.prefs["descending"]=self.desc.get_active()
        self.save_pref();self.reload()

    def filter_changed(self,*_):
        i=self.filter_combo.get_active()
        self.filter=self.filters[i] if i>=0 else None
        self.reload()

    def reload(self):
        self.token+=1;t=self.token;self.thumb_token+=1;self.entries=[];self.selected=[];self.thumb_requested=set()
        self.gridstore.clear();self.lststore.clear();self.status.set_text("Chargement…");self.update_accept()
        args=(self.current,self.prefs["hidden"],self.query,self.filter,self.directory,self.prefs["sort"],self.prefs["descending"])
        def task():
            try:entries,total=core.scan(*args);error=None
            except OSError as e:entries=[];total=0;error=str(e)
            GLib.idle_add(self.populate,t,entries,total,error)
        threading.Thread(target=task,daemon=True).start()

    def icon(self,entry,size):
        gicon="folder" if entry.directory else ("image-x-generic" if entry.mime.startswith("image/") else "audio-x-generic" if entry.mime.startswith("audio/") else "video-x-generic" if entry.mime.startswith("video/") else "application-pdf" if entry.mime=="application/pdf" else "text-x-generic" if entry.mime.startswith("text/") else "application-x-generic")
        key=(gicon,size)
        if key not in self.icons:
            theme=Gtk.IconTheme.get_default()
            try:self.icons[key]=theme.load_icon(gicon,size,Gtk.IconLookupFlags.FORCE_SIZE)
            except GLib.Error:self.icons[key]=theme.load_icon("text-x-generic",size,Gtk.IconLookupFlags.FORCE_SIZE)
        return self.icons[key]

    def read_image(self,entry,size):
        if entry.directory or entry.size>40*1024*1024 or not entry.mime.startswith("image/"):return None
        try:
            fmt,w,h=GdkPixbuf.Pixbuf.get_file_info(str(entry.path))
            if not fmt or not w or not h or w*h>60_000_000:return None
            pix=GdkPixbuf.Pixbuf.new_from_file_at_scale(str(entry.path),size,size,True)
            return pix.apply_embedded_orientation() or pix
        except (GLib.Error,OSError,UnicodeError,TypeError):return None

    def populate(self,token,entries,total,error):
        if self.dead or token!=self.token:return False
        self.entries=entries
        if error:self.status.set_text("Dossier inaccessible : "+core.display(error))
        else:self.status.set_text(str(total)+" élément(s)"+(" · "+str(core.LIMIT)+" affichés ; utilise la recherche." if total>core.LIMIT else ""))
        for i,e in enumerate(entries):
            self.gridstore.append([self.icon(e,64),core.display(e.name),i])
            self.lststore.append([self.icon(e,24),core.display(e.name),"" if e.directory else core.size_text(e.size),e.type_name,core.date_text(e.mtime),i])
        self.update_accept()
        self.schedule_thumbs()
        return False

    def schedule_thumbs(self):
        if self.dead or self.active_mode()!="grid" or self.thumb_timer:return
        self.thumb_timer=GLib.timeout_add(100,self.visible_thumbs)

    def visible_thumbs(self):
        self.thumb_timer=0
        if self.dead or self.active_mode()!="grid" or not self.entries:return False
        ok,start,end=self.grid.get_visible_range()
        low,high=(max(0,start.get_indices()[0]-12),min(len(self.entries),end.get_indices()[0]+28)) if ok else (0,min(60,len(self.entries)))
        jobs=[]
        for i in range(low,high):
            if i not in self.thumb_requested and self.entries[i].mime.startswith("image/"):
                self.thumb_requested.add(i);jobs.append((i,self.entries[i]))
        t=self.token
        def worker():
            for i,e in jobs:
                if self.dead or t!=self.token:return
                pix=self.read_image(e,112)
                if pix:GLib.idle_add(self.add_thumb,t,i,pix)
        if jobs:threading.Thread(target=worker,daemon=True).start()
        return False

    def add_thumb(self,token,i,pix):
        if not self.dead and token==self.token and i<len(self.gridstore):
            self.gridstore[i][0]=pix
        return False

    def active_mode(self):return "grid" if self.prefs["view"]=="grid" else "list"

    def get_selected(self,mode):
        if mode=="grid":rows=self.grid.get_selected_items();model=self.gridstore;column=2
        else:model,rows=self.list.get_selection().get_selected_rows();column=5
        try:return [self.entries[model[path][column]] for path in rows]
        except (IndexError,ValueError,TypeError):return []

    def selection_changed(self,mode):
        if mode!=self.active_mode():return
        self.selected=self.get_selected(mode);self.thumb_token+=1;t=self.thumb_token
        if self.selected:
            e=self.selected[0]
            self.preview.set_from_pixbuf(self.icon(e,96))
            self.preview_title.set_text(core.display(e.name) if len(self.selected)==1 else str(len(self.selected))+" éléments sélectionnés")
            self.preview_info.set_text(e.type_name+("\n"+core.size_text(e.size) if not e.directory else "")+"\n"+core.date_text(e.mtime))
            if self.name is not None and not e.directory:self.name.set_text(core.display(e.name))
            if len(self.selected)==1 and e.mime.startswith("image/"):
                def work():
                    pix=self.read_image(e,180)
                    if pix:GLib.idle_add(self.show_preview,t,pix)
                threading.Thread(target=work,daemon=True).start()
        else:
            self.preview.set_from_icon_name("document-open-symbolic",Gtk.IconSize.DIALOG);self.preview.set_pixel_size(84)
            self.preview_title.set_text("Aucune sélection");self.preview_info.set_text("Sélectionne un élément pour voir ses informations.")
        self.update_accept()

    def show_preview(self,t,pix):
        if not self.dead and t==self.thumb_token:self.preview.set_from_pixbuf(pix)
        return False

    def grid_activate(self,_,path):self.activate_entry(self.entries[self.gridstore[path][2]])
    def list_activate(self,_,path,col):self.activate_entry(self.entries[self.lststore[path][5]])

    def activate_entry(self,e):
        if e.directory:self.navigate(e.path)
        elif self.mode=="open" and not self.directory:self.finish_open([x.path for x in self.selected] if self.multiple and e in self.selected else [e.path])
        elif self.mode=="save":self.name.set_text(core.display(e.name));self.response(self,Gtk.ResponseType.OK)

    def update_accept(self):
        if self.mode=="save":valid=self.name is not None and core.good_name(self.name.get_text())
        elif self.directory:valid=self.current.is_dir() and all(e.directory for e in self.selected)
        else:valid=bool(self.selected)
        self.accept.set_sensitive(valid)

    def new_folder(self,*_):
        dialog=Gtk.Dialog(title="Créer un dossier",transient_for=self,modal=True)
        dialog.add_button("Annuler",Gtk.ResponseType.CANCEL);dialog.add_button("Créer",Gtk.ResponseType.OK)
        entry=Gtk.Entry();entry.set_placeholder_text("Nom du dossier");dialog.get_content_area().pack_start(entry,True,True,12);dialog.show_all()
        code=dialog.run();name=entry.get_text();dialog.destroy()
        if code==Gtk.ResponseType.OK:
            try:
                if not core.good_name(name):raise ValueError("Nom de dossier invalide.")
                p=self.current/name;p.mkdir();self.navigate(p)
            except (OSError,ValueError) as e:self.error(str(e))

    def error(self,message):
        dlg=Gtk.MessageDialog(transient_for=self,modal=True,message_type=Gtk.MessageType.ERROR,buttons=Gtk.ButtonsType.CLOSE,text=core.display(message))
        dlg.run();dlg.destroy()

    def result(self,uris):
        result={"uris":GLib.Variant("as",uris)}
        if self.choice_widgets:
            values=[(ident,w.get_active_id() or "") if items else (ident,"true" if w.get_active() else "false") for ident,w,items in self.choice_widgets]
            result["choices"]=GLib.Variant("a(ss)",values)
        if self.filter:result["current_filter"]=GLib.Variant("(sa(us))",self.filter)
        if self.writable:result["writable"]=GLib.Variant("b",self.writable.get_active())
        self.complete(0,result)

    def finish_open(self,paths):
        try:self.result(core.check_open(paths,self.directory,self.multiple))
        except ValueError as e:self.error(str(e))

    def response(self,_,response):
        if response!=Gtk.ResponseType.OK:self.complete(1,{});return
        try:
            if self.mode=="save":
                p=core.save_target(self.current,self.name.get_text())
                if os.path.lexists(p):
                    dlg=Gtk.MessageDialog(transient_for=self,modal=True,message_type=Gtk.MessageType.QUESTION,buttons=Gtk.ButtonsType.NONE,text="Ce fichier existe déjà.")
                    dlg.format_secondary_text("Remplacer « "+core.display(p.name)+" » ?");dlg.add_button("Annuler",Gtk.ResponseType.CANCEL);dlg.add_button("Remplacer",Gtk.ResponseType.OK)
                    accept=dlg.run()==Gtk.ResponseType.OK;dlg.destroy()
                    if not accept:return
                self.result([core.as_uri(p)])
            elif self.mode=="savefiles":
                folder=self.selected[0].path if self.selected else self.current
                names=[core.byte_name(raw) for raw in self.opts.get("files",[])]
                self.result([core.as_uri(p) for p in core.save_multiple(folder,names)])
            elif self.directory:self.finish_open([e.path for e in self.selected] or [self.current])
            elif len(self.selected)==1 and self.selected[0].directory:self.navigate(self.selected[0].path)
            else:self.finish_open([e.path for e in self.selected])
        except (ValueError,OSError) as e:self.error(str(e))

    def complete(self,code,results):
        if self.dead:return
        self.dead=True
        if self.done:self.done(code,results)
        self.destroy()

    def destroyed(self,*_):
        if not self.dead:
            self.dead=True
            if self.done:self.done(1,{})
        if self.thumb_timer:GLib.source_remove(self.thumb_timer);self.thumb_timer=0
        if hasattr(self,"css"):Gtk.StyleContext.remove_provider_for_screen(self.get_screen(),self.css)

    def attach_parent(self,*_):
        if not self.parent_window.startswith("x11:"):return
        try:
            gi.require_version("GdkX11","3.0")
            from gi.repository import GdkX11
            xid=int(self.parent_window[4:],16)
            if isinstance(self.get_display(),GdkX11.X11Display):
                foreign=GdkX11.X11Window.foreign_new_for_display(self.get_display(),xid)
                if foreign:self.get_window().set_transient_for(foreign)
        except (GLib.Error,ValueError,TypeError,AttributeError):pass

    def key_pressed(self,_,event):
        ctrl=bool(event.state&Gdk.ModifierType.CONTROL_MASK)
        if ctrl and event.keyval==Gdk.KEY_l:self.path.grab_focus();self.path.select_region(0,-1);return True
        if ctrl and event.keyval==Gdk.KEY_h:self.hidden.set_active(not self.hidden.get_active());return True
        if ctrl and event.keyval==Gdk.KEY_f:self.search.grab_focus();return True
        if ctrl and event.keyval in (Gdk.KEY_1,Gdk.KEY_2,Gdk.KEY_3):
            self.view_buttons[{Gdk.KEY_1:"grid",Gdk.KEY_2:"list",Gdk.KEY_3:"details"}[event.keyval]].set_active(True);return True
        if event.keyval==Gdk.KEY_Escape:self.complete(1,{});return True
        return False
