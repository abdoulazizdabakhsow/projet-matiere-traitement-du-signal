"""Mesures de confiance et décision « ne rien faire » (étape 9).

Après la DTW, on connaît la distance du mot à chaque référence. Deux mesures de doute
(plus elles sont GRANDES, moins on est sûr) :

  - "distance" : distance au plus proche voisin. Grande si le mot ne ressemble à
                 aucune référence (mot inconnu, silence, bruit).
  - "rapport"  : d(meilleure réponse) / d(meilleure référence de l'action opposée).
                 Proche de 1 si le programme hésite entre allumer et éteindre ;
                 proche de 0 si l'action est sans ambiguïté.

Décision : si le doute dépasse le seuil, la lampe ne fait rien.
"""
import numpy as np

from config import CFG

SCORES = ("distance", "rapport")


def scores(dists, etiquettes):
    """Les deux mesures de doute, à partir des distances à toutes les références."""
    dists = np.asarray(dists)
    concepts = np.array([e.partition("_")[0] for e in etiquettes])
    i = int(np.argmin(dists))
    autre = dists[concepts != concepts[i]]
    return dict(distance=dists[i],
                rapport=dists[i] / autre.min() if len(autre) else 0.0)


def decider(commande, doute, seuil):
    """Renvoie la commande, ou None (ne rien faire) si le doute dépasse le seuil."""
    if seuil is None or doute <= seuil:
        return commande
    return None


def seuil_equilibre(doutes_vrais, doutes_faux):
    """Seuil qui minimise (faux rejets + fausses alarmes) / 2 sur des exemples de réglage.

    doutes_vrais : doutes des vraies commandes (on veut les accepter)
    doutes_faux  : doutes des silences et mots inconnus (on veut les rejeter)
    Renvoie (seuil, taux de faux rejets, taux de fausses alarmes).
    """
    vrais, faux = np.asarray(doutes_vrais), np.asarray(doutes_faux)
    candidats = np.unique(np.concatenate([vrais, faux]))
    meilleur = None
    for s in candidats:
        fr = np.mean(vrais > s)        # vraie commande refusée
        fa = np.mean(faux <= s)        # faux mot accepté : la lampe réagit à tort
        if meilleur is None or (fr + fa) / 2 < meilleur[1]:
            meilleur = (s, (fr + fa) / 2, fr, fa)
    s, _, fr, fa = meilleur
    # au milieu entre ce seuil et le doute suivant : moins sensible au hasard des exemples
    plus_grands = candidats[candidats > s]
    if len(plus_grands):
        s = (s + plus_grands[0]) / 2
    return float(s), fr, fa


if __name__ == "__main__":
    S = scores([0.9, 1.0, 2.0, 3.0], ["on_fr", "off_wo", "on_pu", "off_fr"])
    assert S["distance"] == 0.9 and abs(S["rapport"] - 0.9) < 1e-12   # hésite : 0,9 contre 1,0
    S = scores([0.5, 0.6, 2.0], ["on_fr", "on_wo", "off_fr"])
    assert abs(S["rapport"] - 0.25) < 1e-12                           # action claire : 0,5 contre 2,0
    assert decider("on_fr", 0.5, 0.6) == "on_fr" and decider("on_fr", 0.7, 0.6) is None
    s, fr, fa = seuil_equilibre([1, 2, 3, 4], [5, 6, 7, 2.5])
    assert fr == 0 and fa == 0.25 and 4 < s < 5
    print("Vérifications OK.")
