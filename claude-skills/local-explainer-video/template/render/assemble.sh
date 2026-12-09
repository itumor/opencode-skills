#!/bin/bash
# Assemble the final MP4 from the trimmed recording, voice track, captions and chapters.
# Usage: bash assemble.sh     (reads render/record-meta.json, writes out/onprem-irsa-lab.mp4)
set -euo pipefail
V=/Users/eramadan/gitwork/iac/docs/coint-21929-onprem-irsa-demo/video
META="$V/render/record-meta.json"
RAW=$(jq -r '.raw' "$META")
OFF=$(jq -r '.offset_s' "$META")
TOTAL=$(jq -r '.total_s' "$META")
mkdir -p "$V/out/frames"

ffmpeg -y -hide_banner -loglevel error \
  -ss "$OFF" -i "$RAW" \
  -i "$V/audio/voice.wav" \
  -i "$V/audio/captions.srt" \
  -i "$V/audio/chapters.ffmeta" \
  -map 0:v:0 -map 1:a:0 -map 2:s:0 \
  -map_metadata 3 -map_chapters 3 \
  -t "$TOTAL" \
  -vf "fps=30,format=yuv420p" \
  -c:v libx264 -preset medium -crf 20 -pix_fmt yuv420p -r 30 \
  -c:a aac -b:a 160k -ac 1 \
  -c:s mov_text -metadata:s:s:0 language=eng \
  -movflags +faststart \
  "$V/out/onprem-irsa-lab.mp4"

ffmpeg -y -hide_banner -loglevel error -ss 0.5 -i "$V/out/onprem-irsa-lab.mp4" -frames:v 1 "$V/out/cover.png"
echo "assembled: $V/out/onprem-irsa-lab.mp4"
