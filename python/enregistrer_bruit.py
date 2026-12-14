"""Enregistre un bruit de fond réel (ventilateur, marché, moteur...) pour l'étape 6.

    python enregistrer_bruit.py ventilateur          # 60 s par défaut
    python enregistrer_bruit.py marche --duree 90

Le fichier est écrit dans donnees/bruits/<nom>.wav (16 kHz, mono, 16 bits).
Pour l'utiliser dans les mesures, ajouter '<nom>.wav' à CFG.bruits dans config.py.
Personne ne doit parler pendant l'enregistrement : on veut le bruit seul.
"""
import argparse
import re

import numpy as np
import soundfile as sf

from config import CFG
from micro import enregistrer


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("nom", help="nom du bruit, lettres minuscules sans accent (ex. ventilateur)")
    p.add_argument("--duree", type=float, default=60, help="durée en secondes (défaut 60)")
    args = p.parse_args()

    if not re.fullmatch(r"[a-z0-9_]+", args.nom):
        p.error("nom : lettres minuscules sans accent, chiffres ou _ seulement")
    sortie = CFG.dossier_bruits / f"{args.nom}.wav"
    if sortie.exists() and input(f"{sortie.name} existe déjà. Remplacer ? (o/n) ").lower() != "o":
        return

    input(f"Enregistrement de {args.duree:.0f} s de bruit « {args.nom} ». "
          "Silence dans la pièce, puis Entrée... ")
    x = enregistrer(args.duree)

    pic = np.abs(x).max()
    niveau = 10 * np.log10(np.mean(x ** 2) + 1e-12)
    print(f"Pic {pic:.2f}, niveau moyen {niveau:.1f} dB")
    if pic >= 0.99:
        print("Attention : saturé. Éloigner le micro de la source et recommencer.")
    elif pic < 0.005:
        print("Attention : presque muet. Le micro est-il coupé ?")
    sf.write(sortie, x, CFG.fs, subtype="PCM_16")
    print(f"Écrit : {sortie}")


if __name__ == "__main__":
    main()
