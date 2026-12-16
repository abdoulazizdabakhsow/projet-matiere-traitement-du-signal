"""Voix du guide vidéo (étape 15) : chaque sous-titre est lu par la voix « Henri » (edge-tts).

    python video/narration.py      # lit video/voix/sous_titres.json, écrit video/voix/*.mp3 et durees.json

Le texte affiché n'est pas toujours facile à prononcer (ssh, 5 V, --lampe...) : PRONONCIATION le
réécrit pour la voix seulement. La page (video.js) lit durees.json pour allonger l'animation
quand une phrase dure plus longtemps que prévu.

assembler() est appelé par serveur_video.py à la fin de la fabrication : il place chaque phrase
à son moment dans une seule piste audio, puis l'ajoute à la vidéo.
"""
import asyncio
import json
import re
import subprocess
from pathlib import Path

import imageio_ffmpeg
import numpy as np
import soundfile as sf

DOSSIER = Path(__file__).resolve().parent / "voix"
VOIX = "fr-FR-HenriNeural"
FS = 24000
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()

# (motif, remplacement) appliqués dans l'ordre, pour la voix seulement
PRONONCIATION = [
    (r"«\s*|\s*»", ""),
    (r"\(\+\)", "plus"),
    (r"\(-\)", "moins"),
    (r"le \+", "le plus"),
    (r"\bsudo shutdown -h now\b", "sudo shutdown tiret h now"),
    (r"--lampe", "tiret tiret lampe"),
    (r"--simulation", "tiret tiret simulation"),
    (r"localhost:5000", "localhost, port 5000"),
    (r"ept@lampe", "E P T arobase lampe"),
    (r"\bept\b", "E P T"),
    (r"test_led\.py", "test LED point P Y"),
    (r"\bssh\b", "S S H"),
    (r"\bscp\b", "S C P"),
    (r"\bls\b", "L S"),
    (r"\bSSH\b", "S S H"),
    (r"USB-C", "U S B C"),
    (r"GPIO", "G P I O"),
    (r"\bGND\b", "G N D"),
    (r"(\d) V\b", r"\1 volts"),
    (r"(\d) A\b", r"\1 ampères"),
    (r"(\d) W\b", r"\1 watts"),
    (r"(\d+) Ω", r"\1 ohms"),
    (r"(\d+) Go\b", r"\1 gigaoctets"),
    (r"GHz", "gigahertz"),
    (r"\bSN\b", "S N"),
    (r"\(other\)", "other"),
    (r"\(64-bit\)", "64 bits"),
    (r"/on\b", "slash on"),
    (r"/off\b", "slash off"),
    (r"\bOS\b", "O S"),
    (r"\bmicroSD\b", "micro S D"),
    (r"\.\.\.", "…"),
]


def prononcer(texte):
    for motif, rempl in PRONONCIATION:
        texte = re.sub(motif, rempl, texte)
    return texte


def duree(chemin):
    sortie = subprocess.run([FFMPEG, "-hide_banner", "-i", str(chemin), "-f", "null", "-"],
                            capture_output=True, text=True).stderr
    h, m, s = re.findall(r"time=(\d+):(\d+):([\d.]+)", sortie)[-1]
    return int(h) * 3600 + int(m) * 60 + float(s)


async def generer():
    import edge_tts
    phrases = json.loads((DOSSIER / "sous_titres.json").read_text())
    durees = {}
    for p in phrases:
        mp3 = DOSSIER / f"{p['cle']}.mp3"
        texte = prononcer(p["voix"])
        temoin = mp3.with_suffix(".txt")
        if not (mp3.exists() and temoin.exists() and temoin.read_text() == texte):   # ne refait que ce qui a changé
            await edge_tts.Communicate(texte, VOIX, rate="+4%").save(str(mp3))
            temoin.write_text(texte)
        durees[p["cle"]] = round(duree(mp3), 3)
        print(f"{p['cle']:>6}  {durees[p['cle']]:5.2f} s  {texte}")
    (DOSSIER / "durees.json").write_text(json.dumps(durees, indent=1))
    print(f"{len(durees)} phrases, {sum(durees.values()):.0f} s de voix au total")


def lire_mp3(chemin):
    brut = subprocess.run([FFMPEG, "-hide_banner", "-loglevel", "error", "-i", str(chemin),
                           "-f", "f32le", "-ac", "1", "-ar", str(FS), "-"], capture_output=True).stdout
    return np.frombuffer(brut, dtype=np.float32)


def assembler(video_seule, calendrier, sortie):
    """Une piste audio avec chaque phrase à son moment, puis image + son dans sortie (mp4)."""
    piste = np.zeros(int((calendrier["total"] + 1) * FS), dtype=np.float32)
    for v in calendrier["voix"]:
        x = lire_mp3(DOSSIER / f"{v['cle']}.mp3")
        i = int(v["debut"] * FS)
        piste[i:i + len(x)] += x[: len(piste) - i]
    piste = 0.95 * piste / max(1e-6, np.abs(piste).max())
    wav = DOSSIER / "narration.wav"
    sf.write(wav, piste, FS)
    subprocess.run([FFMPEG, "-y", "-hide_banner", "-loglevel", "error", "-i", str(video_seule), "-i", str(wav),
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", str(sortie)],
                   check=True)
    return sortie


if __name__ == "__main__":
    asyncio.run(generer())
