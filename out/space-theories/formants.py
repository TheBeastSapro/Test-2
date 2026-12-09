import numpy as np, soundfile as sf, librosa, subprocess
from faster_whisper import WhisperModel
S="/tmp/claude-0/s/967513381065/scratchpad"; P=".vo_The_Most_Disturbing_Space_Theories_Explained_Like_Youre_5/parts"
asr=WhisperModel("distil-large-v3",device="cpu",compute_type="float32")
def formants(seg,sr):
    seg=librosa.effects.preemphasis(seg)*np.hamming(len(seg))
    a=librosa.lpc(seg,order=2+sr//1000)
    rts=[r for r in np.roots(a) if np.imag(r)>=0]
    fr=sorted(f for f,r in ((np.angle(r)*sr/(2*np.pi),r) for r in rts) if f>200 and -sr/(2*np.pi)*np.log(abs(r))<400)
    return fr[:3]
def vowel(y,sr,a,b):
    seg=y[int(a*sr):int(b*sr)]; hop=int(0.01*sr)
    e=np.array([np.sqrt((seg[i:i+hop]**2).mean()) for i in range(0,len(seg)-hop,hop)])
    if len(e)<3: return None
    top=np.argsort(e)[-max(3,len(e)//3):]  # loudest third of frames = vowel nucleus
    F=[formants(seg[i*hop:i*hop+int(0.025*sr)],sr) for i in sorted(top)]
    F=[f for f in F if len(f)>=2]
    return np.median([f[0] for f in F]),np.median([f[1] for f in F]),len(top)*10
for sec,targets in [(1,["nookie","nooky","noki","milky","way"]),(6,["pole","pull","whole","hidden"]),(7,["pole","pull","pile","pulling"]),(8,["pulling"]),(4,["pulling"])]:
    src=f"{P}/sec_{sec-1:03d}.mp3"; w=f"{S}/fm{sec}.wav"
    subprocess.run(["ffmpeg","-v","error","-y","-i",src,"-ac","1","-ar","16000",w],check=True)
    y,sr=sf.read(w,dtype="float32")
    segs,_=asr.transcribe(w,word_timestamps=True,language="en",beam_size=5)
    for x in [x for s in segs for x in s.words]:
        t=x.word.strip(" .,").lower()
        if t in targets:
            r=vowel(y,sr,x.start,x.end)
            if r: print(f"sec {sec:>2} {t:<9} {x.start:6.2f}-{x.end:5.2f}  F1 {r[0]:5.0f}  F2 {r[1]:5.0f}")
