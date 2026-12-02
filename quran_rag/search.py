"""Lookup:
  python3 search.py 2:255            ayah (also 2:1-5)
  python3 search.py "patience"       word in English / plain Arabic text
  python3 search.py tafsir 2:255     Ibn Kathir (English) for that ayah
  python3 search.py tafsir-ar 2:255  Ibn Kathir (Arabic)
  python3 search.py tafsir "Musa"    word search inside the English tafsir"""
import json, pathlib, re, sys
base = pathlib.Path(__file__).parent
args = sys.argv[1:]
load = lambda f: [json.loads(l) for l in open(base/f, encoding="utf-8")]
ref_re = lambda q: re.fullmatch(r"(\d+):(\d+)(?:-(\d+))?", q)

if args and args[0] in ("tafsir", "tafsir-ar"):
    rows = load("tafsir_ibn_kathir_ar.jsonl" if args[0] == "tafsir-ar" else "tafsir_ibn_kathir_en.jsonl")
    q = " ".join(args[1:]).strip(); m = ref_re(q)
    if m:
        s, a, b = int(m[1]), int(m[2]), int(m[3] or m[2])
        hits = [r for r in rows if r["surah"] == s and r["ayah_start"] <= b and r["ayah_end"] >= a]
    else:
        hits = [r for r in rows if q.lower() in r["text"].lower()]
    for r in hits:
        print(f"=== Ibn Kathir {r['ref']} ===\n{r['text']}\n")
else:
    rows = load("quran.jsonl")
    q = " ".join(args).strip(); m = ref_re(q)
    if m:
        s, a, b = int(m[1]), int(m[2]), int(m[3] or m[2])
        hits = [r for r in rows if r["surah"] == s and a <= r["ayah"] <= b]
    else:
        hits = [r for r in rows if q.lower() in r["english"].lower() or q in r["arabic_plain"]]
    for r in hits:
        print(f"[{r['ref']}] {r['surah_name_en']}\n  {r['arabic']}\n  {r['english']}\n")
print(f"{len(hits)} result(s)", file=sys.stderr)
