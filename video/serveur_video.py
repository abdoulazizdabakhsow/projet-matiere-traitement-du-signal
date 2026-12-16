"""Sert l'animation du guide vidéo (étape 15) et fabrique le fichier MP4 avec la voix.

    python video/serveur_video.py        # depuis projet-matiere/, puis ouvrir http://localhost:8765/video/

Étapes (voir aussi narration.py) :
  1. la page envoie ses sous-titres (POST /sous_titres) ; narration.py les fait lire par la voix ;
  2. « Fabriquer la vidéo » : la page dessine chaque image et l'envoie (POST /image) ; ffmpeg les encode ;
  3. POST /fin : la voix est ajoutée, résultat dans video/guide_fablab_raspberry.mp4.
"""
import argparse
import json
import subprocess
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import narration

RACINE = Path(__file__).resolve().parent.parent          # projet-matiere/
DOSSIER = Path(__file__).resolve().parent
VIDEO_SEULE = DOSSIER / "voix" / "video_sans_son.mp4"
SORTIE = DOSSIER / "guide_fablab_raspberry.mp4"
ETAT = {"ffmpeg": None, "calendrier": None, "n": 0}


class Gestionnaire(SimpleHTTPRequestHandler):
    def repondre(self, code, texte):
        corps = texte.encode()
        self.send_response(code)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(corps)))
        self.end_headers()
        self.wfile.write(corps)

    def do_POST(self):
        corps = self.rfile.read(int(self.headers.get("Content-Length", 0)))
        if self.path == "/sous_titres":
            narration.DOSSIER.mkdir(exist_ok=True)
            (narration.DOSSIER / "sous_titres.json").write_bytes(corps)
            self.repondre(200, f"{len(json.loads(corps))} sous-titres enregistrés")
        elif self.path == "/calendrier":
            if ETAT["ffmpeg"] and ETAT["ffmpeg"].poll() is None:      # fabrication précédente abandonnée
                ETAT["ffmpeg"].kill()
            ETAT["calendrier"] = json.loads(corps)
            ETAT["n"] = 0
            fps = str(ETAT["calendrier"]["fps"])
            ETAT["ffmpeg"] = subprocess.Popen(
                [narration.FFMPEG, "-y", "-hide_banner", "-loglevel", "error", "-f", "image2pipe", "-framerate", fps,
                 "-c:v", "mjpeg", "-i", "-", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20",
                 "-preset", "medium", "-r", fps, str(VIDEO_SEULE)], stdin=subprocess.PIPE)
            self.repondre(200, "ok")
        elif self.path == "/image":
            ETAT["ffmpeg"].stdin.write(corps)
            ETAT["n"] += 1
            if ETAT["n"] % 900 == 0:
                print(f"{ETAT['n']} images reçues", flush=True)
            self.repondre(200, "ok")
        elif self.path == "/fin":
            ETAT["ffmpeg"].stdin.close()
            ETAT["ffmpeg"].wait()
            narration.assembler(VIDEO_SEULE, ETAT["calendrier"], SORTIE)
            print(f"Vidéo écrite : {SORTIE} ({SORTIE.stat().st_size / 1e6:.1f} Mo)", flush=True)
            self.repondre(200, str(SORTIE))
        else:
            self.send_error(404)

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--port", type=int, default=8765)
    port = p.parse_args().port
    print(f"Ouvrir http://localhost:{port}/video/", flush=True)
    ThreadingHTTPServer(("127.0.0.1", port), partial(Gestionnaire, directory=str(RACINE))).serve_forever()
