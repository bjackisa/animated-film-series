#!/usr/bin/env bash
# Lay a voice-over over the finished soundtrack.
#
#   ./add_audio.sh voice.wav
#
# The film already carries wind, camels, crowds, water, fire, gold, footsteps and a
# score (output/mix.wav). This normalises your recording to broadcast level and
# side-chain-ducks the ambience under it, so the voice sits on top without you
# touching a fader.
set -euo pipefail
cd "$(dirname "$0")"

VO=${1:?usage: add_audio.sh voice.wav}
SILENT=output/rebecca_silent.mp4
MIX=output/mix.wav
OUT=output/rebecca_voiced.mp4

[ -f "$SILENT" ] || { echo "missing $SILENT - run: python3 render.py"; exit 1; }
[ -f "$MIX" ]    || { echo "missing $MIX - run: python3 sound.py"; exit 1; }
[ -f "$VO" ]     || { echo "missing voice file $VO"; exit 1; }

ffmpeg -hide_banner -loglevel warning -y \
  -i "$SILENT" -i "$MIX" -i "$VO" \
  -filter_complex "\
[2:a]loudnorm=I=-16:TP=-1.5:LRA=11,aresample=48000[vo];\
[vo]asplit=2[vo_a][vo_sc];\
[1:a][vo_sc]sidechaincompress=threshold=0.035:ratio=5:attack=15:release=420[bed];\
[bed][vo_a]amix=inputs=2:duration=longest:normalize=0,alimiter=limit=0.97[mix]" \
  -map 0:v -map "[mix]" -c:v copy -c:a aac -b:a 192k -shortest "$OUT"

echo "wrote $OUT"
