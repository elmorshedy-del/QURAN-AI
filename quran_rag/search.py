"""Quick lookup: python3 search.py 2:255 | python3 search.py "patience" | python3 search.py صبر"""
import json, pathlib, re, sys
q = " ".join(sys.argv[1:]).strip()
rows = [json.loads(l) for l in open(pathlib.Path(__file__).parent/"quran.jsonl", encoding="utf-8")]
m = re.fullmatch(r"(\d+):(\d+)(?:-(\d+))?", q)
if m:
    s, a, b = int(m[1]), int(m[2]), int(m[3] or m[2])
    hits = [r for r in rows if r["surah"] == s and a <= r["ayah"] <= b]
else:
    ql = q.lower()
    hits = [r for r in rows if ql in r["english"].lower() or q in r["arabic_plain"]]
for r in hits:
    print(f"[{r['ref']}] {r['surah_name_en']}\n  {r['arabic']}\n  {r['english']}\n")
print(f"{len(hits)} result(s)", file=sys.stderr)
