"""Common local pig application inventory, without executing discovered applications."""
import configparser, os, re, shlex, shutil, unicodedata
from pathlib import Path

VERSION = "1.1"
EXTRA = {
 "pigspotify": ("pigSpotify","Loisirs","Spotify officiel, aux couleurs de pigOSx.","multimedia-player"),
 "pigspotifyweb": ("pigSpotify Web","Loisirs","Spotify dans le navigateur habituel.","multimedia-player"),
 "pigcoucou": ("pigCoucou","Loisirs","La boîte à coucou officielle.","applications-games"),
 "pigchronos": ("pigChronos","Quotidien","Les outils de gestion du temps.","preferences-system-time"),
 "pigword": ("pigWord","Quotidien","Traitement de texte de pigOSx.","x-office-document"),
 "pigmusic": ("pigMusic","Loisirs","Musique et services audio.","multimedia-player"),
 "pigoffice": ("pigOffice","Quotidien","Centre bureautique pigOSx.","applications-office"),
 "piganticons": ("pigAnticons","Loisirs","Bureau des conneries de la Présipauté. Pour la sécurité informatique : pigProtect.","applications-games"),
 "pigantivirus": ("pigAntivirus","Autres","Ancien Bureau des conneries de la Présipauté.","security-high"),
}
def canon(s):
 return re.sub(r"[^a-z0-9]","",unicodedata.normalize("NFKD",str(s).casefold()))
def family(s):
 return bool(re.fullmatch(r"pig[a-z][a-z0-9]{0,80}",s)) and not s.startswith("pigosx")
def bin_key(name):
 return name.casefold() if re.fullmatch(r"pig[a-z0-9]+",name,re.I) and family(name.casefold()) else None
def desktop_key(stem):
 # Explicit app IDs, including reverse-DNS and pigapp- conventions.
 for part in (stem,stem.rsplit(".",1)[-1]):
  if part.casefold().startswith("pigapp-"):part=part[7:]
  k=canon(part)
  if family(k):return k
 return None
def entry(path):
 try:
  if not path.is_file() or path.stat().st_size>100_000:return None
  c=configparser.ConfigParser(interpolation=None,strict=False)
  c.optionxform=str
  with path.open(encoding="utf-8-sig") as f:c.read_file(f)
  return dict(c["Desktop Entry"])
 except (OSError,ValueError,UnicodeError,configparser.Error,KeyError):return None
def tokens(s):
 try:return shlex.split(s or "")
 except ValueError:return []
def resolve_exe(value, b):
 a=tokens(value)
 if not a:return None
 cmd=a[0]
 if "/" in cmd:
  p=Path(cmd)
  return str(p) if p.is_absolute() and p.is_file() and os.access(p,os.X_OK) else None
 p=b/cmd
 return str(p) if p.is_file() and os.access(p,os.X_OK) else shutil.which(cmd)
def usable(e,b):
 if not e or e.get("Type")!="Application" or e.get("Hidden","").lower()=="true":return False
 if not resolve_exe(e.get("Exec"),b) or (e.get("TryExec") and not resolve_exe(e["TryExec"],b)):return False
 args=tokens(e.get("Exec"))
 # Spotify delegates to its current official .desktop; detect a removed target.
 if Path(args[0]).name=="gio" and len(args)>=3 and args[1]=="launch":
  return Path(args[2]).is_absolute() and Path(args[2]).is_file()
 return True
def visible(e):
 if not e or e.get("Hidden","").lower()=="true" or e.get("NoDisplay","").lower()=="true":return False
 desktops=set(os.environ.get("XDG_CURRENT_DESKTOP","").split(":"))-{""}
 only=set(e.get("OnlyShowIn","").split(";"))-{""}
 omit=set(e.get("NotShowIn","").split(";"))-{""}
 return not (only and not desktops.intersection(only) or desktops.intersection(omit))
def roots(home,data):
 dirs=[data,home/".local/share",home/".local/share/flatpak/exports/share"]
 dirs += [Path(x) for x in (os.environ.get("XDG_DATA_DIRS") or "/usr/local/share:/usr/share").split(":") if x and Path(x).is_absolute()]
 dirs += [Path("/var/lib/flatpak/exports/share"),Path("/var/lib/snapd/desktop")]
 return list(dict.fromkeys(d/"applications" for d in dirs))
def identity(e,stem):
 if e:
  for name in [e.get("Name","")]+[v for k,v in e.items() if k.startswith("Name[")]:
   if re.match(r"^pig\s*[a-z]",name,re.I):
    key=canon(name)
    if family(key):return key,name
 k=desktop_key(stem)
 if k:return k,(e or {}).get("Name") or "pig"+k[3:4].upper()+k[4:]
 a=tokens((e or {}).get("Exec"))
 k=bin_key(Path(a[0]).name) if a else None
 return (k,(e or {}).get("Name") or "pig"+k[3:4].upper()+k[4:]) if k else (None,None)
def group(e):
 cats=set((e or {}).get("Categories","").split(";"))
 if cats&{"AudioVideo","Audio","Video","Music","Game","Player"}:return "Loisirs"
 if cats&{"System","Settings"}:return "Système"
 if cats&{"Office","Network","Utility","Calendar","Email"}:return "Quotidien"
 return "Autres"
def discover(home,data,known=None):
 home,data=Path(home),Path(data); b=home/".local/bin"
 meta=dict(EXTRA);meta.update(known or {})
 found={};seen=set()
 def register(k,name):
  if k not in found:
   defaults=meta.get(k)
   found[k]={"key":k,"name":defaults[0] if defaults else name,"group":defaults[1] if defaults else "Autres","description":defaults[2] if defaults else "Application de la famille pigOSx.","fallback":defaults[3] if defaults else "application-x-executable","desktops":[],"launcher":None,"known":bool(defaults)}
  return found[k]
 for root in roots(home,data):
  try:paths=sorted(root.rglob("*.desktop"))
  except OSError:continue
  for p in paths:
   appid="-".join(p.relative_to(root).parts)
   if appid in seen:continue
   seen.add(appid)
   e=entry(p)
   k,name=identity(e,p.stem)
   if not k:continue
   # Only actual applications, invalid pig desktop entries remain diagnostic.
   if e and e.get("Type","Application")!="Application":continue
   r=register(k,name);ok=usable(e,b);show=visible(e)
   r["desktops"].append({"path":p,"id":appid,"entry":e,"usable":ok,"visible":show})
   if not r["known"] and e:
    r["group"]=group(e);r["description"]=e.get("Comment") or r["description"]
 try:launchers=sorted(b.iterdir())
 except OSError:launchers=[]
 for p in launchers:
  k=bin_key(p.name)
  if not k or not p.is_file():continue
  # The pig<name> convention excludes maintenance scripts ending in .py/.sh,
  # versioned installers, pigOSx utilities and arbitrary unrelated executables.
  if k not in meta and (re.search(r"(helper|debug|installer|uninstall|update|updater|setup|test|ctl)$",k) or re.search(r"\d+$",k)) and k not in found:continue
  r=register(k,"pig"+p.name[3:4].upper()+p.name[4:])
  if r["launcher"] is None or p.name==k:r["launcher"]=p
 # Native pigMail has one system entry; avoid presenting obsolete per-account
 # cards as separate applications if a primary pigMail entry is present.
 if "pigmail" in found:
  for k in list(found):
   if k!="pigmail" and k.startswith("pigmail") and k not in meta:
    ds=found[k]["desktops"]
    if ds and all(re.match(r"^pigmail\s*[—–-]",(d["entry"] or {}).get("Name",""),re.I) for d in ds) and not found[k]["launcher"]:del found[k]
 return found

def is_installed(row):
 return any(d["usable"] for d in row["desktops"]) or bool(row["launcher"] and os.access(row["launcher"],os.X_OK))
