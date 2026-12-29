# UN CLIC. DES MILLIERS DE MONDES.

Film conceptuel de 15 secondes, vertical (1080 × 1920, 30 images par seconde), en 3D calculée.

> **Publicité conceptuelle non officielle.** Ce projet n'est ni commandé ni approuvé par Netflix. Netflix et son logo sont des marques de Netflix, Inc.

## Comment c'est fabriqué

1. **Les mondes** (`src/scenes`) sont calculés par Blender Cycles : vrai tracé de lumière, flou de mouvement, profondeur de champ. Chaque image est enregistrée en haute dynamique (`.z`).
2. **La lumière et les effets** (`src/compositing`, `src/shaders`) sont ajoutés par Three.js et GLSL : air lumineux, rayons, onde de choc, particules, portails, typographie, étalonnage.
3. **Le son** (`src/audio`, `scripts/son.py`) est une composition originale, synthétisée et calée sur les instants exportés des scènes.
4. **FFmpeg** assemble le tout.

Le rendu est déterministe : aucune horloge, aucun hasard non semé. La même image donne toujours le même résultat, dans n'importe quel ordre.

## Dossiers

| Dossier | Contenu |
|---|---|
| `src/timeline.json` | Mondes et instants clés, source unique de vérité |
| `src/scenes` | Un fichier par monde, plus `noyau.py` (moteur) |
| `src/components` | Formes : carreaux, cadres, éclats, tubes |
| `src/animations` | Courbes, ressorts, rotations |
| `src/camera` | Trajectoires exportées par `scripts/choregraphie.py` |
| `src/shaders` | Matières Cycles et passes GLSL |
| `src/compositing` | Compositeur Three.js |
| `src/audio` | Matière sonore et repères de synchronisation |
| `docs` | Préproduction, autocritique, contrôle qualité |
| `renders`, `exports` | Images calculées (hors dépôt) et films |

## Commandes

Python doit disposer de `bpy`, `numpy`, `scipy`, `scikit-image`, `shapely`, `pillow` et `zstandard` ; Node de `three` (`npm install`) et de Playwright avec Chromium.

```bash
python scripts/choregraphie.py                                   # après tout changement de caméra
python scripts/rendre.py instant 232 --largeur 540 --png         # une image
python scripts/rendre.py architecture 0-150 --largeur 360 --ech 8   # une séquence
python scripts/rendre.py tout --largeur 1080 --ech 8             # le film, reprend où il s'est arrêté
node scripts/composite.mjs 0-449 --largeur=540 --src=360 --out=renders/previz   # prévisualisation
node scripts/composite.mjs 0-449 --largeur=1080 --out=renders/comp-1080         # composition finale
python scripts/son.py renders/son.wav                            # bande-son
bash scripts/encode.sh renders/comp-1080 renders/son.wav exports/film.mp4 18   # 18 : master, 22 : mobile
python scripts/qc.py exports/film.mp4 exports/planche.jpg        # contrôle qualité
```
