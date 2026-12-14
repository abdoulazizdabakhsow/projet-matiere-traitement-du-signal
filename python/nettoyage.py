"""Nettoyage du bruit par soustraction spectrale (étape 8), avant la chaîne de reconnaissance.

Principe (Boll, 1979 ; sur-soustraction et plancher de Berouti, 1979) :
  1. Transformée de Fourier à court terme Y(f, t) du signal bruité (trames de 32 ms, recouvrement 75 %).
  2. Spectre du bruit N(f) : moyenne de |Y|² sur les trames les MOINS énergétiques du clip
     (le mot n'occupe qu'environ 30 % des 2 s : les 20 % de trames les plus faibles sont du bruit seul).
  3. Soustraction :  |S|² = max( |Y|² - α N ,  β N )
       α >= 1 : sur-soustraction, retire un peu plus que le bruit moyen (le bruit fluctue) ;
       β > 0  : plancher, laisse un fond de bruit faible et régulier au lieu de « trous » qui
                produisent le bruit musical (petits sifflements aléatoires).
  4. On garde la phase du signal bruité (l'oreille et les MFCC y sont peu sensibles) :
       S = sqrt(|S|² / |Y|²) · Y, puis transformée inverse.

Nettoyer un signal déjà propre l'abîme (97 % -> 90 % en validation) : nettoyer() n'applique
la soustraction que si le SNR estimé est sous CFG.ss_seuil_snr_db (15 dB). Elle sert pour
TOUS les enregistrements, références comprises (les références propres ne sont alors pas touchées).
Essais et choix : resultats/etape8_variantes.txt.

    python nettoyage.py      # effet sur un exemple : SNR avant/après, figure
"""
import numpy as np
from scipy.signal import istft, stft

from config import CFG


def spectre_bruit(P, quantile=CFG.ss_quantile_bruit):
    """Spectre moyen du bruit : moyenne de P (fréquences x trames) sur les trames les plus faibles."""
    energie = P.sum(axis=0)
    calmes = energie <= np.quantile(energie, quantile)
    return P[:, calmes].mean(axis=1, keepdims=True)


def soustraction_spectrale(x, alpha=CFG.ss_alpha, beta=CFG.ss_beta, cfg=CFG):
    """Renvoie le signal x débruité, de même longueur."""
    _, _, Y = stft(x, fs=cfg.fs, window="hann", nperseg=cfg.ss_nperseg,
                   noverlap=cfg.ss_nperseg * 3 // 4)
    P = np.abs(Y) ** 2
    N = spectre_bruit(P)
    S2 = np.maximum(P - alpha * N, beta * N)        # soustraction, avec plancher
    gain = np.sqrt(S2 / np.maximum(P, 1e-20))       # gain réel appliqué à chaque case temps-fréquence
    _, s = istft(gain * Y, fs=cfg.fs, window="hann", nperseg=cfg.ss_nperseg,
                 noverlap=cfg.ss_nperseg * 3 // 4)
    s = s[: len(x)]
    return np.pad(s, (0, len(x) - len(s)))


def snr_estime(x):
    """SNR estimé (dB) d'un enregistrement : parole (trames actives) contre bruit (trames les plus faibles)."""
    from bruit import puissance_active
    n = CFG.n_pas
    e = np.mean(x[: len(x) // n * n].reshape(-1, n) ** 2, axis=1)
    bruit = e[e <= np.quantile(e, CFG.ss_quantile_bruit)].mean()
    return 10 * np.log10(max(puissance_active(x) - bruit, 1e-12) / max(bruit, 1e-20))


def nettoyer(x):
    """Soustraction spectrale seulement si le signal est bruité (SNR estimé < CFG.ss_seuil_snr_db)."""
    return soustraction_spectrale(x) if snr_estime(x) < CFG.ss_seuil_snr_db else x


def verifier():
    from pathlib import Path

    import soundfile as sf
    from matplotlib.figure import Figure
    from scipy.signal import spectrogram

    from bruit import bruiter, puissance_active
    from donnees import charger_commandes, lire_audio

    T = charger_commandes()
    chemin = T[(T.commande == "on_fr") & (T.locuteur == "L01") & (T.rep == 6)].chemin.iloc[0]
    x = lire_audio(chemin)

    # 1. Un signal propre ne doit pas être touché
    print(f"Signal propre : SNR estimé {snr_estime(x):.1f} dB -> "
          f"{'non nettoyé' if nettoyer(x) is x else 'NETTOYÉ'} (seuil {CFG.ss_seuil_snr_db} dB)")

    # 2. SNR avant et après nettoyage (erreur = tout ce qui n'est pas le signal propre)
    print(f"Réglages : α = {CFG.ss_alpha}, β = {CFG.ss_beta}")
    print(f"{'bruit':18s} {'SNR':>4s}   avant   après  (dB, mesuré sur la parole)")
    for nom in CFG.bruits:
        for snr in (10, 5, 0):
            y = bruiter(chemin, nom, snr)
            s = soustraction_spectrale(y)
            apres = 10 * np.log10(puissance_active(x) / np.mean((s - x) ** 2))
            print(f"{Path(nom).stem:18s} {snr:4d}  {snr:6.1f}  {apres:6.1f}")

    # 3. Figure et fichiers à écouter : bruit blanc à 5 dB, avant / après
    dossier = CFG.dossier_resultats / "exemples_nettoyage"
    dossier.mkdir(parents=True, exist_ok=True)
    fig = Figure(figsize=(14, 4))
    axes = fig.subplots(1, 3, sharey=True)
    for nom in ("white_noise.wav", "ventilateur.wav"):
        y = bruiter(chemin, nom, 5)
        s = soustraction_spectrale(y)
        for etat, sig in (("bruite", y), ("nettoye", s)):
            sf.write(dossier / f"{Path(chemin).stem}_{Path(nom).stem}_5dB_{etat}.wav",
                     sig / max(1, np.abs(sig).max()), CFG.fs)
    y = bruiter(chemin, "white_noise.wav", 5)
    for a, (titre, sig) in zip(axes, (("propre", x), ("bruit blanc, 5 dB", y),
                                      ("après soustraction spectrale", soustraction_spectrale(y)))):
        f, t, S = spectrogram(sig, CFG.fs, nperseg=CFG.n_trame, noverlap=CFG.n_trame - CFG.n_pas)
        a.pcolormesh(t, f / 1000, 10 * np.log10(S + 1e-12), shading="auto", vmin=-110, vmax=-30)
        a.set_title(titre)
        a.set_xlabel("temps (s)")
    axes[0].set_ylabel("fréquence (kHz)")
    fig.suptitle(f"{Path(chemin).stem} : soustraction spectrale (α = {CFG.ss_alpha}, β = {CFG.ss_beta})")
    fig.tight_layout()
    fig.savefig(CFG.dossier_resultats / "etape8_spectrogrammes.png", dpi=150)
    print(f"Figure : {CFG.dossier_resultats / 'etape8_spectrogrammes.png'} ; exemples à écouter dans {dossier}")


if __name__ == "__main__":
    verifier()
