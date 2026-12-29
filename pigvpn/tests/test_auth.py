import os
import sys
import unittest
from unittest.mock import patch, Mock
from pathlib import Path
src=Path(__file__).resolve().parents[1]/'src'
if src.exists():sys.path.insert(0,str(src))
import backend as b

class NordTests(unittest.TestCase):
    def setUp(self):
        self.available=patch.object(b.Nord,'available',return_value=True);self.available.start();self.addCleanup(self.available.stop)
    def test_exact_observed_error(self):
        with patch.object(b,'nord_command',side_effect=[('Status: Disconnected',0),("You're not logged in.",1)]):
            st=b.Nord().status()
            self.assertEqual((st.mode,st.login),('off','logged out'))
    def test_connected_not_green_unverified(self):
        with patch.object(b,'nord_command',return_value=('Status: Connected\nCountry: France\nCity: Paris',0)):
            st=b.Nord().status()
            self.assertEqual((st.mode,st.login,st.country),('caution','logged in','FR'))
    def test_subscription(self):
        self.assertEqual(b.nord_auth_status('Email Address: example@example.invalid\nVPN Service: Expired',0),'subscription')
        self.assertEqual(b.nord_auth_status('Permission denied',1),'unknown')
    def test_url_only_official(self):
        url='https://api.nordvpn.com/v1/users/oauth/login-redirect?attempt=test'
        self.assertEqual(b.nord_login_url('Continue in the browser: '+url),url)
        self.assertFalse(b.nord_login_url('https://api.nordvpn.com.evil.invalid/v1/users/oauth/login-redirect?attempt=x'))
        self.assertFalse(b.nord_login_url('https://api.nordvpn.com@evil.invalid/v1/users/oauth/login-redirect?attempt=x'))
        self.assertFalse(b.nord_login_url('https://api.nordvpn.com/other?attempt=x'))
    def test_privacy_and_browser(self):
        url='https://api.nordvpn.com/v1/users/oauth/login-redirect?attempt=test'
        for allow in (False,True):
            with patch.object(b,'nord_command',side_effect=[('Analytics set',0),('Continue in the browser: '+url,0)]) as cmd:
                self.assertEqual(b.Nord().begin_login(allow),url)
                self.assertEqual(cmd.call_args_list[0].args,('set','analytics','on' if allow else 'off'))
                self.assertEqual(cmd.call_args_list[1].kwargs['consent'],'y' if allow else 'n')
    def test_connect_does_not_run_if_logged_out(self):
        with patch.object(b.Nord,'status',return_value=b.State('off',login='logged out',detail='Identifiez votre compte.')),patch.object(b,'external_tunnels',return_value=[]),patch.object(b,'nord_command') as cmd:
            with self.assertRaises(b.VPNError):b.Nord().connect('best')
            cmd.assert_not_called()
    def test_disconnect_unknown_not_sent(self):
        with patch.object(b.Nord,'status',return_value=b.State('unknown')),patch.object(b,'nord_command') as cmd:
            with self.assertRaises(b.VPNError):b.Nord().disconnect()
            cmd.assert_not_called()
    def test_disconnect_off_does_nothing(self):
        with patch.object(b.Nord,'status',return_value=b.State('off',login='logged out')),patch.object(b,'nord_command') as cmd:
            self.assertEqual(b.Nord().disconnect().mode,'off');cmd.assert_not_called()
    def test_cli_reads_stderr_and_consent(self):
        with patch.object(b.subprocess,'run',return_value=Mock(stdout='',stderr="You're not logged in.",returncode=1)) as proc:
            raw,rc=b.nord_command('login',consent='n')
            self.assertIn('not logged in',raw);self.assertEqual(rc,1)
            self.assertEqual(proc.call_args.kwargs['input'],'n\n')
            self.assertNotIn('stdin',proc.call_args.kwargs)

class WindTests(unittest.TestCase):
    def test_credentials_pass_only_stdin(self):
        with patch.object(b.Windscribe,'available',return_value=True),patch.object(b,'config_ok',return_value=True),patch.object(b.Windscribe,'status',return_value=b.State('off',login='Logged in')),patch.object(b.subprocess,'run',return_value=Mock(stdout='',stderr='',returncode=0)) as proc:
            self.assertEqual(b.Windscribe().login('testuser','testpass','123456').login,'Logged in')
            self.assertEqual(proc.call_args.args[0],['windscribe-cli','login'])
            self.assertEqual(proc.call_args.kwargs['input'],'testuser\ntestpass\n123456\n')
    def test_captcha_is_not_claimed_supported(self):
        with patch.object(b.Windscribe,'available',return_value=True),patch.object(b,'config_ok',return_value=True),patch.object(b.Windscribe,'status',return_value=b.State('off',login='Logged out')),patch.object(b.subprocess,'run',return_value=Mock(stdout='CAPTCHA required',stderr='',returncode=1)):
            with self.assertRaisesRegex(b.VPNError,'CAPTCHA'): b.Windscribe().login('testuser','testpass')

if __name__=='__main__':unittest.main()
