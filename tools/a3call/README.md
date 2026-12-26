# Open A3 projected video call

The [demo](https://opentoken2.vercel.app/assets/a3-call.mp4) shows a person giving a friend a walking tour. It combines two live-action performances with an animated A3, a virtual room and scripted dialogue. The call, projector, upper-body swivel and tracking are simulated. The performers were filmed separately. The voices are dubbed and the words do not match every lip movement.

The video runs for 9.375 seconds at 24 frames per second. A3 rolls alongside the walker in two tracking shots. A close-up between them shows the projector and the moving head. The image and reflected light move with the robot.

## Credits

- The robot uses the [Open A3 home demo’s rig](../a3film/README.md), adapted from [Nori Robotics’ A3](https://github.com/Nori-Robotics/nori_description). The new work includes the swivel, driving sequence, lighting and projected call. The adapted model and animation use [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/). Commercial use requires separate permission.
- Mixkit supplied [the walker](https://mixkit.co/free-stock-video/young-man-walking-listening-to-music-from-his-headphones-4855/) and [the caller](https://mixkit.co/free-stock-video/guy-facing-in-the-middle-of-a-video-call-on-10457/) under its [Stock Video Free License](https://mixkit.co/license/). The clips retain their own license. They aren’t in this repo.
- [Poly Haven](https://polyhaven.com/license) supplied the CC0 [interior lighting](https://polyhaven.com/a/lythwood_lounge), [plant](https://polyhaven.com/a/potted_plant_01), [books](https://polyhaven.com/a/book_encyclopedia_set_01), [vase](https://polyhaven.com/a/ceramic_vase_03) and [cabinet](https://polyhaven.com/a/modern_wooden_cabinet).
- [Kokoro](https://huggingface.co/hexgrad/Kokoro-82M) supplied two standard synthetic voices, `am_michael` and `am_fenrir`. No voice was cloned from either performer. The score, room tone, connection chimes, footfalls and wheel sounds are synthesized by `mix.py`.

## Rebuild

Run from the root of this repo on Apple Silicon with Blender 5.3, Swift, FFmpeg with libx264, Python 3.12 and uv. Set up the home film first: this one reuses its `.local/a3film/open-a3.glb`, `room.hdr` and `obj/` files. Download the two 1920 × 1080 Mixkit clips linked above as `.local/a3call/bg/4855.mp4` and `.local/a3call/bg/10457.mp4`.

```sh
(
  cd .local/a3call
  mkdir -p walk caller masks
  uv venv --python 3.12 py
  uv pip install --python py/bin/python opencv-python-headless numpy scipy kokoro-onnx==0.6.1 soundfile
  for file in kokoro-v1.0.onnx voices-v1.0.bin
  do
    curl -fsSL "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/$file" -o "$file"
  done
  ffmpeg -v error -y -i bg/4855.mp4 -vf 'crop=820:1080:512:0' -q:v 1 walk/%04d.jpg
  ffmpeg -v error -y -i bg/10457.mp4 -vf 'crop=1412:1080:200:0,scale=850:-2' -q:v 1 caller/%04d.jpg
  swiftc -O ../../tools/a3call/matte.swift -o matte
  ./matte 1 356
  ./matte 7 231 caller
)
python=.local/a3call/py/bin/python
blender=/Applications/Blender.app/Contents/MacOS/Blender
"$python" tools/a3call/plates.py
"$python" tools/a3call/signal.py
"$python" tools/a3call/dialogue.py
"$python" tools/a3call/mix.py
FRAMES=1-97,144-225 SPP=5 W=1088 "$blender" -b --python-exit-code 1 -P tools/a3call/scene.py
FRAMES=98-143 SPP=6 W=1120 "$blender" -b --python-exit-code 1 -P tools/a3call/scene.py
"$python" tools/a3call/finish.py
sh tools/a3call/encode.sh
```

Apple Vision isolates each performer. Only the caller’s face and upper body emit light. The wall stays visible around them, and a short fade at the shirt removes the foreground laptop. The light cone follows the caller’s silhouette. The walker and caller play as video textures in the rendered scene. The finishing pass uses the camera coordinates saved by Blender to line up floor contact, light spill and matte corrections. Set WIDE_ONLY=1 on the finishing command to reuse an existing close-up when only the projection has changed. The poster is frame 20. The export step verifies that all 225 frames are present and decodes both tracks before copying the files into `public/assets`.
