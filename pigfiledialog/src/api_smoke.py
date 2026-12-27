"""Test the installed API with an actual transient GTK parent and nested loop."""
from pathlib import Path
import tempfile,os
import gi
gi.require_version("Gtk","3.0")
from gi.repository import Gtk,GLib
from pigfiledialog_ui import api
from pigfiledialog_ui.dialog import FileDialog
def run():
    assert Gtk.init_check()[0]
    with tempfile.TemporaryDirectory() as d:
        os.environ["XDG_CONFIG_HOME"]=d
        p=Path(d)/"Documents";p.mkdir();f=p/"essai.txt";f.write_text("test")
        parent=Gtk.Window(title="Client de test");parent.show_all()
        flags=[]
        def action(kind):
            def tick():
                w=next((x for x in Gtk.Window.list_toplevels() if isinstance(x,FileDialog) and not x.dead),None)
                if w is None or not w.entries:return True
                flags.append(w.get_transient_for() is parent and w.writable is None)
                if kind=="cancel":w.complete(1,{})
                elif kind=="open":
                    w.apply_view("grid");w.apply_view("details");w.apply_view("list")
                    w.finish_open([f])
                elif kind=="save":w.response(w,Gtk.ResponseType.OK)
                return False
            GLib.timeout_add(25,tick)
        action("open");assert api.choose(parent,"Joindre",folder=p)==str(f)
        action("cancel");assert api.choose(parent,"Annuler",folder=p) is None
        action("save");assert api.choose(parent,"Enregistrer",save=True,name="nouveau.txt",folder=p)==str(p/"nouveau.txt")
        assert not (p/"nouveau.txt").exists()
        assert all(flags) and len(flags)==3
        parent.destroy()
    print("API GTK directe : parent, grille / détails / liste, ouvrir, annuler, enregistrer OK.")
if __name__=="__main__":run()
