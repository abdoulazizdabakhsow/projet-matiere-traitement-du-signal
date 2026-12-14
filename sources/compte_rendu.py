"""Génère compte_rendu_travail.pdf : ce qui a été fait (étapes 4 à 12), expliqué simplement.

    python sources/compte_rendu.py

Les figures sont prises dans resultats/ : relancer d'abord les scripts exp_*.py si besoin.
"""
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (Image, KeepTogether, Paragraph, SimpleDocTemplate,
                                Spacer, Table, TableStyle)

from polices import POLICE

RACINE = Path(__file__).resolve().parent.parent
SORTIE = RACINE / "compte_rendu_travail.pdf"
RES = RACINE / "resultats"
DATE = "14 décembre 2026"

BLEU = colors.HexColor("#1f3a5f")
GRIS = colors.HexColor("#555555")
FOND = colors.HexColor("#eef3f8")
LARGEUR = A4[0] - 36 * mm

S = {
    "titre": ParagraphStyle("titre", fontName=POLICE["gras"], fontSize=20, leading=24, textColor=BLEU),
    "sous": ParagraphStyle("sous", fontName=POLICE["normal"], fontSize=11, leading=14, textColor=GRIS, spaceAfter=10),
    "h1": ParagraphStyle("h1", fontName=POLICE["gras"], fontSize=14, leading=18, textColor=BLEU,
                         spaceBefore=12, spaceAfter=6),
    "h2": ParagraphStyle("h2", fontName=POLICE["gras"], fontSize=11, leading=14, textColor=BLEU,
                         spaceBefore=8, spaceAfter=3),
    "p": ParagraphStyle("p", fontName=POLICE["normal"], fontSize=9.5, leading=13, spaceAfter=4),
    "puce": ParagraphStyle("puce", fontName=POLICE["normal"], fontSize=9.5, leading=13, leftIndent=12,
                           bulletIndent=2, spaceAfter=2),
    "cel": ParagraphStyle("cel", fontName=POLICE["normal"], fontSize=8.5, leading=11),
    "celg": ParagraphStyle("celg", fontName=POLICE["gras"], fontSize=8.5, leading=11, textColor=BLEU),
    "legende": ParagraphStyle("legende", fontName=POLICE["italique"], fontSize=8, leading=10,
                              textColor=GRIS, spaceAfter=8),
}


def P(t, style="p"):
    return Paragraph(t, S[style])


def puces(*items):
    return [Paragraph(i, S["puce"], bulletText="•") for i in items]


def encadre(texte, fond=FOND, filet=BLEU):
    t = Table([[Paragraph(texte, S["p"])]], colWidths=[LARGEUR])
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), fond), ("LINEBEFORE", (0, 0), (0, -1), 3, filet),
                           ("LEFTPADDING", (0, 0), (-1, -1), 8), ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                           ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 6)]))
    return [t, Spacer(1, 6)]


def tableau(lignes, largeurs, entete=True):
    data = [[Paragraph(str(c), S["celg"] if (entete and i == 0) else S["cel"]) for c in l]
            for i, l in enumerate(lignes)]
    t = Table(data, colWidths=[w * LARGEUR for w in largeurs], repeatRows=1 if entete else 0)
    style = [("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#c8d3de")),
             ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
             ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]
    if entete:
        style.append(("BACKGROUND", (0, 0), (-1, 0), FOND))
    t.setStyle(TableStyle(style))
    return [t, Spacer(1, 6)]


def figure(nom, legende, largeur=1.0):
    chemin = RES / nom
    if not chemin.exists():
        return [P(f"<i>(figure {nom} absente : relancer le script correspondant)</i>")]
    img = Image(str(chemin))
    w = LARGEUR * largeur
    img.drawHeight = img.drawHeight * w / img.drawWidth
    img.drawWidth = w
    return [KeepTogether([img, P(legende, "legende")])]


def etape(numero, titre, fait, pourquoi, resultat):
    """Bloc standard : ce qu'on a fait / pourquoi / résultat."""
    # le titre reste sur la même page que le début de l'étape
    bloc = [KeepTogether([P(f"Étape {numero} : {titre}", "h1"), P("<b>Ce qu'on a fait</b>", "h2")]
                         + puces(*fait))]
    if pourquoi:
        bloc += [P("<b>Pourquoi</b>", "h2")] + puces(*pourquoi)
    bloc += [P("<b>Résultat</b>", "h2")] + puces(*resultat)
    return bloc


def pied(canvas, doc):
    canvas.saveState()
    canvas.setFont(POLICE["normal"], 7.5)
    canvas.setFillColor(GRIS)
    canvas.drawString(18 * mm, 10 * mm, "Projet matière - Traitement du signal - DIC1 GIT, EPT - Compte rendu du travail")
    canvas.drawRightString(A4[0] - 18 * mm, 10 * mm, f"Page {doc.page}")
    canvas.restoreState()


def contenu():
    E = []
    E += [P("Ce qui a été fait, expliqué simplement", "titre"),
          P(f"Commande vocale d'une lampe en wolof, français et pulaar · étapes 4 à 12 · {DATE}", "sous")]

    # ---------------------------------------------------------------- résumé
    E += encadre("<b>En une phrase.</b> La lampe reconnaît ses 6 commandes à <b>95 %</b> sans bruit ; "
                 "un nettoyage du bruit fait passer la précision à 10 dB de bruit de <b>53-68 %</b> à "
                 "<b>85-89 %</b> ; un seuil de confiance l'empêche de réagir aux silences (0 % accepté) et "
                 "presque toujours aux mots inconnus ; ajouter sa propre voix aide un peu dans le bruit. "
                 "Tout est écrit en Python, vérifié, et chaque réglage a été choisi sans regarder le test.")
    E += [P("Les chiffres à retenir", "h1")]
    E += tableau([
        ["Question", "Réponse", "Où"],
        ["Précision sans bruit (6 mots, voix inconnue)", "95,1 % [90,2 ; 97,6] (hasard : 17 %)", "étape 7"],
        ["Précision sur l'action (allumer ou éteindre)", "96,5 % (hasard : 50 %)", "étape 7"],
        ["Bruit moyen (10 dB), sans puis avec nettoyage", "53-84 % → 84-89 % selon le bruit", "étape 8"],
        ["Silences pris pour une commande", "0 % (avec le seuil de confiance)", "étape 9"],
        ["Mots inconnus pris pour une commande", "3 sur 40 = 7,5 % (« aller », « gnam »)", "étape 9"],
        ["Vraies commandes ignorées à cause du seuil", "19,7 % (voix inconnue), 8,5 % (enrôlée)", "étape 9"],
        ["Enrôlement : sa voix + le corpus", "+2 à 3 points dans le bruit (significatif)", "étape 10"],
        ["Tout le système de bout en bout", "14 vérifications sur 14, 20 à 60 ms par commande", "étape 11"],
        ["HMM-GMM / réseau de neurones contre DTW", "HMM = DTW sans bruit, meilleur dans le bruit blanc ; "
                                                    "réseau moins bon (trop peu d'exemples)", "étape 12"],
    ], [0.42, 0.43, 0.15])
    E += [P("Les crochets [ ; ] donnent l'intervalle de confiance à 95 % : avec seulement 142 fichiers de "
            "test, un chiffre peut varier de quelques points selon les fichiers tirés.")]

    # ---------------------------------------------------------------- point de départ
    E += [P("1. Le point de départ", "h1")]
    E += puces(
        "<b>Les données.</b> 8 personnes (L01 à L08) ont chacune enregistré 56 fichiers : 6 commandes × 8 "
        "répétitions, 3 silences, 5 mots inconnus, soit <b>448 fichiers</b> de 2 s en 16 kHz. Les 6 "
        "commandes : <i>allume_toi, takkal, Houbbu</i> (allumer) et <i>eteint_toi, fayal, gnif</i> (éteindre).",
        "<b>Passage de MATLAB à Python.</b> La licence d'essai MATLAB expirait. L'énoncé autorise Python. "
        "Le code du mini-projet a été traduit ligne à ligne, puis vérifié (voir étape 7).",
        "<b>Outils.</b> numpy et scipy (calcul, FFT), pandas (tables), scikit-learn (GMM, réseau de neurones), "
        "numba (DTW rapide), matplotlib (figures), sounddevice (micro). Liste dans <i>requirements.txt</i>.",
        "<b>Organisation.</b> Tout le code est dans <i>python/</i>, les réglages dans un seul fichier "
        "(<i>config.py</i>), les résultats et figures dans <i>resultats/</i>. Les enregistrements restent "
        "hors du dépôt GitHub (confidentialité).")

    E += [P("2. La chaîne complète, du son à la lampe", "h1")]
    E += tableau([
        ["", "Étape", "Ce qu'elle fait"],
        ["1", "Micro ou fichier", "2 s de son à 16 kHz"],
        ["2", "Nettoyage (si besoin)", "Si le bruit est fort (SNR estimé < 15 dB), on le retire par soustraction spectrale"],
        ["3", "Détection de parole", "On garde seulement la partie où quelqu'un parle"],
        ["4", "Caractéristiques", "39 nombres toutes les 10 ms : 13 MFCC + leurs variations (deltas), normalisés"],
        ["5", "Comparaison (DTW)", "On compare le mot à chaque enregistrement de référence, en tolérant les différences de vitesse"],
        ["6", "Décision", "Référence la plus proche = commande reconnue ; si même elle est trop loin : ne rien faire"],
        ["7", "Lampe", "allumer, éteindre, ou rien"],
    ], [0.05, 0.25, 0.70])
    E += [P("Tout cela tient dans un seul objet, <i>Reconnaisseur</i> (<i>python/reconnaisseur.py</i>), "
            "que l'écran de contrôle de l'étape 13 pourra utiliser directement.")]

    # ---------------------------------------------------------------- règle d'or
    E += [P("3. La règle d'or : ne jamais régler sur le test", "h1")]
    E += [P("Si on choisit un réglage en regardant les résultats du test, puis qu'on annonce ces mêmes "
            "résultats, on triche sans le vouloir : c'est comme donner le sujet de l'examen la veille. "
            "Tous les réglages ont donc été choisis sur d'autres données :")]
    E += tableau([
        ["Réglage", "Choisi sur", "Mesuré sur (test)"],
        ["Nettoyage : α, β, seuil de 15 dB", "répétitions 1 à 5 ; bruits rose et vélo", "répétitions 6 à 8 ; 4 autres bruits"],
        ["Seuil de confiance", "répétitions 1 à 5 ; « bonjour », « nieuweul », silence 1",
         "répétitions 6 à 8 ; « aller », « demal », « gnam », silences 2 et 3"],
        ["HMM, réseau de neurones", "fixés à l'avance (valeurs du mini-projet)", "répétitions 6 à 8"],
    ], [0.30, 0.37, 0.33])
    E += [P("Et une personne n'est jamais à la fois dans les références et dans le test « voix inconnue ».")]

    # ---------------------------------------------------------------- étapes
    E += etape(4, "contrôle des enregistrements", [
        "Corrigé <i>metadonnees.csv</i> : une ligne décalée et trois écritures de « thinkpad ».",
        "Programme d'écoute (<i>controle_ecoute.py</i>) : un contrôle automatique repère 32 fichiers "
        "suspects (mot coupé, trop faible, son dans un silence), puis on les écoute un par un.",
    ], None, [
        "28 bons, 1 refait (un silence qui contenait un son), <b>3 mauvais</b> (chez L05), écartés des mesures.",
    ])
    E += etape(5, "les règles d'évaluation", [
        "<b>Voix inconnue</b> : la lampe n'a jamais entendu la personne testée. On apprend sur 7 personnes, "
        "on teste sur la 8e, et chacun passe à son tour (8 tours).",
        "<b>Voix enrôlée</b> : la personne a d'abord enregistré ses répétitions 1 à 5 ; on la teste sur ses "
        "répétitions 6 à 8.",
        "Les deux cas sont testés sur <b>les mêmes fichiers</b> (répétitions 6 à 8) : la comparaison est juste.",
    ], None, ["Codé une seule fois (<i>donnees.py</i>) et vérifié automatiquement sur les 8 tours."])

    E += etape(6, "fabriquer les sons bruités", [
        "4 bruits : blanc, robinet, vaisselle, ventilateur (téléchargé sur Freesound).",
        "6 niveaux : sans bruit, 30, 20, 10, 5 et 0 dB. À 0 dB, le bruit est aussi fort que la voix.",
        "Le bruit n'est ajouté qu'aux fichiers à reconnaître, jamais aux références.",
    ], [
        "<b>Amélioration par rapport au mini-projet</b> : le niveau de bruit est calculé par rapport à la "
        "<b>parole</b>, pas à tout le fichier. Le mot n'occupe que 30 % des 2 s : l'ancienne méthode se "
        "trompait de 5 dB en moyenne (« 10 dB » valait en fait 15 dB sur le mot).",
    ], ["Écart entre le niveau demandé et le niveau obtenu : pratiquement nul (4 × 10<super>-15</super> dB)."])
    E += figure("etape6_bruit.png", "Un mot sans bruit puis avec le bruit de vaisselle à 20, 10 et 0 dB : "
                "les bandes de la voix (en bas) disparaissent peu à peu dans le bruit.")

    E += etape(7, "reprendre la base du mini-projet", [
        "Traduit en Python : détection de parole, MFCC, deltas, normalisation (CMVN), DTW.",
        "Vérifié : MFCC comparés à ceux de la bibliothèque librosa (corrélation de 0,98 à 1,00) ; DTW "
        "testée sur les petits exemples du mini-projet (mêmes résultats exacts).",
    ], None, [
        "Sans bruit : <b>95,1 %</b> sur le mot (voix inconnue), 94,4 % (voix enrôlée). Bien mieux que les 57 % "
        "du mini-projet : nos 6 mots sont très différents et tout le monde a été enregistré pareil.",
        "Avec bruit : bon jusqu'à 20 dB, puis effondrement : 53 à 84 % à 10 dB, 22 à 39 % à 0 dB.",
        "Conclusion : <b>le vrai problème, c'est le bruit</b>.",
    ])
    E += figure("etape7_confusion.png", "Matrices de confusion sans bruit : chaque ligne est le mot dit, chaque "
                "colonne le mot reconnu ; la diagonale = bonnes réponses.", 0.92)

    E += etape(8, "nettoyer le bruit", [
        "<b>Soustraction spectrale</b> : on mesure le bruit pendant les moments sans parole, puis on le retire "
        "à chaque fréquence. Deux réglages : α (combien on retire) = 2 et β (on ne descend jamais à zéro) = 0,05.",
        "Réglés sur la validation : 57 % → 86 % de précision moyenne dans le bruit.",
    ], [
        "<b>Problème découvert</b> : nettoyer un son déjà propre l'abîme (95 % → 72 % au premier essai). "
        "<b>Solution</b> : le programme estime d'abord le niveau de bruit et ne nettoie que s'il est fort "
        "(SNR estimé sous 15 dB). Ce seuil a été choisi sur la validation, parmi 4 idées essayées.",
    ], [
        "Sans bruit : inchangé (95,1 %).",
        "À 10 dB : blanc 53 → <b>86 %</b>, robinet 59 → <b>89 %</b>, vaisselle 68 → <b>85 %</b>.",
        "À 5 dB : blanc 37 → <b>73 %</b>, robinet 35 → <b>75 %</b>, ventilateur 56 → <b>82 %</b>.",
        "Limite : le ventilateur qui pivote (bruit qui change sans arrêt) ; en voix enrôlée à 10 dB, le "
        "nettoyage fait même perdre 20 points.",
    ])
    E += figure("etape8_avant_apres.png", "Précision selon le niveau de bruit, avant (tirets) et après "
                "nettoyage (traits pleins). En haut : le mot ; en bas : l'action.")

    E += etape(9, "« ne rien faire » quand on n'est pas sûr", [
        "Après la comparaison, on regarde la distance au mot le plus proche. Si elle dépasse un seuil, la "
        "lampe ne fait rien.",
        "Deux mesures de doute comparées ; la plus simple (la distance) a gagné.",
    ], [
        "Sans seuil, la lampe choisit toujours une commande : elle réagissait à 100 % des silences et des "
        "mots inconnus.",
    ], [
        "Silences acceptés : <b>0 %</b>. Mots inconnus acceptés : 3 sur 40 (« aller » pris pour « fayal », "
        "« gnam » pour « gnif » ou « fayal » : des sons proches).",
        "Le prix : 19,7 % de vraies commandes ignorées en voix inconnue (8,5 % en voix enrôlée).",
        "Dans le bruit fort (0 dB), la lampe faisait le contraire de ce qu'on demandait 1 fois sur 3 ; avec le "
        "seuil, <b>plus jamais</b> : elle préfère ne rien faire.",
    ])
    E += figure("etape9_bruit.png", "Ce que fait la lampe dans le bruit, sans seuil (barre de gauche) et avec "
                "seuil (barre de droite) : vert = ce qu'on veut, rouge = le contraire, gris = rien.")

    E += etape(10, "s'adapter à la voix de l'utilisateur", [
        "Programme d'enrôlement (<i>enrolement.py</i>) : l'utilisateur dit 5 fois chaque commande au micro "
        "(30 enregistrements, chacun vérifié).",
        "Trois façons comparées sur les mêmes fichiers : <b>voix inconnue</b> (seulement les autres), "
        "<b>voix enrôlée seule</b> (seulement l'utilisateur), <b>mixte</b> (les deux).",
    ], None, [
        "Sans bruit : 95,1 %, 93,7 % et 95,8 % : pas de différence significative.",
        "Dans le bruit : la version <b>mixte</b> gagne 2 à 3 points sur la voix inconnue, et c'est "
        "significatif (sur 69 essais où elles diffèrent, la mixte a raison 62 fois). La voix enrôlée seule "
        "fait moins bien : 5 exemples par mot, c'est trop peu.",
        "Retenu pour la démo : l'utilisateur <b>ajoute</b> sa voix au corpus.",
    ])
    E += figure("etape10_enrolement.png", "Précision selon le bruit pour les trois façons de choisir les "
                "références (moyenne des 4 bruits).", 0.62)

    E += etape(11, "point de contrôle", [
        "Script <i>verifier_tout.py</i> : il vérifie chaque module, puis fait passer au système complet des "
        "commandes d'une personne jamais vue, avec et sans bruit, un silence, un mot inconnu, puis avec "
        "enrôlement.",
    ], None, [
        "<b>14 vérifications sur 14</b> ; 5 réponses justes, 2 refus prudents, aucune action fausse.",
        "Temps de calcul : 20 à 60 ms par commande. Décision : on garde tout et on passe à la démo.",
    ])

    E += etape(12, "comparer avec des méthodes plus modernes", [
        "<b>HMM-GMM</b> (traduit du mini-projet) et <b>petit réseau de neurones</b>, comparés à la DTW.",
        "Les trois apprennent sur <b>exactement les mêmes exemples</b> (56 par mot) : c'est le test « à "
        "nombre d'exemples égal » qui n'avait pas abouti dans le mini-projet.",
    ], None, [
        "Sans bruit : DTW 95,1 %, HMM-GMM 93,0 % (différence non significative), réseau 83,1 %.",
        "Avec bruit : le HMM-GMM résiste mieux au bruit blanc et au robinet (10 dB : 98,6 % contre 85,9 %).",
        "Le réseau de neurones est moins bon : 56 exemples par mot, c'est trop peu pour lui.",
    ])
    E += figure("etape12_modeles.png", "Précision des trois méthodes, sans bruit et avec bruit (traits : "
                "intervalle de confiance à 95 %).")
    E += tableau([
        ["Méthode", "Apprentissage", "Reconnaissance d'un mot", "Taille du modèle"],
        ["DTW", "aucun", "≈ 57 ms", "garde toutes les références (756 000 valeurs)"],
        ["HMM-GMM", "≈ 25 s", "≈ 22 ms", "11 400 paramètres"],
        ["Réseau de neurones", "≈ 0,5 s", "< 1 ms", "50 000 paramètres"],
    ], [0.22, 0.18, 0.25, 0.35])

    # ---------------------------------------------------------------- limites
    E += [P("4. Les limites à écrire honnêtement", "h1")]
    E += puces(
        "Seulement 8 personnes, toutes du même groupe, enregistrées avec le même ordinateur dans la même "
        "pièce : une « voix inconnue » n'est pas si inconnue. Les chiffres ne valent que pour ce type de locuteurs.",
        "Peu de fichiers de test (142 commandes, 40 faux mots) : les intervalles de confiance sont larges.",
        "La détection de parole se trompe parfois quand un petit bruit précède le mot.",
        "Le nettoyage marche mal sur un bruit qui change sans arrêt (ventilateur qui pivote).",
        "Le seuil de confiance ignore une vraie commande sur cinq en voix inconnue : il faut parfois répéter.",
        "Les six mots n'ont pas encore été validés par des locuteurs natifs ; « gnif » n'a qu'une syllabe.",
        "Le bruit est ajouté par ordinateur ; seule la démo en direct (étape 14) dira ce que donne un vrai bruit.")

    # ---------------------------------------------------------------- relancer
    E += [P("5. Pour tout relancer", "h1")]
    E += [P("Depuis le dossier <i>python/</i>, après <i>pip install -r requirements.txt</i> :")]
    E += tableau([
        ["Commande", "Ce qu'elle fait", "Durée"],
        ["python verifier_tout.py", "vérifie tout le système de bout en bout", "≈ 5 s"],
        ["python exp_avant.py", "étape 7 : tableau « avant »", "≈ 40 s"],
        ["python exp_nettoyage.py", "étape 8 : avant / après nettoyage (--reglage : refait le réglage)", "≈ 40 s"],
        ["python exp_rejet.py", "étape 9 : fausses alarmes (--reglage : refait le réglage)", "≈ 45 s"],
        ["python exp_enrolement.py", "étape 10 : voix inconnue, enrôlée, mixte", "≈ 1 min"],
        ["python exp_modeles.py", "étape 12 : DTW, HMM-GMM, réseau de neurones", "≈ 1 min"],
        ["python controle_ecoute.py", "écouter et juger les fichiers douteux", "à la main"],
        ["python enrolement.py nom", "enrôler un utilisateur au micro", "≈ 3 min"],
    ], [0.32, 0.53, 0.15])

    E += [P("6. Ce qui reste à faire", "h1")]
    E += puces(
        "<b>Étape 13</b> : l'écran de contrôle (enregistrer, charger un fichier, choisir le bruit, voir le "
        "signal, le mot, la langue, la confiance, la lampe qui s'allume, l'enrôlement).",
        "<b>Étape 14</b> : la démo en direct au micro, dans une vraie salle.",
        "<b>Étapes 16 à 24</b> : geler le code, refaire les mesures finales, figures, rapport, présentation, "
        "vidéo, rangement du dépôt, répétition.",
        "Faire réenregistrer par L05 ses 3 fichiers jugés mauvais ; valider les mots avec des locuteurs natifs.")
    return E


def main():
    doc = SimpleDocTemplate(str(SORTIE), pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm,
                            topMargin=16 * mm, bottomMargin=18 * mm,
                            title="Compte rendu du travail - Projet matière",
                            author="Groupe projet traitement du signal")
    doc.build(contenu(), onFirstPage=pied, onLaterPages=pied)
    print(f"Écrit : {SORTIE}")


if __name__ == "__main__":
    main()
