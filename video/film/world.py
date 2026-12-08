"""Backdrops and atmosphere for the film: skies, ridges, haze, dust, light."""

from __future__ import annotations

import math

import numpy as np

import design as d
import engine as e
import theme as th
from PIL import Image
from engine import hx
from design import stars, moon  # re-exported for shot code

W, H = e.W, e.H

_sky: dict = {}


def rgb(value):
    v = value.lstrip("#")
    return (int(v[0:2], 16), int(v[2:4], 16), int(v[4:6], 16))


def sky(act: str, ss: int):
    key = (act, ss)
    if key not in _sky:
        p = d.pal(act)
        _sky[key] = e.build_background(rgb(p["sky"][0]), rgb(p["sky"][1]),
                                       [p["blob"]], ss)
    return _sky[key]


def ridge(c, y, amp, colour, dx=0.0, seed=0.0, freq=1.0, bottom=H + 40):
    """A soft land ridge, shifted by `dx` for parallax."""
    pts = []
    n = 30
    for i in range(n + 1):
        x = i * (W + 300) / n - 150
        yy = (y
              + amp * math.sin((x * 0.0042) * freq + seed)
              + amp * 0.38 * math.sin(x * 0.0097 * freq + seed * 2.3)
              + amp * 0.13 * math.sin(x * 0.022 * freq + seed * 5.1))
        pts.append((x + dx, yy))
    pts += [(W + 300 + dx, bottom), (-150 + dx, bottom)]
    c.poly(pts, fill=colour)


_haze_cache: dict = {}


def haze(c, y0, y1, colour, a0=0.55, a1=0.0, steps=None):
    """Soft atmospheric band as a single composited gradient (no seams)."""
    key = (colour, round(y0), round(y1), c.ss, round(a0, 3), round(a1, 3))
    if key not in _haze_cache:
        w, h = c.img.size
        ys = np.arange(h, dtype=np.float32)[:, None]
        t = np.clip((ys - y0 * c.ss) / max(1.0, (y1 - y0) * c.ss), 0, 1)
        alpha = (a0 + (a1 - a0) * t) * 255
        mask = np.repeat(np.clip(alpha, 0, 255).astype(np.uint8), w, axis=1)
        solid = Image.new("RGB", (w, h), rgb(colour))
        _haze_cache[key] = (solid, Image.fromarray(mask, "L"))
    solid, mask = _haze_cache[key]
    c.img.paste(solid, (0, 0), mask)


_glow_cache: dict = {}


def _disc():
    y, x = np.mgrid[0:256, 0:256].astype(np.float32)
    rr = np.sqrt(((x - 127.5) / 127.5) ** 2 + ((y - 127.5) / 127.5) ** 2)
    a = np.clip(1 - rr, 0, 1) ** 2.1
    return Image.fromarray((a * 255).astype(np.uint8), "L")


def glow(c, x, y, r, colour, strength=0.5):
    """Smooth radial light. Cached per colour+radius, so it costs nothing
    after the first frame that uses it."""
    key = (colour, round(r), c.ss, round(strength, 3))
    if key not in _glow_cache:
        R = max(2, int(r * c.ss))
        mask = _disc().resize((R * 2, R * 2), Image.BICUBIC)
        a = np.asarray(mask, np.float32) / 255.0 * min(1.0, strength)
        mask = Image.fromarray((a * 255).astype(np.uint8), "L")
        solid = Image.new("RGB", (R * 2, R * 2), rgb(colour))
        _glow_cache[key] = (solid, mask)
    solid, mask = _glow_cache[key]
    R = solid.size[0] // 2
    c.img.paste(solid, (int(x * c.ss) - R, int(y * c.ss) - R), mask)


def sun(c, x, y, r, colour, strength=0.55):
    glow(c, x, y, r * 7.0, colour, strength)
    c.circle(x, y, r, hx(colour, 0.98))


def dust(c, t, n=70, colour="#FFFFFF", alpha=0.10, x0=0, x1=W, y0=380, y1=980,
         drift=16.0):
    """Specks that hang in the light. Deterministic, so frames are stable."""
    for i in range(n):
        s = (i * 0.61803398875) % 1.0
        r1 = (i * 0.7548776662) % 1.0
        r2 = (i * 0.5698402910) % 1.0
        x = x0 + s * (x1 - x0) + math.sin(t * 0.35 + i) * drift
        y = y0 + r1 * (y1 - y0) + math.sin(t * 0.27 + i * 1.7) * drift * 0.5
        rad = 0.7 + r2 * 1.9
        c.circle(x, y, rad, hx(colour, alpha * (0.4 + 0.6 * r2)))


def ground_shadow(c, cx, y, w, alpha=0.28, squash=0.16, colour="#000000"):
    c.ellipse(cx, y, w, w * squash, fill=hx(colour, alpha))


def title(c, text, y, alpha=1.0, size=64, tracking=14, colour="#EDE7DC", ss=1):
    f = th.font(th.DISPLAY_MED, size, ss)
    w = c.tw(text, f, tracking)
    c.text((W - w) / 2, y, text, f, hx(colour, alpha), tracking=tracking)


def caption(c, text, y, alpha=1.0, size=30, colour="#EDE7DC", ss=1, tracking=0.6,
            max_w=1180):
    f = th.font(th.SANS, size, ss)
    lines = c.wrap(text, f, max_w)
    lh = size * 1.55
    top = y - (len(lines) - 1) * lh / 2
    for i, line in enumerate(lines):
        w = c.tw(line, f, tracking)
        c.text((W - w) / 2, top + i * lh, line, f, hx(colour, alpha), tracking=tracking)
