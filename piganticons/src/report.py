"""Rapport officiel A4 du Bureau des conneries, sans analyse informatique."""
from datetime import datetime
import cairo
from pathlib import Path
import diagnostics as db

W,H=595.28,841.89
M=36
INK="#17334b";MUTED="#506573";LINE="#dcd8ce"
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


def render_pages(results,scope,scan_date=None,cancelled=False):
    """Record each A4 page once; PDF export and GTK printing use the same layout."""
    grade=db.grade(results)
    pages=[]
    c=None
    scan_date=scan_date or datetime.now()
    date=scan_date.strftime("%d/%m/%Y à %H:%M")
    reference="PAC-"+scan_date.strftime("%Y%m%d-%H%M%S-%f")
    logo_path=Path(__file__).parent/"piganticons.png"
    if not logo_path.is_file():logo_path=Path(__file__).parent.parent/"assets"/"piganticons.png"
    logo=cairo.ImageSurface.create_from_png(str(logo_path))
    def start():
        nonlocal c
        surface=cairo.RecordingSurface(cairo.CONTENT_COLOR_ALPHA,(0,0,W,H))
        pages.append(surface)
        c=cairo.Context(surface)
        rect(c,0,0,W,H,"#ffffff")
        rect(c,M,30,(W-2*M)/2,3,"#244d83")
        rect(c,W/2,30,(W-2*M)/2,3,"#ae3544")
        c.save();c.translate(M+1,43);factor=49/max(logo.get_width(),logo.get_height());c.scale(factor,factor);c.set_source_surface(logo,0,0);c.paint();c.restore()
        put(c,"PRÉSIPAUTÉ DE CAUSSENS",M+58,44,W-2*M-58,19,True)
        put(c,"Bureau des conneries • pigAnticons Ultra Infinity",M+58,71,W-2*M-58,10,color=MUTED)
        put(c,"RAPPORT OFFICIEL DE DÉTECTION",M,105,W-2*M,15,True)
        y=128
        y+=put(c,"Référence : "+reference,M,y,W-2*M,9,color=MUTED)+3
        y+=put(c,"Périmètre du dossier : "+scope,M,y,W-2*M,10,True)+3
        y+=put(c,("Analyse interrompue" if cancelled else "Analyse terminée")+" • "+date,M,y,W-2*M,9,color=MUTED)+9
        if len(pages)==1:
            fg,bg=GCOLORS[grade]
            headline=("Bilan partiel • analyse interrompue" if cancelled else
                      "Tous les dossiers classés" if results and all(x["fixed"] for x in results) else
                      {"green":"Ça passe (bilan initial)","amber":"À corriger (bilan initial)","red":"Alerte au groin (bilan initial)"}[grade])
            if cancelled:fg,bg=GCOLORS["amber"]
            elif results and all(x["fixed"] for x in results):fg,bg=GCOLORS["green"]
            rect(c,M,y,W-2*M,55,bg)
            put(c,headline,M+10,y+8,W-2*M-20,13,True,fg)
            put(c,f"{len(results)} anomalie(s) • {sum(x['repeat'] for x in results)} récidive(s) • {sum(x['fixed'] for x in results)} neutralisée(s)",M+10,y+29,W-2*M-20,9,True,fg)
            y+=65
        return y
    def end():
        rect(c,M,H-45,W-2*M,1,LINE)
        put(c,"Émis par le Bureau des conneries • Sécurité informatique : pigProtect.",M,H-37,W-2*M-60,8,color=MUTED)
        put(c,"Page "+str(len(pages)),W-M-48,H-37,48,8,True,MUTED)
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
            ("Solution prescrite : "+item["solution"],10,False,INK),
            ("État : "+("classé" if item["fixed"] else "à traiter")+" · "+item["code"],9,False,MUTED),
            *([(item["result"],9,False,MUTED)] if item["fixed"] else []),
        ]:
            y+=put(c,txt,x,y,width,size,bold,color,draw)+3
        return y+9-start_y
    y=start()
    y+=put(c,"Ce bilan concerne les dossiers du Bureau ; aucun contrôle des appareils n’est effectué.",M,y,W-2*M,9,color=MUTED)+10
    if not results:
        y+=put(c,"Aucun dossier enregistré avant l’interruption." if cancelled else "Aucun dossier enregistré.",M,y,W-2*M,11,True)
    for item in results:
        size=entry(item,y,False)
        if y+size>H-58:
            end();y=start()
        y+=entry(item,y,True)
    end()
    return pages


def write_pdf(path,results,scope,scan_date=None,cancelled=False):
    pages=render_pages(results,scope,scan_date,cancelled)
    surface=cairo.PDFSurface(str(path),W,H)
    try:
        surface.set_metadata(cairo.PDF_METADATA_TITLE,"Rapport officiel - pigAnticons")
        surface.set_metadata(cairo.PDF_METADATA_AUTHOR,"Présipauté de Caussens - Bureau des conneries")
        c=cairo.Context(surface)
        for page in pages:
            c.set_source_surface(page,0,0);c.paint();c.show_page()
    finally:surface.finish()
