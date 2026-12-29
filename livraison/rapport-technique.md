# Rapport technique : « Le monde s'éteint. Netflix reste. »

Contrôle du 29 décembre 2026 (UTC), effectué sur le fichier livré `le-monde-s-eteint.mp4`, après décodage. Empreinte SHA-256 : commence par `2a87275950d59795`.

**Bilan : tous les contrôles automatiques sont conformes. Le son n'a pas été écouté, seulement mesuré.**

## Fichier

| Contrôle | Demandé | Mesuré |
|---|---|---|
| Durée | 15 s | 15,000 s (image et son) |
| Définition | 1080 × 1920 | 1080 × 1920 |
| Cadence | 30 images/s | 30 images/s, constante |
| Nombre d'images | 450 | 450 décodées, aucune répétée |
| Vidéo | MP4 H.264 | H.264 High, 4:2:0, BT.709, 23,3 Mbit/s |
| Son | 48 kHz intégré | AAC stéréo, 48 kHz |
| Taille | – | 43,7 Mo |

## Image

| Contrôle | Résultat |
|---|---|
| Coupes ou sauts d'image | Aucun |
| Clignotement de l'image entière | Aucun ; les néons qui meurent, de 3,0 à 4,4 s, sont voulus et exclus du test |
| Stabilité du plan final (13,3–15 s) | 0,47 niveau sur 255 de variation moyenne |
| Rouge du logotype | (229, 10, 21) pour (229, 9, 20) demandé |
| Fidélité du logotype | 99,5 % de recouvrement avec le fichier officiel |
| Contraste du slogan | 5,9:1 pour « LE MONDE S'ÉTEINT. », 18:1 pour « NETFLIX RESTE. » |

Les 450 images ont aussi été regardées, dans l'ordre, sur des planches réduites tirées du MP4. Les images 170, 236, 331 et 449 ont été examinées en grand. Aucun défaut de géométrie, de lumière ou de texte n'a été vu.

## Son et synchronisation

| Repère | Image | Prévu | Mesuré |
|---|---|---|---|
| Première tour qui s'éteint | 90 | 3,000 s | 3,000 s |
| Deuxième tour | 105 | 3,500 s | 3,500 s |
| Troisième tour | 117 | 3,900 s | 3,900 s |
| Dernier quartier | 171 | 5,700 s | 5,700 s |
| Dernière lampe, fin du bourdonnement | 186 | 6,200 s | 6,200 s |
| Impact, traversée de la vitre | 330 | 11,000 s | 10,996 s |
| « LE MONDE S'ÉTEINT. » | 360–361 | 12,020 s | 12,020 s * |
| « NETFLIX RESTE. » | 381–382 | 12,720 s | 12,723 s * |

\* Mesuré sur la piste séparée, avant mixage : dans le film, la résonance de l'impact recouvre ces deux attaques très douces, et la mesure n'y est pas fiable.

- Niveau : −14,2 LUFS ; crête vraie : −1,4 dBTP. C'est adapté à une diffusion sur téléphone et réseaux sociaux.
- Le silence juste avant l'impact est à −53 dBFS, l'impact à −8 dBFS.
- Toute la bande-son est calculée par `scripts/audio.mjs`. Aucun échantillon n'est utilisé.

## Limites

- **Écoute :** l'équilibre et le caractère du son restent à juger à l'oreille, au casque puis sur téléphone.
- **Lecture en continu :** le film a été vérifié image par image et par la mesure du mouvement, pas regardé en temps réel sur un écran.
- **Droits :** sans accord écrit de Netflix, le film est une publicité conceptuelle non officielle et doit être présenté comme telle.

## Fabrication

Three.js 0.188.0 dans Chromium, sans carte graphique ; FFmpeg 6.1.1. Chaque image est la moyenne de 24 sous-images en ville et de 40 dans le salon, pour le flou de mouvement, la profondeur de champ et le lissage. Le mode d'emploi est dans `README.md`.
