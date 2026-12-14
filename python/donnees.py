"""Chargement du corpus de commandes et découpages d'évaluation (étape 5).

Équivalent Python de chargerCommandes.m, plus les règles du protocole :
  - voix inconnue : validation croisée par locuteur ;
  - voix enrôlée  : répétitions 1 à 5 = références, 6 à 8 = test.

    python donnees.py      # vérifie le corpus et les découpages
"""
import re
from pathlib import Path

import numpy as np
import pandas as pd
import soundfile as sf

from config import CFG

MOTIF = re.compile(r"^(L\d+)_([a-z0-9_]+)_(\d+)\.wav$")


def charger_commandes(racine=CFG.racine_donnees):
    """Liste les enregistrements du corpus dans une table.

    Colonnes : locuteur ('L01'), commande ('on_wo', 'silence', 'inconnu'),
    concept ('on', 'off', ou la commande pour silence/inconnu), langue ('wo',
    ou '' pour silence/inconnu), rep (entier), chemin (chemin complet).
    """
    lignes, ignores = [], []
    for f in sorted(racine.glob("L*/*.wav")):
        m = MOTIF.match(f.name)
        if not m:
            ignores.append(f.name)
            continue
        loc, cmd, rep = m.group(1), m.group(2), int(m.group(3))
        concept, _, langue = cmd.partition("_")   # 'on_wo' -> 'on', 'wo' ; 'silence' -> 'silence', ''
        lignes.append(dict(locuteur=loc, commande=cmd, concept=concept,
                           langue=langue, rep=rep, chemin=str(f)))
    T = pd.DataFrame(lignes)
    print(f"{len(T)} fichiers, {T.locuteur.nunique()} locuteurs, {T.commande.nunique()} classes")
    if ignores:
        print(f"Attention : {len(ignores)} fichiers ignorés (nom hors motif) : {ignores[:5]}")
    return T


def fichiers_mauvais():
    """Noms des fichiers jugés « mauvais » à l'écoute (controle_ecoute.py) et pas encore refaits."""
    journal = CFG.racine_donnees / "controle_ecoute.csv"
    if not journal.exists():
        return set()
    J = pd.read_csv(journal)
    return set(J.loc[J.avis == "mauvais", "fichier"])


def sans_mauvais(T):
    """Retire de T les fichiers jugés mauvais à l'écoute, et dit lesquels."""
    mauvais = fichiers_mauvais()
    noms = T.chemin.map(lambda c: Path(c).name)    # Path : marche aussi sous Windows
    garder = ~noms.isin(mauvais)
    if (~garder).any():
        print(f"{(~garder).sum()} fichiers jugés mauvais à l'écoute, écartés : "
              + ", ".join(sorted(noms[~garder])))
    return T[garder]


def lire_audio(chemin):
    """Lit un WAV en float64 dans [-1, 1] et vérifie la fréquence d'échantillonnage."""
    x, fs = sf.read(chemin, dtype="float64")
    if fs != CFG.fs:
        raise ValueError(f"{chemin} : {fs} Hz au lieu de {CFG.fs} Hz")
    return x


def mots_seulement(T):
    """Garde les 6 commandes (sans silence ni inconnu)."""
    return T[T.commande.isin(CFG.commandes)]


def decoupage_voix_enrolee(T, locuteur):
    """Voix enrôlée : références = rep 1 à 5 du locuteur, test = ses rep 6 à 8.

    Seules les 6 commandes servent ; silence et inconnu sont évalués à part
    (fausses alarmes, étape 9).
    """
    M = mots_seulement(T)
    du_locuteur = M[M.locuteur == locuteur]
    refs = du_locuteur[du_locuteur.rep.isin(CFG.reps_reference)]
    test = du_locuteur[du_locuteur.rep.isin(CFG.reps_test)]
    return refs, test


def decoupage_voix_inconnue(T, locuteur_test, reps_test=CFG.reps_test):
    """Voix inconnue : on apprend sur les autres locuteurs, on teste sur locuteur_test.

    Entrées
      T             : table renvoyée par charger_commandes
      locuteur_test : 'L03' par exemple
      reps_test     : répétitions du locuteur testé à garder en test. Par défaut
                      6 à 8, pour comparer avec la voix enrôlée sur les MÊMES
                      fichiers ; None = toutes les répétitions (1 à 8).
    Sorties
      app, test     : deux tables (mêmes colonnes que T), 6 commandes seulement
    """
    M = mots_seulement(T)
    app = M[M.locuteur != locuteur_test]
    if reps_test is None:                        # None = toutes les répétitions
        reps_test = range(1, CFG.n_rep + 1)      # 1, 2, ..., 8
    test = M[(M.locuteur == locuteur_test) & (M.rep.isin(reps_test))]
    return app, test


def plis_validation_croisee(T, reps_test=CFG.reps_test):
    """Génère (locuteur_test, app, test) pour chaque locuteur du corpus."""
    for loc in sorted(T.locuteur.unique()):
        app, test = decoupage_voix_inconnue(T, loc, reps_test)
        yield loc, app, test


def verifier_corpus(T):
    """Vérifie que chaque locuteur a bien tous ses fichiers. Renvoie True si tout va bien."""
    ok = True
    attendu = {c: CFG.n_rep for c in CFG.commandes}
    attendu.update(silence=3, inconnu=5)
    compte = T.groupby(["locuteur", "commande"]).size().unstack(fill_value=0)
    for loc, ligne in compte.iterrows():
        for cmd, n in attendu.items():
            if ligne.get(cmd, 0) != n:
                print(f"  {loc} : {ligne.get(cmd, 0)} fichiers '{cmd}' au lieu de {n}")
                ok = False
    print("Corpus complet." if ok else "Corpus incomplet (voir ci-dessus).")
    return ok


def verifier_decoupages(T):
    """Vérifie les règles du protocole sur tous les plis."""
    for loc, app, test in plis_validation_croisee(T):
        assert loc not in set(app.locuteur), f"{loc} est à la fois en apprentissage et en test"
        assert set(test.locuteur) == {loc}, f"le test du pli {loc} contient d'autres locuteurs"
        assert set(test.rep) <= set(CFG.reps_test), f"pli {loc} : répétitions de test hors 6 à 8"
        assert set(app.commande) == set(test.commande) == set(CFG.commandes), f"pli {loc} : commandes manquantes"
        refs, test_enr = decoupage_voix_enrolee(T, loc)
        assert set(test.chemin) == set(test_enr.chemin), f"pli {loc} : tests différents entre les deux cas"
        assert not set(refs.chemin) & set(test_enr.chemin), f"pli {loc} : référence aussi en test"
    n_plis = T.locuteur.nunique()
    _, app, test = next(plis_validation_croisee(T))
    _, test_tout = decoupage_voix_inconnue(T, sorted(T.locuteur.unique())[0], reps_test=None)
    print(f"{n_plis} plis valides. Par pli : {len(app)} fichiers d'apprentissage, "
          f"{len(test)} de test (rep 6 à 8), {len(test_tout)} avec toutes les répétitions.")
    print(f"Total testé : {n_plis * len(test)} fichiers (rep 6 à 8), "
          f"{n_plis * len(test_tout)} (toutes les répétitions).")


if __name__ == "__main__":
    T = charger_commandes()
    verifier_corpus(T)
    verifier_decoupages(T)
    x = lire_audio(T.chemin.iloc[0])
    print(f"Exemple : {Path(T.chemin.iloc[0]).name}, {len(x)} échantillons, "
          f"{len(x) / CFG.fs:.2f} s, pic {np.abs(x).max():.2f}")
