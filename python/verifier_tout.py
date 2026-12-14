"""Étape 11 : point de contrôle. Tout le système fonctionne-t-il de bout en bout ?

    python verifier_tout.py          # environ 30 s
    python verifier_tout.py --micro  # + un essai en direct au micro (dire une commande)

Vérifie, dans l'ordre : les modules (cas tests), le corpus, puis le Reconnaisseur complet
(nettoyage -> MFCC -> DTW -> doute -> décision) sur un locuteur jamais vu, sans bruit, avec bruit,
sur un silence et un mot inconnu, puis avec enrôlement ; mesure le temps de réponse et la mémoire.
"""
import argparse
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

from config import CFG

ICI = Path(__file__).resolve().parent
bilan = []        # (nom, le système a-t-il fonctionné ?)
issues = []       # verdict de chaque essai de reconnaissance : juste, rien, FAUX


def etape(nom, ok, detail="", etiquette=None):
    bilan.append((nom, ok))
    print(f"  [{etiquette or ('OK' if ok else 'ÉCHEC')}] {nom}" + (f" : {detail}" if detail else ""))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--micro", action="store_true", help="essai en direct au micro")
    args = p.parse_args()

    print("1. Cas tests des modules")
    for module in ("evaluation", "confiance", "dtw", "donnees"):
        r = subprocess.run([sys.executable, str(ICI / f"{module}.py")], capture_output=True, text=True, cwd=ICI)
        etape(f"{module}.py", r.returncode == 0, (r.stdout.strip().splitlines() or [""])[-1][:90])

    print("2. Reconnaisseur complet, voix inconnue (références : tous sauf L03 ; test : L03)")
    from bruit import bruiter
    from donnees import charger_commandes, lire_audio, sans_mauvais
    from reconnaisseur import Reconnaisseur
    T = sans_mauvais(charger_commandes())
    t0 = time.time()
    r = Reconnaisseur.depuis_corpus(exclure_locuteur="L03")
    n_refs = len(r.refs_F)
    memoire = sum(F.nbytes for F in r.refs_F) / 1e6
    etape("chargement des références", n_refs > 300,
          f"{n_refs} références en {time.time() - t0:.1f} s, {memoire:.1f} Mo de caractéristiques")
    L = T[T.locuteur == "L03"]
    temps = []

    def essai(chemin, attendu, x=None, titre=""):
        x = lire_audio(chemin) if x is None else x
        res = r.reconnaitre(x)
        temps.append(res["duree_calcul"])
        # « rien » quand une action était attendue = faux rejet : prudent, pas une panne.
        # « FAUX » = la lampe fait le contraire, ou réagit à un silence / mot inconnu.
        verdict = "juste" if res["action"] == attendu else "rien" if res["action"] is None else "FAUX"
        issues.append(verdict)
        etape(f"{titre or Path(chemin).stem}", verdict != "FAUX",
              f"reconnu {res['commande']} (doute {res['doute']:.2f} / seuil {res['seuil']:.2f}) -> "
              f"action {res['action']}, attendu {attendu} ; SNR estimé {res['snr_estime']:.0f} dB, "
              f"{'nettoyé' if res['nettoye'] else 'non nettoyé'}", etiquette=verdict)

    for cmd in ("on_fr", "off_wo", "on_pu"):
        c = L[(L.commande == cmd) & (L.rep == 6)].chemin.iloc[0]
        essai(c, cmd.partition("_")[0])
    c = L[(L.commande == "off_fr") & (L.rep == 7)].chemin.iloc[0]
    essai(c, "off", bruiter(c, "running_tap.wav", 10), "off_fr rép. 7 + robinet à 10 dB")
    essai(L[(L.commande == "silence") & (L.rep == 2)].chemin.iloc[0], None, titre="silence (rien attendu)")
    essai(L[(L.commande == "inconnu") & (L.rep == 4)].chemin.iloc[0], None, titre="« demal », mot inconnu (rien attendu)")

    print("3. Enrôlement (mode mixte) : on ajoute les répétitions 1 à 5 de L03 comme si L03 s'était enrôlé")
    for c, cmd in zip(L.chemin, L.commande):
        if cmd in CFG.commandes and int(Path(c).stem[-2:]) in CFG.reps_reference:
            r.ajouter(lire_audio(c), cmd, "utilisateur:L03")
    etape("références après enrôlement", len(r.refs_F) == n_refs + 30, f"{len(r.refs_F) - n_refs} ajoutées")
    c = L[(L.commande == "off_pu") & (L.rep == 8)].chemin.iloc[0]
    essai(c, "off")

    print("4. Temps de réponse")
    etape("temps de calcul par commande", np.median(temps) < 1.0,
          f"médiane {1000 * np.median(temps):.0f} ms, max {1000 * np.max(temps):.0f} ms "
          f"(pour 2 s de son ; {len(r.refs_F)} références)")

    if args.micro:
        print("5. Essai en direct")
        from micro import enregistrer
        input("   Dites une commande (allume_toi, takkal, ...) : Entrée, puis parlez... ")
        res = r.reconnaitre(enregistrer())
        etape("micro", True, f"reconnu {res['commande']} « {res['mot']} », action {res['action']}, "
                             f"doute {res['doute']:.2f}")

    n_ok = sum(ok for _, ok in bilan)
    print(f"\nBilan : {n_ok}/{len(bilan)} vérifications réussies. Essais de reconnaissance : "
          f"{issues.count('juste')} justes, {issues.count('rien')} refusés par prudence (la lampe ne fait "
          f"rien), {issues.count('FAUX')} faux.")
    print("Point de contrôle : la chaîne fonctionne de bout en bout." if n_ok == len(bilan) else
          "Point de contrôle : À REPRENDRE (voir les ÉCHEC ou FAUX ci-dessus).")
    sys.exit(0 if n_ok == len(bilan) else 1)


if __name__ == "__main__":
    main()
