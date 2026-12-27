#!/usr/bin/python3
import argparse
import os
from pathlib import Path
import sys
import core
import integration

def main():
    parser=argparse.ArgumentParser(description="pigFileDialog : sélecteur de fichiers de pigOSx")
    g=parser.add_mutually_exclusive_group()
    g.add_argument("--version",action="store_true");g.add_argument("--portal",action="store_true")
    g.add_argument("--enable",action="store_true",help="Activer le portail de fichiers de la session utilisateur")
    g.add_argument("--disable",action="store_true",help="Restaurer la configuration antérieure")
    g.add_argument("--status",action="store_true");g.add_argument("--demo",action="store_true");g.add_argument("--test-portal",action="store_true",help="Tester le véritable portail XDG")
    g.add_argument("--integrate-pigmail",action="store_true",help="Relier le sélecteur natif à pigMail 0.6.4")
    g.add_argument("--restore-pigmail",action="store_true",help="Restaurer le sélecteur d’origine de pigMail")
    g.add_argument("--smoke-test",action="store_true",help=argparse.SUPPRESS)
    args=parser.parse_args()
    if args.version:print(core.VERSION);return 0
    if args.integrate_pigmail or args.restore_pigmail:
        from migrate_pigmail import run
        try:print(run(args.restore_pigmail));return 0
        except (OSError,ValueError,SyntaxError) as e:print("pigFileDialog : "+str(e),file=sys.stderr);return 1
    if args.enable or args.disable or args.status:
        if os.getuid()==0 and (args.enable or args.disable):
            print("Ne lance pas cette commande avec sudo : elle concerne ton compte utilisateur.",file=sys.stderr);return 1
        try:print(integration.enable() if args.enable else integration.disable() if args.disable else integration.status());return 0
        except (OSError,ValueError) as e:print("pigFileDialog : "+str(e),file=sys.stderr);return 1
    if args.test_portal:
        from probe import run
        return run()
    if args.portal:
        # A portal backend must not itself make recursive GTK portal requests.
        os.environ["GTK_USE_PORTAL"]="0"
        from portal import serve
        return serve()
    if args.smoke_test:
        from smoke import run
        return run()
    import gi
    gi.require_version("Gtk","3.0")
    from gi.repository import Gtk
    from dialog import FileDialog
    if not Gtk.init_check()[0]:print("Session graphique indisponible.",file=sys.stderr);return 1
    loop=Gtk.main
    def done(code,results):
        # The demonstration never launches, modifies, or transmits selected files.
        if code==0:
            dlg=Gtk.MessageDialog(message_type=Gtk.MessageType.INFO,buttons=Gtk.ButtonsType.CLOSE,text="Sélection terminée")
            dlg.format_secondary_text("Le sélecteur a retourné "+str(len(results["uris"].unpack()))+" élément(s). Aucun fichier n’a été modifié.")
            dlg.run();dlg.destroy()
        Gtk.main_quit()
    win=FileDialog("open","Essayer le nouveau sélecteur",{"multiple":True},done=done)
    win.present();Gtk.main();return 0

if __name__=="__main__":sys.exit(main())
