#!/usr/bin/env python3
"""Render *Rebecca the Bride*.

  python3 film/render.py                  full film -> output/rebecca.mp4 (parallel)
  python3 film/render.py --workers 1      single process
  python3 film/render.py --range 0 60     a segment, for testing
  python3 film/render.py --stills 12,600  PNG frames for review
  python3 film/render.py --storyboard     one still per shot
  python3 film/render.py --mux            attach output/mix.wav to the render
  python3 film/render.py --assets         export character/background sheets

The film is split into frame-exact chunks, rendered in parallel processes and
concatenated losslessly, so a twenty-minute film finishes in minutes.
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
VIDEO = os.path.dirname(HERE)
sys.path.insert(0, VIDEO)
sys.path.insert(0, HERE)

from PIL import Image, ImageDraw  # noqa: E402

import engine as e  # noqa: E402
import shots as sh  # noqa: E402

OUT = os.path.join(HERE, "output")


def ensure():
    os.makedirs(OUT, exist_ok=True)


def srt(path, lines):
    def stamp(s):
        ms = int(round(s * 1000))
        h, ms = divmod(ms, 3600000)
        m, ms = divmod(ms, 60000)
        sec, ms = divmod(ms, 1000)
        return f"{h:02d}:{m:02d}:{sec:02d},{ms:03d}"

    with open(path, "w", encoding="utf-8") as fh:
        for i, (a, b, text) in enumerate(lines, 1):
            fh.write(f"{i}\n{stamp(a)} --> {stamp(b)}\n{' '.join(text.split())}\n\n")


def bar(done, total, t0):
    pct = done / total
    n = 26
    el = time.time() - t0
    eta = el / max(done, 1) * (total - done)
    sys.stdout.write(f"\r  [{'#' * int(n * pct)}{'.' * (n - int(n * pct))}] "
                     f"{pct * 100:5.1f}%  {done}/{total}  {el:5.0f}s  eta {eta:4.0f}s ")
    sys.stdout.flush()


def render_range(scenes, out, a, b, fps, ss):
    e.render(scenes, out, fps=fps, ss=ss, total_duration=sh.total(),
             start=a, end=b)


def parallel(scenes, out, fps, ss, workers, chunk):
    """Split into frame-exact chunks, render them at once, concatenate."""
    frames = int(round(sh.total() * fps))
    per = max(24, int(round(chunk * fps)))
    bounds = [(i, min(i + per, frames)) for i in range(0, frames, per)]
    print(f"  {len(bounds)} chunks over {workers} workers  ({frames} frames)")
    segs, t0 = [], time.time()
    pending = list(enumerate(bounds))
    running = []
    done = 0
    while pending or running:
        while pending and len(running) < workers:
            idx, (f0, f1) = pending.pop(0)
            p = os.path.join(OUT, f"_seg{idx:03d}.mp4")
            cmd = [sys.executable, os.path.abspath(__file__), "--single",
                   "--range", f"{f0 / fps:.6f}", f"{f1 / fps:.6f}",
                   "--out", p, "--fps", str(fps), "--ss", str(ss)]
            running.append((idx, f0, f1, p, subprocess.Popen(cmd)))
        time.sleep(0.4)
        for item in list(running):
            idx, f0, f1, p, proc = item
            if proc.poll() is not None:
                running.remove(item)
                if proc.returncode:
                    raise SystemExit(f"chunk {idx} failed")
                segs.append((idx, p))
                done += 1
                el = time.time() - t0
                print(f"  chunk {idx + 1}/{len(bounds)} done  "
                      f"{done}/{len(bounds)}  {el:.0f}s")
    segs.sort()
    lst = os.path.join(OUT, "_concat.txt")
    with open(lst, "w") as fh:
        for _, p in segs:
            fh.write(f"file '{p}'\n")
    subprocess.run([_ffmpeg(), "-hide_banner", "-loglevel", "error", "-y",
                    "-f", "concat", "-safe", "0", "-i", lst,
                    "-c", "copy", "-movflags", "+faststart", out], check=True)
    for _, p in segs:
        os.remove(p)
    os.remove(lst)
    print(f"  joined -> {out}")


def _ffmpeg():
    return e._ffmpeg()


def mux(video, audio, out):
    subprocess.run([_ffmpeg(), "-hide_banner", "-loglevel", "error", "-y",
                    "-i", video, "-i", audio, "-c:v", "copy",
                    "-c:a", "aac", "-b:a", "192k", "-shortest",
                    "-movflags", "+faststart", out], check=True)
    print(f"  muxed audio -> {out}")


def sheet(scenes, ss=1, cols=5):
    tw, thh, pad = 384, 216, 12
    n = len(scenes)
    rows = (n + cols - 1) // cols
    img = Image.new("RGB", (cols * tw + pad * (cols + 1),
                            rows * thh + pad * (rows + 1)), (10, 9, 12))
    dr = ImageDraw.Draw(img)
    for i, sc in enumerate(scenes):
        t = sc.start + sc.dur * 0.55
        f = e.finish_frame(e.render_frame(scenes, t, ss)).resize(
            (tw, thh), Image.Resampling.LANCZOS)
        x = pad + (i % cols) * (tw + pad)
        y = pad + (i // cols) * (thh + pad)
        img.paste(f, (x, y))
        m, s_ = divmod(int(t), 60)
        dr.text((x + 8, y + 6), f"{i + 1:02d}  {m}:{s_:02d}", fill=(201, 255, 77))
    p = os.path.join(OUT, "storyboard.png")
    img.save(p)
    print("wrote", p)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(OUT, "rebecca.mp4"))
    ap.add_argument("--fps", type=int, default=sh.FPS)
    ap.add_argument("--ss", type=int, default=2)
    ap.add_argument("--stills", default="")
    ap.add_argument("--poster", default="")
    ap.add_argument("--storyboard", action="store_true")
    ap.add_argument("--assets", action="store_true")
    ap.add_argument("--mux", action="store_true")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--chunk", type=float, default=105.0)
    ap.add_argument("--range", nargs=2, type=float, default=None)
    ap.add_argument("--single", action="store_true")
    args = ap.parse_args()
    ensure()
    scenes = sh.build_scenes()

    if args.stills:
        for t in [float(x) for x in args.stills.split(",")]:
            img = e.finish_frame(e.render_frame(scenes, t, args.ss))
            p = os.path.join(OUT, f"still_{t:06.1f}.png")
            img.save(p)
            print("wrote", p)
        return

    if args.poster:
        img = e.finish_frame(e.render_frame(scenes, float(args.poster), args.ss))
        img.save(os.path.join(OUT, "poster.png"))
        return

    if args.storyboard:
        sheet(scenes, args.ss)
        return

    if args.assets:
        import assets
        assets.export_all(OUT)
        return

    if args.mux:
        silent = os.path.join(OUT, "rebecca_silent.mp4")
        mux(silent, os.path.join(OUT, "mix.wav"), args.out)
        return

    srt(os.path.join(OUT, "rebecca.srt"), sh.NARRATION)

    if args.range:
        t0 = time.time()
        render_range(scenes, args.out, args.range[0], args.range[1],
                     args.fps, args.ss)
        print(f"range done in {time.time() - t0:.0f}s -> {args.out}")
        return

    t0 = time.time()
    silent = os.path.join(OUT, "rebecca_silent.mp4") if args.workers > 1 else args.out
    print(f"rendering {sh.total():.0f}s @ {args.fps}fps  ss={args.ss}")
    if args.workers > 1:
        parallel(scenes, silent, args.fps, args.ss, args.workers, args.chunk)
    else:
        e.render(scenes, silent, fps=args.fps, ss=args.ss,
                 total_duration=sh.total(),
                 progress=lambda d, n: bar(d, n, t0))
    print(f"picture done in {time.time() - t0:.0f}s -> {silent}")

    mix = os.path.join(OUT, "mix.wav")
    if args.workers > 1 and os.path.exists(mix):
        mux(silent, mix, args.out)
    print("done")


if __name__ == "__main__":
    main()
