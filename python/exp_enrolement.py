"""Étape 10 : gain de l'enrôlement par rapport à une voix inconnue, sur les MÊMES fichiers de test.

Trois façons de choisir les références pour reconnaître le locuteur L (test : ses répétitions 6 à 8) :
  - inconnue : commandes des 7 autres locuteurs (56 références par mot) ;
  - enrolee  : répétitions 1 à 5 de L seulement (5 par mot) ;
  - mixte    : les deux (61 par mot) - l'utilisateur ajoute sa voix à celles du corpus.
Chaîne complète avec nettoyage (étape 8). Sans bruit et avec les 4 bruits à 20, 10, 5, 0 dB.
Comparaison appariée (mêmes fichiers) : test de McNemar sur les essais où les deux modes diffèrent.

    python exp_enrolement.py      # environ 1 minute
"""
import time
from pathlib import Path

import numpy as np
import pandas as pd
from joblib import Parallel, delayed
from scipy.stats import binomtest

from bruit import bruiter
from caracteristiques import extraire
from config import CFG
from donnees import charger_commandes, lire_audio, mots_seulement, sans_mauvais
from dtw import distances_aux_references
from evaluation import afficher, concept, evaluer
from nettoyage import nettoyer

MODES = ("inconnue", "enrolee", "mixte")
NOMS = {"inconnue": "voix inconnue", "enrolee": "voix enrôlée seule", "mixte": "mixte (corpus + enrôlement)"}


def references(M, loc, mode):
    autres = M[M.locuteur != loc]
    siennes = M[(M.locuteur == loc) & M.rep.isin(CFG.reps_reference)]
    return {"inconnue": autres, "enrolee": siennes, "mixte": pd.concat([autres, siennes])}[mode]


def essais(T, F_ref, nom_bruit, snr):
    M = mots_seulement(T)
    tests = M[M.rep.isin(CFG.reps_test)]
    lignes = []
    for loc in sorted(T.locuteur.unique()):
        Tl = tests[tests.locuteur == loc]
        F_req = {c: (F_ref[c] if np.isinf(snr) else extraire(nettoyer(bruiter(c, nom_bruit, snr))))
                 for c in Tl.chemin}
        for mode in MODES:
            R = references(M, loc, mode)
            refs_F, etiq = [F_ref[c] for c in R.chemin], list(R.commande)
            for c, v in zip(Tl.chemin, Tl.commande):
                d = distances_aux_references(F_req[c], refs_F)
                lignes.append(dict(mode=mode, locuteur=loc, fichier=Path(c).name, vrai=v,
                                   predit=etiq[int(np.argmin(d))], n_refs=len(R),
                                   bruit="propre" if np.isinf(snr) else Path(nom_bruit).stem, snr=snr))
    return lignes


def mcnemar(P, mode_a, mode_b, quoi="mot"):
    """Test de McNemar exact : les deux modes ont-ils la même précision ? Renvoie (b, c, p)."""
    a = P[P["mode"] == mode_a].set_index("fichier")
    b = P[P["mode"] == mode_b].set_index("fichier").loc[a.index]
    juste = (lambda X: X.vrai == X.predit) if quoi == "mot" else \
            (lambda X: X.vrai.map(concept) == X.predit.map(concept))
    ja, jb = juste(a), juste(b)
    n_a, n_b = int((ja & ~jb).sum()), int((~ja & jb).sum())    # essais où un seul des deux a raison
    p = binomtest(n_a, n_a + n_b, 0.5).pvalue if n_a + n_b else 1.0
    return n_a, n_b, p


def main():
    t0 = time.time()
    T = sans_mauvais(charger_commandes())
    F = {c: extraire(nettoyer(lire_audio(c))) for c in mots_seulement(T).chemin}
    conditions = [(CFG.bruits[0], np.inf)] + [(b, s) for b in CFG.bruits for s in (20, 10, 5, 0)]
    P = pd.DataFrame([l for r in Parallel(n_jobs=-1)(delayed(essais)(T, F, b, s) for b, s in conditions)
                      for l in r])
    print(f"{len(P)} essais en {time.time() - t0:.0f} s\n")
    P.to_csv(CFG.dossier_resultats / "etape10_essais.csv", index=False)

    propre = P[P.bruit == "propre"]
    for mode in MODES:
        Pm = propre[propre["mode"] == mode]
        afficher(evaluer(Pm.vrai, Pm.predit), f"{NOMS[mode]}, sans bruit ({Pm.n_refs.iloc[0] // 6} réf. par mot environ)")
    print("\nComparaisons appariées sans bruit (McNemar) : essais où seul le 1er a raison / seul le 2e / p")
    for a, b in (("enrolee", "inconnue"), ("mixte", "inconnue"), ("mixte", "enrolee")):
        for quoi in ("mot", "action"):
            na, nb, p = mcnemar(propre, a, b, quoi)
            print(f"  {a:8s} contre {b:8s} ({quoi:6s}) : {na:2d} / {nb:2d}, p = {p:.2f}"
                  f"{'  -> différence significative' if p < 0.05 else ''}")

    lignes = []
    for (mode, b, s), g in P.groupby(["mode", "bruit", "snr"]):
        R = evaluer(g.vrai, g.predit)
        lignes.append(dict(mode=mode, bruit=b, snr=s, mot=R["mot"]["p"], mot_bas=R["mot"]["bas"],
                           mot_haut=R["mot"]["haut"], action=R["action"]["p"], n=R["mot"]["n"]))
    tab = pd.DataFrame(lignes)
    tab.to_csv(CFG.dossier_resultats / "etape10_enrolement.csv", index=False, float_format="%.4f")
    moy = tab[tab.bruit != "propre"].groupby(["mode", "snr"]).mot.mean().unstack()
    moy[np.inf] = tab[tab.bruit == "propre"].set_index("mode").mot
    print("\nPrécision sur le mot (%), moyenne des 4 bruits :")
    print((100 * moy).round(1).to_string())
    print("\nMcNemar sur tous les essais bruités réunis (mot) :")
    bruite = P[P.bruit != "propre"].assign(fichier=lambda X: X.fichier + X.bruit + X.snr.astype(str))
    for a, b in (("enrolee", "inconnue"), ("mixte", "inconnue")):
        na, nb, p = mcnemar(bruite, a, b)
        print(f"  {a:8s} contre {b:8s} : {na} / {nb}, p = {p:.3f}")
    figure(tab)


def figure(tab):
    from matplotlib.figure import Figure
    fig = Figure(figsize=(8, 5))
    a = fig.subplots()
    snrs = [0, 5, 10, 20]
    for k, mode in enumerate(MODES):
        t = tab[tab["mode"] == mode]
        y = [t[t.snr == s].mot.mean() for s in snrs] + [t[t.bruit == "propre"].mot.iloc[0]]
        a.plot(snrs + [30], 100 * np.array(y), "-o", color=f"C{k}", label=NOMS[mode])
    a.axhline(100 / 6, color="gray", ls=":", label="hasard")
    a.set_xticks(snrs + [30], [str(s) for s in snrs] + ["propre"])
    a.set_xlabel("SNR sur la parole (dB), moyenne des 4 bruits")
    a.set_ylabel("précision sur le mot (%)")
    a.grid(alpha=0.3)
    a.legend()
    a.set_title("Enrôlement : mêmes fichiers de test (répétitions 6 à 8), nettoyage compris")
    fig.tight_layout()
    fig.savefig(CFG.dossier_resultats / "etape10_enrolement.png", dpi=150)
    print(f"\nFigure : {CFG.dossier_resultats / 'etape10_enrolement.png'}")


if __name__ == "__main__":
    main()
