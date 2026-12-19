# Commande vocale d'une lampe en wolof, français et pulaar

Projet matière de traitement du signal, DIC1 GIT, EPT.

## Installation

```bash
pip install -r requirements.txt
```

Sous Linux avec Anaconda, sounddevice a aussi besoin de PortAudio : `conda install -c conda-forge portaudio` (détails dans `requirements.txt`).

## Contenu
- `python/config.py` : tous les réglages (chemins, vocabulaire, protocole, chaîne de traitement)
- `python/donnees.py` : chargement du corpus et découpages d'évaluation (voix inconnue, voix enrôlée)
- `python/bruit.py` : versions bruitées des fichiers de test, SNR mesuré sur la parole
- `python/micro.py` : accès au micro, avec choix automatique de l'entrée
- `python/enregistrer_bruit.py` : enregistrement d'un bruit de fond réel
- `python/controle_ecoute.py` : écoute de contrôle des fichiers douteux, et réenregistrement
- `python/caracteristiques.py` : VAD, prétraitement, MFCC, deltas, CMVN
- `python/dtw.py` : DTW et reconnaissance par plus proche voisin
- `python/evaluation.py` : précision sur le mot, l'action et par langue, intervalles de confiance
- `python/exp_avant.py` : étape 7, tableau « avant » (propre et bruité)
- `python/nettoyage.py` : soustraction spectrale, appliquée seulement si le SNR estimé est sous 15 dB
- `python/exp_nettoyage.py` : étape 8, réglage (`--reglage`) puis mesure avant/après nettoyage
- `python/confiance.py` : mesures de doute et décision « ne rien faire »
- `python/exp_rejet.py` : étape 9, réglage (`--reglage`) puis fausses alarmes et faux rejets
- `python/reconnaisseur.py` : le système complet en un objet (signal -> action de la lampe)
- `python/enrolement.py` : enrôlement d'un utilisateur au micro (30 enregistrements)
- `python/exp_enrolement.py` : étape 10, voix inconnue, enrôlée et mixte
- `python/verifier_tout.py` : étape 11, point de contrôle de bout en bout
- `python/modeles.py`, `python/exp_modeles.py` : étape 12, HMM-GMM et réseau de neurones contre DTW
- `interface/` : étape 13, l'écran de contrôle. Un petit serveur Flask (`app.py`) sert une page HTML/CSS ; tout le calcul reste dans `python/`
- `raspberry/` : étape 15, la vraie lampe. `test_led.py`, `serveur_lampe.py` et `lampe.service` tournent sur la Raspberry Pi ; le guide pas à pas du fablab se génère avec `python sources/guide_fablab.py`
- `enregistrerSession.m`, `chargerCommandes.m` : scripts MATLAB qui ont servi à enregistrer le corpus
- `sources/` : scripts qui génèrent les documents de travail en PDF (`fiche_etapes.py` : feuille de route ; `compte_rendu.py` : compte rendu des étapes 4 à 12 ; `guide_fablab.py` : guide Raspberry Pi). Les PDF ne sont pas dans le dépôt
- `resultats/` : figures et tableaux des mesures
- `rapport/` : rapport final (`rapport_groupe1.pdf`, 20 pages) et sa source LaTeX (`rapport.tex`, à compiler deux fois avec `xelatex`)
- `presentation/` : présentation de la soutenance (`présentation_groupe1.pptx`) et ses images

Chaque module Python se vérifie seul. Depuis `python/` :

```bash
python donnees.py   # corpus complet et règles des découpages
python bruit.py     # SNR obtenus, exemples à écouter, figure
python micro.py     # entrées audio et micro retenu
python caracteristiques.py  # MFCC contre librosa, figure de la VAD
python dtw.py       # DTW sur les séquences jouets du mini-projet
python exp_avant.py # mesures de l'étape 7 (environ 40 s)
python exp_nettoyage.py  # mesures de l'étape 8 (environ 40 s ; --reglage : environ 7 min)
python exp_rejet.py      # mesures de l'étape 9 (environ 45 s ; --reglage : environ 10 s)
python exp_enrolement.py # mesures de l'étape 10 (environ 1 min)
python verifier_tout.py  # étape 11 : tout le système de bout en bout (--micro : essai en direct)
python exp_modeles.py    # mesures de l'étape 12 (environ 1 min)
```

Pour l'écran de contrôle (étape 13), depuis `interface/` :

```bash
python app.py            # puis ouvrir http://localhost:5000 (Espace = parler)
python app.py --lampe http://lampe.local:8000   # étape 15 : pilote aussi la LED de la Raspberry Pi
```

## Données
Les enregistrements ne sont pas dans ce dépôt (confidentialité, selon le consentement signé par les volontaires). Placer le corpus dans `donnees/commandes/` (un dossier par locuteur) et les bruits de fond dans `donnees/bruits/`.
