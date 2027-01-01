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
            assert w.tabs.get_n_pages()==10
            assert w.portal.get_visible_child_name()=="home"
            assert w.ephemeris_name.get_text() and w.ephemeris_date.get_text()
            w.door_button.clicked()
            assert w.door_reveal.get_reveal_child() and w.door_thought.get_text()
            w.navigate(0)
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
            w.show_profile()
            assert w.portal.get_visible_child_name()=="profile"
            for k,v in {"first":"Jean","day":"01/01/2000","hour":"12:00","city":"Paris"}.items():
                w.fields[k].set_text(v)
            w.lookup_city(False)
            choose(w.place_choices,0)
            assert w.fields["zone"].get_text()=="Europe/Paris"
            w.finish_profile(None)
            assert w.chart and w.tabs.get_current_page()==1
            w.navigate(0)
            w.horoscope_submit.clicked()
            assert w.horoscope_ready and "Transits" in value(w.transit_text)
            w.navigate(2)
            w.instant_button.clicked()
            assert w.reading_ready and len(w.drawn_cards.get_children())==3
            choose(w.mode,2)
            choose(w.domain,1)
            choose(w.quick,1)
            assert w.topic.get_text()==w.quick.get_active_text()
            w.oracle_submit.clicked()
            assert w.reply.get_sensitive() and w.session_mode=="Zone 32"
            for _ in range(10):
                if w.reading_ready:break
                w.skip.clicked()
            assert w.reading_ready and value(w.answer) and len(w.drawn_cards.get_children())==3
            w.navigate(3)
            choose(w.game,1)
            w.draw_game(None)
            assert w.game_summary.startswith("EuroMillions")
            w.navigate(6)
            assert w.num_date.get_text()=="01/01/2000"
            w.run_insight(6)
            assert "CHEMIN DE VIE" in value(w.num_buffer)
            with patch.object(app.pdf_open,"create_report",return_value=("TEST",Path("/tmp/report.pdf"))) as export,patch.object(app.pdf_open,"open_report"):
                w.export(None,"numerologie")
                assert "CHEMIN DE VIE" in export.call_args.args[2]
            w.navigate(7)
            w.second_date.set_text("01/07/2000")
            w.run_insight(7)
            assert "Deux univers" in value(w.compat_buffer)
            w.navigate(8);w.chinese_day.set_text("16/03/1969");w.run_chinese(None)
            assert "Coq" in value(w.chinese_buffer)
            w.navigate(9);w.bio_day.set_text("16/03/1969");w.run_biorhythm(None)
            assert w.bio_plot.samples and "Physique" in value(w.bio_buffer)
            w.show_profile()
            w.fields["name"].set_text("Visiteur test")
            assert not w.membership.get_active()
            w.membership.set_active(True)
            assert w.save(None)
            number=w.saved["Visiteur test"]["member_id"]
            with patch.object(app.pdf_open,"open_report"):
                w.issue_card(None)
                assert w.last_report and w.last_report[1].is_file()
                w.archive_last(None)
                assert w.archives.items
                w.last_report[1].unlink();w.last_report[1].parent.rmdir()
            assert w.save(None) and w.saved["Visiteur test"]["member_id"]==number
            w.load(None)
            assert w.membership.get_active() and w.active_profile=="Visiteur test"
            choose(w.profiles,0)
            assert w.profiles.get_active_text()=="Visiteur test"
            w.new_visitor(None)
            assert w.horoscope_mode.get_active()==0
            assert not w.num_date.get_text()
            assert not w.second_date.get_text()
            assert not w.chinese_day.get_text() and not w.bio_day.get_text()
            assert not w.active_profile and not w.last_report and not w.membership.get_active()
        except BaseException as e:
            failures.append(e)
        finally:
            w.destroy()
        return False
    GLib.idle_add(exercise)
    Gtk.main()
    if failures:raise failures[0]
print("pigOracle : choix cliquables, horoscope, voyance, jeux, profils OK")

