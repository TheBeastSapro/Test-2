"""Pad heading gaps into Sapro's ranges and the one weak [short pause], by inserting
exact zeros at the quietest point inside each existing silent run. Asserts that
removing the inserts gives back the original samples bit-for-bit."""
import json, numpy as np, soundfile as sf
W=".vo_The_Most_Disturbing_Space_Theories_Explained_Like_Youre_5"
x,sr=sf.read(f"{W}/master.wav",always_2d=True,dtype="float32"); a_=np.abs(x).max(1)
hop=int(0.005*sr); env=20*np.log10(np.array([a_[i:i+hop].max() for i in range(0,len(a_)-hop,hop)])+1e-12)
q=env<-50; runs=[];s=None
for i,v in enumerate(q):
    if v and s is None: s=i
    if not v and s is not None:
        if i-s>=30: runs.append((s*0.005,i*0.005))
        s=None
r=json.load(open("gaps_master.json"))
plan=[]
for h in r["headings"][1:]:
    t=h.get("start")
    if t is None: continue
    c=[((abs(a1-t)),(a0,a1),(b0,b1)) for (a0,a1),(b0,b1) in zip(runs,runs[1:]) if 0.5<=b0-a1<=2.2 and abs(a1-t)<2.5]
    _,(a0,a1),(b0,b1)=min(c)
    if a1-a0<0.45: plan.append((h["title"]+" (before)",a0,a1,0.48))
    if b1-b0<0.30: plan.append((h["title"]+" (after)",b0,b1,0.33))
plan.append(("economist, | so ([short pause])",341.19,341.19+0.115,0.35))
inserts=[]
for name,a,b,target in sorted(plan,key=lambda p:p[1]):
    lo,hi=int(a*sr),int(b*sr); mid=lo+int(np.argmin(np.convolve(a_[lo:hi],np.ones(64),"same")))
    n=int(round((target-(b-a))*sr)); inserts.append((mid,n))
    print(f"{name:<36} {b-a:.3f}s -> {target:.3f}s  (+{n/sr*1000:.0f} ms at {mid/sr:.3f}, local peak {20*np.log10(a_[mid-32:mid+32].max()+1e-12):.0f} dB)")
out=[];prev=0
for mid,n in inserts:
    out+= [x[prev:mid], np.zeros((n,x.shape[1]),dtype=x.dtype)]; prev=mid
out.append(x[prev:]); y=np.concatenate(out)
# invariant: strip the inserts -> identical to the original
keep=np.ones(len(y),bool); off=0
for mid,n in inserts: keep[mid+off:mid+off+n]=False; off+=n
assert np.array_equal(y[keep],x), "samples outside the inserts changed"
sf.write(f"{W}/master_gapfixed.wav",y,sr,subtype="FLOAT")
print(f"invariant OK; {len(inserts)} inserts, +{(len(y)-len(x))/sr:.3f}s; total {len(y)/sr:.2f}s")
