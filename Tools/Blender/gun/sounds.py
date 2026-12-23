"""Gun sounds made from scratch (noise and tones), 48 kHz mono."""

import os, sys, numpy as np
from scipy.signal import butter, sosfilt
from scipy.io import wavfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import paths

R = 48000
rng = np.random.default_rng(4)


def t(s):
    return np.arange(int(R * s)) / R


def nz(s):
    return rng.standard_normal(int(R * s))


def bp(x, lo, hi, o=2):
    return sosfilt(butter(o, [lo, hi], "band", fs=R, output="sos"), x)


def lp(x, f, o=2):
    return sosfilt(butter(o, f, "low", fs=R, output="sos"), x)


def add(a, b, at):
    i = int(at * R)
    a[i : i + len(b)] += b[: max(0, len(a) - i)]


def save(n, x, peak=0.92):
    x = np.tanh(x / np.abs(x).max() * 1.6)
    x = x / np.abs(x).max() * peak
    f = int(0.01 * R)
    x[-f:] *= np.linspace(1, 0, f)
    wavfile.write(paths.GUN + n, R, (x * 32767).astype("i2"))


def click(f, d, s=0.05):
    q = t(s)
    return (
        sum(np.sin(2 * np.pi * f * k * q + k) * np.exp(-q * d * (1 + 0.4 * k)) / k for k in (1, 1.51, 2.33, 3.7))
        + bp(nz(s), 1500, 9000) * np.exp(-q * d * 2.2) * 0.8
    )


for k in range(3):
    L = 2.3
    q = t(L)
    x = np.zeros_like(q)
    x += nz(L) * np.exp(-q * 420) * 3.2  # crack
    x += bp(nz(L), 250, 5200) * np.exp(-q * 38) * 2.6  # blast
    x += lp(nz(L), 240) * np.exp(-q * 17) * 8  # body
    x += np.sin(2 * np.pi * (52 + 95 * np.exp(-q * 34)) * q) * np.exp(-q * 15) * 1.7  # thump
    for d, g, f in (
        (0.085, 0.30, 2600),
        (0.16, 0.22, 1900),
        (0.27, 0.17, 1400),
        (0.41, 0.12, 1100),
        (0.62, 0.085, 850),
        (0.9, 0.05, 650),
    ):  # echoes off houses and trees
        e = lp(nz(0.9), f) * np.exp(-t(0.9) * (9 + k)) * g * 2.2
        e *= np.minimum(t(0.9) / 0.012, 1)
        add(x, e, d * (1 + 0.05 * k))
    x += lp(nz(L), 900) * np.exp(-q * 2.6) * 0.10
    add(x, click(2100 + 90 * k, 70) * 0.16, 0.055)
    add(x, click(1500, 60) * 0.12, 0.085)
    save(f"S_GunShot{k+1}.wav", x)
x = np.zeros(int(R * 0.75))
add(x, bp(nz(0.35), 500, 3500) * np.hanning(int(R * 0.35)) * 0.22, 0)
add(x, click(900, 45, 0.09) * 0.35, 0.22)
add(x, click(1700, 55, 0.08) * 0.8, 0.40)
add(x, click(1250, 40, 0.12) * 1.0, 0.49)
save("S_GunDraw.wav", x, 0.55)
x = np.zeros(int(R * 0.5))
add(x, bp(nz(0.4), 400, 2800) * np.hanning(int(R * 0.4)) * 0.4, 0)
add(x, click(800, 50, 0.08) * 0.35, 0.2)
save("S_GunHide.wav", x, 0.4)
x = np.zeros(int(R * 1.9))
add(x, click(1100, 45, 0.1) * 0.7, 0.18)
add(x, bp(nz(0.5), 500, 3000) * np.hanning(int(R * 0.5)) * 0.2, 0.3)
add(x, click(700, 38, 0.14) * 1.0, 0.92)
add(x, click(1700, 55, 0.09) * 0.8, 1.36)
add(x, click(1250, 40, 0.12) * 1.0, 1.48)
save("S_GunReload.wav", x, 0.6)
x = np.zeros(int(R * 0.12))
add(x, click(2400, 90, 0.1), 0)
save("S_GunDry.wav", x, 0.35)
x = np.zeros(int(R * 0.9))
q = t(0.25)
for at, g in ((0, 1), (0.13, 0.6), (0.21, 0.4), (0.27, 0.25), (0.31, 0.15)):
    add(x, sum(np.sin(2 * np.pi * f * q) * np.exp(-q * (26 + f / 500)) for f in (4150, 6230, 8900)) * g, at)
save("S_GunShell.wav", x, 0.16)
x = np.zeros(int(R * 0.5))
add(x, bp(nz(0.4), 300, 4500) * np.exp(-t(0.4) * 34) * 2, 0)
add(x, lp(nz(0.4), 500) * np.exp(-t(0.4) * 22) * 3, 0)
save("S_GunHit.wav", x, 0.5)
