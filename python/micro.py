"""Accès au micro, avec choix automatique du bon périphérique.

Pourquoi : sous Linux avec Anaconda, le périphérique « default » peut être la
prise casque (vide) au lieu du micro intégré. Sur un ThinkPad, par exemple, le
micro intégré est un micro numérique (DMIC) sur hw:0,6 (48 kHz) et hw:0,7 (16 kHz).

    python micro.py       # liste les entrées, leur niveau, et le micro retenu

Pour forcer un micro : CFG.micro = nom (ou partie du nom) ou numéro du périphérique.
"""
from functools import lru_cache

import numpy as np
import sounddevice as sd

from config import CFG


def entrees_16k():
    """Numéros des périphériques d'entrée qui acceptent 16 kHz mono."""
    ok = []
    for i, d in enumerate(sd.query_devices()):
        if d["max_input_channels"] < 1:
            continue
        try:
            sd.check_input_settings(device=i, samplerate=CFG.fs, channels=1, dtype="float32")
            ok.append(i)
        except Exception:
            pass
    return ok


def niveau_db(device, duree=0.3):
    """Niveau moyen (dB) capté par un périphérique pendant duree secondes."""
    x = sd.rec(int(duree * CFG.fs), samplerate=CFG.fs, channels=1, dtype="float32", device=device)
    sd.wait()
    return 10 * np.log10(np.mean(x ** 2) + 1e-12)


@lru_cache(maxsize=1)
def choisir_micro():
    """Renvoie le numéro du micro à utiliser (choisi une seule fois par lancement).

    CFG.micro = "auto" : parmi les entrées à 16 kHz, celle qui capte le plus de son
    ambiant (une entrée sans micro branché donne environ -85 dB, un vrai micro -60 dB
    ou plus dans une pièce calme).
    """
    if CFG.micro != "auto":
        return CFG.micro
    candidats = entrees_16k()
    if not candidats:
        raise RuntimeError("Aucune entrée audio n'accepte 16 kHz.")
    return max(candidats, key=niveau_db)


def enregistrer(duree=CFG.duree_enregistrement):
    """Enregistre duree secondes au micro. Renvoie un vecteur float64 à CFG.fs."""
    x = sd.rec(int(duree * CFG.fs), samplerate=CFG.fs, channels=1,
               dtype="float32", device=choisir_micro())
    sd.wait()
    return x[:, 0].astype(np.float64)


@lru_cache(maxsize=1)
def choisir_sortie():
    """Renvoie (périphérique, fs) pour jouer un son.

    La sortie par défaut peut refuser 16 kHz (périphérique matériel brut) : on prend
    alors une sortie qui l'accepte (« default », « sysdefault »...), sinon on jouera à 48 kHz.
    """
    sorties = [i for i, d in enumerate(sd.query_devices()) if d["max_output_channels"] > 0]
    sorties.sort(key=lambda i: "default" not in sd.query_devices(i)["name"])   # « default » en premier
    for device in [None] + sorties:
        try:
            sd.check_output_settings(device=device, samplerate=CFG.fs, channels=1, dtype="float32")
            return device, CFG.fs
        except Exception:
            pass
    return None, 48000


def jouer(x):
    """Joue le signal x (à CFG.fs) et attend la fin."""
    device, fs = choisir_sortie()
    if fs != CFG.fs:
        from scipy.signal import resample_poly
        x = resample_poly(x, fs, CFG.fs)
    sd.play(np.asarray(x, dtype=np.float32), fs, device=device)
    sd.wait()


if __name__ == "__main__":
    for i in entrees_16k():
        print(f"{i:3d}  {sd.query_devices(i)['name'][:45]:45s}  {niveau_db(i, 0.5):6.1f} dB")
    m = choisir_micro()
    print(f"Micro retenu : {m} ({sd.query_devices(m)['name']})")
