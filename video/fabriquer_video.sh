#!/usr/bin/env bash
# Fabrique video/guide_fablab_raspberry.mp4 sans rien afficher (environ 10 minutes).
#
#   bash video/fabriquer_video.sh          # depuis projet-matiere/
#
# 1. lance le petit serveur (serveur_video.py) ;
# 2. ouvre la page dans Chrome sans fenêtre : elle dessine chaque image et l'envoie au serveur ;
# 3. attend la fin (la voix est ajoutée par le serveur), puis arrête tout.
# La voix doit déjà exister : python video/narration.py (voir le README).
set -e
cd "$(dirname "$0")/.."
SORTIE=video/guide_fablab_raspberry.mp4
PROFIL=$(mktemp -d)
rm -f "$SORTIE"

python video/serveur_video.py --port 8766 &
SERVEUR=$!
sleep 2

google-chrome --headless=new --no-first-run --no-default-browser-check --user-data-dir="$PROFIL" \
  --disable-background-timer-throttling --disable-renderer-backgrounding \
  --disable-backgrounding-occluded-windows --window-size=1400,900 \
  "http://localhost:8766/video/?auto=1" >/dev/null 2>&1 &
CHROME=$!

echo "Fabrication en cours (environ 10 minutes)..."
until [ -f "$SORTIE" ]; do sleep 10; done
sleep 3
kill $CHROME $SERVEUR 2>/dev/null || true
rm -rf "$PROFIL"
echo "Vidéo prête : $SORTIE"
