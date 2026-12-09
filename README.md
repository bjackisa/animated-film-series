# Rebecca the Bride

A twenty-minute cut-paper silhouette film from Genesis 24 — written, drawn, animated and
scored entirely in code. No footage, no stock, no generative models.

**Watch:** https://work-1-xqanerjlrwjigwzi.prod-runtime.all-hands.dev/preview/

```
video/
  engine.py            motion-graphics core: supersampling, exact-coordinate camera,
                       easing, raw-frame pipe into ffmpeg
  film/
    design.py          palette + character rig (profile outline, two-bone arms, props
                       that attach to returned hand landmarks), camels, wells, palms
    world.py           sky, haze, glow, ridges, dust, stars
    shots.py           the film: 75 shots in seven acts, plus the timeline, the
                       voice-over cue list and the per-shot sound design
    sound.py           the soundtrack: wind, camels, crowds, water, fire, gold, storm,
                       night, footsteps and a drone score — all synthesised
    render.py          parallel renderer (frame-exact chunks + lossless concat) + mux
    add_audio.sh       lay a recorded voice-over over the finished soundtrack
    script.md          screenplay: every shot with timecode, staging and VO line
    narration_cell_bible_s2e1.md   host narration: Cell Bible Series S2E1
    output/            rebecca.mp4, mix.wav, rebecca.srt, storyboard, assets/
  preview/index.html   the page linked above
```

## Rebuild

```bash
cd video
python3 film/render.py            # 4 workers, ~13 chunks, picture + audio mux
python3 film/sound.py             # only the soundtrack -> film/output/mix.wav
python3 film/render.py --mux      # attach mix.wav to the rendered picture
python3 film/render.py --storyboard        # one still per shot
python3 film/render.py --stills 12,600     # review frames
python3 film/render.py --range 0 30 --ss 1 # quick segment
```

Rendering is split into frame-exact chunks and run in parallel, then concatenated
losslessly, so a 20-minute 1080p film finishes in about half an hour on four cores
instead of two hours.

## Cell Bible Series — Season II, Episode 1

`video/film/narration_cell_bible_s2e1.md` is the 20-minute host script for Barack:
timecoded to the shot list, with the humour, the typology (Isaac as Christ, Rebecca as
the bride, the unnamed servant as the Holy Spirit), the silence map and the cell-group
questions.

## Add your voice

```bash
cd video/film
./add_audio.sh /path/to/voice.wav
```

Normalises the recording to −16 LUFS and side-chain-ducks the ambience under it.

## How it is built

Every frame is a pure function of time, so any frame can be rendered alone and the film is
reproducible to the pixel. Each shot declares its palette, camera move, sound beds and
one-shot events; `sound.py` imports the same timeline, so picture and audio cannot drift.

The look is layered paper: flat shapes at 2× resolution, downsampled, with a static paper
grain and a vignette. Figures read through silhouette and posture rather than drawn faces —
the chapter never describes anyone's face, only their hands and feet.

## Sound

All synthesised with numpy from noise, sine partials and envelopes:

- **wind** — two decorrelated noise bands with slow gust LFOs
- **camels** — 0.86 s double footfall, saddle leather every third step, a 92 Hz groan
- **the men / the crowd** — three to six syllable-shaped noise voices, panned apart
- **water** — lapping, pours, droplets, glugs, splashes
- **fire** — crackle impulses over a 41 Hz rumble
- **gold** — four inharmonic partials near 2.4 kHz
- **night** — cricket trains at 4.3 kHz
- **storm** — broadband noise under a 0.09 Hz gust
- **score** — one drone root per act (D, B♭, F, D, C, F, D) with a low hit at each break

The mix sits around −6 dBFS peak so a voice recorded at a normal level lands on top.
