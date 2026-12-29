#!/usr/bin/env bash
# encode.sh dossier_images sortie.mp4 [crf] [bande-son.wav] [largeur]
# Conversion ET déclaration en BT.709, sinon le rouge de marque dérive vers l'orange.
set -euo pipefail
crf="${3:-16}"; son="${4:-}"; larg="${5:-iw}"
args=(-y -loglevel error -framerate 30 -i "$1/%04d.png"); [ -n "$son" ] && args+=(-i "$son" -map 0:v -map 1:a -c:a aac -b:a 320k -ar 48000)
ffmpeg "${args[@]}" -vf "scale=${larg}:-2:in_range=pc:out_range=tv:out_color_matrix=bt709:flags=lanczos+accurate_rnd+full_chroma_int,format=yuv420p" \
  -c:v libx264 -profile:v high -crf "$crf" -preset slow -tune film -g 30 -colorspace bt709 -color_primaries bt709 -color_trc bt709 -color_range tv -movflags +faststart "$2"
