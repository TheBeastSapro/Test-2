import sys, json, numpy as np, soundfile as sf, subprocess, librosa
from faster_whisper import WhisperModel
W=".vo_The_Most_Disturbing_Space_Theories_Explained_Like_Youre_5/parts"
m=WhisperModel("distil-large-v3",device="cpu",compute_type="float32")
for i in (20,27,17):
    p=f"{W}/sec_{i:03d}.mp3"; wav=f"/tmp/claude-0/s/967513381065/scratchpad/sec{i}.wav"
    subprocess.run(["ffmpeg","-v","error","-y","-i",p,"-ac","1","-ar","24000",wav],check=True)
    y,sr=sf.read(wav)
    segs,_=m.transcribe(wav,word_timestamps=True,language="en",beam_size=5,condition_on_previous_text=False)
    words=[w for s in segs for w in s.words]
    print(f"\n=== sec {i+1}  dur {len(y)/sr:.2f}s  peak {20*np.log10(np.abs(y).max()):.1f} dBFS")
    print(" ".join(w.word.strip() for w in words))
    # silences >= 120 ms at -45 dB (10 ms frames)
    hop=int(sr*0.01); fr=librosa.util.frame(np.pad(y,(0,hop)),frame_length=hop,hop_length=hop)
    db=20*np.log10(np.sqrt((fr**2).mean(0))+1e-9)
    sil=db< -45; runs=[];s=None
    for k,v in enumerate(sil):
        if v and s is None: s=k
        if not v and s is not None:
            if k-s>=12: runs.append((s/100,k/100))
            s=None
    for a,b in runs:
        prev=[w for w in words if w.end<=a+0.15]; nxt=[w for w in words if w.start>=b-0.15]
        print(f"  gap {b-a:.2f}s @{a:.2f}  {prev[-1].word.strip() if prev else '^'} ‖ {nxt[0].word.strip() if nxt else '$'}")
    # per-word level and voicing for the whisper check
    if i==17:
        f0,vf,_=librosa.pyin(y,fmin=70,fmax=300,sr=sr,frame_length=2048,hop_length=240)
        for w in words:
            a,b=int(w.start*100),int(w.end*100)
            seg=db[a:b]; act=seg[seg>-40]
            v=np.nanmean(vf[a:b]) if b>a else np.nan
            print(f"   {w.word.strip():<14}{w.start:6.2f} lvl {np.mean(act) if len(act) else -99:6.1f} dB  voiced {v:.2f}")
