"""Fictional dialogue for two silent stock performances, voiced on this device."""

from kokoro_onnx import Kokoro
import os
import soundfile as sf
import numpy as np

os.chdir(".local/a3call")
k = Kokoro("kokoro-v1.0.onnx", "voices-v1.0.bin")
lines = [
    ("Hey, you made it! How’s the new place?", "am_michael", 1.03),
    ("Love it! Want a tour?", "am_fenrir", 0.99),
    ("Yeah, show me around!", "am_michael", 1.01),
    ("Alright. So here’s the living room.", "am_fenrir", 0.99),
    ("Oh wow, look at all that light!", "am_michael", 1.04),
]
for i, (line, voice, speed) in enumerate(lines):
    a, sr = k.create(line, voice=voice, speed=speed, lang="en-us")
    start, end = np.flatnonzero(abs(a) > 0.01)[[0, -1]]
    a = a[max(start - 340, 0) : end + 1120]
    print(i, line, len(a) / sr)
    sf.write("voice%d.wav" % i, a, sr)
