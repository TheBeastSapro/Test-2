import sys,numpy as np,soundfile as sf
src,dst=sys.argv[1],sys.argv[2]; x,sr=sf.read(src,dtype="int16"); mono=x.mean(1) if x.ndim>1 else x.astype(float)
hop=sr//100
n=len(mono)//hop; fr=mono[:n*hop].reshape(n,hop)/32768.0; db=20*np.log10(np.sqrt((fr**2).mean(1))+1e-9)
def runs(a,b):
    i0,i1=int(a*100),int(b*100); s=db[i0:i1]<-45; out=[];run=0;st=0
    for k,v in enumerate(list(s)+[False]):
        if v:
            if run==0: st=k
            run+=1
        else:
            if run>=15: out.append(((i0+st)/100,run/100))
            run=0
    return out
heads=[("Phoenix A",0.0),("Holmberg 15A",110.6),("NGC 1600",205.5),("Abell 1201",261.2),("J0529",335.2),("The Eight New Giants",446.6),("TON 618",510.6),("J0100",600.8),("The Cosmic Horseshoe",699.6)]
rng=np.random.default_rng(1127); cuts=[]
for name,t in heads:
    r=runs(max(0,t-1.6),t+3.0)
    before=[g for g in r if g[0]<t-0.05]; after=[g for g in r if g[0]>t+0.05]
    b=before[-1] if before else None; a=after[0] if after else None
    plan=[]
    if b and b[1]>0.60: plan.append(("before",b,rng.uniform(0.50,0.58)))
    if a and a[1]>0.45: plan.append(("after",a,rng.uniform(0.36,0.44)))
    print(f"{name:22} before {b[1] if b else None}  after {a[1] if a else None}")
    for kind,(s,d),tgt in plan:
        rm=d-tgt; mid=s+d/2; c0=int((mid-rm/2)*sr); c1=int((mid+rm/2)*sr)
        peak=20*np.log10(np.abs(x[c0:c1]).max()/32768+1e-9)
        print(f"   trim {kind}: {d:.2f}s -> {tgt:.3f}s, cut {rm*1000:.0f} ms at {c0/sr:.3f}, peak of removed {peak:.1f} dBFS")
        assert peak<-50, "removed region not silent"
        cuts.append((c0,c1))
cuts.sort(); keep=[];p=0
for c0,c1 in cuts: keep.append(x[p:c0]); p=c1
keep.append(x[p:]); y=np.concatenate(keep)
q=0;p=0
for c0,c1 in cuts+[(len(x),len(x))]:
    seg=x[p:c0]; assert np.array_equal(y[q:q+len(seg)],seg); q+=len(seg); p=c1
print(f"removed {sum(c1-c0 for c0,c1 in cuts)/sr*1000:.0f} ms in {len(cuts)} cuts; outside-cut samples identical: OK")
sf.write(dst,y,sr,subtype="PCM_16")
