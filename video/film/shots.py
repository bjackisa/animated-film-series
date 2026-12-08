"""Rebecca the Bride — the shot list.

Seven acts, seventy-five shots, roughly twenty minutes at 24 fps. Every shot is
a pure function of its local time, so the film is reproducible frame for frame
and any frame can be rendered alone.

Sound is declared per shot as a set of continuous beds plus timed one-shots;
`sound.py` reads this file and builds the mix, so picture and audio cannot drift
apart.
"""

from __future__ import annotations

import math
import os

import design as d
import engine as e
import theme as th
import world as w
from engine import clamp, hx, prog, smooth, out_cubic

W, H = e.W, e.H
FPS = 24

FONT_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "fonts")
INK = "#070505"
lamp = d.lamp


def serif(size, ss=1, weight="300"):
    return e.load_font(os.path.join(FONT_DIR, f"Cormorant-{weight}.ttf"), size * ss)


def grot(size, ss=1):
    return e.load_font(os.path.join(FONT_DIR, "SpaceGrotesk-500.ttf"), size * ss)


# --------------------------------------------------------------------------
# camera
# --------------------------------------------------------------------------

def cam(z0=1.0, z1=None, p0=(0, 0), p1=None, ox=W / 2, oy=H / 2, ease=smooth):
    z1 = z0 if z1 is None else z1
    p1 = p0 if p1 is None else p1

    def f(t, dur):
        u = ease(clamp(t / dur))
        return e.Camera(ox, oy, z0 + (z1 - z0) * u,
                        p0[0] + (p1[0] - p0[0]) * u,
                        p0[1] + (p1[1] - p0[1]) * u)
    return f


def sway(amp=5.0, speed=0.22, z=1.0, phase=0.0):
    """A breath of handheld drift, so nothing is ever perfectly locked off."""
    def f(t, dur):
        return e.Camera(W / 2, H / 2, z + 0.004 * math.sin(t * 0.11 + phase),
                        amp * math.sin(t * speed + phase),
                        amp * 0.6 * math.sin(t * speed * 0.73 + phase * 2))
    return f


class Shot(e.Scene):
    def __init__(self, start, dur, act, fn, camera=None, fade_in=0.5, fade_out=0.5,
                 snd=None, ev=None):
        self.start, self.dur, self.act, self.fn = start, dur, act, fn
        self.cam_fn = camera
        self.fade_in, self.fade_out = fade_in, fade_out
        self.snd = snd or {}
        self.ev = ev or []

    def background(self, ss):
        return w.sky(self.act, ss)

    def layer(self, t, ss):
        tl = t - self.start
        base = self.background(ss).copy()
        camera = self.cam_fn(tl, self.dur) if self.cam_fn else e.Camera()
        self.fn(e.Canvas(base, ss, camera), tl)
        if ss != 1:
            base = base.resize((W, H), e.LANCZOS)
        return base


# --------------------------------------------------------------------------
# shared staging helpers
# --------------------------------------------------------------------------

def room(c, act, light=(940, 650), r=780, floor=1014, hang=True, strength=0.95,
         hang_side=1):
    """A tent or house interior: dark shell, a floor, one source of light."""
    p = d.pal(act)
    c.rect(-40, -40, W + 80, H + 80, hx(p["mid"]))
    c.rect(-40, floor, W + 80, H + 60 - floor, hx(p["near"]))
    w.glow(c, light[0], light[1], r, p["light"], strength)
    w.haze(c, floor - 260, floor + 40, p["near"], 0.0, 0.7)
    if hang:
        if hang_side > 0:
            c.poly([(-50, -50), (900, -50), (820, 250), (640, 430), (330, 500),
                    (-50, 430)], hx(p["ink"]))
        else:
            c.poly([(W + 50, -50), (W - 900, -50), (W - 820, 250), (W - 640, 430),
                    (W - 330, 500), (W + 50, 430)], hx(p["ink"]))


def desert(c, act, y=792, dx=0.0, amp=26, seed=1.0, h2=None, h3=None):
    p = d.pal(act)
    h2 = y + 88 if h2 is None else h2
    h3 = y + 168 if h3 is None else h3
    w.haze(c, y - 240, y + 70, p["far"], 0.45, 0.0)
    w.ridge(c, y, amp, hx(p["far"]), dx * 0.3, seed=seed, freq=0.8)
    w.ridge(c, h2, amp * 0.85, hx(p["mid"]), dx * 0.6, seed=seed + 1.7, freq=1.1)
    w.ridge(c, h3, amp * 0.7, hx(p["near"]), dx, seed=seed + 3.1, freq=1.4)


def verse(c, ref, text, a=1.0, y=520, size=44, colour="#F2EBDD", rule=True):
    """A scripture line, set in Cormorant, centred, with a hairline above."""
    if a <= 0.01:
        return
    f_ref = grot(17, 1)
    f_txt = serif(size, 1, "300")
    lines = c.wrap(text, f_txt, 1160)
    lh = size * 1.36
    top = y - (len(lines) - 1) * lh / 2
    if rule:
        c.rect(W / 2 - 44, top - 54, 88, 2, hx(colour, 0.35 * a))
    rw = c.tw(ref, f_ref, 5.0)
    c.text((W - rw) / 2, top - 96, ref, f_ref, hx(colour, 0.55 * a), tracking=5.0)
    for i, line in enumerate(lines):
        tw = c.tw(line, f_txt, 0.8)
        c.text((W - tw) / 2, top + i * lh, line, f_txt, hx(colour, a), tracking=0.8)


def chapter(c, num, name, a=1.0, y=470, colour="#F2EBDD"):
    if a <= 0.01:
        return
    f_n = grot(64, 1)
    f_t = grot(30, 1)
    nw = c.tw(num, f_n, 10)
    c.text((W - nw) / 2, y - 60, num, f_n, hx(colour, 0.85 * a), tracking=10)
    c.rect(W / 2 - 60, y + 44, 120, 2, hx(colour, 0.4 * a))
    tw = c.tw(name, f_t, 9)
    c.text((W - tw) / 2, y + 74, name, f_t, hx(colour, 0.9 * a), tracking=9)


def cloth(c, x, y, h, fill, t, phase=0.0):
    """A hanging strip of tent cloth, breathing in the wind."""
    for i in range(5):
        s = math.sin(t * 0.9 + phase + i * 0.7) * 9
        c.poly([(x + i * 26, y), (x + i * 26 + 22, y),
                (x + i * 26 + 22 + s, y + h), (x + i * 26 + s, y + h)], fill=fill)


def crowd(c, xs, y, ink, t, jars=True, seed=0.0):
    """Women at the well: staggered heights, a little bobbing, jars on shoulders."""
    for i, x in enumerate(xs):
        h = 430 + (i * 37) % 70
        bob = math.sin(t * 1.1 + i * 1.7) * 1.4
        facing = -1 if x > W * 0.55 else 1
        d.figure(c, x, y + bob, h, ink, pose="carry" if jars else "stand",
                 facing=facing, hair="hair")
        if jars:
            d.jar(c, x + facing * 0.10 * h, y + bob - 0.80 * h, 0.085 * h, ink,
                  tilt=facing * -28)


def head_close(c, x, y, r, fill, facing=-1, tilt=0.0, style="wrap", beard=False,
               rim=None, rim_dx=12, rim_dy=-8, neck=(0, 1.4), shoulders=None):
    """A big profile head, optionally rimmed by the light behind it."""
    if rim:
        d.head(c, x + rim_dx, y + rim_dy, r, rim, tilt=tilt, facing=facing,
               style=style, extra="beard" if beard else None)
    if neck:
        d.limb(c, (x + facing * -0.10 * r, y + neck[1] * r * 0.6),
               (x + facing * -0.02 * r, y + r * 3.4), r * 0.42, r * 0.58, fill)
    if shoulders:
        c.ellipse(x + facing * -0.5 * r, y + r * 3.5, shoulders[0], shoulders[1],
                  fill=fill)
    d.head(c, x, y, r, fill, tilt=tilt, facing=facing, style=style,
           extra="beard" if beard else None)


def doorway(c, x, base, w, h, colour, spill=1.0, floor=1006):
    """An arched opening cut into a dark wall, with light spilling on the floor."""
    c.poly([(x - w / 2, base), (x - w / 2, base - h + w * 0.5),
            (x, base - h), (x + w / 2, base - h + w * 0.5), (x + w / 2, base)],
           fill=hx(colour))
    c.ellipse(x, base - h + w * 0.5, w / 2, w * 0.5, fill=hx(colour))
    if spill:
        c.poly([(x - w / 2, base), (x + w / 2, base),
                (x + w * 0.95, floor + 80), (x - w * 0.95, floor + 80)],
               fill=hx(colour, 0.22 * spill))


# --------------------------------------------------------------------------
# ACT I — the house of the dead
# --------------------------------------------------------------------------

def s01(c, t):
    """Night. A title, and the noise of a world that does not care."""
    w.stars(c, seed=3, count=190, alpha=0.45 + 0.08 * math.sin(t * 0.8), max_y=820)
    c.circle(1490, 250, 22, hx("#F4E6CC", 0.8))
    w.glow(c, 1490, 250, 140, "#F4E6CC", 0.3)
    w.ridge(c, 824, 20, hx("#120C12"), 0, seed=0.6, freq=0.7)
    w.ridge(c, 916, 26, hx("#060409"), 0, seed=2.4, freq=1.2)
    a = prog(t, 1.6, 2.8, smooth) * (1 - prog(t, 10.4, 2.6, smooth))
    w.title(c, "REBECCA", 430, a, size=78, tracking=30, colour="#F2EBDD")
    w.title(c, "THE BRIDE", 516, a, size=78, tracking=30, colour="#F2EBDD")
    f = serif(26, 1, "300")
    line = "from the twenty-fourth chapter of Genesis"
    tw = c.tw(line, f, 2.0)
    c.text((W - tw) / 2, 616, line, f, hx("#F2EBDD", 0.55 * a), tracking=2.0)


def s02(c, t):
    """Dawn over the hills of Hebron. Nothing moves but the light."""
    c.rect(-40, -40, W + 80, H + 80, hx("#05040A"))
    w.haze(c, 300, 900, "#3A2C36", 0.55, 0.0)
    w.glow(c, 1380, 820, 900, "#E8A882", 0.55)
    w.ridge(c, 742, 30, hx("#2A2030"), -t * 2, seed=5.1, freq=0.5)
    w.ridge(c, 838, 26, hx("#181220"), -t * 4, seed=1.9, freq=0.8)
    w.ridge(c, 948, 30, hx("#08060C"), -t * 7, seed=3.3, freq=1.2)
    a = prog(t, 1.0, 2.2, smooth) * (1 - prog(t, 6.6, 1.8, smooth))
    chapter(c, "I", "THE HOUSE OF THE DEAD", a, y=430)


def s03(c, t):
    """The cave of Machpelah. Three men, and a grave that has just been closed."""
    p = d.pal("dawn")
    c.rect(-40, -40, W + 80, H + 80, hx("#0A0810"))
    w.glow(c, 1300, 620, 980, "#E8B48A", 0.55)
    w.haze(c, 520, 1000, "#3A3040", 0.5, 0.0)
    w.ridge(c, 700, 20, hx(p["far"]), -t * 2, seed=2.2, freq=0.6)
    hill = [(-60, 1100), (-60, 742), (240, 690), (520, 650), (760, 636),
            (980, 664), (1200, 700), (1500, 742), (1960, 780), (1960, 1100)]
    c.poly([(q[0], q[1]) for q in d.catmull(hill, False, 6)], fill=hx("#171019"))
    # the mouth of the cave, and the light coming out of nothing
    c.poly([(686, 962), (694, 792), (742, 736), (800, 748), (830, 812),
            (836, 962)], fill=hx("#050308"))
    w.glow(c, 764, 860, 170, "#E8B48A", 0.16)
    w.ridge(c, 962, 18, hx("#0A070E"), -t * 5, seed=4.4, freq=1.3)
    for x, h, pose, tilt, flip in ((430, 545, "stand", 10, 1),
                                   (556, 560, "bow", -20, 1),
                                   (1032, 566, "weep", -6, -1)):
        d.figure(c, x + 5, 966, h, hx("#C08A6A", 0.30), pose=pose, facing=flip,
                 tilt=tilt, hair="wrap", beard=True)
        d.figure(c, x, 966, h, hx("#050308"), pose=pose, facing=flip, tilt=tilt,
                 hair="wrap", beard=True)
    w.dust(c, t, 70, "#E8B48A", 0.08, 200, 1800, 400, 1000, 10)


def s04(c, t):
    """Her tent, empty. The flap moves. One jar, left where she put it."""
    c.rect(-40, -40, W + 80, H + 80, hx("#120C08"))
    doorway(c, 1300, 1080, 420, 940, "#F2D9AE", spill=1.0)
    w.glow(c, 1300, 640, 820, "#FFE7C0", 0.8)
    c.rect(-40, 1006, W + 80, 100, hx("#0C0806"))
    cloth(c, 640, 96, 620, hx("#0D0906"), t, 0.4)
    cloth(c, 720, 96, 560, hx("#090604"), t, 1.3)
    cloth(c, 800, 96, 640, hx("#0C0806"), t, 2.1)
    c.ellipse(700, 1004, 320, 62, hx("#090605"))
    d.jar(c, 1010, 1000, 104, hx("#080504"), tilt=-6)
    d.sack(c, 420, 1002, 150, 120, hx("#090605"))
    w.dust(c, t, 80, "#FFE2B8", 0.10, 160, 1400, 240, 1000, 9)


def s05(c, t):
    """Isaac, in the field, at the hour when grief gets loud."""
    w.glow(c, 420, 700, 900, "#E8B48A", 0.55)
    desert(c, "dawn", y=800, dx=t * 3, amp=20, seed=6.2, h2=868, h3=980)
    edge = [(i * 80 - 40, 1012 + 26 * math.sin(i * 0.7 + t * 0.6))
            for i in range(28)]
    c.poly(edge + [(W + 40, H + 40), (-40, H + 40)], fill=hx("#0B0810"))
    d.figure(c, 1210, 972, 470, hx("#E8B48A", 0.28), pose="weep", facing=-1,
             tilt=-14, hair="wrap", beard=True)
    d.figure(c, 1206, 970, 470, hx("#0A070E"), pose="weep", facing=-1,
             tilt=-14, hair="wrap", beard=True)
    w.dust(c, t, 60, "#E8C0A0", 0.07, 200, 1800, 420, 980, 7)


def s06(c, t):
    """Close: his hands, and the dust going through them."""
    c.rect(-40, -40, W + 80, H + 80, hx("#2A2030"))
    w.glow(c, 1380, 380, 900, "#E8B48A", 0.85)
    d.limb(c, (420, 1200), (742, 700), 150, 104, hx("#050408"))
    d.limb(c, (980, 1200), (900, 716), 140, 100, hx("#050408"))
    d.hand(c, 748, 690, 210, angle=-44, fill=hx("#050408"), curl=0.40)
    d.hand(c, 946, 724, 196, angle=-24, fill=hx("#050408"), curl=0.62)
    for i in range(50):
        px = 820 + (i * 97) % 360
        py = 620 + ((i * 53) % 380) + (t * 70 + i * 37) % 320
        c.circle(px, py, 1.5 + (i % 3) * 0.9, hx("#F2DCC0", 0.20))
    w.dust(c, t, 40, "#F2DCC0", 0.10, 500, 1500, 500, 1050, 6)


def s07(c, t):
    """Abraham, sitting where she used to sit."""
    room(c, "oath", light=(1180, 720), r=820, floor=1010, strength=0.85)
    lamp(c, 1210, 1010, 74, hx("#060404"), flame=hx("#FFD08A"))
    w.glow(c, 1210, 760, 220, "#FFC880", 0.8)
    d.figure(c, 860, 1010, 900, hx("#050403"), pose="stand", facing=1, lean=-5,
             tilt=12, hair="wrap", beard=True)
    d.staff(c, 930, 240, 1014, 9, hx("#050403"), lean=0.02)
    c.ellipse(860, 1002, 230, 40, hx("#070505"))
    w.dust(c, t, 40, "#FFC880", 0.10, 500, 1500, 380, 1000, 7)


def s08(c, t):
    """He calls the oldest servant of his house."""
    room(c, "oath", light=(1080, 700), r=860, floor=1012, strength=0.9)
    lamp(c, 1100, 1010, 70, hx("#060404"), flame=hx("#FFD08A"))
    w.glow(c, 1100, 744, 230, "#FFC880", 0.85)
    d.figure(c, 520, 1012, 920, hx("#050403"), pose="stand", facing=1, lean=-4,
             tilt=10, hair="wrap", beard=True)
    d.staff(c, 596, 250, 1016, 9, hx("#050403"), lean=0.02)
    j = d.figure(c, 1330, 1014, 720, hx("#080605"), pose="bow", facing=-1,
                 tilt=-14, hair="wrap", beard=True)
    w.dust(c, t, 34, "#FFC880", 0.09, 500, 1600, 380, 1000, 6)
    return j


def s09(c, t):
    """Close on the old man. He has decided already."""
    c.rect(-40, -40, W + 80, H + 80, hx("#0A0705"))
    w.glow(c, 1420, 620, 820, "#E8A257", 0.8)
    head_close(c, 900, 470, 250, hx("#050403"), facing=1, tilt=8, beard=True,
               rim=hx("#C9762F", 0.32), rim_dx=-10, rim_dy=-6,
               shoulders=(300, 190))
    w.dust(c, t, 26, "#FFC880", 0.08, 500, 1500, 300, 900, 5)


def s10(c, t):
    """Put your hand under my thigh. A vow made with a body."""
    room(c, "oath", light=(700, 560), r=760, floor=1080, strength=0.8, hang=False)
    d.figure(c, 560, 1240, 1080, hx("#050403"), pose="bless", facing=1,
             hair="wrap", beard=True, lean=-2, tilt=12)
    j = d.kneel(c, 960, 1240, 830, hx("#050403"), facing=-1, tilt=22,
                arms=((104, 18), (112, 24)))
    p = prog(t, 0.6, 1.8, out_cubic)
    hand_x, hand_y = 646, 706
    sx, sy = j["hand_front"]
    sx = sx + (1 - p) * 130
    d.limb(c, (sx, sy), (hand_x + 48, hand_y + 32), 34, 24, hx("#050403"))
    d.hand(c, hand_x, hand_y, 54, angle=-96, fill=hx("#050403"), curl=0.55)
    w.glow(c, hand_x, hand_y, 160, "#E8A257", 0.3)
    w.dust(c, t, 22, "#F0D8A8", 0.09, 300, 1100, 400, 1050, 6)


def s11(c, t):
    """Do not take my son back there."""
    room(c, "oath", light=(1200, 660), r=800, floor=1012, strength=0.85)
    d.figure(c, 760, 1012, 900, hx("#050403"), pose="point", facing=1, tilt=6,
             hair="wrap", beard=True)
    d.figure(c, 1390, 1014, 760, hx("#080605"), pose="stand", facing=-1, tilt=-8,
             hair="wrap", beard=True)
    w.dust(c, t, 30, "#FFC880", 0.08, 500, 1600, 380, 1000, 6)


def s12(c, t):
    """Suppose the woman will not follow me."""
    room(c, "oath", light=(1450, 640), r=760, floor=1050, strength=0.8, hang=False)
    d.figure(c, 700, 1060, 860, hx("#050403"), pose="open", facing=1, tilt=-6,
             hair="wrap", beard=True)
    d.figure(c, 1420, 1060, 700, hx("#080605"), pose="stand", facing=-1, tilt=-10,
             hair="wrap", beard=True)
    w.dust(c, t, 24, "#FFC880", 0.07, 500, 1500, 380, 1000, 5)


def s13(c, t):
    """The LORD will send his angel before you. He says it like a man
    who has been told it before and it cost him everything."""
    c.rect(-40, -40, W + 80, H + 80, hx("#0B0705"))
    doorway(c, 1420, 1080, 520, 1000, "#E8A257", spill=0.7)
    w.glow(c, 1420, 620, 940, "#FFD08A", 0.9)
    d.figure(c, 800, 1024, 940, hx("#050403"), pose="raise", facing=1, tilt=-8,
             hair="wrap", beard=True)
    w.dust(c, t, 50, "#FFD08A", 0.10, 700, 1900, 300, 1000, 8)


def s14(c, t):
    """The hands part. The oath is now carried by the wrong man."""
    c.rect(-40, -40, W + 80, H + 80, hx("#2A1C12"))
    w.glow(c, 1300, 520, 820, "#E8A257", 0.9)
    p = prog(t, 0.3, 3.2, smooth)
    d.limb(c, (400, 1180), (760 - p * 90, 700), 110, 80, hx("#050403"))
    d.hand(c, 780 - p * 90, 676, 118, angle=-8, fill=hx("#050403"), curl=0.35 + p * 0.4)
    d.limb(c, (1300, 1180), (1080 + p * 70, 760), 96, 74, hx("#060404"))
    d.hand(c, 1056 + p * 70, 736, 104, angle=170, fill=hx("#060404"), curl=0.4)
    w.dust(c, t, 20, "#FFC880", 0.08, 400, 1400, 400, 1000, 5)




def fire(c, x, y, s, t, seed=0.0):
    """A camp fire: tongues that never repeat, and the light they throw."""
    w.glow(c, x, y - s * 0.4, s * 5.2, "#F0A050", 0.95)
    for i in range(5):
        ph = t * 2.4 + i * 1.7 + seed
        hh = s * (1.5 + 0.32 * math.sin(ph * 1.3) + 0.18 * math.sin(ph * 2.7))
        dx = math.sin(ph * 0.9) * s * 0.22
        c.poly([(x - s * 0.55 + dx, y), (x + dx, y - hh), (x + s * 0.55 + dx, y)],
               fill=hx("#F6B45E", 0.55))
    c.poly([(x - s * 0.34, y), (x, y - s * 1.28), (x + s * 0.34, y)],
           fill=hx("#FFE0B0", 0.95))
    c.rect(x - s * 0.9, y - s * 0.06, s * 1.8, s * 0.13, hx("#1A0F08"), radius=s * 0.06)


def torch(c, x, y, s, t):
    d.staff(c, x, y, y + s * 3.2, s * 0.09, hx("#0A0705"))
    w.glow(c, x, y - s * 0.2, s * 2.6, "#FFB060", 0.8)
    c.poly([(x - s * 0.35, y), (x, y - s * 1.5), (x + s * 0.35, y)],
           fill=hx("#FFD08A", 0.9))


def caravan(c, t, y, ink, speed, camels, men, men_scale=1.0):
    """Camels and walking men, staggered so the line has depth."""
    for i, (cx, s, dy) in enumerate(camels):
        d.camel(c, cx - t * speed, y + dy, s, ink, phase=t * 1.1 + i * 0.9, load=True)
    for i, (mx, mh) in enumerate(men):
        bob = math.sin(t * 2.2 + i) * 3
        d.man(c, mx - t * speed, y + 26 + bob, mh * men_scale, ink,
              pose="walk", stride=t * 2.2 + i * 1.3)


# --------------------------------------------------------------------------
# ACT II — the preparation
# --------------------------------------------------------------------------

def s15(c, t):
    """Before dawn. Ten camels loaded in the dark, and men who would rather not."""
    room(c, "night", light=(700, 640), r=900, floor=1012, strength=0.45, hang=False)
    torch(c, 520, 520, 46, t)
    torch(c, 1460, 500, 42, t * 1.2)
    for i, (x, s, dy) in enumerate(((760, 300, 0), (1020, 290, 12), (1270, 300, 4))):
        d.camel(c, x, 1004 + dy, s, hx("#050408"), phase=1.4 + i * 0.8, load=True)
        d.bale(c, x - 40, 1004 + dy - 306, 120, 40, hx("#050408"))
    d.man(c, 300, 1014, 500, hx("#050408"), pose="stand", facing=1, tilt=8)
    d.man(c, 1700, 1014, 500, hx("#050408"), pose="stand", facing=-1, tilt=6)
    w.dust(c, t, 30, "#F0A050", 0.08, 200, 1800, 500, 1000, 6)


def s16(c, t):
    """Everything a boy might need to be believed, laid out on a cloth."""
    room(c, "house", light=(880, 620), r=980, floor=900, strength=1.15, hang=False)
    c.ellipse(960, 940, 620, 130, hx("#0A0810"))
    for i, (x, w_, h_) in enumerate(((640, 150, 120), (820, 130, 150), (1010, 170, 110))):
        d.sack(c, x, 916, w_, h_, hx("#070609"))
    d.bale(c, 1210, 916, 180, 70, hx("#070609"))
    d.bale(c, 1260, 846, 150, 60, hx("#070609"))
    for i in range(4):
        d.bracelet(c, 700 + i * 40, 856, 22, t + i, "#C9A227", "#FFF0B0")
    for i in range(3):
        d.earring(c, 1120 + i * 46, 852, 16, "#C9A227")
    w.glow(c, 900, 800, 420, "#FFD08A", 0.4)
    w.dust(c, t, 18, "#FFD08A", 0.06, 500, 1400, 600, 900, 4)


def s17(c, t):
    """The tenth camel. He counted them twice."""
    desert(c, "dawn", y=770, dx=t * 2, amp=24, seed=8.1)
    for i, (x, s, dy) in enumerate(((240, 330, 0), (600, 300, 14), (930, 340, 6),
                                    (1290, 290, 20), (1600, 320, 10))):
        d.camel(c, x, 950 + dy, s, hx("#0A0810"), phase=2.1 + i, load=True)
        w.ground_shadow(c, x - s * 0.1, 956 + dy, s * 0.5, 0.3)
    d.man(c, 300, 976, 430, hx("#0A0810"), pose="point", facing=1, tilt=-4)
    w.dust(c, t, 40, "#E8C0A0", 0.07, 200, 1800, 700, 980, 6)


def s18(c, t):
    """They mount before the light."""
    room(c, "night", light=(960, 640), r=880, floor=1014, strength=0.4, hang=False)
    torch(c, 380, 480, 40, t)
    torch(c, 1560, 470, 40, t * 0.9)
    d.camel(c, 900, 1010, 420, hx("#050408"), phase=0.6, load=True)
    d.man(c, 760, 1012, 560, hx("#050408"), pose="raise", facing=1, tilt=-6)
    d.man(c, 1200, 1012, 540, hx("#050408"), pose="stand", facing=-1, tilt=4)
    w.dust(c, t, 26, "#F0A050", 0.07, 300, 1700, 520, 1000, 5)


def s19(c, t):
    """Out through the gate while the town is still asleep."""
    w.glow(c, 960, 700, 1000, "#E8B48A", 0.5)
    d.city(c, 960, 760, 1500, 340, hx("#241C28"))
    d.gate(c, 960, 770, 220, 300, hx("#0A0810"))
    w.ridge(c, 900, 20, hx("#0D0A10"), 0, seed=2.6, freq=1.1)
    for i, (x, s, dy) in enumerate(((700, 300, 0), (900, 290, 12), (1100, 300, 4),
                                    (1320, 280, 16))):
        d.camel(c, x - t * 18, 966 + dy, s, hx("#0A0810"), phase=1.2 + i * 0.7, load=True)
    d.man(c, 560 - t * 18, 972, 430, hx("#0A0810"), pose="walk", stride=t * 2.1)
    w.dust(c, t, 50, "#D8B090", 0.08, 300, 1700, 700, 1000, 6)


def s20(c, t):
    """By noon they are four specks and a line of dust."""
    w.haze(c, 300, 900, "#E7C08A", 0.55, 0.0)
    desert(c, "noon", y=760, dx=t * 3, amp=28, seed=3.3)
    caravan(c, t, 940, hx("#3A2413"), 26,
            [(420, 150, 0), (620, 138, 8), (800, 150, 2)], [(300, 180), (740, 170)])
    w.dust(c, t, 90, "#FFEAC8", 0.10, 200, 1800, 700, 1000, 9)


def s21(c, t):
    """He looks back once. The town is already a rumour."""
    w.haze(c, 400, 980, "#D8A87A", 0.5, 0.0)
    w.glow(c, 1300, 700, 900, "#FFE0B0", 0.45)
    w.ridge(c, 782, 22, hx("#9A7442"), -t * 2, seed=4.1, freq=0.7)
    d.city(c, 1250, 792, 520, 130, hx("#5D4324"))
    d.man(c, 620, 1006, 520, hx("#2A1D11"), pose="stand", facing=-1, tilt=12)
    w.ridge(c, 940, 24, hx("#4A341E"), -t * 6, seed=1.4, freq=1.2)
    w.dust(c, t, 50, "#FFE8C0", 0.08, 300, 1800, 700, 1000, 7)


# --------------------------------------------------------------------------
# ACT III — the road
# --------------------------------------------------------------------------

def s22(c, t):
    """Heat. Nothing but heat, and the sound the camels make."""
    w.haze(c, 260, 1000, "#F0D0A0", 0.6, 0.05)
    w.glow(c, 980, 240, 900, "#FFF4D8", 0.6)
    desert(c, "noon", y=770, dx=t * 8, amp=26, seed=5.5)
    caravan(c, t, 952, hx("#3A2413"), 34,
            [(300, 330, 0), (700, 300, 14), (1060, 330, 4), (1420, 300, 18)],
            [(560, 210), (900, 200), (1300, 210)])
    for i in range(9):
        y = 820 + (i * 37) % 200
        c.rect((i * 210 - t * 40) % 2100 - 100, y, 120, 2.5, hx("#FFF0D0", 0.10))
    w.dust(c, t, 110, "#FFEAC8", 0.09, 0, 1920, 700, 1010, 10)


def s23(c, t):
    """The men talk about nothing, the way men do on a long road."""
    desert(c, "noon", y=790, dx=t * 6, amp=22, seed=6.6)
    d.man(c, 660, 1006, 560, hx("#2A1D11"), pose="open", facing=1, tilt=-4,
          staff_side=-1)
    d.man(c, 980, 1002, 545, hx("#2A1D11"), pose="stand", facing=-1, tilt=6)
    d.man(c, 1320, 1000, 540, hx("#2A1D11"), pose="walk", facing=-1, stride=t * 1.9)
    d.camel(c, 240, 1000, 300, hx("#2A1D11"), phase=t, load=True)
    w.dust(c, t, 50, "#FFEAC8", 0.07, 300, 1800, 720, 1010, 6)


def s24(c, t):
    """A waterhole, and everyone's temper improving at once."""
    w.glow(c, 1100, 300, 900, "#FFF4D8", 0.55)
    desert(c, "noon", y=740, dx=t * 2, amp=20, seed=7.2)
    c.ellipse(980, 960, 420, 70, hx("#3D6B6A"))
    c.ellipse(980, 956, 380, 52, hx("#6FD2C7", 0.45))
    for i in range(8):
        c.rect(640 + i * 92, 936 + (i % 3) * 6, 60, 3, hx("#BFF0E8", 0.25))
    d.camel(c, 560, 1000, 340, hx("#2A1D11"), phase=0.4)
    d.camel(c, 1420, 1000, 330, hx("#2A1D11"), phase=1.9)
    d.man(c, 300, 1010, 500, hx("#2A1D11"), pose="stand", facing=1, tilt=4)
    d.man(c, 1700, 1010, 490, hx("#2A1D11"), pose="bow", facing=-1, tilt=-8)
    w.dust(c, t, 40, "#FFEAC8", 0.06, 300, 1800, 700, 1000, 6)


def s25(c, t):
    """Ten camels drink two hundred litres. He watches the trough go down."""
    c.rect(-40, -40, W + 80, H + 80, hx("#8A6238"))
    w.glow(c, 960, 500, 900, "#FFEAC8", 0.5)
    c.rect(-40, 820, W + 80, 300, hx("#5E4020"))
    d.trough(c, 960, 900, 460, 90, hx("#3A2614"), water=hx("#6FD2C7", 0.55))
    for i, x in enumerate((520, 760, 1180, 1420)):
        d.camel(c, x, 986, 300, hx("#241608"), phase=i * 1.3)
        d.limb(c, (x - 20, 800), (x + 40, 900), 22, 16, hx("#241608"))
    c.poly([(960, 880), (992, 890), (988, 900), (956, 896)], fill=hx("#C6F5EE", 0.55))
    w.dust(c, t, 40, "#FFEAC8", 0.07, 300, 1800, 700, 1000, 6)


def s26(c, t):
    """The first night out. Men who have done this before, and one who hasn't."""
    w.stars(c, seed=21, count=170, alpha=0.5, max_y=700)
    w.ridge(c, 800, 22, hx("#120C10"), 0, seed=1.1, freq=0.6)
    w.ridge(c, 900, 26, hx("#050408"), 0, seed=2.9, freq=1.0)
    fire(c, 820, 906, 46, t, 0.3)
    for i, (x, pose, f) in enumerate(((640, "stand", 1), (700, "stand", -1),
                                      (980, "stand", -1), (1050, "bow", 1))):
        d.figure(c, x, 916, 440 + (i % 2) * 20, hx("#050408"), pose=pose,
                 facing=f, tilt=6 - i * 4, hair="wrap", beard=True)
    d.camel(c, 1500, 900, 330, hx("#050408"), phase=1.2, load=True)
    w.dust(c, t, 40, "#F0A050", 0.10, 300, 1300, 500, 900, 7)


def s27(c, t):
    """He gets up while they sleep, and prays about something small."""
    w.stars(c, seed=11, count=150, alpha=0.55, max_y=700)
    w.ridge(c, 806, 22, hx("#120C08"), 0, seed=1.7, freq=0.6)
    w.ridge(c, 898, 26, hx(INK), 0, seed=3.9, freq=1.1)
    fire(c, 560, 898, 38, t * 0.8, 1.1)
    d.kneel(c, 900, 898, 700, hx("#050403"), facing=-1, tilt=-14, spread=0.78,
            arms=((124, 36), (132, 42)))
    w.ground_shadow(c, 880, 904, 220, 0.4)
    w.dust(c, t, 40, "#F0A050", 0.12, 340, 1240, 520, 900, 9)


def s28(c, t):
    """The sky turns. He is still there."""
    w.stars(c, seed=33, count=230, alpha=0.5, max_y=980)
    for i in range(7):
        a = t * 0.14 + i * 0.4
        c.circle(960 + math.cos(a) * (380 + i * 70),
                 300 + math.sin(a) * (120 + i * 12), 1.7, hx("#E8E4F0", 0.5))
    w.ridge(c, 880, 24, hx("#08060A"), 0, seed=4.4, freq=0.7)
    c.ellipse(960, 930, 26, 40, hx("#050408"))


def s29(c, t):
    """Dawn. Camels complain. Men pray facing the same way he is."""
    w.glow(c, 1420, 760, 900, "#E8B48A", 0.5)
    desert(c, "dawn", y=790, dx=t * 2, amp=24, seed=2.8)
    for i, x in enumerate((520, 700, 880)):
        d.figure(c, x, 996, 480, hx("#0C0A14"), pose="stand", facing=1, tilt=10,
                 hair="wrap", beard=True)
    d.camel(c, 1300, 1000, 330, hx("#0C0A14"), phase=0.9, load=True)
    d.camel(c, 1600, 1000, 300, hx("#0C0A14"), phase=2.4, load=True)
    w.dust(c, t, 50, "#E8C0A0", 0.07, 200, 1800, 700, 1000, 6)


def s30(c, t):
    """A wall of dust comes at them from the north."""
    c.rect(-40, -40, W + 80, H + 80, hx("#8A5A2E"))
    w.haze(c, 0, 1080, "#C08A52", 0.55, 0.35)
    for i in range(26):
        y = 120 + (i * 41) % 760
        x = ((i * 173 - t * (140 + i * 7)) % 2300) - 200
        c.rect(x, y, 240 + (i * 31) % 160, 3, hx("#E8C08A", 0.10))
    w.ridge(c, 880, 26, hx("#3A2614"), 0, seed=3.7, freq=1.0)
    for i, (x, s) in enumerate(((420, 330), (860, 300), (1300, 330))):
        d.camel(c, x, 960, s, hx("#1E1408"), phase=i * 1.4, load=True)
    for i, x in enumerate((300, 640, 1080)):
        d.man(c, x, 990, 470, hx("#1E1408"), pose="stand", facing=1, tilt=14)
    w.dust(c, t, 190, "#E8C08A", 0.14, 0, 1920, 100, 1000, 12)


def s31(c, t):
    """Afterwards. Nobody says anything for an hour."""
    c.rect(-40, -40, W + 80, H + 80, hx("#6E4A28"))
    w.haze(c, 0, 1080, "#C08A52", 0.5, 0.2)
    w.ridge(c, 850, 24, hx("#3A2614"), 0, seed=5.1, freq=0.9)
    w.ridge(c, 950, 26, hx("#1E1408"), 0, seed=1.3, freq=1.2)
    for i, x in enumerate((560, 760, 980, 1180)):
        d.figure(c, x, 1006, 430, hx("#1E1408"), pose="stand", facing=-1, tilt=12,
                 hair="wrap", beard=True)
    d.camel(c, 1480, 1010, 310, hx("#1E1408"), phase=2.0, load=True)
    w.dust(c, t, 60, "#E8C08A", 0.08, 200, 1800, 700, 1000, 7)


def s32(c, t):
    """Aram. Mountains first, then a wall, then a town he has never seen."""
    w.haze(c, 380, 940, "#6B4A5E", 0.45, 0.0)
    w.glow(c, 1180, 700, 900, "#F6C9A8", 0.45)
    w.ridge(c, 660, 60, hx("#4A3450"), -t * 2, seed=6.4, freq=0.5)
    w.ridge(c, 780, 30, hx("#33243C"), -t * 4, seed=2.1, freq=0.8)
    d.city(c, 1240, 830, 620, 190, hx("#241A28"))
    w.ridge(c, 930, 24, hx("#120E18"), -t * 7, seed=4.8, freq=1.1)
    for i, (x, s) in enumerate(((420, 300), (760, 290))):
        d.camel(c, x, 1000, s, hx("#120E18"), phase=i * 1.2, load=True)
    w.dust(c, t, 50, "#F6C9A8", 0.07, 200, 1800, 600, 1000, 6)


def s33(c, t):
    """The camels kneel. The men go to find the well and the man who owns it."""
    w.glow(c, 300, 760, 900, "#F6C9A8", 0.5)
    desert(c, "well", y=800, dx=t * 2, amp=22, seed=9.1)
    d.palm(c, 1700, 940, 520, hx("#241826"), lean=-0.2, phase=0.4)
    for i, (x, s, dy) in enumerate(((380, 320, 0), (700, 300, 10), (980, 320, 4),
                                    (1260, 290, 14))):
        d.camel(c, x, 960 + dy, s, hx("#140E18"), phase=i * 0.7, load=True)
    d.man(c, 1500, 970, 470, hx("#140E18"), pose="stand", facing=1, tilt=6)
    w.dust(c, t, 60, "#F6C9A8", 0.08, 200, 1800, 700, 1000, 7)


def wellside(c, t, dx=0.0, palms=True):
    """The well outside the city: low stone, trough, palms, dusk."""
    desert(c, "well", y=792, dx=dx, amp=20, seed=7.4)
    if palms:
        d.palm(c, 210, 930, 620, hx("#221626"), lean=0.2, phase=0.4)
        d.palm(c, 300, 926, 500, hx("#1A1020"), lean=0.1, phase=1.6)
        d.palm(c, 1740, 930, 600, hx("#221626"), lean=-0.2, phase=0.9)
    d.well(c, 700, 944, 150, hx("#140E18"), hx("#2E2334"), hx("#6FD2C7"))
    w.glow(c, 700, 930, 240, "#6FD2C7", 0.45)
    d.trough(c, 1160, 946, 420, 74, hx("#140E18"), water=hx("#6FD2C7", 0.5))


def bucket(c, t, x, top, bot, period=5.0):
    """A rope and a jar on it, going down and coming up again."""
    u = (t % period) / period
    y = bot if u < 0.45 else bot - (bot - top) * min(1.0, (u - 0.45) / 0.4)
    c.rect(x - 1.4, top, 2.8, y - top, hx("#3A2C3C"))
    d.jar(c, x, y, 46, hx("#241826"))
    return y, u


# --------------------------------------------------------------------------
# ACT IV — the well
# --------------------------------------------------------------------------

def s34(c, t):
    """Evening. The women come down to the well with jars and no idea."""
    wellside(c, t)
    crowd(c, [380, 520, 900, 1040], 972, hx("#140E18"), t)
    d.figure(c, 1440, 976, 470, hx("#140E18"), pose="carry", facing=-1, hair="hair")
    d.jar(c, 1400, 976 - 470 * 0.80, 40, hx("#140E18"), tilt=26)
    w.dust(c, t, 50, "#F6C9A8", 0.07, 200, 1800, 700, 1000, 6)


def s35(c, t):
    """And one girl comes last, because she always comes last."""
    wellside(c, t, dx=t * 3, palms=False)
    d.palm(c, 1720, 930, 620, hx("#221626"), lean=-0.18, phase=0.9)
    x = 1180 - t * 26
    d.figure(c, x, 968, 520, hx("#F6C9A8", 0.22), pose="carry", facing=-1,
             hair="hair", stride=t * 2.4)
    d.figure(c, x, 966, 520, hx("#140E18"), pose="carry", facing=-1,
             hair="hair", stride=t * 2.4)
    d.jar(c, x - 52, 966 - 416, 46, hx("#140E18"), tilt=24)
    w.dust(c, t, 46, "#F6C9A8", 0.07, 200, 1800, 700, 1000, 6)


def s36(c, t):
    """Her face, before anything happens to it."""
    c.rect(-40, -40, W + 80, H + 80, hx("#1C1420"))
    w.glow(c, 1460, 620, 900, "#F6C9A8", 0.7)
    head_close(c, 860, 470, 250, hx("#120C16"), facing=-1, tilt=-4, style="hair",
               rim=hx("#F6C9A8", 0.30), rim_dx=14, rim_dy=-10, shoulders=(310, 200))
    w.dust(c, t, 30, "#F6C9A8", 0.07, 500, 1500, 300, 900, 5)


def s37(c, t):
    """A stranger comes at her out of the dusk. She does not step back."""
    wellside(c, t, palms=False)
    x = 1220 - t * 6
    d.figure(c, x, 966, 540, hx("#140E18"), pose="carry", facing=-1, hair="hair")
    d.jar(c, x - 54, 966 - 432, 46, hx("#140E18"), tilt=24)
    d.figure(c, 560 + t * 4, 972, 600, hx("#140E18"), pose="stand", facing=1,
             tilt=4, hair="wrap", beard=True)
    w.dust(c, t, 40, "#F6C9A8", 0.06, 200, 1600, 700, 1000, 6)


def s38(c, t):
    """Let me drink a little water from your jar."""
    c.rect(-40, -40, W + 80, H + 80, hx("#1A1220"))
    w.glow(c, 1300, 560, 820, "#F6C9A8", 0.6)
    d.figure(c, 520, 1120, 900, hx("#120C16"), pose="reach", facing=1, tilt=8,
             hair="wrap", beard=True)
    w.dust(c, t, 24, "#F6C9A8", 0.06, 400, 1400, 400, 1000, 5)


def s39(c, t):
    """She does not think about it. She lowers the jar."""
    c.rect(-40, -40, W + 80, H + 80, hx("#1A1220"))
    w.glow(c, 1200, 520, 820, "#F6C9A8", 0.55)
    d.jar(c, 980, 520 + t * 3, 260, hx("#120C16"), tilt=38)
    d.limb(c, (700, 1100), (900, 640), 110, 84, hx("#120C16"))
    d.hand(c, 916, 620, 130, angle=-52, fill=hx("#120C16"), curl=0.6)
    c.poly([(1010, 560), (1036, 556), (1024, 700), (998, 700)], fill=hx("#BFF0E8", 0.35))
    w.dust(c, t, 20, "#F6C9A8", 0.06, 400, 1400, 400, 1000, 5)


def s40(c, t):
    """He drinks. Ten camels wait behind him and he forgets all of them."""
    c.rect(-40, -40, W + 80, H + 80, hx("#1C1420"))
    w.glow(c, 1420, 600, 900, "#F6C9A8", 0.7)
    head_close(c, 900, 520, 240, hx("#0C0A12"), facing=1, tilt=-26, beard=True,
               rim=hx("#F6C9A8", 0.26), rim_dx=-14, rim_dy=-8, shoulders=(320, 210))
    d.jar(c, 1150, 560, 150, hx("#0C0A12"), tilt=62)
    w.dust(c, t, 22, "#F6C9A8", 0.06, 500, 1500, 300, 900, 5)


def s41(c, t):
    """I will draw water for your camels too, until they have had enough."""
    wellside(c, t, palms=False)
    d.palm(c, 1760, 930, 640, hx("#221626"), lean=-0.18, phase=0.9)
    d.figure(c, 820, 966, 520, hx("#140E18"), pose="point", facing=-1, hair="hair")
    d.jar(c, 770, 966 - 420, 44, hx("#140E18"), tilt=24)
    for i in range(4):
        d.camel(c, 280 + i * 90, 1000 - i * 6, 210 + (i % 2) * 20, hx("#241826"),
                phase=i * 1.1, load=True)
    w.dust(c, t, 40, "#F6C9A8", 0.06, 200, 1600, 700, 1000, 6)


def s42(c, t):
    """Then she ran. Again and again. Nobody had asked her to."""
    wellside(c, t, dx=t * 6)
    x = 420 + (t * 150) % 1100
    d.figure(c, x, 972, 480, hx("#140E18"), pose="run", facing=-1, hair="hair",
             stride=t * 9)
    w.ground_shadow(c, x, 976, 130, 0.25)
    w.dust(c, t, 90, "#F6C9A8", 0.09, 200, 1800, 760, 1000, 7)


def s43(c, t):
    """The water. The well did not run dry. That is the whole miracle."""
    wellside(c, t, palms=False)
    for i in range(3):
        y, u = bucket(c, t + i * 1.6, 690 + i * 8, 520, 930, period=4.8)
        if u > 0.86:
            c.poly([(696 + i * 8, y + 20), (712 + i * 8, y + 18),
                    (740, 950), (704, 950)], fill=hx("#BFF0E8", 0.30))
    c.rect(-40, 900, W + 80, 200, hx("#0E0A12"))
    d.trough(c, 1160, 966, 460, 84, hx("#140E18"), water=hx("#6FD2C7", 0.65))
    for i in range(9):
        yy = 906 + (i * 13) % 40
        c.rect(950 + (i * 137) % 420, yy, 70, 2, hx("#C6F5EE", 0.25))
    w.glow(c, 1160, 940, 300, "#6FD2C7", 0.5)
    w.dust(c, t, 40, "#C6F5EE", 0.07, 400, 1600, 700, 1000, 6)


def s44(c, t):
    """Ten camels. Two hundred litres. She kept going back down."""
    desert(c, "well", y=760, dx=t * 2, amp=18, seed=3.2)
    d.trough(c, 980, 900, 1300, 70, hx("#140E18"), water=hx("#6FD2C7", 0.5))
    for i, (x, s) in enumerate(((240, 300), (520, 280), (820, 310), (1120, 285),
                                (1420, 300), (1700, 285))):
        d.camel(c, x, 986, s, hx("#140E18"), phase=i * 0.9)
        d.limb(c, (x - 30, 986 - s * 0.62), (x + 30, 900), s * 0.07, s * 0.05,
               hx("#140E18"))
    d.figure(c, 660, 960, 460, hx("#140E18"), pose="pour", facing=-1, hair="hair")
    w.dust(c, t, 50, "#F6C9A8", 0.06, 200, 1800, 700, 1000, 6)


def s45(c, t):
    """Close on him. He says nothing. He only watches."""
    c.rect(-40, -40, W + 80, H + 80, hx("#090812"))
    w.glow(c, 1420, 520, 980, "#6FD2C7", 0.8)
    w.glow(c, 300, 980, 760, "#3E3558", 1.0)
    c.ellipse(950, 1190, 640, 430, fill=hx("#050408"))
    d.limb(c, (958, 700), (984, 1010), 96, 138, hx("#050408"))
    head_close(c, 968, 596, 246, hx("#050408"), facing=-1, tilt=6, beard=True,
               rim=hx("#3FA89F", 0.34), rim_dx=14, rim_dy=-10, neck=None)
    w.dust(c, t, 40, "#B8F2EA", 0.10, 500, 1800, 300, 1000, 9)


def s46(c, t):
    """A half-shekel of gold weighed more than she had ever held."""
    c.rect(-40, -40, W + 80, H + 80, hx("#0B0910"))
    w.glow(c, 960, 560, 700, "#F0C45C", 0.55)
    d.limb(c, (300, 1080), (760, 720), 130, 96, hx("#08060C"))
    d.hand(c, 800, 700, 200, angle=-30, fill=hx("#08060C"), curl=0.42)
    for i in range(3):
        d.bracelet(c, 900 + i * 54, 660 - i * 10, 34, t * 1.3 + i, "#C9A227", "#FFF0B0")
    d.bracelet(c, 1060, 720, 30, t * 0.9, "#C9A227", "#FFF0B0")
    d.earring(c, 1160, 700, 20, "#C9A227")
    w.dust(c, t, 26, "#F0C45C", 0.10, 600, 1400, 500, 900, 5)


def s47(c, t):
    """She looks at what is in her hands and cannot make it mean anything yet."""
    c.rect(-40, -40, W + 80, H + 80, hx("#120C16"))
    w.glow(c, 1420, 560, 860, "#F6C9A8", 0.55)
    head_close(c, 880, 470, 250, hx("#0C0810"), facing=1, tilt=-8, style="hair",
               rim=hx("#F6C9A8", 0.26), rim_dx=-12, rim_dy=-10, shoulders=(300, 190))
    d.bracelet(c, 700, 830, 40, t, "#C9A227", "#FFF0B0")
    w.dust(c, t, 22, "#F6C9A8", 0.06, 500, 1500, 300, 900, 5)


def s48(c, t):
    """And then she ran home, with gold on her arms."""
    desert(c, "well", y=800, dx=t * 5, amp=20, seed=2.7)
    x = 1500 - (t * 190) % 1500
    d.figure(c, x, 962, 470, hx("#140E18"), pose="run", facing=-1, hair="hair",
             stride=t * 11)
    w.ground_shadow(c, x, 966, 120, 0.25)
    if t > 1.4:
        for i in range(3):
            c.circle(x - 40 + i * 22, 620 + i * 30, 4, hx("#C9A227", 0.55))
    w.dust(c, t, 80, "#F6C9A8", 0.08, 200, 1800, 760, 1000, 7)


# --------------------------------------------------------------------------
# ACT V — the house of Bethuel
# --------------------------------------------------------------------------

def s49(c, t):
    """Her brother sees the gold before he sees her face."""
    c.rect(-40, -40, W + 80, H + 80, hx("#0B0910"))
    w.glow(c, 1200, 620, 820, "#F0C45C", 0.5)
    head_close(c, 900, 480, 250, hx("#08060C"), facing=-1, tilt=-6, beard=True,
               rim=hx("#F0C45C", 0.30), rim_dx=12, rim_dy=-10, shoulders=(300, 190))
    d.bracelet(c, 700, 800, 36, t * 1.4, "#C9A227", "#FFF0B0")
    w.dust(c, t, 24, "#F0C45C", 0.08, 500, 1500, 300, 900, 5)


def s50(c, t):
    """He ran. The text says he ran."""
    desert(c, "well", y=800, dx=t * 6, amp=20, seed=4.9)
    x = 300 + (t * 210) % 1200
    d.figure(c, x, 966, 500, hx("#140E18"), pose="run", facing=1, beard=True,
             stride=t * 11, hair="wrap")
    w.ground_shadow(c, x, 970, 130, 0.25)
    w.dust(c, t, 90, "#F6C9A8", 0.08, 200, 1800, 760, 1000, 7)


def s51(c, t):
    """Come in, you who are blessed by the LORD."""
    room(c, "house", light=(1240, 660), r=780, floor=1010, strength=0.8)
    doorway(c, 1400, 1010, 340, 760, "#F2B45E", spill=0.8)
    d.figure(c, 900, 1014, 700, hx("#06060A"), pose="open", facing=-1, tilt=-6,
             beard=True)
    d.figure(c, 1560, 1014, 640, hx("#06060A"), pose="stand", facing=-1, tilt=8,
             hair="wrap", beard=True)
    w.dust(c, t, 20, "#F2B45E", 0.06, 600, 1500, 500, 1000, 4)


def s52(c, t):
    """A table, and straw for the camels, and too much food for one stranger."""
    room(c, "house", light=(960, 700), r=860, floor=980, strength=0.75, hang=False)
    c.ellipse(960, 960, 520, 70, hx("#0A0810"))
    for i in range(6):
        c.ellipse(760 + i * 80, 930, 34, 12, hx("#161018"))
    for i in range(3):
        d.lamp(c, 760 + i * 200, 900, 34, hx("#08060C"), flame=hx("#FFD494"))
        w.glow(c, 760 + i * 200, 840, 200, "#FFD494", 0.35)
    w.dust(c, t, 20, "#F2B45E", 0.06, 600, 1400, 600, 1000, 4)


def s53(c, t):
    """Outside, the camels are fed before the men are."""
    room(c, "night", light=(700, 760), r=820, floor=1000, strength=0.35, hang=False)
    torch(c, 1400, 560, 40, t)
    for i, (x, s) in enumerate(((520, 330), (860, 310), (1180, 330))):
        d.camel(c, x, 1006, s, hx("#050408"), phase=i * 1.2, load=False)
    c.rect(300, 990, 500, 26, hx("#0A0705"))
    for i in range(7):
        c.line((320 + i * 70, 992), (352 + i * 70, 966), hx("#0A0705"), 3)
    d.man(c, 1560, 1014, 520, hx("#050408"), pose="bow", facing=-1, tilt=-10)
    w.dust(c, t, 26, "#F0A050", 0.07, 300, 1700, 520, 1000, 5)


def s54(c, t):
    """I will not eat until I have told you what I have to say."""
    room(c, "house", light=(1300, 640), r=800, floor=1014, strength=0.8)
    d.lamp(c, 1340, 1010, 64, hx("#08060C"), flame=hx("#FFD494"))
    w.glow(c, 1340, 760, 240, "#FFD494", 0.6)
    d.figure(c, 780, 1014, 860, hx("#06060A"), pose="raise", facing=1, tilt=-4,
             hair="wrap", beard=True)
    d.figure(c, 1500, 1014, 760, hx("#0A0810"), pose="stand", facing=-1, tilt=8,
             beard=True)
    w.dust(c, t, 22, "#F2B45E", 0.06, 600, 1500, 500, 1000, 4)


def s55(c, t):
    """So he told it. The oath, the road, the girl at the well."""
    room(c, "house", light=(1000, 660), r=820, floor=1014, strength=0.7)
    d.figure(c, 700, 1014, 840, hx("#06060A"), pose="open", facing=1, tilt=-4,
             hair="wrap", beard=True)
    d.figure(c, 1200, 1014, 780, hx("#0A0810"), pose="stand", facing=-1, tilt=6,
             beard=True)
    d.figure(c, 1560, 1014, 740, hx("#0A0810"), pose="stand", facing=-1, tilt=10,
             beard=True)
    w.dust(c, t, 22, "#F2B45E", 0.06, 600, 1600, 500, 1000, 4)


def s56(c, t):
    """And he put it on the table. Silver, and gold, and clothes."""
    c.rect(-40, -40, W + 80, H + 80, hx("#0A0810"))
    w.glow(c, 960, 620, 760, "#F0C45C", 0.5)
    c.rect(400, 840, 1120, 40, hx("#07060A"))
    for i in range(5):
        d.sack(c, 520 + i * 150, 840, 120, 90 + (i % 3) * 30, hx("#12101A"))
    for i in range(4):
        d.bracelet(c, 620 + i * 46, 760, 24, t + i * 0.7, "#C9A227", "#FFF0B0")
    for i in range(3):
        d.earring(c, 1000 + i * 50, 764, 16, "#C9A227")
    c.poly([(1200, 838), (1330, 812), (1350, 838)], fill=hx("#BFC4D8", 0.5))
    w.dust(c, t, 20, "#F0C45C", 0.08, 500, 1500, 600, 900, 4)


def s57(c, t):
    """Her brother is doing arithmetic behind his eyes."""
    c.rect(-40, -40, W + 80, H + 80, hx("#0A0810"))
    w.glow(c, 1200, 640, 780, "#F0C45C", 0.45)
    head_close(c, 900, 470, 246, hx("#08060C"), facing=1, tilt=4, beard=True,
               rim=hx("#F0C45C", 0.28), rim_dx=-12, rim_dy=-8, shoulders=(300, 195))
    w.dust(c, t, 20, "#F0C45C", 0.06, 500, 1500, 300, 900, 4)


def s58(c, t):
    """This thing has come from the LORD. We cannot say anything to it."""
    room(c, "house", light=(900, 640), r=780, floor=1014, strength=0.6)
    d.figure(c, 960, 1014, 820, hx("#06060A"), pose="stand", facing=1, tilt=10,
             hair="wrap", beard=True)
    w.dust(c, t, 20, "#F2B45E", 0.06, 600, 1500, 500, 1000, 4)


def s59(c, t):
    """Then the servant bowed his head to the ground."""
    room(c, "house", light=(1100, 620), r=800, floor=1014, strength=0.75)
    d.figure(c, 900, 1014, 780, hx("#06060A"), pose="bow", facing=1, tilt=-24,
             hair="wrap", beard=True)
    w.dust(c, t, 20, "#F2B45E", 0.06, 600, 1500, 500, 1000, 4)


def s60(c, t):
    """And he gave her things she had no words for."""
    c.rect(-40, -40, W + 80, H + 80, hx("#0B0910"))
    w.glow(c, 980, 560, 760, "#F0C45C", 0.5)
    d.limb(c, (300, 1120), (700, 760), 120, 92, hx("#08060C"))
    d.hand(c, 730, 740, 190, angle=-22, fill=hx("#08060C"), curl=0.3)
    d.necklace(c, 980, 620, 90, "#C9A227")
    d.bracelet(c, 700, 760, 34, t * 1.2, "#C9A227", "#FFF0B0")
    d.earring(c, 1120, 660, 18, "#C9A227")
    w.dust(c, t, 20, "#F0C45C", 0.08, 600, 1400, 500, 900, 4)


def s61(c, t):
    """In the morning: send me away, that I may go to my master."""
    room(c, "dawn", light=(1400, 720), r=900, floor=1014, strength=0.5, hang=False)
    doorway(c, 1400, 1014, 400, 880, "#FFC89A", spill=1.0)
    d.figure(c, 800, 1014, 840, hx("#0A0810"), pose="stand", facing=1, tilt=4,
             hair="wrap", beard=True)
    w.dust(c, t, 26, "#FFC89A", 0.07, 500, 1700, 400, 1000, 5)


def s62(c, t):
    """Let the girl stay with us ten days. Then she can go."""
    room(c, "house", light=(1000, 660), r=800, floor=1014, strength=0.7)
    d.figure(c, 700, 1014, 780, hx("#06060A"), pose="stand", facing=1, tilt=6,
             hair="wrap", beard=True)
    d.figure(c, 1160, 1014, 760, hx("#06060A"), pose="open", facing=-1, tilt=-4,
             hair="cloth")
    w.dust(c, t, 22, "#F2B45E", 0.06, 600, 1500, 500, 1000, 4)


def s63(c, t):
    """Do not hinder me, since the LORD has prospered my way."""
    room(c, "house", light=(1250, 640), r=760, floor=1050, strength=0.75, hang=False)
    d.figure(c, 700, 1060, 860, hx("#06060A"), pose="raise", facing=1, tilt=-6,
             hair="wrap", beard=True)
    d.figure(c, 1360, 1060, 720, hx("#0A0810"), pose="stand", facing=-1, tilt=10)
    w.dust(c, t, 20, "#F2B45E", 0.06, 600, 1500, 500, 1000, 4)


def s64(c, t):
    """So they called her, and asked her, in front of everyone."""
    room(c, "house", light=(1250, 660), r=820, floor=1014, strength=0.7, hang=False)
    doorway(c, 1520, 1014, 420, 820, "#F2B45E", spill=0.9)
    d.figure(c, 760, 1014, 740, hx("#06060A"), pose="stand", facing=1, tilt=6,
             hair="wrap", beard=True)
    d.figure(c, 1080, 1014, 700, hx("#06060A"), pose="stand", facing=1, tilt=8,
             hair="cloth")
    d.figure(c, 1560, 1014, 700, hx("#06060A"), pose="stand", facing=-1, tilt=-6,
             hair="hair")
    w.dust(c, t, 22, "#F2B45E", 0.06, 600, 1600, 500, 1000, 4)


# --------------------------------------------------------------------------
# ACT VI — I will go
# --------------------------------------------------------------------------

def s65(c, t):
    """I will go. Two words, and she had no idea what she was agreeing to."""
    room(c, "house", light=(1200, 640), r=860, floor=1080, strength=0.55, hang=False)
    doorway(c, 1240, 1080, 520, 980, "#F2B45E", spill=0.7)
    d.figure(c, 1120, 1074, 760, hx("#08060C"), pose="stand", facing=1, tilt=-4,
             hair="hair")
    w.glow(c, 1120, 620, 500, "#FFD494", 0.35)
    w.dust(c, t, 26, "#F2B45E", 0.07, 700, 1500, 400, 1000, 5)


def s66(c, t):
    """Her mother put her hand on the door frame and did not say anything."""
    c.rect(-40, -40, W + 80, H + 80, hx("#2E2230"))
    w.glow(c, 1260, 600, 900, "#E8B48A", 0.8)
    c.rect(520, 60, 120, 1030, hx("#0A0810"))
    c.rect(-40, 60, W + 80, 120, hx("#0A0810"))
    c.rect(640, 60, 22, 1030, hx("#1A1218"))
    d.hand(c, 600, 640, 190, angle=-96, fill=hx("#050408"), curl=0.35)
    d.limb(c, (560, 1080), (600, 760), 120, 90, hx("#050408"))
    w.dust(c, t, 22, "#E8B48A", 0.06, 500, 1500, 400, 1000, 4)


def s67(c, t):
    """They blessed her with the only future they had to give."""
    room(c, "dawn", light=(1300, 700), r=900, floor=1014, strength=0.5, hang=False)
    doorway(c, 1300, 1014, 460, 900, "#FFC89A", spill=1.0)
    d.figure(c, 640, 1014, 720, hx("#0A0810"), pose="raise", facing=1, tilt=6,
             hair="wrap", beard=True)
    d.figure(c, 900, 1014, 700, hx("#0A0810"), pose="stand", facing=1, tilt=8,
             hair="cloth")
    for i, (x, s) in enumerate(((1500, 280), (1700, 270))):
        d.camel(c, x, 990, s, hx("#0A0810"), phase=i * 1.3, load=True)
    w.dust(c, t, 50, "#FFC89A", 0.08, 400, 1800, 600, 1000, 6)


def s68(c, t):
    """South. The same road, and she was not the same person on it."""
    w.glow(c, 1300, 760, 900, "#F6C9A8", 0.45)
    desert(c, "well", y=790, dx=t * 7, amp=22, seed=5.6)
    caravan(c, t, 950, hx("#140E18"), 30,
            [(420, 300, 0), (760, 290, 10), (1080, 300, 4), (1400, 280, 16)],
            [(640, 210), (980, 200)])
    d.figure(c, 1260 - t * 30, 958, 460, hx("#140E18"), pose="stand", facing=1,
             hair="hair")
    w.dust(c, t, 80, "#F6C9A8", 0.08, 200, 1800, 700, 1000, 8)


def s69(c, t):
    """At night she asked the servant what her husband was like, and he told her."""
    w.stars(c, seed=44, count=190, alpha=0.5, max_y=700)
    w.ridge(c, 812, 22, hx("#120C10"), 0, seed=2.2, freq=0.7)
    w.ridge(c, 906, 26, hx("#050408"), 0, seed=4.6, freq=1.1)
    fire(c, 520, 900, 40, t * 0.9, 2.2)
    d.figure(c, 980, 916, 520, hx("#050408"), pose="stand", facing=-1, tilt=4,
             hair="wrap", beard=True)
    d.figure(c, 1260, 916, 500, hx("#050408"), pose="stand", facing=1, tilt=6,
             hair="hair")
    w.dust(c, t, 40, "#F0A050", 0.10, 300, 1400, 500, 900, 7)


# --------------------------------------------------------------------------
# ACT VII — the field
# --------------------------------------------------------------------------

def s70(c, t):
    """Isaac had gone out into the field at evening to think about his mother."""
    w.glow(c, 420, 760, 1000, "#FFD9AE", 0.55)
    desert(c, "field", y=800, dx=t * 3, amp=22, seed=3.8)
    edge = [(i * 80 - 40, 1006 + 30 * math.sin(i * 0.6 + t * 0.5))
            for i in range(28)]
    c.poly(edge + [(W + 40, H + 40), (-40, H + 40)], fill=hx("#12101A"))
    x = 700 + t * 16
    d.figure(c, x, 980, 470, hx("#12101A"), pose="walk", facing=1, stride=t * 2.4)
    w.ground_shadow(c, x, 984, 120, 0.25)
    w.dust(c, t, 60, "#FFD9AE", 0.07, 200, 1800, 500, 1000, 7)


def s71(c, t):
    """He lifted up his eyes and saw camels coming."""
    w.glow(c, 300, 780, 900, "#FFD9AE", 0.5)
    w.haze(c, 620, 900, "#6E5C7A", 0.4, 0.0)
    w.ridge(c, 806, 20, hx("#4A3C58"), 0, seed=6.1, freq=0.8)
    for i, (x, s) in enumerate(((1100, 150), (1250, 140), (1380, 150), (1520, 140))):
        d.camel(c, x - t * 8, 872 + (i % 2) * 6, s, hx("#2A2234"), phase=i, load=True)
    w.ridge(c, 950, 24, hx("#141020"), 0, seed=1.8, freq=1.2)
    d.figure(c, 700, 980, 430, hx("#141020"), pose="stand", facing=1, tilt=-8)
    w.dust(c, t, 40, "#FFD9AE", 0.06, 200, 1600, 500, 1000, 6)


def s72(c, t):
    """She saw him, and took her veil, and covered herself."""
    w.glow(c, 340, 740, 900, "#FFD9AE", 0.5)
    desert(c, "field", y=806, dx=0, amp=20, seed=2.4)
    pv = prog(t, 1.6, 2.6, smooth)
    j = d.figure(c, 1240, 974, 520, hx("#141020"), pose="stand", facing=-1, tilt=-6,
                 hair="hair")
    hxp, hyp = j["head"]
    r = 0.070 * 520
    if pv > 0.01:
        c.poly([(hxp + r * 0.10, hyp - r * 1.15),
                (hxp + r * (1.05 + 0.35 * pv), hyp - r * 0.25),
                (hxp + r * (1.10 + 0.30 * pv), hyp + r * 0.85),
                (hxp + r * 0.55, hyp + r * (1.2 + 0.55 * pv)),
                (hxp - r * 1.05, hyp + r * (1.0 + 0.55 * pv)),
                (hxp - r * 1.25, hyp - r * 0.05),
                (hxp - r * 0.55, hyp - r * 1.25)], fill=hx("#141020"))
    w.dust(c, t, 40, "#FFD9AE", 0.06, 200, 1600, 500, 1000, 6)


def s73(c, t):
    """And he came across the field, and did not run."""
    w.glow(c, 360, 760, 1000, "#FFD9AE", 0.55)
    desert(c, "field", y=812, dx=0, amp=20, seed=4.4)
    xa = 300 + t * 36
    xb = 1620 - t * 30
    d.figure(c, xa, 978, 500, hx("#141020"), pose="walk", facing=1, stride=t * 3.2)
    d.figure(c, xb, 972, 480, hx("#141020"), pose="stand", facing=-1, tilt=-4,
             hair="hair")
    w.ground_shadow(c, xa, 982, 120, 0.22)
    w.dust(c, t, 60, "#FFD9AE", 0.06, 200, 1800, 600, 1000, 7)


def s74(c, t):
    """Neither of them said anything for a while."""
    w.glow(c, 960, 800, 1100, "#FFD9AE", 0.5)
    w.haze(c, 700, 1000, "#8E7FA8", 0.35, 0.0)
    w.ridge(c, 856, 18, hx("#4A3C58"), 0, seed=3.3, freq=0.7)
    d.figure(c, 760, 968, 520, hx("#141020"), pose="stand", facing=1, tilt=4)
    d.figure(c, 1180, 968, 500, hx("#141020"), pose="stand", facing=-1, tilt=-4,
             hair="hair")
    w.ridge(c, 986, 22, hx("#12101A"), 0, seed=1.1, freq=1.1)
    w.dust(c, t, 40, "#FFD9AE", 0.06, 300, 1700, 600, 1000, 6)


def s75(c, t):
    """And he loved her. And he was comforted, after his mother."""
    c.rect(-40, -40, W + 80, H + 80, hx("#050408"))
    w.stars(c, seed=9, count=150, alpha=0.35, max_y=760)
    a = prog(t, 1.2, 2.6, smooth)
    verse(c, "GENESIS 24:67",
          "And he loved her: and Isaac was comforted after his mother's death.",
          a, y=470, size=46)
    b = prog(t, 9.0, 2.4, smooth) * (1 - prog(t, 15.0, 2.0, smooth))
    if b > 0.01:
        f = grot(14, 1)
        lines = ["written, drawn, animated and scored in code",
                 "cut-paper silhouette  ·  seven acts  ·  seventy-five shots",
                 "no footage  ·  no stock  ·  no generative models"]
        for i, line in enumerate(lines):
            tw = c.tw(line, f, 3.0)
            c.text((W - tw) / 2, 700 + i * 46, line, f, hx("#F2EBDD", 0.45 * b),
                   tracking=3.0)
        w.title(c, "REBECCA THE BRIDE", 960, b, size=26, tracking=12,
                colour="#F2EBDD")


def wellside(c, t, dx=0.0, palms=True):
    """The well outside the city: low stone, trough, palms, dusk."""
    desert(c, "well", y=792, dx=dx, amp=20, seed=7.4)
    if palms:
        d.palm(c, 210, 930, 620, hx("#221626"), lean=0.2, phase=0.4)
        d.palm(c, 300, 926, 500, hx("#1A1020"), lean=0.1, phase=1.6)
        d.palm(c, 1740, 930, 600, hx("#221626"), lean=-0.2, phase=0.9)
    d.well(c, 700, 944, 150, hx("#140E18"), hx("#2E2334"), hx("#6FD2C7"))
    w.glow(c, 700, 930, 240, "#6FD2C7", 0.45)
    d.trough(c, 1160, 946, 420, 74, hx("#140E18"), water=hx("#6FD2C7", 0.5))


def bucket(c, t, x, top, bot, period=5.0):
    """A rope and a jar on it, going down and coming up again."""
    u = (t % period) / period
    y = bot if u < 0.45 else bot - (bot - top) * min(1.0, (u - 0.45) / 0.4)
    c.rect(x - 1.4, top, 2.8, y - top, hx("#3A2C3C"))
    d.jar(c, x, y, 46, hx("#241826"))
    return y, u


def s34(c, t):
    """Evening. The women come down to the well with jars and no idea."""
    wellside(c, t)
    crowd(c, [380, 520, 900, 1040], 972, hx("#140E18"), t)
    d.figure(c, 1440, 976, 470, hx("#140E18"), pose="carry", facing=-1, hair="hair")
    d.jar(c, 1400, 976 - 470 * 0.80, 40, hx("#140E18"), tilt=26)
    w.dust(c, t, 50, "#F6C9A8", 0.07, 200, 1800, 700, 1000, 6)


def s35(c, t):
    """And one girl comes last, because she always comes last."""
    wellside(c, t, dx=t * 3, palms=False)
    d.palm(c, 1720, 930, 620, hx("#221626"), lean=-0.18, phase=0.9)
    x = 1180 - t * 26
    d.figure(c, x, 968, 520, hx("#F6C9A8", 0.22), pose="carry", facing=-1,
             hair="hair", stride=t * 2.4)
    d.figure(c, x, 966, 520, hx("#140E18"), pose="carry", facing=-1,
             hair="hair", stride=t * 2.4)
    d.jar(c, x - 52, 966 - 416, 46, hx("#140E18"), tilt=24)
    w.dust(c, t, 46, "#F6C9A8", 0.07, 200, 1800, 700, 1000, 6)


def s36(c, t):
    """Her face, before anything happens to it."""
    c.rect(-40, -40, W + 80, H + 80, hx("#1C1420"))
    w.glow(c, 1460, 620, 900, "#F6C9A8", 0.7)
    head_close(c, 860, 470, 250, hx("#120C16"), facing=-1, tilt=-4, style="hair",
               rim=hx("#F6C9A8", 0.30), rim_dx=14, rim_dy=-10, shoulders=(310, 200))
    w.dust(c, t, 30, "#F6C9A8", 0.07, 500, 1500, 300, 900, 5)


def s37(c, t):
    """A stranger comes at her out of the dusk. She does not step back."""
    wellside(c, t, palms=False)
    x = 1220 - t * 6
    d.figure(c, x, 966, 540, hx("#140E18"), pose="carry", facing=-1, hair="hair")
    d.jar(c, x - 54, 966 - 432, 46, hx("#140E18"), tilt=24)
    d.figure(c, 560 + t * 4, 972, 600, hx("#140E18"), pose="stand", facing=1,
             tilt=4, hair="wrap", beard=True)
    w.dust(c, t, 40, "#F6C9A8", 0.06, 200, 1600, 700, 1000, 6)


def s38(c, t):
    """Let me drink a little water from your jar."""
    c.rect(-40, -40, W + 80, H + 80, hx("#1A1220"))
    w.glow(c, 1300, 560, 820, "#F6C9A8", 0.6)
    d.figure(c, 520, 1120, 900, hx("#120C16"), pose="reach", facing=1, tilt=8,
             hair="wrap", beard=True)
    w.dust(c, t, 24, "#F6C9A8", 0.06, 400, 1400, 400, 1000, 5)


def s39(c, t):
    """She does not think about it. She lowers the jar."""
    c.rect(-40, -40, W + 80, H + 80, hx("#1A1220"))
    w.glow(c, 1200, 520, 820, "#F6C9A8", 0.55)
    d.jar(c, 980, 520 + t * 3, 260, hx("#120C16"), tilt=38)
    d.limb(c, (700, 1100), (900, 640), 110, 84, hx("#120C16"))
    d.hand(c, 916, 620, 130, angle=-52, fill=hx("#120C16"), curl=0.6)
    c.poly([(1010, 560), (1036, 556), (1024, 700), (998, 700)], fill=hx("#BFF0E8", 0.35))
    w.dust(c, t, 20, "#F6C9A8", 0.06, 400, 1400, 400, 1000, 5)


def s40(c, t):
    """He drinks. Ten camels wait behind him and he forgets all of them."""
    c.rect(-40, -40, W + 80, H + 80, hx("#1C1420"))
    w.glow(c, 1420, 600, 900, "#F6C9A8", 0.7)
    head_close(c, 900, 520, 240, hx("#0C0A12"), facing=1, tilt=-26, beard=True,
               rim=hx("#F6C9A8", 0.26), rim_dx=-14, rim_dy=-8, shoulders=(320, 210))
    d.jar(c, 1150, 560, 150, hx("#0C0A12"), tilt=62)
    w.dust(c, t, 22, "#F6C9A8", 0.06, 500, 1500, 300, 900, 5)


def s41(c, t):
    """I will draw water for your camels too, until they have had enough."""
    wellside(c, t, palms=False)
    d.palm(c, 1760, 930, 640, hx("#221626"), lean=-0.18, phase=0.9)
    d.figure(c, 820, 966, 520, hx("#140E18"), pose="point", facing=-1, hair="hair")
    d.jar(c, 770, 966 - 420, 44, hx("#140E18"), tilt=24)
    for i in range(4):
        d.camel(c, 280 + i * 90, 1000 - i * 6, 210 + (i % 2) * 20, hx("#241826"),
                phase=i * 1.1, load=True)
    w.dust(c, t, 40, "#F6C9A8", 0.06, 200, 1600, 700, 1000, 6)


def s42(c, t):
    """Then she ran. Again and again. Nobody had asked her to."""
    wellside(c, t, dx=t * 6)
    x = 420 + (t * 150) % 1100
    d.figure(c, x, 972, 480, hx("#140E18"), pose="run", facing=-1, hair="hair",
             stride=t * 9)
    w.ground_shadow(c, x, 976, 130, 0.25)
    w.dust(c, t, 90, "#F6C9A8", 0.09, 200, 1800, 760, 1000, 7)


def s43(c, t):
    """The water. The well did not run dry. That is the whole miracle."""
    wellside(c, t, palms=False)
    for i in range(3):
        y, u = bucket(c, t + i * 1.6, 690 + i * 8, 520, 930, period=4.8)
        if u > 0.86:
            c.poly([(696 + i * 8, y + 20), (712 + i * 8, y + 18),
                    (740, 950), (704, 950)], fill=hx("#BFF0E8", 0.30))
    c.rect(-40, 900, W + 80, 200, hx("#0E0A12"))
    d.trough(c, 1160, 966, 460, 84, hx("#140E18"), water=hx("#6FD2C7", 0.65))
    for i in range(9):
        yy = 906 + (i * 13) % 40
        c.rect(950 + (i * 137) % 420, yy, 70, 2, hx("#C6F5EE", 0.25))
    w.glow(c, 1160, 940, 300, "#6FD2C7", 0.5)
    w.dust(c, t, 40, "#C6F5EE", 0.07, 400, 1600, 700, 1000, 6)


def s44(c, t):
    """Ten camels. Two hundred litres. She kept going back down."""
    desert(c, "well", y=760, dx=t * 2, amp=18, seed=3.2)
    d.trough(c, 980, 900, 1300, 70, hx("#140E18"), water=hx("#6FD2C7", 0.5))
    for i, (x, s) in enumerate(((240, 300), (520, 280), (820, 310), (1120, 285),
                                (1420, 300), (1700, 285))):
        d.camel(c, x, 986, s, hx("#140E18"), phase=i * 0.9)
        d.limb(c, (x - 30, 986 - s * 0.62), (x + 30, 900), s * 0.07, s * 0.05,
               hx("#140E18"))
    d.figure(c, 660, 960, 460, hx("#140E18"), pose="pour", facing=-1, hair="hair")
    w.dust(c, t, 50, "#F6C9A8", 0.06, 200, 1800, 700, 1000, 6)


def s45(c, t):
    """Close on him. He says nothing. He only watches."""
    c.rect(-40, -40, W + 80, H + 80, hx("#090812"))
    w.glow(c, 1420, 520, 980, "#6FD2C7", 0.8)
    w.glow(c, 300, 980, 760, "#3E3558", 1.0)
    c.ellipse(950, 1190, 640, 430, fill=hx("#050408"))
    d.limb(c, (958, 700), (984, 1010), 96, 138, hx("#050408"))
    head_close(c, 968, 596, 246, hx("#050408"), facing=-1, tilt=6, beard=True,
               rim=hx("#3FA89F", 0.34), rim_dx=14, rim_dy=-10, neck=None)
    w.dust(c, t, 40, "#B8F2EA", 0.10, 500, 1800, 300, 1000, 9)


def s46(c, t):
    """A half-shekel of gold weighed more than she had ever held."""
    c.rect(-40, -40, W + 80, H + 80, hx("#0B0910"))
    w.glow(c, 960, 560, 700, "#F0C45C", 0.55)
    d.limb(c, (300, 1080), (760, 720), 130, 96, hx("#08060C"))
    d.hand(c, 800, 700, 200, angle=-30, fill=hx("#08060C"), curl=0.42)
    for i in range(3):
        d.bracelet(c, 900 + i * 54, 660 - i * 10, 34, t * 1.3 + i, "#C9A227", "#FFF0B0")
    d.bracelet(c, 1060, 720, 30, t * 0.9, "#C9A227", "#FFF0B0")
    d.earring(c, 1160, 700, 20, "#C9A227")
    w.dust(c, t, 26, "#F0C45C", 0.10, 600, 1400, 500, 900, 5)


def s47(c, t):
    """She looks at what is in her hands and cannot make it mean anything yet."""
    c.rect(-40, -40, W + 80, H + 80, hx("#120C16"))
    w.glow(c, 1420, 560, 860, "#F6C9A8", 0.55)
    head_close(c, 880, 470, 250, hx("#0C0810"), facing=1, tilt=-8, style="hair",
               rim=hx("#F6C9A8", 0.26), rim_dx=-12, rim_dy=-10, shoulders=(300, 190))
    d.bracelet(c, 700, 830, 40, t, "#C9A227", "#FFF0B0")
    w.dust(c, t, 22, "#F6C9A8", 0.06, 500, 1500, 300, 900, 5)


def s48(c, t):
    """And then she ran home, with gold on her arms."""
    desert(c, "well", y=800, dx=t * 5, amp=20, seed=2.7)
    x = 1500 - (t * 190) % 1500
    d.figure(c, x, 962, 470, hx("#140E18"), pose="run", facing=-1, hair="hair",
             stride=t * 11)
    w.ground_shadow(c, x, 966, 120, 0.25)
    if t > 1.4:
        for i in range(3):
            c.circle(x - 40 + i * 22, 620 + i * 30, 4, hx("#C9A227", 0.55))
    w.dust(c, t, 80, "#F6C9A8", 0.08, 200, 1800, 760, 1000, 7)


def s49(c, t):
    """Her brother sees the gold before he sees her face."""
    c.rect(-40, -40, W + 80, H + 80, hx("#0B0910"))
    w.glow(c, 1200, 620, 820, "#F0C45C", 0.5)
    head_close(c, 900, 480, 250, hx("#08060C"), facing=-1, tilt=-6, beard=True,
               rim=hx("#F0C45C", 0.30), rim_dx=12, rim_dy=-10, shoulders=(300, 190))
    d.bracelet(c, 700, 800, 36, t * 1.4, "#C9A227", "#FFF0B0")
    w.dust(c, t, 24, "#F0C45C", 0.08, 500, 1500, 300, 900, 5)


def s50(c, t):
    """He ran. The text says he ran."""
    desert(c, "well", y=800, dx=t * 6, amp=20, seed=4.9)
    x = 300 + (t * 210) % 1200
    d.figure(c, x, 966, 500, hx("#140E18"), pose="run", facing=1, beard=True,
             stride=t * 11, hair="wrap")
    w.ground_shadow(c, x, 970, 130, 0.25)
    w.dust(c, t, 90, "#F6C9A8", 0.08, 200, 1800, 760, 1000, 7)


def s51(c, t):
    """Come in, you who are blessed by the LORD."""
    room(c, "house", light=(1240, 660), r=780, floor=1010, strength=0.8)
    doorway(c, 1400, 1010, 340, 760, "#F2B45E", spill=0.8)
    d.figure(c, 900, 1014, 700, hx("#06060A"), pose="open", facing=-1, tilt=-6,
             beard=True)
    d.figure(c, 1560, 1014, 640, hx("#06060A"), pose="stand", facing=-1, tilt=8,
             hair="wrap", beard=True)
    w.dust(c, t, 20, "#F2B45E", 0.06, 600, 1500, 500, 1000, 4)


def s52(c, t):
    """A table, and straw for the camels, and too much food for one stranger."""
    room(c, "house", light=(960, 700), r=860, floor=980, strength=0.75, hang=False)
    c.ellipse(960, 960, 520, 70, hx("#0A0810"))
    for i in range(6):
        c.ellipse(760 + i * 80, 930, 34, 12, hx("#161018"))
    for i in range(3):
        d.lamp(c, 760 + i * 200, 900, 34, hx("#08060C"), flame=hx("#FFD494"))
        w.glow(c, 760 + i * 200, 840, 200, "#FFD494", 0.35)
    w.dust(c, t, 20, "#F2B45E", 0.06, 600, 1400, 600, 1000, 4)


def s53(c, t):
    """Outside, the camels are fed before the men are."""
    room(c, "night", light=(700, 760), r=820, floor=1000, strength=0.35, hang=False)
    torch(c, 1400, 560, 40, t)
    for i, (x, s) in enumerate(((520, 330), (860, 310), (1180, 330))):
        d.camel(c, x, 1006, s, hx("#050408"), phase=i * 1.2, load=False)
    c.rect(300, 990, 500, 26, hx("#0A0705"))
    for i in range(7):
        c.line((320 + i * 70, 992), (352 + i * 70, 966), hx("#0A0705"), 3)
    d.man(c, 1560, 1014, 520, hx("#050408"), pose="bow", facing=-1, tilt=-10)
    w.dust(c, t, 26, "#F0A050", 0.07, 300, 1700, 520, 1000, 5)


def s54(c, t):
    """I will not eat until I have told you what I have to say."""
    room(c, "house", light=(1300, 640), r=800, floor=1014, strength=0.8)
    d.lamp(c, 1340, 1010, 64, hx("#08060C"), flame=hx("#FFD494"))
    w.glow(c, 1340, 760, 240, "#FFD494", 0.6)
    d.figure(c, 780, 1014, 860, hx("#06060A"), pose="raise", facing=1, tilt=-4,
             hair="wrap", beard=True)
    d.figure(c, 1500, 1014, 760, hx("#0A0810"), pose="stand", facing=-1, tilt=8,
             beard=True)
    w.dust(c, t, 22, "#F2B45E", 0.06, 600, 1500, 500, 1000, 4)


def s55(c, t):
    """So he told it. The oath, the road, the girl at the well."""
    room(c, "house", light=(1000, 660), r=820, floor=1014, strength=0.7)
    d.figure(c, 700, 1014, 840, hx("#06060A"), pose="open", facing=1, tilt=-4,
             hair="wrap", beard=True)
    d.figure(c, 1200, 1014, 780, hx("#0A0810"), pose="stand", facing=-1, tilt=6,
             beard=True)
    d.figure(c, 1560, 1014, 740, hx("#0A0810"), pose="stand", facing=-1, tilt=10,
             beard=True)
    w.dust(c, t, 22, "#F2B45E", 0.06, 600, 1600, 500, 1000, 4)


def s56(c, t):
    """And he put it on the table. Silver, and gold, and clothes."""
    c.rect(-40, -40, W + 80, H + 80, hx("#0A0810"))
    w.glow(c, 960, 620, 760, "#F0C45C", 0.5)
    c.rect(400, 840, 1120, 40, hx("#07060A"))
    for i in range(5):
        d.sack(c, 520 + i * 150, 840, 120, 90 + (i % 3) * 30, hx("#12101A"))
    for i in range(4):
        d.bracelet(c, 620 + i * 46, 760, 24, t + i * 0.7, "#C9A227", "#FFF0B0")
    for i in range(3):
        d.earring(c, 1000 + i * 50, 764, 16, "#C9A227")
    c.poly([(1200, 838), (1330, 812), (1350, 838)], fill=hx("#BFC4D8", 0.5))
    w.dust(c, t, 20, "#F0C45C", 0.08, 500, 1500, 600, 900, 4)


def s57(c, t):
    """Her brother is doing arithmetic behind his eyes."""
    c.rect(-40, -40, W + 80, H + 80, hx("#0A0810"))
    w.glow(c, 1200, 640, 780, "#F0C45C", 0.45)
    head_close(c, 900, 470, 246, hx("#08060C"), facing=1, tilt=4, beard=True,
               rim=hx("#F0C45C", 0.28), rim_dx=-12, rim_dy=-8, shoulders=(300, 195))
    w.dust(c, t, 20, "#F0C45C", 0.06, 500, 1500, 300, 900, 4)


def s58(c, t):
    """This thing has come from the LORD. We cannot say anything to it."""
    room(c, "house", light=(900, 640), r=780, floor=1014, strength=0.6)
    d.figure(c, 960, 1014, 820, hx("#06060A"), pose="stand", facing=1, tilt=10,
             hair="wrap", beard=True)
    w.dust(c, t, 20, "#F2B45E", 0.06, 600, 1500, 500, 1000, 4)


def s59(c, t):
    """Then the servant bowed his head to the ground."""
    room(c, "house", light=(1100, 620), r=800, floor=1014, strength=0.75)
    d.figure(c, 900, 1014, 780, hx("#06060A"), pose="bow", facing=1, tilt=-24,
             hair="wrap", beard=True)
    w.dust(c, t, 20, "#F2B45E", 0.06, 600, 1500, 500, 1000, 4)


def s60(c, t):
    """And he gave her things she had no words for."""
    c.rect(-40, -40, W + 80, H + 80, hx("#0B0910"))
    w.glow(c, 980, 560, 760, "#F0C45C", 0.5)
    d.limb(c, (300, 1120), (700, 760), 120, 92, hx("#08060C"))
    d.hand(c, 730, 740, 190, angle=-22, fill=hx("#08060C"), curl=0.3)
    d.necklace(c, 980, 620, 90, "#C9A227")
    d.bracelet(c, 700, 760, 34, t * 1.2, "#C9A227", "#FFF0B0")
    d.earring(c, 1120, 660, 18, "#C9A227")
    w.dust(c, t, 20, "#F0C45C", 0.08, 600, 1400, 500, 900, 4)


def s61(c, t):
    """In the morning: send me away, that I may go to my master."""
    room(c, "dawn", light=(1400, 720), r=900, floor=1014, strength=0.5, hang=False)
    doorway(c, 1400, 1014, 400, 880, "#FFC89A", spill=1.0)
    d.figure(c, 800, 1014, 840, hx("#0A0810"), pose="stand", facing=1, tilt=4,
             hair="wrap", beard=True)
    w.dust(c, t, 26, "#FFC89A", 0.07, 500, 1700, 400, 1000, 5)


def s62(c, t):
    """Let the girl stay with us ten days. Then she can go."""
    room(c, "house", light=(1000, 660), r=800, floor=1014, strength=0.7)
    d.figure(c, 700, 1014, 780, hx("#06060A"), pose="stand", facing=1, tilt=6,
             hair="wrap", beard=True)
    d.figure(c, 1160, 1014, 760, hx("#06060A"), pose="open", facing=-1, tilt=-4,
             hair="cloth")
    w.dust(c, t, 22, "#F2B45E", 0.06, 600, 1500, 500, 1000, 4)


def s63(c, t):
    """Do not hinder me, since the LORD has prospered my way."""
    room(c, "house", light=(1250, 640), r=760, floor=1050, strength=0.75, hang=False)
    d.figure(c, 700, 1060, 860, hx("#06060A"), pose="raise", facing=1, tilt=-6,
             hair="wrap", beard=True)
    d.figure(c, 1360, 1060, 720, hx("#0A0810"), pose="stand", facing=-1, tilt=10)
    w.dust(c, t, 20, "#F2B45E", 0.06, 600, 1500, 500, 1000, 4)


def s64(c, t):
    """So they called her, and asked her, in front of everyone."""
    room(c, "house", light=(1250, 660), r=820, floor=1014, strength=0.7, hang=False)
    doorway(c, 1520, 1014, 420, 820, "#F2B45E", spill=0.9)
    d.figure(c, 760, 1014, 740, hx("#06060A"), pose="stand", facing=1, tilt=6,
             hair="wrap", beard=True)
    d.figure(c, 1080, 1014, 700, hx("#06060A"), pose="stand", facing=1, tilt=8,
             hair="cloth")
    d.figure(c, 1560, 1014, 700, hx("#06060A"), pose="stand", facing=-1, tilt=-6,
             hair="hair")
    w.dust(c, t, 22, "#F2B45E", 0.06, 600, 1600, 500, 1000, 4)


# --------------------------------------------------------------------------
# timeline — (duration, palette, shot, camera, sound beds, one-shot events)
# --------------------------------------------------------------------------

N = cam(1.0, 1.05)
PLAN = [
    (14, "night", s01, cam(1.0, 1.06), {"wind": .55, "night": .25}, [("bell", 1.4, .5)]),
    (9, "dawn", s02, cam(1.04, 1.0, (0, 0), (0, -14)), {"wind": .4}, []),
    (20, "dawn", s03, cam(1.02, 1.06, (0, 0), (-30, 0)), {"wind": .5, "crowd_low": .18}, [("bell", .6, .25)]),
    (17, "dawn", s04, cam(1.0, 1.03), {"wind": .32, "cloth": .45}, []),
    (20, "dawn", s05, cam(1.02, 1.0, (40, 0), (0, 0)), {"wind": .6, "grain": .3}, []),
    (15, "dawn", s06, cam(1.0, 1.04), {"wind": .32}, []),
    (18, "oath", s07, cam(1.0, 1.05), {"room": .4, "fire": .3}, []),
    (22, "oath", s08, cam(1.03, 1.0, (0, 0), (-20, 0)), {"room": .4, "fire": .3}, [("step", 3.0, .4)]),
    (15, "oath", s09, cam(1.06, 1.0), {"room": .35, "fire": .22}, []),
    (22, "oath", s10, cam(1.0, 1.06), {"room": .35, "fire": .2}, [("cloth", 1.2, .4)]),
    (19, "oath", s11, cam(1.03, 1.02), {"room": .35}, []),
    (17, "oath", s12, cam(1.0, 1.04), {"room": .35}, []),
    (17, "oath", s13, cam(1.05, 1.0), {"room": .35, "swell": .55}, []),
    (14, "oath", s14, cam(1.0, 1.03), {"room": .3}, [("cloth", .4, .5), ("step", 6.0, .5)]),
    (20, "night", s15, cam(1.02, 1.06), {"night": .3, "camel": .5, "men": .25, "fire": .2}, [("saddle", 2.0, .4)]),
    (16, "house", s16, cam(1.0, 1.04), {"room": .35, "clink": .25}, [("clink", 3.0, .35)]),
    (14, "dawn", s17, cam(1.02, 1.0), {"camel": .5, "wind": .35, "men": .15}, [("grunt", 2.4, .4)]),
    (16, "night", s18, cam(1.0, 1.05), {"night": .3, "camel": .45, "men": .25}, [("saddle", 1.6, .4)]),
    (19, "dawn", s19, cam(1.03, 1.0, (0, 0), (-40, 0)), {"camel": .55, "wind": .35, "hooves": .3}, []),
    (16, "noon", s20, cam(1.0, 1.06), {"wind": .5, "camel": .35}, []),
    (18, "noon", s21, cam(1.02, 1.0, (30, 0), (0, 0)), {"wind": .6, "camel": .3}, []),
    (18, "noon", s22, cam(1.0, 1.05), {"wind": .5, "camel": .55, "men": .2}, []),
    (18, "noon", s23, cam(1.03, 1.0), {"men": .55, "wind": .4, "camel": .25}, []),
    (16, "noon", s24, cam(1.0, 1.04), {"water": .35, "men": .35, "camel": .3}, [("splash", 4.0, .4)]),
    (18, "noon", s25, cam(1.02, 1.0), {"water": .55, "camel": .4}, [("splash", 2.0, .35), ("splash", 8.0, .3)]),
    (20, "camp", s26, cam(1.0, 1.05), {"fire": .6, "men": .4, "night": .3}, []),
    (18, "camp", s27, cam(1.04, 1.0), {"fire": .45, "night": .4}, []),
    (14, "night", s28, cam(1.0, 1.03), {"night": .5, "wind": .25}, []),
    (18, "dawn", s29, cam(1.02, 1.0), {"wind": .4, "camel": .4, "men": .2}, [("grunt", 3.0, .3)]),
    (18, "storm", s30, cam(1.0, 1.06), {"storm": 1.0, "wind": .6}, [("roar", 1.0, .5)]),
    (16, "storm", s31, cam(1.02, 1.0), {"storm": .4, "wind": .5, "men": .2}, []),
    (20, "well", s32, cam(1.0, 1.05), {"wind": .4, "camel": .35, "crowd_low": .15}, [("bell", 6.0, .2)]),
    (18, "well", s33, cam(1.03, 1.0), {"camel": .45, "wind": .3, "men": .2}, [("grunt", 2.0, .35)]),
    (18, "well", s34, cam(1.02, 1.05, (0, 0), (-20, 0)), {"crowd": .5, "water": .3, "wind": .3}, [("splash", 3.0, .3)]),
    (16, "well", s35, cam(1.04, 1.0, (-30, 0), (0, 0)), {"crowd": .35, "wind": .3, "step": .3}, []),
    (14, "well", s36, cam(1.06, 1.0), {"crowd_low": .25, "wind": .25}, []),
    (18, "well", s37, cam(1.0, 1.05), {"crowd_low": .3, "wind": .3, "step": .3}, [("step", 6.0, .35)]),
    (16, "well", s38, cam(1.03, 1.0), {"wind": .25, "crowd_low": .2}, []),
    (12, "well", s39, cam(1.0, 1.04), {"water": .3, "wind": .2}, [("pour", 1.0, .5)]),
    (14, "well", s40, cam(1.04, 1.0), {"water": .35, "wind": .2}, [("gulp", 2.0, .4)]),
    (16, "well", s41, cam(1.0, 1.05), {"wind": .3, "camel": .3}, []),
    (16, "well", s42, cam(1.02, 1.0, (40, 0), (-40, 0)), {"water": .45, "step": .5, "wind": .3}, [("splash", 2.0, .4), ("splash", 7.0, .35)]),
    (22, "well", s43, cam(1.0, 1.06), {"water": .7, "pour": .4, "crowd_low": .2}, [("splash", 1.5, .45), ("splash", 9.0, .4), ("splash", 15.0, .35)]),
    (18, "well", s44, cam(1.03, 1.0), {"camel": .6, "water": .5}, [("slurp", 2.0, .35), ("slurp", 9.0, .3)]),
    (16, "well", s45, cam(1.05, 1.0), {"water": .3, "wind": .2}, []),
    (20, "well", s46, cam(1.0, 1.06), {"clink": .5, "wind": .2}, [("clink", 2.0, .6), ("clink", 6.0, .4), ("clink", 11.0, .5)]),
    (16, "well", s47, cam(1.04, 1.0), {"wind": .2, "clink": .2}, []),
    (12, "well", s48, cam(1.0, 1.05, (0, 0), (-60, 0)), {"step": .6, "wind": .35}, []),
    (14, "house", s49, cam(1.06, 1.0), {"room": .35, "clink": .3}, [("clink", 2.0, .5)]),
    (14, "well", s50, cam(1.02, 1.0, (40, 0), (-40, 0)), {"step": .6, "wind": .35}, []),
    (16, "house", s51, cam(1.0, 1.05), {"room": .4, "door": .25, "crowd_low": .2}, [("door", 1.0, .5)]),
    (16, "house", s52, cam(1.03, 1.0), {"room": .45, "fire": .25, "crowd_low": .25}, [("clink", 4.0, .2)]),
    (14, "night", s53, cam(1.02, 1.0), {"night": .35, "camel": .4, "fire": .2}, [("straw", 3.0, .3)]),
    (18, "house", s54, cam(1.0, 1.06), {"room": .45, "fire": .25}, []),
    (20, "house", s55, cam(1.03, 1.0), {"room": .45, "crowd_low": .3}, []),
    (16, "house", s56, cam(1.02, 1.0), {"room": .35, "clink": .35}, [("clink", 3.0, .4), ("clink", 9.0, .3)]),
    (18, "house", s57, cam(1.05, 1.0), {"room": .3, "crowd_low": .2}, []),
    (14, "house", s58, cam(1.03, 1.0), {"room": .4}, []),
    (12, "house", s59, cam(1.0, 1.06), {"room": .4, "cloth": .3}, [("cloth", 1.0, .4)]),
    (18, "house", s60, cam(1.02, 1.0), {"room": .35, "clink": .4}, [("clink", 2.0, .5), ("clink", 8.0, .4)]),
    (14, "dawn", s61, cam(1.0, 1.05), {"room": .3, "wind": .25, "birds": .2}, []),
    (16, "house", s62, cam(1.03, 1.0), {"room": .4, "crowd_low": .25}, []),
    (12, "house", s63, cam(1.0, 1.06), {"room": .4}, []),
    (16, "house", s64, cam(1.02, 1.0), {"room": .4, "crowd_low": .3}, []),
    (16, "house", s65, cam(1.0, 1.06), {"room": .3, "swell": .6}, [("bell", 8.0, .3)]),
    (14, "dawn", s66, cam(1.04, 1.0), {"room": .25, "wind": .25}, []),
    (18, "dawn", s67, cam(1.02, 1.0), {"camel": .4, "wind": .35, "crowd_low": .3, "birds": .2}, []),
    (16, "well", s68, cam(1.0, 1.05), {"camel": .5, "wind": .4}, []),
    (16, "camp", s69, cam(1.03, 1.0), {"fire": .5, "night": .4}, []),
    (18, "field", s70, cam(1.02, 1.0, (30, 0), (0, 0)), {"wind": .5, "grain": .35, "birds": .15}, []),
    (14, "field", s71, cam(1.0, 1.05), {"wind": .4, "camel": .25, "grain": .3}, []),
    (16, "field", s72, cam(1.03, 1.0), {"wind": .4, "cloth": .4, "grain": .3}, [("cloth", 2.0, .45)]),
    (16, "field", s73, cam(1.0, 1.04), {"wind": .45, "grain": .4, "step": .3}, []),
    (14, "field", s74, cam(1.02, 1.0), {"wind": .4, "swell": .55}, []),
    (18, "field", s75, cam(1.0, 1.03), {"wind": .3, "night": .2, "swell": .5}, []),
]


# the voice-over, one line per shot (None = let the picture speak)
TEXTS = [
    "Before the story everyone remembers, there is a funeral.",
    None,
    "Sarah is dead. Abraham buys a field and a cave and buries her in it, and pays "
    "the full price in front of witnesses so that no one can ever take it back.",
    "Her tent stays standing. Nobody sleeps in it.",
    "And Isaac goes out into the open country to grieve, because the house is too quiet.",
    None,
    "Abraham is a hundred and forty years old. He has everything a man can be given, "
    "except the one thing he was promised.",
    "So he calls the oldest servant of his house, the man who rules over all that he "
    "has, and asks him to swear.",
    None,
    "Put your hand under my thigh, he says, and swear by the God of heaven and earth.",
    "Do not take my son back to that country. Not for anything.",
    "And the servant says the honest thing: suppose the woman will not follow me?",
    "And Abraham says: the Lord, who took me from my father's house, will send his "
    "angel before you.",
    "Then the old man lets go, and the whole promise walks out of the tent carried by "
    "a man the story never names.",
    "They load ten camels with everything a boy might need to be believed.",
    "Silver, and gold, and garments, and jewellery that had never been worn.",
    "He counts the camels twice. Ten. He has never been given this much to lose.",
    "They mount before the light, with torches, and nobody says anything brave.",
    "Out through the gate while the town is still asleep.",
    "By noon they are four specks and a line of dust.",
    "He looks back once. The town is already a rumour.",
    "Heat. Nothing but heat, and the sound the camels make, and men talking about "
    "nothing the way men do on a long road.",
    "They have done this before. He has not.",
    "A waterhole at midday, and everyone's temper improves at once.",
    "Ten camels drink two hundred litres. He watches the trough go down and does the "
    "arithmetic in his head.",
    "The first night out, round a fire, among men who are paid to be here.",
    "He gets up while they sleep, and prays about something small. Give me a sign.",
    "The sky turns over him. He is still there.",
    "Dawn. Camels complain. Men pray facing the same way he is.",
    "Then the north wind brings a wall of dust, and for an hour they cannot see the "
    "camel in front of them.",
    "Afterwards nobody says anything for a long time.",
    "Mountains first, then a wall, then a town he has never seen.",
    "The camels kneel. He goes to find the well, and the girl he has been sent for.",
    "Evening. The women come down with jars, and no idea that a stranger is watching.",
    "And one girl comes last, because she always comes last.",
    None,
    "A stranger steps out of the dusk and asks her for water. She does not step back.",
    "Let me drink a little water from your jar.",
    "She does not think about it. She lowers the jar.",
    "He drinks. Ten camels wait behind him and he forgets all of them.",
    "Then she says it: I will draw water for your camels too, until they have had "
    "enough.",
    "And she runs. Again and again. Nobody had asked her to.",
    "The well did not run dry. That is the whole miracle, and the text gives it one line.",
    "Ten camels. Two hundred litres. She kept going back down.",
    "He says nothing. He only watches, to know whether the Lord has prospered his way.",
    "Then he takes out a gold ring and two bracelets, half a shekel of gold, and puts "
    "them on her arms.",
    "She looks at what is in her hands and cannot make it mean anything yet.",
    "And she runs home, with gold on her arms, and does not know why.",
    "Her brother Laban sees the gold before he sees her face.",
    "The text says he ran.",
    "Come in, you who are blessed by the Lord. Why are you standing outside?",
    "There is a table, and straw for the camels, and far too much food for one stranger.",
    "Outside, the camels are fed before the men are.",
    "I will not eat, he says, until I have told you what I have to say.",
    "So he tells it: the oath, the road, the sign at the well, the girl who said yes "
    "before she was asked.",
    "And he puts it on the table. Silver, and gold, and clothes.",
    "Her brother is doing arithmetic behind his eyes.",
    "And Bethuel says the only true thing anyone says all night: this has come from "
    "the Lord. We cannot speak against it.",
    "Then the servant bows his head to the ground.",
    "And he gives her things she has no words for, and gives her mother and her "
    "brother precious things too.",
    "In the morning: send me away, that I may go to my master.",
    "Let the girl stay with us ten days, they say. Then she can go.",
    "Do not hinder me, since the Lord has prospered my way.",
    "So they call her, in front of everyone, and ask her the only question that matters.",
    "I will go.",
    "Her mother puts her hand on the door frame and says nothing at all.",
    "They bless her with the only future they have: be the mother of thousands.",
    "South. The same road. She is not the same person on it.",
    "At night she asks the servant what her husband is like, and he tells her the "
    "truth, which is that he is kind and sad.",
    "Isaac had gone out into the field at evening to think about his mother.",
    "He lifted up his eyes and saw camels coming.",
    "She saw him, and took her veil, and covered herself.",
    "And he came across the field, and did not run.",
    "Neither of them said anything for a while.",
    "And he loved her. And Isaac was comforted, after his mother's death.",
]


def build_scenes():
    out, t = [], 0.0
    for dur, act, fn, c, snd, ev in PLAN:
        out.append(Shot(t, dur, act, fn, c, fade_in=1.0 if t == 0 else 0.6,
                        fade_out=0.6, snd=snd, ev=ev))
        t += dur - 0.35
    return out


def total():
    return sum(p[0] for p in PLAN) - 0.35 * (len(PLAN) - 1)


def narration():
    """Cue list derived from the same timeline the picture uses."""
    out, t = [], 0.0
    for i, (dur, *_rest) in enumerate(PLAN):
        text = TEXTS[i] if i < len(TEXTS) else None
        if text:
            out.append((t + 1.0, t + dur - 0.5, text))
        t += dur - 0.35
    return out


NARRATION = narration()
