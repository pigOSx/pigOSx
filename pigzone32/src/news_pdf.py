"""Generate printable, locally retained official news documents."""
from datetime import datetime
from pathlib import Path
import tempfile
import uuid
import os
from xml.sax.saxutils import escape

import core
from stories import SECTORS

def directory():
    p=core.user_data()/"actualites"
    p.mkdir(parents=True,exist_ok=True)
    return p

def export(*,story=None,choice=None,event=None,names=(),destination=None):
    if (story is None)==(event is None):raise ValueError("Un seul dossier ou fait est nécessaire.")
    if story is not None:
        core.validate_story(story)
        if choice is not None:core.need(type(choice) is int and 0<=choice<3,"Décision invalide")
        title=story["title"];date=story["date"];reference=story["id"].upper()
        category=SECTORS[story["sector"]]
        body=story["report"]
        metadata=f"Lieu : {story['location']}  ·  Témoin : {story['witness']}  ·  Alerte : {story['level']}"
    else:
        title=event["title"];date=event["date"] or "Non renseignée";reference=event["id"].upper()
        category="Archives officielles";body=event["summary"]
        metadata="Habitants : "+", ".join(names) if names else ""
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, KeepTogether
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.colors import HexColor
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.lib.utils import ImageReader
    fontdir=Path("/usr/share/fonts/truetype/dejavu")
    for name,file in (("ZoneNews","DejaVuSans.ttf"),("ZoneNewsBold","DejaVuSans-Bold.ttf"),("ZoneNewsTitle","DejaVuSerif-Bold.ttf")):
        pdfmetrics.registerFont(TTFont(name,str(fontdir/file)))
    root=Path(__file__).resolve().parent
    banner=root/"registre-banniere.webp"
    if not banner.is_file():banner=root.parent/"assets/registre-banniere.webp"
    logo=ImageReader(str(banner))
    navy=HexColor("#162D4B");ink=HexColor("#26384A");old=HexColor("#526477")
    W,H=A4
    def header(c,doc):
        bw=365;bh=bw*662/1600
        c.drawImage(logo,(W-bw)/2,H-12-bh,bw,bh,mask="auto")
        c.setFillColor(HexColor("#254E91"));c.rect(42,H-172,(W-84)/2-2,3,fill=1,stroke=0)
        c.setFillColor(HexColor("#A72F3B"));c.rect(W/2+2,H-172,(W-84)/2-2,3,fill=1,stroke=0)
        c.setFillColor(navy);c.setFont("ZoneNewsBold",10);c.drawString(42,H-190,"BULLETIN OFFICIEL DE LA PRÉSIPAUTÉ")
        c.setFillColor(old);c.setFont("ZoneNews",8);c.drawString(42,H-204,"Secrétariat de la Présidence · Centre de recherche / Zone 32")
        c.setStrokeColor(HexColor("#D6DEE5"));c.line(42,52,W-42,52)
        c.setFillColor(old);c.setFont("ZoneNews",7.5);c.drawString(42,39,"Univers narratif de la Présipauté · Document local")
        c.drawRightString(W-42,39,f"PAGE {doc.page}")
    styles={
        "title":ParagraphStyle("Title",fontName="ZoneNewsTitle",fontSize=22,leading=27,spaceAfter=12,textColor=navy),
        "body":ParagraphStyle("Body",fontName="ZoneNews",fontSize=10.6,leading=16,spaceAfter=9,textColor=ink),
        "meta":ParagraphStyle("Meta",fontName="ZoneNews",fontSize=9,leading=13,spaceAfter=9,textColor=old),
        "section":ParagraphStyle("Section",fontName="ZoneNewsBold",fontSize=12,leading=16,spaceBefore=10,spaceAfter=7,textColor=navy),
    }
    def para(s,kind="body"):
        return Paragraph(escape(str(s)).replace("\n","<br/>"),styles[kind])
    flow=[para(f"{category} · {date}","meta"),para(title,"title"),para("DOSSIER : "+reference,"meta")]
    if metadata:flow.append(para(metadata,"meta"))
    for paragraph in body.split("\n\n"):flow.append(para(paragraph))
    if story is not None:
        if choice is None:
            flow.append(para("Décisions proposées","section"))
            flow.extend(para(f"{i}. {item['label']}") for i,item in enumerate(story["choices"],1))
        else:
            flow.extend([para("Décision prise","section"),para(story["choices"][choice]["label"]),para(story["choices"][choice]["result"])])
    elif event.get("source"):
        flow.extend([para("Source du registre","section"),para(event["source"],"meta")])
    folder=Path(destination) if destination is not None else directory()
    folder.mkdir(parents=True,exist_ok=True)
    out=folder/f"Bulletin-{reference}-{uuid.uuid4().hex[:12]}.pdf"
    fd,tmp=tempfile.mkstemp(prefix=".bulletin-",suffix=".pdf",dir=folder);os.close(fd)
    try:
        doc=SimpleDocTemplate(tmp,pagesize=A4,leftMargin=42,rightMargin=42,topMargin=220,bottomMargin=65,title=title,author="Secrétariat de la Présidence")
        doc.build(flow,onFirstPage=header,onLaterPages=header)
        if not core.pdf_valid(Path(tmp).read_bytes()):raise ValueError("PDF invalide")
        os.replace(tmp,out)
        return out
    finally:
        if os.path.exists(tmp):os.unlink(tmp)
