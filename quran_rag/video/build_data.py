"""Builds data.js for the 'inner clock' video: per-surah signals in the Egyptian revelation order.

Usage: python3 build_data.py   (needs ../quran.jsonl, ../chronology.json, ../raw/morphology/quran-morphology.txt)
"""
import collections, json, pathlib, re

HERE = pathlib.Path(__file__).parent
BASE = HERE.parent
BASMALA = "بسم الله الرحمن الرحيم"
AYAHS = [json.loads(l) for l in open(BASE / "quran.jsonl", encoding="utf-8")]
CH = {int(k): v for k, v in json.load(open(BASE / "chronology.json")).items()}


def bare(s):
    return re.sub(r"[ً-ٰٟۡ]", "", s or "")


words = collections.Counter()
lem = collections.defaultdict(collections.Counter)
last_noun = {}
for line in open(BASE / "raw/morphology/quran-morphology.txt", encoding="utf-8"):
    loc, form, tag, f = line.rstrip("\n").split("\t")
    s, a, w, seg = map(int, loc.split(":"))
    if seg == 1:
        words[s] += 1
    m = re.search(r"LEM:([^|]+)", f)
    if tag == "N" and m:
        lem[s][bare(m.group(1))] += 1
        last_noun[(s, a)] = bare(m.group(1))

ATTRS = {"عليم", "حكيم", "غفور", "رحيم", "سميع", "بصير", "عزيز", "خبير", "قدير", "حليم", "حميد", "واسع",
         "شديد", "لطيف", "تواب", "رءوف", "مجيد", "قوي", "شكور", "علي", "غني", "ودود"}
ayahs = collections.Counter(a["surah"] for a in AYAHS)
attr = collections.Counter(s for (s, a), n in last_noun.items() if n in ATTRS)

plain, uth = {}, {}
for a in AYAHS:
    k = (a["surah"], a["ayah"])
    p, u = a["arabic_plain"], a["arabic"]
    if a["ayah"] == 1 and a["surah"] not in (1, 9):
        if p.startswith(BASMALA):
            p = p[len(BASMALA):]
        if u.startswith("بِسْمِ"):
            u = u.split(" ", 4)[4]
    plain[k] = " ".join(re.sub(r"[^ء-ي ]", "", p).split())
    uth[k] = u.strip()


def oath_text(s):
    # same rule as patterns.py: an oath word among the first three words of ayahs 1-2
    first = " ".join(plain.get((s, a), "") for a in (1, 2)).split()[:3]
    if not (any(w.startswith("وال") for w in first) or "أقسم" in first):
        return None
    for a in (1, 2):  # the ayah that carries the oath, shown without stand-alone pause marks
        ws = [w for w in uth[(s, a)].split() if re.search(r"[ء-ي]", w)]
        wa = [i for i, w in enumerate(ws) if w.startswith("وَٱل")]
        qasam = [i for i, w in enumerate(ws) if "قْسِمُ" in w]
        if wa or qasam:
            start = wa[0] if wa else max(0, qasam[0] - 1)  # include the "لَآ" before "أُقْسِمُ"
            phrase = ws[start:start + (3 if wa else 4)]   # a complete short oath phrase
            return {"text": " ".join(phrase), "ref": f"[{NAMES[s - 1]}: {ar_digits(a)}]"}
    return None


tz = open(BASE / "raw/meta/quran-data.js", encoding="utf-8").read().split("QuranData.Sura")[1].split("];")[0]
NAMES = re.findall(r"\[\d+, \d+, \d+, \d+, '([^']*)'", tz)


def ar_digits(n):
    return str(n).translate(str.maketrans("0123456789", "٠١٢٣٤٥٦٧٨٩"))


order = sorted(CH, key=lambda s: CH[s]["egyptian"])


def rolling(num, den, w, scale=1.0):
    out = []
    for i in range(len(order)):
        win = order[max(0, i - w): i + w + 1]
        out.append(round(scale * sum(num[s] for s in win) / max(1, sum(den[s] for s in win)), 3))
    return out


data = {
    "order": order,                                   # surah numbers, earliest revealed first
    "wpa": [round(words[s] / ayahs[s], 2) for s in order],
    "wpaSmooth": rolling(words, ayahs, 6),
    "rabbK": rolling({s: lem[s]["رب"] for s in order}, words, 10, 1000),
    "allahK": rolling({s: lem[s]["الله"] for s in order}, words, 10, 1000),
    "attrShare": rolling(attr, ayahs, 10, 100),
    "oath": [oath_text(s) for s in order],
    "ayahs": [ayahs[s] for s in order],
    "stages": {  # Egyptian-order bins of 48/21/21/24 surahs (see PATTERNS.md)
        "wpa": [8.1, 13.0, 13.5, 18.1], "rabb": [17.4, 16.0, 10.7, 6.4], "allah": [13.3, 23.5, 42.1, 59.3],
        "oath": ["17/48", "4/21", "2/21", "0/24"], "attr": [3, 6, 9, 17]},
    # exact Uthmani text for every on-screen quote, taken from the dataset (never retyped)
    "quotes": {
        "fajr": {"text": uth[(89, 1)] + " ۝ " + uth[(89, 2)], "ref": "[الفجر: ١-٢]"},
        "alaq": {"text": uth[(96, 1)], "ref": "[العلق: ١]"},
        "baqara173": {"text": " ".join(uth[(2, 173)].split()[-4:]), "ref": "[البقرة: ١٧٣]"},  # its closing words
    },
}
(HERE / "data.js").write_text("const DATA = " + json.dumps(data, ensure_ascii=False) + ";\n", encoding="utf-8")
print("surahs:", len(order), "| oath openings:", sum(o is not None for o in data["oath"]),
      "| wpa range:", min(data["wpa"]), max(data["wpa"]),
      "| rabbK", data["rabbK"][0], "->", data["rabbK"][-1], "| allahK", data["allahK"][0], "->", data["allahK"][-1],
      "| attr", data["attrShare"][0], "->", data["attrShare"][-1])
print("oaths:", [(o["text"], o["ref"]) for o in data["oath"] if o])
