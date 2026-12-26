#!/bin/sh
# Run from the project root after all 225 frames and home.wav are complete.
set -eu
src=.local/a3film
dest=public/assets
mkdir -p "$dest"
test -s "$src/master/0225.jpg"
ffmpeg -hide_banner -loglevel error -y -framerate 24 -start_number 1 -i "$src/master/%04d.jpg" -i "$src/home.wav" -map 0:v -map 1:a -vf 'scale=1280:720:out_color_matrix=bt709:out_range=tv,format=yuv420p,eq=gamma=1.065:saturation=1.01' -af volume=4dB -colorspace bt709 -color_primaries bt709 -color_trc bt709 -c:v libx264 -preset slow -crf 18.5 -profile:v high -g 48 -c:a aac -b:a 192k -movflags +faststart -shortest "$src/final.mp4"
test "$(ffprobe -v error -select_streams v:0 -show_entries stream=nb_frames -of csv=p=0 "$src/final.mp4")" = 225
ffmpeg -loglevel error -xerror -i "$src/final.mp4" -f null -
ffmpeg -loglevel error -y -ss 4.0833 -i "$src/final.mp4" -frames:v 1 -q:v 1 -vf 'scale=in_color_matrix=bt709:out_color_matrix=bt601' "$src/poster.jpg"
cp "$src/final.mp4" "$dest/a3-home.mp4"
cp "$src/poster.jpg" "$dest/a3-home.jpg"
