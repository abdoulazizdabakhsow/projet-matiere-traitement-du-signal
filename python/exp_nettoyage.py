"""Étape 8 : réglage de la soustraction spectrale, puis précision avec et sans nettoyage.

    python exp_nettoyage.py --reglage   # choisit α et β (environ 2 minutes)
    python exp_nettoyage.py             # mesure sur le test avec les α, β de config.py (environ 1 minute)

Réglage SANS toucher au test :
  - fichiers à reconnaître : répétitions 1 à 5 de chaque locuteur (le test utilise 6 à 8) ;
  - références : les autres locuteurs (voix inconnue), propres ;
  - bruits : CFG.bruits_reglage (bruit rose, vélo d'appartement), jamais utilisés au test ;
  - critère : précision moyenne sur le mot, sur ces bruits à CFG.snrs_reglage.
Une fois α et β choisis, on les recopie dans config.py : ils sont alors figés.

Mesure : mêmes conditions que exp_avant.py, mais tout enregistrement passe par nettoyer()
avant la chaîne, références comprises : soustraction spectrale si le SNR estimé est sous
15 dB, rien sinon (la lampe ne sait pas à l'avance s'il y a du bruit).
Le seuil de 15 dB a été choisi en validation : voir resultats/etape8_variantes.txt.
"""
import argparse
import time
from itertools import product
from pathlib import Path

import numpy as np
import pandas as pd
from joblib import Parallel, delayed

from bruit import bruiter
from caracteristiques import extraire
from config import CFG
from donnees import (charger_commandes, decoupage_voix_inconnue, lire_audio, mots_seulement,
                     sans_mauvais)
from dtw import reconnaitre
from evaluation import afficher, evaluer
from exp_avant import lancer, ligne_tableau
from nettoyage import nettoyer, soustraction_spectrale

ALPHAS = (1.0, 1.5, 2.0, 3.0, 4.0, 6.0)
BETAS = (0.001, 0.01, 0.05, 0.2)


# ------------------------------------------------------------------ réglage
def precision_validation(T, F_propre, nom_bruit, snr, alpha, beta):
    """Précision sur le mot, voix inconnue, répétitions 1 à 5 bruitées (alpha=None : sans nettoyage)."""
    vrais, predits = [], []
    for loc in sorted(T.locuteur.unique()):
        refs, requetes = decoupage_voix_inconnue(T, loc, reps_test=CFG.reps_reference)
        refs_F, etiquettes = [F_propre[c] for c in refs.chemin], list(refs.commande)
        for c, v in zip(requetes.chemin, requetes.commande):
            y = bruiter(c, nom_bruit, snr)
            if alpha is not None:
                y = soustraction_spectrale(y, alpha, beta)
            vrais.append(v)
            predits.append(reconnaitre(extraire(y), refs_F, etiquettes)[0])
    return dict(bruit=Path(nom_bruit).stem, snr=snr, alpha=alpha, beta=beta,
                mot=evaluer(vrais, predits)["mot"]["p"])


def reglage(T, F):
    t0 = time.time()
    taches = [(b, s, a, be) for b in CFG.bruits_reglage for s in CFG.snrs_reglage
              for a, be in [(None, None)] + list(product(ALPHAS, BETAS))]
    R = pd.DataFrame(Parallel(n_jobs=-1)(delayed(precision_validation)(T, F, *t) for t in taches))
    R.to_csv(CFG.dossier_resultats / "etape8_reglage.csv", index=False, float_format="%.4f")
    print(f"{len(taches)} essais de réglage en {time.time() - t0:.0f} s")

    sans = R[R.alpha.isna()]
    print("\nSans nettoyage (validation) :", ", ".join(
        f"{r.bruit} {r.snr} dB : {100 * r.mot:.1f} %" for r in sans.itertuples()))
    moy = R.dropna().groupby(["alpha", "beta"]).mot.mean().unstack()
    print("\nPrécision moyenne sur le mot (%) en validation, selon α (lignes) et β (colonnes) :")
    print((100 * moy).round(1).to_string())
    a, b = moy.stack().idxmax()
    print(f"\nMeilleur réglage : α = {a}, β = {b} ({100 * moy.loc[a, b]:.1f} % contre "
          f"{100 * sans.mot.mean():.1f} % sans nettoyage).")
    print("À recopier dans config.py (ss_alpha, ss_beta), puis lancer : python exp_nettoyage.py")


# ------------------------------------------------------------------ mesure
def condition(T, F_propre, nom_bruit, snr):
    """Les deux cas (inconnue, enrôlée), répétitions 6 à 8, fichiers à reconnaître nettoyés."""
    tests = mots_seulement(T)
    tests = tests[tests.rep.isin(CFG.reps_test)]
    F_test = {}
    for c in tests.chemin:
        y = lire_audio(c) if np.isinf(snr) else bruiter(c, nom_bruit, snr)
        F_test[c] = extraire(nettoyer(y))
    P = pd.concat([lancer(T, F_propre, F_test, "inconnue"), lancer(T, F_propre, F_test, "enrolee")])
    return P.assign(bruit="propre" if np.isinf(snr) else Path(nom_bruit).stem, snr=snr)


def mesure(T, F):
    t0 = time.time()
    conditions = [(CFG.bruits[0], np.inf)] + [(b, s) for b in CFG.bruits for s in CFG.snrs if np.isfinite(s)]
    P = pd.concat(Parallel(n_jobs=-1)(delayed(condition)(T, F, b, s) for b, s in conditions))
    print(f"{len(conditions)} conditions en {time.time() - t0:.0f} s (α = {CFG.ss_alpha}, β = {CFG.ss_beta}, "
          f"nettoyage si SNR estimé < {CFG.ss_seuil_snr_db} dB)")

    apres = pd.DataFrame([dict(cas=cas, bruit=b, snr=s, **ligne_tableau(g))
                          for (cas, b, s), g in P.groupby(["cas", "bruit", "snr"], sort=False)])
    apres.to_csv(CFG.dossier_resultats / "etape8_apres.csv", index=False, float_format="%.4f")
    P.to_csv(CFG.dossier_resultats / "etape8_predictions.csv", index=False)
    avant = pd.read_csv(CFG.dossier_resultats / "etape7_avant.csv")
    avant = avant[avant.cas != "inconnue_toutes"]

    propre = P[P.bruit == "propre"]
    for cas in ("inconnue", "enrolee"):
        afficher(evaluer(propre[propre.cas == cas].vrai, propre[propre.cas == cas].predit),
                 f"{cas}, signal propre, après nettoyage conditionnel")
    for quoi in ("mot", "action"):
        print(f"\nPrécision sur {'le MOT' if quoi == 'mot' else 'l’ACTION'} (%), avant -> après nettoyage :")
        cle = ["cas", "bruit", "snr"]
        m = avant.merge(apres, on=cle, suffixes=("_avant", "_apres"))
        m["texte"] = [f"{100 * a:4.1f} -> {100 * b:4.1f}" for a, b in zip(m[f"{quoi}_avant"], m[f"{quoi}_apres"])]
        print(m.pivot_table(index=["cas", "bruit"], columns="snr", values="texte", aggfunc="first").to_string())
    figure(avant, apres)


def figure(avant, apres):
    from matplotlib.figure import Figure

    fig = Figure(figsize=(15, 8))
    axes = fig.subplots(2, len(CFG.bruits), sharey=True)
    snrs = sorted(s for s in CFG.snrs if np.isfinite(s))
    abscisses = snrs + [35]
    for ligne, quoi, hasard in ((0, "mot", 1 / 6), (1, "action", 1 / 2)):
        for k, nom in enumerate(CFG.bruits):
            a = axes[ligne, k]
            b = Path(nom).stem
            for tab, style, etiquette in ((avant, "--", "avant"), (apres, "-", "après nettoyage")):
                for cas, couleur in (("inconnue", "C0"), ("enrolee", "C1")):
                    t = tab[tab.cas == cas]
                    y = [t[(t.bruit == b) & (t.snr == s)][quoi].iloc[0] for s in snrs]
                    y.append(t[t.bruit == "propre"][quoi].iloc[0])
                    lo = [t[(t.bruit == b) & (t.snr == s)][f"{quoi}_bas"].iloc[0] for s in snrs]
                    hi = [t[(t.bruit == b) & (t.snr == s)][f"{quoi}_haut"].iloc[0] for s in snrs]
                    a.plot(abscisses, 100 * np.array(y), style, marker="o", ms=3, color=couleur,
                           label=f"{'voix inconnue' if cas == 'inconnue' else 'voix enrôlée'}, {etiquette}")
                    if style == "-":
                        a.fill_between(snrs, 100 * np.array(lo), 100 * np.array(hi), color=couleur, alpha=0.12)
            a.axhline(100 * hasard, color="gray", ls=":")
            a.set_xticks(abscisses, [str(s) for s in snrs] + ["propre"])
            a.grid(alpha=0.3)
            if ligne == 0:
                a.set_title(b)
            else:
                a.set_xlabel("SNR sur la parole (dB)")
        axes[ligne, 0].set_ylabel(f"précision sur {'le mot' if quoi == 'mot' else 'l’action'} (%)")
    axes[0, 0].legend(fontsize=7)
    fig.suptitle(f"Soustraction spectrale si SNR estimé < {CFG.ss_seuil_snr_db} dB (α = {CFG.ss_alpha}, "
                 f"β = {CFG.ss_beta}) : tirets = avant, "
                 "traits pleins = après (zone : IC 95 %) ; pointillés : hasard")
    fig.tight_layout()
    fig.savefig(CFG.dossier_resultats / "etape8_avant_apres.png", dpi=150)
    print(f"\nFigure : {CFG.dossier_resultats / 'etape8_avant_apres.png'}")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--reglage", action="store_true", help="choisir α et β sur les données de validation")
    args = p.parse_args()
    T = sans_mauvais(charger_commandes())
    if args.reglage:
        reglage(T, {c: extraire(lire_audio(c)) for c in mots_seulement(T).chemin})
    else:   # même chaîne pour les références que pour les fichiers à reconnaître
        mesure(T, {c: extraire(nettoyer(lire_audio(c))) for c in mots_seulement(T).chemin})


if __name__ == "__main__":
    main()
