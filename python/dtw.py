"""Alignement temporel dynamique (DTW) et reconnaissance par plus proche voisin (étape 7).

Traduction de maDTW.m et reconnaitreDTW.m du mini-projet. Les boucles sont compilées
par numba (@njit) : même code que MATLAB, environ 100 fois plus rapide qu'en Python pur.

    python dtw.py      # vérifie sur les séquences jouets du mini-projet (document 03)
"""
import numpy as np
from numba import njit

from config import CFG


@njit(cache=True)
def _cout_cumule(d, R):
    """Coûts cumulés (I+1) x (J+1), avec une ligne et une colonne fantômes en tête.

    Dcum[i+1, j+1] = d[i, j] + min(Dcum[i, j+1], Dcum[i, j], Dcum[i+1, j])
    R : demi-largeur de la bande de Sakoe-Chiba autour de la diagonale (R < 0 : pas de bande).
    """
    I, J = d.shape
    Dcum = np.full((I + 1, J + 1), np.inf)
    Dcum[0, 0] = 0.0
    for i in range(I):
        if R < 0:
            j0, j1 = 0, J
        else:
            centre = int(round(i * (J - 1) / max(I - 1, 1)))   # diagonale de (0,0) à (I-1,J-1)
            j0, j1 = max(0, centre - R), min(J, centre + R + 1)
        for j in range(j0, j1):
            Dcum[i + 1, j + 1] = d[i, j] + min(Dcum[i, j + 1], Dcum[i, j], Dcum[i + 1, j])
    return Dcum


def distances_locales(A, B):
    """Distances euclidiennes entre toutes les trames de A (I x D) et de B (J x D) : matrice I x J."""
    d2 = np.sum(A ** 2, axis=1)[:, None] + np.sum(B ** 2, axis=1)[None, :] - 2 * A @ B.T
    return np.sqrt(np.maximum(d2, 0))


def ma_dtw(A, B, R=CFG.dtw_bande, chemin=False):
    """Distance DTW entre A (I x D) et B (J x D), UNE LIGNE PAR TRAME.

    Renvoie le coût cumulé D(I, J), non normalisé ; avec chemin=True, renvoie aussi
    la liste des couples (i, j) du chemin optimal (indices à partir de 0).
    """
    A, B = np.atleast_2d(A), np.atleast_2d(B)
    if A.shape[0] == 1 and A.shape[1] > 1 and B.shape[0] == 1:   # deux vecteurs ligne : 1 valeur par trame
        A, B = A.T, B.T
    Dcum = _cout_cumule(distances_locales(A, B), -1 if np.isinf(R) else int(R))
    dist = Dcum[-1, -1]
    if not chemin:
        return dist
    # Remontée du chemin depuis la fin : on va vers le voisin de plus petit coût cumulé
    i, j = A.shape[0], B.shape[0]
    pas = [(i - 1, j - 1)]
    while i > 1 or j > 1:
        k = np.argmin([Dcum[i - 1, j - 1], Dcum[i - 1, j], Dcum[i, j - 1]])
        i, j = (i - 1, j - 1) if k == 0 else (i - 1, j) if k == 1 else (i, j - 1)
        pas.append((i - 1, j - 1))
    return dist, pas[::-1]


def distances_aux_references(F, refs, R=CFG.dtw_bande):
    """Distance DTW normalisée par I + J entre F et chaque référence (liste de matrices)."""
    return np.array([ma_dtw(F, G, R) / (len(F) + len(G)) for G in refs])


def reconnaitre(F, refs, etiquettes, k=CFG.k_voisins, R=CFG.dtw_bande):
    """k plus proches voisins. Renvoie (classe prédite, distances à toutes les références).

    En cas d'égalité des votes, on garde la classe du voisin le plus proche.
    """
    dists = distances_aux_references(F, refs, R)
    ordre = np.argsort(dists, kind="stable")[:k]
    voisins = [etiquettes[i] for i in ordre]
    votes = {c: voisins.count(c) for c in voisins}
    meilleur = max(votes.values())
    predit = next(c for c in voisins if votes[c] == meilleur)
    return predit, dists


def verifier():
    # Séquences jouets du document 03 (testDTWjouet.m) : une valeur par trame
    A = np.array([[2, 5, 6, 3]], dtype=float)
    B = np.array([[1, 2, 5, 7, 6, 3]], dtype=float)
    C = np.array([[6, 3, 2, 5]], dtype=float)
    dAB, cheminAB = ma_dtw(A, B, chemin=True)
    dAC = ma_dtw(A, C)
    print(f"DTW(A, B) = {dAB:g}   (attendu : 2)")
    print(f"DTW(A, C) = {dAC:g}   (attendu : 8)")
    print("Chemin A-B :", " ".join(f"({i + 1},{j + 1})" for i, j in cheminAB),
          "  (attendu : (1,1) (1,2) (2,3) (3,4) (3,5) (4,6), en comptant à partir de 1)")
    assert dAB == 2 and dAC == 8
    assert [(i + 1, j + 1) for i, j in cheminAB] == [(1, 1), (1, 2), (2, 3), (3, 4), (3, 5), (4, 6)]

    # Contre une DTW écrite naïvement en Python, sur des matrices aléatoires de 13 colonnes
    rng = np.random.default_rng(CFG.graine)
    X, Y = rng.standard_normal((40, 13)), rng.standard_normal((55, 13))
    d = distances_locales(X, Y)
    D = np.full((41, 56), np.inf)
    D[0, 0] = 0
    for i in range(40):
        for j in range(55):
            D[i + 1, j + 1] = d[i, j] + min(D[i, j + 1], D[i, j], D[i + 1, j])
    print(f"Écart avec une DTW Python naïve : {abs(ma_dtw(X, Y) - D[-1, -1]):.1e}   (attendu : quasi nul)")
    print(f"Avec une bande R = 5 : {ma_dtw(X, Y, R=5):.2f} >= sans bande : {ma_dtw(X, Y):.2f}")


if __name__ == "__main__":
    verifier()
