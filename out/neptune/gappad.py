import json,sys,numpy as np,soundfile as sf
src,plan_f,dst=sys.argv[1:4]
x,sr=sf.read(src,always_2d=True); sub=sf.info(src).subtype
plan=json.load(open(plan_f)); out=[];prev=0;ins=[]
for p in plan:
    pad=round(p['break']-p['len'],3)
    if pad<=0: continue
    m=int((p['start']+p['len']/2)*sr)
    assert np.all(np.abs(x[m-480:m+480])<10**(-80/20)), f"midpoint of gap {p['after']} not silent"
    n=int(round(pad*sr)); out+= [x[prev:m], np.zeros((n,x.shape[1]))]; ins.append((m,n)); prev=m
out.append(x[prev:]); y=np.concatenate(out)
keep=np.ones(len(y),bool); shift=0
for m,n in ins: keep[m+shift:m+shift+n]=False; shift+=n
assert np.array_equal(y[keep],x), "samples outside inserts changed"
sf.write(dst,y,sr,subtype=sub); print(f"{len(ins)} gaps padded, +{shift/sr:.2f}s, {len(y)/sr:.2f}s")
