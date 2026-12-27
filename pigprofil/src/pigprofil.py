#!/usr/bin/python3
"""Choisir son profil pigOSx, au premier démarrage ou à tout moment."""
import argparse
import sys
import core
import logo

def gui(first_run=False):
    import gi
    gi.require_version("Gtk", "3.0")
    from gi.repository import Gtk, Gio, GdkPixbuf, GLib
    if not Gtk.init_check()[0]:
        print("pigProfil : aucune session graphique GTK accessible.", file=sys.stderr)
        return 2

    class Application(Gtk.Application):
        def __init__(self):
            Gtk.Application.__init__(self, application_id="org.pigosx.pigprofil",
                                     flags=Gio.ApplicationFlags.FLAGS_NONE)
            self.window = None
        def do_activate(self):
            if self.window:
                self.window.present()
                return
            self.window = Window(self)
            self.window.show_all()
            self.window.present()

    class Window(Gtk.ApplicationWindow):
        def __init__(self, application):
            super().__init__(application=application, title="pigProfil")
            self.set_default_size(850, 580)
            self.set_position(Gtk.WindowPosition.CENTER)
            try:self.set_icon_from_file(str(logo.ICON))
            except (OSError,GLib.Error):self.set_icon_name("pigprofil")
            self.current = None
            self.load_error = False
            try:
                self.current = core.read_profile()
            except (OSError, ValueError):
                self.load_error = True

            header = Gtk.HeaderBar(title="pigProfil", subtitle="Votre environnement, votre choix · "+core.VERSION)
            try:
                image=Gtk.Image.new_from_pixbuf(GdkPixbuf.Pixbuf.new_from_file_at_scale(str(logo.ICON),38,38,True))
                header.pack_start(image)
            except (OSError,GLib.Error):pass
            header.set_show_close_button(True)
            self.set_titlebar(header)

            root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
            root.set_border_width(18)
            self.add(root)

            welcome = Gtk.Label(xalign=0)
            welcome.set_markup("<big><b>Bienvenue dans pigOSx</b></big>" if first_run else "<big><b>Choisir mon profil</b></big>")
            root.pack_start(welcome, False, False, 0)
            intro = Gtk.Label(label="Choisissez les applications recommandées selon vos besoins. Vous pourrez changer de profil à tout moment.", xalign=0)
            intro.set_line_wrap(True)
            root.pack_start(intro, False, False, 0)

            pane = Gtk.Paned(orientation=Gtk.Orientation.HORIZONTAL)
            root.pack_start(pane, True, True, 0)
            left = Gtk.ScrolledWindow()
            left.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
            left.set_min_content_width(240)
            self.listbox = Gtk.ListBox()
            self.listbox.set_selection_mode(Gtk.SelectionMode.SINGLE)
            for profile in core.PROFILES:
                row = Gtk.ListBoxRow()
                row.profile = profile
                label = Gtk.Label(label=profile.name, xalign=0)
                label.set_line_wrap(True)
                label.set_margin_start(10)
                label.set_margin_end(10)
                label.set_margin_top(11)
                label.set_margin_bottom(11)
                row.add(label)
                self.listbox.add(row)
            left.add(self.listbox)
            pane.pack1(left, resize=False, shrink=False)

            right_scroll = Gtk.ScrolledWindow()
            right_scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
            self.details = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
            self.details.set_border_width(16)
            self.detail_title = Gtk.Label(xalign=0)
            self.detail_title.set_line_wrap(True)
            self.details.pack_start(self.detail_title, False, False, 0)
            self.summary = Gtk.Label(xalign=0)
            self.summary.set_line_wrap(True)
            self.details.pack_start(self.summary, False, False, 0)
            self.details.pack_start(Gtk.Separator(), False, False, 0)
            label = Gtk.Label(label="Applications recommandées", xalign=0)
            self.details.pack_start(label, False, False, 0)
            self.app_list = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
            self.details.pack_start(self.app_list, False, False, 0)
            right_scroll.add_with_viewport(self.details)
            pane.pack2(right_scroll, resize=True, shrink=False)
            pane.set_position(270)

            self.status = Gtk.Label(xalign=0)
            self.status.set_line_wrap(True)
            root.pack_start(self.status, False, False, 0)
            note = Gtk.Label(label="Le profil est stocké uniquement sur cet ordinateur. Aucune application n'est installée ou supprimée par cette version.", xalign=0)
            note.set_line_wrap(True)
            root.pack_start(note, False, False, 0)

            buttons = Gtk.ButtonBox(orientation=Gtk.Orientation.HORIZONTAL)
            buttons.set_layout(Gtk.ButtonBoxStyle.END)
            cancel = Gtk.Button(label="Plus tard" if first_run else "Fermer")
            cancel.connect("clicked", lambda *_: self.close())
            buttons.add(cancel)
            self.save = Gtk.Button(label="Enregistrer mon profil")
            self.save.get_style_context().add_class("suggested-action")
            self.save.connect("clicked", self.save_selected)
            buttons.add(self.save)
            root.pack_start(buttons, False, False, 0)
            self.listbox.connect("row-selected", self.changed)
            target = self.current.id if self.current else "general"
            index = next(i for i, p in enumerate(core.PROFILES) if p.id == target)
            self.listbox.select_row(self.listbox.get_row_at_index(index))
            if self.load_error:
                self.status.set_text("Le profil précédent ne peut pas être lu. Choisissez un profil pour le remplacer.")

        def changed(self, _listbox, row):
            if row is None:
                self.save.set_sensitive(False)
                return
            self.save.set_sensitive(True)
            profile = row.profile
            self.detail_title.set_text(profile.name)
            self.summary.set_text(profile.summary)
            for child in self.app_list.get_children():
                self.app_list.remove(child)
            for app in dict.fromkeys(profile.applications):
                line = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
                found = core.detected(app)
                icon = Gtk.Image.new_from_icon_name("emblem-ok-symbolic" if found else "list-add-symbolic", Gtk.IconSize.MENU)
                line.pack_start(icon, False, False, 0)
                line.pack_start(Gtk.Label(label=app, xalign=0), True, True, 0)
                status = Gtk.Label(label="Détectée" if found else "Non détectée", xalign=1)
                status.get_style_context().add_class("dim-label")
                line.pack_end(status, False, False, 0)
                self.app_list.pack_start(line, False, False, 0)
            self.app_list.show_all()
            self.status.set_text("Profil actif : " + self.current.name if self.current else "Aucun profil enregistré.")

        def save_selected(self, _button):
            row = self.listbox.get_selected_row()
            if row is None:
                return
            try:
                self.current = core.save_profile(row.profile.id)
            except (OSError, ValueError) as err:
                self.status.set_text("Impossible d’enregistrer le profil : " + str(err))
                return
            self.status.set_text("Profil enregistré : " + self.current.name)
            if first_run:
                self.close()

    return Application().run([sys.argv[0]])

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--first-run", action="store_true", help="Ouvrir seulement si aucun profil valide n'est enregistré.")
    group.add_argument("--list-profiles", action="store_true")
    group.add_argument("--show-profile", action="store_true")
    group.add_argument("--set-profile", choices=tuple(core.BY_ID))
    group.add_argument("--repair-logo", action="store_true", help="Réparer le logo dans les raccourcis locaux et pigHub, sans sudo.")
    group.add_argument("--version", action="version", version=core.VERSION)
    args = parser.parse_args()
    try:
        if args.repair_logo:
            import os
            if os.geteuid()==0:raise ValueError("Exécuter --repair-logo sans sudo, dans votre session.")
            changed,skipped=logo.repair()
            print("Logo pigProfil : "+str(len(changed))+" fichier(s) actualisé(s).")
            for path in changed:print("  "+path)
            for msg in skipped:print("Conservé : "+msg)
            print("Fermer/réouvrir pigHub ; si le menu conserve l'ancienne icône, fermer puis rouvrir la session.")
            return 0
        if args.list_profiles:
            for profile in core.PROFILES:
                print(f"{profile.id}\t{profile.name}")
            return 0
        if args.show_profile:
            selected = core.read_profile()
            print(selected.id if selected else "aucun")
            return 0
        if args.set_profile:
            print("Profil enregistré : " + core.save_profile(args.set_profile).name)
            return 0
        # On normal launch and session first-run, refresh only pigProfil artwork.
        # Never fail to open the profile merely because a legacy shortcut is protected.
        import os
        if os.geteuid()!=0:
            try:logo.repair()
            except (OSError,ValueError):pass
        if args.first_run:
            try:
                if core.read_profile() is not None:
                    return 0
            except (ValueError, OSError):
                pass
        try:
            return gui(args.first_run)
        except ImportError:
            print("pigProfil requiert Python GTK 3.", file=sys.stderr)
            return 2
    except (OSError, ValueError) as err:
        print("pigProfil : " + str(err), file=sys.stderr)
        return 1

if __name__ == "__main__":
    sys.exit(main())
