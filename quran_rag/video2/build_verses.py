"""Data for story.html: every verse in the Egyptian order of revelation, the five measurements per stage,
and the random-order test.

Each verse is [surah, ayah, words, flags, mushafIndex]; flags: 1 = contains «رب», 2 = contains «الله»,
4 = the oath verse of a surah that opens with an oath, 8 = ends on a name of God (its last noun is one of ATTRS,
e.g. «عليم», «غفور رحيم»).
Stages: the first 48 surahs revealed, the next 21, the next 21, the last 24 (the sizes of Nöldeke's four periods).
Measurements per stage: words per verse, «رب» and «الله» per 1,000 words, share of surahs that open with an oath,
share of verses that end on a name of God. The random-order test shuffles the 114 surahs 2,000,000 times and counts
the orders in which all five measurements move step by step in the same directions as in the recorded order
(patterns.py runs the same test). Usage: python3 build_verses.py  (writes verses.js)
"""
import collections, json, pathlib, re
import numpy as np

HERE = pathlib.Path(__file__).parent
BASE = HERE.parent
CH = {int(k): v for k, v in json.load(open(BASE / "chronology.json")).items()}
AYAHS = [json.loads(l) for l in open(BASE / "quran.jsonl", encoding="utf-8")]
BASMALA = "بسم الله الرحمن الرحيم"
ATTRS = {"عليم", "حكيم", "غفور", "رحيم", "سميع", "بصير", "عزيز", "خبير", "قدير", "حليم", "حميد", "واسع",
         "شديد", "لطيف", "تواب", "رءوف", "مجيد", "قوي", "شكور", "علي", "غني", "ودود"}
bare = lambda s: re.sub(r"[ً-ٰٟۡ]", "", s or "")

words, flags, last_noun = collections.Counter(), collections.Counter(), {}
rabb_n, allah_n = collections.Counter(), collections.Counter()      # per surah
for line in open(BASE / "raw/morphology/quran-morphology.txt", encoding="utf-8"):
    loc, form, tag, f = line.rstrip("\n").split("\t")
    s, a, w, seg = map(int, loc.split(":"))
    if seg == 1:
        words[(s, a)] += 1
    m = re.search(r"LEM:([^|]+)", f)
    if tag == "N" and m:
        lem = bare(m.group(1))
        if lem == "رب": flags[(s, a)] |= 1; rabb_n[s] += 1
        if lem == "الله": flags[(s, a)] |= 2; allah_n[s] += 1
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
oath_open = set()
for s in range(1, 115):  # same oath rule as patterns.py; mark the ayah that carries the oath
    first = " ".join(plain.get((s, a), "") for a in (1, 2)).split()[:3]
    if any(w.startswith("وال") for w in first) or "أقسم" in first:
        oath_open.add(s)
        a = 1 if any(w.startswith("وال") or w == "أقسم" for w in plain[(s, 1)].split()[:3]) else 2
        flags[(s, a)] |= 4

mushaf = [(a["surah"], a["ayah"]) for a in AYAHS]
mushaf_idx = {k: i for i, k in enumerate(mushaf)}
order = sorted(CH, key=lambda s: CH[s]["egyptian"])
verses = [[s, a, words[(s, a)], flags[(s, a)], mushaf_idx[(s, a)]] for s in order for a in range(1, ayah_count[s] + 1)]

starts = {}  # first verse index of each surah in revelation order
for i, v in enumerate(verses):
    starts.setdefault(v[0], i)

# ---- the five measurements, per stage, for any order of the surahs
SURAHS = list(range(1, 115))
M = np.array([[sum(words[(s, a)] for a in range(1, ayah_count[s] + 1)), ayah_count[s], rabb_n[s], allah_n[s],
               s in oath_open, sum(1 for a in range(1, ayah_count[s] + 1) if flags[(s, a)] & 8)] for s in SURAHS], float)
B = [0, 48, 69, 90, 114]
SIZES = np.array([B[k + 1] - B[k] for k in range(4)])
KEYS = ["length", "lord", "allah", "oath", "names"]
UP = {"length": True, "lord": False, "allah": True, "oath": False, "names": True}


def stages(P):
    """P: (n, 114) arrays of row indexes into M (an order of the surahs) -> {measurement: (n, 4) stage values}."""
    X = M[P]
    C = np.concatenate([np.zeros((len(P), 1, M.shape[1])), np.cumsum(X, 1)], 1)
    T = np.stack([C[:, B[k + 1]] - C[:, B[k]] for k in range(4)], 1)
    w, a, r, al, o, nm = (T[..., j] for j in range(6))
    return {"length": w / a, "lord": 1000 * r / w, "allah": 1000 * al / w, "oath": 100 * o / SIZES, "names": 100 * nm / a}


def stepwise(st):
    """Boolean (n,) per measurement: moves step by step in the recorded order's direction."""
    d = {k: np.diff(v, axis=1) for k, v in st.items()}
    return {k: np.all(d[k] > 0, 1) if UP[k] else np.all(d[k] < 0, 1) for k in KEYS}


recorded = np.array([[s - 1 for s in order]])
real = {k: [round(float(x), 3) for x in v[0]] for k, v in stages(recorded).items()}
assert all(stepwise(stages(recorded)).values())

rng = np.random.default_rng(1)  # the same draw as patterns.py
total, hits, chunk = 2_000_000, 0, 100_000
for _ in range(total // chunk):
    ok = stepwise(stages(np.argsort(rng.random((chunk, 114)), 1)))
    hits += int(np.logical_and.reduce([ok[k] for k in KEYS]).sum())

show = np.argsort(np.random.default_rng(7).random((8, 114)), 1)  # a few random orders, shown on screen as they are
show_ok = stepwise(stages(show))
# the first and the last order stay on screen for a few seconds, the others flash by: keep a chance alignment of
# one measurement (about 1 in 33 each) in the middle of the sequence, so the two orders that linger are typical
chance = [j for j in range(len(show)) if any(show_ok[k][j] for k in KEYS)]
plain_ = [j for j in range(len(show)) if j not in chance]
show = show[plain_[:1] + chance + plain_[1:]] if len(plain_) >= 2 else show
show_st, show_ok = stages(show), stepwise(stages(show))
shuffles = [{"order": [SURAHS[i] for i in p], "values": {k: [round(float(x), 3) for x in show_st[k][j]] for k in KEYS},
             "stepwise": {k: bool(show_ok[k][j]) for k in KEYS}} for j, p in enumerate(show)]

meccan_end = next(i for i, v in enumerate(verses) if v[0] == 2)  # Al-Baqarah opens the Medinan period
out = {"verses": verses, "surahStart": starts, "meccanEnd": meccan_end,
       "qalam": [starts[68], starts[68] + ayah_count[68]],
       "stageVerses": [starts[order[b]] if b < 114 else len(verses) for b in B],
       "stages": {"surahs": SIZES.tolist(), "real": real, "up": UP}, "test": {"total": total, "hits": hits},
       "shuffles": shuffles}
(HERE / "verses.js").write_text("const VERSES = " + json.dumps(out, ensure_ascii=False, separators=(",", ":")) + ";\n",
                                encoding="utf-8")
print(len(verses), "verses | stage starts (verse index):", out["stageVerses"], "| Al-Qalam", out["qalam"])
print("recorded order:", json.dumps(real))
print(f"random orders with all five step by step: {hits} of {total:,}")
print("shown random orders, measurements that happen to move step by step:",
      [sum(s["stepwise"].values()) for s in shuffles])
