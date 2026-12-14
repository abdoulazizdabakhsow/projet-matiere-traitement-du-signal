"""Étape 12 : DTW contre HMM-GMM et réseau de neurones, À NOMBRE D'EXEMPLES ÉGAL.

Voix inconnue, validation croisée par locuteur : les trois méthodes apprennent sur les mêmes
fichiers (commandes des 7 autres locuteurs, environ 56 exemples par mot) et sont testées sur les
mêmes 142 fichiers (répétitions 6 à 8). Le mini-projet comparait une DTW à 20 références à des HMM
appris sur 200 exemples ; ici l'écart de données disparaît.
Sans bruit, puis avec les 4 bruits à 10 et 5 dB (nettoyage compris). On mesure aussi le temps
d'apprentissage, le temps de reconnaissance d'un mot et la taille du modèle.

    python exp_modeles.py      # environ 3 à 5 minutes
"""
import time
from pathlib import Path

import numpy as np
import pandas as pd
from joblib import Parallel, delayed

from bruit import bruiter
from caracteristiques import extraire
from config import CFG
from donnees import charger_commandes, decoupage_voix_inconnue, lire_audio, mots_seulement, sans_mauvais
from dtw import reconnaitre
from evaluation import afficher, evaluer
from exp_enrolement import mcnemar
from modeles import HMMGMM, ReseauNeurones
from nettoyage import nettoyer

METHODES = ("DTW", "HMM-GMM", "MLP")
CONDITIONS = [("propre", np.inf)] + [(b, s) for b in CFG.bruits for s in (10, 5)]


class DTW1NN:
    def fit(self, Fs, etiquettes):
        self.Fs, self.etiquettes = Fs, list(etiquettes)
        return self

    def predict_one(self, F):
        return reconnaitre(F, self.Fs, self.etiquettes)[0]

    def n_parametres(self):
        return sum(F.size for F in self.Fs)          # la DTW garde toutes les références


def pli(T, F, loc):
    app, test = decoupage_voix_inconnue(T, loc)
    Fs_app, et_app = [F[c] for c in app.chemin], list(app.commande)
    # caractéristiques de test pour chaque condition (calculées une fois, pour les 3 méthodes)
    F_test = {(b, s): {c: F[c] if b == "propre" else extraire(nettoyer(bruiter(c, b, s))) for c in test.chemin}
              for b, s in CONDITIONS}
    lignes, couts = [], []
    for nom, cls in zip(METHODES, (DTW1NN, HMMGMM, ReseauNeurones)):
        t0 = time.perf_counter()
        m = cls().fit(Fs_app, et_app)
        t_app = time.perf_counter() - t0
        t_rec = []
        for (b, s), Ft in F_test.items():
            for c, v in zip(test.chemin, test.commande):
                t0 = time.perf_counter()
                p = m.predict_one(Ft[c])
                t_rec.append(time.perf_counter() - t0)
                lignes.append(dict(methode=nom, locuteur=loc, fichier=Path(c).name, vrai=v, predit=p,
                                   bruit=Path(b).stem, snr=s))
        couts.append(dict(methode=nom, locuteur=loc, t_apprentissage=t_app,
                          t_reconnaissance=np.median(t_rec), n_parametres=m.n_parametres(),
                          n_exemples_par_mot=len(Fs_app) / 6))
    return lignes, couts


def main():
    t0 = time.time()
    T = sans_mauvais(charger_commandes())
    F = {c: extraire(nettoyer(lire_audio(c))) for c in mots_seulement(T).chemin}
    res = Parallel(n_jobs=-1)(delayed(pli)(T, F, loc) for loc in sorted(T.locuteur.unique()))
    P = pd.DataFrame([l for r, _ in res for l in r])
    C = pd.DataFrame([c for _, r in res for c in r])
    print(f"{len(P)} essais en {time.time() - t0:.0f} s\n")
    P.to_csv(CFG.dossier_resultats / "etape12_essais.csv", index=False)

    propre = P[P.bruit == "propre"]
    for m in METHODES:
        Pm = propre[propre.methode == m]
        afficher(evaluer(Pm.vrai, Pm.predit), f"{m}, sans bruit")

    print("\nComparaisons appariées sans bruit (McNemar, sur le mot) : seul le 1er a raison / seul le 2e / p")
    Pm = propre.rename(columns={"methode": "mode"})
    for a, b in (("HMM-GMM", "DTW"), ("MLP", "DTW"), ("HMM-GMM", "MLP")):
        na, nb, p = mcnemar(Pm, a, b)
        print(f"  {a:8s} contre {b:8s} : {na:2d} / {nb:2d}, p = {p:.3f}")

    lignes = []
    for (m, b, s), g in P.groupby(["methode", "bruit", "snr"]):
        R = evaluer(g.vrai, g.predit)
        lignes.append(dict(methode=m, bruit=b, snr=s, mot=R["mot"]["p"], mot_bas=R["mot"]["bas"],
                           mot_haut=R["mot"]["haut"], action=R["action"]["p"]))
    tab = pd.DataFrame(lignes)
    tab.to_csv(CFG.dossier_resultats / "etape12_modeles.csv", index=False, float_format="%.4f")
    print("\nPrécision sur le mot (%) :")
    print((100 * tab.pivot_table(index=["bruit", "snr"], columns="methode", values="mot")).round(1).to_string())

    cout = C.groupby("methode").agg(apprentissage_s=("t_apprentissage", "median"),
                                    reconnaissance_ms=("t_reconnaissance", lambda v: 1000 * np.median(v)),
                                    parametres=("n_parametres", "median"),
                                    exemples_par_mot=("n_exemples_par_mot", "median"))
    cout.to_csv(CFG.dossier_resultats / "etape12_couts.csv", float_format="%.4f")
    print("\nCoût (médiane sur les 8 plis ; temps sur un seul cœur) :")
    print(cout.round(3).to_string())
    figure(tab)


def figure(tab):
    from matplotlib.figure import Figure
    fig = Figure(figsize=(12, 4.8))
    a = fig.subplots()
    groupes = [("propre", np.inf)] + [(Path(b).stem, s) for b, s in CONDITIONS[1:]]
    x = np.arange(len(groupes))
    for k, m in enumerate(METHODES):
        t = tab[tab.methode == m].set_index(["bruit", "snr"])
        y = np.array([t.loc[g, "mot"] for g in groupes])
        lo = np.array([t.loc[g, "mot_bas"] for g in groupes])
        hi = np.array([t.loc[g, "mot_haut"] for g in groupes])
        a.bar(x + (k - 1) * 0.27, 100 * y, 0.27, yerr=[100 * (y - lo), 100 * (hi - y)], capsize=2, label=m)
    a.axhline(100 / 6, color="gray", ls=":", label="hasard")
    a.set_xticks(x, [g[0] if g[0] == "propre" else f"{g[0]}\n{g[1]:g} dB" for g in groupes], fontsize=8)
    a.set_ylabel("précision sur le mot (%)")
    a.set_title("Voix inconnue, mêmes exemples d'apprentissage (≈ 56 par mot) et mêmes fichiers de test ; barres : IC 95 %")
    a.legend(ncol=4, fontsize=8)
    a.grid(axis="y", alpha=0.3)
    fig.tight_layout()
    fig.savefig(CFG.dossier_resultats / "etape12_modeles.png", dpi=150)
    print(f"\nFigure : {CFG.dossier_resultats / 'etape12_modeles.png'}")


if __name__ == "__main__":
    main()
