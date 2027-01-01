"""Local unlimited fictional forms. The SQLite catalogue and PDFs never leave the PC."""
import datetime as dt
from contextlib import closing
import json
import os
from pathlib import Path
import random
import re
import sqlite3
import tempfile
import uuid
from xml.sax.saxutils import escape

from stories import SECTORS
import core

FIELDS = (
    ("declarant", "Nom du déclarant / service", 80),
    ("lieu", "Lieu du fait présipautaire", 100),
    ("motif", "Motif de la demande", 300),
    ("observations", "Observations et circonstances atténuantes", 300),
)
TEMPLATES = {
    "bureau": (
        "Déclaration préalable de flatulence sur la voie publique",
        "Demande d’autorisation de demander une autorisation",
        "Attestation de présence d’un tampon absent",
        "Déclaration de perte du formulaire de déclaration de perte",
        "Permis de faire la queue au guichet des files d’attente",
        "Demande de prolongation de délai pour répondre au délai",
    ),
    "laboratoire": (
        "Déclaration d’un phénomène porcin scientifiquement douteux",
        "Autorisation de mesurer l’incommensurable",
        "Demande de reconnaissance d’un résultat qui refuse de se produire",
        "Attestation de réveil d’un appareil en veille scientifique",
        "Certificat d’absence de bon sens expérimental",
        "Déclaration d’un grognement causal non répertorié",
    ),
    "antenne": (
        "Déclaration d’arrivée d’un visiteur interstellaire",
        "Permis provisoire de stationnement de soucoupe",
        "Demande d’audience auprès d’une civilisation introuvable",
        "Attestation de traduction d’un silence extraterrestre",
        "Déclaration d’un colis livré depuis une planète inconnue",
    ),
    "terrain": (
        "Demande de circulation d’un escargot prioritaire",
        "Autorisation de compostage d’une réclamation présidentielle",
        "Déclaration de déplacement involontaire d’un tas de purin",
        "Permis de franchissement d’une flaque stratégique",
        "Attestation d’existence d’un rond-point rural",
    ),
    "cantine": (
        "Déclaration d’une purée politiquement suspecte",
        "Demande de supplément de dessert à titre exceptionnel",
        "Attestation de conformité d’un sandwich présidentiel",
        "Permis de dégustation d’un flan non homologué",
        "Déclaration de disparition d’un panier garni",
    ),
}
ID = re.compile(r"[0-9a-f]{32}\Z")
PAGE_SIZE=12

def directory():
    p=core.user_data()/"cerfa";p.mkdir(parents=True,exist_ok=True)
    return p

def connect():
    db=sqlite3.connect(directory()/"catalogue.sqlite3",timeout=10)
    db.row_factory=sqlite3.Row
    db.execute("""CREATE TABLE IF NOT EXISTS forms (
      id TEXT PRIMARY KEY, created TEXT NOT NULL, title TEXT NOT NULL,
      subject TEXT NOT NULL, sector TEXT NOT NULL, reference TEXT NOT NULL,
      state TEXT NOT NULL, fields TEXT NOT NULL, search TEXT NOT NULL
    )""")
    db.execute("CREATE INDEX IF NOT EXISTS created_index ON forms(created DESC)")
    return db

def reference(i,created):
    return "PZ32-"+created[:4]+"-"+i.upper()

def draft(sector=None, story=None, title=None):
    if story is not None:
        core.validate_story(story);sector=story["sector"]
    if sector not in TEMPLATES:sector=random.choice(tuple(TEMPLATES))
    if title is None:
        title=random.choice(TEMPLATES[sector])
        if story and any(word in story["title"].casefold() for word in ("péter","flatulence","le pet","des pets")):
            title=TEMPLATES["bureau"][0]
    if title not in TEMPLATES[sector] and not (title==TEMPLATES["bureau"][0] and story):
        raise ValueError("Type de formulaire inconnu")
    return {"title":title,"sector":sector,"subject":story["title"] if story else "Demande administrative indépendante","dossier":story["id"] if story else "Sans dossier lié"}

def values_checked(values):
    values=values or {}
    if set(values)-{f[0] for f in FIELDS}:raise ValueError("Champ inconnu")
    result={}
    for key,_,maximum in FIELDS:
        value=values.get(key,"")
        if not isinstance(value,str) or len(value)>maximum or "\0" in value:raise ValueError("Texte trop long ou invalide : "+key)
        if any(ord(x)<32 and x not in "\r\n\t" for x in value):raise ValueError("Caractère de contrôle interdit")
        result[key]=value
    return result

def render_pdf(path,form,values):
    from reportlab.pdfgen import canvas
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.colors import HexColor, white
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.platypus import Paragraph
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.utils import ImageReader
    fontdir=Path("/usr/share/fonts/truetype/dejavu")
    for name,file in (("CERFABody","DejaVuSans.ttf"),("CERFABold","DejaVuSans-Bold.ttf"),("CERFATitle","DejaVuSerif-Bold.ttf")):
        if name not in pdfmetrics.getRegisteredFontNames():pdfmetrics.registerFont(TTFont(name,str(fontdir/file)))
    W,H=A4;M=40;CW=W-2*M
    navy=HexColor("#162D4B");muted=HexColor("#4F6073");red=HexColor("#A72F3B");blue=HexColor("#254E91");line=HexColor("#A9B6C5")
    c=canvas.Canvas(str(path),pagesize=A4,pageCompression=1)
    c.setTitle("CERFA PZ32 - "+form["title"]);c.setAuthor("Présipauté de Caussens")
    def t(x,y,s,fn="CERFABody",sz=9,col=navy):
        c.setFont(fn,sz);c.setFillColor(col);c.drawString(x,y,s)
    def p(s,x,y,width,fn="CERFABody",sz=10,maxh=90,col=navy):
        q=Paragraph(escape(s).replace("\n","<br/>"),ParagraphStyle("p",fontName=fn,fontSize=sz,leading=sz*1.25,textColor=col,splitLongWords=True))
        _,h=q.wrap(width,1000)
        if h>maxh:raise ValueError("Texte trop long pour le formulaire")
        q.drawOn(c,x,y-h);return y-h
    asset=Path(__file__).with_name("registre-embleme.webp")
    if not asset.exists():asset=Path(__file__).resolve().parents[1]/"assets/registre-embleme.webp"
    if asset.is_file():
        size=61;x=M;y=H-101;scale=size/246
        c.saveState();clip=c.beginPath();clip.roundRect(x,y,size,size,9);c.clipPath(clip,stroke=0,fill=0)
        c.drawImage(ImageReader(str(asset)),x-77*scale,y-122*scale,width=400*scale,height=400*scale,mask="auto");c.restoreState()
    t(M+74,H-52,"PRÉSIPAUTÉ DE CAUSSENS","CERFATitle",18)
    t(M+74,H-71,"BUREAU DES FORMALITÉS ABSURDES","CERFABold",9,muted)
    t(M+74,H-87,"CERFA PZ32 • FORMULAIRE OFFICIEL DE LA PRÉSIPAUTÉ","CERFABold",9,red)
    c.setFillColor(blue);c.rect(M,H-112,CW/2-2,3,fill=1,stroke=0)
    c.setFillColor(red);c.rect(M+CW/2+2,H-112,CW/2-2,3,fill=1,stroke=0)
    t(M,H-134,form["reference"],"CERFABold",12,navy)
    c.setFont("CERFABody",9);c.setFillColor(muted);c.drawRightString(W-M,H-134,form["created"][:10])
    y=p(form["title"],M,H-150,CW,"CERFATitle",16,maxh=65)
    y=p("Dossier : "+form["subject"],M,y-8,CW,"CERFABody",9,maxh=75,col=muted)
    y-=17
    # Fit the four editable fields on one A4 page. Blank form boxes are AcroForm
    # widgets suitable for hand completion, optional digital editing, and printing.
    heights=[33,33,81,81]
    if y- sum(h+32 for h in heights)<78:heights=[30,30,67,67]
    for (key,label,maximum),h in zip(FIELDS,heights):
        t(M,y,label,"CERFABold",10);y-=12+h
        value=values[key]
        try:
            value.encode("cp1252")
            encodable=True
        except UnicodeEncodeError:encodable=False
        if encodable:
            c.acroForm.textfield(name=key,tooltip=label,x=M,y=y,width=CW,height=h,
                fontName="Helvetica",fontSize=10.4,textColor=navy,borderColor=line,
                borderWidth=1,fillColor=white,value=value,maxlen=maximum,
                fieldFlags="multiline" if key in ("motif","observations") else "",
                forceBorder=True,annotationFlags="print")
        else:
            # Preserve text entered in pigZone32 even if it is outside WinAnsi.
            c.setStrokeColor(line);c.rect(M,y,CW,h,fill=0,stroke=1)
            p(value,M+6,y+h-5,CW-12,sz=9,maxh=h-9)
        y-=20
    t(M,y,"Signature manuscrite (facultative) :","CERFABold",9,navy)
    c.setStrokeColor(line);c.line(M+202,y-2,W-M,y-2)
    if y<71:raise ValueError("Formulaire trop long")
    c.setStrokeColor(line);c.line(M,55,W-M,55)
    t(M,39,"Formulaire de la Présipauté · Ne relève pas de l’administration française.","CERFABody",8,muted)
    t(M,26,"Généré par pigZone32 • Formulaire conservé localement.","CERFABody",8,muted)
    c.showPage();c.save()

def create(d,values=None):
    if not isinstance(d,dict) or set(d)!={"title","sector","subject","dossier"}:raise ValueError("Formulaire invalide")
    if d["sector"] not in TEMPLATES or not all(core.string(d[k],400) for k in ("title","subject","dossier")):raise ValueError("Formulaire invalide")
    v=values_checked(values);i=uuid.uuid4().hex;created=dt.datetime.now().astimezone().isoformat(timespec="seconds")
    f=dict(d,id=i,created=created,reference=reference(i,created),state="Rempli" if any(v.values()) else "Vierge")
    root=directory();path=root/(i+".pdf")
    fd,tmp=tempfile.mkstemp(prefix=".cerfa-",suffix=".pdf",dir=root);os.close(fd)
    try:
        render_pdf(tmp,f,v)
        with open(tmp,"rb") as stream:
            raw=stream.read(core.MAX_PDF_BYTES+1)
        if not core.pdf_valid(raw):raise OSError("PDF généré invalide")
        with closing(connect()) as db, db:
            db.execute("INSERT INTO forms VALUES (?,?,?,?,?,?,?,?,?)",(i,created,f["title"],f["subject"],f["sector"],f["reference"],f["state"],json.dumps(v,ensure_ascii=False)," ".join((f["title"],f["subject"],f["reference"],f["state"])).casefold()))
            os.replace(tmp,path)
        return path,f
    finally:
        if os.path.exists(tmp):os.unlink(tmp)

def list_forms(query="",page=0):
    page=max(0,int(page));q=str(query).casefold().strip().replace("\\","\\\\").replace("%","\\%").replace("_","\\_")
    q="%"+q+"%"
    with closing(connect()) as db, db:
        count=db.execute("SELECT COUNT(*) FROM forms WHERE search LIKE ? ESCAPE '\\'",(q,)).fetchone()[0]
        last=max(0,(count-1)//PAGE_SIZE);page=min(page,last)
        data=db.execute("SELECT id,created,title,subject,sector,reference,state FROM forms WHERE search LIKE ? ESCAPE '\\' ORDER BY created DESC,id DESC LIMIT ? OFFSET ?",(q,PAGE_SIZE,page*PAGE_SIZE)).fetchall()
    return [dict(row) for row in data],count,page,last

def pdf_path(i):
    if not isinstance(i,str) or not ID.fullmatch(i):raise ValueError("Identifiant de formulaire invalide")
    p=directory()/(i+".pdf")
    if not p.is_file():raise OSError("Le PDF est absent du dossier local")
    return p
