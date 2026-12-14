"""Contrôle à l'oreille des enregistrements douteux (étape 4).

    python controle_ecoute.py            # écoute les fichiers douteux pas encore jugés
    python controle_ecoute.py --liste    # affiche seulement la liste et les raisons
    python controle_ecoute.py --tout     # réécoute aussi ceux déjà jugés

1. Un contrôle automatique de l'énergie repère les fichiers suspects : mot peut-être
   coupé au début ou à la fin des 2 s, presque muet, très faible, ou son dans un « silence ».
   Ce contrôle se trompe parfois : c'est pour cela qu'on écoute.
2. Pour chaque fichier : le programme le joue, puis vous tapez
      b = bon, m = mauvais, r = réécouter, e = réenregistrer (le locuteur doit être là),
      q = quitter (on reprend plus tard où on s'était arrêté).
3. Les avis sont gardés dans donnees/commandes/controle_ecoute.csv.
   Un fichier réenregistré remplace l'ancien, qui est d'abord copié dans
   donnees/commandes/_remplaces/.
"""
import argparse
import csv
import shutil
from datetime import date
from pathlib import Path

import numpy as np
import soundfile as sf

from config import CFG
from donnees import charger_commandes, lire_audio
from micro import enregistrer, jouer

JOURNAL = CFG.racine_donnees / "controle_ecoute.csv"
DOSSIER_REMPLACES = CFG.racine_donnees / "_remplaces"


def raisons_suspectes(x, est_silence):
    """Liste des raisons de douter d'un enregistrement (liste vide = rien à signaler).

    Trames de 10 ms ; une trame est « active » si son énergie dépasse de 15 dB
    le bruit de fond du fichier (10e percentile des énergies).
    """
    n = CFG.n_pas
    e = 10 * np.log10(np.mean(x[: len(x) // n * n].reshape(-1, n) ** 2, axis=1) + 1e-12)
    actives = np.flatnonzero(e > np.percentile(e, 10) + 15)
    if est_silence:
        return [f"son dans un silence ({len(actives) * 10} ms actifs)"] if len(actives) > 20 else []
    raisons = []
    if len(actives) < 10:
        raisons.append(f"presque muet ({len(actives) * 10} ms actifs)")
    else:
        if actives[0] < 3:
            raisons.append("peut-être coupé au DÉBUT (le son commence dès le départ)")
        if actives[-1] > len(e) - 4:
            raisons.append("peut-être coupé à la FIN (le son dure jusqu'au bout)")
    pic = np.abs(x).max()
    if pic < 0.05:
        raisons.append(f"très faible (pic {pic:.3f})")
    return raisons


def fichiers_douteux(T):
    douteux = []
    for ligne in T.itertuples():
        r = raisons_suspectes(lire_audio(ligne.chemin), ligne.commande == "silence")
        if r:
            douteux.append((ligne, r))
    return douteux


def lire_journal():
    if not JOURNAL.exists():
        return {}
    with open(JOURNAL, newline="") as f:
        return {l["fichier"]: l for l in csv.DictReader(f)}


def ecrire_journal(journal):
    with open(JOURNAL, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["fichier", "avis", "raisons", "date"], lineterminator="\n")
        w.writeheader()
        w.writerows(sorted(journal.values(), key=lambda l: l["fichier"]))


def mot_a_dire(commande):
    if commande in CFG.mots:
        return CFG.mots[commande].upper()
    return "(ne rien dire)" if commande == "silence" else "le même mot inconnu que la première fois"


def reenregistrer(ligne):
    """Réenregistre un fichier à l'identique (nom, format). Renvoie True si remplacé."""
    print(f"   Le locuteur {ligne.locuteur} doit dire : {mot_a_dire(ligne.commande)}")
    while True:
        input("   Entrée, puis parlez (2 s)... ")
        x = enregistrer(CFG.duree_enregistrement)
        pic = np.abs(x).max()
        if ligne.commande != "silence" and pic < 0.02:
            print("   Trop faible ou muet : on recommence.")
            continue
        if pic >= 0.99:
            print("   Saturé (trop près du micro) : on recommence.")
            continue
        r = raisons_suspectes(x, ligne.commande == "silence")
        print("   Contrôle automatique :", "; ".join(r) if r else "rien à signaler")
        jouer(x)
        choix = input("   Garder ce nouvel enregistrement ? (o = oui, n = recommencer, a = abandonner) ").lower()
        if choix == "a":
            return False
        if choix == "o":
            chemin = Path(ligne.chemin)
            DOSSIER_REMPLACES.mkdir(exist_ok=True)
            shutil.copy2(chemin, DOSSIER_REMPLACES / chemin.name)
            sf.write(chemin, x, CFG.fs, subtype="PCM_16")
            print(f"   Remplacé (ancien gardé dans {DOSSIER_REMPLACES.name}/)")
            return True


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--liste", action="store_true", help="afficher la liste sans écouter")
    p.add_argument("--tout", action="store_true", help="réécouter aussi les fichiers déjà jugés")
    args = p.parse_args()

    douteux = fichiers_douteux(charger_commandes())
    journal = lire_journal()
    print(f"{len(douteux)} fichiers douteux, dont {sum(Path(l.chemin).name in journal for l, _ in douteux)} déjà jugés.\n")

    if args.liste:
        for ligne, raisons in douteux:
            avis = journal.get(Path(ligne.chemin).name, {}).get("avis", "à écouter")
            print(f"{Path(ligne.chemin).name:24s} [{avis:9s}] {' ; '.join(raisons)}")
        return

    a_faire = [(l, r) for l, r in douteux if args.tout or Path(l.chemin).name not in journal]
    for k, (ligne, raisons) in enumerate(a_faire, 1):
        nom = Path(ligne.chemin).name
        print(f"[{k}/{len(a_faire)}] {nom}   mot attendu : {mot_a_dire(ligne.commande)}")
        print(f"   Raison : {' ; '.join(raisons)}")
        while True:
            jouer(lire_audio(ligne.chemin))
            choix = input("   b = bon, m = mauvais, r = réécouter, e = réenregistrer, q = quitter : ").lower()
            if choix == "r":
                continue
            if choix == "q":
                ecrire_journal(journal)
                print(f"Avis enregistrés dans {JOURNAL}. Relancez pour reprendre.")
                return
            if choix == "e":
                avis = "refait" if reenregistrer(ligne) else "mauvais"
            elif choix in ("b", "m"):
                avis = "bon" if choix == "b" else "mauvais"
            else:
                print("   Réponse non comprise.")
                continue
            journal[nom] = dict(fichier=nom, avis=avis, raisons=" ; ".join(raisons), date=str(date.today()))
            ecrire_journal(journal)      # après chaque avis : rien n'est perdu si on ferme
            break

    mauvais = [l["fichier"] for l in journal.values() if l["avis"] == "mauvais"]
    print(f"\nTerminé. {len(mauvais)} fichier(s) jugé(s) mauvais et pas encore refait(s) :")
    for m in mauvais:
        print("  ", m)
    if mauvais:
        print("Pour les refaire avec le locuteur : relancez avec --tout et tapez e sur ces fichiers.")


if __name__ == "__main__":
    main()
