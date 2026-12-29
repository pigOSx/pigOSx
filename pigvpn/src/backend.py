"""Provider adapters. No credential capture, no root execution, no shell interpolation."""
from dataclasses import dataclass
from pathlib import Path
import getpass
import json
import os
import re
import shutil
import subprocess
import tempfile
import time
import urllib.request
import ipaddress

VERSION = '0.1.1'
COUNTRIES = {
    'GB': ('🇬🇧', 'Royaume-Uni', 'United Kingdom', 'UK'),
    'CH': ('🇨🇭', 'Suisse', 'Switzerland'), 'US': ('🇺🇸', 'États-Unis', 'United States', 'US East', 'US West', 'US Central'),
    'FR': ('🇫🇷', 'France', 'France'), 'CA': ('🇨🇦', 'Canada', 'Canada', 'Canada East', 'Canada West'),
    'DE': ('🇩🇪', 'Allemagne', 'Germany'), 'NL': ('🇳🇱', 'Pays-Bas', 'Netherlands'),
    'NO': ('🇳🇴', 'Norvège', 'Norway'), 'RO': ('🇷🇴', 'Roumanie', 'Romania'), 'HK': ('🇭🇰', 'Hong Kong', 'Hong Kong'),
    'FI': ('🇫🇮','Finlande','Finland'), 'JP': ('🇯🇵','Japon','Japan'), 'PL': ('🇵🇱','Pologne','Poland'),
    'SG': ('🇸🇬','Singapour','Singapore'), 'MX': ('🇲🇽','Mexique','Mexico'),
}
FREE = tuple(COUNTRIES)[:10]
PROTON = ('NL','JP','RO','PL','NO','CH','SG','MX','CA','US')
CONFIG = Path.home()/'.config/Windscribe/windscribe_cli.conf'
SESSION_SETTINGS = {'Autoconnect':'false','SplitTunnelingEnabled':'false','ConnectedDNSMode':'Auto','SplitDNS':'false','FirewallMode':'Auto','FirewallWhen':'Before Connection','ShareProxyGatewayEnabled':'false'}

class VPNError(Exception): pass

@dataclass(frozen=True)
class State:
    mode: str = 'unknown'  # off, pending, active, caution, unknown, setup
    location: str = ''
    protocol: str = ''
    firewall: str = ''
    usage: str = ''
    login: str = ''
    detail: str = ''
    country: str = ''


def run(args, timeout=15, check=True):
    env = dict(os.environ, LC_ALL='C', LANG='C', LANGUAGE='en')
    try:
        p = subprocess.run(args, stdin=subprocess.DEVNULL, capture_output=True, text=True,
                           errors='replace', timeout=timeout, env=env)
    except (OSError, subprocess.TimeoutExpired) as e:
        raise VPNError('Moteur indisponible ou délai dépassé. Vérifiez son état.') from e
    if check and p.returncode:
        raise VPNError(f'La commande {Path(args[0]).name} a échoué (code {p.returncode}). Ouvrez « État du moteur » pour voir son diagnostic réel.')
    return p.stdout, p.returncode


def parse_status(raw):
    fields = {m.group(1).strip().lower():m.group(2).strip() for m in re.finditer(r'^([^:\n]+):\s*(.*?)\s*$',raw,re.M)}
    s=fields.get('connect state',''); firewall=fields.get('firewall state',''); login=fields.get('login state','')
    shared=dict(protocol=fields.get('protocol',''), firewall=firewall, usage=fields.get('data usage',''), login=login)
    if re.match(r'^\*Connected\b',s,re.I):
        return State('pending', detail='Test du tunnel par Windscribe…',**shared)
    m=re.match(r'^Connected:\s*(.+)$',s,re.I)
    if m:
        location=m.group(1).strip()[:100]
        if 'network interference' in raw.lower() or firewall.lower() != 'on':
            return State('caution',location,detail='Tunnel signalé, contrôle réseau ou firewall nécessaire.',**shared)
        return State('active',location,detail='Tunnel établi selon Windscribe · firewall actif.',**shared)
    if not s and login.lower() in ('logged out','not logged in','signed out') and firewall.lower()=='off':
        return State('off',detail='Compte Windscribe à connecter.',**shared)
    if s.lower()=='disconnected':
        return State('off' if firewall.lower()=='off' else 'caution', detail='Windscribe déconnecté' if firewall.lower()=='off' else 'VPN coupé, firewall non confirmé désactivé.',**shared)
    if re.match(r'^(Connecting|Disconnecting|Reconnecting)\b',s,re.I):
        return State('pending',detail='Le moteur travaille…',**shared)
    return State('unknown',detail='État inconnu : pas de confirmation de tunnel.',**shared)


def section_values(text, section='Connection'):
    current=''; result={}
    for line in text.splitlines():
        if re.fullmatch(r'\[.*\]',line.strip()): current=line.strip()[1:-1]
        elif current==section and '=' in line and not line.lstrip().startswith(('#',';')):
            k,v=line.split('=',1); result[k.strip()]=v.strip()
    return result


def apply_section(text, section, values):
    lines=text.splitlines(); starts=[i for i,l in enumerate(lines) if l.strip()==f'[{section}]']
    if len(starts)>1: raise VPNError('Configuration ambiguë. Utilisez le client officiel.')
    if not starts: return text.rstrip()+f'\n\n[{section}]\n'+''.join(f'{k}={v}\n' for k,v in values.items())
    start=starts[0]; end=next((i for i in range(start+1,len(lines)) if re.fullmatch(r'\[.*\]',lines[i].strip())),len(lines))
    out=[l for l in lines[start+1:end] if l.split('=',1)[0].strip() not in values]
    return '\n'.join(lines[:start+1]+out+[f'{k}={v}' for k,v in values.items()]+lines[end:])+'\n'


def atomic(path, content):
    path.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
    fd, temp=tempfile.mkstemp(prefix='.pigvpn-',dir=path.parent)
    try:
        with os.fdopen(fd,'w',encoding='utf-8') as f: f.write(content)
        os.replace(temp,path)
    finally:
        if os.path.exists(temp): os.unlink(temp)


def config_ok(path=CONFIG):
    try:
        if path.is_symlink(): return False
        text=path.read_text(); values=section_values(text)
        return all(values.get(k)==v for k,v in SESSION_SETTINGS.items()) and section_values(text,'General').get('Language')=='en'
    except OSError: return False


def prepare_config(path=CONFIG):
    if path.is_symlink(): raise VPNError('Configuration liée : modification refusée.')
    old=path.read_text() if path.exists() else ''
    if section_values(old).get('FirewallMode','').startswith('Always On'):
        raise VPNError('Le firewall permanent est activé. Désactivez-le vous-même dans Windscribe avant d’utiliser le mode session.')
    if old and not config_ok(path):
        backup=path.parent/f'windscribe_cli.conf.pigvpn-{time.time_ns()}.bak'
        atomic(backup,old)
    new=apply_section(apply_section(old,'Connection',SESSION_SETTINGS),'General',{'Language':'en'})
    if new!=old: atomic(path,new)
    if not config_ok(path): raise VPNError('Préférences session non confirmées.')


def country_from_locations(location, raw):
    # CLI format Region - City - Nickname; country matches must be unambiguous.
    loc=location.casefold(); matches=set()
    for line in raw.splitlines():
        parts=[p.strip() for p in line.strip(' *+\t').split(' - ')]
        if len(parts)<3: continue
        region,city=parts[:2]
        candidate=' - '.join(parts[1:]).casefold()
        if loc not in (candidate,city.casefold()): continue
        for code,(_,_,*names) in COUNTRIES.items():
            if region.casefold() in [n.casefold() for n in names]: matches.add(code)
    return next(iter(matches)) if len(matches)==1 else ''


def external_tunnels():
    # Read-only best effort; never disable a foreign tunnel or its firewall.
    out,_=run(['ip','-j','-d','link','show'])
    try: links=json.loads(out)
    except ValueError as e: raise VPNError('Interfaces réseau illisibles.') from e
    result=[]
    for link in links:
        name=link.get('ifname',''); kind=link.get('linkinfo',{}).get('info_kind','')
        if 'UP' in link.get('flags',[]) and (kind in ('wireguard','tun','tuntap','xfrm') or re.match(r'^(tun\d|wg\d|nordlynx|proton|tailscale|windscribe|hide\.me)',name,re.I)):
            result.append(name)
    if shutil.which('nmcli'):
        for uuid,kind,device in nm_active():
            if kind in ('vpn','wireguard') and device not in result: result.append(device or kind)
    return result


def check_ip():
    # Explicit UI action only. No proxy env, no storage, no raw IP at startup.
    opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
    req=urllib.request.Request('https://ipwho.is/',headers={'User-Agent':'pigVPN/'+VERSION,'Accept':'application/json'})
    try:
        with opener.open(req,timeout=8) as response:
            obj=json.loads(response.read(16384))
        if not obj.get('success'): raise ValueError()
        ip=str(ipaddress.ip_address(obj['ip'])); country=str(obj['country_code']).upper()
        if not re.fullmatch('[A-Z]{2}',country): raise ValueError()
        return ip,country,str(obj.get('country',''))[:80]
    except (OSError,ValueError,TypeError,KeyError) as e:
        raise VPNError('Impossible de vérifier l’adresse de sortie. Aucun résultat supposé.') from e


class Windscribe:
    @staticmethod
    def available(): return shutil.which('windscribe-cli') is not None
    def status(self):
        if not self.available(): return State('setup',detail='Installer le moteur officiel Windscribe.')
        if not config_ok(): return State('setup',detail='Préparer le mode session avant la première connexion.')
        out,rc=run(['windscribe-cli','status'],check=False)
        if rc: return State('unknown',detail=f'Le moteur ne confirme pas son état (code {rc}). Ouvrez État du moteur.')
        return parse_status(out)
    def prepare(self):
        if not self.available(): raise VPNError('Installez le client CLI officiel Windscribe.')
        prepare_config()
        run(['windscribe-cli','preferences','reload'])
        if not config_ok():raise VPNError('Le moteur a modifié les préférences : auto-connexion désactivée non confirmée.')
        return self.status()
    def locations(self): return run(['windscribe-cli','locations'],timeout=20)[0]
    def connect(self, target):
        if target not in FREE and target!='best': raise VPNError('Destination non proposée par ce profil gratuit.')
        if not config_ok(): raise VPNError('Le mode session doit être préparé.')
        state=self.status()
        if state.login.lower()!='logged in': raise VPNError('Connectez votre compte gratuit Windscribe en premier.')
        if state.mode!='off': raise VPNError('Déconnectez le tunnel existant et vérifiez le firewall avant de changer de pays.')
        if external_tunnels(): raise VPNError('Un autre tunnel réseau est actif. Déconnectez-le d’abord (NordVPN, WireGuard…).')
        run(['windscribe-cli','connect',target,'wireguard'],timeout=80)
        return self.status()
    def disconnect(self):
        run(['windscribe-cli','disconnect'],timeout=35)
        return self.status()


def nm_profiles():
    if not shutil.which('nmcli'): return []
    raw,rc=run(['nmcli','-t','--escape','no','-f','UUID,TYPE,NAME','connection','show'],check=False)
    if rc: return []
    result=[]
    for line in raw.splitlines():
        parts=line.split(':',2)
        if len(parts)==3 and parts[1]=='wireguard' and re.fullmatch(r'[0-9a-fA-F-]{36}',parts[0]):
            result.append((parts[0],parts[2][:100]))
    return result


def nm_active():
    raw,rc=run(['nmcli','-t','--escape','no','-f','UUID,TYPE,DEVICE','connection','show','--active'],check=False)
    if rc: raise VPNError('NetworkManager ne confirme pas son état.')
    return [tuple(line.split(':',2)) for line in raw.splitlines() if line.count(':')>=2]


def route_device(family,addr):
    out,_=run(['ip',family,'-j','route','get',addr],check=False)
    try: return json.loads(out)[0].get('dev','')
    except (ValueError,IndexError,TypeError): return ''


class NMProfiles:
    """Existing NetworkManager WireGuard profiles only. Never imports or changes credentials.
    Existing profiles must have autoconnect disabled and full v4/v6 routes; route checks
    are sample checks (not a leak audit); no kill-switch is promised for these profiles.
    """
    def status(self, uuid):
        active=next((row for row in nm_active() if row[0]==uuid and row[1]=='wireguard'),None)
        if not active:return State('off',detail='Profil WireGuard inactif.')
        dev=active[2]
        full=all(route_device(f,a)==dev for f,a in [('-4','1.1.1.1'),('-4','208.67.222.222'),('-6','2606:4700:4700::1111'),('-6','2001:4860:4860::8888')])
        return State('caution',location=next((n for u,n in nm_profiles() if u==uuid),'Profil WireGuard'),protocol='WireGuard',detail='Routes IPv4/IPv6 échantillonnées via le tunnel · sans kill switch pigVPN.' if full else 'Tunnel actif, routage complet NON confirmé. Déconnectez si nécessaire.')
    def connect(self,uuid):
        if uuid not in dict(nm_profiles()):raise VPNError('Profil WireGuard introuvable.')
        raw,_=run(['nmcli','-g','connection.autoconnect','connection','show','uuid',uuid])
        if raw.strip().lower() not in ('no','false'):raise VPNError('Désactivez la connexion automatique de ce profil dans les paramètres réseau.')
        if external_tunnels() or any(x[1] in ('vpn','wireguard') for x in nm_active()):raise VPNError('Un autre VPN est actif. Déconnectez-le d’abord.')
        try:
            run(['nmcli','--wait','45','connection','up','uuid',uuid],timeout=55)
            result=self.status(uuid)
            if not result.detail.startswith('Routes IPv4/IPv6'):
                self.disconnect(uuid)
                raise VPNError('Routage double pile non confirmé : profil arrêté. Vérifiez la configuration officielle.')
            return result
        except VPNError:
            # Clean up only the profile explicitly selected by the user, if active.
            if any(row[0]==uuid for row in nm_active()):self.disconnect(uuid)
            raise
    def disconnect(self,uuid):
        if any(row[0]==uuid for row in nm_active()):run(['nmcli','--wait','20','connection','down','uuid',uuid],timeout=25)
        return self.status(uuid)
