"""Free fix: move the correctly read 'pull' (sec 7, 'the biggest pull out there') into
the two lines where v4 says 'pole'. Cuts located with MMS_FA character spans; the
left cut sits at the energy minimum of the /p/ closure, the right cut is a 12 ms
equal-power crossfade at the l->vowel transition. Writes candidates, never parts."""
import numpy as np, soundfile as sf, librosa, torch, torchaudio, subprocess, sys
W=".vo_The_Most_Disturbing_Space_Theories_Explained_Like_Youre_5"; S="/tmp/claude-0/s/967513381065/scratchpad"
b=torchaudio.pipelines.MMS_FA; fa=b.get_model(); tk=b.get_tokenizer(); al=b.get_aligner()
def load(p):
    y,sr=librosa.load(p,sr=None,mono=True); return y.astype(np.float32),sr
def spans(y,sr,a,bb,words,target):
    seg=librosa.resample(y[int(a*sr):int(bb*sr)],orig_sr=sr,target_sr=16000)
    with torch.inference_mode():
        em,_=fa(torch.tensor(seg).unsqueeze(0)); sp=al(em[0],tk(words))
    r=len(seg)/em.shape[1]/16000
    k=words.index(target); s=sp[k]
    return a+s[0].start*r, a+s[-1].end*r, [(w,a+x[0].start*r,a+x[-1].end*r) for w,x in zip(words,sp)]
def closure_min(y,sr,t):  # quietest 5 ms frame in [t-70ms, t+10ms]
    hop=int(0.005*sr); lo=int((t-0.07)*sr); hi=int((t+0.01)*sr)
    e=[np.sqrt((y[i:i+hop]**2).mean()) for i in range(lo,hi,hop)]
    i=int(np.argmin(e)); return (lo+i*hop+hop//2)/sr, 20*np.log10(e[i]+1e-9)
def f0(y,sr,a,bb):
    f,v,_=librosa.pyin(y[int(a*sr):int(bb*sr)],fmin=70,fmax=300,sr=sr); f=f[v]; return np.nanmedian(f) if len(f) else np.nan
ref,sr=load(f"{W}/rejected/sec_006_pole.mp3")
r0,r1,rw=spans(ref,sr,26.4,28.4,["the","biggest","pull","out","there"],"pull")
rc,rdb=closure_min(ref,sr,r0)
print(f"REF pull FA {r0:.3f}-{r1:.3f}  closure cut {rc:.3f} ({rdb:.0f} dB)  f0 {f0(ref,sr,rc,r1):.0f} Hz")
donor=ref[int(rc*sr):int((r1+0.006)*sr)]
for name,src,a,bb,words in [("A_hidden_pull",f"{W}/rejected/sec_005_pole.mp3",0.8,3.4,["idea","that","a","hidden","pull","is","dragging"]),
                            ("B_part_of_the_pull",f"{W}/rejected/sec_006_pole.mp3",5.7,7.4,["part","of","the","pull","is","a"])]:
    y,sr2=load(src); assert sr2==sr
    t0,t1,ws=spans(y,sr,a,bb,words,"pull")
    c0,cdb=closure_min(y,sr,t0)
    print(f"{name}: pole FA {t0:.3f}-{t1:.3f} ({t1-t0:.2f}s vs ref {r1-r0:.2f}s)  closure cut {c0:.3f} ({cdb:.0f} dB)  f0 target {f0(y,sr,c0,t1):.0f} / ctx {f0(y,sr,c0-0.4,c0):.0f} Hz")
    xf=int(0.012*sr); cut1=int((t1+0.006)*sr)
    head=y[:int(c0*sr)]; tail=y[cut1-xf:]
    d=donor.copy(); ramp=np.sin(np.linspace(0,np.pi/2,xf))**2
    mid=np.concatenate([d[:-xf], d[-xf:]*(1-ramp)+tail[:xf]*ramp])
    out=np.concatenate([head,mid,tail[xf:]])
    sf.write(f"{S}/{name}.wav",out,sr)
    print(f"   wrote {name}.wav  length change {(len(out)-len(y))/sr*1000:+.0f} ms")
