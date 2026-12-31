"""Tests du diagnostic matériel et de la construction monofichier sans installation."""
import base64
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "piginstall"))
sys.path.insert(0, str(ROOT / "tools"))
import pigInstall
from build_piginstall import build


def hardware(**updates):
    return {"os": {"ID": "linuxmint"}, "arch": "x86_64", "desktop": "X-Cinnamon",
            "live": False, "vendor": "Generic", "model": "Desktop", "chassis": "3",
            "ram_mib": 16000, "battery": False, "gpus": [], "disks": [], "displays": [],
            **updates}


class HardwareTest(unittest.TestCase):
    def test_imac_5k(self):
        display = pigInstall.parse_xrandr(
            "DP-1 connected primary 5120x2880+0+0 (normal) 597mm x 336mm")
        plan = pigInstall.plan(hardware(vendor="Apple Inc.", model="iMac17,1", displays=display))
        self.assertEqual(plan["machine"], "apple-imac")
        self.assertEqual(plan["display"], "mono-ecran")
        self.assertEqual(plan["screens"][0]["approx_ppi"], 218)
        self.assertEqual(plan["screens"][0]["scale_suggestion"], "tester 2×")

    def test_two_monitors_mixed_density(self):
        displays = pigInstall.parse_xrandr(
            "HDMI-1 connected primary 1920x1080+0+0 (normal) 531mm x 299mm\n"
            "DP-1 connected 3840x2160+1920+0 (normal) 600mm x 340mm\n"
            "HDMI-2 disconnected (normal)\n"
            "DP-2 connected (normal) 500mm x 300mm")
        p = pigInstall.plan(hardware(displays=displays))
        self.assertEqual(p["display"], "multi-ecrans")
        self.assertEqual(len(p["screens"]), 2)
        self.assertEqual(p["screens"][0]["scale_suggestion"], "tester 1×")
        self.assertEqual(p["screens"][1]["scale_suggestion"], "tester 1,25× à 1,5×")
        self.assertEqual(displays[1]["x"], 1920)
        self.assertFalse(displays[3-1]["active"])

    def test_portable(self):
        p = pigInstall.plan(hardware(battery=True, ram_mib=3800,
                  gpus=[{"vendor":"NVIDIA"}]))
        self.assertEqual(p["machine"], "portable")
        self.assertEqual(p["performance"], "leger")
        self.assertTrue(any("NVIDIA" in s for s in p["notes"]))

    def test_hdd(self):
        p = pigInstall.plan(hardware(disks=[{"rotational": True, "removable": False}]))
        self.assertEqual(p["performance"], "leger")

    def test_external_hdd_does_not_trigger_if_removable(self):
        p = pigInstall.plan(hardware(disks=[{"rotational": True, "removable": True}]))
        self.assertEqual(p["performance"], "standard")

    def test_block_ineligible_systems(self):
        for changes in ({"arch": "aarch64"}, {"live": True}, {"desktop": "GNOME"},
                        {"os": {"ID": "debian"}}):
            with self.subTest(changes=changes):
                self.assertFalse(pigInstall.plan(hardware(**changes))["pilot_install_eligible"])
        self.assertTrue(pigInstall.plan(hardware())["pilot_install_eligible"])

    def test_unknown_display(self):
        self.assertEqual(pigInstall.plan(hardware())["display"], "a-detecter")

    def test_drm_fallback_unknown_active(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp) / "card0-DP-1"
            d.mkdir()
            (d / "status").write_text("connected\n")
            (d / "modes").write_text("3840x2160\n1920x1080\n")
            displays = pigInstall.drm_displays(Path(tmp))
            self.assertIsNone(displays[0]["active"])
            self.assertEqual(displays[0]["width"], 3840)

    def test_xrandr_offsets(self):
        d = pigInstall.parse_xrandr("DP-1 connected 1920x1080-1920+0 500mm x 300mm")[0]
        self.assertEqual(d["x"], -1920)

    def test_save_profile_once(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.assertTrue(pigInstall.save_hardware_profile({"machine": "portable"}, root))
            self.assertFalse(pigInstall.save_hardware_profile({"machine": "poste-fixe"}, root))
            path = root / "pigosx" / "hardware-profile.json"
            data = json.loads(path.read_text())
            self.assertFalse(data["applied"])
            self.assertEqual(data["plan"]["machine"], "portable")
            self.assertEqual(path.stat().st_mode & 0o777, 0o600)

    def test_os_release(self):
        self.assertEqual(pigInstall.os_release('ID=linuxmint\nPRETTY_NAME="Mint Test"\nSECRET=x'),
                         {"ID":"linuxmint","PRETTY_NAME":"Mint Test"})


class ScreenshotTest(unittest.TestCase):
    def test_missing_tool(self):
        with patch.object(pigInstall, "output", return_value=""):
            self.assertEqual(pigInstall.screenshot_dependencies(), ["gnome-screenshot"])

    def test_already_installed(self):
        with patch.object(pigInstall, "output", return_value="install ok installed"):
            self.assertEqual(pigInstall.screenshot_dependencies(), [])


class CalendarDependenciesTest(unittest.TestCase):
    def test_missing_tool(self):
        with patch.object(pigInstall, "output", return_value="") as query:
            self.assertEqual(pigInstall.calendar_dependencies(), ["gnome-online-accounts-gtk"])
            query.assert_called_once_with(["dpkg-query", "-W", "-f", "${Status}", "gnome-online-accounts-gtk"])

    def test_already_installed(self):
        with patch.object(pigInstall, "output", return_value="install ok installed"):
            self.assertEqual(pigInstall.calendar_dependencies(), [])


class FullCalendarTest(unittest.TestCase):
    def setUp(self):
        spec = importlib.util.spec_from_file_location("couenne_full", ROOT / "piginstall/full/__main__.py")
        self.full = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.full)

    def test_install_missing(self):
        with patch.object(self.full, "installed", side_effect=[False, True]), \
                patch.object(self.full, "apt_install") as apt, \
                patch.object(self.full.shutil, "which", return_value="/usr/bin/gnome-online-accounts-gtk"), \
                patch.object(self.full, "call") as call:
            self.full.online_accounts()
            apt.assert_called_once_with(["gnome-online-accounts-gtk"])
            call.assert_not_called()

    def test_preserve_existing(self):
        with patch.object(self.full, "installed", return_value=True), \
                patch.object(self.full, "apt_install") as apt, \
                patch.object(self.full.shutil, "which", return_value="/usr/bin/gnome-online-accounts-gtk"), \
                patch.object(self.full, "call") as call:
            self.full.online_accounts()
            apt.assert_not_called()
            call.assert_not_called()

    def test_failure_is_visible(self):
        with patch.object(self.full, "installed", return_value=True), \
                patch.object(self.full.shutil, "which", return_value=None):
            with self.assertRaises(RuntimeError):
                self.full.online_accounts()

    def test_stage_registered(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.full.R = Path(tmp)
            self.full.stages()
            self.assertIs(self.full.STAGES["Comptes en ligne"], self.full.online_accounts)
            keys = list(self.full.STAGES)
            self.assertLess(keys.index("Comptes en ligne"), keys.index("pigStyle"))


class HubIconsTest(unittest.TestCase):
    def setUp(self):
        spec = importlib.util.spec_from_file_location("hub_icons", ROOT / "piginstall/full/pigHub-Icones-1.0.py")
        self.icons = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.icons)

    def test_signature_bank(self):
        self.assertEqual(len(self.icons.BANK), 18)
        for name, encoded in self.icons.BANK.items():
            raw = base64.b64decode(encoded, validate=True)
            self.assertTrue(raw.startswith(b"\x89PNG\r\n\x1a\n"), name)
        self.assertIn("pighub.png", self.icons.BANK)
        self.assertIn("pigarchive.png", self.icons.BANK)

    def test_priority_and_idempotence(self):
        old = "def icon_candidates(r):\n    app=r.get('app')\n    key=r['key']\n    yield ASSETS/'pigarchive.png'\n\ndef dummy():\n    pass\n"
        new = self.icons.patch_code(old)
        self.assertEqual(self.icons.patch_code(new), new)
        ns = {"ASSETS": Path("/tmp/hub/assets"), "re": __import__("re")}
        exec(new, ns)
        imgs = ns["icon_candidates"]({"key": "pigarchive", "app": None})
        self.assertEqual(next(imgs), Path("/tmp/hub/signature04/pigarchive.png"))

    def test_backup_and_restore(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            data = root / ".local/share"
            app = data / "pigHub/app"
            assets = app / "assets"
            assets.mkdir(parents=True)
            source = b"def icon_candidates(r):\n    app=r.get('app')\n    key=r['key']\n    yield ASSETS/'pigarchive.png'\n\ndef dummy():\n    pass\n"
            (app / "pighub.py").write_bytes(source)
            (assets / "pighub.png").write_bytes(b"old header")
            with patch.multiple(self.icons, HOME=root, DATA=data, APP=app, STATE=root/"state"), \
                    patch.object(self.icons, "closed"):
                self.icons.install()
                self.assertEqual(len(list((app / "signature04").glob("*.png"))), 18)
                self.assertFalse(self.icons.make_plan())
                self.icons.rollback()
                self.assertEqual((app/"pighub.py").read_bytes(), source)
                self.assertEqual((assets/"pighub.png").read_bytes(), b"old header")

    def test_final_install_stage(self):
        spec = importlib.util.spec_from_file_location("couenne_full", ROOT / "piginstall/full/__main__.py")
        full = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(full)
        with tempfile.TemporaryDirectory() as tmp:
            full.R = Path(tmp)
            full.stages()
            self.assertEqual(list(full.STAGES)[-1], "Icônes pigHub")
            with patch.object(full,"runfile") as run:
                full.STAGES["Icônes pigHub"]()
                run.assert_called_once_with("pigHub-Icones-1.0.py")


class BundleTest(unittest.TestCase):
    def payload(self):
        data = b"fixture"
        return [{"filename": f"{name}_1.0_all.deb", "base64": base64.b64encode(data).decode(),
                 "sha256": hashlib.sha256(data).hexdigest()} for name in sorted(pigInstall.PACKAGE_NAMES)]

    def test_manifest(self):
        self.assertEqual(len(pigInstall.manifest_rows(self.payload())), 6)

    def test_tamper(self):
        rows = self.payload()
        rows[0]["sha256"] = "0"*64
        with self.assertRaises(ValueError):
            pigInstall.manifest_rows(rows)

    def test_traversal(self):
        rows = self.payload()
        rows[0]["filename"] = "../" + rows[0]["filename"]
        with self.assertRaises(ValueError):
            pigInstall.manifest_rows(rows)

    def test_incomplete(self):
        with self.assertRaises(ValueError):
            pigInstall.manifest_rows(self.payload()[:-1])

    def test_duplicate(self):
        rows = self.payload()
        with self.assertRaises(ValueError):
            pigInstall.manifest_rows(rows + [rows[0]])

    def test_build_real_bundle(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)/"pigInstall-Test.py"
            build(ROOT/"validated-packages/pilot", out)
            result = subprocess.run([sys.executable, str(out), "--verify-bundle"],
                                    capture_output=True, text=True, check=True)
            self.assertEqual(result.stdout.count(" : OK"), 6)
            result = subprocess.run([sys.executable, str(out), "--json"],
                                    capture_output=True, text=True, check=True)
            self.assertIn("plan", json.loads(result.stdout))


if __name__ == "__main__":
    unittest.main()
