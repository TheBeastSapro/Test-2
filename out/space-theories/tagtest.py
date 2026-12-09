"""Render only the listed sections into the real parts dir (generate.to_render would
render every missing section on an empty dir — obs 30). Same sections, lexicon and
tts() call as generate.py, so the takes drop into the full run by index."""
import argparse, json, os, sys
sys.path.insert(0, "/home/user/Test-2/.claude/skills/explaintory-voiceover/scripts")
import generate as gen, pronounce
ap = argparse.ArgumentParser()
ap.add_argument("--work", required=True); ap.add_argument("--profile", required=True)
ap.add_argument("--lexicon", required=True); ap.add_argument("--find", nargs="+", required=True)
ap.add_argument("--approval", default=""); ap.add_argument("--send", action="store_true")
a = ap.parse_args()
prof = gen.load_profile(a.profile)
raw = open(os.path.join(a.work, "narration_source.txt"), encoding="utf-8").read()
secs = gen.build_sections(raw, False, 450, False)
used = pronounce.apply_to_sections(secs, pronounce.load_lexicon(a.lexicon))
print("tags placed:", sum(used.values()), "of", len(pronounce.load_lexicon(a.lexicon)))
idx = []
for f in a.find:
    hit = [i for i, s in enumerate(secs) if f in s["text"]]
    assert len(hit) == 1, (f, hit); idx.append(hit[0])
due = sum(secs[i]["chars"] for i in idx)
for i in idx:
    print(f"  sec {i+1} ({secs[i]['chars']} chars): {' '.join(secs[i]['send_text'].split())}")
print(f"TOTAL {due} chars")
if not a.send: sys.exit(0)
if not a.approval.strip(): sys.exit("no approval quote — not sending")
parts = os.path.join(a.work, "parts"); os.makedirs(parts, exist_ok=True)
cl = gen.client(prof); spend = os.path.join(a.work, "spend.json")
gen.log(f"approved by Sapro: “{a.approval}” — sending {due} chars")
ids_path = os.path.join(parts, "request_ids.json")
ids = json.load(open(ids_path)) if os.path.isfile(ids_path) else {}
for i in idx:
    audio, rid = gen.tts(cl, prof, secs, i, [])
    gen.record_spend(spend, secs[i]["chars"], i)
    open(os.path.join(parts, f"sec_{i:03d}.mp3"), "wb").write(audio)
    ids[str(i)] = rid; print("wrote", i, len(audio), rid)
json.dump(ids, open(ids_path, "w"), indent=1)
