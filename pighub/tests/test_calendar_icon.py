import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch
from xml.etree import ElementTree

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
import managed_icons as m

ENTRY=b"[Desktop Entry]\nType=Application\nName=pigCalendar\nExec=/usr/bin/pigcalendar %F\nIcon=pigcalendar\nStartupWMClass=fr.caussens.pigcalendar\n[Desktop Action Other]\nName=Other\nExec=unchanged\nIcon=unchanged\n"
class CalendarIcon(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name);self.home=self.root/"home";self.home.mkdir()
        self.data=self.home/".local/share";self.local=self.data/"applications"
        self.desktop=self.home/"Bureau";self.system=self.root/"usr/share"
        self.bank=self.system/"pighub-central/icon-bank";self.state=self.home/".local/state/icons"
        self.launcher=self.system/"applications/pigcalendar.desktop"

    def put(self,p,data):
        p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data);return p

    def plan(self,day):
        return m.plan(self.home,self.data,self.desktop,self.bank,self.system,day=day)

    def test_calendar_art_has_local_day_and_month(self):
        for day,month in ((date(2027,1,1),"JANV."),(date(2027,2,28),"FÉVR."),(date(2028,2,29),"FÉVR."),(date(2027,12,31),"DÉC.")):
            root=ElementTree.fromstring(m.calendar_svg(day))
            texts=[n.text for n in root.findall("{http://www.w3.org/2000/svg}text")]
            self.assertEqual(texts,[month,str(day.day)])
            self.assertEqual(m.calendar_svg(day),m.calendar_svg(day))
        self.assertNotEqual(m.calendar_svg(date(2027,1,1)),m.calendar_svg(date(2027,1,2)))

    def test_rollover_updates_launcher_desktop_hub_and_theme(self):
        self.put(self.launcher,ENTRY)
        self.put(self.system/"icons/hicolor/scalable/apps/pigcalendar.svg",b"<svg/>")
        desktop=self.put(self.desktop/"pigcalendar.desktop",ENTRY)
        self.put(self.data/"pigHub/app/pighub.py",b"# legacy hub")
        old=self.put(self.data/"pigHub/app/assets/pigcalendar.png",b"old")
        theme=self.put(self.home/".icons/pigOSx-Glass/scalable/apps/pigcalendar.svg",b"old")
        other=self.put(self.home/".icons/Custom/scalable/apps/pigcalendar.svg",b"custom")
        canonical=self.data/"icons/hicolor/scalable/apps/pigcalendar.svg"
        png=self.data/"icons/hicolor/256x256/apps/pigcalendar.png"
        local=self.local/"pigcalendar.desktop"
        with patch.object(m,"calendar_png",side_effect=lambda raw:m.PNG+raw):
            for day in (date(2026,12,31),date(2027,1,1),date(2027,1,2)):
                dated=self.data/"icons/pigosx-calendar"/f"pigcalendar-{day.isoformat()}.svg"
                changes=self.plan(day)
                self.assertEqual(changes[dated],m.calendar_svg(day))
                self.assertEqual(changes[canonical],changes[dated])
                self.assertEqual(changes[theme],changes[dated])
                self.assertEqual(changes[png],m.PNG+changes[dated])
                self.assertEqual(changes[old],changes[png])
                self.assertEqual(changes[self.data/"pigHub/app/signature04/pigcalendar.png"],changes[png])
                for path in (local,desktop):
                    self.assertIn(b"Icon="+str(dated).encode(),changes[path])
                    self.assertIn(b"Exec=/usr/bin/pigcalendar %F",changes[path])
                    self.assertIn(b"Icon=unchanged",changes[path])
                self.assertNotIn(other,changes)
                m.apply(self.home,self.state,changes)
                self.assertEqual(self.plan(day),{})
        self.assertEqual(self.launcher.read_bytes(),ENTRY)
        self.assertEqual(other.read_bytes(),b"custom")

    def test_cinnamon_private_launchers_and_unrelated_entries(self):
        self.put(self.launcher,ENTRY)
        custom=self.put(self.home/".cinnamon/panel-launchers/launcher-17.desktop",ENTRY)
        second=self.put(self.data/"cinnamon/panel-launchers/launcher-18.desktop",ENTRY)
        unrelated=self.put(custom.parent/"launcher-19.desktop",ENTRY.replace(b"/usr/bin/pigcalendar",b"/usr/bin/other"))
        changes=self.plan(date(2027,1,1))
        for p in (custom,second):
            self.assertIn(b"pigcalendar-2027-01-01.svg",changes[p])
            self.assertIn(b"Exec=/usr/bin/pigcalendar %F",changes[p])
        self.assertNotIn(unrelated,changes)
        m.apply(self.home,self.state,changes)
        self.assertEqual(self.plan(date(2027,1,1)),{})
        changes=self.plan(date(2027,1,2))
        self.assertIn(b"pigcalendar-2027-01-02.svg",changes[custom])

    def test_no_calendar_no_dynamic_icon(self):
        self.assertEqual(self.plan(date(2027,1,1)),{})
        self.put(self.launcher,ENTRY.replace(b"/usr/bin/pigcalendar",b"/usr/bin/other"))
        self.assertEqual(self.plan(date(2027,1,1)),{})

    def test_timer_runs_at_midnight_and_after_login(self):
        script=(Path(__file__).resolve().parents[1]/"build-deb.sh").read_text()
        for setting in ("OnCalendar=*-*-* 00:00:00","Persistent=true","OnStartupSec=15s","OnUnitActiveSec=15min"):
            self.assertIn(setting,script)

if __name__=="__main__":unittest.main()

