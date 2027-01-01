"""Exercise real GTK controls under a virtual X display, with isolated data."""
import os
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch
from gi.repository import GLib
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
import app
from app import Gtk, Gdk, o

def value(buffer):
    return buffer.get_text(buffer.get_start_iter(),buffer.get_end_iter(),True)

def choose(widget,index):
    # Click the Gtk.ToggleButton, not the programmatic selection setter.
    assert widget.buttons[index].get_sensitive()
    widget.buttons[index].clicked()
    assert widget.get_active()==index
    assert widget.buttons[index].get_active()
    assert sum(button.get_active() for button in widget.buttons)==1

with tempfile.TemporaryDirectory() as d:
    os.environ["XDG_DATA_HOME"]=d
    os.environ["XDG_CONFIG_HOME"]=d
    provider=Gtk.CssProvider()
    provider.load_from_data(app.CSS)
    Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(),provider,Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
    # This test is about controls, not access to a physical sound device.
    with patch.object(app.Ambience,"play",return_value=False):
        w=app.App(smoke=True)
    w.show_all()
    failures=[]
    def exercise():
        try:
            assert w.tabs.get_n_pages()==6
            assert w.horoscope_mode.get_active()==0
            assert w.profiles.get_active()==-1
            choose(w.horoscope_sign,7)
            choose(w.when,2)
            w.horoscope_submit.clicked()
            assert w.horoscope_ready and "Scorpion" in value(w.transit_text)
            choose(w.horoscope_mode,1)
            assert not w.horoscope_ready
            w.horoscope_submit.clicked()
            assert "Calculez d'abord" in value(w.transit_text)
            # Selecting the SAME sign must return to the general mode too.
            choose(w.horoscope_sign,7)
            assert w.horoscope_mode.get_active()==0
            w.horoscope_submit.clicked()
            assert "Scorpion" in value(w.transit_text)
            choose(w.horoscope_mode,1)
            for k,v in {"day":"01/01/2000","hour":"12:00","lat":"48.8566","lon":"2.3522"}.items():
                w.fields[k].set_text(v)
            w.compute(None)
            w.horoscope_submit.clicked()
            assert w.horoscope_ready and "Transits" in value(w.transit_text)
            w.tabs.set_current_page(2)
            choose(w.mode,2)
            choose(w.domain,1)
            choose(w.quick,1)
            assert w.topic.get_text()==w.quick.get_active_text()
            w.oracle_submit.clicked()
            assert w.reply.get_sensitive() and w.session_mode=="Zone 32"
            for _ in range(10):
                if w.reading_ready:break
                w.skip.clicked()
            assert w.reading_ready and value(w.answer)
            w.tabs.set_current_page(3)
            choose(w.game,1)
            w.draw_game(None)
            assert w.game_summary.startswith("EuroMillions")
            w.fields["name"].set_text("Visiteur test")
            w.save(None)
            choose(w.profiles,0)
            assert w.profiles.get_active_text()=="Visiteur test"
            w.new_visitor(None)
            assert w.horoscope_mode.get_active()==0
        except BaseException as e:
            failures.append(e)
        finally:
            w.destroy()
        return False
    GLib.idle_add(exercise)
    Gtk.main()
    if failures:raise failures[0]
print("pigOracle : choix cliquables, horoscope, voyance, jeux, profils OK")
