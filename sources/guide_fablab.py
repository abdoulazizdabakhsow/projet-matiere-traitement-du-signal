"""Génère guide_fablab_raspberry.pdf : toutes les étapes à suivre au fablab pour l'étape 15
(relier une vraie lampe à une Raspberry Pi).

    python sources/guide_fablab.py

Les programmes cités sont dans raspberry/ (carte) et interface/app.py (PC).
"""
from pathlib import Path

from reportlab.graphics.shapes import Circle, Drawing, Line, Polygon, Rect, String
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (CondPageBreak, KeepTogether, PageBreak, Paragraph, Preformatted,
                                SimpleDocTemplate, Spacer, Table, TableStyle)

from polices import POLICE

RACINE = Path(__file__).resolve().parent.parent
SORTIE = RACINE / "guide_fablab_raspberry.pdf"
DATE = "15 décembre 2026"

BLEU = colors.HexColor("#1f3a5f")
GRIS = colors.HexColor("#555555")
FOND = colors.HexColor("#eef3f8")
ROUGE = colors.HexColor("#b42318")
FOND_ROUGE = colors.HexColor("#fdecea")
VERT = colors.HexColor("#1e7a46")
FOND_VERT = colors.HexColor("#e9f6ee")
AMBRE = colors.HexColor("#c77700")
FOND_CODE = colors.HexColor("#f3f4f6")
LARGEUR = A4[0] - 36 * mm

MONO = "Courier"
_mono = Path("/usr/share/fonts/truetype/liberation/LiberationMono-Regular.ttf")
if _mono.exists():
    pdfmetrics.registerFont(TTFont("Code", str(_mono)))
    MONO = "Code"

S = {
    "titre": ParagraphStyle("titre", fontName=POLICE["gras"], fontSize=20, leading=24, textColor=BLEU),
    "sous": ParagraphStyle("sous", fontName=POLICE["normal"], fontSize=11, leading=14, textColor=GRIS, spaceAfter=10),
    "h1": ParagraphStyle("h1", fontName=POLICE["gras"], fontSize=14, leading=18, textColor=BLEU,
                         spaceBefore=12, spaceAfter=6),
    "h2": ParagraphStyle("h2", fontName=POLICE["gras"], fontSize=11, leading=14, textColor=BLEU,
                         spaceBefore=8, spaceAfter=3),
    "p": ParagraphStyle("p", fontName=POLICE["normal"], fontSize=9.5, leading=13, spaceAfter=4),
    "puce": ParagraphStyle("puce", fontName=POLICE["normal"], fontSize=9.5, leading=13, leftIndent=14,
                           bulletIndent=2, spaceAfter=2),
    "cel": ParagraphStyle("cel", fontName=POLICE["normal"], fontSize=8.5, leading=11),
    "celg": ParagraphStyle("celg", fontName=POLICE["gras"], fontSize=8.5, leading=11, textColor=BLEU),
    "code": ParagraphStyle("code", fontName=MONO, fontSize=8.3, leading=11),
}


# ------------------------------------------------------------------ briques
def nb(t):
    """Espaces insécables autour des guillemets et avant « : » pour éviter « W en fin de ligne."""
    return str(t).replace("« ", "«\u00a0").replace(" »", "\u00a0»").replace(" :", "\u00a0:")


def P(t, style="p"):
    return Paragraph(nb(t), S[style])


def puces(*items):
    return [Paragraph(nb(i), S["puce"], bulletText="•") for i in items]


def numeros(*items, depart=1):
    return [Paragraph(nb(t), S["puce"], bulletText=f"{k}.") for k, t in enumerate(items, depart)]


def encadre(texte, titre=None, fond=FOND, filet=BLEU):
    t = Table([[Paragraph(nb((f"<b>{titre}</b> " if titre else "") + texte), S["p"])]], colWidths=[LARGEUR])
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), fond), ("LINEBEFORE", (0, 0), (0, -1), 3, filet),
                           ("LEFTPADDING", (0, 0), (-1, -1), 8), ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                           ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 6)]))
    return [t, Spacer(1, 6)]


def attention(texte):
    return encadre(texte, "Attention.", FOND_ROUGE, ROUGE)


def verif(texte):
    return encadre(texte, "C'est bon si", FOND_VERT, VERT)


def code(texte, ou=None):
    """Commandes à taper. ou : « PC » ou « carte », pour savoir dans quel terminal."""
    bloc = [Preformatted(texte.strip("\n"), S["code"])]
    t = Table([[bloc]], colWidths=[LARGEUR])
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), FOND_CODE),
                           ("BOX", (0, 0), (-1, -1), 0.4, colors.HexColor("#d0d5dd")),
                           ("LEFTPADDING", (0, 0), (-1, -1), 8), ("TOPPADDING", (0, 0), (-1, -1), 5),
                           ("BOTTOMPADDING", (0, 0), (-1, -1), 5)]))
    tete = []
    if ou:
        couleur = "#1f3a5f" if ou == "PC" else "#c77700"
        tete = [Paragraph(f'<font color="{couleur}"><b>Dans le terminal du {ou}</b></font>'
                          if ou == "PC" else f'<font color="{couleur}"><b>Dans le terminal de la carte (après ssh)</b></font>',
                          ParagraphStyle("ou", parent=S["cel"], spaceAfter=2))]
    return [KeepTogether(tete + [t]), Spacer(1, 6)]


def tableau(lignes, largeurs, entete=True):
    data = [[Paragraph(nb(c), S["celg"] if (entete and i == 0) else S["cel"]) for c in l]
            for i, l in enumerate(lignes)]
    t = Table(data, colWidths=[w * LARGEUR for w in largeurs], repeatRows=1 if entete else 0)
    style = [("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#c8d3de")),
             ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
             ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]
    if entete:
        style.append(("BACKGROUND", (0, 0), (-1, 0), FOND))
    t.setStyle(TableStyle(style))
    return [t, Spacer(1, 6)]


def partie(numero, titre, duree):
    return [CondPageBreak(60 * mm), P(f"Partie {numero} : {titre} <font size=9 color='#555555'>(environ {duree})</font>", "h1")]


# ------------------------------------------------------------------ schémas
def texte(d, x, y, t, taille=8, couleur=colors.black, gras=False, ancre="middle"):
    d.add(String(x, y, t, fontName=POLICE["gras"] if gras else POLICE["normal"], fontSize=taille,
                 fillColor=couleur, textAnchor=ancre))


def fleche(d, x1, y, x2, couleur=BLEU):
    d.add(Line(x1, y, x2 - 6, y, strokeColor=couleur, strokeWidth=1.6))
    d.add(Polygon([x2, y, x2 - 7, y + 4, x2 - 7, y - 4], fillColor=couleur, strokeColor=couleur))


def schema_ensemble():
    w, h = LARGEUR, 92
    d = Drawing(w, h)
    boites = [(0, 165, "PC", ["micro, écran de contrôle", "reconnaissance (app.py)"], BLEU),
              (215, 140, "Raspberry Pi", ["serveur_lampe.py", "attend /on et /off"], AMBRE),
              (405, LARGEUR - 405, "LED", ["sur la broche", "GPIO 17"], VERT)]
    for x, larg, titre, lignes, c in boites:
        d.add(Rect(x, 14, larg, 62, rx=8, ry=8, fillColor=colors.white, strokeColor=c, strokeWidth=1.5))
        texte(d, x + larg / 2, 58, titre, 10, c, True)
        for k, l in enumerate(lignes):
            texte(d, x + larg / 2, 42 - 12 * k, l, 8, GRIS)
    fleche(d, 168, 45, 212)
    texte(d, 190, 52, "Wi-Fi", 7.5, BLEU)
    fleche(d, 358, 45, 402, AMBRE)
    texte(d, 380, 52, "3,3 V", 7.5, AMBRE)
    texte(d, w / 2, 2, "Le PC reconnaît le mot ; la carte ne fait qu'allumer ou éteindre.", 8, GRIS)
    return [d, Spacer(1, 8)]


def schema_broches():
    """Les 12 premières broches, carte vue de dessus, rangée de broches en haut."""
    w, h = LARGEUR, 178
    d = Drawing(w, h)
    d.add(Rect(0, 0, w, h, rx=10, ry=10, fillColor=colors.HexColor("#e7f2ea"), strokeColor=colors.HexColor("#9cc5a8")))
    texte(d, 12, h - 16, "Carte vue de dessus, rangée de broches en haut (broche 1 à gauche, pastille carrée)", 8, GRIS, ancre="start")
    noms = {1: "3,3 V", 2: "5 V", 3: "GPIO 2", 4: "5 V", 5: "GPIO 3", 6: "GND", 7: "GPIO 4", 8: "GPIO 14",
            9: "GND", 10: "GPIO 15", 11: "GPIO 17", 12: "GPIO 18"}
    couleurs = {"5 V": ROUGE, "3,3 V": AMBRE, "GND": colors.black}
    x0, dx, y_pair, y_impair = 40, 60, 120, 90
    d.add(Rect(x0 - 18, y_impair - 14, dx * 6 + 6, 58, fillColor=colors.HexColor("#2b2b2b"), strokeColor=None))
    for k in range(6):
        for num, y, haut in ((2 * k + 2, y_pair, True), (2 * k + 1, y_impair, False)):
            x = x0 + k * dx
            nom = noms[num]
            c = couleurs.get(nom, colors.HexColor("#9aa4b2"))
            if num == 11:
                c = BLEU
            if num in (9, 11):
                d.add(Circle(x, y, 13, fillColor=None, strokeColor=c if num == 11 else colors.black, strokeWidth=2))
            d.add(Rect(x - 6, y - 6, 12, 12, fillColor=c, strokeColor=colors.white, strokeWidth=0.8)
                  if num == 1 else Circle(x, y, 6, fillColor=c, strokeColor=colors.white, strokeWidth=0.8))
            texte(d, x, y + (18 if haut else -24), str(num), 8, colors.white if False else BLEU, True)
            texte(d, x, y + (28 if haut else -34), nom, 7.5, c if c != colors.HexColor("#9aa4b2") else GRIS, num in (9, 11))
    texte(d, x0 + 6 * dx + 10, 105, "... jusqu'à la broche 40", 8, GRIS, ancre="start")
    texte(d, 12, 22, "Entourées : les 2 broches utilisées (9 = GND, 11 = GPIO 17).", 8, BLEU, True, ancre="start")
    texte(d, 12, 9, "En rouge : 5 V, ne jamais y brancher la LED ni une broche GPIO.", 8, ROUGE, ancre="start")
    return [d, Spacer(1, 8)]


def schema_led():
    w, h = LARGEUR, 110
    d = Drawing(w, h)
    y = 60
    # broche 11
    d.add(Rect(0, y - 16, 80, 32, rx=6, ry=6, fillColor=FOND, strokeColor=BLEU))
    texte(d, 40, y + 2, "Broche 11", 9, BLEU, True)
    texte(d, 40, y - 10, "GPIO 17", 8, BLEU)
    d.add(Line(80, y, 140, y, strokeWidth=1.6))
    # résistance
    d.add(Rect(140, y - 9, 70, 18, fillColor=colors.HexColor("#f5e6c8"), strokeColor=AMBRE, strokeWidth=1.2))
    for k, c in enumerate(("#d62828", "#d62828", "#7b4a12")):
        d.add(Rect(156 + 12 * k, y - 9, 5, 18, fillColor=colors.HexColor(c), strokeColor=None))
    texte(d, 175, y + 16, "résistance 220 Ω", 8, AMBRE, True)
    texte(d, 175, y - 22, "rouge, rouge, marron", 7.5, GRIS)
    d.add(Line(210, y, 270, y, strokeWidth=1.6))
    # LED : triangle + barre
    d.add(Polygon([270, y + 14, 270, y - 14, 296, y], fillColor=colors.HexColor("#ffd27a"), strokeColor=AMBRE, strokeWidth=1.2))
    d.add(Line(297, y + 14, 297, y - 14, strokeColor=AMBRE, strokeWidth=2.5))
    for k in (0, 1):
        x1 = 280 + 8 * k
        d.add(Line(x1, y + 18, x1 + 9, y + 27, strokeColor=AMBRE, strokeWidth=1))
        d.add(Polygon([x1 + 10, y + 28, x1 + 5, y + 27, x1 + 9, y + 23], fillColor=AMBRE, strokeColor=AMBRE))
    texte(d, 268, y - 30, "patte LONGUE (+)", 7.5, GRIS, ancre="end")
    texte(d, 300, y - 30, "patte COURTE (-)", 7.5, GRIS, ancre="start")
    texte(d, 284, y + 38, "LED", 9, AMBRE, True)
    d.add(Line(297, y, 360, y, strokeWidth=1.6))
    d.add(Rect(360, y - 16, 80, 32, rx=6, ry=6, fillColor=colors.HexColor("#ececec"), strokeColor=colors.black))
    texte(d, 400, y + 2, "Broche 9", 9, colors.black, True)
    texte(d, 400, y - 10, "GND (masse)", 8)
    texte(d, w / 2 - 20, 4, "Le courant sort de la broche 11, traverse la résistance puis la LED, et revient par la broche 9.", 8, GRIS)
    return [d, Spacer(1, 8)]


# ------------------------------------------------------------------ page
def pied(canvas, doc):
    canvas.saveState()
    canvas.setFont(POLICE["normal"], 7.5)
    canvas.setFillColor(GRIS)
    canvas.drawString(18 * mm, 10 * mm, "Projet matière - Traitement du signal - DIC1 GIT, EPT - Guide du fablab, étape 15")
    canvas.drawRightString(A4[0] - 18 * mm, 10 * mm, f"Page {doc.page}")
    canvas.restoreState()


def contenu():
    E = []
    E += [P("Guide du fablab : relier une vraie lampe", "titre"),
          P(f"Étape 15 du projet matière · Raspberry Pi et LED · à suivre dans l'ordre · {DATE}", "sous")]

    # ================================================================ vue d'ensemble
    E += [P("Ce qu'on va faire", "h1")]
    E += [P("Le PC garde tout ce qui marche déjà : le micro, l'écran de contrôle et la reconnaissance. "
            "La Raspberry Pi reçoit seulement l'ordre final par le Wi-Fi et allume ou éteint une LED. "
            "Si la carte tombe en panne pendant la démo, l'écran continue de marcher avec la lampe dessinée.")]
    E += schema_ensemble()
    E += [P("Les programmes sont déjà écrits et testés sur le PC avec une carte simulée :")]
    E += tableau([
        ["Fichier", "Où il tourne", "Rôle"],
        ["raspberry/test_led.py", "carte", "fait clignoter la LED 5 fois : vérifie le câblage"],
        ["raspberry/serveur_lampe.py", "carte", "attend les ordres /on, /off et /etat du PC"],
        ["raspberry/lampe.service", "carte", "lance le serveur tout seul à chaque démarrage"],
        ["interface/app.py --lampe ...", "PC", "l'écran de contrôle, qui prévient la carte à chaque décision"],
    ], [0.34, 0.14, 0.52])
    E += [P("Durée prévue : environ 2 heures, réparties ainsi.", "h2")]
    E += tableau([
        ["Partie", "Contenu", "Durée"],
        ["0", "Avant de partir (à faire chez soi)", "20 min"],
        ["1", "Vérifier le matériel et identifier la carte", "15 min"],
        ["2", "Préparer la carte microSD", "15 min"],
        ["3", "Premier démarrage et connexion depuis le PC", "15 min"],
        ["4", "Copier les programmes sur la carte", "5 min"],
        ["5", "Câbler la LED", "15 min"],
        ["6", "Tester la LED", "5 min"],
        ["7", "Lancer le serveur de la lampe", "10 min"],
        ["8", "Relier l'écran de contrôle à la carte", "10 min"],
        ["9", "Démarrage automatique", "10 min"],
        ["10", "Mesures, photos et vidéo pour le rapport", "15 min"],
        ["11", "Éteindre et ranger", "5 min"],
    ], [0.1, 0.72, 0.18])
    E += encadre("Les commandes sont dans des cadres gris. Au-dessus de chaque cadre, une ligne dit dans quel "
                 "terminal les taper : <font color='#1f3a5f'><b>celui du PC</b></font> ou "
                 "<font color='#c77700'><b>celui de la carte</b></font> (ouvert avec ssh, partie 3). "
                 "C'est l'erreur la plus fréquente : taper une commande de la carte sur le PC.", "Lire avant de commencer.")

    # ================================================================ partie 0
    E += partie(0, "avant de partir (chez soi, avec Internet)", "20 min")
    E += numeros(
        "Récupérer la dernière version du projet sur le PC (dossiers <b>raspberry/</b> et <b>interface/</b>).",
        "Installer <b>Raspberry Pi Imager</b> sur le PC, le logiciel qui prépare la carte microSD. Il faut "
        "Internet pour l'installer, et aussi pour qu'il télécharge le système au fablab (partie 2).",
        "Vérifier que tout marche sur le PC avec la carte simulée (deux terminaux, voir ci-dessous). "
        "Si ça marche chez vous, il ne restera au fablab que le matériel.",
        "Choisir le Wi-Fi que la carte utilisera. Le plus sûr : le <b>partage de connexion d'un téléphone</b> "
        "du groupe. Le même téléphone servira le jour de la soutenance, quel que soit le Wi-Fi de la salle. "
        "Noter son nom exact et son mot de passe.",
        "Sur ce téléphone, régler le partage de connexion en <b>2,4 GHz</b> (sur iPhone : activer « Maximiser la "
        "compatibilité »). Les Pi 3 et Pi Zero 2 W ne voient pas le 5 GHz.",
        "Charger le PC et le téléphone. Prendre le chargeur du PC et ce guide imprimé.",
    )
    E += code("""
sudo apt install rpi-imager          # Ubuntu ; sinon : sudo snap install rpi-imager
""", "PC")
    E += [P("Test complet avec la carte simulée, dans deux terminaux ouverts dans le dossier <b>projet-matiere</b> :")]
    E += code("""
# terminal 1 : la carte simulée (n'allume rien, affiche les ordres reçus)
python3 raspberry/serveur_lampe.py --simulation

# terminal 2 : l'écran de contrôle relié à cette carte simulée
cd interface
python app.py --lampe http://localhost:8000
""", "PC")
    E += verif("le terminal 2 affiche « Vraie lampe : http://localhost:8000 joignable », l'écran "
               "(http://localhost:5000) montre le voyant vert « Lampe réelle », et le terminal 1 affiche "
               "« lampe ALLUMÉE » quand vous cliquez sur « takkal ». Arrêter les deux avec Ctrl + C.")
    E += [P("Questions à poser au fablab avant d'y aller", "h2")]
    E += puces("Quel modèle de Raspberry Pi ont-ils, avec son alimentation et une carte microSD ?",
               "Ont-ils des LED, des résistances de 220 ou 330 Ω, une plaque d'essai et des fils « dupont » ?",
               "Ont-ils un lecteur de carte microSD pour le PC ?",
               "Peut-on utiliser un partage de connexion de téléphone dans leurs locaux ?")

    # ================================================================ partie 1
    E += partie(1, "vérifier le matériel et identifier la carte", "15 min")
    E += tableau([
        ["Élément", "Nombre", "Détail", "S'il manque"],
        ["Raspberry Pi avec Wi-Fi", "1", "Pi 3, Pi 4, Pi 5 ou Pi Zero 2 W", "voir l'encadré « Pico » plus bas"],
        ["Alimentation de la carte", "1", "Pi 5 : USB-C 5 V 5 A · Pi 4 : USB-C 5 V 3 A · "
                                         "Pi 3 et Zero 2 W : micro-USB 5 V 2,5 A",
         "un chargeur de téléphone trop faible fait redémarrer la carte"],
        ["Carte microSD", "1", "16 Go ou plus ; elle sera entièrement effacée", "en emprunter une"],
        ["Lecteur de microSD", "1", "pour la brancher au PC", "adaptateur USB"],
        ["LED", "1 ou 2", "n'importe quelle couleur, 5 mm", "une LED de rechange est utile"],
        ["Résistance", "1 ou 2", "220 Ω (rouge, rouge, marron) ou 330 Ω (orange, orange, marron)",
         "de 150 à 1 000 Ω, ça marche aussi"],
        ["Plaque d'essai", "1", "petite suffit", "brancher les fils directement sur la LED"],
        ["Fils « dupont » femelle-mâle", "2 ou 3", "côté femelle sur la carte, côté mâle sur la plaque",
         "femelle-femelle sans plaque d'essai"],
        ["Câble Ethernet", "1", "facultatif, solution de secours", ""],
    ], [0.22, 0.1, 0.4, 0.28])
    E += [P("Identifier le modèle", "h2")]
    E += puces("Le nom est imprimé sur la carte, par exemple « Raspberry Pi 4 Model B » ou « Raspberry Pi Zero 2 W ».",
               "Noter le modèle : il sert dans Raspberry Pi Imager (partie 2) et pour l'alimentation.",
               "Une fois la carte démarrée, la commande <font name='%s'>cat /proc/device-tree/model</font> le confirme (partie 3)." % MONO)
    E += attention("une <b>Raspberry Pi Pico</b> (petite carte sans port HDMI) n'est pas un ordinateur mais un "
                   "microcontrôleur. Ce guide ne s'applique pas : il faudrait un autre programme. Les modèles sans "
                   "Wi-Fi (Pi 1, Pi 2, Pi Zero sans « W ») marchent avec un câble Ethernet relié au PC ou à une box.")

    # ================================================================ partie 2
    E += partie(2, "préparer la carte microSD", "15 min")
    E += [P("Raspberry Pi Imager installe le système de la carte et y écrit tout de suite le Wi-Fi, le nom de la "
            "carte et l'accès à distance. On n'aura besoin ni d'écran ni de clavier pour la carte. "
            "Les intitulés changent un peu d'une version d'Imager à l'autre ; l'ordre reste le même.")]
    E += numeros(
        "Mettre la carte microSD dans le lecteur et le brancher au PC.",
        "Ouvrir <b>Raspberry Pi Imager</b>.",
        "<b>Modèle</b> (« Raspberry Pi Device ») : choisir le modèle noté à la partie 1.",
        "<b>Système</b> (« Operating System ») : « Raspberry Pi OS (other) », puis "
        "<b>« Raspberry Pi OS Lite (64-bit) »</b>. « Lite » veut dire sans bureau graphique : plus léger, "
        "et on pilotera la carte depuis le PC. Pour une très vieille carte (Pi 1, Zero sans 2), prendre la version 32-bit.",
        "<b>Stockage</b> (« Storage ») : choisir la carte microSD. Vérifier la taille pour ne pas effacer un autre disque.",
        "Cliquer sur <b>Suivant</b>, puis sur <b>« Modifier réglages »</b> (« Edit settings ») quand Imager propose "
        "de personnaliser le système.",
    )
    E += [P("Les réglages à remplir", "h2")]
    E += tableau([
        ["Réglage", "Valeur à mettre", "Pourquoi"],
        ["Nom d'hôte (hostname)", "lampe", "on joindra la carte avec l'adresse lampe.local"],
        ["Nom d'utilisateur", "ept (ou votre prénom, en minuscules)", "pour se connecter à la carte"],
        ["Mot de passe", "au choix ; le noter sur papier", "il sera demandé à chaque connexion"],
        ["Wi-Fi : nom (SSID)", "le partage de connexion du téléphone (partie 0)", "même réseau que le PC"],
        ["Wi-Fi : mot de passe", "celui du partage de connexion", ""],
        ["Pays du Wi-Fi", "SN (Sénégal)", "règle les canaux Wi-Fi autorisés"],
        ["Fuseau horaire et clavier", "Africa/Dakar, clavier fr", "heures justes dans les journaux"],
        ["Onglet « Services » : SSH", "Activer SSH, avec mot de passe", "pour piloter la carte depuis le PC"],
    ], [0.27, 0.4, 0.33])
    E += numeros(
        "Enregistrer les réglages, puis accepter de les appliquer (« Oui »).",
        "Confirmer l'effacement de la carte microSD.",
        "Attendre l'écriture et la vérification (5 à 10 minutes, Imager télécharge le système).",
        "Quand Imager affiche que c'est terminé, retirer la carte microSD du PC.",
        depart=7)
    E += attention("le nom du Wi-Fi et son mot de passe doivent être <b>exacts</b>, majuscules comprises. "
                   "Une faute ici est la cause n° 1 des cartes « introuvables » à la partie 3.")

    # ================================================================ partie 3
    E += partie(3, "premier démarrage et connexion depuis le PC", "15 min")
    E += numeros(
        "Carte <b>débranchée</b>, insérer la carte microSD dans son lecteur (sous la carte).",
        "Activer le partage de connexion du téléphone, et y connecter aussi le PC.",
        "Brancher l'alimentation. Le voyant rouge s'allume, le vert clignote : la carte démarre.",
        "Attendre <b>3 minutes</b>. Au premier démarrage, la carte applique les réglages et redémarre une fois.",
        "Sur le téléphone, la liste des appareils connectés au partage doit montrer « lampe ».",
        "Depuis le PC, vérifier que la carte répond, puis s'y connecter :",
    )
    E += code("""
ping -c 3 lampe.local                # 3 réponses = la carte est sur le réseau
ssh ept@lampe.local                  # remplacer ept par le nom d'utilisateur choisi
""", "PC")
    E += puces(
        "À la première connexion, ssh demande s'il faut faire confiance à la carte : taper <b>yes</b> puis Entrée.",
        "Taper le mot de passe : <b>rien ne s'affiche pendant la frappe</b>, c'est normal. Entrée pour valider.",
        "L'invite devient <font name='%s'>ept@lampe:~ $</font> : vous êtes dans le terminal de la carte." % MONO,
    )
    E += [P("Premières vérifications sur la carte :")]
    E += code("""
cat /proc/device-tree/model          # le modèle exact de la carte
python3 --version                    # Python 3.11 ou plus récent
python3 -c "import gpiozero; print('gpiozero OK')"
pinout                               # plan des 40 broches de CETTE carte
""", "carte")
    E += [P("Si gpiozero manque (message « No module named gpiozero ») :")]
    E += code("""
sudo apt update
sudo apt install -y python3-gpiozero
""", "carte")
    E += verif("ssh affiche l'invite <font name='%s'>ept@lampe:~ $</font> et « gpiozero OK » s'affiche." % MONO)
    E += [P("Si lampe.local est introuvable", "h2")]
    E += numeros(
        "Attendre 2 minutes de plus et réessayer : le premier démarrage est parfois long.",
        "Vérifier que le PC est bien sur le même partage de connexion que la carte.",
        "Chercher l'adresse IP de la carte : certains téléphones l'affichent dans la liste des appareils "
        "connectés. Sinon, depuis le PC :",
    )
    E += code("""
hostname -I                          # adresse du PC, par exemple 10.42.0.57
sudo apt install -y nmap
sudo nmap -sn 10.42.0.0/24           # mêmes 3 premiers nombres que le PC, puis 0/24
                                     # chercher la ligne « Raspberry Pi » et son adresse
ssh ept@10.42.0.88                   # utiliser cette adresse à la place de lampe.local
""", "PC")
    E += puces(
        "Si la carte n'apparaît toujours pas, le Wi-Fi a sans doute été mal saisi dans Imager : refaire la partie 2.",
        "Si ssh affiche « REMOTE HOST IDENTIFICATION HAS CHANGED » (carte microSD réécrite), effacer l'ancienne "
        "empreinte avec <font name='%s'>ssh-keygen -R lampe.local</font> puis recommencer." % MONO,
        "Dans toute la suite, si vous utilisez une adresse IP, remplacez <b>lampe.local</b> par cette adresse.",
    )

    # ================================================================ partie 4
    E += partie(4, "copier les programmes sur la carte", "5 min")
    E += [P("Ouvrir un <b>deuxième terminal sur le PC</b> (garder celui de la carte ouvert), dans le dossier "
            "<b>projet-matiere</b> :")]
    E += code("""
scp -r raspberry ept@lampe.local:~/
""", "PC")
    E += [P("Puis, dans le terminal de la carte :")]
    E += code("""
ls ~/raspberry
""", "carte")
    E += verif("la commande affiche <font name='%s'>lampe.service  serveur_lampe.py  test_led.py</font>." % MONO)

    # ================================================================ partie 5
    E += partie(5, "câbler la LED", "15 min")
    E += attention("on câble toujours <b>carte éteinte et débranchée</b>. Trois règles : jamais de LED sans "
                   "résistance ; jamais de fil sur les broches 2 et 4 (5 V) ; ne pas toucher les broches avec un "
                   "objet métallique quand la carte est sous tension.")
    E += numeros("Éteindre proprement la carte, depuis son terminal :")
    E += code("""
sudo shutdown -h now
""", "carte")
    E += numeros(
        "Attendre que le voyant vert ne clignote plus (environ 10 secondes), puis débrancher l'alimentation.",
        "Repérer les broches : la carte vue de dessus, rangée de broches en haut, la broche 1 est à gauche "
        "(pastille carrée, souvent marquée). Les broches impaires sont sur la rangée intérieure, les paires sur "
        "le bord. Le plan affiché par <font name='%s'>pinout</font> à la partie 3 donne la même chose." % MONO,
        depart=2)
    E += schema_broches()
    E += [P("Le montage", "h2")]
    E += schema_led()
    E += numeros(
        "Repérer les pattes de la LED : la <b>longue</b> est le + (anode). La courte est le - (cathode), "
        "du côté où le bord de la LED est plat.",
        "Planter la LED sur la plaque d'essai, chaque patte dans une rangée différente.",
        "Planter la résistance entre la rangée de la patte <b>longue</b> et une rangée libre. "
        "Une résistance n'a pas de sens : elle se met dans un sens ou dans l'autre.",
        "Fil 1 : de la <b>broche 11</b> (GPIO 17) de la carte vers la rangée libre de la résistance.",
        "Fil 2 : de la <b>broche 9</b> (GND) de la carte vers la rangée de la patte <b>courte</b> de la LED.",
        depart=4)
    E += [P("Contrôle avant de rebrancher, à faire par une autre personne du groupe :", "h2")]
    E += puces("Aucun fil sur les broches 2 ou 4.",
               "Les fils sont bien sur 9 et 11 (compter depuis la broche 1, pas depuis l'autre bout).",
               "La résistance est entre la broche 11 et la patte longue.",
               "Aucune patte ni aucun fil ne se touchent en dehors des rangées prévues.")
    E += numeros("Rebrancher l'alimentation, attendre 1 minute, et se reconnecter : "
                 "<font name='%s'>ssh ept@lampe.local</font> dans le terminal du PC." % MONO, depart=9)

    # ================================================================ partie 6
    E += partie(6, "tester la LED", "5 min")
    E += code("""
cd ~/raspberry
python3 test_led.py
""", "carte")
    E += verif("la LED clignote 5 fois pendant que le terminal affiche « 1/5 allumée », « 1/5 éteinte »...")
    E += [P("Si la LED ne s'allume pas", "h2")]
    E += tableau([
        ["Ce qu'on voit", "Cause probable", "Que faire"],
        ["Le programme tourne, la LED reste éteinte", "LED à l'envers", "la retourner (débrancher la carte avant)"],
        ["La LED reste éteinte", "fil sur la mauvaise broche", "compter de nouveau : broche physique 11, pas « broche 17 »"],
        ["La LED reste éteinte", "pattes pas dans les bonnes rangées", "suivre le chemin : broche 11, résistance, patte longue, patte courte, broche 9"],
        ["La LED reste éteinte", "LED grillée", "essayer la LED de rechange"],
        ["La LED s'allume à peine", "résistance trop forte (10 kΩ par exemple)", "prendre 220 ou 330 Ω"],
        ["« No module named gpiozero »", "bibliothèque absente", "voir la partie 3"],
        ["« GPIO busy » ou « pin in use »", "le serveur de la lampe tourne déjà", "sudo systemctl stop lampe, puis relancer le test"],
    ], [0.3, 0.3, 0.4])

    # ================================================================ partie 7
    E += partie(7, "lancer le serveur de la lampe", "10 min")
    E += code("""
python3 ~/raspberry/serveur_lampe.py
""", "carte")
    E += [P("Le terminal affiche « Serveur de la lampe prêt sur le port 8000, GPIO 17 ». Il reste occupé : "
            "c'est normal, le serveur attend les ordres. Pour le tester, ouvrir un navigateur <b>sur le PC</b> :")]
    E += tableau([
        ["Adresse à ouvrir dans le navigateur du PC", "Effet attendu"],
        ["http://lampe.local:8000/on", "la LED s'allume ; la page affiche {\"etat\": \"on\", ...}"],
        ["http://lampe.local:8000/off", "la LED s'éteint"],
        ["http://lampe.local:8000/etat", "affiche l'état sans rien changer"],
    ], [0.5, 0.5])
    E += verif("la LED obéit aux adresses /on et /off, et le terminal de la carte affiche une ligne "
               "« lampe ALLUMÉE » ou « lampe éteinte » à chaque ordre. Laisser le serveur tourner pour la partie 8.")

    # ================================================================ partie 8
    E += partie(8, "relier l'écran de contrôle à la carte", "10 min")
    E += [P("Dans le terminal du PC (pas celui de la carte), dans le dossier <b>projet-matiere</b> :")]
    E += code("""
cd interface
python app.py --lampe http://lampe.local:8000
""", "PC")
    E += numeros(
        "Attendre « Vraie lampe : http://lampe.local:8000 joignable (... ms) ». Si le message dit "
        "« INJOIGNABLE », vérifier que le serveur de la partie 7 tourne toujours.",
        "Ouvrir <b>http://localhost:5000</b> dans le navigateur du PC.",
        "Dans l'en-tête, le voyant <b>« Lampe réelle »</b> doit être vert.",
        "Cliquer sur « takkal » dans « Donner un ordre » : la lampe dessinée et la vraie LED s'allument ensemble.",
        "Cliquer sur « fayal » : les deux s'éteignent.",
        "Cliquer sur « Mot inconnu » : ni l'une ni l'autre ne doit bouger.",
        "Essayer au micro (bouton micro ou touche Espace) dans les trois langues.",
        "Dans la carte « Détails », la ligne « Lampe réelle » donne le temps de réponse de la carte.",
    )
    E += verif("la vraie LED suit la lampe de l'écran, et un mot refusé ne la fait pas bouger.")
    E += encadre("si le port 5000 est déjà pris sur le PC, ajouter <font name='%s'>--port 5001</font> à la "
                 "commande et ouvrir http://localhost:5001." % MONO, "Si l'écran ne démarre pas :")

    # ================================================================ partie 9
    E += partie(9, "démarrage automatique de la carte", "10 min")
    E += [P("Le jour de la soutenance, on veut brancher la carte et que tout soit prêt, sans ssh. "
            "Arrêter d'abord le serveur de la partie 7 (Ctrl + C dans le terminal de la carte), puis :")]
    E += code("""
cd ~/raspberry
sed -i "s/UTILISATEUR/$USER/g" lampe.service   # y met votre nom d'utilisateur
sudo cp lampe.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now lampe               # au démarrage ET maintenant
systemctl status lampe                          # « active (running) » ; q pour sortir
""", "carte")
    E += [P("Test du vrai démarrage :")]
    E += code("""
sudo reboot
""", "carte")
    E += [P("Attendre 1 minute, puis ouvrir http://lampe.local:8000/etat dans le navigateur du PC.")]
    E += verif("l'adresse /etat répond après le redémarrage, sans avoir relancé le serveur à la main.")
    E += [P("Commandes utiles ensuite :", "h2")]
    E += tableau([
        ["Commande (sur la carte)", "Effet"],
        ["sudo systemctl stop lampe", "arrête le serveur (pour relancer test_led.py par exemple)"],
        ["sudo systemctl start lampe", "le relance"],
        ["sudo systemctl disable lampe", "ne le lance plus au démarrage"],
        ["journalctl -u lampe -f", "affiche les ordres reçus en direct ; Ctrl + C pour sortir"],
    ], [0.45, 0.55])

    # ================================================================ partie 10
    E += partie(10, "mesures, photos et vidéo pour le rapport", "15 min")
    E += puces(
        "<b>Photos</b> : le montage de près (broches 9 et 11 visibles), puis l'ensemble PC, carte et LED.",
        "<b>Vidéo</b> : 30 secondes de démo, l'écran et la LED dans le même cadre, un ordre dans chaque langue "
        "et un mot inconnu. Elle servira pour la démo vidéo demandée dans les livrables.",
        "<b>Mesures</b> : 10 ordres au micro, remplir le tableau ci-dessous. Le temps de la carte se lit dans "
        "« Détails », ligne « Lampe réelle ».",
    )
    lignes = [["Essai", "Mot dit", "Langue", "Mot reconnu", "La LED a obéi ?", "Temps carte (ms)"]]
    lignes += [[str(k), "", "", "", "", ""] for k in range(1, 11)]
    E += tableau(lignes, [0.08, 0.2, 0.14, 0.2, 0.2, 0.18])
    E += [P("Pour le rapport : la reconnaissance prend 20 à 60 ms sur le PC (étape 11). Le temps de la carte "
            "s'y ajoute ; on s'attend à quelques dizaines de millisecondes en Wi-Fi.")]

    # ================================================================ partie 11
    E += partie(11, "éteindre et ranger", "5 min")
    E += code("""
sudo shutdown -h now
""", "carte")
    E += numeros(
        "Attendre que le voyant vert ne clignote plus, puis débrancher l'alimentation.",
        "Arrêter l'écran sur le PC : Ctrl + C dans son terminal.",
        "Noter sur ce guide : modèle de la carte, nom d'utilisateur, nom du Wi-Fi, adresse IP si utilisée.",
        "Si la carte appartient au fablab : la carte microSD contient le mot de passe du Wi-Fi. "
        "La garder pour la soutenance (avec leur accord), ou la réécrire avec Imager avant de la rendre.",
        "Ranger LED, résistances et fils ; laisser le poste comme on l'a trouvé.",
    )

    # ================================================================ annexes
    E += [PageBreak(), P("Annexe A : option relais (lampe basse tension)", "h1")]
    E += attention("la fiche du projet interdit la tension secteur (220 V) sans encadrant. Avec un relais, on reste "
                   "en basse tension : une petite lampe 5 à 12 V avec sa propre pile ou son adaptateur. "
                   "Pour le 220 V, uniquement avec un responsable du fablab, et ce guide ne le couvre pas.")
    E += tableau([
        ["Borne du module relais", "Se branche sur", "Remarque"],
        ["VCC", "broche 2 (5 V)", "alimente la bobine du relais, pas une broche GPIO"],
        ["GND", "broche 6 (GND)", ""],
        ["IN (ou S)", "broche 11 (GPIO 17)", "le signal de commande, en 3,3 V"],
        ["COM et NO", "en série avec la lampe basse tension et sa pile", "NO : circuit ouvert au repos, lampe éteinte"],
    ], [0.25, 0.35, 0.4])
    E += puces(
        "Beaucoup de modules relais s'activent quand la broche est à 0 V (« actif à l'état bas »). Si la lampe "
        "fait le contraire de l'ordre, lancer le serveur avec <font name='%s'>--relais-inverse</font>, et ajouter "
        "la même option à la ligne ExecStart de lampe.service." % MONO,
        "Si le relais ne claque jamais, le module demande peut-être 5 V sur IN : en prendre un marqué "
        "« compatible 3,3 V » ou demander conseil au fablab.",
    )
    E += code("""
python3 ~/raspberry/serveur_lampe.py --relais-inverse
""", "carte")

    E += [P("Annexe B : si quelque chose ne marche pas", "h1")]
    E += tableau([
        ["Problème", "Que faire"],
        ["La carte redémarre toute seule, éclair jaune sur un écran", "alimentation trop faible : prendre la bonne (partie 1)"],
        ["Le voyant vert ne clignote jamais", "carte microSD mal insérée ou mal écrite : refaire la partie 2"],
        ["ping lampe.local : « Name or service not known »", "même réseau ? attendre 2 min ; sinon adresse IP avec nmap (partie 3)"],
        ["ssh : « Permission denied »", "mauvais nom d'utilisateur ou mot de passe (celui d'Imager)"],
        ["ssh : « Connection refused »", "SSH non activé dans Imager : refaire la partie 2 avec l'onglet Services"],
        ["Le Wi-Fi du fablab demande une page de connexion", "la carte ne sait pas la remplir : partage de connexion du téléphone"],
        ["Changer le Wi-Fi de la carte sans tout refaire", "sur la carte : sudo nmcli dev wifi connect \"NOM\" password \"MOTDEPASSE\" "
                                                          "(ssh se coupe : se reconnecter sur le nouveau réseau)"],
        ["Plus de Wi-Fi du tout", "câble Ethernet entre la carte et une box, ou partage de connexion filaire du PC"],
        ["Voyant « Lampe réelle » rouge sur l'écran", "serveur arrêté (partie 7 ou 9) ou adresse mal tapée après --lampe"],
        ["La vraie LED réagit avec du retard", "Wi-Fi chargé : rapprocher le téléphone ; noter le temps mesuré"],
    ], [0.42, 0.58])

    E += [CondPageBreak(95 * mm), P("Annexe C : aide-mémoire des commandes", "h1")]
    E += tableau([
        ["Où", "Commande", "Effet"],
        ["PC", "ping -c 3 lampe.local", "la carte est-elle sur le réseau ?"],
        ["PC", "ssh ept@lampe.local", "ouvrir le terminal de la carte"],
        ["PC", "scp -r raspberry ept@lampe.local:~/", "copier les programmes sur la carte"],
        ["PC", "python app.py --lampe http://lampe.local:8000", "écran relié à la vraie lampe (dans interface/)"],
        ["PC", "python3 raspberry/serveur_lampe.py --simulation", "carte simulée pour tester sans matériel"],
        ["carte", "python3 ~/raspberry/test_led.py", "faire clignoter la LED"],
        ["carte", "python3 ~/raspberry/serveur_lampe.py", "lancer le serveur à la main"],
        ["carte", "systemctl status lampe", "le serveur automatique tourne-t-il ?"],
        ["carte", "pinout", "plan des broches de la carte"],
        ["carte", "sudo shutdown -h now", "éteindre proprement avant de débrancher"],
    ], [0.1, 0.5, 0.4])
    return E


def main():
    doc = SimpleDocTemplate(str(SORTIE), pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm,
                            topMargin=16 * mm, bottomMargin=18 * mm,
                            title="Guide du fablab : relier une vraie lampe", author="Projet matière, DIC1 GIT")
    doc.build(contenu(), onFirstPage=pied, onLaterPages=pied)
    print(f"PDF écrit : {SORTIE}")


if __name__ == "__main__":
    main()
