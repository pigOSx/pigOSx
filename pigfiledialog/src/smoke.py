"""GTK smoke test exercised only in an isolated temporary home/configuration."""
from pathlib import Path
import os
import tempfile
import time
import gi
gi.require_version("Gtk","3.0")
from gi.repository import Gtk,GLib,GdkPixbuf
import core
from dialog import FileDialog

def spin(predicate,timeout=5):
    stop=time.monotonic()+timeout
    while not predicate() and time.monotonic()<stop:
        while Gtk.events_pending():Gtk.main_iteration_do(False)
        time.sleep(.015)
    assert predicate(),"GTK did not finish loading"

def run():
    if not Gtk.init_check()[0]:return 1
    with tempfile.TemporaryDirectory() as d:
        os.environ["XDG_CONFIG_HOME"]=d
        p=Path(d)/"files";p.mkdir();(p/"Docs").mkdir()
        (p/"notes.txt").write_text("abc")
        pix=GdkPixbuf.Pixbuf.new(GdkPixbuf.Colorspace.RGB,False,8,90,80);pix.fill(0x66ccffff);pix.savev(str(p/"image.png"),"png",[],[])
        options={"current_folder":list(os.fsencode(p)+b"\0"),"multiple":True}
        returned=[]
        win=FileDialog("open","Essai",options,done=lambda c,r:returned.append((c,r)))
        win.resize(1000,620)
        spin(lambda:len(win.entries)==3)
        idx=next(i for i,e in enumerate(win.entries) if e.name=="image.png")
        win.grid.select_path(Gtk.TreePath.new_from_indices([idx]))
        spin(lambda:bool(win.selected))
        win.view_buttons["details"].set_active(True)
        spin(lambda:len(win.selected)==1 and win.selected[0].path==p/"image.png")
        win.view_buttons["list"].set_active(True);win.view_buttons["grid"].set_active(True)
        win.toggle_favorite();assert str(p) in core.load_preferences()["favorites"]
        win.finish_open([p/"image.png",p/"notes.txt"])
        assert returned[0][0]==0 and len(returned[0][1]["uris"].unpack())==2
        returned=[]
        win=FileDialog("save","Enregistrer",{**options,"current_name":"new.txt"},done=lambda c,r:returned.append((c,r)))
        spin(lambda:len(win.entries)==3)
        win.response(win,Gtk.ResponseType.OK)
        assert returned[0][0]==0 and returned[0][1]["uris"].unpack()==[(p/"new.txt").as_uri()] and not (p/"new.txt").exists()
        returned=[]
        win=FileDialog("open","Choisir un dossier",{**options,"directory":True},done=lambda c,r:returned.append((c,r)))
        spin(lambda:len(win.entries)==1)
        win.response(win,Gtk.ResponseType.OK)
        assert returned[0][1]["uris"].unpack()==[p.as_uri()]
        returned=[]
        win=FileDialog("savefiles","Enregistrer plusieurs fichiers",{**options,"files":[list(b"notes.txt\0"),list(b"other.txt\0")]},done=lambda c,r:returned.append((c,r)))
        spin(lambda:len(win.entries)==1)
        win.response(win,Gtk.ResponseType.OK)
        assert returned[0][1]["uris"].unpack()==[(p/"notes (1).txt").as_uri(),(p/"other.txt").as_uri()]
        returned=[]
        win=FileDialog("open","Annuler",options,done=lambda c,r:returned.append((c,r)))
        win.complete(1,{})
        assert returned==[(1,{})]
        print("GTK smoke : grille, liste, détails, sélection, favoris, retour URI, ouverture multiple, sauvegarde, dossier et annulation OK.")
    return 0
