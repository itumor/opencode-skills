#!/bin/bash
# sheet.sh out f1..f4(or more): 2-column contact sheet
o=$1; shift; n=$#; i=(); for f in "$@"; do i+=(-i "$f"); done
ffmpeg -y -loglevel error "${i[@]}" -filter_complex "$(for ((k=0;k<n;k++)); do printf '[%d]scale=960:540[a%d];' $k $k; done)$(for ((k=0;k<n;k++)); do printf '[a%d]' $k; done)concat=n=$n:v=1:a=0,tile=2x$(((n+1)/2))" -frames:v 1 "$o"
