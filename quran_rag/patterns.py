"""Reproduces every number in PATTERNS.md.

Needs quran.jsonl, tafsir_ibn_kathir_en.jsonl, chronology.json, raw/meta/quran-data.js and
raw/morphology/quran-morphology.txt (run ./download_morphology.sh first). Usage: python3 patterns.py
"""
import collections, json, math, pathlib, re, unicodedata

BASE = pathlib.Path(__file__).parent
BASMALA = "بسم الله الرحمن الرحيم"
AYAHS = [json.loads(l) for l in open(BASE / "quran.jsonl", encoding="utf-8")]
REV = {a["surah"]: a["revelation"] for a in AYAHS}
ENG = {(a["surah"], a["ayah"]): a["english"] for a in AYAHS}


def bare(s):  # strip diacritics so lemma spellings compare reliably
    return re.sub(r"[ً-ٰٟۡ]", "", s or "")


def nfc(s):  # canonical mark order (shadda/fatha order varies in the source)
    return unicodedata.normalize("NFC", unicodedata.normalize("NFD", s or ""))


def plain_text(a):  # simple script, letters only, basmala kept only where it is a numbered ayah
    t = a["arabic_plain"]
    if a["ayah"] == 1 and a["surah"] not in (1, 9) and t.startswith(BASMALA):
        t = t[len(BASMALA):]
    return " ".join(re.sub(r"[^ء-ي ]", "", t).split())


PLAIN = {(a["surah"], a["ayah"]): plain_text(a) for a in AYAHS}


def load_morph():
    words = collections.OrderedDict()
    for line in open(BASE / "raw/morphology/quran-morphology.txt", encoding="utf-8"):
        loc, form, tag, f = line.rstrip("\n").split("\t")
        s, a, w, _ = map(int, loc.split(":"))
        d = {"form": form, "tag": tag, "feats": {x for x in f.split("|") if ":" not in x}}
        d.update(x.split(":", 1) for x in f.split("|") if ":" in x)
        words.setdefault((s, a, w), []).append(d)
    return words


def number(x):
    f = x["feats"]
    return "D" if f & {"MD", "FD"} else "P" if f & {"MP", "FP"} else "S"


def section(title):
    print(f"\n=== {title} ===")


W = load_morph()
words_s = collections.Counter(s for (s, a, w) in W)
ayahs_s = collections.Counter(a["surah"] for a in AYAHS)

section("Size")
letters = sum(len(t.replace(" ", "")) for t in PLAIN.values())
lem_nv = collections.Counter(nfc(x["LEM"]) for g in W.values() for x in g if x["tag"] in "NV" and x.get("LEM"))
roots = collections.Counter(x["ROOT"] for g in W.values() for x in g if x.get("ROOT"))
print(f"114 surahs, {len(AYAHS)} ayahs, {len(W)} words, {letters} letters (simple script)")
print(f"{len(roots)} roots; {len(lem_nv)} noun/verb dictionary forms, {sum(v == 1 for v in lem_nv.values())} used only once")
print("top roots:", roots.most_common(6))

section("Order follows length")
def ranks(v):
    r = [0] * len(v)
    for k, i in enumerate(sorted(range(len(v)), key=v.__getitem__)):
        r[i] = k
    return r
sur = list(range(1, 115)); rx, ry = ranks(sur), ranks([words_s[s] for s in sur]); m = 113 / 2
rho = sum((a - m) * (b - m) for a, b in zip(rx, ry)) / sum((a - m) ** 2 for a in rx)
print(f"Spearman(surah number, word count) = {rho:.2f}; next surah longer than previous in "
      f"{sum(words_s[s] > words_s[s - 1] for s in sur[1:])} of 113 steps")
print("Al-Baqarah share of words:", f"{words_s[2] / len(W):.1%}", "| longest ayah 2:282 words:",
      sum(1 for k in W if k[:2] == (2, 282)))

section("Meccan vs Medinan")
for r in ("Meccan", "Medinan"):
    ss = [s for s in sur if REV[s] == r]
    A, Wd = sum(ayahs_s[s] for s in ss), sum(words_s[s] for s in ss)
    print(f"{r}: {len(ss)} surahs, {A} ayahs, {Wd / A:.1f} words/ayah, {Wd / len(W):.0%} of all words")

section("Rhyme (last letter of each ayah)")
fold = {"ى": "ا", "ة": "ه", "أ": "ا", "إ": "ا", "آ": "ا"}
last = {k: fold.get(t[-1], t[-1]) for k, t in PLAIN.items()}
ends = collections.Counter(last.values())
print([(k, f"{v / len(last):.1%}") for k, v in ends.most_common(5)])
mono = [(s, ayahs_s[s], last[(s, 1)]) for s in sur if ayahs_s[s] >= 8
        and len({last[(s, a)] for a in range(1, ayahs_s[s] + 1)}) == 1]
print("surahs (8+ ayahs) on a single rhyme letter:", mono)

section("Refrains (ayahs repeated word for word)")
groups = collections.defaultdict(list)
for k, t in PLAIN.items():
    groups[t].append(k)
reps = sorted((v for v in groups.values() if len(v) > 1), key=len, reverse=True)
print(f"{len(reps)} distinct ayahs repeat, filling {sum(map(len, reps))} ayah slots")
for v in reps[:6]:
    print(len(v), PLAIN[v[0]], "|", ENG[v[0]][:60], "|", dict(collections.Counter(s for s, _ in v)))
shu = [k for k, t in PLAIN.items() if k[0] == 26 and t.endswith("إن في ذلك لآية وما كان أكثرهم مؤمنين")]
print("Ash-Shu'ara refrain 'in that is a sign...':", len(shu), "times")

section("Disconnected letters (muqatta'at)")
init = sorted({s for (s, a, w), g in W.items() if any("INL" in x["feats"] for x in g)})
book = re.compile(r"(كتاب|قرآن|تنزيل|أنزل|نزل|آيات|الذكر|وحي|أوحي|يوحي)")
miss = [s for s in init if not book.search(" ".join(PLAIN.get((s, a), "") for a in (1, 2, 3)))]
print(f"{len(init)} surahs open with them; {len(init) - len(miss)} mention the Book/revelation within 3 ayahs; exceptions {miss}")

section("Forms of address")
for p in ["يا أيها الذين آمنوا", "يا أيها الناس", "يا بني آدم", "يا أيها النبي", "يا أهل الكتاب"]:
    c = collections.Counter()
    for (s, a), t in PLAIN.items():
        c[REV[s]] += t.count(p)
    print(p, dict(c))

section("Names")
pn = collections.Counter(bare(x["LEM"]) for g in W.values() for x in g if "PN" in x["feats"])
print([(n, pn[n]) for n in ["موسى", "فرعون", "إبراهيم", "نوح", "مريم", "يوسف", "لوط", "آدم", "عيسى", "محمد", "أحمد"]])

section("Where 'Allah' appears")
has = {k[:2] for k, g in W.items() if any(bare(x.get("LEM")) == "الله" for x in g)}
none = [s for s in sur if not any((s, a) in has for a in range(1, ayahs_s[s] + 1))]
every = [s for s in sur if all((s, a) in has for a in range(1, ayahs_s[s] + 1))]
for r in ("Meccan", "Medinan"):
    n_ay = sum(ayahs_s[s] for s in sur if REV[s] == r)
    n_w = sum(words_s[s] for s in sur if REV[s] == r)
    n_allah = sum(1 for g in [g for k, g in W.items() if REV[k[0]] == r] for x in g if bare(x.get("LEM")) == "الله")
    print(f"{r}: in {sum(REV[k[0]] == r for k in has) / n_ay:.0%} of ayahs, {1000 * n_allah / n_w:.0f} per 1,000 words")
print(f"never in {len(none)} surahs: {none}; in every ayah of: {every}")
rah = collections.Counter(k[0] for k, g in W.items() for x in g if bare(x.get("LEM")) == "رحمن")
print("ar-Rahman:", sum(rah.values()), "total;", rah.most_common(3))

section("Most Meccan vs most Medinan vocabulary (weighted log-odds, Monroe et al. 2008)")
cnt = {r: collections.Counter() for r in ("Meccan", "Medinan")}
for (s, a, w), g in W.items():
    for x in g:
        if x["tag"] in "NV" and x.get("LEM"):
            cnt[REV[s]][nfc(x["LEM"])] += 1
prior = cnt["Meccan"] + cnt["Medinan"]; a0 = sum(prior.values()); k0 = 10000 / a0
n1, n2 = sum(cnt["Meccan"].values()), sum(cnt["Medinan"].values())
def z(w):
    aw, A, y1, y2 = prior[w] * k0, a0 * k0, cnt["Meccan"][w], cnt["Medinan"][w]
    d = math.log((y1 + aw) / (n1 + A - y1 - aw)) - math.log((y2 + aw) / (n2 + A - y2 - aw))
    return d / math.sqrt(1 / (y1 + aw) + 1 / (y2 + aw))
ranked = sorted(prior, key=z)
print("Meccan:", [(w, cnt["Meccan"][w], cnt["Medinan"][w]) for w in ranked[::-1][:15]])
print("Medinan:", [(w, cnt["Meccan"][w], cnt["Medinan"][w]) for w in ranked[:15]])

section("Popular word-count claims")
def count(lemma_bare, nums=("S", "D", "P"), tag="N"):
    return sum(1 for g in W.values() for x in g
               if x["tag"] == tag and bare(x.get("LEM")) == lemma_bare and number(x) in nums)
yawm = collections.Counter()
for g in W.values():
    for i, x in enumerate(g):
        if x["tag"] == "N" and bare(x.get("LEM")) == "يوم":
            surface = "".join(y["form"] for y in g)
            kind = ("yawma'idhin" if "ئِذ" in surface else
                    "pronoun-suffix" if any("PRON" in y["feats"] for y in g[i + 1:]) else "plain")
            yawm[(number(x), kind)] += 1
print("day (yawm):", dict(yawm))
print("month (shahr) singular:", count("شهر", ("S",)), "| all forms:", count("شهر"))
print("dunya:", count("دنيا"), "| al-akhira word form:",
      sum(1 for g in W.values() for x in g if x["tag"] == "N" and re.search("ءاخرة|آخرة", bare(x["form"]))))
print("angel (malak) all forms:", sum(1 for g in W.values() for x in g if x["tag"] == "N" and nfc(x.get("LEM")) == nfc("مَلَك")),
      "| devil (shaytan) all forms:", count("شيطان"))
rajul = sum(1 for g in W.values() for x in g  # vowelled match: bare "رجل" would also catch rijl (foot)
            if x["tag"] == "N" and nfc(x.get("LEM")) == nfc("رَجُل") and number(x) == "S")
print("man (rajul) singular:", rajul, "| woman (imra'a) singular:", count("امرأت", ("S",)))
print("life (hayat):", count("حياة"), "| death (mawt):", count("موت"), "| roots حيي/موت:", roots["حيي"], roots["موت"])
print("basmala occurrences:", sum(a["arabic_plain"].count(BASMALA) for a in AYAHS),
      "| letters in basmala:", len(BASMALA.replace(" ", "")))

section("Midpoint")
seq = [(k, w, len(w)) for k, t in PLAIN.items() for w in t.split()]
half, c = sum(n for *_, n in seq) / 2, 0
for k, w, n in seq:
    if c + n >= half:
        print("by letters:", k, w); break
    c += n
mid = list(W)[len(W) // 2]
print("by words:", mid[:2], "".join(x["form"] for x in W[mid]))

section("Ibn Kathir: where the commentary concentrates")
P = [json.loads(l) for l in open(BASE / "tafsir_ibn_kathir_en.jsonl", encoding="utf-8")]
tot = sum(len(p["text"]) for p in P)
for p in sorted(P, key=lambda p: -len(p["text"]) / (p["ayah_end"] - p["ayah_start"] + 1))[:8]:
    n = p["ayah_end"] - p["ayah_start"] + 1
    print(p["ref"], round(len(p["text"]) / n), "chars/ayah |", ENG[(p["surah"], p["ayah_start"])][:60])
by_s = collections.Counter()
for p in P:
    by_s[p["surah"]] += len(p["text"])
print(f"Al-Baqarah: {by_s[2] / tot:.1%} of commentary vs {words_s[2] / len(W):.1%} of words")

# ---------------------------------------------------------------------------
# Part 2: scholars' ideas tested against the data (needs chronology.json)
# ---------------------------------------------------------------------------
CH = {int(k): v for k, v in json.load(open(BASE / "chronology.json")).items()}
lemmas_n = collections.defaultdict(collections.Counter)  # surah -> bare noun lemma counts
for (s, a, w), g in W.items():
    for x in g:
        if x["tag"] == "N" and x.get("LEM"):
            lemmas_n[s][bare(x["LEM"])] += 1

section("Chronology: does style drift over time? (Nöldeke periods and Egyptian-order bins of equal size)")
def rho(xs, ys):
    rx, ry = ranks(xs), ranks(ys); m = (len(xs) - 1) / 2
    return sum((a - m) * (b - m) for a, b in zip(rx, ry)) / (sum((a - m) ** 2 for a in rx) * sum((b - m) ** 2 for b in ry)) ** .5
wpa = [words_s[s] / ayahs_s[s] for s in sur]
for key in ("egyptian", "noldeke"):
    print(f"Spearman({key} order, words/ayah) = {rho([CH[s][key] for s in sur], wpa):.2f}")
egy_rank = {s: i for i, s in enumerate(sorted(sur, key=lambda s: CH[s]["egyptian"]))}
egy_bin = {s: ("E1 earliest 48" if i < 48 else "E2 next 21" if i < 69 else "E3 next 21" if i < 90 else "E4 last 24")
           for s, i in egy_rank.items()}
attrs = {"عليم", "حكيم", "غفور", "رحيم", "سميع", "بصير", "عزيز", "خبير", "قدير", "حليم", "حميد", "واسع",
         "شديد", "لطيف", "تواب", "رءوف", "مجيد", "قوي", "شكور", "علي", "غني", "ودود"}
last_noun = {}
for (s, a, w), g in W.items():
    nouns = [bare(x.get("LEM")) for x in g if x["tag"] == "N"]
    if nouns:
        last_noun[(s, a)] = nouns[-1]
def oath_opening(s):
    first = " ".join(PLAIN.get((s, a), "") for a in (1, 2)).split()[:3]
    return any(w.startswith("وال") for w in first) or "أقسم" in first
for label, grp in (("Nöldeke", lambda s: CH[s]["noldeke_period"]), ("Egyptian", lambda s: egy_bin[s])):
    print(f"-- {label}")
    for g in sorted({grp(s) for s in sur}, key=lambda g: min(CH[s]["egyptian" if label == "Egyptian" else "noldeke"] for s in sur if grp(s) == g)):
        ss = [s for s in sur if grp(s) == g]; nw = sum(words_s[s] for s in ss)
        ks = [(s, a) for s in ss for a in range(1, ayahs_s[s] + 1)]
        per_k = lambda lem: 1000 * sum(lemmas_n[s][lem] for s in ss) / nw
        print(f"{g:15s} {nw / len(ks):5.1f} words/ayah | per 1k words: rabb {per_k('رب'):5.1f}  al-Rahman {per_k('رحمن'):4.1f}  "
              f"Allah {per_k('الله'):5.1f} | ends on divine attribute {sum(last_noun.get(k) in attrs for k in ks) / len(ks):4.0%} | "
              f"ends in ن {sum(last[k] == 'ن' for k in ks) / len(ks):4.0%} | oath opening {sum(map(oath_opening, ss))}/{len(ss)}")

section("Random-order test: could a random order of the surahs move all five measurements step by step?")
import numpy as np  # noqa: E402  (only this test needs it)
def surah_row(s):
    ks = [(s, a) for a in range(1, ayahs_s[s] + 1)]
    return [words_s[s], ayahs_s[s], lemmas_n[s]["رب"], lemmas_n[s]["الله"], oath_opening(s), sum(last_noun.get(k) in attrs for k in ks)]
MS = np.array([surah_row(s) for s in range(1, 115)], float)
BOUNDS, SIZES = [0, 48, 69, 90, 114], np.array([48, 21, 21, 24])
def stage_values(P):  # P: (n, 114) orders of the surahs as row indexes -> (n, 4) values per measurement
    C = np.concatenate([np.zeros((len(P), 1, 6)), np.cumsum(MS[P], 1)], 1)
    w, a, r, al, o, nm = (np.stack([C[:, BOUNDS[k + 1], j] - C[:, BOUNDS[k], j] for k in range(4)], 1) for j in range(6))
    return {"words/ayah": w / a, "rabb/1k": r / w, "Allah/1k": al / w, "oath share": o / SIZES, "name endings": nm / a}
UP = {"words/ayah": True, "rabb/1k": False, "Allah/1k": True, "oath share": False, "name endings": True}
def stepwise(st):
    return {k: (np.all(np.diff(v, axis=1) > 0, 1) if UP[k] else np.all(np.diff(v, axis=1) < 0, 1)) for k, v in st.items()}
recorded = np.array([sorted(range(114), key=lambda i: CH[i + 1]["egyptian"])])
print("recorded (Egyptian) order, all five step by step:", all(v[0] for v in stepwise(stage_values(recorded)).values()))
rng, total, hits, single = np.random.default_rng(1), 2_000_000, 0, collections.Counter()
for _ in range(total // 100_000):
    ok = stepwise(stage_values(np.argsort(rng.random((100_000, 114)), 1)))
    hits += int(np.logical_and.reduce(list(ok.values())).sum())
    for k, v in ok.items(): single[k] += int(v.sum())
print("random orders in which one measurement moves step by step:", {k: f"1 in {total / v:.0f}" for k, v in single.items()})
print(f"random orders in which all five do: {hits} of {total:,} (about 1 in {total / hits:,.0f})")

section("Rashad Khalifa's '19' claims")
def lem_count(b, singular_only=False, drop=()):
    return sum(1 for k, g in W.items() if k[:2] not in drop for x in g
               if x["tag"] == "N" and bare(x.get("LEM")) == b and (not singular_only or number(x) == "S"))
drop = {(9, 128), (9, 129)}
for b, sing in (("الله", False), ("رحمن", False), ("رحيم", True)):
    n, n2 = lem_count(b, sing), lem_count(b, sing, drop)
    print(f"{b}: {n} ({'multiple' if n % 19 == 0 else 'not a multiple'} of 19) | without 9:128-129: {n2} "
          f"({'multiple' if n2 % 19 == 0 else 'not a multiple'} of 19)")
uth = {a["ref"]: a["arabic"] for a in AYAHS}
first5 = [uth[f"96:{i}"] for i in range(1, 6)]
first5[0] = first5[0].split(" ", 4)[4]  # drop the basmala the edition prefixes to 96:1
rasm = lambda t: re.sub(r"[^ء-ي]", "", t.replace("ٱ", "ا"))
print(f"96:1-5: {sum(len(t.split()) for t in first5)} words (19 only if ما لم counts as one word); "
      f"{sum(len(rasm(t)) for t in first5)} letters in Uthmani spelling, "
      f"{sum(len(PLAIN[(96, i)].replace(' ', '')) for i in range(1, 6))} in modern spelling")
print("surah 96 ayahs:", ayahs_s[96], "| position from the end:", 115 - 96)

section("Al-Baqarah's 'middle nation' (2:143)")
bq = [len(PLAIN[(2, a)].split()) for a in range(1, 287)]
pos = sum(bq[:142]) + PLAIN[(2, 143)].split().index("وسطا") + 1
print(f"ayah 143 of 286 (exact half by ayah count); 'wasatan' is word {pos} of {sum(bq)} = {pos / sum(bq):.0%} by words")

section("Abjad numerology: how often does a surah name 'equal' its own number by chance?")
abjad = dict(zip("ابجدهوزحطيكلمنسعفصقرشتثخذضظغ", [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 20, 30, 40, 50, 60, 70, 80, 90, 100,
                                                    200, 300, 400, 500, 600, 700, 800, 900, 1000]))
tz = open(BASE / "raw/meta/quran-data.js", encoding="utf-8").read().split("QuranData.Sura")[1].split("];")[0]
names = re.findall(r"\[\d+, \d+, \d+, \d+, '([^']*)'", tz)
def abjad_value(word, ta=5, ya=10):
    extra = {"أ": 1, "إ": 1, "آ": 1, "ء": 1, "ؤ": 6, "ئ": 10, "ة": ta, "ى": ya}
    return sum(abjad.get(c, extra.get(c, 0)) for c in word if c != " ")
hits = set()
for i, name in enumerate(names, 1):
    for nm in {name, re.sub(r"(^|\s)ال", r"\1", name)}:  # with and without the article
        for ta in (5, 400):
            for ya in (10, 1):
                v = abjad_value(nm, ta, ya)
                if v in (i, ayahs_s[i]):
                    hits.add((i, nm, v, "surah number" if v == i else "ayah count"))
print(f"{len(names)} names x up to 8 spelling conventions -> {len(hits)} matches: {sorted(hits)}")
print("حديد (iron) =", abjad_value("حديد"), "| الحديد =", abjad_value("الحديد"))

section("Zipf's and Heaps' laws, Arabic vs the English translation")
def fit(xs, ys):
    mx, my = sum(xs) / len(xs), sum(ys) / len(ys)
    return sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sum((x - mx) ** 2 for x in xs)
def laws(name, toks):
    f = sorted(collections.Counter(toks).values(), reverse=True); top = range(1, min(len(f), 2000) + 1)
    zipf = fit([math.log(r) for r in top], [math.log(f[r - 1]) for r in top])
    seen, pts = set(), []
    for i, t in enumerate(toks, 1):
        seen.add(t)
        if i % 500 == 0:
            pts.append((math.log(i), math.log(len(seen))))
    heaps = fit(*zip(*pts))
    print(f"{name:24s} {len(toks):6d} tokens, {len(f):5d} distinct, {sum(v == 1 for v in f) / len(f):.0%} used once | "
          f"Zipf slope {zipf:.2f} | Heaps beta {heaps:.2f}")
laws("Arabic words", [w for t in PLAIN.values() for w in t.split()])
laws("Arabic roots", [x["ROOT"] for g in W.values() for x in g if x.get("ROOT")])
laws("English (Sahih Intl.)", [w for a in AYAHS for w in re.findall(r"[a-z']+", a["english"].lower())])

# ---------------------------------------------------------------------------
# Part 3: i'jaz claims the data can test (classification notes are in PATTERNS.md)
# ---------------------------------------------------------------------------
def refs_of(pred):
    return [f"{s}:{a}" for (s, a, w), g in W.items() for x in g if pred(x)]

section("Linguistic: wind (rih, singular) vs winds (riyah, plural)")
for n, label in (("P", "plural riyah"), ("S", "singular rih")):
    print(label, refs_of(lambda x, n=n: x["tag"] == "N" and bare(x.get("LEM")) == "ريح" and number(x) == n))

section("Linguistic: rain as matar (and its verb) vs ghayth")
for root in ("مطر", "غيث"):
    print(root, refs_of(lambda x, root=root: x.get("ROOT") == root))

section("Linguistic: grammatical gender of verbs for the bee, ant and spider")
for s, a in ((16, 68), (16, 69), (27, 18), (29, 41)):
    verbs = [("".join(y["form"] for y in g), sorted(f for y in g for f in y["feats"] if re.fullmatch(r"[123][MF][SDP]", f)))
             for (ss, aa, w), g in W.items() if (ss, aa) == (s, a) and any(y["tag"] == "V" for y in g)]
    print(f"{s}:{a}", verbs)

section("Linguistic: sun vs moon descriptors")
for k, t in PLAIN.items():
    if re.search(r"الشمس|القمر|قمرا", t) and re.search(r"سراج|ضياء|نورا|منيرا", t):
        print(f"{k[0]}:{k[1]}", t)
print("siraj (lamp) also used in:", [f"{s}:{a}" for (s, a), t in PLAIN.items() if "سراج" in t])

section("Numerical: phrase and word counts")
for p in ("سبع سماوات", "السماوات السبع", "ستة أيام"):
    print(p, [f"{s}:{a}" for (s, a), t in PLAIN.items() if p in t])
print("salawat (prayers, plural):", refs_of(lambda x: x["tag"] == "N" and bare(x.get("LEM")) == "صلاة" and number(x) == "P"))
sea = collections.Counter(number(x) for g in W.values() for x in g if x["tag"] == "N" and bare(x.get("LEM")) == "بحر")
not_land = {"19:14", "19:32", "52:28"}  # dutiful (x2) and the divine name al-Barr
land = [r for r in refs_of(lambda x: x["tag"] == "N" and nfc(x.get("LEM")) == nfc("بَرّ") and number(x) == "S") if r not in not_land]
dry = refs_of(lambda x: x["tag"] == "N" and bare(x.get("LEM")) == "يبس")
print(f"sea: {dict(sea)} | land (barr in the sense of land): {len(land)} + yabas {len(dry)} -> "
      f"{sea['S'] / (sea['S'] + len(land) + len(dry)):.1%} sea (singular only), "
      f"{sum(sea.values()) / (sum(sea.values()) + len(land) + len(dry)):.1%} (all forms)")
letter_count = lambda s, L: sum(t.replace(" ", "").count(L) for (ss, a), t in PLAIN.items() if ss == s)
print("letter ق in surah 50:", letter_count(50, "ق"), "| in surah 42:", letter_count(42, "ق"), "| ن in surah 68:", letter_count(68, "ن"))
print("300 solar years in lunar years (18:25):", round(300 * 365.2422 / 354.3671, 2))

section("Numerical: do a surah's opening letters dominate it?")
INITIALS = {2: "الم", 3: "الم", 7: "المص", 10: "الر", 11: "الر", 12: "الر", 13: "المر", 14: "الر", 15: "الر", 19: "كهيعص",
            20: "طه", 26: "طسم", 27: "طس", 28: "طسم", 29: "الم", 30: "الم", 31: "الم", 32: "الم", 36: "يس", 38: "ص",
            40: "حم", 41: "حم", 42: "حمعسق", 43: "حم", 44: "حم", 45: "حم", 46: "حم", 50: "ق", 68: "ن"}
sur_letters = {s: collections.Counter("".join(t.replace(" ", "") for (ss, a), t in PLAIN.items() if ss == s)) for s in sur}
rank_list = []
for s, letters in INITIALS.items():
    for L in set(letters):
        share = {x: sur_letters[x][L] / sum(sur_letters[x].values()) for x in sur}
        rank_list.append((sorted(sur, key=lambda x: -share[x]).index(s) + 1, s, L))
rank_list.sort()
print(f"median rank {rank_list[len(rank_list) // 2][0]} of 114 (chance ~57); top-10 cases: {[r for r in rank_list if r[0] <= 10]}")

section("The challenge to produce 'something like it', in revelation order")
challenge = {(52, 34): "a discourse like it", (17, 88): "the like of the whole Quran", (11, 13): "ten surahs",
             (10, 38): "one surah", (2, 23): "one surah", (28, 49): "a more guiding book"}
for (s, a), what in sorted(challenge.items(), key=lambda kv: CH[kv[0][0]]["egyptian"]):
    print(f"{s}:{a:<3} Egyptian #{CH[s]['egyptian']:<3} Nöldeke #{CH[s]['noldeke']:<3} {what}")

# ---------------------------------------------------------------------------
# Extra figures quoted in the Arabic write-up
# ---------------------------------------------------------------------------
section("Extras used in PATTERNS.md")
print("Al-Qalam (2nd revealed, Egyptian order): rabb", lemmas_n[68]["رب"], "| Allah", lemmas_n[68]["الله"])
gr = collections.Counter(REV[k[0]] for k, t in PLAIN.items() if t.endswith("غفور رحيم"))
print("ayahs ending 'غفور رحيم':", dict(gr), "total", sum(gr.values()))
print("shortest surah by words:", min(sur, key=lambda s: words_s[s]), words_s[min(sur, key=lambda s: words_s[s])])
musa_surahs = {s for (s, a, w), g in W.items() for x in g if "PN" in x["feats"] and bare(x.get("LEM")) == "موسى"}
print("Musa appears in", len(musa_surahs), "surahs")
print("'qawm Lut' elsewhere:", [f"{s}:{a}" for (s, a), t in PLAIN.items() if "قوم لوط" in t], "| 50:13:", PLAIN[(50, 13)])
