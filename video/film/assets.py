"""Export every character, prop and background as a transparent PNG, plus a
model sheet and a palette card. These are the assets you'd hand to an animator
or import into Blender / OpenToonz / After Effects.
"""

from __future__ import annotations

import os

from PIL import Image, ImageDraw

import design as d
import engine as e
import theme as th
import world as w
from engine import hx

W, H = e.W, e.H


def _canvas(ss=2):
    img = Image.new("RGBA", (W * ss, H * ss), (0, 0, 0, 0))
    return img, e.Canvas(img, ss)


def _save(img, path, ss):
    if ss != 1:
        img = img.resize((W, H), e.LANCZOS)
    img.save(path)


def character(path, fn, height=900, ground=1000, box=(0, 0, W, H), ss=2):
    img, c = _canvas(ss)
    fn(c)
    _save(img.crop([v * ss for v in box]), path, ss)


def export_characters(out):
    folder = os.path.join(out, "assets", "characters")
    os.makedirs(folder, exist_ok=True)
    ink = hx("#0B0806")

    specs = {
        "rebecca_carry": lambda c: d.figure(c, 960, 1000, 900, ink, pose="carry",
                                            hair="hair"),
        "rebecca_stand": lambda c: d.figure(c, 960, 1000, 900, ink, pose="stand",
                                            hair="hair"),
        "rebecca_pour": lambda c: d.figure(c, 960, 1000, 900, ink, pose="pour",
                                           hair="hair", lean=6, tilt=10),
        "rebecca_veiled": lambda c: _veiled(c, 960, 1000, 900),
        "servant_stand": lambda c: d.figure(c, 960, 1000, 900, ink, pose="stand",
                                            hair="wrap", beard=True, hem_w=0.88,
                                            feet=True),
        "servant_reach": lambda c: d.figure(c, 960, 1000, 900, ink, pose="reach",
                                            hair="wrap", beard=True, hem_w=0.88,
                                            feet=True),
        "servant_kneel": lambda c: d.kneel(c, 960, 1010, 880, ink, facing=1,
                                           arms=((120, 30), (128, 36))),
        "servant_pray": lambda c: d.kneel(c, 960, 1010, 880, ink, facing=-1,
                                          tilt=-14, arms=((124, 36), (132, 42))),
        "abraham_bless": lambda c: d.figure(c, 960, 1000, 920, ink, pose="bless",
                                            hair="wrap", beard=True, tilt=6),
        "abraham_stand": lambda c: d.figure(c, 960, 1000, 920, ink, pose="stand",
                                            hair="wrap", beard=True),
        "isaac_field": lambda c: d.figure(c, 960, 1000, 900, ink, pose="stand",
                                          facing=-1, hair="wrap", tilt=-12, lean=-3),
        "mother_door": lambda c: d.figure(c, 960, 1000, 900, ink, pose="face",
                                          hair="cloth", tilt=-6),
        "laban_stand": lambda c: d.figure(c, 960, 1000, 900, ink, pose="stand",
                                          hair="wrap", beard=True, tilt=8),
    }
    for name, fn in specs.items():
        character(os.path.join(folder, f"{name}.png"), fn)

    # a pair of camels and the props
    folder = os.path.join(out, "assets", "props")
    os.makedirs(folder, exist_ok=True)

    def camel_fn(c):
        d.camel(c, 520, 900, 620, ink, phase=0.6, load=True)
    character(os.path.join(folder, "camel_laden.png"), camel_fn)

    def camel_pair(c):
        d.camel(c, 420, 880, 560, ink, phase=0.4)
        d.camel(c, 1240, 940, 420, ink, phase=2.2, load=True)
    character(os.path.join(folder, "camel_pair.png"), camel_pair)

    def jar_fn(c):
        d.jar(c, 960, 800, 420, ink)
    character(os.path.join(folder, "jar.png"), jar_fn)

    def well_fn(c):
        d.well(c, 960, 760, 420, hx("#0E0A12"), hx("#2E2334"), hx("#6FD2C7"))
    character(os.path.join(folder, "well.png"), well_fn)

    def palm_fn(c):
        d.palm(c, 960, 1080, 900, ink)
    character(os.path.join(folder, "palm.png"), palm_fn)

    def tent_fn(c):
        d.tent(c, 960, 900, 1100, 560, ink)
    character(os.path.join(folder, "tent.png"), tent_fn)

    def hands_fn(c):
        d.hand(c, 700, 560, 210, angle=-100, fill=ink, curl=0.5)
        d.hand(c, 1240, 640, 190, angle=70, fill=ink, curl=0.3)
    character(os.path.join(folder, "hands.png"), hands_fn)


def _veiled(c, x, y, h):
    ink = hx("#0B0806")
    j = d.figure(c, x, y, h, ink, pose="stand", hair="hair", tilt=4)
    hxp, hyp = j["head"]
    r = 0.070 * h
    c.poly([(hxp + r * 0.10, hyp - r * 1.15), (hxp + r * 1.40, hyp - r * 0.25),
            (hxp + r * 1.40, hyp + r * 0.85), (hxp + r * 0.55, hyp + r * 1.75),
            (hxp - r * 1.05, hyp + r * 1.55), (hxp - r * 1.25, hyp - r * 0.05),
            (hxp - r * 0.55, hyp - r * 1.25)], fill=ink)


def export_backgrounds(out):
    folder = os.path.join(out, "assets", "backgrounds")
    os.makedirs(folder, exist_ok=True)
    for act in d.PALETTES:
        img = w.sky(act, 2)
        _save(img.copy(), os.path.join(folder, f"bg_{act}.png"), 2)


def export_palette(out):
    folder = os.path.join(out, "assets")
    os.makedirs(folder, exist_ok=True)
    pad, sw, sh = 40, 210, 92
    acts = list(d.PALETTES)
    img = Image.new("RGB", (pad * 2 + sw * len(acts), 560), (12, 12, 16))
    dr = ImageDraw.Draw(img)
    f = th.font(th.SANS_MED, 18, 1)
    for i, act in enumerate(acts):
        p = d.PALETTES[act]
        x = pad + i * sw
        dr.text((x, 26), act.upper(), font=f, fill=(235, 232, 225))
        for k, key in enumerate(("sky", "far", "mid", "near", "ink", "light", "accent")):
            v = p[key]
            if isinstance(v, tuple):
                continue
            y = 66 + k * sh
            dr.rectangle([x, y, x + sw - 24, y + 66], fill=tuple(
                int(v.lstrip("#")[j:j + 2], 16) for j in (0, 2, 4)))
            dr.text((x, y + 72), key, font=th.font(th.SANS, 15, 1), fill=(150, 150, 160))
    img.save(os.path.join(folder, "palette.png"))


def export_model_sheet(out):
    folder = os.path.join(out, "assets")
    os.makedirs(folder, exist_ok=True)
    sw, sh = 2500, 1900
    img = Image.new("RGB", (sw, sh), (222, 215, 201))
    dr = ImageDraw.Draw(img)
    dr.text((80, 56), "REBECCA THE BRIDE", font=th.font(th.DISPLAY_MED, 50, 1),
            fill=(26, 20, 18))
    dr.text((82, 120), "character model sheet  ·  paper-cut silhouette  ·  "
                       "all figures 6.7 heads tall  ·  1 unit = body height",
            font=th.font(th.SANS, 22, 1), fill=(96, 86, 78))
    ink = hx("#14100E")
    label = th.font(th.SANS_MED, 19, 1)
    ground = 1080

    def place(x, label_text, fn):
        tmp = Image.new("RGBA", (sw, sh), (0, 0, 0, 0))
        fn(e.Canvas(tmp, 1), x)
        img.paste(tmp, (0, 0), tmp)
        dr.text((x - dr.textlength(label_text, font=label) / 2, ground + 26),
                label_text, font=label, fill=(60, 52, 46))

    row = [
        ("ABRAHAM", lambda c, x: d.figure(c, x, ground, 800, ink, pose="bless",
                                          hair="wrap", beard=True, tilt=6,
                                          hem_w=0.88, feet=True)),
        ("THE SERVANT", lambda c, x: d.figure(c, x, ground, 800, ink, pose="stand",
                                              hair="wrap", beard=True, hem_w=0.88,
                                              feet=True)),
        ("REBECCA", lambda c, x: d.figure(c, x, ground, 800, ink, pose="carry",
                                          hair="hair")),
        ("REBECCA · VEILED", lambda c, x: _veiled(c, x, ground, 800)),
        ("ISAAC", lambda c, x: d.figure(c, x, ground, 800, ink, pose="stand",
                                        facing=-1, hair="wrap", tilt=-10, lean=-3,
                                        hem_w=0.88, feet=True)),
        ("THE MOTHER", lambda c, x: d.figure(c, x, ground, 800, ink, pose="face",
                                             hair="cloth", tilt=-6)),
        ("LABAN", lambda c, x: d.figure(c, x, ground, 800, ink, pose="stand",
                                        hair="wrap", beard=True, tilt=8, hem_w=0.88,
                                        feet=True)),
    ]
    for i, (name, fn) in enumerate(row):
        place(170 + i * 246, name, fn)

    place(2200, "CAMEL · LADEN",
          lambda c, x: d.camel(c, x, ground, 540, ink, phase=0.6, load=True))

    # second row: the kneeling pose, which sits much lower
    tmp = Image.new("RGBA", (sw, sh), (0, 0, 0, 0))
    d.kneel(e.Canvas(tmp, 1), 2200, 1800, 700, ink, facing=1,
            arms=((120, 30), (128, 36)))
    img.paste(tmp, (0, 0), tmp)
    nm = "SERVANT · KNEELING"
    dr.text((2200 - dr.textlength(nm, font=label) / 2, 1824), nm, font=label,
            fill=(60, 52, 46))

    notes = ["Far figures are drawn lighter, near figures near-black.",
             "Arms are two-bone chains: (upper°, fore°) from vertical.",
             "The head is a profile outline: brow, nose, lips, chin.",
             "Water is the only cool colour in the film.",
             "Every pose is a parameter set, so nothing is hand-traced."]
    for i, line in enumerate(notes):
        dr.text((1000, 1480 + i * 42), line, font=th.font(th.SANS, 20, 1),
                fill=(104, 94, 86))
    img.save(os.path.join(folder, "model_sheet.png"))


def dr_gray(img, ss):
    return e.Canvas(img, ss)


def export_all(out):
    export_characters(out)
    export_backgrounds(out)
    export_palette(out)
    export_model_sheet(out)
    print("assets written to", os.path.join(out, "assets"))
