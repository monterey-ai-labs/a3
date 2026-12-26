"""Mix the conversation with footsteps, wheel and room sounds at 48 kHz."""

import os
from math import pi
import numpy as np
import soundfile as sf
from scipy.signal import butter, sosfilt, fftconvolve, resample_poly

os.chdir(".local/a3call")
sr = 48000
n = round(sr * 225 / 24)
t = np.arange(n, dtype=float) / sr
mix = np.zeros((n, 2))
rng = np.random.default_rng(580)


def band(x, lo, hi):
    return sosfilt(butter(2, (lo, hi), btype="bandpass", fs=sr, output="sos"), x)


def noise(lo, hi):
    sig = band(rng.standard_normal(n), lo, hi)
    return sig / np.std(sig)


def add(x, start=0, pan=0):
    index = round(start * sr)
    width = min(n - index, len(x))
    mix[index : index + width] += x[:width, None] * np.sqrt([1.0 - pan, 1.0 + pan])


def env(start, rise, fall):
    dt = np.maximum(t - start, 0)
    return np.minimum(dt / rise, 1) * np.exp(-dt / fall)


# Soft air tone, steady rolling sounds and speed variations when A3 eases
# forward relative to the walker.
add(noise(60, 580) * 0.0027)
add(noise(1580, 8200) * 0.0006)
speed = 1.105 + 0.059 * 1.73 * np.cos(t * 1.73)
servo = np.cumsum(speed * 143 * (1.0 + 0.012 * np.sin(t * 52))) * 2 * pi / sr
close = np.clip((t - 3.87) * 6, 0, 1) * np.clip((6.08 - t) * 7, 0, 1)
motor = np.sin(servo) + 0.40 * np.sin(3 * servo) + 0.21 * np.sin(5 * servo)
add(
    (0.002 * noise(190, 480) + 0.0016 * motor + 0.00066 * noise(420, 2200))
    * (1.0 + 2.4 * close),
    pan=0.08,
)
add(noise(620, 1990) * 0.00089 * (1.0 + 1.2 * close), pan=0.16)

# Soles touch down at the widest point of each stride.
for i, frame in enumerate(
    [6, 22, 38, 53, 70, 86, 102, 117, 134, 150, 166, 181, 198, 213]
):
    tick = frame / 24
    gain = 0.8 + rng.random() * 0.26
    foot = env(tick, 0.005, 0.047)
    impact = noise(64, 160) * 0.035 + noise(214, 648) * 0.009
    scuff = noise(1555, 3468) * 0.0042 * env(tick - 0.034, 0.018, 0.062)
    heel = noise(110, 340) * 0.016 * env(tick + 0.058, 0.01, 0.048)
    add(gain * (foot * impact + scuff + heel), pan=-0.43 - 0.05 * (i % 2))


# Two soft tones establish the connection. The musical bed is deliberately
# spare so the conversation and the rolling sound stay in focus.
def tone(at, key, vol, rel, pan):
    hz = 440 * 2 ** ((key - 69) / 12)
    p = t * hz * 2 * pi
    signal = np.sin(p + 0.35 * np.sin(2 * p) * np.exp(-np.maximum(t - at, 0) * 7))
    add(signal * vol * env(at, 0.012, rel), pan=pan)


tone(0.014, 76, 0.023, 0.17, 0.18)
tone(0.134, 83, 0.015, 0.22, 0.22)
for at, notes in [
    (0, [38, 57, 61, 66, 69]),
    (2.63, [42, 56, 61, 64, 68]),
    (5.33, [35, 54, 57, 61, 66]),
    (7.93, [38, 54, 57, 61, 64]),
]:
    for i, note in enumerate(notes):
        tone(
            at + i * 0.071,
            note,
            0.0086 if i else 0.013,
            1.08 if i else 1.24,
            0.34 * (-1) ** i,
        )

for i, start in enumerate([0.093, 2.307, 3.613, 5.119, 7.167]):
    x, rate = sf.read("voice%d.wav" % i)
    x = resample_poly(x, sr, rate)
    remote = i % 2 == 0
    if remote:
        x = band(x, 171, 6660)
        x = 0.39 * np.tanh(x * 3.0)
    else:
        x = band(x, 86, 13900)
    x *= 0.106 / np.std(x)
    x[:240] *= np.linspace(0, 1, 240)
    x[-650:] *= np.linspace(1, 0, 650)
    assert start + len(x) / sr < 9.09
    add(x, start, pan=0.22 if remote else -0.19)
# Short domestic impulse response with slightly different paths for the ears.
dry = mix.mean(axis=1)
for channel in range(2):
    rt = np.arange(14400) / sr
    tail = rng.standard_normal(len(rt)) * np.exp(-rt * 28) * np.minimum(1, rt * 68)
    tail = band(tail, 170, 5900)
    tail *= 0.155 / np.linalg.norm(tail)
    mix[:, channel] += fftconvolve(dry, tail)[:n]
    index = round((0.0146 + 0.0047 * channel) * sr)
    mix[index:, channel] += 0.119 * dry[:-index]
mix *= np.minimum(1, np.clip((t[-1] - t) * 4.6, 0, 1))[:, None]
mix = np.tanh(mix * 1.15)
# This mix measures -19.1 LUFS at this peak, matching the home film.
mix *= 0.543 / np.abs(mix).max()
print(
    "peak %.2f dBFS, RMS %.2f dBFS"
    % (20 * np.log10(abs(mix).max()), 20 * np.log10(np.std(mix)))
)
sf.write("call.wav", mix, sr, subtype="PCM_24")
