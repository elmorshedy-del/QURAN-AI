"""Assembles the voice track (English narration + Quran recitation) and the shared timeline for story.html.

Narration: one ElevenLabs take (voice "George"), audio/point.mp3, with its character timestamps in
audio/point_timestamps.json; captions and visual cues are found by their words in that text, so their times come
from the timestamps. The take is cut at paragraph breaks (at the quietest point between them), with recitation
and short pauses in between. Recitation: Mishary Alafasy per-ayah files with word segments from api.quran.com.
Writes audio/voice.wav and timeline.js.  Usage: python3 build_timeline.py
"""
import json, pathlib, re, subprocess, wave
import numpy as np

HERE = pathlib.Path(__file__).parent
AUD = HERE / "audio"
SR = 48000
AYAHS = {json.loads(l)["ref"]: json.loads(l) for l in open(HERE.parent / "quran.jsonl", encoding="utf-8")}


def load(path, start=0.0, end=None):
    cmd = ["ffmpeg", "-v", "error", "-ss", str(start)] + (["-to", str(end)] if end else []) + \
          ["-i", str(path), "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"]
    return np.frombuffer(subprocess.run(cmd, capture_output=True, check=True).stdout, np.float32).copy()


def norm(x, target_db):  # speech-level normalisation on the loud parts only
    loud = x[np.abs(x) > 0.02]
    rms = np.sqrt(np.mean(loud ** 2)) if len(loud) else 1.0
    return x * (10 ** (target_db / 20) / rms)


def fade(x, fin=0.0, fout=0.0):
    n_in, n_out = int(fin * SR), int(fout * SR)
    if n_in: x[:n_in] *= np.linspace(0, 1, n_in)
    if n_out: x[-n_out:] *= np.linspace(1, 0, n_out)
    return x


def ayah_words(ref):
    s, a = map(int, ref.split(":"))
    t = AYAHS[ref]["arabic"]
    if a == 1 and s not in (1, 9) and t.startswith("بِسْمِ"):
        t = t.split(" ", 4)[4]
    return [w for w in t.split() if re.search(r"[ء-ي]", w)]


def segs(ref):
    f = AUD / ("seg_%03d%03d.json" % tuple(map(int, ref.split(":"))))
    return json.load(open(f))["audio_files"][0]["segments"]


# ---- the narration take and its timestamps
TS = json.load(open(AUD / "point_timestamps.json", encoding="utf-8"))
TEXT, T0, T1 = TS["text"], TS["start"], TS["end"]
NARR = load(AUD / "point.mp3")
PARAS = [(m.start(), m.end()) for m in re.finditer(r"[^\n]+", TEXT)]


SPEECH = np.sqrt(np.mean(NARR[np.abs(NARR) > 0.02] ** 2))


def cut_between(a, b, step=0.01, lead=0.05):
    """A cut in the pause between a (end of one paragraph's last letter) and b (start of the next one's first letter):
    at the end of the longest silent stretch (45 dB under speech), just before the next breath or word,
    so the first part keeps its natural decay and pause. Falls back to the quietest 10 ms."""
    ts = np.arange(a, b, step)
    lv = np.array([np.sqrt(np.mean(NARR[int(t * SR):int((t + step) * SR)] ** 2)) for t in ts])
    quiet = lv < SPEECH * 10 ** (-45 / 20)
    best, run = None, 0
    for k, q in enumerate(quiet):
        run = run + 1 if q else 0
        if q and (best is None or run >= best[1]): best = (k, run)
    if best is None or best[1] < 3:
        return float(ts[int(np.argmin(lv))] + step / 2)
    end = ts[best[0]] + step
    return float(max(ts[best[0] - best[1] + 1], end - lead))


def last_letter(i0, i1):
    return max(k for k in range(i0, i1) if TEXT[k].isalnum())


def first_letter(i0, i1):
    return min(k for k in range(i0, i1) if TEXT[k].isalnum())


CUTS = [0.0] + [cut_between(T1[last_letter(*PARAS[k])], T0[first_letter(*PARAS[k + 1])] + 0.12)
                for k in range(len(PARAS) - 1)] + [len(NARR) / SR]


def find(anchor, sub=None):
    """Character index of `sub` inside the first occurrence of `anchor` (which must be unique)."""
    i = TEXT.find(anchor)
    assert i >= 0 and TEXT.find(anchor, i + 1) < 0, anchor
    return i + (anchor.index(sub) if sub else 0)


# ---- captions: phrases in reading order (each found in the text, timed by its first and last letters)
PHRASES = """The Quran came down over twenty-three years,|and the early Muslims remembered the order in which it came.|
Fourteen centuries later, we can test that memory|against the words themselves.|
The Quran as we hold it today does not follow that order.|It runs, roughly, from the longest surah to the shortest.|
The order of revelation was kept separately,|in reports from the Companions and their students.|It came from history, not from studying the words.|
Here it is.|Each point of light is one verse,|from the first revealed to the last, in four stages.|Now, let's measure five things.|
Verse length.|In the earliest surahs, a verse averages eight words.|Then thirteen. Then thirteen and a half.|In the last stage, eighteen.|
The word "Lord".|In the surah of the Pen, second in the remembered order,|"Lord" appears ten times, and "Allah", not once.|
Stage by stage, "Lord" fades:|seventeen times in every thousand words,|then sixteen, eleven, six.|
And the name "Allah" rises:|thirteen, twenty-four, forty-two, fifty-nine.|
The oaths.|By the dawn…|by the morning light…|
More than a third of the earliest surahs open with an oath.|Then one in five. Then one in ten.|In the last stage, none.|
And the endings.|More and more verses come to rest on a name of God.|Three percent, then six, nine, seventeen.|
Five measurements. Four stages.|Each one moves in a single direction, at every step.|
Change itself is no surprise;|any text revealed over many years would change.|The surprise is that it follows the remembered order,|step by step.|
If that order were guesswork, these numbers would zigzag.|We shuffled the surahs into two million random orders.|Only thirty-nine moved step by step on all five counts.|
The remembered order does it.|
Two witnesses that never met,|the memory of the early Muslims and the words of the text,|tell the same story.|
It is a sign, not a proof.|Scholars may have dated some surahs partly by their style.|But the shift from "Lord" to "Allah"|is the least likely to have guided them.|
The text bears witness to the order of its revelation.|And the Quran tells us, in its own words, how it came down:"""
phrases, pos = [], 0
for p in [x.strip() for x in PHRASES.replace("\n", "").split("|")]:
    i = TEXT.index(p, pos); pos = i + len(p)
    phrases.append((T0[i], T1[i + len(p) - 1], p.replace('"Lord"', "“Lord”").replace('"Allah"', "“Allah”")))

# ---- visual cues: (anchor, word inside it)
CUE_AT = {
    "bloom": ("over twenty-three years",), "test": ("test that memory",),
    "mushaf": ("The Quran as we hold it",), "longest": ("the longest surah", "longest"), "shortest": ("to the shortest", "shortest"),
    "reorder": ("The order of revelation was kept",), "history": ("It came from history",),
    "hereItIs": ("Here it is",), "eachPoint": ("Each point of light",), "firstToLast": ("from the first revealed",),
    "stages": ("in four stages", "four"), "measure": ("Now, let's measure",),
    "len": ("Verse length",), "len1": ("averages eight words", "eight"), "len2": ("Then thirteen. Then", "thirteen"),
    "len3": ("thirteen and a half",), "len4": ("stage, eighteen", "eighteen"),
    "lord": ('The word "Lord"',), "pen": ("In the surah of the Pen",), "ten": ("ten times",), "notOnce": ("not once",),
    "fades": ('Stage by stage, "Lord"',), "lord1": ("seventeen times",), "lord2": ("then sixteen", "sixteen"),
    "lord3": ("sixteen, eleven", "eleven"), "lord4": ("eleven, six", "six"),
    "allah": ('And the name "Allah"',), "al1": ("rises: thirteen", "thirteen"), "al2": ("twenty-four",),
    "al3": ("forty-two",), "al4": ("fifty-nine",),
    "oaths": ("The oaths.",), "dawn": ("By the dawn",), "morning": ("by the morning light",),
    "oath1": ("More than a third",), "oath2": ("one in five",), "oath3": ("one in ten",), "oath4": ("stage, none", "none"),
    "names": ("And the endings",), "namesWhat": ("come to rest on a name",), "nm1": ("Three percent",),
    "nm2": ("then six, nine", "six"), "nm3": ("six, nine", "nine"), "nm4": ("nine, seventeen", "seventeen"),
    "summary": ("Five measurements",), "steps": ("Each one moves",),
    "change": ("Change itself",), "surprise": ("The surprise is",), "stepByStep": ("order, step by step", "step"),
    "guess": ("If that order were guesswork",), "zigzag": ("zigzag",), "shuffled": ("We shuffled",),
    "twoMillion": ("two million",), "only39": ("Only thirty-nine",), "allFive": ("on all five counts",),
    "does": ("The remembered order does it",),
    "witnesses": ("Two witnesses",), "memory": ("the memory of the early Muslims",), "words": ("the words of the text",),
    "sameStory": ("tell the same story",), "sign": ("It is a sign",), "style": ("Scholars may have dated",),
    "shift": ('But the shift from "Lord"',), "bears": ("The text bears witness",), "describes": ("And the Quran tells us",),
}
CUES_SRC = {k: T0[find(*v)] for k, v in CUE_AT.items()}

# ---- the sequence: narration (paragraph ranges, cut at the pauses), recitation in between, with breathing room
SEQ = [("gap", 0.6), ("narr", 0, 1), ("gap", 0.45), ("narr", 2, 4), ("gap", 0.25), ("narr", 5, 8),
       ("gap", 0.8), ("rec", "R2"), ("gap", 1.0), ("narr", 9, 10), ("gap", 0.8), ("rec", "R4"), ("gap", 1.0),
       ("narr", 11, 13), ("gap", 0.9), ("narr", 14, 14), ("gap", 1.2), ("narr", 15, 17), ("gap", 0.8), ("rec", "R5"), ("gap", 5.0)]
assert [k for it in SEQ if it[0] == "narr" for k in range(it[1], it[2] + 1)] == list(range(len(PARAS)))

# recitations: (ref, file start, file end, fade in, fade out)
REC = {
    "R2": [("93:1", 0.0, None, 0, 0.05), ("gap", 0.35), ("93:2", 0.0, None, 0, 0.05)],
    "R4": [("2:282", 140.40, 144.85, 0.08, 0.05)],
    "R5": [("17:106", 0.0, None, 0, 0.05)],
}

parts, t, timeline_narr, rec_out = [], 0.0, [], {}
for item in SEQ:
    if item[0] == "gap":
        parts.append(np.zeros(int(item[1] * SR))); t += item[1]
    elif item[0] == "narr":
        a, b = CUTS[item[1]], CUTS[item[2] + 1]
        x = fade(norm(NARR[int(a * SR):int(b * SR)].copy(), -19.0), 0.015, 0.03)
        timeline_narr.append({"src0": a, "src1": b, "t0": t})
        parts.append(x); t += len(x) / SR
    else:
        key, words_out = item[1], []
        start_global = t
        for piece in REC[key]:
            if piece[0] == "gap":
                parts.append(np.zeros(int(piece[1] * SR))); t += piece[1]; continue
            ref, fs, fe, fin, fout = piece
            s, a = map(int, ref.split(":"))
            x = fade(norm(load(AUD / f"rec_{s:03d}{a:03d}.mp3", fs, fe), -18.5), fin, fout)
            w = ayah_words(ref)
            for (i, _, ms0, ms1) in segs(ref):
                g0, g1 = t + ms0 / 1000 - fs, t + ms1 / 1000 - fs
                if 0 <= ms0 / 1000 - fs and (fe is None or ms1 / 1000 <= fe + 0.05):
                    words_out.append({"ref": ref, "i": i, "w": w[i], "t0": round(g0, 3), "t1": round(g1, 3)})
            parts.append(x); t += len(x) / SR
        rec_out[key] = {"t0": round(start_global, 3), "t1": round(t, 3), "words": words_out}

voice = np.concatenate(parts)
voice *= 10 ** (-1.0 / 20) / max(1e-9, np.max(np.abs(voice)))
pcm = (np.repeat(voice[:, None], 2, axis=1) * 32767).astype(np.int16)
with wave.open(str(AUD / "voice.wav"), "wb") as wv:
    wv.setnchannels(2); wv.setsampwidth(2); wv.setframerate(SR); wv.writeframes(pcm.tobytes())


def to_global(src, within=None):
    """Narration time -> film time. With `within`, use the segment that holds that time (a phrase's start) and
    clamp to it, so a last letter whose end runs past a cut stays with its own phrase."""
    for seg in timeline_narr:
        if within is not None and seg["src0"] <= within < seg["src1"]:
            return round(seg["t0"] + min(src, seg["src1"]) - seg["src0"], 3)
        if within is None and seg["src0"] <= src < seg["src1"]:
            return round(seg["t0"] + src - seg["src0"], 3)
    last = timeline_narr[-1]  # the last letter's end time can run a few ms past the end of the take
    if last["src1"] <= src < last["src1"] + 0.1:
        return round(last["t0"] + last["src1"] - last["src0"], 3)
    raise ValueError(src)


sahih = lambda ref: AYAHS[ref]["english"]
e282 = sahih("2:282")
TL = {
    "duration": round(t, 3), "fps": 30, "width": 1080, "height": 1920,
    "captions": [{"t0": to_global(a), "t1": to_global(b, within=a), "text": s} for a, b, s in phrases],
    "cues": {k: to_global(v) for k, v in CUES_SRC.items()},
    "rec": rec_out,
    "ayahs": {ref: {"words": ayah_words(ref), "en": sahih(ref)} for ref in ["93:1", "93:2", "2:282", "17:106"]},
    "translations": {  # Sahih International, as displayed during each recitation
        "R2": sahih("93:1") + ", " + (sahih("93:2")[0].lower() + sahih("93:2")[1:]).rstrip(",") + ".",
        "R4": e282[e282.rindex("And Allah is"):],
        "R5": sahih("17:106"),
    },
    "oaths": [{"ref": "89:1", "name": "Al-Fajr", "cue": "dawn"}, {"ref": "93:1", "name": "Ad-Ḍuḥā", "cue": "morning"}],
    "oathText": {r: ayah_words(r) for r in ["89:1", "93:1"]},
}
(HERE / "timeline.js").write_text("const TL = " + json.dumps(TL, ensure_ascii=False) + ";\n", encoding="utf-8")
print("duration", TL["duration"], "s | recitations:", {k: (v["t0"], v["t1"], len(v["words"])) for k, v in rec_out.items()})
print("cuts:", [round(c, 2) for c in CUTS])
print("cues:", {k: v for k, v in TL["cues"].items()})
