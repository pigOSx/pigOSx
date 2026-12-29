import sys
import unittest
from unittest.mock import patch
from pathlib import Path
src=Path(__file__).resolve().parents[1]/'src'
if src.exists():sys.path.insert(0,str(src))
import backend as b
class ServerTests(unittest.TestCase):
    def test_cli_columns(self):
        self.assertEqual(b.parse_nord_locations('France      United_States\nAustralia    United_Kingdom\n'),['Australia','France','United_Kingdom','United_States'])
        self.assertEqual(b.parse_nord_locations('Los_Angeles     New_York\nSeattle   Miami'),['Los_Angeles','Miami','New_York','Seattle'])
        self.assertEqual(b.parse_nord_locations('Please try again later.\nWarning: https://bad.invalid\n'),[])
    def test_destination_validation(self):
        self.assertEqual(b.nord_connect_args('best'),())
        self.assertEqual(b.nord_connect_args('GB','London'),('uk','London'))
        self.assertEqual(b.nord_connect_args('United_States','New_York'),('United_States','New_York'))
        self.assertEqual(b.nord_connect_args('best',server='FR123.nordvpn.com'),('fr123',))
        for bad in ['--help','https://bad.invalid','usa123 fake','x;ls','fr123.evil.invalid']:
            with self.assertRaises(b.VPNError):b.nord_connect_args('best',server=bad)
        with self.assertRaises(b.VPNError):b.nord_connect_args('--group')
        with self.assertRaises(b.VPNError):b.nord_connect_args('France','--help')
    def test_countries_and_cities(self):
        with patch.object(b,'nord_command',side_effect=[('France United_States',0),('Paris Marseille',0)]) as cmd:
            self.assertEqual(b.Nord().countries(),['France','United_States'])
            self.assertEqual(b.Nord().cities('FR'),['Marseille','Paris'])
            self.assertEqual(cmd.call_args.args,('cities','France'))
    def test_server_number_and_city_connect(self):
        for target,city,server,args in [('France','Paris','',('connect','France','Paris')),('best','','fr123',('connect','fr123'))]:
            with patch.object(b.Nord,'status',return_value=b.State('off',login='logged in')),patch.object(b,'external_tunnels',return_value=[]),patch.object(b,'nord_command',return_value=('Auto-connect: disabled',0)) as cmd:
                b.Nord().connect(target,city,server);self.assertEqual(cmd.call_args.args,args)
    def test_exact_server_reported(self):
        st=b.parse_nord('Status: Connected\nServer: France #123\nCountry: France\nCity: Paris')
        self.assertEqual(st.server,'France #123');self.assertEqual(st.mode,'caution')
    def test_switch_does_not_connect_on_unconfirmed_disconnect(self):
        with patch.object(b.Nord,'status',return_value=b.State('caution')),patch.object(b.Nord,'disconnect',return_value=b.State('unknown')),patch.object(b.Nord,'connect') as connect:
            with self.assertRaises(b.VPNError):b.Nord().change_server('France','Paris')
            connect.assert_not_called()
    def test_switch_validates_before_disconnect(self):
        with patch.object(b.Nord,'disconnect') as disconnect:
            with self.assertRaises(b.VPNError):b.Nord().change_server('best',server='bad')
            disconnect.assert_not_called()
    def test_tray_uses_provider_setting_only(self):
        with patch.object(b,'nord_command',return_value=('Tray disabled',0)) as cmd:
            self.assertFalse(b.Nord().set_tray(False));cmd.assert_called_once_with('set','tray','off')
    def test_expired_account_without_leaking_link(self):
        raw='Your account has expired. Renew your subscription now. https://example.invalid/?trusted_pass_token=FAKE'
        self.assertEqual(b.nord_auth_status(raw,1),'subscription')
        self.assertIn('expiré',b.nord_failure(raw,'Erreur'))
        self.assertNotIn('FAKE',b.nord_failure(raw,'Erreur'))
if __name__=='__main__':unittest.main()
