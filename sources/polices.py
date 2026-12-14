"""Polices des documents PDF (fiche des étapes, compte rendu).

Helvetica, police standard des PDF, ne connaît que les caractères d'Europe de l'Ouest :
→, α, β, ≈ y deviennent des carrés noirs. On enregistre donc une police TrueType qui les
contient : Liberation Sans sous Linux, Arial sous Windows ou macOS.

    from polices import POLICE
    POLICE["normal"], POLICE["gras"], POLICE["italique"]   # noms à donner à fontName
"""
from pathlib import Path

from reportlab.lib.fonts import addMapping
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

CANDIDATS = [   # (motif, noms des fichiers normal, gras, italique, gras italique)
    ("/usr/share/fonts/truetype/liberation/LiberationSans-{}.ttf", ("Regular", "Bold", "Italic", "BoldItalic")),
    ("C:/Windows/Fonts/{}.ttf", ("arial", "arialbd", "ariali", "arialbi")),
    ("/System/Library/Fonts/Supplemental/{}.ttf", ("Arial", "Arial Bold", "Arial Italic", "Arial Bold Italic")),
]
STYLES = ("normal", "gras", "italique", "gras_italique")


def _choisir():
    for motif, noms in CANDIDATS:
        fichiers = [Path(motif.format(n)) for n in noms]
        if all(f.exists() for f in fichiers):
            police = {}
            for style, f in zip(STYLES, fichiers):
                police[style] = f"Texte-{style}"
                pdfmetrics.registerFont(TTFont(police[style], str(f)))
            # <b> et <i> dans les paragraphes choisissent la bonne variante
            for (gras, ital), style in zip(((0, 0), (1, 0), (0, 1), (1, 1)), STYLES):
                addMapping(police["normal"], gras, ital, police[style])
            return police
    print("Attention : police TrueType introuvable, Helvetica utilisée (→, α, β, ≈ manqueront).")
    return dict(zip(STYLES, ("Helvetica", "Helvetica-Bold", "Helvetica-Oblique", "Helvetica-BoldOblique")))


POLICE = _choisir()
