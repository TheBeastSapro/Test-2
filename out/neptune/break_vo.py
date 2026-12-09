#!/usr/bin/env python3
"""Unsplit v4 voiceover driven by explicit <break time="Xs" /> tags.

The script's Voiceover tab has no chapter headings: it marks every pause it wants
with an SSML-style break tag. Those tags are honoured here as EXACT stitched silence,
not sent to the model (whether v4 obeys a break tag is untested, and a tag the model
reads aloud or ignores would cost a re-render). "Unsplit" = one TTS request per
break-delimited segment; no other chunking.

  --plan            print segments, gaps, cost and calibration; spend nothing
  --generate        render missing segments (needs --approval with Sapro's words)
  --stitch          stitch with each gap = the break's TOTAL heard silence

Writes the same work-dir layout voiceover.py uses, so --from check / --from master
run on top of it.
"""
import argparse, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SK = os.path.join(HERE, "..", "..", ".claude", "skills", "explaintory-voiceover", "scripts")
sys.path.insert(0, os.path.abspath(SK))
import generate as gen  # noqa: E402

BREAK = re.compile(r'\s*<break time="([\d.]+)s"\s*/>\s*')


def segments(raw):
    parts = BREAK.split(raw)
    texts, gaps = parts[0::2], [float(x) for x in parts[1::2]]
    out = []
    for i, t in enumerate(texts):
        t = re.sub(r"\n{3,}", "\n\n", t.strip())
        if not t:
            continue
        out.append({"index": len(out), "text": t, "send_text": t, "is_heading": False,
                    "is_cta": False, "after_silent_heading": False, "chars": len(t),
                    "break_after": gaps[i] if i < len(gaps) else None})
    return out


def stitch(parts_dir, sections, out_path, scale, rate=gen.SR):
    """Gap after section i = break_after * scale, as TOTAL silence (tail of i +
    lead of i+1 + inserted). Excess model padding is trimmed, never into sound."""
    pcm = bytearray()
    marks, gaps = [], []
    for i, sec in enumerate(sections):
        take = gen._edge_fade(gen._decode(os.path.join(parts_dir, f"sec_{i:03d}.mp3"), rate), rate)
        ins = 0.0
        if i:
            target = sections[i - 1]["break_after"] * scale
            tail = gen._edge_silence(bytes(pcm), rate, lead=False)
            lead = gen._edge_silence(take, rate, lead=True)
            if tail + lead > target:
                cut = min(tail + lead - target, max(tail - 0.02, 0.0))
                n = int(round(cut * rate)) * 2
                if n:
                    del pcm[len(pcm) - n:]
                    marks[-1]["end"] = round(len(pcm) / 2 / rate, 3)
                tail -= cut
                if tail + lead > target:
                    cut2 = min(tail + lead - target, max(lead - 0.02, 0.0))
                    take = take[int(round(cut2 * rate)) * 2:]
                    lead -= cut2
            ins = max(target - tail - lead, 0.0)
            pcm += b"\x00\x00" * int(round(ins * rate))
            gaps.append({"after": i - 1, "break": sections[i - 1]["break_after"],
                         "target": round(target, 3), "total": round(tail + lead + ins, 3),
                         "inserted": round(ins, 3)})
        start = len(pcm) / 2 / rate
        pcm += take
        marks.append({"index": i, "start": round(start, 3), "end": round(len(pcm) / 2 / rate, 3)})
    raw = out_path + ".raw"
    open(raw, "wb").write(bytes(pcm))
    gen.run(["ffmpeg", "-v", "error", "-f", "s16le", "-ar", str(rate), "-ac", "1",
             "-i", raw, out_path, "-y"])
    os.unlink(raw)
    return marks, gaps


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--script", required=True)
    ap.add_argument("--work", required=True)
    ap.add_argument("--profile", required=True)
    ap.add_argument("--plan", action="store_true")
    ap.add_argument("--generate", action="store_true")
    ap.add_argument("--regen", help="1-based segment numbers to re-render")
    ap.add_argument("--stitch", action="store_true")
    ap.add_argument("--gap-scale", type=float, default=1.0)
    ap.add_argument("--approval", default="")
    ap.add_argument("--approve-spend", type=int, default=0)
    a = ap.parse_args()

    raw = open(a.script, encoding="utf-8").read()
    secs = segments(raw)
    os.makedirs(a.work, exist_ok=True)
    parts = os.path.join(a.work, "parts")
    plain = BREAK.sub(" ", raw)
    plain = re.sub(r"[ \t]+\n", "\n", plain)
    open(os.path.join(a.work, "narration_source.txt"), "w").write(plain)
    lines = [re.sub(r"\s+", " ", p).strip() for p in re.split(r"\n\s*\n", plain) if p.strip()]
    open(os.path.join(a.work, "script_lines.txt"), "w").write("\n".join(lines) + "\n")
    man = os.path.join(a.work, "sections.json")
    prof = gen.load_profile(a.profile)
    total = sum(s["chars"] for s in secs)

    if a.plan:
        sent, forced = gen.settings_for(prof["model"], prof["settings"])
        print(f"{len(secs)} segments (one request each) · {total:,} chars")
        for s in secs:
            t = " ".join(s["text"].split())
            print(f"  {s['index']+1:>2}  {s['chars']:>5}  break after "
                  f"{('%.1fs' % s['break_after']) if s['break_after'] else 'END':>5}  {t[:60]}…")
        print("calibration:", prof["voice_id"], prof["model"], sent,
              "(forced for model: %s)" % forced)
        return
    json.dump({"sections": secs}, open(man, "w"), indent=1, ensure_ascii=False)

    if a.generate:
        gen.check_profile(prof)
        only = [int(x) - 1 for x in a.regen.split(",")] if a.regen else None
        todo = gen.to_render(secs, parts, only)
        due = sum(secs[i]["chars"] for i in todo)
        spend = os.path.join(a.work, "spend.json")
        already = max(0, gen.spend_so_far(spend))
        if due and not a.approval.strip():
            sys.exit(f"STOPPED: {len(todo)} segment(s), {due:,} chars, not approved. "
                     "Pass --approval with Sapro's words.")
        if due > a.approve_spend - already:
            sys.exit(f"STOPPED: {due:,} chars due, {a.approve_spend - already:,} left of approval.")
        gen.log(f"approved by Sapro: “{a.approval.strip()[:90]}” — sending {due:,} chars")
        gen.generate_sections(prof, secs, parts, only,
                              on_spend=lambda n, i: gen.record_spend(spend, n, i))

    if a.stitch:
        out = os.path.join(a.work, "raw_stitched.wav")
        marks, gaps = stitch(parts, secs, out, a.gap_scale)
        for s, m in zip(secs, marks):
            s.update(start=m["start"], end=m["end"])
        json.dump({"sections": secs, "gaps": gaps}, open(man, "w"), indent=1, ensure_ascii=False)
        for g in gaps:
            gen.log(f"after seg {g['after']+1}: break {g['break']}s target {g['target']}s "
                    f"total {g['total']}s ({g['inserted']}s inserted)")
        gen.log(f"stitched {marks[-1]['end']:.1f}s -> {out}")


if __name__ == "__main__":
    main()
