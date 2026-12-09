import json, numpy as np, soundfile as sf
y,sr=sf.read(".vo_The_Most_Disturbing_Space_Theories_Explained_Like_Youre_5/master.wav",always_2d=True); y=np.abs(y).max(1)
hop=int(0.005*sr); env=20*np.log10(np.array([y[i:i+hop].max() for i in range(0,len(y)-hop,hop)])+1e-12)
q=env<-50; runs=[];s=None
for i,v in enumerate(q):
    if v and s is None: s=i
    if not v and s is not None:
        if i-s>=30: runs.append((s*0.005,i*0.005))  # >=150 ms
        s=None
r=json.load(open("gaps_master.json"))
print("HEADINGS (target before 0.45-0.60, after 0.30-0.45)")
for h in r["headings"]:
    t=h.get("start")
    if t is None: continue
    # island = speech between consecutive runs, starting within ±2.5 s of t, length 0.5-2.2 s
    cands=[]
    for (a0,a1),(b0,b1) in zip(runs,runs[1:]):
        L=b0-a1
        if 0.5<=L<=2.2 and abs(a1-t)<2.5: cands.append((abs(a1-t),a1-a0,b1-b0,a1,L))
    if not cands: print(f"  {h['title']:<26} no island"); continue
    c=min(cands); print(f"  {h['title']:<26} @{c[3]:7.2f} title {c[4]:.2f}s  before {c[1]:.3f}  after {c[2]:.3f}")
print("TAGS (longest silent run within ±1.2 s of the ASR position)")
for t in r["tags"]:
    if "at" not in t: continue
    near=[(b-a,a) for a,b in runs if abs((a+b)/2-t["at"])<1.2]
    g=max(near) if near else (0,0)
    print(f"  {t['tag'][:40]:<40} @{t['at']:7.1f}  longest gap {g[0]:.3f} at {g[1]:.2f}")
