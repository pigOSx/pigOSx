#!/usr/bin/env python3
"""pigInstall Couenne - reconstruction de la suite pour Mint Cinnamon, sans réinstallation de Mint."""
import argparse, ast, datetime, hashlib, json, os, platform, re, shlex, shutil, stat, subprocess, sys, tempfile, zipfile
from pathlib import Path
VERSION='0.2.7-reconstruction'
H=Path.home().resolve(); D=H/'.local/share'; C=H/'.config'; BIN=H/'.local/bin'; STATE=H/'.local/state/pigosx/piginstall'
FLEET_FINGERPRINT=None
# Bootstrap officiel de tools/enroll-fleet.sh, intégré pour le parcours monofichier.
ENROLL_FLEET='#!/usr/bin/env bash\n# Enrollment uses the public fingerprint obtained independently from the signing administrator.\nset -euo pipefail\nif (( EUID == 0 )); then echo \'Exécute ce script avec ton compte habituel.\' >&2; exit 1; fi\nfingerprint="${1:-}"\nfingerprint="${fingerprint^^}"\nif [[ ! "$fingerprint" =~ ^[A-F0-9]{40}$ ]]; then echo \'Empreinte publique complète (40 caractères) nécessaire.\' >&2; exit 1; fi\n[[ "$(dpkg --print-architecture)" == amd64 ]] || { echo \'Architecture non prise en charge\'; exit 1; }\nfor cmd in curl gpg gpgv; do command -v "$cmd" >/dev/null || { echo "Commande manquante : $cmd"; exit 1; }; done\ntmp="$(mktemp -d)"\ntrap \'rm -rf "$tmp"\' EXIT\nbase=\'https://raw.githubusercontent.com/pigOSx/pigOSx/apt-fleet\'\ncurl --proto \'=https\' --tlsv1.2 -fsSL --retry 3 "$base/pigosx-archive-keyring.gpg" -o "$tmp/key.gpg"\ncurl --proto \'=https\' --tlsv1.2 -fsSL --retry 3 "$base/dists/stable/InRelease" -o "$tmp/InRelease"\nexport GNUPGHOME="$tmp/gnupg"\ninstall -d -m 700 "$GNUPGHOME"\nactual="$(gpg --batch --with-colons --show-keys "$tmp/key.gpg" | awk -F: \'$1=="pub"{n++; need=1} $1=="fpr" && need{print $10;need=0} END{if(n!=1)exit 1}\')"\n[[ "$actual" == "$fingerprint" ]] || { echo \'Empreinte différente : installation refusée.\' >&2; exit 1; }\ngpgv --keyring "$tmp/key.gpg" "$tmp/InRelease"\ngrep -Fxq \'Origin: pigOSx\' "$tmp/InRelease"\ngrep -Fxq \'Suite: stable\' "$tmp/InRelease"\ngrep -Fxq \'Codename: stable\' "$tmp/InRelease"\ncat > "$tmp/pigosx.sources" <<SRC\nTypes: deb\nURIs: $base\nSuites: stable\nComponents: main\nArchitectures: amd64\nSigned-By: /usr/share/keyrings/pigosx-fleet.gpg\nSRC\ncat > "$tmp/pigosx-fleet.pref" <<\'PREF\'\nPackage: pig*\nPin: release o=pigOSx,n=stable\nPin-Priority: 700\n\nPackage: *\nPin: release o=pigOSx,n=stable\nPin-Priority: -1\nPREF\n# Refuse to overwrite any preexisting administrator configuration.\nfor pair in "$tmp/key.gpg:/usr/share/keyrings/pigosx-fleet.gpg" "$tmp/pigosx.sources:/etc/apt/sources.list.d/pigosx.sources" "$tmp/pigosx-fleet.pref:/etc/apt/preferences.d/pigosx-fleet"; do\n  src="${pair%%:*}"; dst="${pair#*:}"\n  if [[ -e "$dst" ]] && ! cmp -s "$src" "$dst"; then echo "Configuration existante différente : $dst. Arrêt." >&2; exit 1; fi\ndone\nsudo install -m 644 "$tmp/key.gpg" /usr/share/keyrings/pigosx-fleet.gpg\nsudo install -m 644 "$tmp/pigosx-fleet.pref" /etc/apt/preferences.d/pigosx-fleet\nsudo install -m 644 "$tmp/pigosx.sources" /etc/apt/sources.list.d/pigosx.sources\nsudo apt-get -o APT::Update::Error-Mode=any update\nsudo apt-get --no-remove --no-install-recommends -y install pigosx-suite\nsudo systemctl enable --now pigosx-suite-sync.timer\nsystemctl is-active pigosx-suite-sync.timer\nsystemctl list-timers pigosx-suite-sync.timer --no-pager\n'
PY='/usr/bin/python3'; SCRIPT=Path(sys.argv[0]).resolve(); R=None; SAVE=None; STATUS={}; STAGES={}

def sha(b):return hashlib.sha256(b).hexdigest()
def say(s):print(s,flush=True)
def call(args,**kw):return subprocess.run([str(x) for x in args],check=True,**kw)
def output(args):
 try:return subprocess.check_output([str(x) for x in args],text=True,stderr=subprocess.DEVNULL,timeout=30).strip()
 except (OSError,subprocess.SubprocessError):return ''
def target(p):
 p=Path(p)
 if not p.is_absolute() or not p.resolve().is_relative_to(H) or p==H or any(q.is_symlink() for q in [p,*[a for a in p.parents if a!=H and a.is_relative_to(H)]]):raise RuntimeError('Chemin non sûr : '+str(p))
 return p
def put(p,b,mode=0o644):
 p=target(p);b=b.encode() if isinstance(b,str) else b
 if p.exists() and not p.is_file():raise RuntimeError('Fichier attendu : '+str(p))
 if p.is_file() and p.read_bytes()==b:return
 if SAVE is not None and p.exists():
  old=SAVE/'fichiers'/p.relative_to(H)
  if not old.exists():old.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,old)
 p.parent.mkdir(parents=True,exist_ok=True)
 fd,tmp=tempfile.mkstemp(dir=p.parent,prefix='.piginstall-')
 try:
  with os.fdopen(fd,'wb') as f:f.write(b);f.flush();os.fsync(f.fileno())
  os.chmod(tmp,mode);os.replace(tmp,p)
 finally:Path(tmp).unlink(missing_ok=True)
def q(s):return '"'+str(s).replace('\\','\\\\').replace('"','\\"').replace('$','\\$').replace('`','\\`').replace('%','%%')+'"'
def launch(name,cmd,icon='applications-system',category='Utility',wm=None,extra=''):
 key=name.lower();p=BIN/key
 put(p,'#!/bin/sh\nexec '+shlex.join([str(x) for x in cmd])+' "$@"\n',0o755)
 put(D/'applications'/f'{key}.desktop',f'[Desktop Entry]\nType=Application\nName={name}\nExec={q(p)}\nIcon={icon}\nCategories={category};\nTerminal=false\nStartupNotify=true\nStartupWMClass={wm or key}\n'+extra)
 return p

def verify(z):
 if z.testzip():raise RuntimeError('Archive ZIP corrompue.')
 manifest=json.loads(z.read('manifest.json')); names=z.namelist()
 if len(names)!=len(set(names)) or set(names)!=(set(manifest)|{'manifest.json','__main__.py'}):raise RuntimeError('Inventaire non conforme.')
 for n,d in manifest.items():
  p=Path(n)
  if p.is_absolute() or '..' in p.parts or not n.startswith('payload/') or sha(z.read(n))!=d:raise RuntimeError('Ressource invalide : '+n)
 return manifest

def runfile(name,*args):call([PY,R/name,*args])
def astage(name,func):STAGES[name]=func

def apt_install(pkgs):
 if not pkgs:return
 args=['apt-get','--no-remove','--no-install-recommends'];sim=subprocess.run([*args,'--simulate','install',*map(str,pkgs)],capture_output=True,text=True,env={**os.environ,'LC_ALL':'C'})
 if sim.returncode or re.search(r'^Remv ',sim.stdout,re.M):raise RuntimeError('Simulation APT refusée : '+(sim.stderr or sim.stdout)[-1200:])
 call(['sudo',*args,'install','-y',*pkgs])
def installed(pkg):return output(['dpkg-query','-W','-f=${Status}',pkg])=='install ok installed'
def dependencies():
 required=['python3-gi','gir1.2-gtk-3.0','python3-gi-cairo','python3-cairo','gir1.2-webkit2-4.1','python3-venv','python3-pil','python3-reportlab','fonts-dejavu-core','poppler-utils','hunspell-fr','desktop-file-utils','curl','ca-certificates','gir1.2-secret-1','python3-keyring','python3-requests','python3-bs4','python3-lxml','python3-icalendar','python3-dateutil','p7zip-full','gsettings-desktop-schemas','inxi','xdg-utils','gnome-screenshot']
 missing=[x for x in required if not installed(x)]; available=[]
 for x in missing:
  if output(['apt-cache','show',x]):available.append(x)
  else:say('Dépendance absente du catalogue APT : '+x)
 # Some optional libraries may be renamed between releases; install individually after a failed simulation.
 try:apt_install(available)
 except Exception as e:
  say(str(e))
  for x in available:
   try:apt_install([x])
   except Exception as err:say('Non installée : '+x+' — '+str(err))
 call([PY,'-c','import gi; gi.require_version("Gtk","3.0"); from gi.repository import Gtk'])

def online_accounts():
 pkg='gnome-online-accounts-gtk'
 if not installed(pkg):apt_install([pkg])
 if not installed(pkg) or not shutil.which(pkg):
  raise RuntimeError('Gestionnaire de comptes en ligne indisponible : '+pkg)
 say('Comptes en ligne disponibles. Dans pigCalendar, ajouter Google puis autoriser Calendrier ; aucune connexion automatique.')

# Dépendances natives de pigMail 0.6.6, installées depuis les dépôts Mint.
MAIL_REQUIRED=(
 'python3-gi','gir1.2-gtk-3.0','python3-gi-cairo','python3-cairo',
 'gir1.2-webkit2-4.1','python3-pil','poppler-utils','gir1.2-poppler-0.18',
 'evolution-data-server','gir1.2-edataserver-1.2','gir1.2-edataserverui-1.2',
 'gnome-keyring','libsecret-tools','gir1.2-secret-1','ca-certificates',
 'xdg-utils','xdg-user-dirs','desktop-file-utils',
)
MAIL_TOOLS=('secret-tool','pdfinfo','pdftoppm','xdg-mime','xdg-user-dir','update-desktop-database')
MAIL_OPTIONALS=(
 ('Correcteur français local','python3-grammalecte','from grammalecte.grammar_checker import GrammarChecker'),
 ('Vérification cryptographique DKIM','python3-dkim','import dkim'),
)
MAIL_RUNTIME_CHECK="""import gi, ssl, cairo
from PIL import Image
for name,version in [('Gtk','3.0'),('WebKit2','4.1'),('EDataServer','1.2'),('EDataServerUI','1.2'),('Poppler','0.18'),('GdkPixbuf','2.0'),('PangoCairo','1.0'),('Secret','1')]:
    gi.require_version(name,version)
from gi.repository import Gtk, WebKit2, EDataServer, EDataServerUI, Poppler, GdkPixbuf, PangoCairo, Secret
ssl.create_default_context()
print('Bibliothèques pigMail : OK')
"""
MAIL_DEPS_READY=False

def mail_optional(label,pkg,check):
 # Aucun nouveau dépôt, aucune suppression de paquet, aucun appairage automatique.
 try:
  if not installed(pkg):
   if not output(['apt-cache','show',pkg]):
    say(f'Option pigMail — {label} : {pkg} indisponible dans les dépôts actifs.');return False
   apt_install([pkg])
  if not installed(pkg) or not check():
   raise RuntimeError('composant indisponible après installation')
  say(f'Option pigMail — {label} : OK');return True
 except Exception as e:
  say(f'Option pigMail — {label} : à compléter ({e}).');return False

def mail_dependencies():
 global MAIL_DEPS_READY
 if MAIL_DEPS_READY:return
 missing=[p for p in MAIL_REQUIRED if not installed(p)]
 if missing:apt_install(missing)
 remaining=[p for p in MAIL_REQUIRED if not installed(p)]
 if remaining:raise RuntimeError('Dépendances pigMail manquantes : '+', '.join(remaining))
 absent=[t for t in MAIL_TOOLS if not shutil.which(t)]
 if absent:raise RuntimeError('Outils pigMail manquants : '+', '.join(absent))
 # Vérification réelle des imports dans le Python système, sans ouvrir de compte.
 call([PY,'-c',MAIL_RUNTIME_CHECK])
 for label,pkg,code in MAIL_OPTIONALS:
  mail_optional(label,pkg,lambda code=code: subprocess.run([PY,'-c',code],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=30).returncode==0)
 if not any(shutil.which(x) for x in ('resolvectl','dig','host')):
  mail_optional('Détection DNS des fournisseurs','bind9-dnsutils',lambda:bool(shutil.which('dig')))
 if not any(shutil.which(x) for x in ('paplay','pw-play','aplay')):
  # Ne pas changer le serveur audio : installer un outil client compatible.
  if not mail_optional('Sons de messagerie (PipeWire)','pipewire-bin',lambda:bool(shutil.which('pw-play'))):
   mail_optional('Sons de messagerie (PulseAudio)','pulseaudio-utils',lambda:bool(shutil.which('paplay')))
 if not shutil.which('kdeconnect-cli'):
  mail_optional('Partage vers le téléphone','kdeconnect',lambda:bool(shutil.which('kdeconnect-cli')))
 # Le scanner ClamAV est explicitement facultatif dans pigMail (Shield autonome).
 # Ne pas activer un démon ou un nouveau scanner sans choix de l’utilisateur.
 MAIL_DEPS_READY=True
 say('pigMail : authentification OAuth, trousseau, rendu HTML, images et PDF prêts. Les comptes restent à autoriser par leur propriétaire.')

def clamav_protection():
 # Protection réelle à la demande, séparée du jeu satirique pigAnticons.
 packages=('clamav','clamav-freshclam')
 missing=[p for p in packages if not installed(p)]
 if missing:apt_install(missing)
 if any(not installed(p) for p in packages) or not shutil.which('clamscan') or not shutil.which('freshclam'):
  raise RuntimeError('ClamAV ou le programme de mise à jour est indisponible.')
 unit='clamav-freshclam.service'
 if output(['systemctl','is-enabled',unit])!='enabled' or output(['systemctl','is-active',unit])!='active':
  call(['sudo','systemctl','enable','--now',unit])
 if output(['systemctl','is-active',unit])!='active':
  raise RuntimeError('ClamAV installé, mais mise à jour des signatures non active.')
 say('ClamAV installé ; actualisation automatique des signatures. Attendre la première base avant toute analyse.')
 say('Analyse à la demande, pas de protection continue. Aucun fichier supprimé automatiquement. pigMail peut utiliser ClamAV via ses préférences.')

def dpkg(p):
 name=output(['dpkg-deb','-f',p,'Package']);v=output(['dpkg-deb','-f',p,'Version']);arch=output(['dpkg-deb','-f',p,'Architecture'])
 if not name.startswith('pig') or arch!='all' or not v:raise RuntimeError('Identité DEB invalide')
 cur=output(['dpkg-query','-W','-f=${Version}',name]) if installed(name) else ''
 if cur and subprocess.run(['dpkg','--compare-versions',cur,'ge',v]).returncode==0:say(f'{name} {cur} conservé.');return
 apt_install([p]);
 if not installed(name):raise RuntimeError('Paquet non installé : '+name)

def install_anticons(p):
 dpkg(p)
 call(['/usr/bin/piganticons','--migrate'])

def source_theme(component,dark=False):
 root=Path('/usr/share/themes'); first=['Mint-Y-Dark','Mint-Y','Mint-X'] if dark else ['Mint-Y','Mint-X','Mint-Y-Dark']
 for p in [*(root/n/component for n in first),*sorted(root.glob('*/'+component))]:
  if p.is_dir() and (p/('cinnamon.css' if component=='cinnamon' else 'gtk.css')).is_file():return p
 raise RuntimeError('Thème Mint de référence absent : '+component)

def gset(schema,key,v):
 if key not in output(['gsettings','list-keys',schema]).splitlines():return False
 call(['gsettings','set',schema,key,v]);return True

def style():
 # Rebuilt base from native Mint theme + archived pigOSx palettes. No monitor, scale, panel or applet layout settings are copied.
 base=H/'.themes';base.mkdir(exist_ok=True)
 for theme in ['Glass','Pearl','Midnight','Noel','Reveillon']:
  dst=target(base/('pigOSx-'+theme)); dark=theme in ('Midnight','Reveillon')
  if not dst.exists():
   with tempfile.TemporaryDirectory(dir=base,prefix='.pigtheme-') as tmp:
    stage=Path(tmp)/'theme';stage.mkdir()
    for comp,file,overlay in [('cinnamon','cinnamon.css','cinnamon.css'),('gtk-3.0','gtk.css','gtk3.css')]:
     src=source_theme(comp,dark); shutil.copytree(src,stage/comp,symlinks=False)
     css=stage/comp/file;css.write_bytes(css.read_bytes()+b'\n/* pigOSx Signature */\n'+(R/'style/themes'/theme/overlay).read_bytes())
    (stage/'index.theme').write_text('[Desktop Entry]\nType=X-GNOME-Metatheme\nName=pigOSx-'+theme+'\n')
    stage.rename(dst)
  put(C/'pigOSx/gtk4'/('Signature.css' if theme=='Glass' else theme+'.css'),(R/'style/themes'/theme/'gtk4.css').read_bytes())
  if not (dst/'cinnamon/cinnamon.css').is_file():raise RuntimeError('Thème préexistant incomplet : '+str(dst))
 bank=H/'.icons/pigOSx-Integral-11/scalable/applications'; prev=output(['gsettings','get','org.cinnamon.desktop.interface','icon-theme']).strip("'") or 'hicolor'
 if not re.fullmatch(r'[\w .+@-]{1,120}',prev) or prev.startswith('pigOSx-'):prev='Mint-Y'
 index='[Icon Theme]\nName=pigOSx-Integral-11\nInherits='+prev+',hicolor\nDirectories=scalable/applications\n\n[scalable/applications]\nSize=64\nMinSize=16\nMaxSize=512\nType=Scalable\nContext=Applications\n'
 put(bank.parent.parent/'index.theme',index)
 for f in (R/'style/signature').glob('*.svg'):put(bank/f.name,f.read_bytes())
 pig=bank/'pigosx.svg'
 if pig.is_file():put(bank/'pigstyle.svg',pig.read_bytes())
 for src in (R/'style/wallpapers').glob('*.jpg'):put(D/'pigOSx/wallpapers/pigStyle34'/src.name,src.read_bytes())
 for src in (R/'style/seasonal').glob('*.jpg'):put(D/'pigOSx/wallpapers'/src.name,src.read_bytes())
 for n in ('pigfiles.py','pigwallpapers.py'):put(D/'pigOSx'/n,(R/'style'/n).read_bytes())
 put(BIN/'pigstyle',(R/'style/pigstyle').read_bytes(),0o755)
 put(D/'applications/pigstyle.desktop',f'[Desktop Entry]\nType=Application\nName=pigStyle\nExec={q(BIN/"pigstyle")}\nIcon={pig}\nCategories=Settings;\nTerminal=false\n')
 # Restore icon overlays from actual saved update bundle, preserve fallback to the current Mint icons.
 for variant,folder in [('clair','pigOSx-Files-Clair'),('sombre','pigOSx-Files-Sombre')]:
  source=R/'style/icons'/variant;dst=D/'icons'/folder
  for x in source.rglob('*'):
   if x.is_file():put(dst/x.relative_to(source),x.read_bytes())
  if not (dst/'index.theme').exists():put(dst/'index.theme','[Icon Theme]\nName='+folder+'\nInherits=pigOSx-Integral-11,hicolor\nDirectories=scalable/places,scalable/devices,scalable/mimetypes,48x48/apps,256x256/apps\n')
 # No global DPI, geometry, monitor XML, panel placement or screen scaling change.
 gset('org.cinnamon.desktop.interface','gtk-theme','pigOSx-Glass');gset('org.cinnamon.theme','name','pigOSx-Glass');gset('org.cinnamon.desktop.interface','icon-theme','pigOSx-Integral-11')
 gset('org.gnome.desktop.interface','color-scheme','default')
 if pig.is_file():
  for directory in [C/'cinnamon/spices/menu@cinnamon.org',H/'.cinnamon/configs/menu@cinnamon.org']:
   for f in directory.glob('*.json'):
    if f.is_symlink():continue
    try:obj=json.loads(f.read_text());a=obj.get('menu-icon');b=obj.get('menu-custom')
    except (OSError,ValueError):continue
    if isinstance(a,dict) and 'value' in a and isinstance(b,dict) and 'value' in b:a['value']=str(pig);b['value']=True;put(f,json.dumps(obj,ensure_ascii=False,indent=2))
 call([PY,BIN/'pigstyle','--fonds-sync'])
 # Run original adaptive explorer helper after the icon files are present.
 call([PY,'-c',f'import sys;sys.path.insert(0,{str(D/"pigOSx")!r});import pigfiles;print(pigfiles.sync_current("auto"))'])
 put(C/'autostart/pigStyle-Couenne.desktop',f'[Desktop Entry]\nType=Application\nName=pigStyle — apparence adaptative\nExec={q(PY)} {q(BIN/"pigstyle")} --adaptive\nTerminal=false\nOnlyShowIn=X-Cinnamon;Cinnamon;\nNoDisplay=true\n')

def app_install(folder,appdir,name,icon,cmd,category,manifest=None):
 src=R/folder; plan={}
 for f in src.iterdir():
  if f.is_file():
   if f.suffix=='.py':compile(f.read_bytes(),str(f),'exec')
   plan[appdir/f.name]=f.read_bytes()
 for p,b in plan.items():put(p,b)
 iconfile=appdir/icon
 ln=launch(name,[PY,appdir/cmd],str(iconfile),category)
 if manifest:put(manifest,json.dumps({'version':'0.6.6' if name=='pigMail' else '1.2.1','files':{str(p):({'sha':sha(b)} if name=='pigMail' else sha(b)) for p,b in plan.items()}},indent=2),0o600)
 return ln

def mail():
 mail_dependencies()
 root=D/'pigmail-native/app'; installed_file=root/'engine.py'
 if installed_file.is_file():
  match=re.search(r'^VERSION\s*=\s*[\"\']([0-9.]+)',installed_file.read_text(errors='replace'),re.M)
  if match and tuple(map(int,match[1].split('.')))>(0,6,6):raise RuntimeError('Version pigMail plus récente conservée.')
 app_install('mail',root,'pigMail','icon.png','app.py','Network',H/'.local/state/pigmail-native/installation.json')
 put(D/'icons/hicolor/512x512/apps/pigmail.png',(root/'icon.png').read_bytes())
 # Register the intended mailto association directly; keep mail accounts and cache untouched.
 f=D/'applications/pigmail.desktop';put(f,f.read_text().replace('Exec='+q(BIN/'pigmail'),'Exec='+q(BIN/'pigmail')+' %U')+'MimeType=x-scheme-handler/mailto;message/rfc822;\n');call(['xdg-mime','default','pigmail.desktop','x-scheme-handler/mailto'])

def repair():
 app_install('repair',D/'pigrepair/app','pigRepair','icon.png','app.py','System',H/'.local/state/pigrepair-install/installation.json')
 # No automatic balancing/watch on first multi-monitor boot. Launch inside pigRepair when the user requests it.

def archive():runfile('pigArchive-1.1.zip');runfile('pigArchive-1.2-Glass.zip')
def keyboard_caps():
 # Correct uniquement la configuration Shift Lock qui détourne les clics Firefox.
 schema='org.cinnamon.desktop.input-sources';key='xkb-options'
 raw=output(['gsettings','get',schema,key])
 if not raw:
  say('Options clavier Cinnamon indisponibles ; aucun changement.');return
 try:stored=ast.literal_eval(raw.removeprefix('@as ').strip())
 except (ValueError,SyntaxError):raise RuntimeError('Options clavier non reconnues ; aucun changement.')
 if not isinstance(stored,list) or any(not isinstance(x,str) for x in stored):
  raise RuntimeError('Options clavier non reconnues ; aucun changement.')
 x11=os.environ.get('XDG_SESSION_TYPE')=='x11' and bool(os.environ.get('DISPLAY')) and bool(shutil.which('setxkbmap'))
 live=[]
 if x11:
  query=output(['setxkbmap','-query'])
  match=re.search(r'^options:\s*(.*)$',query,re.M)
  if match:live=[x.strip() for x in match.group(1).split(',') if x.strip()]
 if 'caps:shiftlock' not in stored and 'caps:shiftlock' not in live:
  say('Verrouillage Maj normal ; aucun réglage clavier modifié.');return
 if any(x.startswith('caps:') and x!='caps:shiftlock' for x in stored+live):
  say('Options Caps Lock concurrentes ; configuration personnalisée conservée.');return
 # Conserver tous les autres réglages, y compris les options actives héritées.
 new=list(dict.fromkeys('caps:capslock' if x=='caps:shiftlock' else x for x in stored+live))
 call(['gsettings','set',schema,key,repr(new)])
 if x11 and 'caps:shiftlock' in live:
  effective=['caps:capslock' if x=='caps:shiftlock' else x for x in live]
  args=['setxkbmap','-option','']
  for option in effective:args.extend(['-option',option])
  call(args)
 say('Verrouillage Maj normal restauré. Disposition, modèle et autres options conservés.')

def firefox():
 if not shutil.which('firefox'):raise RuntimeError('Firefox natif à installer ou démarrer une première fois.')
 # Ensure dictionary policy even when Firefox is open; profile styling will safely refuse a running browser if required.
 call(['sudo',PY,R/'firefox/install_dictionary.py']);runfile('pigFirefox-3.4.py')

def word():
 with zipfile.ZipFile(R/'pigWord-0.1.1-Signature.zip') as z:
  dest=R/'word-build';dest.mkdir(exist_ok=True)
  for info in z.infolist():
   p=Path(info.filename)
   if p.is_absolute() or '..' in p.parts or stat.S_ISLNK(info.external_attr>>16):raise RuntimeError('Archive pigWord non sûre.')
  z.extractall(dest)
  call(['bash',dest/'pigWord-0.1.1/INSTALLER.sh'])
 if not os.access(D/'pigword/current/pigword',os.X_OK):raise RuntimeError('Compilation pigWord non terminée.')

def hubcentral():
 exe=shutil.which('pighub-central') or '/usr/bin/pighub-central';call([exe,'--integrate'])

def fleet_sync():
 source=Path("/etc/apt/sources.list.d/pigosx.sources")
 key=Path("/usr/share/keyrings/pigosx-fleet.gpg")
 if not source.is_file() or not key.is_file():
  fingerprint=FLEET_FINGERPRINT or input("Empreinte publique pigOSx vérifiée auprès de l’administrateur (40 caractères, Entrée pour différer) : ").strip()
  if not re.fullmatch(r"[A-Fa-f0-9]{40}",fingerprint):raise RuntimeError("Inscription différée : empreinte officielle vérifiée requise.")
  call(["bash","-s","--",fingerprint],input=ENROLL_FLEET,text=True)
  return
 call(["sudo","apt-get","-o","APT::Update::Error-Mode=any","update"])
 apt_install(["pigosx-suite"])
 call(["sudo","systemctl","enable","--now","pigosx-suite-sync.timer"])
 call(["systemctl","is-active","pigosx-suite-sync.timer"])

def weather_desktop():
 exe=Path("/usr/bin/pigmeteo")
 if not exe.is_file():raise RuntimeError("pigMétéo sera intégré après inscription au dépôt signé.")
 call([exe,"--desktop-shortcut"])
 say("pigMétéo : intégration du bureau initialisée.")

def sync_hub_icons():
 # Le paquet installé fournit la correction versionnée ; ne pas réappliquer le script 1.0 archivé.
 script=Path("/usr/lib/pighub-central/dynamic_icons.py")
 if not script.is_file():raise RuntimeError("pigHub Central 0.1.9 ou supérieur requis.")
 call([PY,script])
 call(["systemctl","--user","daemon-reload"])
 call(["systemctl","--user","restart","pighub-icon.timer"])
 call(["systemctl","--user","start","pighub-icon.service"])
 say("Synchronisation des icônes activée pour cette session.")

def spotify():runfile('pigSpotify01.py')
def misc():
 dest=D/'pigOSx/couenne-tools.py';put(dest,(R/'utility.py').read_bytes())
 for n in ['pigBackup','pigCenter','pigDiagnostic','pigInfo','pigUpdate']:
  # Preserve original implementation if it was already installed by the user.
  if (BIN/n.lower()).exists():continue
  launch(n,[PY,dest,n],'applications-system','System')

def prepare(z,manifest,stage):
 for n in manifest:
  p=stage/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(z.read(n))
 return stage/'payload'

def backup():
 global SAVE
 STATE.mkdir(mode=0o700,parents=True,exist_ok=True);SAVE=Path(tempfile.mkdtemp(prefix='avant-',dir=STATE));SAVE.chmod(0o700)
 for n,cmd in {'cinnamon.dconf':['dconf','dump','/org/cinnamon/'],'paquets.txt':['dpkg-query','-W'],'ecrans.txt':['xrandr','--query']}.items():
  try:(SAVE/n).write_text(subprocess.check_output(cmd,text=True,timeout=30))
  except (OSError,subprocess.SubprocessError):
   if n=='cinnamon.dconf':raise RuntimeError('Sauvegarde Cinnamon impossible ; arrêt.')
 for p in [C/'monitors.xml',C/'mimeapps.list',C/'cinnamon-mimeapps.list']:
  if p.is_file() and not p.is_symlink():shutil.copy2(p,SAVE/p.name)
 say('Trace avant installation : '+str(SAVE))

def stages():
 astage('Dépendances',dependencies);astage('Comptes en ligne',online_accounts);astage('pigStyle',style);astage('pigHub',lambda:runfile('pigHub-1.4.4.zip'));astage('Dépendances pigMail',mail_dependencies);astage('pigMail',mail);astage('Antivirus réel ClamAV',clamav_protection);astage('pigRepair',repair)
 for p in sorted((R/'deb').glob('*.deb')):
  name=p.name.split('_')[0]
  if name=='piganticons':astage('pigAnticons',lambda p=p:install_anticons(p))
  else:astage(name,lambda p=p:dpkg(p))
 for n,f in [('pigChronos','pigChronos-2.0-Pro.zip'),('pigOffice','pigOffice-1.0.zip'),('pigCoucou','pigCoucou-1.2.zip'),('pigCadeaux','pigCadeaux-2.3.1.zip'),('pigPDF','pigPDF-1.2-Luxe.zip'),('pigEasyInstall','pigEasyInstall-1.2.zip'),('pigMusic','pigMusic01.py')]:astage(n,lambda f=f:runfile(f))
 astage('pigArchive',archive);astage('Outils système reconstruits',misc);astage('Catalogue',lambda:runfile('pigCatalogue-1.1.zip'));astage('pigHub Central',hubcentral);astage('Logo pigHub',lambda:runfile('pigHub-Logo-1.0.py'));astage('Vivaldi secondaire',lambda:runfile('pigVivaldi-secondaire.py'));astage('Verrouillage Maj',keyboard_caps);astage('pigFirefox',firefox);astage('pigAlexa',lambda:runfile('pigAlexa-0.4.0.py'));astage('pigWord',word);astage('pigSpotify',spotify);astage('pigCast',lambda:runfile('pigCast02-Pilote.py'))
 astage('Synchronisation GitHub signée',fleet_sync)
 astage('Icônes pigHub',sync_hub_icons)
 astage('pigMétéo au bureau',weather_desktop)

def main():
 global R,FLEET_FINGERPRINT
 parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--verify',action='store_true');parser.add_argument('--plan',action='store_true');parser.add_argument('--only',help='Relancer une étape précise (nom affiché)');parser.add_argument('--empreinte-fleet',help='Empreinte publique du dépôt signé, vérifiée indépendamment');args=parser.parse_args()
 FLEET_FINGERPRINT=args.empreinte_fleet
 with zipfile.ZipFile(SCRIPT) as z:
  manifest=verify(z);say(f'pigInstall {VERSION} — {len(manifest)} fichiers vérifiés.')
  if args.verify:return 0
  with tempfile.TemporaryDirectory(prefix='piginstall-') as tmp:
   R=prepare(z,manifest,Path(tmp));stages()
   say('Étapes disponibles : '+', '.join(STAGES))
   if args.plan:return 0
   if os.geteuid()==0 or platform.machine()!='x86_64' or 'ID=linuxmint' not in Path('/etc/os-release').read_text() or 'cinnamon' not in os.environ.get('XDG_CURRENT_DESKTOP','').lower() or not (os.environ.get('DISPLAY') or os.environ.get('WAYLAND_DISPLAY')):raise RuntimeError('Lancer sans sudo dans Linux Mint Cinnamon x86_64 installé et dans la session graphique.')
   if args.only and args.only not in STAGES:raise RuntimeError('Étape inconnue.')
   say('Aucune réinstallation de Mint, aucun changement de résolution, DPI ou disposition des écrans. Les comptes restent locaux. Internet et sudo nécessaires pour APT et certains logiciels. Faire un instantané Timeshift AVANT de poursuivre.')
   if shutil.disk_usage(H).free<5*1024**3:raise RuntimeError('Espace libre insuffisant (5 Gio minimum hors pigWord).')
   if input('Après sauvegarde, tape INSTALLER : ').strip()!='INSTALLER':return 1
   backup()
   for name,fn in STAGES.items():
    if args.only and name!=args.only:continue
    if not args.only and name in ('pigSpotify','pigCast'):
     STATUS[name]='À compléter (pilote / logiciel externe requis)';continue
    if not args.only and name=='pigWord' and input('Compiler pigWord maintenant ? (Internet, 20 Go libres, durée importante) [o/N] ').strip().lower() not in ('o','oui'):STATUS[name]='À compléter (compilation à la demande)';continue
    say('\n=== '+name+' ===')
    try:fn();STATUS[name]='OK'
    except (Exception,KeyboardInterrupt) as e:
     STATUS[name]='ÉCHEC / À vérifier : '+str(e);say(STATUS[name])
     if isinstance(e,KeyboardInterrupt):break
    finally:(SAVE/'bilan.json').write_text(json.dumps(STATUS,ensure_ascii=False,indent=2))
   say('\n=== BILAN ===')
   for n,s in STATUS.items():say(n+' : '+s)
   say('Journal : '+str(SAVE/'bilan.json'));say('Déconnecte puis reconnecte la session pour l’apparence. Ne relance que les étapes non terminées avec --only NOM. Les réglages des deux écrans sont préservés.')
   return 0 if all(v=='OK' for v in STATUS.values()) else 2
if __name__=='__main__':
 try:sys.exit(main())
 except (Exception,KeyboardInterrupt) as e:say('Arrêt : '+str(e));sys.exit(1)

