"""Génère fiche_etapes_projet_matiere.pdf (feuille de route du projet matière).

    python sources/fiche_etapes.py

Pour mettre la fiche à jour : modifier DECISIONS, PHASES ou CONTROLE ci-dessous,
puis relancer le script. Le PDF est écrit à la racine de projet-matiere/.
"""
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (KeepTogether, Paragraph, SimpleDocTemplate,
                                Spacer, Table, TableStyle)

from polices import POLICE

SORTIE = Path(__file__).resolve().parent.parent / "fiche_etapes_projet_matiere.pdf"
VERSION = "14 décembre 2026"

BLEU_NUIT = colors.HexColor("#1f3a5f")
GRIS_TEXTE = colors.HexColor("#555555")
FOND_ETAPE = colors.HexColor("#f4f7fa")
FOND_ENCADRE = colors.HexColor("#eef3f8")
STATUTS = {  # statut : (couleur du texte, couleur du filet à gauche)
    "FAIT": colors.HexColor("#2e7d32"),
    "EN COURS": colors.HexColor("#e08a00"),
    "À FAIRE": colors.HexColor("#5b6b7a"),
    "OPTION": colors.HexColor("#1f7a8c"),
}

# ----------------------------------------------------------------- contenu
DECISIONS = [
    ("Appareil commandé", "Une lampe, simulée à l'écran. Vraie lampe (carte ESP32 ou Raspberry Pi) en option."),
    ("Langues", "Wolof, français, pulaar."),
    ("Commandes", "Deux commandes, « allume » et « éteint », dans chaque langue : 6 mots."),
    ("Mots enregistrés", "Allume : allume_toi (FR), takkal (WO), Houbbu (PU). Éteint : eteint_toi (FR), "
                         "fayal (WO), gnif (PU). Orthographe et prononciation à faire confirmer par des "
                         "locuteurs natifs."),
    ("Classes en plus", "« silence » (ne rien dire) et « inconnu » (mots hors vocabulaire, dans les trois langues)."),
    ("Corpus", "<b>8 volontaires</b> × 56 fichiers = <b>448 fichiers</b> (6 mots × 8 répétitions, 3 silences, "
               "5 mots inconnus). Prévu : 10 volontaires ; deux personnes peuvent encore être ajoutées."),
    ("Format et nommage", "WAV, 16 kHz, mono, 16 bits, 2 s. Exemple : L01_on_wo_03.wav. Table metadonnees.csv."),
    ("Règle d'évaluation", "Voix inconnue : validation croisée par locuteur. Voix enrôlée : répétitions 1 à 5 = "
                           "références, 6 à 8 = test."),
    ("Mesures", "Précision sur le mot (hasard : 17 %) et sur l'action (hasard : 50 %), par langue, avec "
                "intervalle de confiance : environ ± 4 points sur les 384 fichiers de la validation croisée, "
                "± 7 sur les 144 fichiers de test enrôlé (à 80 % de réussite)."),
    ("Outils", "<b>Python</b> (numpy, scipy, pandas, scikit-learn, matplotlib, sounddevice ; interface PySide6, à "
               "confirmer) à la place de MATLAB, dont la licence d'essai a expiré. Les scripts MATLAB "
               "enregistrerSession.m et chargerCommandes.m ont servi à l'enregistrement. Dépôt GitHub privé "
               "pour le code ; les enregistrements restent hors du dépôt, dans un dossier partagé."),
]

# Chaque étape : (numéro, titre, statut, [points], résultat, responsable)
PHASES = [
    ("Phase 0 : Lancement", [
        (1, "Fixer le projet", "FAIT", [
            "Appareil, langues, commandes et classes choisis (voir « Décisions du groupe »).",
            "Reste à faire valider les six mots par des locuteurs natifs, dont « gnif » qui ne compte qu'une "
            "syllabe alors que le protocole en demande au moins deux.",
            "Faire valider le sujet par le professeur si ce n'est pas encore fait.",
            "Décision du 14 décembre : le code est écrit en Python (l'énoncé autorise MATLAB et/ou Python).",
        ], "choix arrêtés et fiche d'une page.", "tous."),
        (2, "Organiser le travail", "EN COURS", [
            "Dépôt GitHub privé créé et premier commit fait, avec un .gitignore qui exclut donnees/ et les "
            "fichiers audio. À vérifier : aucun .wav sur la page du dépôt.",
            "Inviter les deux autres membres (Settings, Collaborators), puis chacun accepte l'invitation, "
            "configure son adresse noreply, clone le dépôt et crée son jeton d'accès.",
            "Chacun installe l'environnement Python (fichier requirements.txt à venir).",
            "Se répartir les parties du rapport.",
        ], "trois membres avec accès au dépôt et un environnement Python qui fonctionne, répartition écrite.", "C."),
    ]),
    ("Phase 1 : Les données", [
        (3, "Préparer l'enregistrement", "FAIT", [
            "Protocole d'enregistrement et texte de consentement rédigés (Protocole_et_consentement.pdf).",
            "Scripts MATLAB : enregistrerSession.m (session guidée, nommage automatique, contrôle du niveau) "
            "et chargerCommandes.m (chargement en table).",
        ], "protocole, consentement et scripts prêts.", "A."),
        (4, "Enregistrer les voix", "FAIT", [
            "8 locuteurs enregistrés (L01 à L08), 56 fichiers chacun : 448 fichiers, tous en 16 kHz, mono, "
            "16 bits, 2 s. Tous les mots et toutes les langues sont présents pour chaque locuteur.",
            "metadonnees.csv corrigé le 14 décembre (colonne appareil : une ligne décalée, trois écritures de "
            "thinkpad). L'original est gardé dans metadonnees_original.csv.",
            "Reste à écouter une trentaine de fichiers signalés par un contrôle automatique de l'énergie : mots "
            "peut-être coupés au début ou à la fin des 2 s (par exemple L01_on_fr_03, L02_on_pu_07, "
            "L05_off_fr_01), fichier presque muet (L05_off_wo_04), « gnif » très faibles chez L08, son "
            "dans L07_silence_02. Réenregistrer ceux qui sont vraiment mauvais.",
            "Les deux locuteurs manquants (L09, L10) sont facultatifs : à ajouter seulement si le temps le permet.",
            "Copier les enregistrements dans le dossier partagé, avec une sauvegarde. Jamais dans le dépôt GitHub.",
        ], "corpus de 8 locuteurs, 448 fichiers, tableau metadonnees.csv propre.", "A, avec l'aide de tous."),
        (5, "Définir les découpages d'évaluation", "FAIT", [
            "Voix inconnue : validation croisée par locuteur. On apprend sur tous les locuteurs sauf un et on "
            "teste sur celui-là (8 tours). Une personne n'est jamais à la fois dans l'apprentissage et dans le test.",
            "Voix enrôlée : répétitions 1 à 5 d'une personne comme références, répétitions 6 à 8 comme test.",
            "Utiliser les mêmes fichiers de test (répétitions 6 à 8) pour comparer les deux cas.",
            "Codé dans python/config.py et python/donnees.py ; python donnees.py vérifie automatiquement les "
            "règles sur les 8 plis. Par pli : 336 fichiers d'apprentissage (les 7 autres locuteurs, "
            "répétitions 1 à 8), 18 de test. Total testé : 144 fichiers (rép. 6 à 8) ou 384 (toutes).",
        ], "règles d'évaluation écrites et codées une fois, partagées par tout le groupe.", "C."),
        (6, "Préparer les sons bruités", "FAIT", [
            "python/bruit.py fabrique à la demande, à l'identique à chaque fois, la version bruitée d'un "
            "fichier : SNR de 30, 20, 10, 5 et 0 dB ; niveaux nommés léger (20 dB), moyen (10 dB), fort (0 dB).",
            "Bruits : blanc et robinet du mini-projet, plus deux bruits de maison : vaisselle (Speech Commands) "
            "et ventilateur pivotant (Freesound). Tous dans donnees/bruits/, sources dans LISEZMOI.txt.",
            "Amélioration par rapport au mini-projet : le SNR est mesuré sur la parole seule. Sur tout le clip, "
            "il était sous-estimé de 5 dB en moyenne (de 0 à 10 dB selon le fichier), car le mot n'occupe "
            "qu'environ 30 % des 2 s. Vérifié : écart au SNR demandé inférieur à 1e-14 dB.",
            "Même extrait de bruit pour un fichier à tous les niveaux : seul le volume change.",
            "Références toujours propres : le bruit n'est ajouté qu'aux fichiers à reconnaître.",
            "Reste à faire : compléter la source du ventilateur (auteur, lien, licence) dans "
            "donnees/bruits/LISEZMOI.txt. Option : enregistrer un bruit réel avec notre micro "
            "(python enregistrer_bruit.py marche), plus proche des conditions de la démo.",
        ], "jeux de test bruités prêts, exemples à écouter et figure dans resultats/.", "C."),
    ]),
    ("Phase 2 : Le son et la reconnaissance", [
        (7, "Reprendre la base existante en Python", "FAIT", [
            "Chaîne du mini-projet traduite en Python et vérifiée : caracteristiques.py (VAD, MFCC, deltas, "
            "CMVN ; MFCC corrélés à plus de 0,97 avec librosa une fois les trames alignées), dtw.py (mêmes "
            "résultats que le mini-projet sur les séquences jouets), evaluation.py (mot, action, langue, "
            "intervalle de Wilson). Mesures : python exp_avant.py (40 s).",
            "Signal propre, répétitions 6 à 8 (142 essais, 3 fichiers jugés mauvais écartés) : voix inconnue "
            "95,1 % sur le mot [90,2 ; 97,6], 96,5 % sur l'action ; voix enrôlée 94,4 % et 97,2 %.",
            "Bruit : au-dessus de 20 dB, rien ne change ; à 10 dB, 53 à 84 % sur le mot selon le bruit ; "
            "à 0 dB, 22 à 39 % (hasard : 17 %). Le bruit blanc est le plus gênant, le ventilateur le moins.",
            "Constat : sur signal propre, la voix enrôlée ne fait pas mieux que la voix inconnue (5 références "
            "par mot contre 56, et des locuteurs proches : même groupe, même micro, même pièce). C'est le "
            "bruit qui fait chuter la reconnaissance : priorité à l'étape 8.",
            "Défaut connu de la VAD : un petit bruit avant le mot peut avancer le début détecté.",
        ], "chaîne Python vérifiée et premier tableau « avant » (resultats/etape7_*).", "B."),
        (8, "Nettoyer le bruit", "FAIT", [
            "Soustraction spectrale (python/nettoyage.py) : spectre du bruit estimé sur les 20 % de trames les "
            "plus faibles, |S|² = max(|Y|² - α N, β N). α = 2 et β = 0,05 réglés sur la validation "
            "(répétitions 1 à 5, bruits rose et vélo jamais utilisés au test) : 85,6 % contre 57,4 % sans nettoyage.",
            "Nettoyer un signal propre l'abîmait (95 % -> 72 % au premier essai) : on ne nettoie que si le SNR "
            "estimé est sous 15 dB, seuil choisi en validation (resultats/etape8_variantes.txt). Variantes "
            "écartées : nettoyer toujours, α adaptatif de Berouti, seuil de VAD lié au maximum.",
            "Test (voix inconnue, mot) : propre inchangé (95,1 %) ; à 10 dB, 53 -> 86 % (blanc), 59 -> 89 % "
            "(robinet), 68 -> 85 % (vaisselle) ; à 5 dB, 37 -> 73 %, 35 -> 75 %, 44 -> 67 %.",
            "Limite : ventilateur pivotant (bruit non stationnaire). Gain net en voix inconnue à 0 et 5 dB, "
            "mais perte en voix enrôlée à 10 dB (84 -> 64 %) : le spectre du bruit, supposé constant, est faux "
            "quand le ventilateur se tourne vers le micro.",
        ], "courbes avant/après (resultats/etape8_avant_apres.png) et tableau etape8_apres.csv.", "A."),
        (9, "Gérer le « ne rien faire »", "FAIT", [
            "python/confiance.py et exp_rejet.py. Doute = distance DTW au plus proche voisin (préférée au "
            "rapport d'hésitation on/off en réglage : erreur équilibrée 7,6 % contre 12,6 %). Au-dessus du "
            "seuil, la lampe ne fait rien. Un seuil par mode (voix inconnue 3,38 ; voix enrôlée 3,44).",
            "Partage réglage / test : répétitions 1 à 5, « bonjour », « nieuweul », silence 1 / répétitions "
            "6 à 8, « aller », « demal », « gnam », silences 2 et 3.",
            "Test sans bruit : fausses alarmes 7,5 % [2,6 ; 19,9] en voix inconnue (3 sur 40 ; aucun silence "
            "accepté), 10 % en voix enrôlée ; prix à payer : 19,7 % de vraies commandes ignorées en voix "
            "inconnue, 8,5 % en voix enrôlée. Sans seuil, 100 % de fausses alarmes.",
            "Faux mots acceptés : « aller » et « gnam » pris pour « fayal » ou « gnif » (sons proches : -al, gn-).",
            "Avec bruit : le seuil supprime presque toutes les actions fausses (à 0 dB : 33 % -> 0 %), mais la "
            "lampe ignore alors beaucoup de vraies commandes (à 10 dB, 44 à 61 % d'actions justes, le reste rien).",
        ], "taux de fausses alarmes, seuils retenus, figures etape9_compromis.png et etape9_bruit.png.", "B."),
        (10, "Adapter à la voix de l'utilisateur", "FAIT", [
            "python/enrolement.py : session guidée au micro, 5 répétitions des 6 mots (30 fichiers, contrôle "
            "de chaque prise), dans donnees/utilisateurs/. python/reconnaisseur.py : le système complet en un "
            "objet, avec les références du corpus, de l'utilisateur, ou les deux.",
            "Mesure (exp_enrolement.py), mêmes 142 fichiers de test : sans bruit, voix inconnue 95,1 %, voix "
            "enrôlée seule 93,7 %, mixte (corpus + enrôlement) 95,8 % ; différences non significatives (McNemar).",
            "Avec bruit (moyenne des 4 bruits) : la version mixte gagne 2 à 3 points sur la voix inconnue "
            "(10 dB : 85,9 -> 88,6 % ; 0 dB : 50,4 -> 53,3 %), différence significative (62 essais contre 7, "
            "p < 0,001). La voix enrôlée seule fait moins bien (5 références par mot seulement).",
            "Retenu pour la démo : mode mixte, l'utilisateur AJOUTE sa voix aux références du corpus.",
        ], "chiffres « voix inconnue », « voix enrôlée » et « mixte » avec intervalles (etape10_*).", "B."),
        (11, "Point de contrôle", "FAIT", [
            "python verifier_tout.py : cas tests des modules, système complet sur un locuteur jamais vu (sans "
            "bruit, robinet à 10 dB, silence, mot inconnu), puis avec enrôlement : 14 vérifications sur 14.",
            "Sur ces essais : 5 justes, 2 refusés par prudence (la lampe ne fait rien), aucune action fausse.",
            "Temps de calcul : environ 20 à 60 ms par commande selon la charge, pour 2 s de son et environ "
            "360 références ; 6 Mo de caractéristiques en mémoire.",
            "Décision : tout fonctionne de bout en bout, on garde l'étape 10 et on passe à la démonstration.",
        ], "décision claire et notée.", "tous."),
        (12, "Comparer avec une méthode plus moderne", "FAIT", [
            "python/modeles.py et exp_modeles.py : HMM-GMM (6 états, 4 gaussiennes, traduit du mini-projet) et "
            "petit réseau de neurones (MLP, 64 neurones). Les trois méthodes apprennent sur LES MÊMES exemples "
            "(environ 56 par mot) : c'est le test à nombre d'exemples égal resté inachevé au mini-projet.",
            "Sans bruit : DTW 95,1 %, HMM-GMM 93,0 % (différence non significative), MLP 83,1 % (nettement "
            "moins bon : trop peu d'exemples pour un réseau de neurones).",
            "Avec bruit, le HMM-GMM résiste mieux au bruit blanc et au robinet (10 dB : 98,6 et 95,8 % contre "
            "85,9 et 88,7 % pour la DTW), autant pour la vaisselle et le ventilateur.",
            "Coût : DTW sans apprentissage mais garde toutes les références (756 000 valeurs) ; HMM-GMM 25 s "
            "d'apprentissage, 11 400 paramètres, 22 ms par mot ; MLP 0,5 s, 50 000 paramètres, moins de 1 ms.",
        ], "une ligne de plus dans le tableau comparatif (resultats/etape12_*).", "B."),
    ]),
    ("Phase 3 : La démonstration", [
        (13, "Construire l'écran de contrôle", "À FAIRE", [
            "Application de bureau en Python (PySide6 proposé, à confirmer par le groupe).",
            "Boutons : enregistrer, charger un fichier, choisir le bruit et son niveau, lancer la reconnaissance.",
            "Affichages : le signal, la partie détectée comme parole, le mot reconnu, sa langue et son niveau "
            "de confiance, puis l'action déduite (allumer ou éteindre).",
            "Zone d'enrôlement de l'utilisateur.",
            "La lampe simulée qui s'allume ou s'éteint.",
            "Affichage des deux précisions : sur le mot et sur l'action.",
        ], "une fenêtre qui couvre toutes les fonctionnalités, comme l'exige l'énoncé.",
            "C, avec A et B pour brancher leurs parties."),
        (14, "Parler en direct", "À FAIRE", [
            "Brancher le micro (python/micro.py choisit tout seul l'entrée qui capte vraiment du son : sous "
            "Linux, l'entrée par défaut peut être la prise casque vide) et tester dans la salle, avec du bruit "
            "réel autour.",
            "Noter les cas qui ratent pour les expliquer honnêtement dans le rapport.",
        ], "démo en direct fiable sur un scénario simple.", "C."),
        (15, "Relier une vraie lampe", "OPTION", [
            "Relier à une carte (ESP32 ou Raspberry Pi) et à une LED ou à un module relais adapté.",
            "Ne pas brancher de tension secteur sans encadrement : une LED suffit pour la démonstration.",
        ], "la même démo avec un objet réel.", "C."),
    ]),
    ("Phase 4 : Mesures finales", [
        (16, "Geler le code", "À FAIRE", [
            "À partir de ce moment, on ne change plus les méthodes, on mesure seulement.",
        ], "version figée du code.", "tous."),
        (17, "Refaire toutes les mesures proprement", "À FAIRE", [
            "Précision sur le mot et sur l'action, propre et à chaque niveau de bruit, avec les intervalles de confiance.",
            "Résultats par langue et confusions entre langues.",
            "Voix inconnue contre voix enrôlée.",
            "Fausses alarmes sur silence et mots inconnus.",
            "Temps de réponse et mémoire utilisée.",
        ], "tableau de synthèse présenté comme dans le premier rapport, en distinguant ce qui est mesuré "
           "de ce qui ne l'est pas.", "C."),
        (18, "Préparer les figures", "À FAIRE", [
            "Courbes de précision selon le bruit, matrices de confusion entre les 6 mots, comparaison avant/après.",
        ], "figures propres, légendées, avec leurs unités.", "C, avec A et B."),
    ]),
    ("Phase 5 : Les livrables", [
        (19, "Rédiger le rapport", "À FAIRE", [
            "Suivre les 7 points exigés pour la soutenance : contexte, signaux utilisés, notions de base, "
            "méthode et architecture, technologies, application pratique, bilan et perspectives.",
            "Chacun rédige la partie qu'il a réalisée, puis une personne relit tout pour harmoniser.",
            "Écrire les limites : tous les volontaires parlent les trois langues et ont sans doute des accents "
            "proches, donc les résultats « voix inconnue » ne valent que pour ce type de locuteurs. Corpus de "
            "8 personnes. Mots validés par un nombre limité de locuteurs natifs.",
            "Expliquer le passage de MATLAB à Python (partie technologies).",
            "Garder la démarche du premier rapport : mesuré, non mesuré, hypothèse non testée.",
        ], "rapport complet.", "tous."),
        (20, "Faire la présentation PowerPoint", "À FAIRE", [
            "Un message par diapositive, les 7 points de l'énoncé, les chiffres clés et une diapositive de démo.",
            "Répartir les passages à l'oral et les chronométrer.",
        ], "support prêt.", "tous."),
        (21, "Enregistrer la vidéo de démonstration", "À FAIRE", [
            "Montrer chaque fonctionnalité de l'écran de contrôle, dans l'ordre.",
            "Prévoir une prise de secours si le direct échoue à la soutenance.",
        ], "vidéo courte et claire.", "C."),
        (22, "Ranger le code", "À FAIRE", [
            "Code propre dans le dépôt GitHub privé, avec un fichier d'explication : comment installer "
            "l'environnement Python (requirements.txt) et lancer l'application.",
            "Vérifier que le dépôt ne contient aucun enregistrement ni table reliant un nom à un identifiant.",
            "Ajouter le lien du dépôt dans le rapport.",
        ], "code livrable.", "tous."),
    ]),
    ("Phase 6 : Avant la soutenance et après", [
        (23, "Répéter", "À FAIRE", [
            "Au moins une répétition complète, chronométrée, avec la démo.",
            "Préparer les questions probables : pourquoi ces choix, comment les chiffres ont été mesurés, "
            "quelles sont les limites.",
        ], "présentation maîtrisée.", "tous."),
        (24, "Déposer les documents et supprimer les enregistrements", "À FAIRE", [
            "Rapport et scripts à déposer sur la classe virtuelle au plus tard 2 jours après la soutenance.",
            "Après l'évaluation du projet : supprimer les enregistrements, comme promis dans le texte de consentement.",
        ], "livrables déposés, enregistrements supprimés.", "C."),
    ]),
]

# (coché ?, texte)
CONTROLE = [
    (False, "Les six mots sont validés par des locuteurs natifs"),
    (False, "Le corpus compte 8 locuteurs (10 si possible) et 56 fichiers chacun, metadonnees.csv est cohérent"),
    (False, "Les consentements signés sont conservés par le groupe"),
    (False, "Aucun enregistrement ni table nom-identifiant dans le dépôt GitHub"),
    (False, "La chaîne Python reproduit les vérifications du mini-projet"),
    (False, "Un tableau « avant / après » sur le bruit"),
    (False, "Résultats « voix inconnue » et « voix enrôlée » sur les mêmes fichiers de test"),
    (False, "Précision sur le mot et sur l'action, par langue, avec intervalles de confiance"),
    (False, "Un taux de fausses alarmes mesuré"),
    (False, "L'écran de contrôle couvre toutes les fonctionnalités"),
    (False, "Une démo en direct et une vidéo de secours"),
    (False, "Les limites sont écrites honnêtement dans le rapport"),
    (False, "Rapport, présentation, vidéo et code sont prêts"),
    (False, "Les enregistrements sont supprimés après l'évaluation"),
]

# ----------------------------------------------------------------- mise en page
S = {
    "titre": ParagraphStyle("titre", fontName=POLICE["gras"], fontSize=20, leading=24,
                            textColor=BLEU_NUIT, spaceAfter=4),
    "sous_titre": ParagraphStyle("sous_titre", fontName=POLICE["normal"], fontSize=11, leading=14,
                                 textColor=GRIS_TEXTE, spaceAfter=10),
    "texte": ParagraphStyle("texte", fontName=POLICE["normal"], fontSize=8.5, leading=11.5),
    "cle": ParagraphStyle("cle", fontName=POLICE["gras"], fontSize=8.5, leading=11.5, textColor=BLEU_NUIT),
    "h2": ParagraphStyle("h2", fontName=POLICE["gras"], fontSize=12, leading=15, textColor=BLEU_NUIT,
                         spaceBefore=10, spaceAfter=6),
    "phase": ParagraphStyle("phase", fontName=POLICE["gras"], fontSize=12, leading=15, textColor=colors.white),
    "etape": ParagraphStyle("etape", fontName=POLICE["gras"], fontSize=10, leading=13, textColor=BLEU_NUIT),
    "puce": ParagraphStyle("puce", fontName=POLICE["normal"], fontSize=8.5, leading=11.5, leftIndent=10,
                           bulletIndent=0, spaceAfter=1),
}
LARGEUR = A4[0] - 36 * mm


def statut_para(statut):
    return Paragraph(f'<font color="{STATUTS[statut].hexval()}"><b>{statut}</b></font>',
                     ParagraphStyle("s", fontName=POLICE["gras"], fontSize=8, alignment=2))


def carte_etape(num, titre, statut, points, resultat, resp):
    lignes = [[Paragraph(f"Étape {num}. {titre}", S["etape"]), statut_para(statut)]]
    for p in points:
        lignes.append([Paragraph(p, S["puce"], bulletText="•"), ""])
    lignes.append([Paragraph(f"<b>Résultat :</b> {resultat}", S["texte"]), ""])
    lignes.append([Paragraph(f"<b>Responsable :</b> {resp}", S["texte"]), ""])
    t = Table(lignes, colWidths=[LARGEUR - 30 * mm, 30 * mm])
    style = [
        ("BACKGROUND", (0, 0), (-1, -1), FOND_ETAPE),
        ("LINEBEFORE", (0, 0), (0, -1), 3, STATUTS[statut]),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("TOPPADDING", (0, 0), (-1, -1), 1),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 1),
        ("TOPPADDING", (0, 0), (-1, 0), 7),
        ("BOTTOMPADDING", (0, 0), (-1, 0), 4),
        ("BOTTOMPADDING", (0, -1), (-1, -1), 7),
    ]
    for i in range(1, len(lignes)):
        style.append(("SPAN", (0, i), (1, i)))
    t.setStyle(TableStyle(style))
    return [t, Spacer(1, 8)]


def bandeau_phase(titre):
    t = Table([[Paragraph(titre, S["phase"])]], colWidths=[LARGEUR])
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), BLEU_NUIT),
                           ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                           ("LEFTPADDING", (0, 0), (-1, -1), 8)]))
    return t


def pied_de_page(canvas, doc):
    canvas.saveState()
    canvas.setFont(POLICE["normal"], 7.5)
    canvas.setFillColor(GRIS_TEXTE)
    canvas.drawString(18 * mm, 10 * mm, "Projet matière - Traitement du signal - DIC1 GIT, EPT")
    canvas.drawRightString(A4[0] - 18 * mm, 10 * mm, f"Page {doc.page}")
    canvas.restoreState()


def construire():
    elements = [
        Paragraph("Feuille de route du projet matière", S["titre"]),
        Paragraph("Commande vocale d'une lampe en wolof, français et pulaar, robuste au bruit et adaptée "
                  "à la voix de l'utilisateur", S["sous_titre"]),
    ]
    legende = " ou ".join(f'<font color="{c.hexval()}"><b>{s}</b></font>' for s, c in STATUTS.items())
    encadre = Table([[Paragraph(
        f"<b>Version du {VERSION}</b>, mise à jour avec les décisions du groupe et l'état d'avancement. "
        f"Chaque étape porte un statut : {legende} (à faire si le temps le permet). Les statuts reposent "
        "sur ce qui a été fait jusqu'ici ; à corriger si besoin.<br/><br/>"
        "<b>Changements depuis la version précédente :</b> passage de MATLAB à Python pour le code ; corpus "
        "arrêté à 8 locuteurs (448 fichiers) ; enregistrements terminés, avec une écoute de contrôle à finir "
        "(étape 4) ; intervalles de confiance recalculés ; étapes 5 à 12 faites : SNR mesuré "
        "sur la parole, tableau « avant », nettoyage du bruit, seuil de confiance, enrôlement, point de "
        "contrôle, comparaison avec HMM-GMM et réseau de neurones.<br/><br/>"
        "<b>Rôles proposés :</b> A = son et nettoyage du bruit, B = reconnaissance, C = évaluation, écran de "
        "contrôle et coordination.", S["texte"])]], colWidths=[LARGEUR])
    encadre.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), FOND_ENCADRE),
                                 ("LINEBEFORE", (0, 0), (0, -1), 3, BLEU_NUIT),
                                 ("LEFTPADDING", (0, 0), (-1, -1), 10), ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                                 ("TOPPADDING", (0, 0), (-1, -1), 8), ("BOTTOMPADDING", (0, 0), (-1, -1), 8)]))
    elements += [encadre, Paragraph("Décisions du groupe", S["h2"])]

    t = Table([[Paragraph(k, S["cle"]), Paragraph(v, S["texte"])] for k, v in DECISIONS],
              colWidths=[32 * mm, LARGEUR - 32 * mm])
    t.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"),
                           ("LINEBELOW", (0, 0), (-1, -1), 0.4, colors.HexColor("#c8d3de")),
                           ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]))
    elements += [t, Spacer(1, 12)]

    for titre, etapes in PHASES:
        cartes = [carte_etape(*e) for e in etapes]
        # le bandeau reste sur la même page que la première étape de la phase
        elements.append(KeepTogether([bandeau_phase(titre), Spacer(1, 8)] + cartes[0]))
        elements += [KeepTogether(c) for c in cartes[1:]]

    elements.append(KeepTogether(
        [Paragraph("Liste de contrôle finale", S["h2"])]
        + [Paragraph(("[x]  " if fait else "[  ]  ") + txt, S["texte"]) for fait, txt in CONTROLE]))

    doc = SimpleDocTemplate(str(SORTIE), pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm,
                            topMargin=16 * mm, bottomMargin=18 * mm,
                            title="Feuille de route - Projet matière",
                            author="Groupe projet traitement du signal")
    doc.build(elements, onFirstPage=pied_de_page, onLaterPages=pied_de_page)
    print(f"Écrit : {SORTIE}")


if __name__ == "__main__":
    construire()
