#!/usr/bin/env bash
# encode.sh dossier_images bande-son.wav sortie.mp4 [crf]
# H.264 + AAC 48 kHz. Conversion ET déclaration en BT.709, sinon le rouge de la marque dérive vers l'orange.
# Coupure à 20 kHz : sans elle, l'encodeur AAC fait remonter les crêtes de -1,6 à +0,1 dBTP.
# aq-mode 3 et zones : plus de débit dans les noirs et dans l'ouverture, sinon le dégradé rouge du début se découpe en blocs.
set -euo pipefail
n=$(ls "$1" | grep -c '^[0-9]\{4\}\.png$'); [ "$n" = 450 ] || { echo "$n images au lieu de 450 dans $1"; exit 1; }
ffmpeg -y -loglevel error -framerate 30 -i "$1/%04d.png" -i "$2" -map 0:v -map 1:a -vf "scale=in_range=pc:out_range=tv:out_color_matrix=bt709:flags=lanczos+accurate_rnd+full_chroma_int,format=yuv420p" \
  -c:v libx264 -profile:v high -crf "${4:-15}" -preset slow -tune film -aq-mode 3 -aq-strength 1.2 -x264-params zones=0,18,b=3 -g 30 -colorspace bt709 -color_primaries bt709 -color_trc bt709 -color_range tv -c:a aac -b:a 320k -cutoff 20000 -ar 48000 -t 15 -movflags +faststart "$3"
ffprobe -v error -show_entries stream=codec_name,width,height,r_frame_rate,sample_rate,nb_frames:format=duration,size -of compact "$3"
