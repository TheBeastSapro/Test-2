"""Measure, in a mastered WAV, the silence before/after each chapter title and at
each [short pause] tag. Word positions from ASR; gap lengths from the energy
envelope (ASR spans are contiguous, so they cannot measure gaps)."""
import json, re, sys, numpy as np, soundfile as sf
from faster_whisper import WhisperModel
AUD=sys.argv[1]; OUT=sys.argv[2]; FLOOR=float(sys.argv[3]) if len(sys.argv)>3 else -50
W=".vo_The_Most_Disturbing_Space_Theories_Explained_Like_Youre_5"
def N(t): return re.sub(r"[^a-z0-9 ]","",t.lower().replace("-"," "))
y,sr=sf.read(AUD,always_2d=True); y=np.abs(y).max(1)
hop=int(0.005*sr); env=20*np.log10(np.array([y[i:i+hop].max() for i in range(0,len(y)-hop,hop)])+1e-12)
quiet=env<FLOOR
def gap_between(t0,t1):  # longest quiet run in [t0-0.15, t1+0.15]
    a,b=int((t0-0.15)/0.005),int((t1+0.15)/0.005); best=(0,None);s=None
    for i in range(max(0,a),min(len(quiet),b)):
        if quiet[i] and s is None: s=i
        if (not quiet[i] or i==b-1) and s is not None:
            if i-s>best[0]: best=(i-s,(s*0.005,i*0.005)); 
            s=None
    return best[0]*0.005, best[1]
m=WhisperModel("distil-large-v3",device="cpu",compute_type="float32")
segs,_=m.transcribe(AUD,word_timestamps=True,language="en",beam_size=5,condition_on_previous_text=False)
ws=[(N(w.word),w.start,w.end) for s in segs for w in s.words]; ws=[w for w in ws if w[0]]
toks=[];
for w,a,b in ws:
    for t in w.split(): toks.append((t,a,b))
tt=[t[0] for t in toks]
def find(seq,start=0):
    seq=N(seq).split()
    for i in range(start,len(tt)-len(seq)+1):
        if sum(x==y for x,y in zip(tt[i:i+len(seq)],seq))>=max(2,len(seq)-1): return i
    return None
res={"headings":[],"tags":[]}
heads=[l[3:].strip() for l in open("script.md") if l.startswith("## ")]
pos=0
for h in heads:
    i=find(h,pos)
    if i is None: res["headings"].append({"title":h,"found":False}); continue
    n=len(N(h).split()); pos=i+n
    before=gap_between(toks[i-1][2],toks[i][1]) if i>0 else (None,None)
    after=gap_between(toks[i+n-1][2],toks[i+n][1])
    res["headings"].append({"title":h,"start":toks[i][1],"before":before[0],"before_run":before[1],"after":after[0],"after_run":after[1]})
tags=json.load(open("tags.json"))["words"]
for k,v in tags.items():
    if "[short pause]" not in v: continue
    pre=N(v.split("[short pause]")[0].replace("[deadpan]","").replace("[chuckles]","")).split()
    post=N(v.split("[short pause]")[1]).split()
    i=find(" ".join(pre[-3:]+post[:2]))
    if i is None: res["tags"].append({"tag":k,"found":False}); continue
    j=i+len(pre[-3:])
    g=gap_between(toks[j-1][2],toks[j][1])
    res["tags"].append({"tag":f"{' '.join(pre[-2:])} ‖ {' '.join(post[:2])}","at":toks[j][1],"gap":g[0],"run":g[1]})
# comma reference: median gap at script commas that carry no tag
json.dump(res,open(OUT,"w"),indent=1)
for h in res["headings"]: print("H",h)
for t in res["tags"]: print("T",t)
