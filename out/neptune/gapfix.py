import json, sys, numpy as np, soundfile as sf
MASTER=sys.argv[2] if len(sys.argv)>2 else "master.wav"
POST=sys.argv[3] if len(sys.argv)>3 else "post.wav"
TEMPO=float(sys.argv[4]) if len(sys.argv)>4 else 1.05
x, sr = sf.read(MASTER, always_2d=True)
secs = json.load(open("sections.json"))["sections"]
post_len = sf.info(POST).duration
ratio = len(x) / sr / post_len
mono = np.abs(x).max(1)
hop = int(0.01 * sr)
fr = np.array([mono[i:i+hop].max() for i in range(0, len(mono), hop)])
quiet = 20*np.log10(fr + 1e-12) < float(sys.argv[1]) if len(sys.argv) > 1 else 20*np.log10(fr+1e-12) < -55
runs = []; i = 0
while i < len(quiet):
    if quiet[i]:
        j = i
        while j < len(quiet) and quiet[j]: j += 1
        runs.append((i*0.01, j*0.01)); i = j
    else: i += 1
runs = [r for r in runs if r[1]-r[0] >= 0.2]
plan = []
for s, n in zip(secs[:-1], secs[1:]):
    exp = (s["end"] + n["start"]) / 2 / TEMPO * ratio
    near = [r for r in runs if abs((r[0]+r[1])/2 - exp) < 2.0]
    r = max(near, key=lambda r: r[1]-r[0])
    plan.append({"after": s["index"]+1, "break": s["break_after"], "start": round(r[0],2),
                 "len": round(r[1]-r[0],3), "off": round((r[0]+r[1])/2-exp,2)})
for p in plan: print(p)
json.dump(plan, open(sys.argv[5] if len(sys.argv)>5 else "gapplan.json","w"), indent=1)
