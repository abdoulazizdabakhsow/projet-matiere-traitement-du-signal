"""Réglages communs à tout le projet (chemins, vocabulaire, protocole, chaîne de traitement).

Équivalent Python de configProjet.m du mini-projet : tous les réglages sont ici,
on ne les écrit jamais « en dur » ailleurs.

    from config import CFG
    print(CFG.mots)
"""
from dataclasses import dataclass, field
from pathlib import Path

RACINE_PROJET = Path(__file__).resolve().parent.parent   # dossier projet-matiere/


@dataclass(frozen=True)
class Config:
    # ------------------------------------------------------------------ chemins
    racine_donnees: Path = RACINE_PROJET / "donnees" / "commandes"
    dossier_resultats: Path = RACINE_PROJET / "resultats"
    # bruits de fond (Speech Commands + ceux enregistrés par le groupe), hors dépôt
    dossier_bruits: Path = RACINE_PROJET / "donnees" / "bruits"

    # ------------------------------------------------------------- vocabulaire
    concepts: tuple = ("on", "off")            # les deux actions
    langues: tuple = ("fr", "wo", "pu")        # français, wolof, pulaar
    # mot prononcé pour chaque commande (orthographe des noms de fichiers)
    mots: dict = field(default_factory=lambda: {
        "on_fr": "allume_toi", "on_wo": "takkal", "on_pu": "Houbbu",
        "off_fr": "eteint_toi", "off_wo": "fayal", "off_pu": "gnif",
    })
    classes_rejet: tuple = ("silence", "inconnu")   # la lampe ne doit pas réagir

    # --------------------------------------------------------------- protocole
    fs: int = 16000                 # fréquence d'échantillonnage (Hz)
    n_rep: int = 8                  # répétitions par mot et par locuteur
    reps_reference: tuple = (1, 2, 3, 4, 5)   # enrôlement et références
    reps_test: tuple = (6, 7, 8)              # test (mêmes fichiers pour les deux cas)
    fichiers_par_locuteur: int = 56           # 6 × 8 + 3 silences + 5 inconnus
    graine: int = 0                           # tirages aléatoires reproductibles

    # ------------------------------------------------------------------- bruit
    snrs: tuple = (float("inf"), 30, 20, 10, 5, 0)    # inf = signal propre (comme le mini-projet)
    # niveaux nommés pour l'écran de contrôle et le rapport (SNR en dB)
    niveaux_bruit: dict = field(default_factory=lambda: {"léger": 20, "moyen": 10, "fort": 0})
    # blanc et robinet comme au mini-projet + deux bruits de maison réalistes
    # (vaisselle ; ventilateur pivotant, Freesound) ; sources dans donnees/bruits/LISEZMOI.txt
    bruits: tuple = ("white_noise.wav", "running_tap.wav", "doing_the_dishes.wav", "ventilateur.wav")
    # Le SNR est mesuré sur la PAROLE, pas sur tout le clip (le mot n'occupe
    # qu'environ 30 % des 2 s) : on garde les trames à moins de 30 dB de la plus forte.
    snr_seuil_actif_db: float = 30

    # ---------------------------------- prétraitement et caractéristiques (A)
    alpha: float = 0.97             # préaccentuation
    duree_trame: float = 0.025      # 25 ms
    pas_trame: float = 0.010        # 10 ms
    fenetre: str = "hamming"
    nfft: int = 512
    n_filtres: int = 26             # filtres Mel
    n_coeffs: int = 13              # MFCC gardés
    vad_seuil_db: float = 12        # seuil VAD = bruit de fond + 12 dB
    vad_min_trames: int = 5         # détections de moins de 50 ms supprimées
    vad_marge: int = 2              # trames ajoutées de chaque côté du mot
    vad_plafond_db: object = None   # None = VAD du mini-projet ; sinon seuil au moins à E_max - plafond

    # ------------------------------------- nettoyage du bruit, étape 8 (A)
    # Soustraction spectrale : |S|² = max(|Y|² - α N, β N). α et β sont réglés par
    # exp_nettoyage.py --reglage sur des données qui ne servent PAS au test
    # (répétitions 1 à 5, bruits de validation ci-dessous), puis recopiés ici.
    # Réglage du 14/12/2026 (resultats/etape8_reglage.csv) : 85,6 % en validation contre
    # 57,4 % sans nettoyage ; plateau large (α = 4, β = 0,2 donne 85,3 %).
    ss_alpha: float = 2.0             # sur-soustraction
    ss_beta: float = 0.05             # plancher
    ss_quantile_bruit: float = 0.2    # 20 % des trames les plus faibles = bruit seul
    # On ne nettoie que si le SNR estimé est sous ce seuil : nettoyer un signal propre l'abîme.
    # Choisi en validation (resultats/etape8_variantes.txt) : 90,6 % en moyenne, contre 84,8 %
    # en nettoyant toujours et 74,3 % sans nettoyage.
    ss_seuil_snr_db: float = 15
    ss_nperseg: int = 512             # trames de 32 ms, recouvrement 75 %
    bruits_reglage: tuple = ("pink_noise.wav", "exercise_bike.wav")   # jamais utilisés au test
    snrs_reglage: tuple = (10, 5)

    # ------------------------------------------------------ reconnaissance (B)
    dtw_bande: float = float("inf")   # demi-largeur Sakoe-Chiba (inf = sans bande)
    k_voisins: int = 1                # 1 = plus proche voisin

    # ------------------------------------------- « ne rien faire », étape 9 (B)
    # Fichiers « inconnu » : le numéro est le mot (1 bonjour, 2 aller, 3 nieuweul, 4 demal, 5 gnam).
    # Réglage du seuil sur une partie des faux mots, mesure sur l'autre (3 langues au test).
    rejet_reps_inconnu_reglage: tuple = (1, 3)     # bonjour (fr), nieuweul (wo)
    rejet_reps_inconnu_test: tuple = (2, 4, 5)     # aller (fr), demal (wo), gnam (pu)
    rejet_reps_silence_reglage: tuple = (1,)
    rejet_reps_silence_test: tuple = (2, 3)
    # Mesure de doute et seuils, choisis par exp_rejet.py --reglage puis recopiés ici
    # (None = pas de seuil : la lampe accepte tout). Réglage du 14/12/2026 (etape9_reglage.csv) :
    # « distance » (erreur équilibrée 7,6 %) préférée au « rapport » (12,6 %).
    rejet_score: str = "distance"
    rejet_seuil_inconnue: object = 3.3779
    rejet_seuil_enrolee: object = 3.4362

    # ------------------------------------------------------------------ micro
    # "auto" : micro.py choisit l'entrée à 16 kHz qui capte vraiment du son
    # (sous Linux, « default » peut être la prise casque vide).
    # Pour forcer : numéro ou nom du périphérique (voir python micro.py).
    micro: object = "auto"
    duree_enregistrement: float = 2.0   # secondes, comme le corpus

    # ------------------------------------------------- propriétés calculées
    @property
    def commandes(self):
        """Les 6 commandes, dans l'ordre concept puis langue : on_fr, on_wo, ..."""
        return tuple(f"{c}_{l}" for c in self.concepts for l in self.langues)

    @property
    def n_trame(self):
        return round(self.duree_trame * self.fs)   # 400 échantillons

    @property
    def n_pas(self):
        return round(self.pas_trame * self.fs)     # 160 échantillons


CFG = Config()
