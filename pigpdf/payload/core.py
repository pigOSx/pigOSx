"""Local document services. PdfCraft remains the official editor."""
import os,subprocess,shutil,re,json,tempfile,unicodedata,stat
from pathlib import Path
BASE=Path(__file__).parent
PAL=json.loads((BASE/'palettes.json').read_text())
def theme_key(name,gtk=''):
    name=''.join(c for c in unicodedata.normalize('NFKD',name.casefold()) if not unicodedata.combining(c))
    for k in ('reveillon','noel','midnight','pearl'):
        if k in name:return k
    if 'glass' not in name and 'dark' in gtk.casefold():return 'midnight'
    return 'champagne'
VERSION='1.3.0'
ENGINE_VERSION='0.23.2'
def engine():
    official=shutil.which('pdfcraft')
    if official:return official
    path=Path(os.environ.get('XDG_DATA_HOME',Path.home()/'.local/share'))/'pigPDF'/'engine'/ENGINE_VERSION/'bin/pdfcraft'
    return str(path) if path.is_file() and os.access(path,os.X_OK) else None
def command(action,paths,theme):
    exe=engine()
    if not exe:raise RuntimeError('PdfCraft est introuvable. Relancez l’installateur pigPDF.')
    pathlist=[str(Path(p).absolute()) for p in paths]
    args=[exe,'--new-window','--language','fr','--theme','dark' if theme=='midnight' else 'light']
    opts={'read':['--mode','read'],'edit':['--mode','edit'],'sign':['--mode','sign'],'convert':['--mode','convert'],'organize':['--organize','on'],'combine':['--combine'],'images':['--create-images'],'open':[]}
    return args+opts[action]+pathlist
def metadata(path):
    if not shutil.which('pdfinfo'):return {},'Aperçu local : utilitaire pdfinfo absent.'
    try:
        p=subprocess.run(['pdfinfo',str(path)],capture_output=True,timeout=12,env=dict(os.environ,LC_ALL='C'),text=True,errors='replace')
        if p.returncode:return {},'Informations indisponibles (PDF protégé ou illisible).'
        data=dict(line.split(':',1) for line in p.stdout.splitlines() if ':' in line)
        return {k:v.strip() for k,v in data.items()},''
    except (OSError,subprocess.SubprocessError):return {},'Informations indisponibles.'
def preview(path,page):
    if not shutil.which('pdftoppm'):return None,'Aperçu indisponible : installez poppler-utils.'
    try:
        with tempfile.TemporaryDirectory(prefix='pigpdf-preview-') as td:
            out=Path(td)/'page'
            p=subprocess.run(['pdftoppm','-f',str(page),'-l',str(page),'-scale-to','1800','-singlefile','-png',str(path),str(out)],capture_output=True,timeout=18)
            f=out.with_suffix('.png')
            if p.returncode or not f.is_file():return None,'Aperçu indisponible. Ouvrez le PDF dans l’éditeur.'
            return f.read_bytes(),''
    except (OSError,subprocess.SubprocessError):return None,'Aperçu indisponible. Ouvrez le PDF dans l’éditeur.'
def run_tool(args,timeout=60):
    try:
        p=subprocess.run(args,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE,timeout=timeout)
    except FileNotFoundError:raise RuntimeError('Utilitaire absent : '+args[0]+'. Installez poppler-utils.')
    except subprocess.TimeoutExpired:raise RuntimeError('Opération trop longue, interrompue sans remplacer le fichier de destination.')
    if p.returncode:raise RuntimeError('Traitement impossible : '+p.stderr.decode(errors='replace')[-700:])
def get_text(path):
    with tempfile.TemporaryDirectory(prefix='pigpdf-text-') as td:
        target=Path(td)/'text.txt'
        run_tool(['pdftotext','-layout','-enc','UTF-8',str(path),str(target)])
        if target.stat().st_size>32*1024*1024:raise RuntimeError('Texte trop volumineux pour la recherche locale.')
        return target.read_text(errors='replace')
def search_text(path,query):
    query=query.strip()
    if not query:return []
    q=query.casefold();results=[]
    for page,text in enumerate(get_text(path).split('\f'),1):
        for line in text.splitlines():
            if q in line.casefold():
                results.append((page,line.strip()[:230]))
                if len(results)>=500:return results
    return results
def publish(source,dest,render):
    source=Path(source).resolve();dest=Path(dest).absolute()
    if dest.exists() and dest.resolve()==source:raise RuntimeError('Le document original ne peut pas être remplacé.')
    if dest.is_symlink():raise RuntimeError('Choisissez un fichier de destination normal (pas un lien).')
    # Generate within destination filesystem and atomically replace only after success.
    with tempfile.TemporaryDirectory(prefix='.pigpdf-',dir=dest.parent) as td:
        temp=Path(td)/('result'+dest.suffix)
        render(temp)
        if not temp.is_file() or temp.stat().st_size==0:raise RuntimeError('Aucun fichier produit.')
        os.replace(temp,dest)
def export_image(src,page,dest):
    def render(target):
        stem=target.with_suffix('')
        run_tool(['pdftoppm','-f',str(page),'-l',str(page),'-singlefile','-r','150','-png',str(src),str(stem)])
        if stem.with_suffix('.png')!=target:stem.with_suffix('.png').rename(target)
    publish(src,dest,render)
def export_text(src,dest):
    publish(src,dest,lambda target:run_tool(['pdftotext','-layout','-enc','UTF-8',str(src),str(target)]))
def extract_range(src,first,last,dest):
    if not 1<=first<=last or last-first>=200:raise RuntimeError('Sélectionnez entre 1 et 200 pages.')
    def render(target):
        pattern=str(target.parent/'page-%d.pdf')
        run_tool(['pdfseparate','-f',str(first),'-l',str(last),str(src),pattern],90)
        parts=[str(target.parent/('page-%d.pdf'%i)) for i in range(first,last+1)]
        if len(parts)==1:shutil.copy2(parts[0],target)
        else:run_tool(['pdfunite',*parts,str(target)],90)
    publish(src,dest,render)
def css(key):
    p=PAL[key]
    return f'''
.pigpdf {{background-color:{p['bg']};background-image:linear-gradient(145deg,{p['bg']},{p['bg2']});color:{p['ink']};}}
.pigpdf label {{color:{p['ink']};}}
.pigpdf .quiet {{color:{p['muted']};font-size:13px;}}
.pigpdf .hero {{background-image:linear-gradient(115deg,{p['hero']},{p['hero2']});border:1px solid {p['line']};border-radius:24px;padding:12px 20px;}}
.pigpdf .brand {{font-size:38px;font-weight:800;}}
.pigpdf .heading {{font-size:17px;font-weight:700;}}
.pigpdf .panel {{background-image:linear-gradient(145deg,{p['card']},{p['card2']});border:1px solid {p['line']};border-radius:18px;padding:14px;}}
.pigpdf .selector {{background-color:{p['card']};border-radius:11px;padding:5px;}}
.pigpdf entry {{background-color:{p['card']};background-image:none;color:{p['ink']};border:1px solid {p['line']};border-radius:9px;padding:5px;}}
.pigpdf .preview {{background-color:alpha({p['well']},.85);border:1px solid {p['line']};border-radius:18px;padding:10px;}}
.pigpdf button {{background-image:none;background-color:{p['card']};border:1px solid {p['line']};border-radius:11px;padding:8px 11px;color:{p['ink']};text-shadow:none;box-shadow:none;}}
.pigpdf button label {{color:{p['ink']};}}
.pigpdf button:hover {{border-color:{p['glow']};box-shadow:0 0 7px alpha({p['glow']},.55);}}
.pigpdf button.primary {{background-image:linear-gradient(110deg,{p['btn']},{p['btn2']});color:{p['btntext']};border-color:{p['line']};}}
.pigpdf button.primary label {{color:{p['btntext']};font-weight:bold;}}
.pigpdf button.task {{padding:12px 10px;}}
.pigpdf button:disabled {{opacity:.48;}}
.pigpdf .task-title {{font-size:15px;font-weight:bold;}}
.pigpdf list, .pigpdf row, .pigpdf viewport, .pigpdf scrolledwindow {{background-color:transparent;background-image:none;}}
.pigpdf row {{border-radius:10px;padding:5px;}}
.pigpdf row:selected {{background-color:{p['well']};}}
.pigpdf .footer {{border-top:1px solid {p['line']};padding:7px 0;}}
'''
