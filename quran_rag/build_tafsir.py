"""Turn raw Ibn Kathir per-surah files into passage-level JSONL + per-surah markdown.
Ibn Kathir often explains several ayahs in one passage; the raw data repeats it per ayah,
so consecutive identical texts are merged into one passage with a ref range."""
import json, pathlib
base = pathlib.Path(__file__).parent
for lang in ["en", "ar"]:
    out = open(base/f"tafsir_ibn_kathir_{lang}.jsonl", "w", encoding="utf-8")
    md_dir = base/"tafsir"/lang; md_dir.mkdir(parents=True, exist_ok=True)
    n = 0
    for s in range(1, 115):
        rows = sorted(json.load(open(base/"raw"/"tafsir"/lang/f"{s}.json")), key=lambda x: x["ayah"])
        passages = []
        for r in rows:
            t = r["text"].strip()
            if passages and passages[-1]["text"] == t:
                passages[-1]["ayah_end"] = r["ayah"]
            else:
                passages.append({"surah": s, "ayah_start": r["ayah"], "ayah_end": r["ayah"], "text": t})
        md = [f"# Tafsir Ibn Kathir ({lang}) — Surah {s}", ""]
        for p in passages:
            a, b = p["ayah_start"], p["ayah_end"]
            p["ref"] = f"{s}:{a}" if a == b else f"{s}:{a}-{b}"
            out.write(json.dumps({"ref": p["ref"], **p}, ensure_ascii=False) + "\n"); n += 1
            md += [f"## {p['ref']}", "", p["text"], ""]
        (md_dir/f"{s:03d}.md").write_text("\n".join(md), encoding="utf-8")
    print(lang, n, "passages")
