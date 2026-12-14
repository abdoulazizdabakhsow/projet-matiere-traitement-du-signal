"""Enrôlement d'un utilisateur (étape 10) : il enregistre 5 fois chacune des 6 commandes (30 fichiers).

    python enrolement.py aziz          # session guidée au micro
    python enrolement.py aziz --liste  # ce qui est déjà enregistré

Fichiers : donnees/utilisateurs/<nom>/<nom>_<commande>_<rep>.wav (16 kHz, mono, 16 bits),
hors dépôt comme le reste des données. Une session interrompue reprend où elle s'était arrêtée.
"""
import argparse
import re

import numpy as np
import soundfile as sf

from config import CFG

DOSSIER = CFG.racine_donnees.parent / "utilisateurs"


def chemin_reference(nom, commande, rep):
    return DOSSIER / nom / f"{nom}_{commande}_{rep:02d}.wav"


def fichiers_utilisateur(nom):
    """Liste (commande, chemin) des références déjà enregistrées par l'utilisateur."""
    return [(cmd, chemin_reference(nom, cmd, r)) for cmd in CFG.commandes
            for r in CFG.reps_reference if chemin_reference(nom, cmd, r).exists()]


def verifier_prise(x):
    """Renvoie un message d'erreur si l'enregistrement est inutilisable, sinon None."""
    from controle_ecoute import raisons_suspectes
    pic = np.abs(x).max()
    if pic < 0.02:
        return "trop faible ou muet"
    if pic >= 0.99:
        return "saturé (trop près du micro)"
    r = raisons_suspectes(x, est_silence=False)
    return "; ".join(r) if any("coupé" in m or "muet" in m for m in r) else None


def enregistrer_reference(nom, commande, rep, x):
    chemin = chemin_reference(nom, commande, rep)
    chemin.parent.mkdir(parents=True, exist_ok=True)
    sf.write(chemin, x, CFG.fs, subtype="PCM_16")
    return chemin


def session(nom):
    from micro import enregistrer, jouer
    a_faire = [(c, r) for r in CFG.reps_reference for c in CFG.commandes
               if not chemin_reference(nom, c, r).exists()]       # un tour des 6 mots, 5 fois
    print(f"{len(a_faire)} enregistrements à faire pour « {nom} » (sur {6 * len(CFG.reps_reference)}).")
    for k, (cmd, rep) in enumerate(a_faire, 1):
        while True:
            input(f"[{k}/{len(a_faire)}] Dites « {CFG.mots[cmd].upper()} » ({cmd[-2:].upper()}). "
                  "Entrée, puis parlez (2 s)... ")
            x = enregistrer()
            probleme = verifier_prise(x)
            if probleme:
                print(f"   Problème : {probleme}. On recommence.")
                continue
            jouer(x)
            if input("   Garder ? (o/n) ").lower() != "n":
                enregistrer_reference(nom, cmd, rep, x)
                break
    print(f"Enrôlement terminé : {len(fichiers_utilisateur(nom))} références dans {DOSSIER / nom}")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("nom", help="identifiant de l'utilisateur, minuscules sans accent")
    p.add_argument("--liste", action="store_true")
    args = p.parse_args()
    if not re.fullmatch(r"[a-z0-9_]+", args.nom):
        p.error("nom : lettres minuscules sans accent, chiffres ou _")
    if args.liste:
        f = fichiers_utilisateur(args.nom)
        print(f"{len(f)} références :", ", ".join(sorted({c for c, _ in f})) or "aucune")
    else:
        session(args.nom)


if __name__ == "__main__":
    main()
