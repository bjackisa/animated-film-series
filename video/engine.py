"""Minimal deterministic motion-graphics engine.

Every frame is a pure function of time, so any frame can be rendered on its
own and a re-render always produces identical output. Frames are drawn with
Pillow at N times the output resolution and piped as raw RGB into ffmpeg.
"""

from __future__ import annotations

import math
import os
import subprocess
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H = 1920, 1080
FPS = 30

LANCZOS = Image.Resampling.LANCZOS
BICUBIC = Image.Resampling.BICUBIC


# --------------------------------------------------------------------------
# easing
# --------------------------------------------------------------------------

def clamp(x, lo=0.0, hi=1.0):
    return lo if x < lo else hi if x > hi else x


def linear(x):
    return x


def out_cubic(x):
    return 1 - (1 - x) ** 3


def in_cubic(x):
    return x**3


def in_out_cubic(x):
    return 4 * x**3 if x < 0.5 else 1 - (-2 * x + 2) ** 3 / 2


def out_quint(x):
    return 1 - (1 - x) ** 5


def out_expo(x):
    return 1.0 if x >= 1 else 1 - 2 ** (-10 * x)


def out_back(x, s=1.70158):
    x -= 1
    return 1 + x * x * ((s + 1) * x + s)


def out_elastic(x):
    if x in (0.0, 1.0):
        return x
    return 2 ** (-10 * x) * math.sin((x * 10 - 0.75) * (2 * math.pi / 3)) + 1


def smooth(x):
    return x * x * (3 - 2 * x)


def prog(t, start, dur, ease=smooth):
    """Eased 0..1 progress of a span starting at `start` lasting `dur` s."""
    if dur <= 0:
        return 1.0 if t >= start else 0.0
    return ease(clamp((t - start) / dur))


# --------------------------------------------------------------------------
# colour
# --------------------------------------------------------------------------

def hx(value, alpha=1.0):
    value = value.lstrip("#")
    return (
        int(value[0:2], 16),
        int(value[2:4], 16),
        int(value[4:6], 16),
        int(round(clamp(alpha) * 255)),
    )


def fade(rgba, k):
    """Scale the alpha of an RGBA tuple by k."""
    return (rgba[0], rgba[1], rgba[2], int(round(rgba[3] * clamp(k))))


# --------------------------------------------------------------------------
# fonts
# --------------------------------------------------------------------------

@lru_cache(maxsize=256)
def load_font(path: str, size: int, ss: int = 1) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(path, int(round(size * ss)))


# --------------------------------------------------------------------------
# canvas
# --------------------------------------------------------------------------

class Camera:
    """Pan/zoom about a focal point. Identity by default.

    x' = (x - ox) * z + ox + px
    """

    __slots__ = ("ox", "oy", "z", "px", "py")

    def __init__(self, ox=0.0, oy=0.0, z=1.0, px=0.0, py=0.0):
        self.ox, self.oy, self.z, self.px, self.py = ox, oy, z, px, py


class Canvas:
    """Draws in logical (1920x1080) coordinates onto a supersampled image."""

    def __init__(self, base: Image.Image, ss: int, camera: Camera | None = None):
        self.img = base
        self.ss = ss
        self.cam = camera or Camera()
        self.d = ImageDraw.Draw(base, "RGBA")

    # -- transform --------------------------------------------------------
    def pt(self, x, y):
        c, s = self.cam, self.ss
        return (((x - c.ox) * c.z + c.ox + c.px) * s,
                ((y - c.oy) * c.z + c.oy + c.py) * s)

    def sc(self, v: float) -> float:
        return v * self.ss * self.cam.z

    # -- helpers ----------------------------------------------------------
    def s(self, v: float) -> float:
        return v * self.ss

    def tw(self, text: str, font: ImageFont.FreeTypeFont, tracking: float = 0.0) -> float:
        if not text:
            return 0.0
        if tracking == 0.0:
            return font.getlength(text) / self.ss
        total = sum(font.getlength(ch) for ch in text)
        return (total + tracking * (len(text) - 1) * self.ss) / self.ss

    def wrap(self, text: str, font: ImageFont.FreeTypeFont, max_w: float) -> list[str]:
        words, lines, cur = text.split(), [], ""
        for word in words:
            trial = f"{cur} {word}".strip()
            if self.tw(trial, font) <= max_w or not cur:
                cur = trial
            else:
                lines.append(cur)
                cur = word
        if cur:
            lines.append(cur)
        return lines

    # -- primitives -------------------------------------------------------
    def text(self, x, y, text, font, fill, tracking=0.0, anchor="la"):
        if not text:
            return
        z = self.cam.z
        if abs(z - 1.0) > 1e-3:
            font = load_font(font.path, max(1, int(round(font.size * z))), 1)
        X, Y = self.pt(x, y)
        if tracking == 0.0:
            self.d.text((X, Y), text, font=font, fill=fill, anchor=anchor)
            return
        pen = X
        for ch in text:
            self.d.text((pen, Y), ch, font=font, fill=fill, anchor=anchor)
            pen += font.getlength(ch) + tracking * z

    def block(self, x, y, lines, font, line_h, fill, tracking=0.0, ease_alpha=None):
        for i, line in enumerate(lines):
            f = fill if ease_alpha is None else fade(fill, ease_alpha(i))
            self.text(x, y + i * line_h, line, font, f, tracking=tracking)

    def rect(self, x, y, w, h, fill, radius=0):
        if w <= 0 or h <= 0:
            return
        x0, y0 = self.pt(x, y)
        x1, y1 = self.pt(x + w, y + h)
        if radius:
            self.d.rounded_rectangle([x0, y0, x1, y1], radius=self.sc(radius), fill=fill)
        else:
            self.d.rectangle([x0, y0, x1, y1], fill=fill)

    def circle(self, cx, cy, r, fill=None, outline=None, width=1):
        if r <= 0:
            return
        X, Y = self.pt(cx, cy)
        R = self.sc(r)
        self.d.ellipse([X - R, Y - R, X + R, Y + R], fill=fill, outline=outline,
                       width=max(1, int(self.sc(width))))

    def ellipse(self, cx, cy, rx, ry, fill=None, outline=None, width=1):
        X, Y = self.pt(cx, cy)
        RX, RY = self.sc(rx), self.sc(ry)
        self.d.ellipse([X - RX, Y - RY, X + RX, Y + RY], fill=fill, outline=outline,
                       width=max(1, int(self.sc(width))))

    def line(self, p0, p1, fill, width=2):
        a, b = self.pt(*p0), self.pt(*p1)
        self.d.line([a[0], a[1], b[0], b[1]], fill=fill, width=max(1, int(self.sc(width))))

    def arc(self, cx, cy, r, start, end, fill, width=2):
        X, Y = self.pt(cx, cy)
        R = self.sc(r)
        self.d.arc([X - R, Y - R, X + R, Y + R], start=start, end=end, fill=fill,
                   width=max(1, int(self.sc(width))))

    def poly(self, points, fill=None, outline=None, width=1):
        pts = [self.pt(px, py) for px, py in points]
        if len(pts) < 3:
            return
        self.d.polygon(pts, fill=fill, outline=outline, width=max(1, int(self.sc(width))))

    def hairline(self, x, y, w, fill, h=1.0):
        self.rect(x, y, w, h, fill)


# --------------------------------------------------------------------------
# backgrounds
# --------------------------------------------------------------------------

def build_background(top, bottom, blobs, ss, grid=False, w=W, h=H):
    """Vertical gradient plus additive radial glows. Computed at 1x then
    upscaled, because gradients survive bicubic scaling perfectly."""
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    g = (yy / max(1, h - 1))[..., None]
    base = np.array(top, np.float32) * (1 - g) + np.array(bottom, np.float32) * g

    for cx, cy, radius, colour, strength in blobs:
        d = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2) / radius
        m = np.clip(1 - d, 0, 1) ** 2.4 * strength
        base += m[..., None] * np.array(colour, np.float32)

    if grid:
        step = 60
        m = ((xx % step) < 1) | ((yy % step) < 1)
        base += m[..., None] * np.array([255, 255, 255], np.float32) * 0.012

    img = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8), "RGB")
    if ss != 1:
        img = img.resize((w * ss, h * ss), BICUBIC)
    return img


@lru_cache(maxsize=1)
def _vignette():
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    nx = (xx - W / 2) / (W / 2)
    ny = (yy - H / 2) / (H / 2)
    r = np.sqrt(nx**2 + ny**2) / math.sqrt(2)
    mask = 1.0 - 0.34 * np.clip(r, 0, 1) ** 2.2
    return mask[..., None].astype(np.float32)


@lru_cache(maxsize=4)
def _grain_tiles(seed=0, count=3):
    rng = np.random.default_rng(seed)
    return [rng.integers(-7, 8, (H, W, 1), dtype=np.int16) for _ in range(count)]


def finish_frame(img: Image.Image, grain_strength=3.6, grain_phase=0) -> Image.Image:
    """Vignette + a single static grain layer.

    The grain is deliberately static, not per-frame: it reads as paper texture
    instead of crawling sensor noise, and it dithers the large gradients so
    they don't band at low bitrates.
    """
    arr = np.asarray(img, np.float32) * _vignette()
    if grain_strength:
        arr = arr + _grain_tiles()[0].astype(np.float32) * (grain_strength / 7.0)
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")


# --------------------------------------------------------------------------
# render loop
# --------------------------------------------------------------------------

def _ffmpeg():
    return os.environ.get("FFMPEG", "ffmpeg")


def _ffmpeg():
    return os.environ.get("FFMPEG", "ffmpeg")


def render(scenes, out_path, fps=FPS, ss=2, total_duration=None, progress=None,
           start=0.0, end=None):
    """Render a frame range straight into x264. `start`/`end` in seconds let a
    long film be split across processes and concatenated afterwards."""
    total_duration = total_duration or max(s.start + s.dur for s in scenes)
    end = total_duration if end is None else end
    n_total = int(round((end - start) * fps))
    cmd = [_ffmpeg(), "-hide_banner", "-loglevel", "error", "-y",
           "-f", "rawvideo", "-vcodec", "rawvideo",
           "-s", f"{W}x{H}", "-pix_fmt", "rgb24",
           "-r", str(fps), "-i", "-",
           "-an", "-c:v", "libx264", "-preset", "slow", "-crf", "20",
           "-tune", "animation", "-pix_fmt", "yuv420p",
           "-movflags", "+faststart", out_path]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE,
                            stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    try:
        for i in range(n_total):
            t = start + i / fps
            img = finish_frame(render_frame(scenes, t, ss))
            proc.stdin.write(img.tobytes())
            if progress and (i % 12 == 0 or i == n_total - 1):
                progress(i + 1, n_total)
    finally:
        proc.stdin.close()
        err = proc.stderr.read().decode() if proc.stderr else ""
        proc.wait()
        if proc.returncode:
            raise RuntimeError(f"ffmpeg failed: {err[-800:]}")
    return out_path


def render_frame(scenes, t, ss=2) -> Image.Image:
    frame = Image.new("RGB", (W, H), (0, 0, 0))
    for scene in scenes:
        w = scene.envelope(t)
        if w <= 0.0:
            continue
        layer = scene.layer(t, ss)
        if layer is None:
            continue
        frame = layer.copy() if w >= 0.999 else Image.blend(frame, layer, w)
    return frame


class Scene:
    """Base scene: a start time, a duration and two fade edges."""

    start = 0.0
    dur = 5.0
    fade_in = 0.6
    fade_out = 0.5

    def envelope(self, t: float) -> float:
        end = self.start + self.dur
        if t < self.start or t > end:
            return 0.0
        a = prog(t, self.start, self.fade_in, smooth) if self.fade_in else 1.0
        b = 1.0 - prog(t, end - self.fade_out, self.fade_out, smooth) if self.fade_out else 1.0
        return min(a, b)

    # local time inside the scene
    def local(self, t: float) -> float:
        return t - self.start

    def background(self, ss: int) -> Image.Image:  # override
        return Image.new("RGB", (W * ss, H * ss), (8, 9, 12))

    def draw(self, c: Canvas, t: float) -> None:  # override
        pass

    def layer(self, t: float, ss: int) -> Image.Image:
        base = self.background(ss).copy()
        self.draw(Canvas(base, ss), self.local(t))
        if ss != 1:
            base = base.resize((W, H), LANCZOS)
        return base
