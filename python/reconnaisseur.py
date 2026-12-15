"""Le système complet, en un seul objet : signal -> commande reconnue -> action de la lampe.

Chaîne : nettoyer() (étape 8) -> pretraiter/extraire (VAD, MFCC...) -> DTW contre les
références -> doute (distance au plus proche voisin) -> décision (étape 9).

    from reconnaisseur import Reconnaisseur
    r = Reconnaisseur.depuis_corpus()                    # voix inconnue : tout le corpus
    r.ajouter_utilisateur("aziz")                        # + enrôlement (mode « mixte »)
    res = r.reconnaitre(x)                               # x : signal à 16 kHz
    print(res["action"])                                 # 'on', 'off' ou None (ne rien faire)

C'est cet objet qu'utilisent le point de contrôle (étape 11) et l'écran de contrôle (étape 13).
"""
import time

import numpy as np

from caracteristiques import extraire, pretraiter
from config import CFG
from confiance import decider, scores
from donnees import charger_commandes, lire_audio, mots_seulement, sans_mauvais
from dtw import distances_aux_references
from nettoyage import nettoyer, snr_estime


class Reconnaisseur:
    def __init__(self, seuil=CFG.rejet_seuil_inconnue):
        self.refs_F, self.refs_cmd, self.refs_origine = [], [], []
        self.seuil = seuil          # None : la lampe accepte tout

    # ---------------------------------------------------------- références
    def ajouter(self, x, commande, origine="corpus"):
        """Ajoute une référence (signal brut à 16 kHz) pour une des 6 commandes."""
        if commande not in CFG.commandes:
            raise ValueError(f"commande inconnue : {commande}")
        self.refs_F.append(extraire(nettoyer(x)))
        self.refs_cmd.append(commande)
        self.refs_origine.append(origine)

    @classmethod
    def depuis_corpus(cls, exclure_locuteur=None, seuil=CFG.rejet_seuil_inconnue):
        """Références = toutes les commandes du corpus (sauf un locuteur, pour tester sur lui)."""
        r = cls(seuil)
        M = mots_seulement(sans_mauvais(charger_commandes()))
        if exclure_locuteur:
            M = M[M.locuteur != exclure_locuteur]
        for c, cmd in zip(M.chemin, M.commande):
            r.ajouter(lire_audio(c), cmd, "corpus")
        return r

    def ajouter_utilisateur(self, nom):
        """Ajoute les références enregistrées par un utilisateur (enrolement.py)."""
        from enrolement import fichiers_utilisateur
        n = 0
        for cmd, chemin in fichiers_utilisateur(nom):
            self.ajouter(lire_audio(chemin), cmd, f"utilisateur:{nom}")
            n += 1
        return n

    def nombre_references(self):
        return {c: self.refs_cmd.count(c) for c in CFG.commandes}

    # ------------------------------------------------------- reconnaissance
    def reconnaitre(self, x):
        """Reconnaît un enregistrement. Renvoie un dict avec tout ce que l'écran doit afficher."""
        if not self.refs_F:
            raise RuntimeError("Aucune référence : ajouter le corpus ou enrôler un utilisateur.")
        t0 = time.perf_counter()
        snr = snr_estime(x)
        y = nettoyer(x)
        _, info = pretraiter(y)
        F = extraire(y)
        d = distances_aux_references(F, self.refs_F)
        i = int(np.argmin(d))
        commande = self.refs_cmd[i]
        doute = scores(d, self.refs_cmd)[CFG.rejet_score]
        acceptee = decider(commande, doute, self.seuil)
        concept, _, langue = commande.partition("_")
        return dict(
            commande=commande, mot=CFG.mots[commande], langue=langue, concept=concept,
            action=concept if acceptee else None,          # 'on', 'off' ou None
            doute=float(doute), seuil=self.seuil,
            confiance=float(np.clip(1 - doute / (2 * self.seuil), 0, 1)) if self.seuil else None,
            snr_estime=float(snr), nettoye=y is not x,
            debut=info["debut"] / CFG.fs, fin=info["fin"] / CFG.fs,   # parole détectée (s)
            reference_origine=self.refs_origine[i],
            # meilleure distance pour chaque commande (pour l'écran de contrôle)
            distances_par_commande={c: float(min((dj for dj, cj in zip(d, self.refs_cmd) if cj == c),
                                                 default=np.inf)) for c in CFG.commandes},
            signal_nettoye=y,
            duree_calcul=time.perf_counter() - t0,
        )
