"""Étape 15 : petit serveur qui allume ou éteint la vraie lampe (LED ou relais) de la Raspberry Pi.

Le PC fait toute la reconnaissance (interface/app.py) et envoie seulement l'ordre final :
    POST /on    allume
    POST /off   éteint
    GET  /etat  renvoie {"etat": "on" | "off", ...}
(GET /on et GET /off marchent aussi, pour tester depuis un navigateur.)

Uniquement la bibliothèque standard de Python et gpiozero, déjà installée sur Raspberry Pi OS :
rien à installer sur la carte.

    python3 serveur_lampe.py                    # LED sur GPIO 17, port 8000
    python3 serveur_lampe.py --relais-inverse   # module relais actif à l'état bas
    python3 serveur_lampe.py --simulation       # sans carte (sur le PC) : affiche au lieu d'allumer
"""
import argparse
import json
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
p.add_argument("--broche", type=int, default=17, help="numéro GPIO de la LED ou du relais (17 par défaut)")
p.add_argument("--port", type=int, default=8000)
p.add_argument("--relais-inverse", action="store_true",
               help="pour les modules relais qui s'activent quand la broche est à 0 V")
p.add_argument("--simulation", action="store_true", help="pas de GPIO : pour tester sur le PC")
ARGS = p.parse_args()


class LampeSimulee:
    is_lit = False

    def on(self):
        self.is_lit = True

    def off(self):
        self.is_lit = False


if ARGS.simulation:
    LAMPE = LampeSimulee()
else:
    from gpiozero import LED
    LAMPE = LED(ARGS.broche, active_high=not ARGS.relais_inverse, initial_value=False)

DEPART = time.time()
COMPTEUR = {"on": 0, "off": 0}


class Requetes(BaseHTTPRequestHandler):
    def repondre(self, code, contenu):
        corps = json.dumps(contenu).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(corps)))
        self.end_headers()
        self.wfile.write(corps)

    def etat(self):
        return {"etat": "on" if LAMPE.is_lit else "off", "broche": ARGS.broche,
                "simulation": ARGS.simulation, "ordres_recus": COMPTEUR,
                "allumee_depuis_s": round(time.time() - DEPART)}

    def traiter(self):
        chemin = self.path.rstrip("/") or "/etat"
        if chemin in ("/on", "/off"):
            ordre = chemin[1:]
            LAMPE.on() if ordre == "on" else LAMPE.off()
            COMPTEUR[ordre] += 1
            print(f"{time.strftime('%H:%M:%S')}  lampe {'ALLUMÉE' if ordre == 'on' else 'éteinte'}"
                  f"  (demande de {self.client_address[0]})", flush=True)
            self.repondre(200, self.etat())
        elif chemin == "/etat":
            self.repondre(200, self.etat())
        else:
            self.repondre(404, {"erreur": "adresses possibles : /on, /off, /etat"})

    do_GET = do_POST = traiter

    def log_message(self, *args):          # pas de ligne de journal par requête : on affiche les ordres
        pass


if __name__ == "__main__":
    mode = "SIMULATION (aucune broche pilotée)" if ARGS.simulation else f"GPIO {ARGS.broche}"
    print(f"Serveur de la lampe prêt sur le port {ARGS.port}, {mode}.", flush=True)
    print(f"Test depuis un navigateur : http://<adresse de la carte>:{ARGS.port}/on", flush=True)
    try:
        ThreadingHTTPServer(("0.0.0.0", ARGS.port), Requetes).serve_forever()
    except KeyboardInterrupt:
        LAMPE.off()
        print("\nServeur arrêté, lampe éteinte.")
