#!/bin/bash
# OUT=../My-Video-v1 bash build.sh: render (5 workers) + audio master + mux + srt + thumbnail
set -euo pipefail
cd "$(dirname "$0")"; K=5; pids=(); export OUT="${OUT:?set OUT=../Name-vN}"
(printf 'const TL='; cat timeline.json) > data.js
for ((w=0;w<K;w++)); do node render.cjs seg $w $K & pids+=($!); done
node render.cjs thumb & pids+=($!)
F="highpass=f=70,acompressor=threshold=-22dB:ratio=2:attack=12:release=160,equalizer=f=250:t=q:w=1:g=-1.2,equalizer=f=4200:t=q:w=1.2:g=1.2"
J=$(ffmpeg -hide_banner -i voice_raw.wav -af "$F,loudnorm=I=-16:TP=-1.5:LRA=11:print_format=json" -f null - 2>&1 | sed -n '/^{/,/^}/p')
g(){ echo "$J" | jq -r ".$1"; }
ffmpeg -y -loglevel error -i voice_raw.wav -af "$F,loudnorm=I=-16:TP=-1.5:LRA=11:measured_I=$(g input_i):measured_TP=$(g input_tp):measured_LRA=$(g input_lra):measured_thresh=$(g input_thresh):offset=$(g target_offset):linear=true,aresample=48000" -ac 2 voice_master.wav
python3 - <<'P'
import json,os
f=lambda t:'%02d:%02d:%02d,%03d'%(t//3600,t//60%60,t%60,round(t*1000)%1000)
c=[c for s in json.load(open('timeline.json'))['sents'] for c in s['caps']]
open(os.environ['OUT']+'.srt','w').write('\n'.join(f"{i+1}\n{f(x['s'])} --> {f(x['e'])}\n{x['t']}\n" for i,x in enumerate(c)))
P
for p in "${pids[@]}"; do wait "$p"; done
for ((w=0;w<K;w++)); do echo "file 'seg$w.mp4'"; done > list.txt
ffmpeg -y -loglevel error -f concat -safe 0 -i list.txt -i voice_master.wav -map 0:v -map 1:a -c:v copy -bsf:v h264_metadata=colour_primaries=1:transfer_characteristics=1:matrix_coefficients=1 -c:a aac -b:a 256k -shortest -movflags +faststart "$OUT.mp4"
cp thumb.png "$OUT-thumbnail.png"
ls -l "$OUT"*
