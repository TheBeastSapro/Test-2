# Neptune read-check triage (7 flags in 6 sections, 0 credits spent)

| Sec | Flag | Evidence | Verdict |
|---|---|---|---|
| 9 | sunlight -> "sunlights" | MMS_FA: script -106.2 vs heard -110.1 vs "sunlight is" -117.9 | script reading, clear |
| 9 | its -> "is" | word-timestamp pass hears "its" (p 0.99) | ASR, clear |
| 12 | Égalité/Fraternité -> "Egality/Fraternity" | MMS_FA: French -98.7 vs English -122.7 | French spoken, clear |
| 13 | its -> "is" | windowed ASR hears "It's" (homophone) | clear; note the voice puts a sentence beat after "close by" |
| 14 | sevenfold -> "fold" | windowed ASR: "seven -fold" | present, clear |
| 16 | moves -> "moved" | MMS_FA tie: -68.0 vs -68.3; ASR "moved" p 0.86 | **LISTEN** — excerpt_moves_vs_moved.mp3 |
| 18 | + "Thank you" at end | RMS -59 to -87 dB after 30.1 s; ASR p 0.09 | Whisper hallucination on silence, clear |
