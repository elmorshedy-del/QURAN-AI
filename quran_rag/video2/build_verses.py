"""Per-verse data for the dot field in story.html: all 6,236 verses in the Egyptian order of revelation.

Each verse is [surah, ayah, words, flags, mushafIndex]; flags: 1 = contains «رب», 2 = contains «الله»,
4 = the oath verse of a surah that opens with an oath, 8 = ends on a divine-name pair (e.g. «غفور رحيم»).
Usage: python3 build_verses.py  (writes verses.js)
"""
import collections, json, pathlib, re

HERE = pathlib.Path(__file__).parent
BASE = HERE.parent
CH = {int(k): v for k, v in json.load(open(BASE / "chronology.json")).items()}
AYAHS = [json.loads(l) for l in open(BASE / "quran.jsonl", encoding="utf-8")]
BASMALA = "بسم الله الرحمن الرحيم"
ATTRS = {"عليم", "حكيم", "غفور", "رحيم", "سميع", "بصير", "عزيز", "خبير", "قدير", "حليم", "حميد", "واسع",
         "شديد", "لطيف", "تواب", "رءوف", "مجيد", "قوي", "شكور", "علي", "غني", "ودود"}
bare = lambda s: re.sub(r"[ً-ٰٟۡ]", "", s or "")

words, flags, last_noun = collections.Counter(), collections.Counter(), {}
for line in open(BASE / "raw/morphology/quran-morphology.txt", encoding="utf-8"):
    loc, form, tag, f = line.rstrip("\n").split("\t")
    s, a, w, seg = map(int, loc.split(":"))
    if seg == 1:
        words[(s, a)] += 1
    m = re.search(r"LEM:([^|]+)", f)
    if tag == "N" and m:
        lem = bare(m.group(1))
        if lem == "رب": flags[(s, a)] |= 1
        if lem == "الله": flags[(s, a)] |= 2
        last_noun[(s, a)] = lem
for k, lem in last_noun.items():
    if lem in ATTRS:
        flags[k] |= 8

plain = {}
for a in AYAHS:
    t = a["arabic_plain"]
    if a["ayah"] == 1 and a["surah"] not in (1, 9) and t.startswith(BASMALA):
        t = t[len(BASMALA):]
    plain[(a["surah"], a["ayah"])] = " ".join(re.sub(r"[^ء-ي ]", "", t).split())
ayah_count = collections.Counter(a["surah"] for a in AYAHS)
for s in range(1, 115):  # same oath rule as patterns.py; mark the ayah that carries the oath
    first = " ".join(plain.get((s, a), "") for a in (1, 2)).split()[:3]
    if any(w.startswith("وال") for w in first) or "أقسم" in first:
        a = 1 if any(w.startswith("وال") or w == "أقسم" for w in plain[(s, 1)].split()[:3]) else 2
        flags[(s, a)] |= 4

mushaf = [(a["surah"], a["ayah"]) for a in AYAHS]
mushaf_idx = {k: i for i, k in enumerate(mushaf)}
order = sorted(CH, key=lambda s: CH[s]["egyptian"])
verses = [[s, a, words[(s, a)], flags[(s, a)], mushaf_idx[(s, a)]] for s in order for a in range(1, ayah_count[s] + 1)]

starts = {}  # first verse index of each surah in revelation order
for i, v in enumerate(verses):
    starts.setdefault(v[0], i)
meccan_end = next(i for i, v in enumerate(verses) if v[0] == 2)  # Al-Baqarah opens the Medinan period
last24 = starts[order[90]]
out = {"verses": verses, "surahStart": starts, "meccanEnd": meccan_end, "last24Start": last24,
       "qalam": [starts[68], starts[68] + ayah_count[68]], "debt": next(i for i, v in enumerate(verses) if v[:2] == [2, 282])}
(HERE / "verses.js").write_text("const VERSES = " + json.dumps(out, separators=(",", ":")) + ";\n", encoding="utf-8")
c = collections.Counter()
for v in verses:
    for b, name in ((1, "rabb"), (2, "allah"), (4, "oath"), (8, "names")):
        if v[3] & b: c[name] += 1
print(len(verses), "verses | flags:", dict(c), "| Meccan verses:", meccan_end, "| last 24 surahs start at", last24,
      "| Al-Qalam", out["qalam"], "| 2:282 at", out["debt"])
q = [v for v in verses[out["qalam"][0]:out["qalam"][1]]]
print("Al-Qalam check: verses with رب", sum(1 for v in q if v[3] & 1), "| with الله", sum(1 for v in q if v[3] & 2))
