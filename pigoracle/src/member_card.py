"""Print-ready member card on A4, actual card dimensions 85.6 × 54 mm."""
from pathlib import Path
from datetime import datetime
import os, tempfile, uuid
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib.colors import HexColor, white
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
import membership

ASSETS=Path(__file__).resolve().parents[1]/"assets"
NAVY=HexColor("#101b4e")
GOLD=HexColor("#d5aa45")
INK=HexColor("#202741")

def create_card(destination,profile,assets=ASSETS):
    name,member_id,since=membership.details(profile)
    p=Path(destination);p.parent.mkdir(parents=True,exist_ok=True)
    ref="OR-"+datetime.now().strftime("%Y%m%d")+"-"+uuid.uuid4().hex[:8].upper()
    fonts=Path("/usr/share/fonts/truetype/dejavu")
    pdfmetrics.registerFont(TTFont("OracleSans",str(fonts/"DejaVuSans.ttf")))
    pdfmetrics.registerFont(TTFont("OracleBold",str(fonts/"DejaVuSans-Bold.ttf")))
    logo=Path(assets)/"craacnpc.png"
    if not logo.is_file():raise ValueError("Le blason du Centre est introuvable.")
    fd,tmp=tempfile.mkstemp(dir=p.parent,prefix=".member-",suffix=".pdf");os.close(fd)
    try:
        c=canvas.Canvas(tmp,pagesize=A4);c.setTitle("pigOracle — Carte de membre CRAACNPC");c.setAuthor(membership.CENTRE)
        pw,ph=A4
        c.setFillColor(NAVY);c.setFont("OracleBold",21);c.drawCentredString(pw/2,ph-58,"Carte de membre")
        c.setFont("OracleSans",10)
        c.drawCentredString(pw/2,ph-79,"Centre de Recherche Astrologique Alien Catholique")
        c.drawCentredString(pw/2,ph-93,"Nucléaire et Porcin de Caussens")
        c.setFillColor(INK);c.setFont("OracleSans",9)
        c.drawCentredString(pw/2,ph-116,"Imprimer à 100 % / taille réelle, puis découper sur le cadre.")
        w,h=85.6*mm,54*mm;x=(pw-w)/2;y=ph-306
        c.setStrokeColor(GOLD);c.setLineWidth(1);c.setFillColor(NAVY);c.roundRect(x,y,w,h,7,fill=1,stroke=1)
        # White wordmark panel: dark original lettering is legible on light paper.
        c.setFillColor(white);c.roundRect(x+8,y+h-99,76,88,5,fill=1,stroke=0)
        c.drawImage(str(logo),x+11,y+h-94,70,78,preserveAspectRatio=True,anchor="c",mask="auto")
        left=x+92;right=x+w-9
        c.setFillColor(GOLD);c.setFont("OracleBold",9);c.drawString(left,y+h-18,"CARTE DE MEMBRE")
        c.setFont("OracleSans",7);c.setFillColor(white);c.drawString(left,y+h-31,"CRAACNPC · CAUSSENS")
        # Fit long names without exceeding the card.
        maxw=right-left;size=12
        while size>7 and pdfmetrics.stringWidth(name,"OracleBold",size)>maxw:size-=.5
        display=name
        if pdfmetrics.stringWidth(display,"OracleBold",size)>maxw:
            while len(display)>1 and pdfmetrics.stringWidth(display+"…","OracleBold",size)>maxw:display=display[:-1]
            display+="…"
        c.setFont("OracleBold",size);c.drawString(left,y+h-52,display)
        c.setFont("OracleSans",7.5);c.drawString(left,y+h-68,"Membre volontaire")
        c.setFont("OracleSans",6.9);c.drawString(left,y+h-82,member_id)
        c.drawString(left,y+h-94,"Depuis le "+since)
        c.setStrokeColor(GOLD);c.line(x+10,y+37,x+w-10,y+37)
        c.setFillColor(GOLD);c.setFont("OracleBold",7.8);c.drawCentredString(x+w/2,y+24,membership.MOTTO)
        c.setFillColor(white);c.setFont("OracleSans",5.9);c.drawCentredString(x+w/2,y+11,"Adhésion locale et gratuite · pigOracle · Présipauté de Caussens")
        c.setFillColor(INK);c.setFont("OracleSans",9)
        c.drawCentredString(pw/2,y-25,"Titulaire : "+name[:130])
        c.drawCentredString(pw/2,y-41,"Référence d’édition : "+ref)
        c.drawCentredString(pw/2,y-57,"Document d’adhésion local, sans registre central ni valeur de pièce d’identité.")
        c.showPage();c.save();os.chmod(tmp,0o600);os.replace(tmp,p)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)
    return ref
