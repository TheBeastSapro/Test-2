import sys, numpy as np, soundfile as sf, subprocess, torch, torchaudio, re
from faster_whisper import WhisperModel
W=".vo_The_Most_Disturbing_Space_Theories_Explained_Like_Youre_5/parts"
S="/tmp/claude-0/s/967513381065/scratchpad"
bundle=torchaudio.pipelines.MMS_FA; fa=bundle.get_model(); tok=bundle.get_tokenizer(); al=bundle.get_aligner()
asr=WhisperModel("distil-large-v3",device="cpu",compute_type="float32")
def norm(t): return re.sub(r"[^a-z' ]"," ",t.lower()).split()
def score(wav, words):
    with torch.inference_mode():
        em,_=fa(wav)
        toks=tok([w.replace("'","") for w in words])
        spans=al(em[0],toks)
    lp=em[0].log_softmax(-1) if em[0].max()>0 else em[0]
    out=[]
    for w,sp in zip(words,spans):
        out.append((w, float(np.mean([s.score for s in sp])), sp[0].start*bundle.sample_rate/1000*0+sp[0].start, sp[-1].end))
    tot=sum(sum(s.score for s in sp) for sp in spans)
    return out
CASES=[  # section(1-based), anchor word in heard text, list of candidate word sequences for the window
 (1, None, ["milky way and andromeda","nookie way and andromeda"]),
 (6, "hidden", ["a hidden pull is dragging","a hidden pole is dragging"]),
 (7, "part", ["part of the pull is a huge","part of the pole is a huge"]),
 (3, "andromeda", ["andromeda drifts sideways across","andromeda drift sideways across"]),
 (51,"photo", ["one real photo and nine hundred ninety nine paintings","one real photo and ninety nine paintings"]),
 (35,"atoms", ["the atoms we're made of","the atoms were made of"]),
]
for sec,anchor,cands in CASES:
    src=f"{W}/sec_{sec-1:03d}.mp3"; wav16=f"{S}/fa{sec}.wav"
    subprocess.run(["ffmpeg","-v","error","-y","-i",src,"-ac","1","-ar","16000",wav16],check=True)
    y,sr=sf.read(wav16,dtype="float32")
    segs,_=asr.transcribe(wav16,word_timestamps=True,language="en",beam_size=5,condition_on_previous_text=False)
    ws=[w for s in segs for w in s.words]
    if anchor:
        k=[i for i,w in enumerate(ws) if anchor in w.word.lower()][0]
        n=len(cands[0].split())
        a=max(0,ws[k].start-0.25); b=ws[min(len(ws)-1,k+n+1)].end+0.1
        # crop to roughly the candidate span: anchor start to ~len words later
    else:
        a,b=0,len(y)/sr
    clip=torch.tensor(y[int(a*sr):int(b*sr)]).unsqueeze(0)
    print(f"\n== sec {sec} window {a:.2f}-{b:.2f}  heard: {' '.join(w.word for w in ws if a<=w.start<=b)}")
    for c in cands:
        # pad candidate with the heard context words that fall inside the window but outside the candidate
        try:
            r=score(clip,c.split())
            print(f"   {c:<55} mean/char per word: "+" ".join(f"{w}:{s:.2f}" for w,s,_,_ in r)+f"  | total {sum(s for _,s,_,_ in r):.2f}")
        except Exception as e: print("   ",c,"ERR",e)
    if sec==51:
        for w in ws:
            if a<=w.start<=b: print(f"     {w.word:<12}{w.start:6.2f}-{w.end:6.2f} ({w.end-w.start:.2f}s) p={w.probability:.2f}")
