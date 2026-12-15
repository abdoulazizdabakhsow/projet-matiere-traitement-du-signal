"""Écran de contrôle (étape 13) : un petit serveur Flask autour du Reconnaisseur.

Tout le traitement du signal reste en Python (dossier python/) : ce serveur ne fait que
recevoir les demandes de la page web, appeler les mêmes fonctions que les mesures
(bruiter, nettoyer, extraire, DTW, décision) et renvoyer les résultats à afficher.
La page (templates/index.html, static/) ne calcule rien : elle dessine.

    cd interface
    python app.py            # puis ouvrir http://localhost:5000
    python app.py --port 5001   # si le port 5000 est déjà pris
    python app.py --lampe http://lampe.local:8000   # étape 15 : pilote aussi la vraie lampe (Raspberry Pi)

Le micro est celui de micro.py (choix automatique de la bonne entrée), comme pour enrolement.py.
"""
import io
import json
import sys
import threading
import time
import urllib.request
from pathlib import Path

import numpy as np
import soundfile as sf
from flask import Flask, abort, jsonify, render_template, request, send_file
from joblib import Parallel, delayed
from scipy.signal import resample_poly, stft

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "python"))

from bruit import ajouter_bruit, charger_bruit, generateur, puissance_active   # noqa: E402
from caracteristiques import extraire                                        # noqa: E402
from config import CFG                                                       # noqa: E402
from donnees import charger_commandes, lire_audio, mots_seulement, sans_mauvais   # noqa: E402
from enrolement import (DOSSIER as DOSSIER_UTILISATEURS, chemin_reference,    # noqa: E402
                        enregistrer_reference, fichiers_utilisateur, verifier_prise)
from nettoyage import nettoyer                                               # noqa: E402
from reconnaisseur import Reconnaisseur                                      # noqa: E402

app = Flask(__name__)
ICONES = (Path(__file__).resolve().parent / "static" / "icones.svg").read_text()   # Lucide, licence ISC
VERROU = threading.Lock()          # un seul micro, une seule analyse à la fois

NOMS_BRUITS = {"white_noise.wav": "Bruit blanc", "running_tap.wav": "Robinet",
               "doing_the_dishes.wav": "Vaisselle", "ventilateur.wav": "Ventilateur"}


# ------------------------------------------------------------------ références
def _caracteristiques(chemin):
    return extraire(nettoyer(lire_audio(chemin)))


print("Chargement du corpus (caractéristiques des références)...")
_T = sans_mauvais(charger_commandes())
_M = mots_seulement(_T)
CORPUS = dict(F=Parallel(n_jobs=-1)(delayed(_caracteristiques)(c) for c in _M.chemin),
              cmd=list(_M.commande), loc=list(_M.locuteur))
# fichiers de test proposés à l'écran : répétitions 6 à 8 (jamais des références d'enrôlement)
EXEMPLES = _T[(_T.commande.isin(CFG.commandes) & _T.rep.isin(CFG.reps_test))
              | (_T.commande.isin(CFG.classes_rejet))]
# puissance typique de la parole : sert de référence pour bruiter un clip sans parole (silence)
PS_PAROLE = float(np.median([puissance_active(lire_audio(c)) for c in _M.chemin[::8]]))
_UTIL = {}                         # nom -> (F, cmd) des références enrôlées, calculées une fois


def refs_utilisateur(nom):
    if nom not in _UTIL:
        f = fichiers_utilisateur(nom)
        _UTIL[nom] = ([extraire(nettoyer(lire_audio(c))) for _, c in f], [cmd for cmd, _ in f])
    return _UTIL[nom]


def reconnaisseur(seuil, exclure=None, utilisateur=None):
    """Reconnaisseur sur le corpus (sans le locuteur testé), plus l'utilisateur en mode mixte."""
    r = Reconnaisseur(seuil)
    garder = [i for i, l in enumerate(CORPUS["loc"]) if l != exclure]
    r.refs_F = [CORPUS["F"][i] for i in garder]
    r.refs_cmd = [CORPUS["cmd"][i] for i in garder]
    r.refs_origine = [f"corpus:{CORPUS['loc'][i]}" for i in garder]
    if utilisateur:
        F, cmd = refs_utilisateur(utilisateur)
        r.refs_F += F
        r.refs_cmd += cmd
        r.refs_origine += [f"utilisateur:{utilisateur}"] * len(F)
    return r


# ------------------------------------------------------------ dessins (données)
def forme_onde(x, n=480):
    """Enveloppe min/max sur n colonnes, pour dessiner le signal sans envoyer 32 000 points."""
    x = x[: len(x) // n * n].reshape(n, -1)
    return dict(min=np.round(x.min(1), 4).tolist(), max=np.round(x.max(1), 4).tolist())


def spectrogramme(x, plage_db=70):
    """Spectrogramme en dB (trames de 25 ms, pas de 10 ms), ramené à 0..255 et à 128 bandes."""
    _, _, Z = stft(x, fs=CFG.fs, window="hamming", nperseg=CFG.n_trame,
                   noverlap=CFG.n_trame - CFG.n_pas, nfft=CFG.nfft)
    P = 10 * np.log10(np.abs(Z[:256]) ** 2 + 1e-12)           # 0 à 8 kHz, 256 cases
    P = P.reshape(128, 2, -1).mean(1)                           # 128 bandes de 62,5 Hz
    P = np.clip((P - (P.max() - plage_db)) / plage_db, 0, 1)
    return (P * 255).astype(np.uint8).tolist()            # lignes : fréquences (bas -> haut)


# ---------------------------------------------------------- vraie lampe (étape 15)
LAMPE = dict(url=None)             # adresse du serveur de la Raspberry Pi (raspberry/serveur_lampe.py)


def appeler_lampe(chemin, methode="POST"):
    """Envoie un ordre à la carte. Renvoie {ok, ms, etat | erreur}, sans jamais bloquer plus d'1 s."""
    if not LAMPE["url"]:
        return None
    t0 = time.perf_counter()
    try:
        req = urllib.request.Request(LAMPE["url"].rstrip("/") + chemin, method=methode, data=b"" if methode == "POST" else None)
        with urllib.request.urlopen(req, timeout=1.0) as r:
            etat = json.load(r)["etat"]
        return dict(ok=True, ms=round(1000 * (time.perf_counter() - t0)), etat=etat, url=LAMPE["url"])
    except Exception as e:           # carte éteinte, Wi-Fi coupé... l'écran continue de marcher
        return dict(ok=False, erreur=str(getattr(e, "reason", e)), url=LAMPE["url"])


# ------------------------------------------------------------------- l'analyse
ETAT = dict(brut=None, nom="", locuteur=None, attendu=None, entree=None, nettoye=None, n_micro=0)


def analyser(params):
    """Ajoute le bruit choisi au dernier signal, puis fait tourner toute la chaîne."""
    x0 = ETAT["brut"]
    if x0 is None:
        abort(400, "Aucun signal : enregistrez ou choisissez un fichier.")
    bruit, snr = params.get("bruit") or None, params.get("snr")
    snr = np.inf if snr in (None, "") else float(snr)              # attention : 0 dB est un vrai niveau
    x = x0
    if bruit and np.isfinite(snr):
        ps = puissance_active(x0)
        ps = PS_PAROLE if ETAT["attendu"] in CFG.classes_rejet else ps
        x = ajouter_bruit(x0, charger_bruit(bruit), snr, generateur(ETAT["nom"], bruit), ps)
    seuil = float(params.get("seuil") or CFG.rejet_seuil_inconnue)
    utilisateur = params.get("utilisateur") or None
    r = reconnaisseur(seuil, exclure=ETAT["locuteur"], utilisateur=utilisateur)
    res = r.reconnaitre(x)
    y = res.pop("signal_nettoye")
    res["lampe_reelle"] = appeler_lampe(f"/{res['action']}") if res["action"] else None
    ETAT.update(entree=x, nettoye=y)
    res.update(
        attendu=ETAT["attendu"], source=ETAT["nom"], locuteur_exclu=ETAT["locuteur"],
        n_references=len(r.refs_F), bruit=bruit, snr_ajoute=snr if bruit else None,
        onde_entree=forme_onde(x), onde_nettoyee=forme_onde(y),
        spectre_entree=spectrogramme(x), spectre_nettoye=spectrogramme(y),
        duree=len(x) / CFG.fs,
    )
    return {k: (None if isinstance(v, float) and not np.isfinite(v) else v) for k, v in res.items()}


def charger_signal(x, nom, locuteur=None, attendu=None):
    x = np.asarray(x, dtype=np.float64)
    ETAT.update(brut=x, nom=nom, locuteur=locuteur, attendu=attendu)


# ----------------------------------------------------------------------- pages
@app.get("/")
def accueil():
    return render_template("index.html", icones=ICONES)


@app.get("/api/etat")
def etat():
    from micro import choisir_micro
    import sounddevice as sd
    try:
        micro = sd.query_devices(choisir_micro())["name"]
    except Exception as e:               # pas de micro : l'écran marche quand même avec les fichiers
        micro = f"indisponible ({e})"
    return jsonify(
        mots=CFG.mots, commandes=CFG.commandes, langues=CFG.langues,
        bruits=[dict(fichier=b, nom=NOMS_BRUITS.get(b, b)) for b in CFG.bruits],
        niveaux=CFG.niveaux_bruit, seuil=CFG.rejet_seuil_inconnue, micro=micro,
        n_corpus=len(CORPUS["F"]), locuteurs=sorted(set(CORPUS["loc"])),
        utilisateurs=utilisateurs(), reps_reference=list(CFG.reps_reference),
        lampe=appeler_lampe("/etat", "GET"),
    )


def utilisateurs():
    if not DOSSIER_UTILISATEURS.exists():
        return []
    return [dict(nom=d.name, n=len(fichiers_utilisateur(d.name)))
            for d in sorted(DOSSIER_UTILISATEURS.iterdir()) if d.is_dir()]


@app.post("/api/micro")
def micro():
    from micro import enregistrer
    with VERROU:
        x = enregistrer()
        ETAT["n_micro"] += 1
        charger_signal(x, f"micro_{ETAT['n_micro']:03d}")
        return jsonify(analyser(request.get_json(silent=True) or {}))


@app.post("/api/fichier")
def fichier():
    f = request.files.get("fichier")
    if not f:
        abort(400, "Aucun fichier reçu.")
    try:
        x, fs = sf.read(io.BytesIO(f.read()), dtype="float64")
    except Exception:
        abort(400, "Fichier illisible : choisissez un .wav.")
    if x.ndim > 1:
        x = x.mean(1)
    if fs != CFG.fs:
        x = resample_poly(x, CFG.fs, fs)
    x = x[: int(4 * CFG.fs)]                        # 4 s au plus
    with VERROU:
        charger_signal(x, Path(f.filename).name)
        return jsonify(analyser(request.form))


@app.post("/api/corpus")
def corpus():
    p = request.get_json()
    choix = EXEMPLES[(EXEMPLES.commande == p["commande"])]
    if p.get("locuteur"):
        choix = choix[choix.locuteur == p["locuteur"]]
    if choix.empty:
        abort(404, "Aucun fichier pour ce choix.")
    ligne = choix.sample(1).iloc[0]
    with VERROU:
        # le locuteur du fichier est retiré des références : test honnête « voix inconnue »
        charger_signal(lire_audio(ligne.chemin), Path(ligne.chemin).name, ligne.locuteur, ligne.commande)
        return jsonify(analyser(p))


@app.post("/api/reanalyser")
def reanalyser():
    """Même signal, autres réglages (bruit, niveau, sensibilité, mode) : comparaison immédiate."""
    with VERROU:
        return jsonify(analyser(request.get_json()))


@app.get("/api/audio/<quoi>.wav")
def audio(quoi):
    x = ETAT.get({"entree": "entree", "nettoye": "nettoye"}.get(quoi, ""))
    if x is None:
        abort(404)
    return envoyer_wav(x)


def envoyer_wav(x):
    b = io.BytesIO()
    sf.write(b, np.clip(x, -1, 1), CFG.fs, format="WAV", subtype="PCM_16")
    b.seek(0)
    return send_file(b, mimetype="audio/wav")


# ------------------------------------------------------------------ enrôlement
PRISE = {}                         # dernière prise en attente : (nom, commande, rep, signal)


@app.get("/api/enrolement/<nom>")
def enrolement_etat(nom):
    return jsonify(faits=[f"{cmd}_{r}" for cmd in CFG.commandes for r in CFG.reps_reference
                          if chemin_reference(nom, cmd, r).exists()])


@app.post("/api/enrolement/prise")
def enrolement_prise():
    from micro import enregistrer
    p = request.get_json()
    with VERROU:
        x = enregistrer()
    PRISE.update(nom=p["nom"], commande=p["commande"], rep=int(p["rep"]), x=x)
    return jsonify(probleme=verifier_prise(x), onde=forme_onde(x))


@app.get("/api/enrolement/prise.wav")
def enrolement_ecoute():
    if "x" not in PRISE:
        abort(404)
    return envoyer_wav(PRISE["x"])


@app.post("/api/enrolement/garder")
def enrolement_garder():
    if "x" not in PRISE:
        abort(400, "Aucune prise en attente.")
    enregistrer_reference(PRISE["nom"], PRISE["commande"], PRISE["rep"], PRISE["x"])
    _UTIL.pop(PRISE["nom"], None)                    # références à recalculer
    nom = PRISE["nom"]
    PRISE.clear()
    return jsonify(n=len(fichiers_utilisateur(nom)), utilisateurs=utilisateurs())


@app.errorhandler(400)
@app.errorhandler(404)
def erreur(e):
    return jsonify(erreur=e.description), e.code


if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument("--port", type=int, default=5000, help="à changer si 5000 est déjà pris")
    p.add_argument("--lampe", help="adresse du serveur de la Raspberry Pi, par exemple http://lampe.local:8000")
    args = p.parse_args()
    port, LAMPE["url"] = args.port, args.lampe
    if LAMPE["url"]:
        r = appeler_lampe("/etat", "GET")
        print(f"Vraie lampe : {LAMPE['url']} " + (f"joignable ({r['ms']} ms)" if r["ok"] else f"INJOIGNABLE ({r['erreur']})"))
    print(f"{len(CORPUS['F'])} références prêtes. Ouvrez http://localhost:{port}")
    app.run(host="127.0.0.1", port=port, debug=False, threaded=True)
