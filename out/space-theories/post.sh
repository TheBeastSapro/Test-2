#!/usr/bin/env bash
# restitch (no heading leveller, Sapro's heading pause ranges) -> de-hiss (no tempo) -> master to WAV (--keep-glitches)
set -euo pipefail
W=.vo_The_Most_Disturbing_Space_Theories_Explained_Like_Youre_5
S=/home/user/Test-2/.claude/skills
python3 $S/explaintory-voiceover/scripts/generate.py --script $W/narration_source.txt --out $W/raw_stitched.wav \
  --parts-dir $W/parts --sections-json $W/sections.json --max-chunk 450 --spend-log $W/spend.json \
  --profile ../../voice-calibration.v4.json --lexicon tags.json --stitch-only --no-level-headings \
  --before-heading-pause 0.45:0.60 --after-heading-pause 0.30:0.45
ffmpeg -v error -y -i $W/raw_stitched.wav -af "volume=-3dB,highpass=f=70:poles=2,treble=g=-5:f=9500:t=s:w=0.7,atempo=1.03" -c:a pcm_f32le $W/post.wav
python3 - <<PY
import soundfile as sf, numpy as np
y,_=sf.read("$W/post.wav"); p=20*np.log10(np.abs(y).max()); print(f"post.wav peak {p:.2f} dBFS"); assert p < -0.5, "peak too high"
PY
python3 $S/explaintory-vo-master/scripts/humanize.py --audio $W/post.wav --script $W/script_lines.txt --out $W/master.wav \
  --report $W/pauses.csv --align-cache $W/align.json --curated curated.txt --keep-glitches
echo DONE
