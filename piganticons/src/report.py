"""Rapport A4 exclusivement fictif, produit sur demande, sans dépendance supplémentaire."""
from datetime import datetime
import cairo
from pathlib import Path
import diagnostics as db

W,H=595.28,841.89
M=36
INK="#17334b";MUTED="#506573";GOLD="#b2884b";LINE="#dcd8ce"
COLORS={"Critique":("#a52c3b","#fce9eb"),"Majeur":("#885012","#fff1d7"),"Modéré":("#1c7356","#e3f3eb")}
GCOLORS={"red":COLORS["Critique"],"amber":COLORS["Majeur"],"green":COLORS["Modéré"]}
def rgb(c,hex):
    c.set_source_rgb(*(int(hex[i:i+2],16)/255 for i in (1,3,5)))
def rect(c,x,y,w,h,fill):
    rgb(c,fill);c.rectangle(x,y,w,h);c.fill()
def put(c,s,x,y,width,size=10,bold=False,color=INK,draw=True):
    c.select_font_face("DejaVu Sans",cairo.FONT_SLANT_NORMAL,cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL)
    c.set_font_size(size)
    ascent,descent,height,_,_=c.font_extents()
    step=max(height,size*1.25)
    lines=[]
    def measure(t):return c.text_extents(t).x_advance
    for paragraph in str(s).split("\n"):
        line=""
        for word in paragraph.split():
            candidate=(line+" "+word).strip()
            if line and measure(candidate)>width:
                lines.append(line);line=""
            if measure(word)>width:
                part=""
                for ch in word:
                    if part and measure(part+ch)>width:lines.append(part);part=""
                    part+=ch
                line=part
            else:line=(line+" "+word).strip()
        lines.append(line)
    if draw:
        rgb(c,color)
        for i,line in enumerate(lines):
            c.move_to(x,y+ascent+i*step);c.show_text(line)
    return step*len(lines)


def write_pdf(path,results,scope,scan_date=None,cancelled=False):
    grade=db.grade(results)
    surface=cairo.PDFSurface(str(path),W,H)
    c=cairo.Context(surface);pages=0
    date=(scan_date or datetime.now()).strftime("%d/%m/%Y à %H:%M")
    logo=cairo.ImageSurface.create_from_png(str(Path(__file__).parent/"piganticons.png"))
    def start():
        nonlocal pages
        pages+=1
        rect(c,0,0,W,H,"#ffffff");rect(c,M,30,W-2*M,3,GOLD)
        c.save();c.translate(M+1,43);factor=49/max(logo.get_width(),logo.get_height());c.scale(factor,factor);c.set_source_surface(logo,0,0);c.paint();c.restore()
        put(c,"pigAnticons",M+58,44,W-2*M-58,22,True)
        put(c,"Laboratoire présipautaire • ULTRA INFINITY",M+58,72,W-2*M-58,10,color=MUTED)
        put(c,"BILAN DE SIMULATION HUMORISTIQUE",M,105,W-2*M,13,True)
        y=124
        y+=put(c,"Périmètre fictif : "+scope,M,y,W-2*M,10,True)+3
        y+=put(c,("Analyse interrompue" if cancelled else "Analyse terminée")+" • "+date,M,y,W-2*M,9,color=MUTED)+9
        if pages==1:
            fg,bg=GCOLORS[grade]
            headline={"green":"Ça passe (bilan initial fictif)","amber":"À corriger (bilan initial fictif)","red":"Alerte au groin (bilan initial fictif)"}[grade]
            rect(c,M,y,W-2*M,55,bg)
            put(c,headline,M+10,y+8,W-2*M-20,13,True,fg)
            put(c,f"{len(results)} anomalie(s) • {sum(x['repeat'] for x in results)} récidive(s) • {sum(x['fixed'] for x in results)} neutralisée(s)",M+10,y+29,W-2*M-20,9,True,fg)
            y+=65
        return y
    def end():
        rect(c,M,H-45,W-2*M,1,LINE)
        put(c,"Présipauté de Caussens • Aucun diagnostic réel, aucune protection informatique.",M,H-37,W-2*M-35,8,color=MUTED)
        put(c,str(pages),W-M-30,H-37,30,8,True,MUTED)
        c.show_page()
    def entry(item,y,draw):
        width=W-2*M-18;x=M+9;start_y=y
        fg,bg=COLORS[item["level"]]
        header=(item["verdict"].upper()+" · "+item["level"].upper()+(" · RÉCIDIVE" if item["repeat"] else ""))
        header_h=put(c,header,x,y+5,width,9,True,fg,False)+10
        if draw:rect(c,M,y,W-2*M,header_h,bg)
        put(c,header,x,y+5,width,9,True,fg,draw);y+=header_h+5
        for txt,size,bold,color in [
            (item["title"],12,True,INK),
            (item["place"],9,False,MUTED),
            (item["why"],10,False,INK),
            (item["comment"],10,True,INK),
            ("Solution imaginaire : "+item["solution"],10,False,INK),
            ("État : "+("neutralisé fictivement" if item["fixed"] else "à traiter fictivement")+" · "+item["code"],9,False,MUTED),
        ]:
            y+=put(c,txt,x,y,width,size,bold,color,draw)+3
        return y+9-start_y
    try:
        y=start()
        for item in results:
            size=entry(item,y,False)
            if y+size>H-58:
                end();y=start()
            y+=entry(item,y,True)
        end()
    finally:surface.finish()
