#!/usr/bin/env bash
# Uso: ./herramientas/comprimir_video.sh mi_video.mp4
# Genera app/static/video/hero.mp4 (720p, sin audio, optimizado para web/celular)
# y app/static/img/hero-poster.jpg (primer fotograma). Requiere ffmpeg.
set -e
IN="$1"
[ -z "$IN" ] && { echo "Uso: $0 archivo_de_video"; exit 1; }
ffmpeg -y -i "$IN" -t 15 -an -vf "scale=-2:720,fps=30" -c:v libx264 -profile:v main -preset slow -crf 28 \
  -pix_fmt yuv420p -movflags +faststart app/static/video/hero.mp4
ffmpeg -y -i app/static/video/hero.mp4 -frames:v 1 -q:v 4 app/static/img/hero-poster.jpg
ls -lh app/static/video/hero.mp4 app/static/img/hero-poster.jpg
