"""The video itself. Edit copy, colours and timings here."""

from __future__ import annotations

import math

import engine as e
import theme as th
from engine import Canvas, Scene, fade, hx, prog, smooth
from engine import out_cubic, out_expo, out_back, out_quint, in_out_cubic, clamp

W, H = e.W, e.H

TOTAL = 33.0


# --------------------------------------------------------------------------
# shared pieces
# --------------------------------------------------------------------------

def kicker(c, x, y, label, ss, alpha=1.0, colour=th.LIME, dot=True):
    if dot:
        c.rect(x, y + 6, 9, 9, hx(colour, alpha))
        x += 24
    c.text(x, y, label.upper(), th.font(th.SANS_MED, th.T_KICKER, ss),
           hx(th.MUTED, alpha), tracking=3.2)


def ghost_numeral(c, right, y, text, ss, alpha=0.05):
    f = th.font(th.DISPLAY, th.T_HUGE, ss)
    c.text(right - c.tw(text, f), y, text, f, hx("#FFFFFF", alpha))


def card(c, x, y, w, h, ss, radius=22, fill=th.CARD, border=0.07):
    c.rect(x, y, w, h, hx(fill, 1.0), radius=radius)
    if border:
        c.rect(x + 0.5, y + 0.5, w - 1, h - 1, None, radius=radius)


def outlined_card(c, x, y, w, h, ss, radius=22, border=0.08, stroke=1.2):
    """Card with a hairline border drawn as a rounded outline."""
    c.d.rounded_rectangle(
        [c.s(x), c.s(y), c.s(x + w), c.s(y + h)],
        radius=c.s(radius),
        outline=hx("#FFFFFF", border),
        width=max(1, int(c.s(stroke))),
    )


def words_in(c, x, y, text, font, colour, t, t0, ss, step=0.045, dur=0.55,
             rise=30, alpha=1.0):
    """Staggered word-by-word rise. Returns total width."""
    space = c.tw(" ", font)
    pen = x
    for i, word in enumerate(text.split(" ")):
        p = prog(t, t0 + i * step, dur, out_cubic)
        c.text(pen, y + (1 - p) * rise, word, font, hx(colour, alpha * p))
        pen += c.tw(word, font) + space
    return pen - x


def fade_up(c, t, t0, dur=0.6, rise=22, ease=out_cubic):
    p = prog(t, t0, dur, ease)
    return p, (1 - p) * rise


def rail(c, global_t, ss):
    c.rect(0, H - 3, W, 3, hx("#FFFFFF", 0.06))
    c.rect(0, H - 3, W * clamp(global_t / TOTAL), 3, hx(th.LIME, 0.55))


# --------------------------------------------------------------------------
# 01 — title
# --------------------------------------------------------------------------

class Title(Scene):
    start, dur, fade_in, fade_out = 0.0, 5.4, 0.8, 0.45
    _bg = None

    def background(self, ss):
        if Title._bg is None or Title._bg.size[0] != W * ss:
            Title._bg = e.build_background(
                (11, 12, 17), (6, 7, 10),
                blobs=[(1660, 60, 1000, (201, 255, 77), 0.075),
                       (180, 1020, 900, (142, 124, 255), 0.06)],
                ss=ss, grid=False,
            )
        return Title._bg

    def draw(self, c, t):
        ss = c.ss
        disp = th.font(th.DISPLAY, th.T_H1, ss)

        # --- orbiting tick ring, right side
        ring_a = prog(t, 0.1, 1.1, smooth)
        cx, cy, rot = 1520, 372, -1.25 + t * 0.10
        c.circle(cx, cy, 196, outline=hx("#FFFFFF", 0.10 * ring_a), width=1.2)
        for i in range(84):
            a = rot + i * 2 * math.pi / 84
            major = i % 7 == 0
            r0 = 214 if major else 226
            r1 = 246 if major else 238
            col = hx(th.LIME, (0.75 if major else 0.16) * ring_a)
            c.line((cx + math.cos(a) * r0, cy + math.sin(a) * r0),
                   (cx + math.cos(a) * r1, cy + math.sin(a) * r1), col,
                   3 if major else 1.4)
        sweep = prog(t, 0.7, 1.6, out_cubic)
        if sweep > 0:
            c.arc(cx, cy, 196, -90, -90 + 360 * sweep, hx(th.LIME, 0.85 * ring_a), 3)
        if ring_a > 0:
            oa = -1.9 + t * 0.55
            c.circle(cx + math.cos(oa) * 196, cy + math.sin(oa) * 196, 7, hx(th.LIME, ring_a))

        # --- kicker
        ka, kr = fade_up(c, t, 0.25, 0.7, 18)
        kicker(c, th.MARGIN, 318 + kr, "a four-step walkthrough", ss, alpha=ka)

        # --- headline
        l1 = prog(t, 0.5, 0.5, out_cubic)
        words_in(c, th.MARGIN, 368, "Animated video,", disp, th.TEXT, t, 0.5, ss, rise=36)
        words_in(c, th.MARGIN, 372 + th.T_H1 * 1.08, "made with code.", disp, th.TEXT,
                 t, 0.72, ss, rise=36)

        # --- accent rule
        rw = prog(t, 1.55, 0.65, out_expo)
        c.rect(th.MARGIN, 372 + th.T_H1 * 2.16 + 12, 268 * rw, 6, hx(th.LIME))

        # --- subhead
        body = th.font(th.SANS, th.T_BODY, ss)
        sub = ["No timeline app, no render farm — just a script that draws",
               "every frame, so a re-render is always identical."]
        for i, line in enumerate(sub):
            p, dy = fade_up(c, t, 1.85 + i * 0.12, 0.7, 16)
            c.text(th.MARGIN, 372 + th.T_H1 * 2.16 + 68 + i * 47 + dy,
                   line, body, hx(th.BODY, p))

        # --- footer
        p, dy = fade_up(c, t, 2.5, 0.7, 12)
        c.text(th.MARGIN, 968 + dy, "1920 × 1080", th.font(th.SANS_MED, 20, ss),
               hx(th.MUTED, p), tracking=2.2)
        c.text(th.MARGIN + 152, 968 + dy, "·", th.font(th.SANS_MED, 20, ss), hx(th.DIM, p))
        c.text(th.MARGIN + 176, 968 + dy, "30 FPS", th.font(th.SANS_MED, 20, ss),
               hx(th.MUTED, p), tracking=2.2)
        c.text(th.MARGIN + 286, 968 + dy, "·", th.font(th.SANS_MED, 20, ss), hx(th.DIM, p))
        c.text(th.MARGIN + 310, 968 + dy, "H.264", th.font(th.SANS_MED, 20, ss),
               hx(th.MUTED, p), tracking=2.2)

        rail(c, self.start + t, ss)


# --------------------------------------------------------------------------
# 02 — script
# --------------------------------------------------------------------------

class Script(Scene):
    start, dur, fade_in, fade_out = 5.2, 6.6, 0.4, 0.4
    _bg = None

    def background(self, ss):
        if Script._bg is None or Script._bg.size[0] != W * ss:
            Script._bg = e.build_background(
                (10, 11, 16), (6, 7, 10),
                blobs=[(1900, 300, 820, (201, 255, 77), 0.05)],
                ss=ss,
            )
        return Script._bg

    def draw(self, c, t):
        ss = c.ss
        ghost_numeral(c, W - th.MARGIN, 96, "01", ss, 0.045)

        p, dy = fade_up(c, t, 0.1, 0.6, 16)
        kicker(c, th.MARGIN, 186 + dy, "step 01 — script", ss, alpha=p)

        h = th.font(th.DISPLAY, th.T_H2, ss)
        words_in(c, th.MARGIN - 2, 232, "Write what you'll say.", h, th.TEXT, t, 0.22, ss,
                 step=0.035, rise=26)

        body = th.font(th.SANS, th.T_BODY, ss)
        lines = c.wrap("One sentence per beat, six to eight seconds each. Read it aloud, "
                       "and cut whatever you stumble on.", body, 950)
        for i, line in enumerate(lines):
            q, d2 = fade_up(c, t, 0.6 + i * 0.09, 0.65, 14)
            c.text(th.MARGIN, 372 + i * 46 + d2, line, body, hx(th.BODY, q))

        # ---- script rows
        rows = [
            ("0:00–0:06", "You don't need a generator to make animation."),
            ("0:06–0:13", "You need a script, some frames, and timing."),
            ("0:13–0:20", "Read it aloud once. Cut what you stumble on."),
        ]
        cx, cy, cw, chh = th.MARGIN, 512, 1210, 392
        ca = prog(t, 0.55, 0.7, out_cubic)
        c.rect(cx, cy + (1 - ca) * 26, cw, chh, hx(th.CARD), radius=22)
        outlined_card(c, cx, cy + (1 - ca) * 26, cw, chh, ss, border=0.075 * ca)

        for i, (stamp, text) in enumerate(rows):
            t0 = 1.0 + i * 0.22
            p = prog(t, t0, 0.6, out_cubic)
            y = cy + 52 + i * 118 + (1 - p) * 18
            if i:
                sep = prog(t, t0 - 0.05, 0.4)
                c.rect(cx + 34, y - 30, (cw - 68) * sep, 1, hx("#FFFFFF", 0.06))
            c.rect(cx + 34, y + 6, 3, 26 * p, hx(th.LIME, 0.9))
            c.text(cx + 60, y + 4, stamp, th.font(th.SANS_MED, 21, ss),
                   hx(th.MUTED, p), tracking=0.6)
            c.text(cx + 214, y - 2, text, th.font(th.SANS, 31, ss), hx(th.TEXT, 0.92 * p))

        # ---- pace stat
        sx = 1480
        p, dy = fade_up(c, t, 1.5, 0.7, 18)
        c.text(sx, 548 + dy, "≈135", th.font(th.DISPLAY, 96, ss), hx(th.LIME, p))
        c.text(sx, 664 + dy, "words per minute", th.font(th.SANS_MED, 22, ss),
               hx(th.TEXT, 0.85 * p))
        for i, line in enumerate(["the pace that still sounds", "like a person talking"]):
            q, d2 = fade_up(c, t, 1.75 + i * 0.1, 0.6, 10)
            c.text(sx, 704 + i * 30 + dy, line, th.font(th.SANS, 21, ss), hx(th.MUTED, q))

        rail(c, self.start + t, ss)


# --------------------------------------------------------------------------
# 03 — storyboard
# --------------------------------------------------------------------------

class Storyboard(Scene):
    start, dur, fade_in, fade_out = 11.8, 6.9, 0.4, 0.4
    _bg = None

    def background(self, ss):
        if Storyboard._bg is None or Storyboard._bg.size[0] != W * ss:
            Storyboard._bg = e.build_background(
                (10, 11, 16), (6, 7, 10),
                blobs=[(240, 1080, 760, (142, 124, 255), 0.055)],
                ss=ss,
            )
        return Storyboard._bg

    def draw(self, c, t):
        ss = c.ss
        ghost_numeral(c, W - th.MARGIN, 96, "02", ss, 0.045)

        p, dy = fade_up(c, t, 0.1, 0.6, 16)
        kicker(c, th.MARGIN, 186 + dy, "step 02 — storyboard", ss, alpha=p)

        h = th.font(th.DISPLAY, th.T_H2, ss)
        words_in(c, th.MARGIN - 2, 232, "Sketch the frames.", h, th.TEXT, t, 0.2, ss,
                 step=0.035, rise=26)

        cw, chh, gap, top = 380, 322, 26, 428
        for i in range(4):
            t0 = 0.55 + i * 0.13
            q = prog(t, t0, 0.85, out_back)
            a = prog(t, t0, 0.4, out_cubic)
            x = th.MARGIN + i * (cw + gap)
            y = top + (1 - q) * 44
            c.rect(x, y, cw, chh, hx(th.CARD, 1.0), radius=22)
            outlined_card(c, x, y, cw, chh, ss, border=0.09 * a)
            self._motif(c, i, x + 26, y + 26, cw - 52, 196, ss, a, t, t0)

            c.text(x + 26, y + chh - 46, f"FRAME 0{i + 1}",
                   th.font(th.SANS_MED, 19, ss), hx(th.MUTED, a), tracking=2.4)
            c.text(x + cw - 26 - c.tw("6s", th.font(th.SANS_MED, 19, ss)), y + chh - 46,
                   "6s", th.font(th.SANS_MED, 19, ss), hx(th.DIM, a))

        # ---- caption
        body = th.font(th.SANS, th.T_BODY, ss)
        lines = c.wrap("Change the composition every time. If two frames next to each "
                       "other look the same, the cut stops being felt.", body, 1180)
        for i, line in enumerate(lines):
            q, d2 = fade_up(c, t, 1.4 + i * 0.09, 0.65, 14)
            c.text(th.MARGIN, 838 + i * 46 + d2, line, body, hx(th.BODY, q))

        rail(c, self.start + t, ss)

    def _motif(self, c, kind, x, y, w, h, ss, a, t, t0):
        col = hx(th.LIME, 0.85 * a)
        dim = hx("#FFFFFF", 0.14 * a)
        g = prog(t, t0 + 0.28, 0.7, out_cubic)
        if kind == 0:  # bars
            for k, hh in enumerate([0.45, 0.8, 0.6, 0.95]):
                bw = (w - 3 * 16) / 4
                bx = x + k * (bw + 16)
                bh = (h - 30) * hh * g
                c.rect(bx, y + h - 30 - bh, bw, bh, col if k == 1 else hx("#FFFFFF", 0.13 * a),
                       radius=6)
        elif kind == 1:  # rings
            cx, cy = x + w / 2, y + h / 2
            for k, rr in enumerate([88, 62, 36]):
                c.circle(cx, cy, rr * g, outline=dim, width=1.4)
            c.circle(cx, cy, 36 * g, hx(th.VIOLET, 0.75 * a))
            c.circle(cx + 88 * g, cy, 5, col)
        elif kind == 2:  # wave
            pts = []
            for k in range(0, 41):
                u = k / 40
                pts.append((x + u * w, y + h / 2 + math.sin(u * 7.2 - 1) * h * 0.22 * g))
            for k in range(len(pts) - 1):
                c.line(pts[k], pts[k + 1], col, 2.4)
            c.line((x, y + h / 2), (x + w * g, y + h / 2), dim, 1)
        else:  # dot grid
            cols, rows = 5, 4
            for r in range(rows):
                for k in range(cols):
                    px = x + 20 + k * (w - 40) / (cols - 1)
                    py = y + 34 + r * (h - 60) / (rows - 1)
                    hit = (r, k) in ((1, 2), (2, 3))
                    c.circle(px, py, 6 if hit else 3.4,
                             col if hit else hx("#FFFFFF", 0.16 * a * g))


# --------------------------------------------------------------------------
# 04 — animation + render
# --------------------------------------------------------------------------

class Animate(Scene):
    start, dur, fade_in, fade_out = 18.7, 7.4, 0.4, 0.4
    _bg = None

    def background(self, ss):
        if Animate._bg is None or Animate._bg.size[0] != W * ss:
            Animate._bg = e.build_background(
                (10, 11, 16), (6, 7, 10),
                blobs=[(1730, 1060, 780, (201, 255, 77), 0.045)],
                ss=ss,
            )
        return Animate._bg

    def draw(self, c, t):
        ss = c.ss
        ghost_numeral(c, W - th.MARGIN, 96, "03", ss, 0.045)

        p, dy = fade_up(c, t, 0.1, 0.6, 16)
        kicker(c, th.MARGIN, 186 + dy, "step 03 — animate", ss, alpha=p)

        h = th.font(th.DISPLAY, th.T_H2, ss)
        words_in(c, th.MARGIN - 2, 232, "Animate the motion.", h, th.TEXT, t, 0.2, ss,
                 step=0.035, rise=26)

        # ---- timeline
        x0, x1, ty, span = th.MARGIN, 1270, 636, 8.0
        ra = prog(t, 0.4, 0.6, out_cubic)
        c.line((x0, ty), (x0 + (x1 - x0) * ra, ty), hx("#FFFFFF", 0.16), 1.4)
        for k in range(int(span * 4) + 1):
            sec = k / 4
            px = x0 + (x1 - x0) * sec / span
            major = k % 4 == 0
            if px - x0 > (x1 - x0) * ra:
                break
            c.line((px, ty), (px, ty + (14 if major else 7)), hx("#FFFFFF", 0.2 if major else 0.09), 1.2)
            if major and sec < span:
                c.text(px, ty + 26, f"{int(sec)}s", th.font(th.SANS_MED, 17, ss), hx(th.MUTED, 0.9))

        keys = [0.35, 2.05, 3.5, 5.25, 6.9]
        for i, kt in enumerate(keys):
            q = prog(t, 0.9 + i * 0.16, 0.75, out_back)
            kx = x0 + (x1 - x0) * kt / span
            if q <= 0:
                continue
            c.line((kx, ty - 40 * q), (kx, ty + 0 * q), hx(th.LIME, 0.35 * q), 1.2)
            c.circle(kx, ty, 9.5 * min(1, q), hx(th.LIME, q))
            c.circle(kx, ty, 17 * q, outline=hx(th.LIME, 0.25 * q), width=1.2)

        # ---- easing card
        bx, bw, bh = 1400, 372, 316
        ca = prog(t, 1.1, 0.7, out_cubic)
        c.rect(bx, 452 + (1 - ca) * 24, bw, bh, hx(th.CARD), radius=22)
        outlined_card(c, bx, 452 + (1 - ca) * 24, bw, bh, ss, border=0.075 * ca)
        c.text(bx + 26, 480 + (1 - ca) * 24, "EASE-OUT", th.font(th.SANS_MED, 18, ss),
               hx(th.MUTED, ca), tracking=2.4)

        gx, gy, gw, gh = bx + 40, 528, bw - 80, bh - 156
        for k in range(3):
            yy = gy + gh * (k + 1) / 4
            c.line((gx, yy), (gx + gw, yy), hx("#FFFFFF", 0.05 * ca), 1)
        for k in range(3):
            xx = gx + gw * (k + 1) / 4
            c.line((xx, gy), (xx, gy + gh), hx("#FFFFFF", 0.05 * ca), 1)
        c.line((gx, gy + gh), (gx + gw, gy + gh), hx("#FFFFFF", 0.14 * ca), 1.2)
        c.line((gx, gy), (gx, gy + gh), hx("#FFFFFF", 0.14 * ca), 1.2)

        cp = prog(t, 1.5, 1.5, in_out_cubic)
        if cp > 0:
            n = max(2, int(64 * cp))
            pts = [(gx + gw * (k / 63), gy + gh * (1 - out_cubic(k / 63)))
                   for k in range(n)]
            for k in range(len(pts) - 1):
                c.line(pts[k], pts[k + 1], hx(th.LIME, 0.95), 2.6)
            c.circle(pts[-1][0], pts[-1][1], 5, hx(th.LIME))
        c.text(bx + 26, 452 + bh - 36, "fast in, soft landing", th.font(th.SANS, 19, ss),
               hx(th.MUTED, prog(t, 2.6, 0.6)))

        # ---- render bar
        rp = prog(t, 2.3, 3.0, linear_or_smooth())
        done = rp >= 0.999
        c.text(th.MARGIN, 792, "RENDER", th.font(th.SANS_MED, 19, ss), hx(th.MUTED, 0.9),
               tracking=2.4)
        c.text(th.MARGIN + 108, 792, "1920×1080 · h.264 · crf 17", th.font(th.SANS, 19, ss),
               hx(th.DIM, 0.95))
        pct = f"{int(round(rp * 100))}%"
        c.text(1270 - c.tw(pct, th.font(th.SANS_MED, 20, ss)), 790, pct,
               th.font(th.SANS_MED, 20, ss), hx(th.LIME if done else th.TEXT, 0.9))

        by = 834
        c.rect(x0, by, x1 - x0, 6, hx("#FFFFFF", 0.08), radius=3)
        c.rect(x0, by, (x1 - x0) * rp, 6, hx(th.LIME), radius=3)
        if not done:
            c.circle(x0 + (x1 - x0) * rp, by + 3, 6, hx(th.LIME))
            c.circle(x0 + (x1 - x0) * rp, by + 3, 12,
                     outline=hx(th.LIME, 0.3 * (0.5 + 0.5 * math.sin(t * 9))), width=1.4)

        # ---- counters
        frames = int(990 * rp)
        stats = [("FRAMES", f"{frames:03d} / 990"),
                 ("DURATION", f"{TOTAL:.0f}s"),
                 ("SECONDS PER SCENE", "6–8")]
        for i, (lab, val) in enumerate(stats):
            sx = th.MARGIN + i * 400
            q, d2 = fade_up(c, t, 2.7 + i * 0.1, 0.6, 12)
            c.text(sx, 896 + d2, lab, th.font(th.SANS_MED, 16, ss), hx(th.MUTED, q),
                   tracking=2.0)
            c.text(sx, 922 + d2, val, th.font(th.DISPLAY_MED, 34, ss), hx(th.TEXT, 0.95 * q))

        rail(c, self.start + t, ss)


def linear_or_smooth():
    return smooth


# --------------------------------------------------------------------------
# 05 — voice
# --------------------------------------------------------------------------

class Voice(Scene):
    start, dur, fade_in, fade_out = 25.9, 7.1, 0.4, 1.0
    _bg = None

    def background(self, ss):
        if Voice._bg is None or Voice._bg.size[0] != W * ss:
            Voice._bg = e.build_background(
                (11, 12, 17), (5, 6, 9),
                blobs=[(960, 560, 1000, (201, 255, 77), 0.055),
                       (1720, 980, 700, (142, 124, 255), 0.05)],
                ss=ss,
            )
        return Voice._bg

    def draw(self, c, t):
        ss = c.ss
        p, dy = fade_up(c, t, 0.15, 0.6, 16)
        kicker(c, th.MARGIN, 250 + dy, "step 04 — your turn", ss, alpha=p)

        disp = th.font(th.DISPLAY, 100, ss)
        words_in(c, th.MARGIN - 2, 300, "Add the voice,", disp, th.TEXT, t, 0.3, ss,
                 step=0.04, rise=32)
        words_in(c, th.MARGIN - 2, 412, "and you're done.", disp, th.TEXT, t, 0.55, ss,
                 step=0.04, rise=32)

        # ---- waveform
        n, x0, x1, cy, hmax = 92, th.MARGIN, W - th.MARGIN, 690, 92
        play = prog(t, 0.9, 4.2, smooth)
        head = x0 + (x1 - x0) * play
        bw = (x1 - x0) / n
        for i in range(n):
            u = i / (n - 1)
            env = 0.35 + 0.65 * abs(math.sin(u * 3.1 + 0.4)) * (0.55 + 0.45 * math.sin(u * 11.3))
            wob = 0.55 + 0.45 * math.sin(t * 4.2 + i * 0.53)
            hh = hmax * env * wob
            x = x0 + i * bw
            played = x <= head
            col = hx(th.LIME, 0.92) if played else hx("#FFFFFF", 0.17)
            c.rect(x + bw * 0.22, cy - hh / 2, bw * 0.56, hh, col, radius=bw * 0.28)

        if 0 < play < 1:
            c.line((head, cy - hmax * 0.78), (head, cy + hmax * 0.78), hx(th.LIME, 0.9), 1.6)
            c.circle(head, cy - hmax * 0.78, 4.5, hx(th.LIME))

        # ---- code chip
        q, d2 = fade_up(c, t, 2.2, 0.7, 16)
        label = "./add_audio.sh voice.wav"
        f = th.font(th.SANS_MED, 24, ss)
        cw = c.tw(label, f) + 132
        c.rect(th.MARGIN, 812 + d2, cw, 58, hx("#101218", 1.0 * q), radius=14)
        outlined_card(c, th.MARGIN, 812 + d2, cw, 58, ss, radius=14, border=0.10 * q)
        c.text(th.MARGIN + 26, 828 + d2, "›", th.font(th.SANS_MED, 24, ss), hx(th.LIME, q))
        c.text(th.MARGIN + 52, 828 + d2, label, f, hx(th.TEXT, 0.9 * q))

        # ---- closing line
        r, d3 = fade_up(c, t, 2.5, 0.7, 12)
        c.text(th.MARGIN, 908 + d3,
               "The cut already holds silence for every line. Drop in a take and it lands on the beat.",
               th.font(th.SANS, 26, ss), hx(th.MUTED, r))

        rail(c, self.start + t, ss)


def build_scenes():
    return [Title(), Script(), Storyboard(), Animate(), Voice()]


# --------------------------------------------------------------------------
# narration — single source of truth for the SRT and the script sheet
# --------------------------------------------------------------------------

NARRATION = [
    (0.7, 5.0, "You don't need an AI video generator to make animation. "
               "You need a script, some frames, and timing."),
    (5.5, 11.6, "Step one, the script. One sentence per beat, six to eight seconds each. "
                "Read every line out loud once, and cut anything you stumble on."),
    (12.1, 18.5, "Step two, the storyboard. Four frames, six seconds each, and a "
                 "different composition in every one, so the eye has to reset."),
    (19.0, 25.6, "Step three, the animation. Everything enters on a soft ease-out, "
                 "lands with a small overshoot, then holds perfectly still."),
    (26.3, 32.6, "Step four, your voice. Record the read, drop the file in, and the "
                 "mix lands on the cut."),
]


def _stamp(sec: float) -> str:
    ms = int(round(sec * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def write_srt(path):
    with open(path, "w", encoding="utf-8") as fh:
        for i, (a, b, text) in enumerate(NARRATION, 1):
            fh.write(f"{i}\n{_stamp(a)} --> {_stamp(b)}\n{text}\n\n")
