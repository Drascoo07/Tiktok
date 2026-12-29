# Le monde s'éteint. Netflix reste.

Film publicitaire conceptuel de 15 secondes, vertical 1080 × 1920, 30 images par seconde, 450 images, son 48 kHz.

> **Publicité conceptuelle non officielle.** Netflix, son logotype et son rouge appartiennent à Netflix. Sans mandat écrit de leur part, le film doit être présenté comme un exercice créatif indépendant.

## Où trouver quoi

| Dossier | Contenu |
|---|---|
| `livraison/` | Film final, aperçu léger, rapport technique |
| `audio/` | Bande-son complète et une piste par élément, WAV 24 bits 48 kHz |
| `docs/` | Préproduction, autocritique |
| `previz/` | Prévisualisation approuvée en phase 2 |
| `src/` | Le film en Three.js : `timeline.js` (chronologie), `city.js`, `room.js`, `film.js`, `glsl.js` |
| `scripts/` | Rendu, son, encodage, contrôle |
| `assets/` | Logotype officiel, police du slogan et sa licence |

## Refaire le film

Il faut Node.js, Playwright avec Chromium, FFmpeg et Python 3 avec NumPy et Pillow.

```bash
npm install
node scripts/render.mjs final          # 450 images dans out/final ; reprend là où il s'est arrêté
node scripts/audio.mjs audio           # bande-son et pistes
scripts/encode.sh out/final livraison/le-monde-s-eteint.mp4 14 audio/bande-son.wav
python3 scripts/qc.py livraison/le-monde-s-eteint.mp4
python3 scripts/sync.py audio/bande-son.wav audio/pistes
```

Pour accélérer, lancez plusieurs rendus en parallèle : `--part=0/4`, `--part=1/4`, etc.

Chaque image est une fonction pure de son numéro, et le son lit la même chronologie. Modifier un instant dans `src/timeline.js` déplace donc l'image et le son ensemble.
