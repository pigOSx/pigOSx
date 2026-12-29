import sys
import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
import backend as b

BASE='Internet connectivity: available\nLogin state: Logged in\nFirewall state: On\nConnect state: Connected: London - Custard\nProtocol: WireGuard:443\nData usage: 24.16 MB / 10.00 GB\n'
class BackendTests(unittest.TestCase):
    def test_confirmed(self):
        s=b.parse_status(BASE);self.assertEqual((s.mode,s.location,s.firewall),('active','London - Custard','On'));self.assertEqual(s.usage,'24.16 MB / 10.00 GB')
    def test_pending_or_interference_never_green(self):
        self.assertEqual('pending',b.parse_status(BASE.replace('Connected:','*Connected:')).mode)
        self.assertEqual('caution',b.parse_status(BASE+'Network interference detected').mode)
        self.assertEqual('caution',b.parse_status(BASE.replace('Firewall state: On','Firewall state: Off')).mode)
        self.assertEqual('unknown',b.parse_status('Connection request accepted').mode)
    def test_disconnected_firewall(self):
        s=BASE.replace('Connected: London - Custard','Disconnected');self.assertEqual('caution',b.parse_status(s).mode);self.assertEqual('off',b.parse_status(s.replace('Firewall state: On','Firewall state: Off')).mode)
    def test_account_required_when_reported(self):
        s=b.parse_status('Login state: Not logged in\nFirewall state: Off\n')
        self.assertEqual('off',s.mode);self.assertEqual('Not logged in',s.login)
        self.assertIn('Compte',s.detail)
        self.assertNotEqual('off',b.parse_status('Login state: Not logged in\nFirewall state: On\n').mode)
    @patch.object(b.Windscribe,'available',return_value=True)
    @patch.object(b,'prepare_config')
    @patch.object(b,'run',return_value=('',0))
    @patch.object(b,'config_ok',return_value=False)
    def test_prepare_requires_preferences_still_valid(self,*_):
        with self.assertRaises(b.VPNError):b.Windscribe().prepare()
    def test_country_requires_reported_location(self):
        self.assertEqual('GB',b.country_from_locations('London - Custard','United Kingdom - London - Custard\nGermany - Frankfurt - Castle'))
        self.assertEqual('',b.country_from_locations('London - Unknown','United Kingdom - London - Custard'))
        self.assertEqual('',b.country_from_locations('London','United Kingdom - London - Custard\nCanada East - London - Maple'))
    def test_config_preserves_unrelated_values_and_backup(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'test.conf';p.write_text('[General]\nLanguage=fr\n[Connection]\nAutoconnect=true\nSplitTunnelingEnabled=true\nAllowLANTraffic=true\n[Networks]\nWiFi\\NetworkTrustType=Secured\n')
            b.prepare_config(p);self.assertTrue(b.config_ok(p));self.assertIn('AllowLANTraffic=true',p.read_text());self.assertIn('WiFi\\NetworkTrustType=Secured',p.read_text());self.assertEqual(0o600,p.stat().st_mode&0o777);self.assertEqual(1,len(list(p.parent.glob('*.bak'))))
            b.prepare_config(p);self.assertEqual(1,len(list(p.parent.glob('*.bak'))))
    def test_always_on_not_overridden(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'test.conf';original='[Connection]\nFirewallMode=Always On+\n';p.write_text(original)
            with self.assertRaises(b.VPNError):b.prepare_config(p)
            self.assertEqual(original,p.read_text())
    @patch.object(b,'config_ok',return_value=True)
    @patch.object(b,'external_tunnels',return_value=['nordlynx'])
    @patch.object(b.Windscribe,'status',return_value=b.State('off',firewall='Off',login='Logged in'))
    @patch.object(b,'run')
    def test_conflict_blocks(self,run,status,external,config):
        with self.assertRaises(b.VPNError):b.Windscribe().connect('GB')
        run.assert_not_called()
    @patch.object(b,'config_ok',return_value=True)
    @patch.object(b,'external_tunnels',return_value=[])
    @patch.object(b.Windscribe,'status',return_value=b.State('off',firewall='Off',login='Logged in'))
    @patch.object(b,'run',return_value=('',0))
    def test_explicit_wireguard_only(self,run,*_):
        b.Windscribe().connect('CH');run.assert_called_once_with(['windscribe-cli','connect','CH','wireguard'],timeout=80)
        with self.assertRaises(b.VPNError):b.Windscribe().connect('JP')
    @patch.object(b,'config_ok',return_value=False)
    @patch.object(b.Windscribe,'available',return_value=True)
    @patch.object(b,'run')
    def test_unprepared_status_does_not_start_engine(self,run,*_):
        self.assertEqual('setup',b.Windscribe().status().mode);run.assert_not_called()
    @patch.object(b,'nm_profiles',return_value=[('123','profile')])
    @patch.object(b,'run',return_value=('yes\n',0))
    def test_nm_autoconnect_blocked(self,run,*_):
        with self.assertRaises(b.VPNError):b.NMProfiles().connect('123')
        self.assertEqual(1,run.call_count)
    @patch.object(b,'nm_active',return_value=[('123','wireguard','wg1')])
    @patch.object(b,'nm_profiles',return_value=[('123','profile')])
    @patch.object(b,'route_device',side_effect=['wg1','wg1','eth0','wg1'])
    def test_nm_partial_not_claimed(self,*_):
        state=b.NMProfiles().status('123');self.assertEqual('caution',state.mode);self.assertIn('NON confirmé',state.detail)

class MultiProviderTests(unittest.TestCase):
    def test_catalogue_and_tamper(self):
        import json
        obj=json.loads(Path(b.__file__).with_name('providers.json').read_text())
        self.assertEqual(len(b.validate_catalogue(obj)['providers']),7)
        obj['providers'][0]['method']='nord'
        with self.assertRaises(ValueError):b.validate_catalogue(obj)
        obj['providers'][0]['method']='wind';obj['providers'][0]['account']='https://windscribe.com.evil.example'
        with self.assertRaises(ValueError):b.validate_catalogue(obj)
    @patch.object(b.Riseup,'available',return_value=True)
    @patch.object(b,'external_tunnels',return_value=[])
    @patch.object(b,'run',return_value=('',1))
    @patch.object(b.subprocess,'Popen')
    def test_riseup_explicit_launch_and_graceful_stop(self,popen,run,tunnels,avail):
        client=b.Riseup()
        self.assertEqual(client.status().mode,'off');popen.assert_not_called()
        p=popen.return_value;p.poll.return_value=None
        self.assertEqual(client.connect().mode,'pending')
        self.assertEqual(popen.call_args.args[0],['riseup-vpn','--start-vpn','on'])
        self.assertNotIn('--web-api',popen.call_args.args[0])
        self.assertEqual(client.disconnect().mode,'off');p.terminate.assert_called_once();p.kill.assert_not_called()
    @patch.object(b.Riseup,'available',return_value=True)
    @patch.object(b,'external_tunnels',return_value=['nordlynx'])
    @patch.object(b.subprocess,'Popen')
    def test_riseup_conflict_blocks(self,popen,*_):
        with self.assertRaises(b.VPNError):b.Riseup().connect()
        popen.assert_not_called()
    @patch.object(b,'external_tunnels',return_value=['tun0'])
    @patch.object(b,'route_device',side_effect=['tun0','tun0'])
    @patch.object(b.Riseup,'available',return_value=True)
    def test_riseup_route_not_proof(self,*_):
        from unittest.mock import Mock
        client=b.Riseup();client.process=Mock();client.process.poll.return_value=None
        self.assertEqual(client.status().mode,'caution')
    def test_nord_status(self):
        state=b.parse_nord('Status: Connected\nCountry: United Kingdom\nCity: London\nCurrent technology: NORDLYNX\n')
        self.assertEqual((state.mode,state.country),('caution','GB'))
        self.assertEqual(b.parse_nord('Status: Disconnected').mode,'off')
        self.assertEqual(b.parse_nord('Connecting request accepted').mode,'unknown')
    @patch.object(b.Nord,'status',return_value=b.State('off',login='logged in'))
    @patch.object(b,'external_tunnels',return_value=[])
    @patch.object(b,'nord_command',return_value=('Auto-connect: disabled\n',0))
    def test_nord_uk(self,run,*_):
        b.Nord().connect('GB')
        self.assertEqual(run.call_args.args,('connect','uk'))
    @patch.object(b.Nord,'status',return_value=b.State('off',login='logged in'))
    @patch.object(b,'external_tunnels',return_value=[])
    @patch.object(b,'nord_command',return_value=('Auto-connect: enabled\n',0))
    def test_nord_prevents_autoconnect(self,run,*_):
        with self.assertRaises(b.VPNError):b.Nord().connect('US')
        self.assertEqual(run.call_count,1)

if __name__=='__main__':unittest.main()

