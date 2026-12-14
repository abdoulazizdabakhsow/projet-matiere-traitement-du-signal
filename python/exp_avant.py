"""Étape 7 : précision de départ (tableau « avant ») de la chaîne du mini-projet sur notre corpus.

Chaîne : VAD + préaccentuation + MFCC/deltas/CMVN (39 valeurs par trame) + DTW, 1 plus proche voisin.
Trois cas, toujours sur les 6 commandes :
  - voix inconnue, test sur les répétitions 6 à 8 (les mêmes fichiers que la voix enrôlée) ;
  - voix inconnue, test sur toutes les répétitions (plus d'essais, intervalle plus étroit) ;
  - voix enrôlée : références = répétitions 1 à 5 du locuteur, test = ses répétitions 6 à 8.
Puis les deux cas « répétitions 6 à 8 » avec chaque bruit à chaque SNR (références propres).

    python exp_avant.py      # environ 1 à 2 minutes

Sorties dans resultats/ : etape7_avant.csv (tableau), etape7_predictions.csv (chaque essai),
etape7_confusion.png, etape7_bruit.png.
"""
import time
from pathlib import Path

import numpy as np
import pandas as pd
from joblib import Parallel, delayed

from bruit import bruiter
from caracteristiques import extraire
from config import CFG
from donnees import (charger_commandes, decoupage_voix_enrolee, lire_audio, mots_seulement,
                     plis_validation_croisee, sans_mauvais)
from dtw import reconnaitre
from evaluation import afficher, evaluer


def predire(tests, refs, F_test, F_ref):
    """Reconnaît chaque fichier de tests parmi refs. Renvoie la liste des commandes reconnues."""
    refs_F = [F_ref[c] for c in refs.chemin]
    etiquettes = list(refs.commande)
    return [reconnaitre(F_test[c], refs_F, etiquettes)[0] for c in tests.chemin]


def lancer(T, F_ref, F_test, cas):
    """Renvoie une table des essais (locuteur, chemin, vraie commande, commande reconnue) pour un cas."""
    lignes = []
    locuteurs = sorted(T.locuteur.unique())
    for loc in locuteurs:
        if cas == "enrolee":
            refs, tests = decoupage_voix_enrolee(T, loc)
        else:
            reps = None if cas == "inconnue_toutes" else CFG.reps_test
            refs, tests = next((a, t) for l, a, t in plis_validation_croisee(T, reps) if l == loc)
        for c, v, p in zip(tests.chemin, tests.commande, predire(tests, refs, F_test, F_ref)):
            lignes.append(dict(cas=cas, locuteur=loc, fichier=Path(c).name, vrai=v, predit=p))
    return pd.DataFrame(lignes)


def condition_bruitee(T, F_propre, nom_bruit, snr):
    """Les deux cas « répétitions 6 à 8 » avec un bruit donné ; références propres."""
    tests = mots_seulement(T)
    tests = tests[tests.rep.isin(CFG.reps_test)]
    F_test = {c: extraire(bruiter(c, nom_bruit, snr)) for c in tests.chemin}
    P = pd.concat([lancer(T, F_propre, F_test, "inconnue"), lancer(T, F_propre, F_test, "enrolee")])
    return P.assign(bruit=Path(nom_bruit).stem, snr=snr)


def ligne_tableau(P):
    R = evaluer(P.vrai, P.predit)
    d = dict(n=R["mot"]["n"])
    for quoi in ("mot", "action"):
        d.update({f"{quoi}": R[quoi]["p"], f"{quoi}_bas": R[quoi]["bas"], f"{quoi}_haut": R[quoi]["haut"]})
    for l in CFG.langues:
        d[f"mot_{l}"] = R["par_langue"][l]["p"]
    d.update(erreurs_langue=R["erreurs_langue"], erreurs_action=R["erreurs_action"])
    return d


def figures(propre, bruite, tableau):
    from matplotlib.figure import Figure

    # 1. Matrices de confusion sur signal propre
    noms = [f"{c}\n{CFG.mots[c]}" for c in CFG.commandes]
    fig = Figure(figsize=(13, 5.5))
    axes = fig.subplots(1, 2)
    for a, cas, titre in zip(axes, ("inconnue", "enrolee"), ("Voix inconnue", "Voix enrôlée")):
        P = propre[propre.cas == cas]
        R = evaluer(P.vrai, P.predit)
        C = R["confusion"]
        a.imshow(C / np.maximum(C.sum(1, keepdims=True), 1), cmap="Blues", vmin=0, vmax=1)
        for i in range(len(C)):
            for j in range(len(C)):
                if C[i, j]:
                    a.text(j, i, C[i, j], ha="center", va="center",
                           color="white" if C[i, j] > C[i].sum() / 2 else "black")
        a.set_xticks(range(len(noms)), noms, fontsize=8)
        a.set_yticks(range(len(noms)), noms, fontsize=8)
        a.set_xlabel("commande reconnue")
        a.set_ylabel("commande dite")
        a.set_title(f"{titre} : mot {100 * R['mot']['p']:.1f} %, action {100 * R['action']['p']:.1f} %")
    fig.suptitle("DTW + MFCC, signal propre, répétitions 6 à 8 (nombre d'essais dans chaque case)")
    fig.tight_layout()
    fig.savefig(CFG.dossier_resultats / "etape7_confusion.png", dpi=150)

    # 2. Précision selon le SNR, pour chaque bruit
    fig = Figure(figsize=(13, 5))
    axes = fig.subplots(1, 2, sharey=True)
    snrs = sorted(bruite.snr.unique())
    for a, quoi, hasard in zip(axes, ("mot", "action"), (1 / 6, 1 / 2)):
        for cas, style in (("inconnue", "-o"), ("enrolee", "--s")):
            propre_cas = tableau[(tableau.cas == cas) & (tableau.bruit == "propre")][quoi].iloc[0]
            for k, b in enumerate(sorted(bruite.bruit.unique())):
                y = [tableau[(tableau.cas == cas) & (tableau.bruit == b) & (tableau.snr == s)][quoi].iloc[0]
                     for s in snrs]
                a.plot(snrs + [35], [100 * v for v in y] + [100 * propre_cas], style, color=f"C{k}",
                       label=f"{b} ({'inconnue' if cas == 'inconnue' else 'enrôlée'})")
        a.axhline(100 * hasard, color="gray", ls=":", label="hasard")
        a.set_xticks(snrs + [35], [str(s) for s in snrs] + ["propre"])
        a.set_xlabel("SNR sur la parole (dB)")
        a.set_title(f"Précision sur {'le mot' if quoi == 'mot' else 'l’action'}")
        a.grid(alpha=0.3)
    axes[0].set_ylabel("précision (%)")
    axes[1].legend(fontsize=7, ncol=2)
    fig.suptitle("DTW + MFCC : robustesse au bruit (traits pleins : voix inconnue ; tirets : voix enrôlée)")
    fig.tight_layout()
    fig.savefig(CFG.dossier_resultats / "etape7_bruit.png", dpi=150)


def main():
    t0 = time.time()
    T = sans_mauvais(charger_commandes())
    M = mots_seulement(T)
    F = {c: extraire(lire_audio(c)) for c in M.chemin}
    print(f"Caractéristiques de {len(F)} fichiers en {time.time() - t0:.1f} s")

    # Signal propre
    propre = pd.concat([lancer(T, F, F, cas) for cas in ("inconnue", "inconnue_toutes", "enrolee")])
    propre = propre.assign(bruit="propre", snr=np.inf)
    titres = {"inconnue": "Voix inconnue, rép. 6 à 8", "inconnue_toutes": "Voix inconnue, toutes les rép.",
              "enrolee": "Voix enrôlée, rép. 6 à 8"}
    for cas, titre in titres.items():
        afficher(evaluer(propre[propre.cas == cas].vrai, propre[propre.cas == cas].predit), titre + ", propre")
    print(f"({time.time() - t0:.0f} s)")

    # Bruit : chaque (bruit, SNR) en parallèle sur tous les cœurs
    conditions = [(b, s) for b in CFG.bruits for s in CFG.snrs if np.isfinite(s)]
    bruite = pd.concat(Parallel(n_jobs=-1)(delayed(condition_bruitee)(T, F, b, s) for b, s in conditions))
    print(f"{len(conditions)} conditions bruitées en {time.time() - t0:.0f} s au total")

    # Tableau de synthèse
    P = pd.concat([propre, bruite])
    tableau = pd.DataFrame([dict(cas=cas, bruit=b, snr=s, **ligne_tableau(g))
                            for (cas, b, s), g in P.groupby(["cas", "bruit", "snr"], sort=False)])
    CFG.dossier_resultats.mkdir(exist_ok=True)
    tableau.to_csv(CFG.dossier_resultats / "etape7_avant.csv", index=False, float_format="%.4f")
    P.to_csv(CFG.dossier_resultats / "etape7_predictions.csv", index=False)

    print("\nPrécision sur le MOT (%) selon le SNR, répétitions 6 à 8 :")
    vue = tableau[tableau.cas != "inconnue_toutes"].pivot_table(index=["cas", "bruit"], columns="snr", values="mot")
    print((100 * vue).round(1).to_string())
    print("\nPrécision sur l'ACTION (%) :")
    vue = tableau[tableau.cas != "inconnue_toutes"].pivot_table(index=["cas", "bruit"], columns="snr", values="action")
    print((100 * vue).round(1).to_string())

    figures(propre, bruite, tableau)
    print(f"\nRésultats et figures dans {CFG.dossier_resultats}")


if __name__ == "__main__":
    main()
