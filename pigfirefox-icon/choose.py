#!/usr/bin/env python3
"""A local, explicit, per-user pigFirefox artwork chooser."""
import os
import subprocess
import sys
from pathlib import Path
import gi
gi.require_version("Gtk","3.0")
from gi.repository import Gtk, Gdk, GdkPixbuf
import sync

LABELS={
    "original":("Fuchsia","Renard rose · globe bleu · groin"),
    "royal-blue":("Bleu roi","Centre bleu · groin orange"),
    "royal-pink":("Bleu & rose","Centre bleu · groin rose"),
}
class Chooser(Gtk.Window):
    def __init__(self):
        super().__init__(title="pigFirefox — mon logo")
        self.set_border_width(24)
        self.set_default_size(710,380)
        self.set_resizable(False)
        self.home=Path.home().resolve()
        self.data=Path(os.environ.get("XDG_DATA_HOME") or self.home/".local/share")
        self.current=sync.selection(self.home,self.data)
        self.options={}
        box=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=16);self.add(box)
        title=Gtk.Label();title.set_markup("<span size='xx-large' weight='bold'>Mon logo pigFirefox</span>");title.set_xalign(0);box.pack_start(title,False,False,0)
        desc=Gtk.Label(label="Choisissez votre identité graphique, puis validez. Le choix reste personnel.");desc.set_xalign(0);box.pack_start(desc,False,False,0)
        grid=Gtk.Box(spacing=12,homogeneous=True);box.pack_start(grid,True,True,0)
        group=None
        for key,(title,subtitle) in LABELS.items():
            button=Gtk.RadioButton.new_from_widget(group);group=button if group is None else group
            button.set_mode(False);button.set_hexpand(True);button.set_can_focus(True)
            tile=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=10);tile.set_border_width(12)
            image=Gtk.Image.new_from_pixbuf(GdkPixbuf.Pixbuf.new_from_file_at_scale(str(sync.ASSET.parent/sync.CHOICES[key]),120,120,True));tile.pack_start(image,True,True,0)
            label=Gtk.Label();label.set_markup("<b>"+title+"</b>");tile.pack_start(label,False,False,0)
            caption=Gtk.Label(label=subtitle);caption.get_style_context().add_class("dim-label");tile.pack_start(caption,False,False,0)
            button.add(tile);grid.pack_start(button,True,True,0);self.options[key]=button
        self.options[self.current].set_active(True)
        self.status=Gtk.Label(label="Logo actuel : "+LABELS[self.current][0]);self.status.set_xalign(0);box.pack_start(self.status,False,False,0)
        actions=Gtk.Box(spacing=8);actions.set_halign(Gtk.Align.END);box.pack_start(actions,False,False,0)
        cancel=Gtk.Button(label="Annuler");cancel.connect("clicked",lambda *_:self.destroy());actions.add(cancel)
        self.apply=Gtk.Button(label="Valider ce logo");self.apply.get_style_context().add_class("suggested-action");self.apply.connect("clicked",self.confirm);actions.add(self.apply)
        self.connect("destroy",Gtk.main_quit)
    def confirm(self,_):
        value=next(k for k,b in self.options.items() if b.get_active())
        try:
            sync.select(self.home,self.data,value)
            result=subprocess.run(["systemctl","--user","start","--no-block","pigfirefox-icon.service","pighub-icon.service"],timeout=5,capture_output=True)
            if result.returncode:
                subprocess.Popen([sys.executable,str(Path(sync.__file__))],start_new_session=True)
            self.current=value;self.status.set_text("Choix enregistré : "+LABELS[value][0]+". Actualisation demandée.")
        except (OSError,ValueError,subprocess.SubprocessError) as err:
            self.status.set_text("Impossible d'appliquer le choix : "+str(err))

def main():
    if os.getuid()==0:raise SystemExit("Exécuter dans la session utilisateur.")
    window=Chooser();window.show_all();Gtk.main()
if __name__=="__main__":main()
