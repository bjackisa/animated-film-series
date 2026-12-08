"""Art system for *Rebecca the Bride*.

Layered paper-cut silhouette. Everything is drawn as a flat shape from a
profile outline, so a figure reads as a person through its nose, chin and
posture rather than through a drawn face. That keeps the film out of
cartoon territory and puts the acting in the staging.

All coordinates are logical 1920x1080 pixels; `y` grows downward.
"""

from __future__ import annotations

import math

import engine as e
from engine import hx

# --------------------------------------------------------------------------
# palettes — one per act
# --------------------------------------------------------------------------

PALETTES = {
    "oath": {  # I — Abraham's tent, night
        "sky": ("#15100E", "#080607"),
        "blob": (1700, 200, 900, (232, 162, 87), 0.30),
        "far": "#3A2A1C",
        "mid": "#241A12",
        "near": "#0D0806",
        "ink": "#050404",
        "light": "#E8A257",
        "accent": "#C9762F",
    },
    "road": {  # II — the desert crossing
        "sky": ("#F4DCB0", "#DFA45E"),
        "blob": (960, 240, 1200, (255, 240, 205), 0.45),
        "far": "#C68F55",
        "mid": "#9A6534",
        "near": "#5B3820",
        "ink": "#2B1B10",
        "light": "#FFEFD0",
        "accent": "#E8A257",
    },
    "well": {  # III — the well at dusk
        "sky": ("#E9A687", "#3A2C4B"),
        "blob": (1500, 780, 900, (255, 196, 150), 0.35),
        "far": "#6B4A5E",
        "mid": "#3B2A3C",
        "near": "#1C1420",
        "ink": "#140E18",
        "light": "#F6C9A8",
        "accent": "#6FD2C7",
    },
    "house": {  # IV — Bethuel's house, night into morning
        "sky": ("#181B2C", "#0A0B13"),
        "blob": (900, 300, 800, (242, 180, 94), 0.28),
        "far": "#22243A",
        "mid": "#14151F",
        "near": "#08080D",
        "ink": "#06060A",
        "light": "#F2B45E",
        "accent": "#C9A227",
    },
    "night": {  # deep night, no moon
        "sky": ("#0B1020", "#04060C"),
        "blob": (1500, 260, 700, (200, 210, 240), 0.18),
        "far": "#242C40", "mid": "#141A28", "near": "#090C14",
        "ink": "#020306", "light": "#C9D2E8", "accent": "#8FA0C0",
    },
    "dawn": {  # first light, cold and rose
        "sky": ("#3B3550", "#E8B48A"),
        "blob": (1360, 720, 900, (255, 200, 160), 0.5),
        "far": "#54486A", "mid": "#2E2740", "near": "#141020",
        "ink": "#0C0A14", "light": "#FFC89A", "accent": "#E8B48A",
    },
    "noon": {  # bleached, hostile, no shade
        "sky": ("#F7E7C0", "#E7B77A"),
        "blob": (960, 200, 1300, (255, 250, 225), 0.55),
        "far": "#C9A06A", "mid": "#9A7442", "near": "#5D4324",
        "ink": "#2A1D11", "light": "#FFF6E0", "accent": "#E7B77A",
    },
    "storm": {  # dust, low contrast, ochre
        "sky": ("#C08A52", "#8A5A2E"),
        "blob": (1000, 500, 1200, (230, 190, 140), 0.45),
        "far": "#8A6238", "mid": "#5E4020", "near": "#3A2614",
        "ink": "#1E1408", "light": "#E8C08A", "accent": "#C08A52",
    },
    "camp": {  # deep night, one fire
        "sky": ("#0B1120", "#05070D"),
        "blob": (900, 760, 700, (240, 160, 80), 0.35),
        "far": "#222A3C", "mid": "#141A28", "near": "#090C14",
        "ink": "#020306", "light": "#F0A050", "accent": "#FFCF8A",
    },
    "field": {  # V — the field at evening
        "sky": ("#8E7FA8", "#E9A97E"),
        "blob": (1250, 720, 1100, (255, 214, 160), 0.40),
        "far": "#6E5C7A",
        "mid": "#3E3348",
        "near": "#1A1622",
        "ink": "#100D16",
        "light": "#FFD9AE",
        "accent": "#E9A97E",
    },
}


def pal(name):
    return PALETTES[name]


# --------------------------------------------------------------------------
# geometry helpers
# --------------------------------------------------------------------------

def catmull(points, closed=True, samples=8):
    """Catmull-Rom spline through `points` — organic edges from few controls."""
    pts = list(points)
    n = len(pts)
    if n < 3:
        return pts
    out = []
    idx = range(n) if closed else range(n - 1)
    for i in idx:
        p0 = pts[(i - 1) % n] if closed else pts[max(i - 1, 0)]
        p1, p2 = pts[i % n], pts[(i + 1) % n]
        p3 = pts[(i + 2) % n] if closed else pts[min(i + 2, n - 1)]
        for s in range(samples):
            t = s / samples
            t2, t3 = t * t, t * t * t
            x = 0.5 * (2 * p1[0] + (-p0[0] + p2[0]) * t
                       + (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t2
                       + (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t3)
            y = 0.5 * (2 * p1[1] + (-p0[1] + p2[1]) * t
                       + (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t2
                       + (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t3)
            out.append((x, y))
    return out


def limb(c, p0, p1, r0, r1, fill):
    """Tapered capsule between two points (arms, legs, necks, trunks)."""
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    L = math.hypot(dx, dy) or 1e-6
    nx, ny = -dy / L, dx / L
    c.poly([(p0[0] + nx * r0, p0[1] + ny * r0),
            (p1[0] + nx * r1, p1[1] + ny * r1),
            (p1[0] - nx * r1, p1[1] - ny * r1),
            (p0[0] - nx * r0, p0[1] - ny * r0)], fill=fill)
    c.circle(p0[0], p0[1], r0, fill)
    c.circle(p1[0], p1[1], r1, fill)


def curve(c, pts, fill, w0, w1):
    """Tapered stroke along a polyline — fronds, ropes, reins."""
    n = len(pts)
    for i in range(n - 1):
        r0 = w0 + (w1 - w0) * i / (n - 1)
        r1 = w0 + (w1 - w0) * (i + 1) / (n - 1)
        limb(c, pts[i], pts[i + 1], r0, r1, fill)


# --------------------------------------------------------------------------
# head: a profile with brow, nose, lips and chin
# --------------------------------------------------------------------------

HEAD = [
    (0.04, -1.00), (0.34, -0.94), (0.56, -0.78), (0.66, -0.56),
    (0.62, -0.40), (0.70, -0.30), (0.86, -0.10), (0.88, 0.00),
    (0.74, 0.07), (0.75, 0.15), (0.65, 0.22), (0.72, 0.31),
    (0.58, 0.42), (0.44, 0.56), (0.20, 0.64), (-0.10, 0.62),
    (-0.40, 0.50), (-0.58, 0.22), (-0.60, -0.24), (-0.42, -0.72),
]


def _frame(cx, cy, r, tilt, facing):
    a = math.radians(tilt)
    ca, sa = math.cos(a), math.sin(a)

    def f(px, py):
        px = px * facing
        return (cx + (px * ca - py * sa) * r, cy + (px * sa + py * ca) * r)
    return f


def head(c, cx, cy, r, fill, tilt=0.0, facing=1, style="hair", extra=None):
    f = _frame(cx, cy, r, tilt, facing)
    c.poly([f(*p) for p in catmull(HEAD, True, 6)], fill=fill)

    if style == "hair":                       # hair over the skull, low bun
        pts = [(0.30, -0.86), (0.10, -1.06), (-0.20, -1.10), (-0.50, -0.96),
               (-0.74, -0.66), (-0.84, -0.14), (-0.88, 0.50), (-0.74, 0.72),
               (-0.52, 0.64), (-0.44, 0.20), (-0.46, -0.20), (-0.30, -0.58),
               (-0.04, -0.74), (0.20, -0.76)]
        c.poly([f(*p) for p in catmull(pts, True, 6)], fill=fill)
        bx, by = f(-0.72, 0.40)
        c.ellipse(bx, by, r * 0.27, r * 0.31, fill=fill)

    elif style == "cloth":                    # head-cloth framing the face to the shoulders
        pts = [(0.38, -0.80), (0.14, -1.08), (-0.22, -1.10), (-0.56, -0.94),
               (-0.82, -0.58), (-0.92, 0.06), (-0.86, 0.62), (-0.62, 0.78),
               (-0.48, 0.52), (-0.50, 0.04), (-0.44, -0.48), (-0.10, -0.76),
               (0.18, -0.76)]
        c.poly([f(*p) for p in catmull(pts, True, 6)], fill=fill)

    elif style == "wrap":                     # man's headwrap with a tail at the nape
        pts = [(0.36, -0.86), (0.10, -1.12), (-0.28, -1.10), (-0.62, -0.88),
               (-0.84, -0.50), (-0.88, 0.06), (-0.72, 0.22), (-0.62, -0.16),
               (-0.54, -0.56), (-0.22, -0.82), (0.14, -0.80)]
        c.poly([f(*p) for p in catmull(pts, True, 6)], fill=fill)
        tail = [(-0.66, -0.20), (-0.80, 0.14), (-0.74, 0.44), (-0.60, 0.30),
                (-0.62, 0.02), (-0.56, -0.16)]
        c.poly([f(*p) for p in catmull(tail, True, 5)], fill=fill)

    if extra == "beard":
        pts = [(0.36, 0.30), (0.50, 0.50), (0.38, 0.86), (0.06, 0.80),
               (-0.22, 0.60), (-0.14, 0.36), (0.10, 0.34)]
        c.poly([f(*p) for p in catmull(pts, True, 6)], fill=fill)


# --------------------------------------------------------------------------
# figures
# --------------------------------------------------------------------------

# arm poses: (upper angle, fore angle) in degrees from vertical, +ve = forward
POSES = {
    "stand":    dict(back=(7, 5), front=(11, 7), hem=1.00),
    "open":     dict(back=(-16, -12), front=(54, 26), hem=1.00),
    "raise":    dict(back=(8, 6), front=(116, 22), hem=0.98),
    "bless":    dict(back=(7, 5), front=(94, 76), hem=1.00),
    "carry":    dict(back=(9, 7), front=(150, 14), hem=0.98),
    "pour":     dict(back=(-20, -16), front=(68, 30), hem=1.04),
    "pray":     dict(back=(128, 30), front=(134, 34), hem=1.10, low=0.80),
    "reach":    dict(back=(5, 3), front=(82, 18), hem=1.00),
    "walk":     dict(back=(-18, -8), front=(22, 10), hem=1.06),
    "face":     dict(back=(3, 1), front=(5, 3), hem=1.02),
    "lift":     dict(back=(6, 4), front=(62, 96), hem=1.00),
    "run":      dict(back=(-34, -54), front=(46, 74), hem=1.10),
    "bow":      dict(back=(10, 8), front=(24, 58), hem=1.00, low=0.92),
    "weep":     dict(back=(26, -152), front=(32, -158), hem=1.02, low=0.96),
    "hold":     dict(back=(2, 0), front=(74, 12), hem=1.00),
    "raise_both": dict(back=(148, 18), front=(154, 22), hem=1.00),
    "point":    dict(back=(8, 6), front=(94, 4), hem=1.00),
    "serve":    dict(back=(6, 4), front=(58, 34), hem=1.00),
    "guard":    dict(back=(-8, -4), front=(26, 52), hem=1.00),
}

# body landmarks as a fraction of total height, measured up from the ground
HIP, SHOULDER = 0.500, 0.800


def figure(c, x, y, h, fill, pose="stand", facing=1, lean=0.0, tilt=0.0,
           hair="hair", beard=False, hem_w=1.0, head_dx=0.0, stride=0.0,
           cloak=0.0, feet=False):
    """Draw a robed silhouetted person. (x, y) is the point between the feet."""
    p = POSES[pose]
    k = p.get("low", 1.0)                     # kneeling / stooping shortens the body
    hh = h * k
    hem = 0.128 * h * hem_w * p["hem"] + cloak * h

    a = math.radians(lean)
    ca, sa = math.cos(a), math.sin(a)
    hip_pt = (x, y - HIP * hh)

    def T(dx, dy):
        X0, Y0 = x + dx, y - dy
        vx, vy = X0 - hip_pt[0], Y0 - hip_pt[1]
        return (hip_pt[0] + vx * ca - vy * sa, hip_pt[1] + vx * sa + vy * ca)

    sw = 0.074 * hh
    robe = [
        (-sw, 0.790 * hh), (-0.090 * hh, 0.640 * hh), (-0.099 * hh, 0.500 * hh),
        (-0.124 * hh, 0.230 * hh), (-hem, 0.022 * hh),
        (-hem * 0.52, -0.006 * hh), (hem * 0.52, -0.006 * hh), (hem, 0.022 * hh),
        (0.124 * hh, 0.230 * hh), (0.099 * hh, 0.500 * hh), (0.090 * hh, 0.640 * hh),
        (sw, 0.790 * hh), (0.056 * hh, 0.808 * hh), (0.036 * hh, 0.822 * hh),
        (-0.036 * hh, 0.822 * hh), (-0.056 * hh, 0.808 * hh),
    ]
    c.poly([T(*q) for q in catmull(robe, True, 7)], fill=fill)

    # legs below the hem give the walk a beat
    if stride:
        for k_i in (0, 1):
            ph = stride + k_i * math.pi
            fx = x + math.sin(ph) * 0.055 * hh
            limb(c, T(0.032 * hh, 0.16 * hh), (fx, y - 0.004 * h),
                 0.028 * hh, 0.018 * hh, fill)
            c.ellipse(fx + 0.012 * hh, y - 0.004 * h, 0.028 * hh, 0.011 * h, fill=fill)

    # --- arms
    joints = {}
    for key, sgn in (("back", -1), ("front", 1)):
        a1, a2 = p[key]
        sx, sy = (x + sgn * sw * 0.62, y - 0.772 * hh)
        ex = sx + math.sin(math.radians(a1)) * 0.168 * hh * facing
        ey = sy + math.cos(math.radians(a1)) * 0.168 * hh
        wx = ex + math.sin(math.radians(a1 + a2)) * 0.156 * hh * facing
        wy = ey + math.cos(math.radians(a1 + a2)) * 0.156 * hh
        limb(c, (sx, sy), (ex, ey), 0.033 * hh, 0.027 * hh, fill)
        limb(c, (ex, ey), (wx, wy), 0.027 * hh, 0.021 * hh, fill)
        c.circle(wx, wy, 0.019 * hh, fill)
        joints[key] = (wx, wy)

    if feet:
        for fx_, s_ in ((-0.042, 1.0), (0.038, 0.92)):
            c.ellipse(x + fx_ * hh, y - 0.010 * hh * s_, 0.052 * hh * s_,
                      0.019 * hh * s_, fill=fill)

    # --- neck + head
    hr = 0.070 * hh
    nk = T(head_dx * hh, 0.850 * hh)
    limb(c, T(0, 0.780 * hh), nk, 0.030 * hh, 0.023 * hh, fill)
    hc = (nk[0] + facing * 0.004 * hh, nk[1] - hr * 0.80)
    head(c, hc[0], hc[1], hr, fill, tilt=tilt + lean * 0.55, facing=facing,
         style=hair, extra="beard" if beard else None)
    joints.update(head=hc, neck=nk, hip=hip_pt, hand_front=joints["front"],
                  hand_back=joints["back"])
    return joints


# --------------------------------------------------------------------------
# camel
# --------------------------------------------------------------------------

def camel(c, x, y, s, fill, phase=0.0, facing=1, load=False):
    """Dromedary in profile. (x, y) = front hooves on the ground, s = body length."""
    f = facing

    def P(px, py):
        return (x + px * s * f, y + py * s)

    # legs, in two joints, four-beat walk
    for lx, off in ((0.06, 0.0), (-0.02, 0.55), (-0.52, 2.1), (-0.60, 2.65)):
        ph = phase + off
        swing = math.sin(ph) * 0.05
        knee = P(lx + swing * 0.45, -0.40)
        foot = P(lx + swing, 0.0)
        limb(c, P(lx, -0.53), knee, 0.034 * s, 0.020 * s, fill)
        limb(c, knee, foot, 0.020 * s, 0.015 * s, fill)
        c.ellipse(foot[0] + 0.014 * s * f, foot[1], 0.030 * s, 0.009 * s, fill=fill)

    # body: deep chest, single hump, sloping back
    body = [(0.14, -0.68), (0.12, -0.80), (0.02, -0.84), (-0.08, -0.86),
            (-0.20, -0.97), (-0.30, -1.00), (-0.42, -0.94), (-0.54, -0.86),
            (-0.66, -0.73), (-0.70, -0.58), (-0.62, -0.50), (-0.44, -0.47),
            (-0.18, -0.46), (0.02, -0.49), (0.12, -0.58)]
    c.poly([P(*q) for q in catmull(body, True, 7)], fill=fill)

    # neck rising from the chest
    curve(c, catmull([P(0.12, -0.80), P(0.26, -0.96), P(0.34, -1.10),
                      P(0.40, -1.16)], False, 6), fill, 0.048 * s, 0.028 * s)
    # head + muzzle + ear
    hxp, hyp = P(0.46, -1.19)
    c.ellipse(hxp, hyp, 0.075 * s, 0.047 * s, fill=fill)
    c.poly([P(*q) for q in catmull([(0.48, -1.23), (0.60, -1.19), (0.59, -1.13),
                                    (0.46, -1.15)], True, 5)], fill=fill)
    c.poly([P(*q) for q in [(0.40, -1.21), (0.36, -1.28), (0.44, -1.24)]], fill=fill)
    # tail
    curve(c, [P(-0.69, -0.66), P(-0.75, -0.52), P(-0.74, -0.34)], fill,
          0.013 * s, 0.007 * s)

    if load:
        for dx in (-0.46, -0.22):
            c.ellipse(*P(dx, -0.84), 0.080 * s, 0.095 * s, fill=fill)
        curve(c, [P(0.10, -0.86), P(-0.14, -0.96), P(-0.40, -0.90)], fill,
              0.016 * s, 0.016 * s)


def kneel(c, x, y, h, fill, facing=1, lean=0.0, tilt=0.0, hair="wrap",
          beard=True, arms=((118, 26), (126, 32)), spread=1.0):
    """A servant on his knees. (x, y) = the knees on the ground."""
    a = math.radians(lean)
    ca, sa = math.cos(a), math.sin(a)
    hip = (x, y - 0.30 * h)

    def T(dx, dy):
        X0, Y0 = x + dx, y - dy
        vx, vy = X0 - hip[0], Y0 - hip[1]
        return (hip[0] + vx * ca - vy * sa, hip[1] + vx * sa + vy * ca)

    # robe pooled on the ground, knee pushed forward
    drape = [(-0.26 * h * spread, 0.030 * h), (-0.24 * h * spread, 0.16 * h),
             (-0.14 * h, 0.28 * h), (0.02 * h, 0.32 * h), (0.15 * h, 0.28 * h),
             (0.22 * h, 0.12 * h), (0.24 * h * spread, 0.020 * h),
             (0.16 * h, -0.004 * h), (-0.16 * h, -0.004 * h)]
    c.poly([T(*q) for q in catmull(drape, True, 7)], fill=fill)
    c.ellipse(*T(0.20 * h, 0.045 * h), 0.045 * h, 0.035 * h, fill=fill)

    # torso
    torso = [(-0.078 * h, 0.600 * h), (-0.086 * h, 0.470 * h), (-0.100 * h, 0.320 * h),
             (0.100 * h, 0.320 * h), (0.086 * h, 0.470 * h), (0.078 * h, 0.600 * h),
             (0.056 * h, 0.612 * h), (0.036 * h, 0.626 * h), (-0.036 * h, 0.626 * h),
             (-0.056 * h, 0.612 * h)]
    c.poly([T(*q) for q in catmull(torso, True, 7)], fill=fill)

    joints = {}
    for i, (a1, a2) in enumerate(arms):
        sgn = -1 if i == 0 else 1
        sx, sy = T(sgn * 0.060 * h, 0.585 * h)
        ex = sx + math.sin(math.radians(a1)) * 0.150 * h * facing
        ey = sy + math.cos(math.radians(a1)) * 0.150 * h
        wx = ex + math.sin(math.radians(a1 + a2)) * 0.140 * h * facing
        wy = ey + math.cos(math.radians(a1 + a2)) * 0.140 * h
        limb(c, (sx, sy), (ex, ey), 0.032 * h, 0.026 * h, fill)
        limb(c, (ex, ey), (wx, wy), 0.026 * h, 0.020 * h, fill)
        c.circle(wx, wy, 0.018 * h, fill)
        joints["front" if i else "back"] = (wx, wy)

    hr = 0.070 * h
    nk = T(0, 0.640 * h)
    limb(c, T(0, 0.590 * h), nk, 0.029 * h, 0.022 * h, fill)
    head(c, nk[0] + facing * 0.004 * h, nk[1] - hr * 0.80, hr, fill,
         tilt=tilt + lean * 0.55, facing=facing, style=hair,
         extra="beard" if beard else None)
    joints.update(neck=nk, head=(nk[0], nk[1] - hr * 1.4), hip=hip,
                  hand_front=joints["front"], hand_back=joints["back"])
    return joints


# --------------------------------------------------------------------------
# props
# --------------------------------------------------------------------------

def jar(c, x, y, s, fill, tilt=0.0):
    """Water jar — (x, y) is the base."""
    a = math.radians(tilt)
    ca, sa = math.cos(a), math.sin(a)

    def P(px, py):
        return (x + (px * ca - py * sa) * s, y + (px * sa + py * ca) * s)

    body = [(-0.30, -0.10), (-0.34, -0.34), (-0.26, -0.62), (-0.12, -0.74),
            (-0.13, -0.88), (-0.17, -0.94), (0.17, -0.94), (0.13, -0.88),
            (0.12, -0.74), (0.26, -0.62), (0.34, -0.34), (0.30, -0.10),
            (0.18, 0.02), (-0.18, 0.02)]
    c.poly([P(*q) for q in catmull(body, True, 6)], fill=fill)
    c.poly([P(*q) for q in catmull([(0.17, -0.90), (0.30, -0.86), (0.26, -0.74),
                                    (0.14, -0.80)], True, 5)], fill=fill)


def well(c, cx, cy, r, fill, stone, water):
    """Low stone well seen from slightly above."""
    c.ellipse(cx, cy, r, r * 0.30, fill=stone)
    c.ellipse(cx, cy - 6, r * 0.86, r * 0.22, fill=fill)
    c.ellipse(cx, cy - 4, r * 0.76, r * 0.18, fill=water)
    for i in range(11):                       # stones on the rim
        a = math.pi * (i / 10.0) + math.pi
        c.circle(cx + math.cos(a) * r, cy + math.sin(a) * r * 0.30, r * 0.055, fill=stone)


def palm(c, x, y, h, fill, lean=0.0, phase=0.0):
    """Date palm: curved trunk and drooping fronds."""
    top = (x + lean * h * 0.30, y - h)
    trunk = [(x, y), (x + lean * h * 0.06, y - h * 0.34),
             (x + lean * h * 0.16, y - h * 0.66), top]
    curve(c, catmull(trunk, False, 8), fill, h * 0.020, h * 0.011)
    for i in range(9):
        a = -math.pi * 0.92 + i * (math.pi * 1.02 / 8) + math.sin(phase) * 0.04
        L = h * (0.30 + 0.06 * math.cos(i * 1.7))
        end = (top[0] + math.cos(a) * L, top[1] + math.sin(a) * L * 0.62 + L * 0.30)
        mid = (top[0] + math.cos(a) * L * 0.55, top[1] + math.sin(a) * L * 0.30 - L * 0.10)
        curve(c, catmull([top, mid, end], False, 7), fill, h * 0.012, h * 0.001)


def tent(c, cx, y, w, h, fill):
    """Goat-hair tent: low ridge, sagging roof, dark doorway."""
    roof = [(-0.50, 0.0), (-0.34, -0.62), (-0.14, -0.80), (0.10, -0.78),
            (0.30, -0.52), (0.50, 0.0)]
    pts = [(cx + px * w, y + py * h) for px, py in roof]
    c.poly([(cx - 0.52 * w, y)] + catmull(pts, False, 7) + [(cx + 0.52 * w, y)],
           fill=fill)
    c.poly([(cx - 0.11 * w, y), (cx - 0.11 * w, y - 0.44 * h),
            (cx - 0.02 * w, y - 0.60 * h), (cx + 0.05 * w, y - 0.44 * h),
            (cx + 0.05 * w, y)], fill=(0, 0, 0, 210))


def dunes(c, y, amp, colour, phase=0.0, freq=1.0):
    """A soft sand ridge across the frame."""
    pts = [(0, y + amp * math.sin(phase))]
    for i in range(1, 13):
        px = i * e.W / 12
        pts.append((px, y + amp * math.sin(phase + i * 0.55 * freq)
                    + amp * 0.4 * math.sin(phase * 1.7 + i * 1.3)))
    pts += [(e.W, e.H), (0, e.H)]
    c.poly(pts, fill=colour)


def stars(c, seed=7, count=90, alpha=0.55, max_y=560):
    import random
    rnd = random.Random(seed)
    for _ in range(count):
        x, y = rnd.uniform(0, e.W), rnd.uniform(0, max_y)
        r = rnd.choice([0.9, 1.2, 1.6, 2.2])
        c.circle(x, y, r, hx("#FFFFFF", alpha * rnd.uniform(0.35, 1.0)))


def moon(c, x, y, r, colour):
    c.circle(x, y, r, hx(colour, 0.95))
    c.circle(x - r * 0.22, y - r * 0.18, r * 0.86, hx("#000000", 0.0))


def hand(c, x, y, s, angle=0.0, fill=None, curl=0.55):
    """An open hand. (x, y) = the wrist, fingers pointing along `angle`."""
    fill = fill or hx("#0B0806")
    a = math.radians(angle)
    ux, uy = math.cos(a), math.sin(a)
    vx, vy = -uy, ux

    def P(u, v):
        return (x + (ux * u + vx * v) * s, y + (uy * u + vy * v) * s)

    palm = [P(-0.05, -0.44), P(0.34, -0.46), P(0.50, -0.18),
            P(0.50, 0.18), P(0.34, 0.46), P(-0.05, 0.44)]
    c.poly([(p[0], p[1]) for p in catmull(palm, True, 6)], fill=fill)
    for i, off in enumerate((-0.30, -0.10, 0.10, 0.29)):
        base = P(0.42, off)
        mid = P(0.80 + (0.04 if i == 1 else 0), off * 1.03)
        tip = P(1.12 - curl * 0.22, off * 1.08 + curl * 0.06)
        limb(c, base, mid, s * 0.095, s * 0.085, fill)
        limb(c, mid, tip, s * 0.085, s * 0.062, fill)
    tb, tm, tt = P(0.02, 0.40), P(0.30, 0.66), P(0.52, 0.62)
    limb(c, tb, tm, s * 0.115, s * 0.098, fill)
    limb(c, tm, tt, s * 0.098, s * 0.076, fill)

# --------------------------------------------------------------------------
# props for the longer cut
# --------------------------------------------------------------------------

def staff(c, x, top, bottom, r, fill, lean=0.0):
    """A walking staff, used to distinguish the travelling men."""
    limb(c, (x, top), (x + lean * (bottom - top), bottom), r, r * 0.78, fill)


def sack(c, x, y, w, h, fill):
    """A bulging sack of grain or goods, sitting on the ground at (x, y)."""
    body = [(x - w * 0.5, y), (x - w * 0.60, y - h * 0.45),
            (x - w * 0.30, y - h * 0.86), (x, y - h * 0.95),
            (x + w * 0.30, y - h * 0.86), (x + w * 0.60, y - h * 0.45),
            (x + w * 0.5, y)]
    c.poly([(q[0], q[1]) for q in catmull(body, True, 6)], fill=fill)
    c.poly([(x - w * 0.16, y - h * 0.90), (x, y - h * 1.10),
            (x + w * 0.16, y - h * 0.90)], fill=fill)


def bale(c, x, y, w, h, fill):
    """A rolled bundle of cloth or a hide, strapped to a saddle."""
    c.rect(x - w / 2, y - h, w, h, fill, radius=h * 0.45)
    c.rect(x - w * 0.06, y - h, w * 0.12, h, fill)


def bracelet(c, x, y, r, t=0.0, fill=None, glint=None):
    """A gold arm-ring, drawn as a thick open torus with a highlight."""
    fill = fill or hx("#C9A227")
    c.circle(x, y, r, None, fill, r * 0.42)
    if glint:
        a = 0.6 + 0.4 * math.sin(t * 3.1)
        c.circle(x - r * 0.42, y - r * 0.42, r * 0.20, hx(glint, 0.55 * a))


def necklace(c, x, y, r, fill=None):
    """A string of beads, hanging."""
    fill = fill or hx("#C9A227")
    for i in range(9):
        a = math.pi * (0.08 + 0.84 * i / 8)
        c.circle(x + math.cos(a) * r, y + math.sin(a) * r * 0.85, r * 0.075, fill)


def earring(c, x, y, r, fill=None):
    fill = fill or hx("#C9A227")
    c.circle(x, y, r, None, fill, r * 0.5)
    c.rect(x - r * 0.2, y, r * 0.4, r * 1.3, fill)


def city(c, x, y, w, h, fill, towers=True):
    """A mudbrick town on the horizon: wall, gate, stepped towers."""
    c.rect(x - w / 2, y - h * 0.55, w, h * 0.55, fill)
    if towers:
        for sx in (-0.42, -0.12, 0.18, 0.44):
            c.rect(x + sx * w - w * 0.055, y - h * (0.72 + 0.1 * abs(sx)),
                   w * 0.11, h * 0.42, fill)
        c.rect(x + w * 0.02, y - h * 0.78, w * 0.05, h * 0.78, fill)
    # crenellations
    n = 26
    for i in range(n):
        c.rect(x - w / 2 + i * w / n, y - h * 0.60, w / n * 0.55, h * 0.07, fill)


def gate(c, x, y, w, h, fill):
    """An arched city gate, dark inside."""
    c.rect(x - w / 2, y - h, w, h, fill)
    c.ellipse(x, y - h, w / 2, w / 2.6, fill=fill)


def bird(c, x, y, s, t, phase=0.0, fill=None):
    """A distant bird: two wings, flapping."""
    fill = fill or hx("#2A2030", 0.85)
    f = math.sin(t * 5.5 + phase)
    c.line((x - s, y - f * s * 0.45), (x, y), fill, max(1.0, s * 0.16))
    c.line((x, y), (x + s, y - f * s * 0.45), fill, max(1.0, s * 0.16))


def barley(c, x, y, h, fill, n=7, sway=0.0):
    """A clump of standing grain for the field."""
    for i in range(n):
        bx = x + (i - n / 2) * h * 0.09
        lean = sway * math.sin(i * 1.7) * h * 0.12
        c.line((bx, y), (bx + lean, y - h * (0.62 + 0.09 * (i % 3))), fill, max(1.5, h * 0.022))
        c.ellipse(bx + lean, y - h * (0.66 + 0.09 * (i % 3)), h * 0.028, h * 0.055, fill)


def trough(c, x, y, w, h, fill, water=None):
    """A stone water trough seen side-on."""
    c.rect(x - w / 2, y - h, w, h, fill, radius=h * 0.2)
    if water:
        c.rect(x - w / 2 + h * 0.12, y - h * 0.82, w - h * 0.24, h * 0.3, water)


def lamp(c, x, y, s, fill, flame=None):
    """A small clay oil lamp on a stand."""
    limb(c, (x, y), (x, y - s * 2.4), s * 0.02, s * 0.03, fill)
    c.ellipse(x, y - s * 2.4, s * 0.22, s * 0.14, fill=fill)
    if flame:
        c.poly([(x - s * 0.05, y - s * 2.5), (x, y - s * 2.75),
                (x + s * 0.05, y - s * 2.5)], fill=flame)


def man(c, x, y, h, fill, pose="walk", facing=1, stride=0.0, staff_side=1,
        beard=True, tilt=0.0):
    """One of the servant's companions: headwrap, robe, staff."""
    j = figure(c, x, y, h, fill, pose=pose, facing=facing, stride=stride,
               hair="wrap", beard=beard, hem_w=0.92, tilt=tilt, feet=True)
    sx = x + staff_side * 0.13 * h * facing
    staff(c, sx, y - 0.86 * h, y + 0.01 * h, 0.009 * h, fill, lean=-0.03 * facing)
    return j


def seated(c, x, y, h, fill, facing=1, tilt=0.0, beard=True, hair="wrap"):
    """An elder sitting cross-legged on the ground. (x, y) = the ground."""
    hips = [(x - 0.150 * h, y), (x - 0.160 * h, y - 0.080 * h),
            (x - 0.118 * h, y - 0.225 * h), (x + 0.118 * h, y - 0.225 * h),
            (x + 0.160 * h, y - 0.080 * h), (x + 0.150 * h, y)]
    c.poly([(p[0], p[1]) for p in catmull(hips, True, 6)], fill=fill)
    # knees
    c.ellipse(x + facing * 0.140 * h, y - 0.175 * h, 0.075 * h, 0.058 * h, fill=fill)
    c.ellipse(x - facing * 0.128 * h, y - 0.175 * h, 0.070 * h, 0.055 * h, fill=fill)
    torso = [(x - 0.082 * h, y - 0.215 * h), (x - 0.070 * h, y - 0.40 * h),
             (x - 0.108 * h, y - 0.552 * h), (x - 0.030 * h, y - 0.596 * h),
             (x + 0.100 * h, y - 0.566 * h), (x + 0.074 * h, y - 0.40 * h),
             (x + 0.082 * h, y - 0.215 * h)]
    c.poly([(p[0], p[1]) for p in catmull(torso, True, 6)], fill=fill)
    for sgn in (-1, 1):
        sh = (x + sgn * 0.082 * h, y - 0.540 * h)
        el = (x + sgn * 0.150 * h, y - 0.375 * h)
        kn = (x + sgn * 0.168 * h, y - 0.215 * h)
        limb(c, sh, el, 0.030 * h, 0.026 * h, fill)
        limb(c, el, kn, 0.026 * h, 0.022 * h, fill)
        c.circle(kn[0], kn[1] - 0.008 * h, 0.021 * h, fill)
    limb(c, (x + facing * 0.01 * h, y - 0.575 * h),
         (x + facing * 0.02 * h, y - 0.640 * h), 0.033 * h, 0.026 * h, fill)
    hr = 0.068 * h
    head(c, x + facing * 0.02 * h, y - 0.640 * h - hr * 0.80, hr, fill,
         tilt=tilt, facing=facing, style=hair, extra="beard" if beard else None)


def hand(c, x, y, s, angle=0.0, fill=None, curl=0.55):
    """An open hand. (x, y) = the wrist, fingers pointing along `angle`."""
    fill = fill or hx("#0B0806")
    a = math.radians(angle)
    ux, uy = math.cos(a), math.sin(a)
    vx, vy = -uy, ux

    def P(u, v):
        return (x + (ux * u + vx * v) * s, y + (uy * u + vy * v) * s)

    palm = [P(-0.05, -0.44), P(0.34, -0.46), P(0.50, -0.18),
            P(0.50, 0.18), P(0.34, 0.46), P(-0.05, 0.44)]
    c.poly([(p[0], p[1]) for p in catmull(palm, True, 6)], fill=fill)
    for i, off in enumerate((-0.30, -0.10, 0.10, 0.29)):
        base = P(0.42, off)
        mid = P(0.80 + (0.04 if i == 1 else 0), off * 1.03)
        tip = P(1.12 - curl * 0.22, off * 1.08 + curl * 0.06)
        limb(c, base, mid, s * 0.095, s * 0.085, fill)
        limb(c, mid, tip, s * 0.085, s * 0.062, fill)
    tb, tm, tt = P(0.02, 0.40), P(0.30, 0.66), P(0.52, 0.62)
    limb(c, tb, tm, s * 0.115, s * 0.098, fill)
    limb(c, tm, tt, s * 0.098, s * 0.076, fill)

# --------------------------------------------------------------------------
# props for the longer cut
# --------------------------------------------------------------------------

def staff(c, x, top, bottom, r, fill, lean=0.0):
    """A walking staff, used to distinguish the travelling men."""
    limb(c, (x, top), (x + lean * (bottom - top), bottom), r, r * 0.78, fill)


def sack(c, x, y, w, h, fill):
    """A bulging sack of grain or goods, sitting on the ground at (x, y)."""
    body = [(x - w * 0.5, y), (x - w * 0.60, y - h * 0.45),
            (x - w * 0.30, y - h * 0.86), (x, y - h * 0.95),
            (x + w * 0.30, y - h * 0.86), (x + w * 0.60, y - h * 0.45),
            (x + w * 0.5, y)]
    c.poly([(q[0], q[1]) for q in catmull(body, True, 6)], fill=fill)
    c.poly([(x - w * 0.16, y - h * 0.90), (x, y - h * 1.10),
            (x + w * 0.16, y - h * 0.90)], fill=fill)


def bale(c, x, y, w, h, fill):
    """A rolled bundle of cloth or a hide, strapped to a saddle."""
    c.rect(x - w / 2, y - h, w, h, fill, radius=h * 0.45)
    c.rect(x - w * 0.06, y - h, w * 0.12, h, fill)


def bracelet(c, x, y, r, t=0.0, fill=None, glint=None):
    """A gold arm-ring, drawn as a thick open torus with a highlight."""
    fill = fill or hx("#C9A227")
    c.circle(x, y, r, None, fill, r * 0.42)
    if glint:
        a = 0.6 + 0.4 * math.sin(t * 3.1)
        c.circle(x - r * 0.42, y - r * 0.42, r * 0.20, hx(glint, 0.55 * a))


def necklace(c, x, y, r, fill=None):
    """A string of beads, hanging."""
    fill = fill or hx("#C9A227")
    for i in range(9):
        a = math.pi * (0.08 + 0.84 * i / 8)
        c.circle(x + math.cos(a) * r, y + math.sin(a) * r * 0.85, r * 0.075, fill)


def earring(c, x, y, r, fill=None):
    fill = fill or hx("#C9A227")
    c.circle(x, y, r, None, fill, r * 0.5)
    c.rect(x - r * 0.2, y, r * 0.4, r * 1.3, fill)


def city(c, x, y, w, h, fill, towers=True):
    """A mudbrick town on the horizon: wall, gate, stepped towers."""
    c.rect(x - w / 2, y - h * 0.55, w, h * 0.55, fill)
    if towers:
        for sx in (-0.42, -0.12, 0.18, 0.44):
            c.rect(x + sx * w - w * 0.055, y - h * (0.72 + 0.1 * abs(sx)),
                   w * 0.11, h * 0.42, fill)
        c.rect(x + w * 0.02, y - h * 0.78, w * 0.05, h * 0.78, fill)
    # crenellations
    n = 26
    for i in range(n):
        c.rect(x - w / 2 + i * w / n, y - h * 0.60, w / n * 0.55, h * 0.07, fill)


def gate(c, x, y, w, h, fill):
    """An arched city gate, dark inside."""
    c.rect(x - w / 2, y - h, w, h, fill)
    c.ellipse(x, y - h, w / 2, w / 2.6, fill=fill)


def bird(c, x, y, s, t, phase=0.0, fill=None):
    """A distant bird: two wings, flapping."""
    fill = fill or hx("#2A2030", 0.85)
    f = math.sin(t * 5.5 + phase)
    c.line((x - s, y - f * s * 0.45), (x, y), fill, max(1.0, s * 0.16))
    c.line((x, y), (x + s, y - f * s * 0.45), fill, max(1.0, s * 0.16))


def barley(c, x, y, h, fill, n=7, sway=0.0):
    """A clump of standing grain for the field."""
    for i in range(n):
        bx = x + (i - n / 2) * h * 0.09
        lean = sway * math.sin(i * 1.7) * h * 0.12
        c.line((bx, y), (bx + lean, y - h * (0.62 + 0.09 * (i % 3))), fill, max(1.5, h * 0.022))
        c.ellipse(bx + lean, y - h * (0.66 + 0.09 * (i % 3)), h * 0.028, h * 0.055, fill)


def trough(c, x, y, w, h, fill, water=None):
    """A stone water trough seen side-on."""
    c.rect(x - w / 2, y - h, w, h, fill, radius=h * 0.2)
    if water:
        c.rect(x - w / 2 + h * 0.12, y - h * 0.82, w - h * 0.24, h * 0.3, water)


def lamp(c, x, y, s, fill, flame=None):
    """A small clay oil lamp on a stand."""
    limb(c, (x, y), (x, y - s * 2.4), s * 0.02, s * 0.03, fill)
    c.ellipse(x, y - s * 2.4, s * 0.22, s * 0.14, fill=fill)
    if flame:
        c.poly([(x - s * 0.05, y - s * 2.5), (x, y - s * 2.75),
                (x + s * 0.05, y - s * 2.5)], fill=flame)


def man(c, x, y, h, fill, pose="walk", facing=1, stride=0.0, staff_side=1,
        beard=True, tilt=0.0):
    """One of the servant's companions: headwrap, robe, staff."""
    j = figure(c, x, y, h, fill, pose=pose, facing=facing, stride=stride,
               hair="wrap", beard=beard, hem_w=0.92, tilt=tilt, feet=True)
    sx = x + staff_side * 0.13 * h * facing
    staff(c, sx, y - 0.86 * h, y + 0.01 * h, 0.009 * h, fill, lean=-0.03 * facing)
    return j


def seated(c, x, y, h, fill, facing=1, tilt=0.0, beard=True, hair="wrap"):
    """An elder sitting cross-legged on the ground. (x, y) = the ground."""
    body = [(x - 0.215 * h, y), (x - 0.225 * h, y - 0.115 * h),
            (x - 0.135 * h, y - 0.285 * h), (x + 0.135 * h, y - 0.285 * h),
            (x + 0.225 * h, y - 0.115 * h), (x + 0.215 * h, y)]
    c.poly([(p[0], p[1]) for p in catmull(body, True, 6)], fill=fill)
    torso = [(x - 0.098 * h, y - 0.235 * h), (x - 0.086 * h, y - 0.44 * h),
             (x - 0.074 * h, y - 0.60 * h), (x + 0.074 * h, y - 0.60 * h),
             (x + 0.086 * h, y - 0.44 * h), (x + 0.098 * h, y - 0.235 * h)]
    c.poly([(p[0], p[1]) for p in catmull(torso, True, 6)], fill=fill)
    for sgn in (-1, 1):
        limb(c, (x + sgn * 0.075 * h, y - 0.575 * h),
             (x + sgn * 0.155 * h * facing, y - 0.245 * h),
             0.030 * h, 0.024 * h, fill)
        c.circle(x + sgn * 0.155 * h * facing, y - 0.238 * h, 0.020 * h, fill)
    limb(c, (x, y - 0.585 * h), (x + facing * 0.006 * h, y - 0.645 * h),
         0.030 * h, 0.024 * h, fill)
    hr = 0.070 * h
    head(c, x + facing * 0.006 * h, y - 0.645 * h - hr * 0.78, hr, fill,
         tilt=tilt, facing=facing, style=hair, extra="beard" if beard else None)
