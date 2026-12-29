"""Provider adapters. No credential capture, no root execution, no shell interpolation."""
from dataclasses import dataclass, replace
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
from urllib.parse import urlsplit
import ipaddress

VERSION = '0.2.3'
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
    server: str = ''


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
    def login(self,username,password,code=''):
        # The official CLI accepts credentials through stdin. Never put secrets in argv, logs or files.
        if not self.available() or not config_ok():raise VPNError('Préparez le moteur Windscribe avant de vous identifier.')
        if any('\n' in x or '\r' in x for x in (username,password,code)) or not username or not password:
            raise VPNError('Nom d’utilisateur et mot de passe requis.')
        try:
            p=subprocess.run(['windscribe-cli','login'],input='\n'.join((username,password,code))+'\n',
                capture_output=True,text=True,errors='replace',timeout=50,
                env=dict(os.environ,LC_ALL='C',LANG='C',LANGUAGE='en'))
        except (OSError,subprocess.TimeoutExpired):
            raise VPNError('Identification Windscribe interrompue. Réessayez.') from None
        raw=(p.stdout+'\n'+p.stderr).lower()
        state=self.status()
        if state.login.lower()=='logged in':return state
        if 'captcha' in raw:raise VPNError('Windscribe demande un CAPTCHA. Terminez l’identification via le client officiel compatible, puis revenez ici.')
        if '2fa' in raw or 'two-factor' in raw:raise VPNError('Saisissez aussi le code de double authentification (2FA).')
        if 'incorrect' in raw or 'invalid' in raw:raise VPNError('Identifiants ou code refusés par Windscribe.')
        raise VPNError('Compte Windscribe non confirmé. Vérifiez le compte et réessayez.')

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


PROFILE_STORE=Path.home()/'.config/pigvpn/profile-providers.json'
def provider_name(value):
    name=value.strip() if isinstance(value,str) else ''
    if not 1<=len(name)<=60 or any(ord(c)<32 or ord(c)==127 for c in name):
        raise VPNError('Indiquez un nom de fournisseur (60 caractères maximum).')
    return name

def load_profile_providers(path=PROFILE_STORE):
    try:
        if path.is_symlink() or path.stat().st_size>131072:raise ValueError('storage')
        raw=json.loads(path.read_text())
        if raw.get('schema')!=1:raise ValueError('schema')
        names={provider_name(n) for n in raw.get('providers',[])}
        labels={}
        for uuid,name in raw.get('profiles',{}).items():
            if re.fullmatch(r'[0-9a-fA-F-]{36}',uuid) and name in names:labels[uuid]=name
        return sorted(names,key=str.casefold),labels
    except (OSError,ValueError,TypeError,AttributeError,VPNError):return [],{}

def save_profile_provider(name,uuid=None,path=PROFILE_STORE):
    name=provider_name(name)
    if uuid is not None and not re.fullmatch(r'[0-9a-fA-F-]{36}',uuid):raise VPNError('Profil réseau non valide.')
    if path.is_symlink():raise VPNError('Stockage local lié : écriture refusée.')
    names,labels=load_profile_providers(path)
    existing=next((x for x in names if x.casefold()==name.casefold()),None)
    if existing:name=existing
    else:names.append(name)
    if uuid is not None:labels[uuid]=name
    atomic(path,json.dumps({'schema':1,'providers':sorted(names,key=str.casefold),'profiles':labels},ensure_ascii=False))
    return name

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


# Riseup: drive an owned official process, never enable its externally bound web API.
# The upstream Qt SIGTERM handler calls Quit(), which stops VPN and closes helpers.
# Source: leapcode/bitmask-vpn 0.25.8 gui/main.cpp and pkg/vpn/bitmask.go.
class Riseup:
    def __init__(self):
        self.process=None
        self.started=0
        self.unclean=False
    @staticmethod
    def available(): return shutil.which('riseup-vpn') is not None
    def status(self):
        if not self.available():return State('setup',detail='Installer RiseupVPN depuis APT.')
        if not self.process:
            if self.unclean:return State('unknown',detail='Arrêt non confirmé. Consultez RiseupVPN.')
            return State('off',detail='Sans compte · connexion automatique au serveur proposé par Riseup.')
        code=self.process.poll()
        if code is not None:
            self.process=None
            self.unclean=bool(code or external_tunnels())
            return State('unknown' if self.unclean else 'off',detail='Moteur terminé (code %s).'%code if self.unclean else 'RiseupVPN arrêté.')
        tunnels=external_tunnels()
        routes=[route_device('-4',a) for a in ('1.1.1.1','208.67.222.222')]
        if len(tunnels)==1 and all(r==tunnels[0] for r in routes):
            return State('caution',location='RiseupVPN',protocol='OpenVPN',detail='Routes IPv4 via le tunnel · confirmation DNS/IPv6 et pays non disponibles sans contrôle IP.')
        if time.monotonic()-self.started<45:
            return State('pending',detail='RiseupVPN prépare le tunnel…')
        return State('unknown',detail='Client Riseup ouvert, tunnel non confirmé. Vérifiez sa fenêtre ou déconnectez.')
    def connect(self):
        if not self.available():raise VPNError('Installez le paquet RiseupVPN de votre distribution.')
        if self.process or self.unclean or external_tunnels():raise VPNError('Tunnel ou moteur déjà actif : déconnectez-le avant de continuer.')
        # Do not take over a client not started by pigVPN.
        _,rc=run(['pgrep','-u',str(os.getuid()),'-x','riseup-vpn'],check=False)
        if rc!=1:raise VPNError('RiseupVPN est déjà ouvert ou son état est inconnu. Quittez le client existant.')
        self.started=time.monotonic()
        self.process=subprocess.Popen(['riseup-vpn','--start-vpn','on'],stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,start_new_session=True)
        return State('pending',detail='Connexion demandée à RiseupVPN, sans inscription.')
    def disconnect(self):
        if not self.process:
            return self.status()
        if self.process.poll() is None:
            self.process.terminate()  # exact owned process; Qt handles SIGTERM as graceful Quit
            try:self.process.wait(timeout=30)
            except subprocess.TimeoutExpired:return State('unknown',detail='Arrêt non confirmé : utilisez la fenêtre RiseupVPN. Aucun arrêt forcé.')
        self.process=None
        self.unclean=bool(external_tunnels())
        return State('unknown',detail='Une interface VPN reste active. Vérifiez le moteur.') if self.unclean else State('off',detail='Client Riseup arrêté, aucune interface VPN détectée.')


def parse_nord(raw):
    fields={m.group(1).strip().lower():m.group(2).strip() for m in re.finditer(r'^([^:\n]+):\s*(.*?)\s*$',raw,re.M)}
    status=fields.get('status','').lower()
    if status=='connected':
        country=fields.get('country','');code=next((k for k,(_,_,*names) in COUNTRIES.items() if country.casefold() in [n.casefold() for n in names]),'')
        return State('caution',location=country+' · '+fields.get('city',''), protocol=fields.get('current technology',fields.get('technology','NordVPN')),country=code,server=fields.get('server',fields.get('hostname',''))[:100],detail='NordVPN confirme la connexion · routage et kill switch à vérifier.')
    if status=='disconnected':return State('off',detail='NordVPN déconnecté.')
    if status in ('connecting','disconnecting','reconnecting'):return State('pending',detail='NordVPN travaille…')
    return State('unknown',detail='NordVPN ne confirme pas son état. Vérifiez identification et installation.')

def nord_command(*args,timeout=20, consent=None):
    """Only the official CLI; capture stderr as well as stdout, never log responses."""
    options={'input':consent+'\n'} if consent is not None else {'stdin':subprocess.DEVNULL}
    try:
        p=subprocess.run(['nordvpn',*args],capture_output=True,text=True,errors='replace',
                         timeout=timeout,env=dict(os.environ,LC_ALL='C',LANG='C',LANGUAGE='en'),**options)
    except (OSError,subprocess.TimeoutExpired):
        raise VPNError('Le moteur NordVPN est indisponible ou ne répond pas.') from None
    return re.sub(r'\x1b\[[0-?]*[ -/]*[@-~]','',p.stdout+'\n'+p.stderr),p.returncode

def nord_auth_status(raw,rc):
    if re.search(r'(?:your account|your subscription) has expired|subscription (?:is )?expired',raw,re.I):return 'subscription'
    if re.search(r"not logged in|not authenticated|log in first|not been logged in",raw,re.I):
        return 'logged out'
    if rc==0 and re.search(r'^Email Address\s*:',raw,re.M|re.I):
        service=re.search(r'^VPN Service\s*:\s*(.+)$',raw,re.M|re.I)
        if service and re.match(r'(inactive|expired)',service.group(1),re.I):return 'subscription'
        return 'logged in'
    return 'unknown'

def nord_login_url(raw):
    for match in re.finditer(r'https://[^\s<>"]+',raw):
        url=match.group(0).rstrip('.,;)]')
        try:
            parts=urlsplit(url)
            if (parts.scheme=='https' and parts.netloc=='api.nordvpn.com' and
                parts.path=='/v1/users/oauth/login-redirect' and parts.query and not parts.fragment):
                return url
        except ValueError:pass
    return ''

def nord_failure(raw,default):
    if nord_auth_status(raw,1)=='logged out':return 'Compte NordVPN non identifié. Cliquez sur S’identifier.'
    if re.search(r'permission denied|access denied|nordvpn group',raw,re.I):
        return 'Accès au moteur refusé. Vérifiez l’installation officielle et ouvrez une nouvelle session Linux.'
    if re.search(r'daemon|nordvpnd|service is not running',raw,re.I):
        return 'Le service NordVPN ne répond pas. Vérifiez le moteur ou redémarrez votre PC.'
    if nord_auth_status(raw,1)=='subscription':return 'Abonnement NordVPN expiré. Renouvelez-le dans votre espace officiel ou passez en mode Direct gratuit.'
    if re.search(r'subscription',raw,re.I):
        return 'Abonnement NordVPN à vérifier dans votre espace officiel.'
    return default

# The official CLI prints countries and cities in columns, with underscores in multi-word names.
def nord_location_token(value):
    if not isinstance(value,str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,80}",value):
        raise VPNError('Destination NordVPN non valide.')
    return value

def parse_nord_locations(raw):
    # Reject unexpected prose/URLs instead of treating error lines as destinations.
    result=set()
    for line in raw.splitlines():
        line=line.strip()
        if not line:continue
        if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]*(?:[ \t]+[A-Za-z][A-Za-z0-9_-]*)*",line):
            continue
        tokens=line.split()
        if any(t.lower() in ('error','warning','please','could','cannot','failed','update','available','loading','not','there','no','servers','country','cities') for t in tokens):continue
        for token in tokens:
            if len(token)<=81:result.add(token)
    return sorted(result,key=str.casefold)

def nord_server_id(value):
    value=value.strip().lower()
    value=value.removesuffix('.nordvpn.com')
    if not re.fullmatch(r'[a-z]{2}[0-9]{1,6}',value):raise VPNError('Identifiant serveur attendu, par exemple fr123 ou uk715.')
    return value

def nord_connect_args(target='best',city='',server=''):
    if server:return (nord_server_id(server),)
    if target=='best':
        if city:raise VPNError('Sélectionnez un pays avant la ville.')
        return ()
    code=('uk' if target=='GB' else target.lower()) if target in COUNTRIES else nord_location_token(target)
    return (code,nord_location_token(city)) if city else (code,)

def nord_country_label(name):
    for code,(flag,fr,*aliases) in COUNTRIES.items():
        if name==code or any(name.replace('_',' ').casefold()==a.casefold() for a in aliases):
            return flag+'  '+fr
    return name.replace('_',' ')

def nord_destination_label(target='best',city='',server=''):
    if server:return 'Serveur '+server
    if target=='best':return '⚡  Serveur recommandé'
    return nord_country_label(target)+(' · '+city.replace('_',' ') if city else '')

class Nord:
    @staticmethod
    def available():return shutil.which('nordvpn') is not None
    def account(self):
        raw,rc=nord_command('account')
        return nord_auth_status(raw,rc)
    def status(self):
        if not self.available():return State('setup',detail='Installez le client NordVPN officiel.')
        raw,rc=nord_command('status')
        if rc and nord_auth_status(raw,rc)=='logged out':
            return State('off',login='logged out',detail='Identifiez votre compte NordVPN.')
        if rc:return State('unknown',detail=nord_failure(raw,'NordVPN ne confirme pas son état.'))
        st=parse_nord(raw)
        if st.mode=='off':
            try:auth=self.account()
            except VPNError:auth='unknown'
            detail={'logged out':'Identifiez votre compte NordVPN pour préparer le voyage.',
                    'logged in':'Compte NordVPN identifié · tunnel déconnecté.',
                    'subscription':'Abonnement NordVPN à vérifier dans votre espace.',
                    'unknown':'Tunnel déconnecté · identification à vérifier.'}[auth]
            return replace(st,login=auth,detail=detail)
        if st.mode=='caution':return replace(st,login='logged in')
        return st
    def countries(self):
        raw,rc=nord_command('countries')
        if rc:raise VPNError(nord_failure(raw,'La liste des pays NordVPN est indisponible.'))
        rows=parse_nord_locations(raw)
        if not rows:raise VPNError('NordVPN n’a pas fourni de liste de pays exploitable.')
        return rows
    def cities(self,country):
        target=nord_connect_args(country)
        if not target:return []
        lookup=COUNTRIES[country][2].replace(' ','_') if country in COUNTRIES else target[0]
        raw,rc=nord_command('cities',lookup)
        if rc:
            if re.search(r'cities|city',raw,re.I):return []
            raise VPNError(nord_failure(raw,'La liste des villes NordVPN est indisponible.'))
        return parse_nord_locations(raw)
    def set_tray(self,visible):
        raw,rc=nord_command('set','tray','on' if visible else 'off')
        if rc and not re.search(r'already (?:set|enabled|disabled)',raw,re.I):
            raise VPNError('Cette version de NordVPN ne confirme pas le réglage de son icône. Le tunnel n’a pas été modifié.')
        return visible
    def set_analytics(self,allow):
        raw,rc=nord_command('set','analytics','on' if allow else 'off')
        if rc and not re.search(r'already (?:set|enabled|disabled)',raw,re.I):
            raise VPNError(nord_failure(raw,'Le choix de confidentialité NordVPN n’a pas été confirmé.'))
    def begin_login(self,allow):
        if not self.available():raise VPNError('Installez d’abord NordVPN.')
        # Explicit consent for modern versions; answer only the documented consent prompt if needed.
        self.set_analytics(allow)
        raw,rc=nord_command('login',timeout=45,consent='y' if allow else 'n')
        url=nord_login_url(raw)
        if url and rc==0:return url
        if self.account()=='logged in':return ''
        raise VPNError(nord_failure(raw,'NordVPN n’a pas fourni de lien d’identification officiel. Réessayez.'))
    def prepare(self):
        st=self.status()
        if st.mode!='off' or external_tunnels():raise VPNError('Déconnectez les autres tunnels avant de préparer NordVPN.')
        if st.login!='logged in':raise VPNError(st.detail)
        raw,rc=nord_command('set','autoconnect','off')
        if rc:raise VPNError(nord_failure(raw,'Mode session NordVPN non confirmé.'))
        settings,_=nord_command('settings')
        if not re.search(r'^Auto[- ]?connect:\s*(disabled|off)\s*$',settings,re.M|re.I):raise VPNError('Désactivation de la connexion automatique non confirmée.')
        return st
    def connect(self,target,city='',server=''):
        args=nord_connect_args(target,city,server)
        st=self.status()
        if st.mode!='off' or external_tunnels():raise VPNError('Déconnectez d’abord le tunnel existant.')
        if st.login!='logged in':raise VPNError(st.detail)
        settings,_=nord_command('settings')
        if not re.search(r'^Auto[- ]?connect:\s*(disabled|off)\s*$',settings,re.M|re.I):raise VPNError('Préparez le mode session NordVPN.')
        raw,rc=nord_command('connect',*args,timeout=80)
        if rc:raise VPNError(nord_failure(raw,'NordVPN n’a pas confirmé la connexion. Réessayez.'))
        return self.status()
    def change_server(self,target,city='',server=''):
        nord_connect_args(target,city,server)  # validate before touching an active tunnel
        st=self.status()
        if st.mode not in ('active','caution'):raise VPNError('Aucun tunnel NordVPN actif à changer.')
        if self.disconnect().mode!='off':raise VPNError('Déconnexion non confirmée. Aucun autre serveur n’a été demandé.')
        self.prepare()
        return self.connect(target,city,server)
    def disconnect(self):
        st=self.status()
        if st.mode=='off':return st
        if st.mode not in ('caution','active','pending'):
            raise VPNError('État du moteur inconnu : vérifiez son état avant de le déconnecter.')
        raw,rc=nord_command('disconnect',timeout=35)
        if rc:raise VPNError(nord_failure(raw,'NordVPN n’a pas confirmé la déconnexion.'))
        return self.status()
    def logout(self):
        st=self.status()
        if st.mode!='off':raise VPNError('Déconnectez le tunnel avant de retirer le compte.')
        raw,rc=nord_command('logout')
        if rc:raise VPNError(nord_failure(raw,'Retrait du compte non confirmé.'))
        return self.status()

# A small data catalogue, not a remote command or plugin mechanism.
# A refresh is performed on opening the provider chooser, at most weekly.
CATALOG_URL='https://raw.githubusercontent.com/pigOSx/pigOSx/main/pigvpn/src/providers.json'
CATALOG_CACHE=Path.home()/'.cache/pigvpn/providers.json'
CATALOG_METHODS={'windscribe':'wind','proton':'nm','nord':'nord','mullvad':'nm','surfshark':'nm','express':'guide','hideme':'guide'}
CATALOG_HOSTS={'windscribe.com','protonvpn.com','nordvpn.com','nordaccount.com','mullvad.net','surfshark.com','expressvpn.com','hide.me'}
def validate_catalogue(obj):
    from urllib.parse import urlsplit
    if not isinstance(obj,dict) or obj.get('schema')!=1 or not re.fullmatch(r'20[0-9]{2}-[0-9]{2}-[0-9]{2}',str(obj.get('reviewed',''))):raise ValueError('catalogue')
    rows=obj.get('providers')
    if not isinstance(rows,list) or not 1<=len(rows)<=30:raise ValueError('providers')
    seen=set()
    for row in rows:
        key=row['id']
        if key in seen or not re.fullmatch(r'[a-z0-9-]{1,24}',key):raise ValueError('id')
        seen.add(key)
        if row.get('method')!=CATALOG_METHODS.get(key,'guide'):raise ValueError('method')
        if not isinstance(row.get('tiers'),list) or not row['tiers'] or not all(t in ('free','premium') for t in row['tiers']):raise ValueError('tier')
        for k,limit in [('name',40),('note',350)]:
            if not isinstance(row.get(k),str) or not 1<=len(row[k])<=limit or any(ord(c)<32 for c in row[k]):raise ValueError(k)
        for k in ('signup','account','linux','source'):
            u=urlsplit(row[k]);h=u.hostname or ''
            if u.scheme!='https' or u.username or u.password or u.port is not None or not any(h==x or h.endswith('.'+x) for x in CATALOG_HOSTS):raise ValueError('URL')
    return obj

def get_catalogue(refresh=False):
    base=Path(__file__).with_name('providers.json')
    obj=validate_catalogue(json.loads(base.read_text()))
    try:
        cached=validate_catalogue(json.loads(CATALOG_CACHE.read_text()))
        if cached['reviewed']>=obj['reviewed']:obj=cached
        if not refresh or time.time()-CATALOG_CACHE.stat().st_mtime<7*86400:return obj
    except (OSError,ValueError,TypeError,KeyError):pass
    if not refresh:return obj
    try:
        opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with opener.open(CATALOG_URL,timeout=6) as response:
            if response.geturl()!=CATALOG_URL:raise ValueError('redirect')
            data=response.read(32769)
            if len(data)>32768:raise ValueError('too large')
        latest=validate_catalogue(json.loads(data))
        if latest['reviewed']>=obj['reviewed']:obj=latest
        atomic(CATALOG_CACHE,json.dumps(obj,ensure_ascii=False))
    except (OSError,ValueError,TypeError,KeyError):pass
    return obj


# Central pigOSx version catalogue: informational only; never execute remote data.
VERSIONS_URL='https://raw.githubusercontent.com/pigOSx/pigOSx/main/versions.json'
def version_tuple(text):
    if not isinstance(text,str) or not re.fullmatch(r'(?:0|[1-9][0-9]{0,5})(?:\.(?:0|[1-9][0-9]{0,5})){2}',text):
        raise ValueError('version')
    return tuple(int(part) for part in text.split('.'))

def find_update(obj,installed=VERSION):
    """Return the newest announced build or None. No remote URL or command accepted."""
    if not isinstance(obj,dict) or obj.get('schema_version')!=1 or not isinstance(obj.get('applications'),list):
        raise ValueError('catalogue')
    rows=[row for row in obj['applications'] if isinstance(row,dict) and row.get('id')=='pigvpn']
    if len(rows)!=1:raise ValueError('pigvpn absent or duplicated')
    builds=rows[0].get('builds',[])
    if not isinstance(builds,list):raise ValueError('builds')
    best=None
    for row in builds:
        if not isinstance(row,dict) or row.get('package')!='pigvpn' or row.get('channel') not in ('pilot','stable'):continue
        try:v=version_tuple(row.get('version'))
        except ValueError:continue
        if v>version_tuple(installed) and (best is None or v>version_tuple(best[0])):
            best=(row['version'],row['channel'])
    return best

def check_updates():
    """Only fetch the public catalogue; no account, token, IP verification or package installation."""
    try:
        opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with opener.open(VERSIONS_URL,timeout=8) as response:
            if response.geturl()!=VERSIONS_URL:raise ValueError('redirect')
            data=response.read(524289)
            if len(data)>524288:raise ValueError('size')
        return find_update(json.loads(data))
    except (OSError,ValueError,TypeError):
        raise VPNError('Catalogue pigOSx indisponible. Réessayez plus tard.') from None
