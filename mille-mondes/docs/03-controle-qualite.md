# Étape 5 — Contrôle qualité du film final

Le contrôle porte sur les fichiers MP4 livrés, relus par `scripts/qc.py`, et sur les images regardées en planches, à la suite pour tous les raccords et moments rapides.

![Une image sur dix du film livré](planche-finale.jpg)

## Mesures sur les deux fichiers livrés

| Contrôle | Attendu | Master | Mobile |
|---|---|---|---|
| Définition, cadence | 1080 × 1920, 30 i/s | conforme | conforme |
| Durée, nombre d'images | 15 s, 450 | 15,000 s, 450 | 15,000 s, 450 |
| Image | H.264, BT.709 | H.264 High, 4:2:0 | H.264 High, 4:2:0 |
| Son | AAC, 48 kHz, stéréo | 327 kb/s | 327 kb/s |
| Niveau sonore | −14 LUFS | −14,0 | −14,0 |
| Crête réelle | sous −1 dBTP | −1,5 | −1,5 |
| Rouge du logo | 229, 9, 20 (E50914) | 229, 8, 21 | 229, 8, 21 |
| Texte | entre 100 et 980 px | 126 à 953 px | 126 à 953 px |
| Impacts sonores | à moins de 2 images | 36 ms au plus | 36 ms au plus |
| Sautes et scintillement | aucun imprévu | aucun | aucun |
| Poids | | 95 Mo | 34 Mo |

**Déterminisme :** le film a été composé deux fois. 427 images sur 450 sont identiques au bit près ; 4 diffèrent d'un niveau sur 255, et les 19 autres sont celles dont le réglage a changé entre-temps (242 à 250, 299 à 308).

## Défauts trouvés sur les images finales, puis corrigés

| Image | Ce qui n'allait pas | Cause | Correction |
|---|---|---|---|
| 75 à 181 | Rouges délavés, tirant vers le saumon | La surexposition décalait la teinte | Protection de la teinte rouge à l'étalonnage |
| 143 | Les reflets rouges du tunnel disparaissaient d'un coup | La porte bloquait la lumière de la comète | La porte ne fait plus d'ombre |
| 187 | La fente rouge disparaissait d'un coup | Aucune transition vers la comète | La fente se condense en un point, qui devient la comète |
| 198 | Une image étrangère au mouvement | Reste d'un ancien essai | Recalculée |
| 207 | Le mur bleu s'éteignait d'un coup | La lampe passait derrière le mur | Extinction progressive |
| 243 | Le halo doré du coeur disparaissait en une image | La source des rayons sautait de l'explosion à la comète | Deux sources, avec un fondu |
| 255 | La goutte passait d'un disque lumineux à du métal sombre | Les réglages de lumière changeaient brutalement de monde | Extinction pendant la traversée de l'éclat |
| 285 | La goutte gonflait puis se contractait en deux images | Onde de choc mal placée | Une seule contraction, puis le monde se brise |
| 314 à 328 | Le tourbillon saturait en rouge plat | Trop d'air lumineux et d'exposition | Noirs plus profonds, volumes lisibles |
| Son | Crêtes à +0,1 dBTP après encodage | Encodeur AAC | Coupure à 20 kHz |
| 0 à 18, version mobile | Dégradé rouge découpé en blocs | Débit trop faible dans les noirs | Débit réservé aux zones sombres et à l'ouverture |

## Ce que les outils signalent encore, et pourquoi c'est voulu

- **130 à 148 :** les cadres du tunnel frôlent l'objectif, la lumière bat au rythme de leur passage.
- **177 :** la ligne rouge atteint le haut de la porte.
- **250 et 251 :** le bord de l'éclat de verre quitte l'image, on entre dans le rêve liquide.

## Limites

- Le son a été contrôlé par la mesure (niveaux, crêtes, spectre, synchronisation), pas par une oreille humaine. Une écoute au casque reste souhaitable.
- Une plateforme sociale recompresse toujours la vidéo : lui donner le master si elle accepte son poids.
