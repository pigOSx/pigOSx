"""Run under xvfb with the installed GTK/GStreamer dependencies."""
import os, sys, tempfile
from pathlib import Path
from gi.repository import GLib
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
import app
from app import Gtk
with tempfile.TemporaryDirectory() as d:
    os.environ["XDG_DATA_HOME"]=d
    os.environ["XDG_CONFIG_HOME"]=d
    w=app.App(smoke=True)
    w.show_all()
    assert w.tabs.get_n_pages()==10
    w.draw_game(None)
    assert w.game_summary and len(w.game_numbers.get_children())==6
    w.fields["day"].set_text("01/01/2000")
    w.fields["hour"].set_text("12:00")
    w.fields["lat"].set_text("48.8566")
    w.fields["lon"].set_text("2.3522")
    w.compute(None)
    assert w.chart and w.chart["asc"] is not None
    w.transit(None)
    assert w.horoscope_ready
    assert w.music.player and not w.music.failure
    assert w.music.active
    w.toggle_music(None)
    assert not w.music.active
    w.toggle_music(None)
    assert w.music.active
    GLib.timeout_add(200,lambda:(w.destroy(),False)[1])
    Gtk.main()
    assert not w.music.active
print("pigOracle : GTK, thème natal, horoscope, grille et commandes audio OK")

