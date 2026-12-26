#!/bin/sh
# From the root of this repo after rendering, finishing and mixing.
set -eu
src=.local/a3call
dest=public/assets
mkdir -p "$dest"
test -s "$src/master/0225.jpg"
ffmpeg -hide_banner -loglevel error -y \
  -framerate 24 -start_number 1 -i "$src/master/%04d.jpg" -i "$src/call.wav" \
  -map 0:v -map 1:a \
  -vf 'scale=1280:720:out_color_matrix=bt709:out_range=tv,format=yuv420p' \
  -colorspace bt709 -color_primaries bt709 -color_trc bt709 \
  -c:v libx264 -threads 6 -preset slow -crf 17.5 -profile:v high -g 48 \
  -c:a aac -b:a 192k -movflags +faststart \
  -metadata title='Open A3 | Projected video call simulation' \
  -metadata comment='Animated concept with two filmed performances and dubbed dialogue. A3 model adapted from Nori Robotics, CC BY-NC-SA 4.0. Footage by Mixkit. See tools/a3call/README.md for full credits.' \
  "$src/final.mp4"
test "$(ffprobe -v error -select_streams v:0 -show_entries stream=nb_frames -of csv=p=0 "$src/final.mp4")" = 225
ffmpeg -loglevel error -xerror -i "$src/final.mp4" -f null -
cp "$src/final.mp4" "$dest/a3-call.mp4"
ffmpeg -v error -y -i "$src/master/0020.jpg" -q:v 2 -frames:v 1 "$dest/a3-call.jpg"
