"""Fabrication des signaux bruités (étape 6).

Règles :
  - le bruit n'est ajouté qu'aux fichiers à RECONNAÎTRE, jamais aux références ;
  - il est ajouté au clip entier, avant toute la chaîne (détection de parole comprise) ;
  - le SNR est mesuré sur la parole seule (voir puissance_active) ;
  - pour un fichier et un bruit donnés, l'extrait de bruit est toujours le même,
    quel que soit le SNR : d'un niveau à l'autre, seul le volume du bruit change.

Les versions bruitées ne sont pas écrites sur le disque : elles sont refabriquées
à la demande, toujours à l'identique (tirage reproductible).

    python bruit.py     # vérifie les SNR obtenus, écrit des exemples à écouter et une figure
"""
import zlib
from functools import lru_cache
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.signal import resample_poly

from config import CFG
from donnees import lire_audio


@lru_cache(maxsize=None)
def charger_bruit(nom):
    """Lit un bruit de CFG.dossier_bruits : mono, à CFG.fs, centré. Lu une seule fois."""
    b, fs = sf.read(CFG.dossier_bruits / nom, dtype="float64")
    if b.ndim > 1:
        b = b[:, 0]
    if fs != CFG.fs:
        b = resample_poly(b, CFG.fs, fs)    # avec filtre anti-repliement
    b = b - b.mean()
    b.flags.writeable = False               # partagé entre tous les appels : lecture seule
    return b


def puissance_active(x, seuil_db=CFG.snr_seuil_actif_db):
    """Puissance moyenne de x sur ses trames actives (à moins de seuil_db de la plus forte).

    Sur un clip de 2 s où le mot dure environ 0,6 s, la puissance de tout le clip
    sous-estime celle de la parole de 5 dB en moyenne (de 0 à 10 dB selon le fichier).
    """
    n = CFG.n_pas
    trames = x[: len(x) // n * n].reshape(-1, n)
    e = np.mean(trames ** 2, axis=1)
    actives = e >= e.max() * 10 ** (-seuil_db / 10)
    return e[actives].mean()


def generateur(chemin, nom_bruit):
    """Générateur aléatoire propre à un couple (fichier, bruit), identique à chaque exécution.

    zlib.crc32 et non hash() : hash() d'une chaîne change à chaque lancement de Python.
    """
    cle = [CFG.graine, zlib.crc32(Path(chemin).name.encode()), zlib.crc32(nom_bruit.encode())]
    return np.random.default_rng(cle)


def ajouter_bruit(x, b, snr_db, rng, ps=None):
    """Ajoute un extrait de b à x avec le SNR voulu (en dB, inf = rien ajouté).

    g = sqrt(Ps / (Pb · 10^(SNR/10))),  y = x + g · b
    ps : puissance de référence du signal ; par défaut celle de la parole de x.
         À fournir pour un clip sans parole (« silence »), sinon on y mesurerait le bruit de fond.
    """
    if np.isinf(snr_db):
        return x.copy()
    if len(b) < len(x):
        b = np.tile(b, int(np.ceil(len(x) / len(b))))
    debut = rng.integers(0, len(b) - len(x) + 1)   # tiré AVANT le test du SNR : même extrait à tous les niveaux
    extrait = b[debut: debut + len(x)]
    ps = puissance_active(x) if ps is None else ps
    g = np.sqrt(ps / (np.mean(extrait ** 2) * 10 ** (snr_db / 10)))
    return x + g * extrait


def bruiter(chemin, nom_bruit, snr_db, ps=None):
    """Lit un fichier du corpus et renvoie sa version bruitée (reproductible)."""
    x = lire_audio(chemin)
    return ajouter_bruit(x, charger_bruit(nom_bruit), snr_db, generateur(chemin, nom_bruit), ps)


def snr_mesure(x, y):
    """SNR effectivement obtenu (dB) : parole de x contre bruit ajouté y - x."""
    return 10 * np.log10(puissance_active(x) / np.mean((y - x) ** 2))


# --------------------------------------------------------------- vérifications
def verifier(T):
    from matplotlib.figure import Figure   # sans fenêtre : on enregistre seulement l'image
    from scipy.signal import spectrogram

    from donnees import mots_seulement

    test = mots_seulement(T)
    test = test[test.rep.isin(CFG.reps_test)]
    snrs = [s for s in CFG.snrs if np.isfinite(s)]

    # 1. Le SNR obtenu est celui demandé, pour tous les fichiers de test
    pire = 0.0
    for chemin in test.chemin:
        x = lire_audio(chemin)
        for nom in CFG.bruits:
            for s in snrs:
                pire = max(pire, abs(snr_mesure(x, bruiter(chemin, nom, s)) - s))
    print(f"{len(test)} fichiers de test × {len(CFG.bruits)} bruits × {len(snrs)} SNR : "
          f"écart maximal au SNR demandé = {pire:.1e} dB")

    # 2. Reproductible, et même extrait de bruit d'un niveau à l'autre
    c = test.chemin.iloc[0]
    x = lire_audio(c)
    assert np.array_equal(bruiter(c, CFG.bruits[0], 10), bruiter(c, CFG.bruits[0], 10)), "non reproductible"
    b20, b0 = bruiter(c, CFG.bruits[1], 20) - x, bruiter(c, CFG.bruits[1], 0) - x
    assert abs(np.corrcoef(b20, b0)[0, 1] - 1) < 1e-9, "extrait différent selon le SNR"
    print("Reproductible, et même extrait de bruit à tous les SNR.")

    # 3. Exemples à écouter : un fichier par langue, chaque bruit, chaque niveau nommé
    dossier = CFG.dossier_resultats / "exemples_bruit"
    dossier.mkdir(parents=True, exist_ok=True)
    exemples = test[(test.locuteur == "L01") & (test.rep == CFG.reps_test[0]) & (test.concept == "on")]
    for chemin in exemples.chemin:
        nom_fichier = Path(chemin).stem
        sf.write(dossier / f"{nom_fichier}_propre.wav", lire_audio(chemin), CFG.fs)
        for nom in CFG.bruits:
            for niveau, s in CFG.niveaux_bruit.items():
                y = bruiter(chemin, nom, s)
                y = y / max(1.0, np.abs(y).max())       # évite la saturation à l'écriture
                sf.write(dossier / f"{nom_fichier}_{Path(nom).stem}_{niveau}_{s}dB.wav", y, CFG.fs)
    print(f"Exemples à écouter dans {dossier}")

    # 4. Figure pour le rapport : un mot, propre puis trois niveaux de bruit
    chemin = exemples.chemin.iloc[0]
    x = lire_audio(chemin)
    nom = "doing_the_dishes.wav"
    signaux = [("propre", x)] + [(f"{n} ({s} dB)", bruiter(chemin, nom, s)) for n, s in CFG.niveaux_bruit.items()]
    fig = Figure(figsize=(14, 5))
    axes = fig.subplots(2, len(signaux), sharex=True)
    t = np.arange(len(x)) / CFG.fs
    for k, (titre, y) in enumerate(signaux):
        axes[0, k].plot(t, y, lw=0.5)
        axes[0, k].set_ylim(-1, 1)
        axes[0, k].set_title(titre)
        f, tt, S = spectrogram(y, CFG.fs, nperseg=CFG.n_trame, noverlap=CFG.n_trame - CFG.n_pas)
        axes[1, k].pcolormesh(tt, f / 1000, 10 * np.log10(S + 1e-12), shading="auto", vmin=-110, vmax=-30)
        axes[1, k].set_xlabel("temps (s)")
    axes[0, 0].set_ylabel("amplitude")
    axes[1, 0].set_ylabel("fréquence (kHz)")
    fig.suptitle(f"{Path(chemin).stem} : propre et avec le bruit {Path(nom).stem} (SNR mesuré sur la parole)")
    fig.tight_layout()
    sortie = CFG.dossier_resultats / "etape6_bruit.png"
    fig.savefig(sortie, dpi=150)
    print(f"Figure : {sortie}")


if __name__ == "__main__":
    from donnees import charger_commandes
    verifier(charger_commandes())
