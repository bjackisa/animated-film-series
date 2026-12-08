"""Sound design for *Rebecca the Bride* — every sound except the voice.

Nothing here is sampled. Wind, camels, water, fire, crowds, gold and the score
are all synthesised with numpy from noise, sine partials and envelopes, then
placed on the film's own timeline so picture and sound cannot drift apart.

    python3 film/sound.py            -> film/output/mix.wav
"""

from __future__ import annotations

import math
import os
import sys
import wave

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
VIDEO = os.path.dirname(HERE)
sys.path.insert(0, VIDEO)
sys.path.insert(0, HERE)

import shots as sh  # noqa: E402

SR = 48000
OUT = os.path.join(HERE, "output")

rng = np.random.default_rng(20261208)


# --------------------------------------------------------------------------
# primitives
# --------------------------------------------------------------------------

def n_of(dur):
    return int(round(dur * SR))


def noise(dur):
    return rng.standard_normal(n_of(dur)).astype(np.float32)


def band(x, lo, hi=None, slope=4):
    """Zero-phase band-pass by FFT: cheap, clean, no ringing at the edges."""
    n = x.size
    spec = np.fft.rfft(x)
    f = np.fft.rfftfreq(n, 1.0 / SR)
    f[0] = 1e-3
    h = 1.0 / (1.0 + (lo / f) ** slope)
    if hi:
        h = h * (1.0 / (1.0 + (f / hi) ** slope))
    return np.fft.irfft(spec * h, n=n).astype(np.float32)


def env(dur, attack=0.05, decay=None, curve=2.0):
    """Attack/decay envelope, `decay` defaults to the rest of the sound."""
    n = n_of(dur)
    a = max(1, n_of(attack))
    e = np.ones(n, dtype=np.float32)
    e[:a] = np.linspace(0, 1, a, dtype=np.float32) ** (1 / curve)
    if decay:
        d = min(n - a, n_of(decay))
        e[n - d:] *= np.linspace(1, 0, d, dtype=np.float32) ** curve
    return e


def sweep(dur, f0, f1, shape="exp"):
    """A sine whose pitch slides — needed for glugs, creaks and whistles."""
    n = n_of(dur)
    if shape == "exp":
        f = f0 * (f1 / f0) ** np.linspace(0, 1, n)
    else:
        f = np.linspace(f0, f1, n)
    phase = np.cumsum(2 * math.pi * f / SR)
    return np.sin(phase).astype(np.float32)


def lfo(dur, rate, depth=1.0, phase=0.0):
    n = n_of(dur)
    t = np.arange(n, dtype=np.float32) / SR
    return (1.0 + depth * np.sin(2 * math.pi * rate * t + phase)).astype(np.float32)


def place(buf, t0, mono, gain=1.0, pan=0.0):
    """Mix a mono sound into the stereo buffer at time t0."""
    i0 = int(round(t0 * SR))
    n = mono.size
    if i0 >= buf.shape[0]:
        return
    if i0 < 0:
        mono = mono[-i0:]
        n = mono.size
        i0 = 0
    n = min(n, buf.shape[0] - i0)
    if n <= 0:
        return
    a = (pan + 1) * math.pi / 4
    buf[i0:i0 + n, 0] += mono[:n] * (gain * math.cos(a))
    buf[i0:i0 + n, 1] += mono[:n] * (gain * math.sin(a))


def adds(x, i, y, g=1.0):
    """Add y into x at offset i, truncating instead of broadcasting to death."""
    if i < 0 or i >= x.size:
        return
    m = min(y.size, x.size - i)
    x[i:i + m] += y[:m] * g


def place_st(buf, t0, stereo, gain=1.0):
    i0 = int(round(t0 * SR))
    n = min(stereo.shape[0], buf.shape[0] - i0)
    if n > 0 and i0 >= 0:
        buf[i0:i0 + n] += stereo[:n] * gain


# --------------------------------------------------------------------------
# continuous beds
# --------------------------------------------------------------------------

def b_wind(dur, level=1.0):
    n = n_of(dur)
    w = noise(dur)
    w = band(w, 55, 780) * 1.0 + band(noise(dur), 900, 3200) * 0.20
    gust = (0.55 + 0.45 * np.sin(2 * math.pi * 0.071 * np.arange(n) / SR + 1.1))
    gust *= (0.75 + 0.25 * np.sin(2 * math.pi * 0.021 * np.arange(n) / SR))
    out = w * gust.astype(np.float32)
    out /= (np.abs(out).max() + 1e-9)
    # decorrelated stereo
    w2 = band(noise(dur), 60, 820)
    w2 /= (np.abs(w2).max() + 1e-9)
    st = np.stack([out, w2 * gust.astype(np.float32) * 0.9], axis=1)
    return st.astype(np.float32) * 0.55 * level


def b_night(dur, level=1.0):
    n = n_of(dur)
    t = np.arange(n) / SR
    out = band(noise(dur), 40, 220) * 0.25
    # crickets: short chirp trains
    for k in range(int(dur / 1.35) + 1):
        start = k * 1.35 + rng.uniform(-0.2, 0.2)
        if start < 0 or start > dur - 0.2:
            continue
        for j in range(4):
            c = sweep(0.018, 4300, 4600) * np.hanning(n_of(0.018))
            i = n_of(start + j * 0.045)
            adds(out, i, c, 0.10 * rng.uniform(0.5, 1.0))
    return np.stack([out, out * 0.92], axis=1).astype(np.float32) * level


def b_room(dur, level=1.0):
    n = n_of(dur)
    t = np.arange(n) / SR
    x = band(noise(dur), 30, 180) * 0.5
    x += 0.06 * np.sin(2 * math.pi * 52 * t) * (0.6 + 0.4 * np.sin(2 * math.pi * 0.13 * t))
    x += band(noise(dur), 1400, 5200) * 0.04
    return np.stack([x, band(x, 30, 200) * 0.95], axis=1).astype(np.float32) * level


def b_fire(dur, level=1.0):
    n = n_of(dur)
    x = band(noise(dur), 30, 300) * 0.35
    x += 0.10 * np.sin(2 * math.pi * 41 * np.arange(n) / SR)
    cracks = int(dur * 5)
    for _ in range(cracks):
        t0 = rng.uniform(0, dur - 0.08)
        c = band(noise(0.06), 700, 5200) * np.hanning(n_of(0.06)) ** 2
        i = n_of(t0)
        g = rng.uniform(0.2, 1.0) ** 2
        adds(x, i, c, 0.9 * g)
    return np.stack([x, x * 0.9], axis=1).astype(np.float32) * 0.7 * level


def _foot(x, i, gain, hard=False):
    n = x.size
    th = sweep(0.16, 105 if not hard else 150, 48) * np.hanning(n_of(0.16)) ** 2
    adds(x, i, th, 0.9 * gain)
    nz = band(noise(0.10), 200, 1400 if hard else 700) * np.hanning(n_of(0.10)) ** 2
    adds(x, i, nz, (0.25 if hard else 0.16) * gain)


def b_camel(dur, level=1.0):
    """Four-foot gait: a soft double thump, a leather creak, an occasional grunt."""
    n = n_of(dur)
    x = np.zeros(n, dtype=np.float32)
    period = 0.86
    k = 0
    t = 0.12
    while t < dur:
        _foot(x, n_of(t), 0.55 + rng.uniform(-0.12, 0.12))
        _foot(x, n_of(t + 0.19), 0.35 + rng.uniform(-0.1, 0.1))
        t += period * (1 + rng.uniform(-0.03, 0.03))
        k += 1
        if k % 3 == 0:                       # saddle leather
            c = band(noise(0.55), 900, 2400) * np.hanning(n_of(0.55))
            i = n_of(t - 0.3)
            adds(x, i, c, 0.5)
    return np.stack([x, np.roll(x, 90)], axis=1).astype(np.float32) * 0.8 * level


def _voice(dur, f0, level=1.0, hal=True):
    """One mumbling voice: filtered noise shaped into syllables."""
    n = n_of(dur)
    x = band(noise(dur), 180, 3200)
    syl = np.ones(n, dtype=np.float32)
    t = 0.0
    while t < dur:
        ln = rng.uniform(0.09, 0.22)
        i = n_of(t)
        j = min(n, i + n_of(ln))
        if i >= n:
            break
        body = np.sin(np.linspace(0, math.pi, j - i)) ** 0.6
        syl[i:j] *= body.astype(np.float32)
        gap = rng.uniform(0.04, 0.20)
        k = min(n, j + n_of(gap))
        syl[j:k] *= 0.06
        t += ln + gap
    # crude formant emphasis
    x = band(x, 250, 900) * 0.9 + band(x, 900, 2600) * 0.45
    x = x * syl
    return x * level


def b_men(dur, level=1.0, voices=3, far=False):
    n = n_of(dur)
    out = np.zeros((n, 2), dtype=np.float32)
    for v in range(voices):
        d = dur + 0.5
        x = _voice(d, 120 + v * 30, level * rng.uniform(0.5, 1.0))
        if far:
            x = band(x, 120, 1500)
        pan = rng.uniform(-0.65, 0.65)
        st = np.stack([x * (0.5 - 0.5 * pan), x * (0.5 + 0.5 * pan)], axis=1)
        off = rng.uniform(0, 0.5)
        i0 = n_of(off)
        m = min(n - i0, st.shape[0])
        out[i0:i0 + m] += st[:m]
    return out * 0.5


def b_crowd(dur, level=1.0, far=False):
    return b_men(dur, level * (0.75 if far else 1.0), voices=6, far=far)


def b_water(dur, level=1.0):
    n = n_of(dur)
    x = band(noise(dur), 220, 1800)
    am = (0.45 + 0.55 * np.sin(2 * math.pi * 0.31 * np.arange(n) / SR) ** 2)
    x = x * am
    for _ in range(int(dur * 1.6)):          # droplets
        t0 = rng.uniform(0, dur - 0.2)
        d = sweep(0.09, rng.uniform(900, 1800), rng.uniform(400, 700))
        d *= np.hanning(n_of(0.09)) ** 2
        adds(x, n_of(t0), d, 0.22)
    return np.stack([x, np.roll(x, 130)], axis=1).astype(np.float32) * 0.5 * level


def b_cloth(dur, level=1.0):
    n = n_of(dur)
    x = band(noise(dur), 400, 3800)
    envl = np.zeros(n, dtype=np.float32)
    t = 0.0
    while t < dur:
        ln = rng.uniform(0.3, 1.1)
        i, j = n_of(t), min(n, n_of(t + ln))
        if i >= n:
            break
        envl[i:j] = np.hanning(j - i).astype(np.float32) * rng.uniform(0.4, 1.0)
        t += ln + rng.uniform(0.4, 1.4)
    return np.stack([x * envl, np.roll(x * envl, 60)], axis=1) * 0.35 * level


def b_grain(dur, level=1.0):
    n = n_of(dur)
    x = band(noise(dur), 2200, 9000)
    am = (0.5 + 0.5 * np.sin(2 * math.pi * 0.19 * np.arange(n) / SR)) ** 2
    return np.stack([x * am, np.roll(x * am, 80)], axis=1) * 0.14 * level


def b_storm(dur, level=1.0):
    n = n_of(dur)
    w = band(noise(dur), 50, 2600)
    am = (0.35 + 0.65 * (0.5 + 0.5 * np.sin(2 * math.pi * 0.09 * np.arange(n) / SR))) ** 2
    x = w * am
    x /= (np.abs(x).max() + 1e-9)
    return np.stack([x, band(noise(dur), 50, 2600) * am], axis=1) * 0.75 * level


def b_hooves(dur, level=1.0):
    n = n_of(dur)
    x = np.zeros(n, dtype=np.float32)
    t = 0.1
    while t < dur:
        _foot(x, n_of(t), 0.7, hard=True)
        t += 0.72 * (1 + rng.uniform(-0.04, 0.04))
    return np.stack([x, np.roll(x, 70)], axis=1) * 0.7 * level


def b_birds(dur, level=1.0):
    n = n_of(dur)
    x = np.zeros(n, dtype=np.float32)
    for _ in range(int(dur * 0.7)):
        t0 = rng.uniform(0, max(0.1, dur - 0.4))
        f0 = rng.uniform(2400, 4200)
        d = sweep(0.14, f0, f0 * rng.uniform(0.55, 0.85))
        d *= np.hanning(n_of(0.14))
        i = n_of(t0)
        if i + d.size < n:
            x[i:i + d.size] += d * rng.uniform(0.2, 0.6)
    return np.stack([x, np.roll(x, 140)], axis=1) * 0.22 * level


def b_swell(dur, level=1.0):
    """A low string pad that rises and falls — used under the emotional beats."""
    n = n_of(dur)
    t = np.arange(n) / SR
    x = np.zeros(n, dtype=np.float32)
    for f, g in ((55.0, 1.0), (82.5, 0.55), (110.0, 0.45), (164.8, 0.22)):
        x += g * np.sin(2 * math.pi * f * t + rng.uniform(0, 6.28))
        x += g * 0.3 * np.sin(2 * math.pi * f * 1.004 * t)
    x = band(x, 40, 900)
    x *= (np.hanning(n) ** 0.7)
    return np.stack([x, np.roll(x, 300)], axis=1) * 0.25 * level


BEDS = {
    "wind": lambda d, l: b_wind(d, l),
    "night": lambda d, l: b_night(d, l),
    "room": lambda d, l: b_room(d, l),
    "fire": lambda d, l: b_fire(d, l),
    "camel": lambda d, l: b_camel(d, l),
    "men": lambda d, l: b_men(d, l, 3),
    "crowd": lambda d, l: b_crowd(d, l),
    "crowd_low": lambda d, l: b_crowd(d, l, far=True),
    "water": lambda d, l: b_water(d, l),
    "cloth": lambda d, l: b_cloth(d, l),
    "grain": lambda d, l: b_grain(d, l),
    "storm": lambda d, l: b_storm(d, l),
    "hooves": lambda d, l: b_hooves(d, l),
    "birds": lambda d, l: b_birds(d, l),
    "swell": lambda d, l: b_swell(d, l),
    "clink": lambda d, l: b_clink_bed(d, l),
}


def b_clink_bed(dur, level=1.0):
    """Sparse gold: a bracelet shifting on a wrist every few seconds."""
    n = n_of(dur)
    x = np.zeros(n, dtype=np.float32)
    t = rng.uniform(0.3, 1.4)
    while t < dur - 0.4:
        c = ev_clink(rng.uniform(0.8, 1.4))
        i = n_of(t)
        adds(x, i, c, rng.uniform(0.3, 0.9))
        t += rng.uniform(1.1, 3.4)
    return np.stack([x, np.roll(x, 40)], axis=1) * 0.5 * level


# --------------------------------------------------------------------------
# one-shots
# --------------------------------------------------------------------------

def verb(x, mix=0.35):
    """Cheap early-reflection reverb: four taps, no convolution."""
    out = x.copy()
    for ms, g in ((23, 0.30), (41, 0.22), (67, 0.15), (101, 0.10)):
        d = int(ms * SR / 1000)
        if d < out.size:
            out[d:] += x[:-d] * g * mix
    return out


def ev_bell(g=1.0):
    n = n_of(3.4)
    t = np.arange(n) / SR
    x = np.zeros(n, dtype=np.float32)
    for f, a, d in ((196.0, 1.0, 1.6), (392.0, 0.5, 1.1), (523.0, 0.3, 0.8),
                    (784.0, 0.18, 0.5), (1176.0, 0.08, 0.3)):
        x += a * np.sin(2 * math.pi * f * t + rng.uniform(0, 6)) * np.exp(-t / d)
    return verb(x * 0.35 * g)


def ev_splash(g=1.0):
    n = n_of(0.9)
    x = band(noise(0.9), 400, 7000) * np.exp(-np.arange(n) / (0.22 * SR))
    low = band(noise(0.25), 200, 900) * np.exp(-np.arange(n_of(0.25)) / (0.06 * SR))
    x[:low.size] += low * 0.8
    for _ in range(5):
        d = sweep(0.12, rng.uniform(1000, 2200), rng.uniform(400, 800))
        i = n_of(rng.uniform(0.1, 0.5))
        adds(x, i, d * np.hanning(d.size), 0.25)
    return verb(x * 0.55 * g)


def ev_pour(g=1.0):
    d = 2.2
    n = n_of(d)
    t = np.arange(n) / SR
    x = band(noise(d), 500, 5200) * (0.45 + 0.55 * np.sin(2 * math.pi * 7.5 * t) ** 2)
    x *= np.hanning(n) ** 0.6
    for _ in range(14):
        b = sweep(0.05, rng.uniform(700, 1400), rng.uniform(300, 600))
        i = n_of(rng.uniform(0.1, d - 0.2))
        adds(x, i, b * np.hanning(b.size), 0.35)
    return verb(x * 0.4 * g)


def ev_gulp(g=1.0):
    n = n_of(1.1)
    x = np.zeros(n, dtype=np.float32)
    for k in range(3):
        d = sweep(0.18, 320, 90) * np.hanning(n_of(0.18)) ** 2
        adds(x, n_of(0.15 + k * 0.28), d, 0.7)
    adds(x, 0, band(noise(0.6), 200, 1600) * np.hanning(n_of(0.6)), 0.08)
    return verb(x * 0.5 * g)


def ev_clink(g=1.0):
    n = n_of(0.9)
    t = np.arange(n) / SR
    x = np.zeros(n, dtype=np.float32)
    base = rng.uniform(2200, 2800)
    for f, a, d in ((base, 1.0, 0.16), (base * 1.51, 0.6, 0.11),
                    (base * 2.13, 0.4, 0.08), (base * 3.1, 0.2, 0.05)):
        x += a * np.sin(2 * math.pi * f * t * rng.uniform(0.999, 1.001)) * np.exp(-t / d)
    return verb(x * 0.16 * g)


def ev_step(g=1.0):
    x = np.zeros(n_of(0.5), dtype=np.float32)
    _foot(x, 0, 1.0)
    return verb(x * 0.6 * g)


def ev_door(g=1.0):
    n = n_of(1.6)
    creak = sweep(1.0, rng.uniform(180, 260), rng.uniform(420, 620), "lin")
    tc = np.arange(creak.size) / SR
    creak *= (0.5 + 0.5 * np.sin(2 * math.pi * 11 * tc)) ** 2
    creak = band(creak, 300, 2600) * 0.5
    thud = sweep(0.5, 120, 45) * np.hanning(n_of(0.5)) ** 2
    out = np.zeros(n, dtype=np.float32)
    out[:n_of(1.0)] += creak[:n_of(1.0)] * 0.7
    adds(out, n_of(1.05), thud, 0.8)
    return verb(out * 0.5 * g)


def ev_grunt(g=1.0):
    """A camel complaining: low, sour, and entirely unbothered by dignity."""
    d = 1.5
    n = n_of(d)
    t = np.arange(n) / SR
    f = 92 * (1 + 0.06 * np.sin(2 * math.pi * 5.5 * t)) * (1 - 0.18 * t / d)
    ph = np.cumsum(2 * math.pi * f / SR)
    x = (np.sin(ph) + 0.5 * np.sin(2 * ph) + 0.25 * np.sin(3 * ph)).astype(np.float32)
    x = band(x, 60, 900)
    x *= np.hanning(n) ** 0.8
    return verb(x * 0.30 * g)


def ev_saddle(g=1.0):
    x = band(noise(0.8), 800, 2600) * (0.5 + 0.5 * np.sin(
        2 * math.pi * 9 * np.arange(n_of(0.8)) / SR)) ** 2
    x *= np.hanning(x.size) ** 1.5
    return verb(x * 0.30 * g)


def ev_roar(g=1.0):
    d = 5.0
    n = n_of(d)
    x = band(noise(d), 40, 900)
    x *= (np.hanning(n) ** 0.5) * (0.6 + 0.4 * np.sin(
        2 * math.pi * 0.7 * np.arange(n) / SR))
    return x * 0.5 * g


def ev_straw(g=1.0):
    n = n_of(0.9)
    x = band(noise(0.9), 1800, 8000)
    e = np.zeros(n, dtype=np.float32)
    for _ in range(9):
        i = n_of(rng.uniform(0, 0.75))
        ln = n_of(rng.uniform(0.03, 0.1))
        m = min(ln, n - i)
        e[i:i + m] = np.hanning(m) * rng.uniform(0.4, 1.0)
    return verb(x * e * 0.30 * g)


def ev_slurp(g=1.0):
    d = 1.2
    n = n_of(d)
    x = band(noise(d), 300, 2600)
    x *= np.linspace(0.2, 1.0, n) ** 2 * np.exp(-np.arange(n) / (0.5 * SR))
    for k in range(4):
        b = sweep(0.08, rng.uniform(500, 1100), rng.uniform(200, 400))
        i = n_of(0.1 + k * 0.22)
        adds(x, i, b * np.hanning(b.size), 0.25)
    return verb(x * 0.35 * g)


EVENTS = {
    "bell": ev_bell, "splash": ev_splash, "pour": ev_pour, "gulp": ev_gulp,
    "clink": ev_clink, "step": ev_step, "door": ev_door, "grunt": ev_grunt,
    "saddle": ev_saddle, "roar": ev_roar, "straw": ev_straw, "slurp": ev_slurp,
}


# --------------------------------------------------------------------------
# score — a drone that follows the acts, and one low hit per act
# --------------------------------------------------------------------------

ACTS = [  # (start, end, root Hz, name)
    (0.0, 239.0, 73.42, "house of the dead"),
    (239.0, 358.0, 58.27, "preparation"),
    (358.0, 570.0, 87.31, "the road"),
    (570.0, 814.0, 73.42, "the well"),
    (814.0, 1062.0, 65.41, "bethuel"),
    (1062.0, 1142.0, 87.31, "i will go"),
    (1142.0, 1212.0, 73.42, "the field"),
]


def drone(dur, root, level=1.0):
    n = n_of(dur)
    t = np.arange(n) / SR
    x = np.zeros(n, dtype=np.float32)
    for mult, amp in ((1.0, 1.0), (1.5, 0.5), (2.0, 0.42), (3.0, 0.16), (4.0, 0.07)):
        x += amp * np.sin(2 * math.pi * root * mult * t + rng.uniform(0, 6.28))
        x += amp * 0.25 * np.sin(2 * math.pi * root * mult * 1.003 * t)
    x = band(x, 30, 700)
    x *= (0.55 + 0.45 * np.sin(2 * math.pi * 0.013 * t)) ** 2
    return np.stack([x, np.roll(x, 400)], axis=1) * 0.09 * level


def hit(level=1.0):
    n = n_of(4.0)
    t = np.arange(n) / SR
    x = (np.sin(2 * math.pi * 48 * t) * np.exp(-t / 0.7)
         + 0.4 * np.sin(2 * math.pi * 72 * t) * np.exp(-t / 0.4))
    return verb(x.astype(np.float32) * 0.30 * level)


# --------------------------------------------------------------------------
# mix
# --------------------------------------------------------------------------

def build_beds(buf, scenes, verbose=True):
    """Group consecutive shots that share a bed into runs, then render each run."""
    runs = {}
    for sc in scenes:
        for name, lvl in sc.snd.items():
            runs.setdefault(name, [])
            if runs[name] and abs(runs[name][-1][1] - sc.start) < 1.0:
                a, _, lv = runs[name][-1]
                runs[name][-1] = (a, sc.start + sc.dur, max(lv, lvl))
            else:
                runs[name].append((sc.start, sc.start + sc.dur, lvl))
    for name, spans in runs.items():
        fn = BEDS.get(name)
        if not fn:
            continue
        for a, b, lvl in spans:
            dur = max(0.4, b - a + 1.2)
            st = fn(dur, lvl)
            n = min(st.shape[0], buf.shape[0] - n_of(a) if n_of(a) >= 0 else 0)
            i0 = max(0, n_of(a))
            if n <= 0:
                continue
            fade = np.ones(n, dtype=np.float32)
            f = min(n // 2, n_of(0.8))
            if f > 2:
                fade[:f] = np.linspace(0, 1, f) ** 1.5
                fade[-f:] *= np.linspace(1, 0, f) ** 1.5
            buf[i0:i0 + n] += st[:n] * fade[:, None]
        if verbose:
            print(f"  bed {name:10s} {len(spans)} run(s)")


def main():
    os.makedirs(OUT, exist_ok=True)
    total = sh.total() + 1.0
    n = n_of(total)
    path = os.path.join(OUT, "_mix.f32")
    buf = np.memmap(path, dtype=np.float32, mode="w+", shape=(n, 2))
    buf[:] = 0.0
    scenes = sh.build_scenes()

    print("beds")
    build_beds(buf, scenes)

    print("events")
    placed = 0
    for sc in scenes:
        for name, at, g in sc.ev:
            fn = EVENTS.get(name)
            if not fn:
                continue
            place(buf, sc.start + at, fn(g), g, pan=rng.uniform(-0.35, 0.35))
            placed += 1
    print(f"  {placed} one-shots")

    print("score")
    for a, b, root, name in ACTS:
        b = min(b, total)
        if b <= a:
            continue
        st = drone(b - a + 0.4, root)
        place_st(buf, a, st, 1.0)
        place(buf, a, hit(1.0), 0.9)
        print(f"  act {name:20s} {a:6.1f}-{b:6.1f}s  root {root:.1f}Hz")

    print("mastering")
    peak = float(np.abs(buf).max())
    print(f"  raw peak {peak:.3f}")
    buf *= (0.60 / max(peak, 1e-6))         # headroom left for the voice
    # gentle soft-knee so nothing clips after the gain
    for i in range(0, n, 1_000_000):
        j = min(n, i + 1_000_000)
        chunk = np.asarray(buf[i:j])
        buf[i:j] = np.tanh(chunk * 1.15) * 0.94

    wav = os.path.join(OUT, "mix.wav")
    with wave.open(wav, "wb") as fh:
        fh.setnchannels(2)
        fh.setsampwidth(2)
        fh.setframerate(SR)
        for i in range(0, n, 500_000):
            j = min(n, i + 500_000)
            fh.writeframes((np.asarray(buf[i:j]) * 32767).astype("<i2").tobytes())
    buf.flush()
    del buf
    os.remove(path)
    print(f"wrote {wav}  {total:.1f}s  {os.path.getsize(wav) / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
