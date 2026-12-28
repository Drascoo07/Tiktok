#!/usr/bin/env bash
# encode.sh dossier_images sortie.mp4 [crf]   — conversion ET déclaration en BT.709, sinon le rouge de marque dérive vers l'orange
set -euo pipefail
ffmpeg -y -loglevel error -framerate 30 -i "$1/%04d.png" -vf "scale=in_range=pc:out_range=tv:out_color_matrix=bt709:flags=lanczos+accurate_rnd+full_chroma_int,format=yuv420p" \
  -c:v libx264 -crf "${3:-16}" -preset slow -tune film -colorspace bt709 -color_primaries bt709 -color_trc bt709 -color_range tv -movflags +faststart "$2"
