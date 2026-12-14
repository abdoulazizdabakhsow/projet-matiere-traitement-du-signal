"""Étape 9 : « ne rien faire » quand le programme n'est pas sûr. Seuil de confiance et fausses alarmes.

    python exp_rejet.py --reglage   # choisit la mesure de doute et les seuils (environ 30 s)
    python exp_rejet.py             # mesure sur le test avec les réglages de config.py (environ 1 min)

Chaîne complète : nettoyer() (étape 8) -> caractéristiques -> DTW -> doute -> décision.
Deux modes, chacun avec son seuil (les distances ne sont pas les mêmes) :
  - voix inconnue : références = commandes des autres locuteurs ;
  - voix enrôlée  : références = répétitions 1 à 5 du locuteur.
Partage réglage / test (aucun fichier dans les deux) :
  - vraies commandes : répétitions 1 à 5 / 6 à 8 (en voix enrôlée, pour le réglage, la répétition
    testée est retirée des références : 4 références par mot au lieu de 5) ;
  - faux mots : inconnus « bonjour », « nieuweul » et silence 1 / « aller », « demal », « gnam »
    et silences 2 et 3 (voir config.py).
Fausse alarme = un silence ou un mot inconnu accepté : la lampe réagit alors qu'on ne lui a rien demandé.
"""
import argparse
import time
from pathlib import Path

import numpy as np
import pandas as pd
from joblib import Parallel, delayed

from bruit import bruiter, puissance_active
from caracteristiques import extraire
from confiance import SCORES, decider, scores, seuil_equilibre
from config import CFG
from donnees import charger_commandes, lire_audio, mots_seulement, sans_mauvais
from dtw import distances_aux_references
from evaluation import ic_wilson
from nettoyage import nettoyer

SEUILS = {"inconnue": "rejet_seuil_inconnue", "enrolee": "rejet_seuil_enrolee"}


def partie(ligne):
    """'reglage' ou 'test' pour une ligne de la table du corpus."""
    if ligne.commande == "inconnu":
        return "reglage" if ligne.rep in CFG.rejet_reps_inconnu_reglage else "test"
    if ligne.commande == "silence":
        return "reglage" if ligne.rep in CFG.rejet_reps_silence_reglage else "test"
    return "reglage" if ligne.rep in CFG.reps_reference else "test"


def references(T, loc, mode, rep_exclue=None):
    M = mots_seulement(T)
    if mode == "inconnue":
        return M[M.locuteur != loc]
    R = M[(M.locuteur == loc) & M.rep.isin(CFG.reps_reference)]
    return R[R.rep != rep_exclue] if rep_exclue is not None else R


def interroger_locuteur(T, F_ref, loc, mode, F_req=None, seulement_test=False):
    """Toutes les requêtes d'un locuteur dans un mode : commande reconnue et doutes.

    F_req : caractéristiques des requêtes (défaut : F_ref, c.-à-d. signaux sans bruit ajouté).
    """
    F_req = F_ref if F_req is None else F_req
    lignes = []
    for q in T[T.locuteur == loc].itertuples():
        p = partie(q)
        if (seulement_test and p != "test") or q.chemin not in F_req:
            continue
        exclue = q.rep if (mode == "enrolee" and p == "reglage" and q.commande in CFG.commandes) else None
        R = references(T, loc, mode, exclue)
        etiquettes = list(R.commande)
        d = distances_aux_references(F_req[q.chemin], [F_ref[c] for c in R.chemin])
        lignes.append(dict(mode=mode, locuteur=loc, fichier=Path(q.chemin).name, partie=p,
                           type="commande" if q.commande in CFG.commandes else q.commande,
                           vrai=q.commande, rep=q.rep, predit=etiquettes[int(np.argmin(d))],
                           **scores(d, etiquettes)))
    return lignes


def tous_les_essais(T, F, **kw):
    taches = [(loc, mode) for mode in SEUILS for loc in sorted(T.locuteur.unique())]
    res = Parallel(n_jobs=-1)(delayed(interroger_locuteur)(T, F, loc, mode, **kw) for loc, mode in taches)
    return pd.DataFrame([l for r in res for l in r])


def bilan(E, score, seuil):
    """Résultats d'un ensemble d'essais pour un seuil : sur les commandes et sur les faux mots."""
    acc = np.array([decider(1, d, seuil) is not None for d in E[score]])
    cmd = (E.type == "commande").to_numpy()
    concept = lambda c: c.partition("_")[0]
    juste = np.array([concept(v) == concept(p) for v, p in zip(E.vrai, E.predit)])
    mot_juste = (E.vrai == E.predit).to_numpy()
    n_cmd, n_faux = cmd.sum(), (~cmd).sum()
    return dict(
        n_commandes=n_cmd, n_faux_mots=n_faux,
        faux_rejets=np.mean(~acc[cmd]) if n_cmd else np.nan,
        action_juste=np.mean(acc[cmd] & juste[cmd]) if n_cmd else np.nan,     # la lampe fait ce qu'on veut
        action_fausse=np.mean(acc[cmd] & ~juste[cmd]) if n_cmd else np.nan,   # la lampe fait le contraire
        mot_parmi_acceptes=np.mean(mot_juste[cmd & acc]) if (cmd & acc).any() else np.nan,
        fausses_alarmes=np.mean(acc[~cmd]) if n_faux else np.nan,
        fa_silence=np.mean(acc[(E.type == "silence").to_numpy()]) if (E.type == "silence").any() else np.nan,
        fa_inconnu=np.mean(acc[(E.type == "inconnu").to_numpy()]) if (E.type == "inconnu").any() else np.nan,
        n_fausses_alarmes=int(acc[~cmd].sum()),
    )


# ------------------------------------------------------------------ réglage
def reglage(E):
    R = E[E.partie == "reglage"]
    lignes = []
    for mode in SEUILS:
        Rm = R[R["mode"] == mode]
        for score in SCORES:
            vrais = Rm[Rm.type == "commande"][score]
            faux = Rm[Rm.type != "commande"][score]
            s, fr, fa = seuil_equilibre(vrais, faux)
            lignes.append(dict(mode=mode, score=score, seuil=s, faux_rejets=fr, fausses_alarmes=fa,
                               erreur_equilibree=(fr + fa) / 2, n_vrais=len(vrais), n_faux=len(faux)))
    G = pd.DataFrame(lignes)
    G.to_csv(CFG.dossier_resultats / "etape9_reglage.csv", index=False, float_format="%.4f")
    print("Réglage (répétitions 1 à 5 ; bonjour, nieuweul, silence 1) :")
    print(G.to_string(index=False, float_format=lambda v: f"{v:.3f}"))
    moy = G.groupby("score").erreur_equilibree.mean()
    score = moy.idxmin()
    print(f"\nMesure retenue : « {score} » (erreur équilibrée moyenne {100 * moy[score]:.1f} % "
          f"contre {100 * moy.drop(score).iloc[0]:.1f} %). À recopier dans config.py :")
    print(f'    rejet_score: str = "{score}"')
    for mode, nom in SEUILS.items():
        print(f"    {nom}: object = {G[(G['mode'] == mode) & (G.score == score)].seuil.iloc[0]:.4f}")


# ------------------------------------------------------------------ mesure
def condition_bruitee(T, F, nom_bruit, snr, ps_ref):
    """Essais de test avec bruit : commandes et mots inconnus au SNR voulu ; silences avec un bruit
    de même niveau absolu que pour un mot typique (ps_ref) - un silence n'a pas de parole pour fixer le SNR."""
    tests = T[[partie(l) == "test" for l in T.itertuples()]]
    F_req = {}
    for l in tests.itertuples():
        y = bruiter(l.chemin, nom_bruit, snr, ps=ps_ref if l.commande == "silence" else None)
        F_req[l.chemin] = extraire(nettoyer(y))
    lignes = [l for loc in sorted(T.locuteur.unique()) for mode in SEUILS
              for l in interroger_locuteur(T, F, loc, mode, F_req, seulement_test=True)]
    return pd.DataFrame(lignes).assign(bruit=Path(nom_bruit).stem, snr=snr)


def texte(p, n):
    bas, haut = ic_wilson(round(p * n), n)
    return f"{100 * p:5.1f} % [{100 * bas:4.1f} ; {100 * haut:5.1f}]"


def mesure(T, F, E):
    score = CFG.rejet_score
    seuils = {mode: getattr(CFG, nom) for mode, nom in SEUILS.items()}
    if any(s is None for s in seuils.values()):
        raise SystemExit("Seuils non réglés : lancer d'abord python exp_rejet.py --reglage")
    print(f"Mesure de doute « {score} », seuils : {seuils}\n")

    # 1. Sans bruit ajouté
    test = E[E.partie == "test"]
    lignes = []
    for mode in SEUILS:
        Em = test[test["mode"] == mode]
        for nom, seuil in (("sans seuil", None), ("avec seuil", seuils[mode])):
            lignes.append(dict(mode=mode, regle=nom, bruit="propre", snr=np.inf, **bilan(Em, score, seuil)))
        b = bilan(Em, score, seuils[mode])
        print(f"--- {'Voix inconnue' if mode == 'inconnue' else 'Voix enrôlée'}, test, sans bruit ajouté")
        print(f"  fausses alarmes   : {texte(b['fausses_alarmes'], b['n_faux_mots'])} "
              f"({b['n_fausses_alarmes']} sur {b['n_faux_mots']} ; silences {100 * b['fa_silence']:.0f} %, "
              f"mots inconnus {100 * b['fa_inconnu']:.0f} %)   [sans seuil : 100 %]")
        print(f"  faux rejets       : {texte(b['faux_rejets'], b['n_commandes'])}   (vraie commande ignorée)")
        print(f"  action juste      : {100 * b['action_juste']:.1f} %, action fausse : "
              f"{100 * b['action_fausse']:.1f} %, mot juste parmi les acceptés : {100 * b['mot_parmi_acceptes']:.1f} %")
        fa = Em[(Em.type != "commande") & (Em[score] <= seuils[mode])]
        if len(fa):
            print("  faux mots acceptés :", ", ".join(f"{f} -> {p}" for f, p in zip(fa.fichier, fa.predit)))

    # 2. Avec bruit (nettoyage compris)
    M = mots_seulement(T)
    ps_ref = float(np.median([puissance_active(lire_audio(c)) for c in M.chemin]))
    conditions = [(b, s) for b in CFG.bruits for s in (20, 10, 5, 0)]
    t0 = time.time()
    B = pd.concat(Parallel(n_jobs=-1)(delayed(condition_bruitee)(T, F, b, s, ps_ref) for b, s in conditions))
    print(f"\n{len(conditions)} conditions bruitées en {time.time() - t0:.0f} s")
    for (mode, b, s), g in B.groupby(["mode", "bruit", "snr"]):
        for nom, seuil in (("sans seuil", None), ("avec seuil", seuils[mode])):
            lignes.append(dict(mode=mode, regle=nom, bruit=b, snr=s, **bilan(g, score, seuil)))
    tableau = pd.DataFrame(lignes)
    tableau.to_csv(CFG.dossier_resultats / "etape9_rejet.csv", index=False, float_format="%.4f")
    pd.concat([E.assign(bruit="propre", snr=np.inf), B]).to_csv(
        CFG.dossier_resultats / "etape9_essais.csv", index=False)

    vue = tableau[tableau["mode"] == "inconnue"].copy()
    for col in ("action_juste", "action_fausse", "faux_rejets", "fausses_alarmes"):
        vue[col] = (100 * vue[col]).round(1)
    print("\nVoix inconnue, avec bruit (%) : la lampe fait ce qu'on veut / le contraire / rien ; fausses alarmes")
    print(vue.pivot_table(index=["bruit", "snr"], columns="regle",
                          values=["action_juste", "action_fausse", "fausses_alarmes"]).to_string())
    figures(E, tableau, score, seuils)


def figures(E, tableau, score, seuils):
    from matplotlib.figure import Figure

    # 1. Faux rejets contre fausses alarmes selon le seuil, sur le test (pour voir le compromis)
    fig = Figure(figsize=(12, 5))
    axes = fig.subplots(1, 2)
    test = E[E.partie == "test"]
    for a, mode in zip(axes, SEUILS):
        Em = test[test["mode"] == mode]
        for k, sc in enumerate(SCORES):
            v = np.sort(Em[sc].unique())
            fr = [np.mean(Em[Em.type == "commande"][sc] > s) for s in v]
            fa = [np.mean(Em[Em.type != "commande"][sc] <= s) for s in v]
            a.plot(100 * np.array(fa), 100 * np.array(fr), color=f"C{k}", label=f"doute = {sc}")
        b = bilan(Em, score, seuils[mode])
        a.plot(100 * b["fausses_alarmes"], 100 * b["faux_rejets"], "ko", label="seuil retenu (réglé à part)")
        a.set_xlabel("fausses alarmes : silences et mots inconnus acceptés (%)")
        a.set_ylabel("faux rejets : vraies commandes ignorées (%)")
        a.set_title("Voix inconnue" if mode == "inconnue" else "Voix enrôlée")
        a.grid(alpha=0.3)
        a.legend()
    fig.suptitle("Compromis selon le seuil, sur le test (chaque point de la courbe = un seuil)")
    fig.tight_layout()
    fig.savefig(CFG.dossier_resultats / "etape9_compromis.png", dpi=150)

    # 2. Avec bruit : ce que fait la lampe, sans et avec seuil (voix inconnue)
    t = tableau[(tableau["mode"] == "inconnue") & (tableau.bruit != "propre")]
    bruits = sorted(t.bruit.unique())
    fig = Figure(figsize=(15, 4.5))
    axes = fig.subplots(1, len(bruits), sharey=True)
    snrs = sorted(t.snr.unique())
    for a, b in zip(axes, bruits):
        for k, (regle, decal) in enumerate((("sans seuil", -0.18), ("avec seuil", 0.18))):
            g = t[(t.bruit == b) & (t.regle == regle)].set_index("snr").loc[snrs]
            x = np.arange(len(snrs)) + decal
            j, f = 100 * g.action_juste.values, 100 * g.action_fausse.values
            a.bar(x, j, 0.34, color="tab:green", label="ce qu'on veut" if k == 0 else None)
            a.bar(x, f, 0.34, bottom=j, color="tab:red", label="le contraire" if k == 0 else None)
            a.bar(x, 100 - j - f, 0.34, bottom=j + f, color="lightgray", label="rien" if k == 0 else None,
                  hatch="//" if regle == "avec seuil" else None)
        a.set_xticks(range(len(snrs)), [f"{s:g} dB\nsans | avec" for s in snrs], fontsize=8)
        a.set_title(b)
    axes[0].set_ylabel("vraies commandes (%)")
    fig.legend(*axes[0].get_legend_handles_labels(), loc="lower center", ncol=3, fontsize=9)
    fig.suptitle("Voix inconnue, avec bruit et nettoyage : ce que fait la lampe, sans seuil | avec seuil de confiance")
    fig.tight_layout(rect=(0, 0.07, 1, 1))
    fig.savefig(CFG.dossier_resultats / "etape9_bruit.png", dpi=150)
    print(f"\nFigures : etape9_compromis.png, etape9_bruit.png dans {CFG.dossier_resultats}")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--reglage", action="store_true", help="choisir la mesure de doute et les seuils")
    args = p.parse_args()
    T = sans_mauvais(charger_commandes())
    t0 = time.time()
    F = {c: extraire(nettoyer(lire_audio(c))) for c in T.chemin}
    E = tous_les_essais(T, F)
    print(f"{len(E)} essais sans bruit ajouté en {time.time() - t0:.0f} s\n")
    reglage(E) if args.reglage else mesure(T, F, E)


if __name__ == "__main__":
    main()
