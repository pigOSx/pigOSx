"""Applique une modification ciblée à une version compatible de pigStyle."""
import re
def patch(src):
    marker="# pigStyle 3.4 — galerie de fonds"
    if marker in src and 'VERSION="3.4"' in src:return src
    if not re.search(r'^VERSION="3\.[123]"$',src,re.M):
        raise ValueError("pigStyle 3.1 à 3.3 attendu. Mise à jour annulée sans toucher aux réglages.")
    def replace(before,after):
        nonlocal src
        if src.count(before)!=1:raise ValueError("Structure de pigStyle différente : "+before[:80])
        src=src.replace(before,after,1)
    src=re.sub(r'^VERSION="3\.[123]"$', 'VERSION="3.4"',src,count=1,flags=re.M)
    replace("def adaptive_tick():",'''# pigStyle 3.4 — galerie de fonds
_wallpaper_seen=object()
_wallpaper_cache=None

def wallpaper_module():
    global _wallpaper_cache
    if _wallpaper_cache is None:
        path=home/".local/share/pigOSx/pigwallpapers.py"
        spec=importlib.util.spec_from_file_location("pigwallpapers",path)
        module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
        _wallpaper_cache=module
    return _wallpaper_cache

def sync_wallpaper(force=False):
    global _wallpaper_seen
    module=wallpaper_module()
    mode=active_mode()
    pref=module.load()
    # Réagit au changement de thème (y compris depuis Cinnamon), sans écraser un fond
    # personnel choisi hors pigStyle en cours de session lorsque le thème reste identique.
    stamp=(mode,pref["mode"])
    if force or stamp!=_wallpaper_seen:
        scheme=themes.get(mode,("", "default"))[1]
        module.apply(mode,scheme,pref)
        _wallpaper_seen=stamp
    return module.wallpaper(mode,themes.get(mode,("", "default"))[1],pref)

def adaptive_tick():''')
    replace('if active_mode()!=target or gtk_mode()!=target:', 'if active_mode()!=mode or gtk_mode()!=mode:')
    # Insérer au niveau du verrou, après la gestion adaptative.
    anchor='                print(datetime.now(),result,flush=True)\n'
    replace(anchor,anchor+'        sync_wallpaper()\n')
    start='    wallpaper=DATA/"wallpapers"/(mode+".jpg")\n'
    end='    if osd_pref.is_file():'
    a=src.index(start);b=src.index(end,a)
    src=src[:a]+'''    try:
        settings.extend(wallpaper_module().plan(mode,scheme))
    except Exception as exc:
        warnings.append("Fond d’écran : "+str(exc))
'''+src[b:]
    replace('        self.add_page("themes","Thèmes",self.theme_page())',
            '        self.add_page("themes","Thèmes",self.theme_page())\n        self.add_page("wallpapers","Fonds d’écran",self.wallpapers_page())')
    replace('    def theme_page(self):','''    def wallpapers_page(self):
        module=wallpaper_module()
        p=box(spacing=14)
        p.pack_start(section("Fonds d’écran","Quatre créations pigOSx. Choisis un fond fixe ou laisse-le suivre ton thème."),False,False,0)
        controls=card()
        combo=Gtk.ComboBoxText()
        combo.append("auto","Automatique — suit le thème")
        combo.append("off","Conserver mon fond personnel")
        for name in module.NAMES:combo.append(name,"Toujours "+name)
        combo.set_active_id(module.load()["mode"])
        controls.pack_start(combo,False,False,0)
        def apply_choice(choice):
            try:
                with locked():
                    mode=active_mode()
                    module.select(choice,mode,themes.get(mode,("", "default"))[1])
                combo.set_active_id(choice)
                self.report("Fond automatique activé." if choice=="auto" else "Ton fond personnel est conservé." if choice=="off" else "Fond "+choice+" appliqué. Le thème reste inchangé.")
                ensure_worker()
            except Exception as exc:self.report("Fonds d’écran : "+str(exc))
        controls.pack_start(btn("Appliquer",lambda *_:apply_choice(combo.get_active_id()),primary=True),False,False,0)
        p.pack_start(controls,False,False,0)
        g=Gtk.Grid(column_spacing=12,row_spacing=12,column_homogeneous=True)
        for i,name in enumerate(module.NAMES):
            w=card()
            try:
                pix=GdkPixbuf.Pixbuf.new_from_file_at_scale(str(module.ROOT/(name+".jpg")),240,135,True)
                w.pack_start(Gtk.Image.new_from_pixbuf(pix),False,False,0)
            except Exception:
                w.pack_start(label("Aperçu indisponible"),False,False,0)
            w.pack_start(label("pigOSx "+name,"ps-subtitle"),False,False,0)
            w.pack_start(btn("Utiliser ce fond",lambda *_,n=name:apply_choice(n)),False,False,0)
            g.attach(w,i%2,i//2,1,1)
        p.pack_start(g,False,False,0)
        p.pack_start(label("Glass → Glass • Pearl → Pearl • Midnight → Midnight • Réveillon → Fusion. Noël conserve son fond dédié s’il existe. Les futurs thèmes utilisent un fond adapté.", "ps-muted", True),False,False,0)
        return p

    def theme_page(self):''')
    # Add an actual preview to each theme card (read-only).
    replace('            w=card();w.pack_start(ThemeSample(colors),False,False,0)',
'''            w=card()
            try:
                module=wallpaper_module()
                image=module.wallpaper(mode,themes[mode][1],{"mode":"auto"})
                pix=GdkPixbuf.Pixbuf.new_from_file_at_scale(str(image),240,135,True)
                w.pack_start(Gtk.Image.new_from_pixbuf(pix),False,False,0)
            except Exception:w.pack_start(ThemeSample(colors),False,False,0)''')
    replace('if args in ([],["--adaptive"],["--diagnostic"]):discover_profiles()',
            'if args in ([],["--adaptive"],["--diagnostic"],["--fonds-sync"]):discover_profiles()')
    replace('    elif args==["--adaptive"]:adaptive_loop()',
            '    elif args==["--fonds-sync"]:\n        with locked():path=sync_wallpaper(force=True)\n        print("Fond actif : "+path.stem if path else "Fond personnel ou thème non pigOSx conservé.")\n    elif args==["--adaptive"]:adaptive_loop()')
    compile(src,"pigstyle-3.4","exec")
    return src

# Règle isolée : Nemo dessine les icônes dans une fenêtre au-dessus du fond Cinnamon.
# Ne jamais rendre transparentes les fenêtres normales de l'explorateur.
CSS_BEGIN = b"/* pigStyle 3.4.1 bureau transparent begin */"
CSS_END = b"/* pigStyle 3.4.1 bureau transparent end */"
CSS_GUARD = CSS_BEGIN + b"""
window.background.nemo-desktop-window,
.background.nemo-desktop-window,
.nemo-desktop-window.nemo-window,
.nemo-blank-desktop-window,
.nemo-desktop-window .nemo-window-pane,
.nemo-desktop-window scrolledwindow,
.nemo-desktop-window viewport,
.nemo-desktop-window.nemo-window scrolledwindow,
.nemo-desktop-window.nemo-window viewport,
.nemo-desktop-window .nemo-desktop,
.nemo-desktop-window .nemo-desktop.view:not(:selected),
.nemo-desktop-window.nemo-window .view:not(:selected),
.nemo-desktop-window .view:not(:selected) {
    background-color: transparent;
    background-image: none;
    box-shadow: none;
}
/* Contraste des noms des icones du bureau, quelles que soient les couleurs du theme. */
.nemo-desktop.nemo-canvas-item,
.nemo-desktop .nemo-canvas-item,
.nemo-desktop-window .nemo-canvas-item,
.nemo-desktop-window.nemo-window .nemo-canvas-item,
.nemo-desktop-window .nemo-desktop.view,
.nemo-desktop-window .view label,
.nemo-desktop-window .nemo-desktop label,
.nemo-desktop.nemo-canvas-item:selected,
.nemo-desktop-window .nemo-canvas-item:selected,
.nemo-desktop-window.nemo-window .nemo-canvas-item:selected {
    color: #ffffff;
    font-weight: 600;
    text-shadow: 0 1px 2px rgba(0,0,0,0.98), 0 0 3px rgba(0,0,0,0.92);
}
""" + CSS_END + b"\n"

def css_guard(data):
    data=data or b""
    if data.count(CSS_BEGIN)!=data.count(CSS_END) or data.count(CSS_BEGIN)>1:
        raise ValueError("Bloc de transparence du bureau incohérent.")
    if CSS_BEGIN in data:
        a=data.index(CSS_BEGIN);b=data.index(CSS_END,a)+len(CSS_END)
        if data[b:b+1]==b"\n":b+=1
        data=data[:a]+data[b:]
    if data and not data.endswith(b"\n"):data+=b"\n"
    return data+CSS_GUARD

_patch34 = patch
def patch(src):
    if 'VERSION="3.4.1"' in src and "# pigStyle 3.4 — galerie de fonds" in src:
        compile(src,"pigstyle-3.4.1","exec")
        return src
    result=_patch34(src)
    if result.count('VERSION="3.4"')!=1:
        raise ValueError("Version 3.4 inattendue.")
    result=result.replace('VERSION="3.4"','VERSION="3.4.1"')
    compile(result,"pigstyle-3.4.1","exec")
    return result


_patch341 = patch
def patch(src):
    if 'VERSION="3.4.2"' in src and "# pigStyle 3.4 — galerie de fonds" in src:
        compile(src,"pigstyle-3.4.2","exec")
        return src
    result=_patch341(src)
    if result.count('VERSION="3.4.1"')!=1:
        raise ValueError("Version 3.4.1 inattendue.")
    result=result.replace('VERSION="3.4.1"','VERSION="3.4.2"')
    compile(result,"pigstyle-3.4.2","exec")
    return result
