"""Mesures de performance (équivalent de evaluer.m du mini-projet, plus l'action et la langue).

Pour chaque essai on connaît la commande dite (ex. 'on_wo') et la commande reconnue.
On en tire :
  - précision sur le MOT    : commande reconnue == commande dite (hasard : 1/6 = 17 %) ;
  - précision sur l'ACTION  : bon concept, on ou off, quelle que soit la langue (hasard : 50 %) ;
  - précision par langue, matrice de confusion 6 x 6, rappel, précision et F1 par commande ;
  - erreurs « de langue » (bonne action, mauvaise langue) et « d'action » (on <-> off).

Intervalle de confiance à 95 % : méthode de Wilson. La formule du mini-projet
(p ± 1,96 √(p(1-p)/n)) donne ± 0 à 100 % de réussite et peut sortir de [0, 1] ;
Wilson reste juste près de 0 et de 100 %, ce qui compte avec 144 essais seulement.
"""
import numpy as np

from config import CFG


def ic_wilson(k, n, z=1.96):
    """Intervalle de confiance à 95 % d'une proportion k/n (méthode de Wilson) : (bas, haut)."""
    if n == 0:
        return (np.nan, np.nan)
    p = k / n
    centre = (p + z * z / (2 * n)) / (1 + z * z / n)
    demi = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return (centre - demi, centre + demi)


def proportion(ok):
    """Résumé d'une liste de réussites (booléens) : dict(p, bas, haut, n)."""
    ok = np.asarray(ok, dtype=bool)
    bas, haut = ic_wilson(ok.sum(), len(ok))
    return dict(p=ok.mean() if len(ok) else np.nan, bas=bas, haut=haut, n=len(ok))


def concept(commande):
    return commande.partition("_")[0]


def langue(commande):
    return commande.partition("_")[2]


def evaluer(vrais, predits, classes=CFG.commandes):
    """Toutes les mesures pour des listes de commandes dites et reconnues (même longueur)."""
    vrais, predits = list(vrais), list(predits)
    K = len(classes)
    index = {c: i for i, c in enumerate(classes)}

    confusion = np.zeros((K, K), dtype=int)       # ligne = commande dite, colonne = reconnue
    for v, p in zip(vrais, predits):
        if v in index and p in index:
            confusion[index[v], index[p]] += 1
    tp = np.diag(confusion)
    rappel = tp / np.maximum(confusion.sum(axis=1), 1)
    precision = tp / np.maximum(confusion.sum(axis=0), 1)
    f1 = 2 * precision * rappel / np.maximum(precision + rappel, 1e-12)

    mot_ok = [v == p for v, p in zip(vrais, predits)]
    action_ok = [concept(v) == concept(p) for v, p in zip(vrais, predits)]
    erreurs = [(v, p) for v, p in zip(vrais, predits) if v != p]
    return dict(
        mot=proportion(mot_ok),
        action=proportion(action_ok),
        par_langue={l: proportion([ok for ok, v in zip(mot_ok, vrais) if langue(v) == l])
                    for l in CFG.langues},
        action_par_langue={l: proportion([ok for ok, v in zip(action_ok, vrais) if langue(v) == l])
                           for l in CFG.langues},
        confusion=confusion, rappel=rappel, precision=precision, f1=f1, f1_macro=f1.mean(),
        n_erreurs=len(erreurs),
        erreurs_langue=sum(concept(v) == concept(p) for v, p in erreurs),   # bonne action, autre langue
        erreurs_action=sum(concept(v) != concept(p) for v, p in erreurs),   # on <-> off : la lampe se trompe
        classes=tuple(classes),
    )


def texte_proportion(r):
    return f"{100 * r['p']:5.1f} % [{100 * r['bas']:4.1f} ; {100 * r['haut']:5.1f}] (n = {r['n']})"


def afficher(R, titre=""):
    if titre:
        print(f"--- {titre}")
    print(f"  mot    : {texte_proportion(R['mot'])}")
    print(f"  action : {texte_proportion(R['action'])}")
    for l in CFG.langues:
        print(f"  {l} : mot {100 * R['par_langue'][l]['p']:5.1f} %, action {100 * R['action_par_langue'][l]['p']:5.1f} %")
    print(f"  erreurs : {R['n_erreurs']}, dont {R['erreurs_langue']} de langue seulement (lampe correcte) "
          f"et {R['erreurs_action']} d'action (lampe fausse)")


if __name__ == "__main__":
    # Vérifications sur des cas calculables à la main
    assert np.allclose(ic_wilson(144, 144), (0.974, 1.0), atol=1e-3)   # 100 % : l'intervalle n'est pas nul
    bas, haut = ic_wilson(80, 100)
    assert 0.70 < bas < 0.72 and 0.86 < haut < 0.88
    R = evaluer(["on_fr", "on_wo", "off_pu", "off_fr"], ["on_fr", "on_pu", "on_pu", "off_fr"])
    assert R["mot"]["p"] == 0.5 and R["action"]["p"] == 0.75
    assert R["erreurs_langue"] == 1 and R["erreurs_action"] == 1
    afficher(R, "exemple jouet : 2 mots justes sur 4, 3 actions justes sur 4")
    print("Vérifications OK.")
