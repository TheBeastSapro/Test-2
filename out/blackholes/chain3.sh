set -e
cd /home/user/Test-2
W=out/blackholes/.vo_Every_Ultramassive_Black_Hole_Explained_in_13_Minutes
cp $W/raw_stitched.wav $W/stitch_plain.wav
ffmpeg -y -v error -i $W/stitch_plain.wav -af "volume=-3dB,highpass=f=70:poles=2,treble=g=-5:f=9500:t=s:w=0.7,atempo=1.05" -c:a pcm_f32le $W/stitch_chain.wav
python3 -c "
import soundfile as sf,numpy as np,sys
x,_=sf.read('$W/stitch_chain.wav'); p=20*np.log10(np.abs(x).max()); print(f'chain peak {p:.2f} dBFS'); sys.exit(0 if p<-0.5 else 3)"
cp $W/stitch_chain.wav $W/raw_stitched.wav
mv $W/align.json $W/align_v2.json
python3 .claude/skills/explaintory-vo-master/scripts/humanize.py --audio $W/raw_stitched.wav --script $W/script_lines.txt --out $W/master.wav --report $W/pauses.csv --align-cache $W/align.json --curated out/blackholes/curated.txt --keep-glitches
python3 out/blackholes/trim_gaps.py $W/master.wav $W/master_trimmed.wav
