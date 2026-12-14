"""Du signal brut aux caractéristiques : VAD, prétraitement, MFCC, deltas, CMVN (étape 7).

Traduction fidèle des fonctions MATLAB du mini-projet (personne A) :
    decouperTrames.m, vad.m, pretraiter.m, bancFiltresMel.m, mesMFCC.m,
    deltas.m, cmvn.m, caracteristiquesA.m
Différences d'écriture à connaître :
  - Python compte à partir de 0 (MATLAB à partir de 1) ;
  - les matrices de trames sont ici UNE LIGNE PAR TRAME (K x N), plus naturel en numpy.

    python caracteristiques.py    # vérifications (contre librosa) et figure de la VAD
"""
from functools import lru_cache

import numpy as np
from scipy.fft import dct
from scipy.signal import get_window, lfilter

from config import CFG


def decouper_trames(x, N=CFG.n_trame, H=CFG.n_pas):
    """Découpe x en trames de N échantillons, décalées de H. Renvoie une matrice K x N.

    K = 1 + (L - N) // H ; un signal plus court qu'une trame est complété par des zéros.
    """
    if len(x) < N:
        x = np.concatenate([x, np.zeros(N - len(x))])
    K = 1 + (len(x) - N) // H
    indices = np.arange(N)[None, :] + H * np.arange(K)[:, None]   # K x N
    return x[indices]


def fenetre(N=CFG.n_trame):
    """Fenêtre « periodic », comme hamming(N, 'periodic') de MATLAB."""
    return get_window(CFG.fenetre, N, fftbins=True)


def vad(x, cfg=CFG):
    """Détection d'activité vocale par énergie.

    Renvoie (debut, fin, info) : x[debut:fin] est le mot (fin exclue, convention Python).
    info : énergie E (dB) de chaque trame, décision parole, niveau du bruit Ebruit.
    Si rien n'est détecté, on garde tout le signal.
    """
    N, H = cfg.n_trame, cfg.n_pas
    T = decouper_trames(x, N, H)
    K = len(T)

    # 1. Énergie (dB) de chaque trame fenêtrée
    E = 10 * np.log10(np.sum((T * fenetre(N)) ** 2, axis=1) + 1e-10)
    # 2. Niveau du bruit de fond : 10e percentile des énergies (même règle que vad.m)
    Ebruit = np.sort(E)[max(0, round(0.10 * K) - 1)]
    # 3. Décision trame par trame. Seuil = bruit de fond + vad_seuil_db (mini-projet) ;
    #    option : au plus vad_plafond_db sous la trame la plus forte. Utile après nettoyage,
    #    quand le fond devient presque silencieux et que le seuil « bruit + 12 dB » tombe trop bas.
    seuil = Ebruit + cfg.vad_seuil_db
    if cfg.vad_plafond_db is not None:
        seuil = max(seuil, E.max() - cfg.vad_plafond_db)
    parole = E > seuil
    # 4. Suppression des détections trop courtes
    bords = np.diff(np.concatenate([[0], parole.astype(int), [0]]))
    for d, f in zip(np.flatnonzero(bords == 1), np.flatnonzero(bords == -1)):
        if f - d < cfg.vad_min_trames:
            parole[d:f] = False
    # 5. Bornes du mot, avec une marge, en échantillons
    k = np.flatnonzero(parole)
    if len(k) == 0:
        debut, fin = 0, len(x)
    else:
        k1 = max(k[0] - cfg.vad_marge, 0)
        k2 = min(k[-1] + cfg.vad_marge, K - 1)
        debut, fin = k1 * H, min(k2 * H + N, len(x))
    return debut, fin, dict(E=E, parole=parole, Ebruit=Ebruit)


def pretraiter(x, cfg=CFG):
    """Centrage, normalisation, VAD, préaccentuation. Renvoie (mot préaccentué, info VAD)."""
    x = x - np.mean(x)
    m = np.max(np.abs(x))
    if m > 0:
        x = x / m
    debut, fin, info = vad(x, cfg)
    info.update(debut=debut, fin=fin)
    y = lfilter([1, -cfg.alpha], [1], x[debut:fin])   # y(n) = x(n) - alpha x(n-1)
    return y, info


@lru_cache(maxsize=None)
def banc_filtres_mel(n_filtres=CFG.n_filtres, nfft=CFG.nfft, fs=CFG.fs):
    """Matrice M x (nfft/2 + 1) des filtres triangulaires sur l'échelle Mel."""
    hz2mel = lambda f: 2595 * np.log10(1 + f / 700)
    mel2hz = lambda m: 700 * (10 ** (m / 2595) - 1)
    f_bords = mel2hz(np.linspace(hz2mel(0), hz2mel(fs / 2), n_filtres + 2))
    b = np.floor((nfft + 1) * f_bords / fs).astype(int)   # case FFT de chaque bord
    Hm = np.zeros((n_filtres, nfft // 2 + 1))
    for m in range(n_filtres):
        g, c, d = b[m], b[m + 1], b[m + 2]
        for k in range(g, c + 1):
            Hm[m, k] = (k - g) / max(c - g, 1)     # flanc montant
        for k in range(c, d + 1):
            Hm[m, k] = (d - k) / max(d - c, 1)     # flanc descendant
    return Hm


def mfcc(y, cfg=CFG):
    """MFCC « à la main ». Renvoie (C, fbank) : K x n_coeffs et K x n_filtres."""
    T = decouper_trames(y, cfg.n_trame, cfg.n_pas)                 # K x N
    X = np.fft.rfft(T * fenetre(cfg.n_trame), n=cfg.nfft, axis=1)    # K x 257
    P = np.abs(X) ** 2 / cfg.nfft                                    # spectre de puissance
    S = P @ banc_filtres_mel(cfg.n_filtres, cfg.nfft, cfg.fs).T      # énergie de chaque filtre
    fbank = np.log(S + 1e-10)                                        # FBANK
    C = dct(fbank, type=2, norm="ortho", axis=1)[:, : cfg.n_coeffs]  # comme dct() de MATLAB
    return C, fbank


def deltas(C, K=2):
    """Coefficients dynamiques par régression sur 2K+1 trames, bords répétés."""
    n_t = len(C)
    Cp = np.concatenate([np.repeat(C[:1], K, axis=0), C, np.repeat(C[-1:], K, axis=0)])
    D = np.zeros_like(C)
    for n in range(1, K + 1):
        D += n * (Cp[K + n: K + n + n_t] - Cp[K - n: K - n + n_t])
    return D / (2 * sum(n * n for n in range(1, K + 1)))


def cmvn(F):
    """Centre et réduit chaque colonne sur l'enregistrement (std avec n - 1, comme MATLAB)."""
    return (F - F.mean(axis=0)) / (F.std(axis=0, ddof=1) + 1e-8)


def extraire(x, cfg=CFG):
    """Signal brut -> 39 caractéristiques par trame (13 MFCC + 13 deltas + 13 delta-deltas, CMVN)."""
    y, _ = pretraiter(x, cfg)
    C, _ = mfcc(y, cfg)
    D1 = deltas(C)
    D2 = deltas(D1)
    return cmvn(np.hstack([C, D1, D2]))


# --------------------------------------------------------------- vérifications
def verifier():
    import librosa
    from matplotlib.figure import Figure

    from donnees import charger_commandes, lire_audio

    # 1. Banc de filtres : notre construction contre celle de librosa (formule Mel HTK, la même)
    Hm = banc_filtres_mel()
    Hl = librosa.filters.mel(sr=CFG.fs, n_fft=CFG.nfft, n_mels=CFG.n_filtres, htk=True, norm=None)
    sommets = np.argmax(Hm, axis=1), np.argmax(Hl, axis=1)
    print(f"Banc Mel : {Hm.shape[0]} filtres x {Hm.shape[1]} cases ; sommets identiques à librosa "
          f"pour {np.sum(sommets[0] == sommets[1])}/{CFG.n_filtres} filtres "
          f"(écart max {np.max(np.abs(sommets[0] - sommets[1]))} case)")

    # 2. MFCC : corrélation coefficient par coefficient avec librosa (critère du mini-projet : > 0,95)
    #    Deux différences de librosa à neutraliser pour comparer la même chose :
    #    - fenêtre (400) plus courte que la FFT (512) : librosa prend des trames de 512 et
    #      centre la fenêtre dedans, donc ses trames sont décalées de (512 - 400) / 2 = 56 échantillons ;
    #    - librosa.feature.mfcc écrête les log-énergies à 80 dB sous le maximum : on part
    #      de son spectre Mel et on applique nous-mêmes log puis DCT.
    from donnees import mots_seulement
    T = charger_commandes()
    decalage = (CFG.nfft - CFG.n_trame) // 2
    corr = []
    for chemin in mots_seulement(T).sample(60, random_state=CFG.graine).chemin:
        y, _ = pretraiter(lire_audio(chemin))
        S = librosa.feature.melspectrogram(
            y=y, sr=CFG.fs, n_fft=CFG.nfft, win_length=CFG.n_trame, hop_length=CFG.n_pas,
            window=CFG.fenetre, center=False, n_mels=CFG.n_filtres, htk=True, norm=None, power=2.0).T
        Cl = dct(np.log(S / CFG.nfft + 1e-10), type=2, norm="ortho", axis=1)[:, : CFG.n_coeffs]
        C, _ = mfcc(y[decalage:])
        n = min(len(C), len(Cl))
        corr.append([np.corrcoef(C[:n, k], Cl[:n, k])[0, 1] for k in range(CFG.n_coeffs)])
    med = np.median(corr, axis=0)
    print("MFCC contre librosa (60 fichiers), corrélation médiane de c0 à c12 :")
    print("   ", " ".join(f"{r:.3f}" for r in med), f"-> {'OK' if med.min() > 0.95 else 'À VÉRIFIER'} (seuil 0,95)")
    chemin = T[(T.commande == "on_wo") & (T.locuteur == "L01")].chemin.iloc[0]

    # 3. Dimensions de la chaîne complète
    F = extraire(lire_audio(chemin))
    print(f"extraire : {F.shape[0]} trames x {F.shape[1]} caractéristiques ; "
          f"moyenne {np.abs(F.mean(0)).max():.1e}, écart-type {F.std(0, ddof=1).mean():.3f}")

    # 4. Figure : la VAD sur un mot de chaque langue
    fig = Figure(figsize=(14, 6))
    axes = fig.subplots(2, 3)
    for k, cmd in enumerate(["on_fr", "on_wo", "on_pu"]):
        chemin = T[(T.commande == cmd) & (T.locuteur == "L01")].chemin.iloc[0]
        x = lire_audio(chemin)
        _, info = pretraiter(x)
        t = np.arange(len(x)) / CFG.fs
        a = axes[0, k]
        a.plot(t, x / np.abs(x).max(), lw=0.5)
        for b in (info["debut"], info["fin"]):
            a.axvline(b / CFG.fs, color="r")
        a.set_title(f"{cmd} « {CFG.mots[cmd]} »")
        tt = (np.arange(len(info["E"])) * CFG.n_pas + CFG.n_trame / 2) / CFG.fs
        a = axes[1, k]
        a.plot(tt, info["E"], label="énergie de la trame")
        a.axhline(info["Ebruit"] + CFG.vad_seuil_db, color="r", ls="--", label="seuil")
        a.set_xlabel("temps (s)")
    axes[0, 0].set_ylabel("amplitude (normalisée)")
    axes[1, 0].set_ylabel("énergie (dB)")
    axes[1, 0].legend()
    fig.suptitle("Détection de parole (VAD) : bornes retenues en rouge (L01, répétition 1)")
    fig.tight_layout()
    sortie = CFG.dossier_resultats / "etape7_vad.png"
    fig.savefig(sortie, dpi=150)
    print(f"Figure : {sortie}")


if __name__ == "__main__":
    verifier()
