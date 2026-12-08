#!/usr/bin/env python3
"""Render, preview and export the video.

  python3 render.py                     # full render -> output/demo.mp4
  python3 render.py --ss 1 --fps 15     # quick low-res check (~4x faster)
  python3 render.py --stills 1.2,7.0    # dump PNG frames to look at
  python3 render.py --storyboard        # contact sheet of six frames
"""

from __future__ import annotations

import argparse
import os
import sys
import time

from PIL import Image, ImageDraw

import engine as e
import demo as sc
import theme as th

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "output")


def ensure_out():
    os.makedirs(OUT, exist_ok=True)


def bar(done, total, t0):
    pct = done / total
    width = 28
    filled = int(width * pct)
    elapsed = time.time() - t0
    eta = elapsed / max(done, 1) * (total - done)
    sys.stdout.write(
        f"\r  [{'█' * filled}{'·' * (width - filled)}] {pct * 100:5.1f}%  "
        f"{done}/{total}  {elapsed:5.1f}s  eta {eta:4.1f}s "
    )
    sys.stdout.flush()


def stills(times, ss=2, tag=""):
    ensure_out()
    s = sc.build_scenes()
    for t in times:
        img = e.finish_frame(e.render_frame(s, t, ss))
        path = os.path.join(OUT, f"still{tag}_{t:05.2f}s.png")
        img.save(path)
        print("wrote", path)


def storyboard(times=(1.8, 7.6, 14.6, 21.9, 29.4, 31.6), ss=2):
    ensure_out()
    s = sc.build_scenes()
    tw, thh, pad = 640, 360, 18
    cols, rows = 3, 2
    sheet = Image.new("RGB", (cols * tw + pad * (cols + 1), rows * thh + pad * (rows + 1)), (12, 13, 17))
    d = ImageDraw.Draw(sheet)
    for i, t in enumerate(times):
        img = e.finish_frame(e.render_frame(s, t, ss)).resize((tw, thh), Image.Resampling.LANCZOS)
        x = pad + (i % cols) * (tw + pad)
        y = pad + (i // cols) * (thh + pad)
        sheet.paste(img, (x, y))
        d.text((x + 8, y + 8), f"{t:0.1f}s", fill=(201, 255, 77))
    path = os.path.join(OUT, "storyboard.png")
    sheet.save(path)
    print("wrote", path)


def poster(t=2.0, ss=2):
    ensure_out()
    s = sc.build_scenes()
    img = e.finish_frame(e.render_frame(s, t, ss))
    path = os.path.join(OUT, "poster.png")
    img.save(path)
    print("wrote", path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(OUT, "demo.mp4"))
    ap.add_argument("--fps", type=int, default=e.FPS)
    ap.add_argument("--ss", type=int, default=2, help="supersampling factor (2 = crisp, 1 = fast)")
    ap.add_argument("--stills", default="")
    ap.add_argument("--storyboard", action="store_true")
    ap.add_argument("--poster", action="store_true")
    args = ap.parse_args()

    ensure_out()

    if args.stills:
        stills([float(x) for x in args.stills.split(",")], ss=args.ss)
        return
    if args.storyboard:
        storyboard(ss=args.ss)
        return
    if args.poster:
        poster(ss=args.ss)
        return

    scenes = sc.build_scenes()
    sc.write_srt(os.path.join(OUT, "demo.srt"))
    t0 = time.time()
    print(f"rendering {sc.TOTAL:.1f}s @ {args.fps}fps, {e.W}x{e.H}, ss={args.ss}")
    e.render(scenes, args.out, fps=args.fps, ss=args.ss,
             total_duration=sc.TOTAL,
             progress=lambda d, n: bar(d, n, t0))
    print(f"\ndone in {time.time() - t0:.1f}s -> {args.out}")


if __name__ == "__main__":
    main()
