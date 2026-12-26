# Open A3 home film

This is a simulated product demonstration. A3, the can, the projector and the reverse view of the wall are animated. The two people and living room in the opening shot are licensed footage. The video does not document a physical prototype or a tested capability.

* The robot is adapted from [Nori Robotics’ A3](https://github.com/Nori-Robotics/nori_description) with new bodywork, a display head, optics, appearance and movement. The adapted model and render are [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/). Commercial use requires separate permission.
* The [living room](https://mixkit.co/free-stock-video/a-couple-of-friends-sitting-laughing-with-their-cell-phones-4537/) and [surfing clip](https://mixkit.co/free-stock-video/person-surfing-1127/) are Mixkit footage under the [Stock Video Free License](https://mixkit.co/license/). Original plates remain separate from the render and retain their own license.
* [Poly Haven](https://polyhaven.com/license) supplied the CC0 [lounge lighting](https://polyhaven.com/a/lythwood_lounge), [plant](https://polyhaven.com/a/potted_plant_01), [books](https://polyhaven.com/a/book_encyclopedia_set_01), [vase](https://polyhaven.com/a/ceramic_vase_03) and [cabinet](https://polyhaven.com/a/modern_wooden_cabinet).
* The piano, motors, can impact, projector and ocean sound are synthesized by score.py.

## Rebuilding

Run from the root of this repo with Blender 5.3 on Apple Silicon, FFmpeg and Python with NumPy, SciPy, OpenCV and Requests. Copy the rigged robot from `tools/a3film/open-a3.glb` to `.local/a3film/open-a3.glb`. The stock footage isn’t in this repo: download it from the links above and place it under `.local/a3film/bg/` as `4537.mp4` (1280 × 720) and `1127.mp4`.

```sh
(
  cd .local/a3film
  mkdir -p surf
  ffmpeg -y -loglevel error -ss 14.1 -i bg/4537.mp4 -t 7.5 -vf "fps=24" -pix_fmt yuvj444p -q:v 1 -start_number 1 bg/f%03d.jpg
  ffmpeg -y -loglevel error -ss 4.4 -i bg/1127.mp4 -t 6 -vf 'fps=24' -q:v 2 surf/%04d.jpg
  curl -fsSL 'https://dl.polyhaven.org/file/ph-assets/HDRIs/hdr/1k/lythwood_lounge_1k.hdr' -o room.hdr
  python3 ../../tools/a3film/furnishings.py modern_wooden_cabinet potted_plant_01 book_encyclopedia_set_01 ceramic_vase_03
)
blender=/Applications/Blender.app/Contents/MacOS/Blender
SHOT=a FRAMES=1-110 SPP=9 "$blender" -b -P tools/a3film/film.py
SHOT=b FRAMES=111-146 SPP=10 "$blender" -b -P tools/a3film/film.py
SHOT=c FRAMES=147-225 SPP=7 W=1136 "$blender" -b -P tools/a3film/film.py
python3 tools/a3film/finish.py 1-225
python3 tools/a3film/score.py
sh tools/a3film/encode.sh
```
