#!/usr/bin/env python3
"""Regenerate the official fictional register directly from canonical data."""
import argparse
from collections import OrderedDict
from datetime import datetime
from pathlib import Path
import sys
from zoneinfo import ZoneInfo
from xml.sax.saxutils import escape

from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib.colors import HexColor, white
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.utils import ImageReader

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'pigzone32/src'))
import core
W,H=A4; M=39; CW=W-2*M
NAVY=HexColor('#162D4B'); INK=HexColor('#26384A'); MUTED=HexColor('#536477')
BLUE=HexColor('#254E91'); RED=HexColor('#A72F3B'); GREEN=HexColor('#2F6F48')
RULE=HexColor('#D6DEE5'); ALT=HexColor('#F4F7FA')
COLS=[158,78,CW-236]; EDGES=[M,M+COLS[0],M+COLS[0]+COLS[1]]
TOP=H-234; BOTTOM=76; GROUP_COST=34; GAP=18
FONTDIR=Path('/usr/share/fonts/truetype/dejavu')

def fields(character):
    meta={}
    for line in character['note'].splitlines():
        for key in ('Âge','Rubrique','Notice'):
            if line.startswith(key+' : '):
                meta[key]=line[len(key)+3:]
    return (character['name'],meta.get('Âge','Non renseigné'),meta.get('Notice',character['role']+' - '+character['note']),
            meta.get('Rubrique','Habitants du registre'))

def fonts():
    for name,file in [('Body','DejaVuSans.ttf'),('BodyBold','DejaVuSans-Bold.ttf'),('Display','DejaVuSerif-Bold.ttf'),('Italic','DejaVuSerif-Italic.ttf')]:
        pdfmetrics.registerFont(TTFont(name,str(FONTDIR/file)))

def cell(s,f,size,leading,col,w):
    p=Paragraph(escape(s),ParagraphStyle('cell',fontName=f,fontSize=size,leading=leading,textColor=col,splitLongWords=True))
    _,h=p.wrap(w,1000);return p,h

def measure(rec):
    a=cell(rec[0],'BodyBold',9.4,11.7,NAVY,COLS[0]-14)
    b=cell(rec[1],'Body',8.9,11.1,INK,COLS[1]-14)
    d=cell(rec[2],'Body',9.4,11.7,INK,COLS[2]-14)
    cells=[a,b,d];height=max(25,max(x[1] for x in cells)+10)
    if height>TOP-BOTTOM-GROUP_COST:raise ValueError("Notice trop longue pour une page : "+rec[0])
    return cells,height

def layout(canon):
    groups=OrderedDict()
    for ch in canon['characters']:
        n,a,r,g=fields(ch);groups.setdefault(g,[]).append((n,a,r))
    pages=[];page=[];y=TOP
    for g,records in groups.items():
        remaining=[(r,*measure(r)) for r in records];part=1
        # If a whole family fits on one page, keep its members together.
        family_height=GROUP_COST+sum(row[2] for row in remaining)
        if g.startswith("La famille ") and page and family_height<=TOP-BOTTOM and y-family_height<BOTTOM:
            pages.append(page);page=[];y=TOP
        while remaining:
            if y-GROUP_COST-remaining[0][2]<BOTTOM:
                pages.append(page);page=[];y=TOP
            available=y-GROUP_COST-BOTTOM
            chunk=[]
            while remaining and remaining[0][2]<=available:
                obj=remaining.pop(0);available-=obj[2];chunk.append(obj)
            if not chunk:raise ValueError("Impossible de paginer "+g)
            page.append((g if part==1 else g+' (suite)',chunk,len(records)))
            y-=GROUP_COST+sum(x[2] for x in chunk)+GAP
            if remaining:
                pages.append(page);page=[];y=TOP;part+=1
    if page:pages.append(page)
    return pages

def make(canon,output,date):
    core.validate_canon(canon);fonts()
    pages=layout(canon); logo=ImageReader(str(ROOT/'pigzone32/assets/registre-banniere.webp'))
    c=canvas.Canvas(str(output),pagesize=A4,pageCompression=1,invariant=1)
    c.setTitle("Registre officiel des habitants - Présipauté de Caussens")
    c.setAuthor("Secrétariat de la Présidence");c.setSubject(f"Registre général, révision {canon['revision']}, {len(canon['characters'])} habitants")
    def t(x,y,s,f='Body',size=9,col=INK):
        c.setFont(f,size);c.setFillColor(col);c.drawString(x,y,s)
    def right(x,y,s,f='Body',size=9,col=INK):
        c.setFont(f,size);c.setFillColor(col);c.drawRightString(x,y,s)
    # Couverture : identité officielle et décompte du registre.
    c.setFillColor(white);c.rect(0,0,W,H,fill=1,stroke=0)
    c.setStrokeColor(NAVY);c.setLineWidth(1.0);c.rect(26,26,W-52,H-52,fill=0,stroke=1)
    c.setStrokeColor(RULE);c.setLineWidth(.65);c.rect(33,33,W-66,H-66,fill=0,stroke=1)
    bw=500;bh=bw*662/1600
    c.drawImage(logo,(W-bw)/2,H-74-bh,width=bw,height=bh,mask='auto')
    c.setFillColor(BLUE);c.rect(76,H-302,(W-152)/2-3,4,fill=1,stroke=0)
    c.setFillColor(RED);c.rect(W/2+3,H-302,(W-152)/2-3,4,fill=1,stroke=0)
    def center(y,s,f,size,col):
        c.setFont(f,size);c.setFillColor(col);c.drawCentredString(W/2,y,s)
    center(H-347,"REGISTRE OFFICIEL",'Display',29,NAVY)
    center(H-382,"DES HABITANTS",'Display',26,NAVY)
    center(H-420,"Secrétariat de la Présidence",'Body',13,MUTED)
    c.setFillColor(ALT);c.roundRect(100,H-590,W-200,124,10,fill=1,stroke=0)
    center(H-504,str(len(canon["characters"]))+" / 700",'Display',34,NAVY)
    center(H-531,"habitants répertoriés",'BodyBold',13,GREEN)
    center(H-557,f"Les {max(0,700-len(canon['characters']))} autres n’ont rien foutu",'Body',11,INK)
    center(H-574,"qui mérite une fiche.",'Body',11,INK)
    center(137,"ÉDITION 2027",'BodyBold',14,NAVY)
    center(114,date,'Body',11,MUTED)
    center(65,"Univers narratif de la Présipauté - toute ressemblance fortuite.",'Body',8,MUTED)
    c.showPage()
    for i,parts in enumerate(pages,1):
        c.setFillColor(white);c.rect(0,0,W,H,fill=1,stroke=0)
        # Official banner supplied by Jean, preserved unaltered.
        bw=395; bh=bw*662/1600
        c.drawImage(logo,(W-bw)/2,H-4-bh,width=bw,height=bh,mask='auto')
        c.setFillColor(BLUE);c.rect(M,H-174,CW/2-2,3,fill=1,stroke=0)
        c.setFillColor(RED);c.rect(M+CW/2+2,H-174,CW/2-2,3,fill=1,stroke=0)
        t(M,H-198,"Registre officiel des habitants",'Display',19,NAVY)
        t(M,H-215,f"{len(canon['characters'])} habitants répertoriés sur 700",'BodyBold',10.2,GREEN)
        right(W-M,H-215,date,'BodyBold',8.8,MUTED)
        y=TOP
        for title,chunk,total in parts:
            t(M,y,title,'BodyBold',10.2,NAVY)
            right(W-M,y,f"{len(chunk)}/{total}" if len(chunk)!=total else f"{total} fiches",'Body',8.2,MUTED)
            y-=12;c.setFillColor(NAVY);c.rect(M,y-20,CW,20,fill=1,stroke=0)
            for x,label in zip(EDGES,['HABITANT','ÂGE','ACTIVITÉ / PARTICULARITÉ']):t(x+7,y-13,label,'BodyBold',8,white)
            y-=20
            for index,(_,cells,height) in enumerate(chunk):
                if index%2==0:c.setFillColor(ALT);c.rect(M,y-height,CW,height,fill=1,stroke=0)
                for x,(p,h) in zip(EDGES,cells):p.drawOn(c,x+7,y-5-h)
                c.setStrokeColor(RULE);c.setLineWidth(.35);c.line(M,y-height,W-M,y-height);y-=height
            y-=GAP
        c.setStrokeColor(RULE);c.setLineWidth(.65);c.line(M,59,W-M,59)
        t(M,43,f"Les {max(0,700-len(canon['characters']))} autres n’ont rien foutu qui mérite une fiche.",'Body',8.0,MUTED)
        t(M,30,"Population officielle : 700 habitants  •  Registre central",'Body',7.4,MUTED)
        right(W-M,37,f"PAGE {i+1:02d} / {len(pages)+1:02d}",'BodyBold',8.3,NAVY)
        c.showPage()
    c.save()
    return len(pages)+1

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--canon',type=Path,default=ROOT/'pigzone32/content/canon.json')
    parser.add_argument('--output',type=Path,default=ROOT/'pigzone32/content/registre.pdf')
    parser.add_argument('--date',default=datetime.now(ZoneInfo('Europe/Paris')).date().strftime('%d/%m/%Y'))
    args=parser.parse_args()
    args.output.parent.mkdir(parents=True,exist_ok=True)
    data=core.validate_canon(core.read_json(args.canon))
    n=make(data,args.output,args.date)
    print(f"Révision {data['revision']}, {len(data['characters'])} habitants, {n} pages : {args.output}")
if __name__=='__main__':main()
