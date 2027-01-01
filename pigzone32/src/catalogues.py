"""Catalogues locaux des magasins d'État : éditions PDF autonomes et conservées."""
from datetime import datetime
from pathlib import Path
import os
import random
import re
import tempfile
import uuid
from xml.sax.saxutils import escape

import core

# Nom, slogan, couleur, assortiment (rayon, article, description, prix en centimes).
STORES = {
    "presimarche": ("Présimarché", "Tout ce dont vous avez besoin. Et le reste.", "#14694F", [
        ("Boucherie", "Côtes de porc Tranchecouenne", "Sélection du boucher René, emballage patriotique.", 895),
        ("Épicerie", "Pâté de campagne réglementaire", "Le pâté qui connaît les limites de la commune.", 425),
        ("Fruits et légumes", "Carottes administratives", "Botte classée par ordre de taille et non par compétence.", 249),
        ("Frais", "Belle des Prés — Mouche aux morceaux", "Le yaourt vedette de la collection des réclames.", 189),
        ("Boulangerie", "Baguette de fonction", "La baguette officielle des pauses de onze heures.", 135),
        ("Apéritif", "Chips de la réunion interminable", "Grand sachet adapté aux séances qui débordent.", 319),
        ("Maison", "Sac de courses républicain", "Double poignée et emplacement réservé au ticket.", 399),
        ("Bricolage", "Kit de réparation du caddie", "Pour remettre une roue dans le droit chemin.", 799),
        ("Mode", "Tablier du citoyen modèle", "Une poche pour les recettes, une pour les CERFA.", 1290),
        ("Épicerie", "Confiture de pruneaux présidentiels", "Pot de 320 g, très solennel sur une tartine.", 499),
        ("Services", "Drive en charrette", "Bon de réservation d’un créneau de retrait.", 150),
        ("Services", "Livraison par hirondelle", "Bon de livraison symbolique, sans garantie de migration.", 299),
    ]),
    "pigloo": ("Pigloo", "Chez nous, même le porc a la chair de poule.", "#246A9A", [
        ("Boucherie porcine", "Rôti du grand frisson", "Le classique du rayon de Gérard Coustel.", 990),
        ("Poissonnerie", "Cabillaud du lac imaginaire", "Deux portions du grand catalogue océanique.", 849),
        ("Légumes", "Petits pois du grand conseil", "Des petits pois rangés en ordre de marche.", 279),
        ("Légumes", "Haricots verts interministériels", "Mélange de haricots au très sérieux emballage.", 319),
        ("Plats cuisinés", "Gratin de la séance extraordinaire", "Une portion pour deux citoyens raisonnables.", 659),
        ("Plats cuisinés", "Tourte de Monique", "Spécialité du rayon traiteur présidentiel.", 795),
        ("Apéritifs", "Mini-feuilletés d’urgence", "À sortir pour les visites imprévues du gouvernement.", 529),
        ("Apéritifs", "Petits fours protocolaires", "Assortiment pour les grandes occasions.", 649),
        ("Desserts", "Bûche du congélateur éternel", "Dessert glacé de la collection des fêtes.", 1190),
        ("Desserts", "Sorbet à la pomme solennelle", "Le dessert de la commission des desserts.", 469),
        ("Zone 32", "Glaçon tiède de Mireille", "Objet publicitaire collector. Le mystère reste entier.", 199),
        ("Zone 32", "Coffret du grand froid", "Boîte isotherme décorée aux couleurs de la Zone 32.", 1490),
    ]),
    "pigazar": ("Pigazar", "L’utile, l’inutile et ce qu’on n’a pas encore compris.", "#8E4B29", [
        ("Arts ménagers", "Égouttoir à vaisselle sèche", "Pour disposer des assiettes déjà impeccables.", 1090),
        ("Rangement", "Boîte à boîtes", "Contient les boîtes qui ne contiennent rien.", 799),
        ("Bricolage", "Assortiment de vis orphelines", "Les vis dont les écrous sont partis en congé.", 450),
        ("Bricolage", "Niveau à bulle philosophique", "Aide à vérifier si les choses vont de travers.", 1290),
        ("Décoration", "Coussin de réunion", "Pour les longues attentes devant le bureau du chef.", 1490),
        ("Décoration", "Lampe du placard oublié", "Éclairage pour mettre en valeur les objets inutiles.", 2290),
        ("Électroménager", "Grille-pain ponctuel", "Une horloge et deux fentes, pour les matins chargés.", 2990),
        ("Maison", "Tapis de porte réversible", "Bienvenue d’un côté, revenez plus tard de l’autre.", 990),
        ("Papeterie", "Cahier des idées sans suite", "96 pages pour les projets qui vont rester des projets.", 390),
        ("Maison", "Horloge de salle d’attente", "Toujours aussi lente à l’oreille.", 1690),
        ("Accessoires", "Télécommande universelle de décoration", "Objet collector sans appareil attitré.", 599),
        ("Services", "Bon de diagnostic d’objet", "Le SAV essaiera de deviner à quoi il sert.", 499),
    ]),
    "presibazar": ("La PrésiBazar", "4 500 m² de services et de raisons de se perdre.", "#714C97", [
        ("Jardin", "Brouette du ministère des Travaux", "Pour transporter les dossiers presque aussi bien que la terre.", 4990),
        ("Jardin", "Pelle de cérémonie", "Version jardin, manche en bois et écusson.", 1290),
        ("Jardin", "Pot de fleurs non ministériel", "Les plantes y poussent sans décret.", 699),
        ("Mode", "Pantalon porte-CERFA", "Poche spéciale pour les documents A5 pliés.", 2790),
        ("Mode", "Gilet du citoyen pressé", "Nombreuses poches pour ne plus rien retrouver.", 2290),
        ("Confection", "Ourlet réglementaire", "Bon pour une retouche classique.", 850),
        ("Réparations", "Double de clé ordinaire", "Bon pour duplication sur présentation de la clé.", 690),
        ("Réparations", "Diagnostic télécommande", "Éric cherchera d’abord où se trouvent les piles.", 390),
        ("Papeterie", "Classeur du contribuable", "Six intercalaires et une grande patience.", 890),
        ("Guichet", "Photocopie de la photocopie", "Une page A4, sans cérémonial.", 25),
        ("Maison", "Porte-manteau des grands soirs", "Les uniformes les plus solennels y trouvent leur place.", 2590),
        ("Services", "Plan du magasin", "Indispensable pour ressortir des 4 500 m².", 50),
    ]),
    "pigoujou": ("PIGOUJOU", "Les jouets qui occupent aussi les parents.", "#A33959", [
        ("Jeux de société", "Le grand jeu de l’oie administrative", "Avancez, puis revenez chercher le justificatif manquant.", 2490),
        ("Jeux de société", "Le Conseil des ministres", "Jeu de négociation : aucune décision n’est automatique.", 2990),
        ("Jeux éducatifs", "Mon premier guichet", "Apprends à prendre un ticket et à patienter.", 1590),
        ("Jeux éducatifs", "Le petit archiviste", "Classe les fiches par couleur, puis par humeur.", 1290),
        ("Puzzles", "Plan de la Zone 32", "250 pièces : aucun renseignement classifié.", 1290),
        ("Puzzles", "Portrait du cochon présidentiel", "Un puzzle officiel de 500 pièces.", 1590),
        ("Peluches", "Bernard le cochon", "Compagnon moelleux au caractère de fonctionnaire.", 1990),
        ("Peluches", "Martien du centre de recherche", "Le vert est sa couleur, pas son parti politique.", 1690),
        ("Figurines", "Firmin et son pupitre", "Figurine de collection avec petit microphone.", 1490),
        ("Construction", "La mairie de demain", "Jeu de briques pour architectes en herbe.", 2290),
        ("Plein air", "Quilles des grandes occasions", "Six quilles aux couleurs présipautaires.", 1890),
        ("Cadeaux", "Coffret de coloriage des emblèmes", "Crayons et dessins originaux de Caussens.", 890),
    ]),
}

NAME = re.compile(r"Catalogue-([a-z]+)-(\d{8}-\d{6})-([a-f0-9]{12})\.pdf\Z")

def directory(destination=None):
    target=Path(destination) if destination is not None else core.user_data()/"catalogues"
    target.mkdir(parents=True,exist_ok=True)
    return target

def list_catalogues(store=None,page=0,page_size=12,destination=None):
    if store is not None and store not in STORES:raise ValueError("Enseigne inconnue.")
    if page_size<1:raise ValueError("Taille de page invalide.")
    rows=[]
    for p in directory(destination).iterdir():
        m=NAME.fullmatch(p.name)
        if not m or m[1] not in STORES or (store and store!=m[1]) or p.is_symlink() or not p.is_file():continue
        try:created=datetime.strptime(m[2],"%Y%m%d-%H%M%S")
        except ValueError:continue
        rows.append({"path":p,"store":m[1],"title":STORES[m[1]][0],"created":created,"reference":m[3].upper()})
    rows.sort(key=lambda r:(r["created"],r["reference"]),reverse=True)
    total=len(rows);last=max(0,(total-1)//page_size);page=min(max(0,page),last)
    return rows[page*page_size:(page+1)*page_size],total,page,last

def generate(store,destination=None):
    if store not in STORES:raise ValueError("Enseigne inconnue.")
    from reportlab.pdfgen import canvas
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.colors import HexColor,white
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.lib.utils import ImageReader
    from reportlab.platypus import Paragraph
    fontdir=Path("/usr/share/fonts/truetype/dejavu")
    for name,file in (("ShopRegular","DejaVuSans.ttf"),("ShopBold","DejaVuSans-Bold.ttf")):
        pdfmetrics.registerFont(TTFont(name,str(fontdir/file)))
    root=Path(__file__).resolve().parent
    banner=root/"registre-banniere.webp"
    if not banner.is_file():banner=root.parent/"assets/registre-banniere.webp"
    logo=ImageReader(str(banner))
    title,slogan,color,products=STORES[store]
    accent=HexColor(color);ink=HexColor("#233448");muted=HexColor("#536174")
    now=datetime.now();ref=uuid.uuid4().hex[:12];folder=directory(destination)
    out=folder/f"Catalogue-{store}-{now:%Y%m%d-%H%M%S}-{ref}.pdf"
    fd,tmp=tempfile.mkstemp(prefix=".catalogue-",suffix=".pdf",dir=folder);os.close(fd)
    promos=set(random.SystemRandom().sample(range(len(products)),3))
    W,H=A4;per_page=6;pages=(len(products)+per_page-1)//per_page
    try:
        c=canvas.Canvas(tmp,pagesize=A4);c.setTitle("Catalogue — "+title);c.setAuthor("Présipauté de Caussens")
        def paragraph(s,x,top,width,size=11,bold=False,hue=ink):
            p=Paragraph(escape(s),ParagraphStyle("card",fontName="ShopBold" if bold else "ShopRegular",fontSize=size,leading=size*1.22,textColor=hue))
            _,height=p.wrap(width,1000);p.drawOn(c,x,top-height);return top-height
        for page in range(pages):
            bw=310;bh=bw*662/1600
            c.drawImage(logo,(W-bw)/2,H-12-bh,bw,bh,mask="auto")
            c.setFillColor(HexColor("#254E91"));c.rect(36,H-147,(W-76)/2,3,stroke=0,fill=1)
            c.setFillColor(HexColor("#A72F3B"));c.rect(W/2+2,H-147,(W-76)/2,3,stroke=0,fill=1)
            c.setFillColor(accent);c.roundRect(36,H-231,W-72,70,10,stroke=0,fill=1)
            c.setFillColor(white);c.setFont("ShopBold",26);c.drawString(51,H-190,title)
            paragraph(slogan,51,H-202,W-104,10,hue=white)
            c.setFont("ShopRegular",9);c.setFillColor(muted);c.drawString(36,H-251,f"CATALOGUE D’ÉTAT  ·  ÉDITION DU {now:%d/%m/%Y}")
            c.drawRightString(W-36,H-251,ref.upper())
            width=(W-84)/2;cardheight=158
            for j,(rayon,name,desc,price) in enumerate(products[page*per_page:(page+1)*per_page]):
                i=page*per_page+j;x=36+(j%2)*(width+12);top=H-264-(j//2)*(cardheight+12);bottom=top-cardheight
                c.setFillColor(HexColor("#F6F8FA"));c.setStrokeColor(HexColor("#CBD5DF"));c.roundRect(x,bottom,width,cardheight,9,stroke=1,fill=1)
                y=paragraph(rayon.upper(),x+12,top-12,width-24,8,bold=True,hue=accent)-7
                y=paragraph(name,x+12,y,width-24,13,bold=True)-6
                y=paragraph(desc,x+12,y,width-24,10.2,hue=muted)
                if i in promos:
                    final=price*85//100
                    paragraph("OFFRE DU JOUR  ·  -15 %",x+12,bottom+43,width-24,8,bold=True,hue=accent)
                else:final=price
                if y<bottom+46:raise ValueError("Description de catalogue trop longue.")
                c.setFont("ShopBold",20);c.setFillColor(accent);c.drawString(x+12,bottom+13,f"{final//100},{final%100:02d} €")
                if i in promos:
                    old=f"{price//100},{price%100:02d} €";c.setFillColor(muted);c.setFont("ShopRegular",10);c.drawRightString(x+width-12,bottom+18,old)
                    c.setStrokeColor(muted);c.line(x+width-12-c.stringWidth(old,"ShopRegular",10),bottom+21,x+width-12,bottom+21)
            c.setStrokeColor(HexColor("#D4DEE8"));c.line(36,55,W-36,55)
            c.setFont("ShopRegular",8);c.setFillColor(muted);c.drawString(36,40,"Présipauté de Caussens · Service des catalogues (aucune commande en ligne)")
            c.drawRightString(W-36,40,f"{page+1} / {pages}");c.showPage()
        c.save()
        if not core.pdf_valid(Path(tmp).read_bytes()):raise ValueError("PDF invalide.")
        os.replace(tmp,out)
        return out
    finally:
        if os.path.exists(tmp):os.unlink(tmp)
