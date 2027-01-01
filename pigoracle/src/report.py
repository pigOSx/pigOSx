"""Generate an explicit, local PDF report on request; no external service."""
from pathlib import Path
from datetime import datetime
import html, uuid, tempfile, os
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, KeepTogether
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
import oracle as o
import chinese
import insights
import membership
import biorhythm
from datetime import date
from reportlab.graphics.shapes import Drawing, Line, PolyLine, String
ASSETS=Path(__file__).resolve().parents[1]/"assets"

def create_pdf(destination,profile,chart,reading="",transits="",assets=ASSETS,games="",kind=""):
    p=Path(destination);p.parent.mkdir(parents=True,exist_ok=True)
    ref="OR-"+datetime.now().strftime("%Y%m%d")+"-"+uuid.uuid4().hex[:8].upper()
    fonts=Path("/usr/share/fonts/truetype/dejavu")
    pdfmetrics.registerFont(TTFont("OracleSans",str(fonts/"DejaVuSans.ttf")))
    pdfmetrics.registerFont(TTFont("OracleBold",str(fonts/"DejaVuSans-Bold.ttf")))
    navy=colors.HexColor("#171931");gold=colors.HexColor("#b28a37");ink=colors.HexColor("#252638")
    base=ParagraphStyle("body",fontName="OracleSans",fontSize=9.4,leading=14,textColor=ink,spaceAfter=5)
    heading=ParagraphStyle("title",fontName="OracleBold",fontSize=23,leading=29,textColor=navy,spaceAfter=7)
    sub=ParagraphStyle("section",fontName="OracleBold",fontSize=13,leading=18,textColor=navy,spaceBefore=13,spaceAfter=7)
    small=ParagraphStyle("small",fontName="OracleSans",fontSize=8,leading=11,textColor=colors.HexColor("#575972"))
    esc=lambda t:html.escape(str(t or "")).replace("\n","<br/>")
    def par(t,style=base):return Paragraph(esc(t),style)
    def table(rows,widths):
        v=Table([[par(x,small) for x in r] for r in rows],colWidths=widths,repeatRows=1,hAlign="LEFT")
        v.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,0),colors.HexColor("#e9e5f4")),("ROWBACKGROUNDS",(0,1),(-1,-1),[colors.white,colors.HexColor("#f5f4fa")]),("VALIGN",(0,0),(-1,-1),"TOP"),("BOTTOMPADDING",(0,0),(-1,-1),6),("TOPPADDING",(0,0),(-1,-1),6),("LINEBELOW",(0,0),(-1,0),.7,gold)]))
        return v
    titles={"ephemeride":"La Porte de l’infini — éphéméride","theme":"Portrait astral","horoscope":"Horoscope","voyance":"Consultation de l’Oracle","jeux":"Grille aléatoire","numerologie":"Numérologie","compatibilite":"Affinités","biorythme":"Biorythmes symboliques","chinois":"Zodiaque chinois","bilan":"Bilan personnel complet"}
    story=[par("PRÉSIPAUTÉ DE CAUSSENS   /   pigOracle · CRAACNPC",small),par(titles.get(kind,"Compte rendu officiel de consultation"),heading),par(membership.CENTRE,sub),par(membership.MOTTO,base),par("Sous le regard de Dieu et des âmes transverses — devise spirituelle de pigOracle.",small),par("Référence : "+ref+"  •  Émis le "+datetime.now().strftime("%d/%m/%Y à %H:%M"),small),Spacer(1,10)]
    items=[]
    for file,title,size in (("craacnpc.png",membership.ACRONYM+" · Caussens",94),("zone32.png","Comité Extra Terrestre de la Zone 32",60),("jlv.png","JLV — Je L’ai V !",60)):
        img=Image(str(assets/file),width=size,height=size,kind="proportional") if (assets/file).is_file() else Spacer(1,size)
        items.append([img,par(title,ParagraphStyle("seal",parent=small,alignment=TA_CENTER))])
    seals=Table([items],colWidths=[195,150,150]);seals.setStyle(TableStyle([("VALIGN",(0,0),(-1,-1),"MIDDLE"),("ALIGN",(0,0),(-1,-1),"CENTER"),("BOTTOMPADDING",(0,0),(-1,-1),9),("LINEBELOW",(0,0),(-1,0),0.7,gold)]));story.extend([seals,Spacer(1,7)])
    if profile:
        story.append(par("Identification de la consultation",sub))
        for k,title in (("name","Profil"),("first","Prénom"),("last","Nom"),("day","Naissance"),("hour","Heure locale"),("city","Lieu"),("zone","Fuseau"),("lat","Latitude"),("lon","Longitude"),("member","Adhésion"),("member_id","Numéro de membre")):
            if profile.get(k):story.append(par(title+" : "+str(profile[k])))
    if profile.get("day") and kind in ("theme","bilan",""):
        try:story.extend([par("Zodiaque chinois",sub),par(chinese.reading(insights.birth_date(profile["day"])))])
        except ValueError:pass
    if kind=="bilan" and profile.get("day"):
        try:
            born=insights.birth_date(profile["day"]);target=date.today()
            samples=biorhythm.series(born,target)
            d=Drawing(475,132);left,right,bottom,top=39,461,27,118
            for v in (-100,0,100):
                y=bottom+(v+100)*(top-bottom)/200
                d.add(Line(left,y,right,y,strokeColor=colors.HexColor("#ddd9e6"),strokeWidth=0.6))
                d.add(String(4,y-3,str(v)+" %",fontName="OracleSans",fontSize=7,fillColor=ink))
            for idx,((name,_),col) in enumerate(zip(biorhythm.CYCLES,("#007d79","#b14883","#987020"))):
                color=colors.HexColor(col);pts=[]
                for i,(_,vals) in enumerate(samples):
                    pts.extend((left+(right-left)*i/max(1,len(samples)-1),bottom+(vals[name]+100)*(top-bottom)/200))
                if len(pts)>=4:d.add(PolyLine(pts,strokeColor=color,strokeWidth=1.5))
                d.add(String(left+140*idx,7,name,fontName="OracleSans",fontSize=9,fillColor=color))
            story.extend([par("Courbes des biorythmes (symboliques)",sub),d,par("Cycles traditionnels de 23, 28 et 33 jours ; ces valeurs ne mesurent pas la santé ni les capacités réelles.",small)])
        except ValueError:pass
    if chart:
        story.append(par("I. Données astronomiques et thème natal",sub))
        story.append(par("UTC : "+chart["utc"]+(" (midi local indicatif, heure inconnue)" if chart["approx"] else "")))
        rows=[["Astre / angle","Position tropicale","Maison / mouvement"]]
        for a,x in chart["positions"].items():
            h="" if chart["asc"] is None else str(int(o.norm(x-chart["asc"])//30)+1)
            if chart["retro"].get(a):h+=" · R"
            rows.append([a,o.label(x),h])
        for a,x in (("Ascendant",chart["asc"]),("Milieu du ciel",chart["mc"]),*chart["points"].items()):
            rows.append([a,o.label(x) if x is not None else "Indéterminé",""])
        story.append(table(rows,[190,185,120]))
        story.append(par("Phase lunaire : "+chart["phase"]+" • "+o.ELEMENTS[o.sign(chart["positions"]["Soleil"])]+" • "+o.MODALITIES[o.sign(chart["positions"]["Soleil"])]))
        if chart["houses"]:
            story.append(par("Maisons égales : "+", ".join(f"{i+1} {o.label(v)}" for i,v in enumerate(chart["houses"]))))
        if chart["aspects"]:
            story.append(par("Aspects : "+ " ; ".join(f"{a} {kind.lower()} {b} ({err:.1f}°)" for err,a,kind,b in chart["aspects"])))
    if transits:
        story.append(par("II. Horoscope et transits",sub))
        for segment in transits.split("\n\n"):
            if kind=="horoscope" and "\n" in segment:
                title,body=segment.split("\n",1)
                story.append(par(title,ParagraphStyle("horoscope-section",parent=base,fontName="OracleBold",spaceBefore=6,keepWithNext=True)))
                story.append(par(body))
            else:story.append(par(segment))
    if reading:
        story.append(par("III. Lectures et interprétations",sub))
        for segment in reading.split("\n\n"):story.append(par(segment))
    if games:story.extend([par("Grille aléatoire",sub),par(games)])
    story.extend([par("Méthode et limites",sub),par("Calculs géocentriques : Astronomy Engine (licence MIT), fuseaux IANA et intersection géométrique de l’écliptique et de l’horizon. Maisons égales ; nœud lunaire osculateur estimé. La précision dépend des données de naissance. Les sceaux sont des identités institutionnelles présipautaires, et non une certification scientifique indépendante. L’Oracle propose une interprétation symbolique, pas une prédiction certaine.",small)])
    fd,tmp=tempfile.mkstemp(dir=p.parent,prefix=".oracle-",suffix=".pdf");os.close(fd)
    def footer(c,doc):
        w,h=A4;c.setStrokeColor(gold);c.line(50,42,w-50,42);c.setFont("OracleSans",7);c.setFillColor(ink)
        if (assets/"craacnpc.png").is_file():c.drawImage(str(assets/"craacnpc.png"),50,10,26,26,preserveAspectRatio=True,mask="auto")
        c.drawString(83,29,membership.ACRONYM+" · "+ref+"  •  Document généré localement");c.drawRightString(w-50,29,"Page "+str(doc.page))
    try:
        doc=SimpleDocTemplate(tmp,pagesize=A4,leftMargin=50,rightMargin=50,topMargin=42,bottomMargin=58,title="pigOracle — Compte rendu de consultation",author=membership.CENTRE)
        doc.build(story,onFirstPage=footer,onLaterPages=footer)
        os.chmod(tmp,0o600);os.replace(tmp,p)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)
    return ref


