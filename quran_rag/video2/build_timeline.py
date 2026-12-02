"""Assembles the voice track (English narration + Quran recitation) and the shared timeline for story.html.

Narration: ElevenLabs (voice "George"): a new opening and closing joined around the middle of the first take;
times are read from the character timestamps. Recitation: Mishary Alafasy per-ayah files with word segments from api.quran.com.
Writes audio/voice.wav and timeline.js.  Usage: python3 build_timeline.py
"""
import json, pathlib, re, subprocess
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


# ---- narration: three takes joined in the pauses (a new opening, the unchanged middle, a new closing).
# Times are seconds within each take, read from ElevenLabs character timestamps.
HOOK, MIDDLE, CLOSING = AUD / "hook.mp3", AUD / "narration.mp3", AUD / "closing.mp3"
MID0, MID1, GAP_A, GAP_B = 9.00, 95.30, 0.6, 0.5
H = len(load(HOOK)) / SR
mid = lambda t: round(t - MID0 + H + GAP_A, 3)                    # middle take  -> joined narration time
clo = lambda t: round(t + H + GAP_A + (MID1 - MID0) + GAP_B, 3)   # closing take -> joined narration time

HOOK_PHRASES = [(0.00, 1.68, "Imagine reading the Quran…"), (2.24, 3.84, "in the order it was revealed."),
                (4.48, 5.44, "What would you notice?")]
MID_PHRASES = [
    (9.12, 13.12, "For twenty-three years, the Quran came down in measured portions."),
    (13.76, 16.96, "Yet the pages we hold today do not follow that timeline."),
    (17.72, 19.60, "Still, its sequence was remembered."), (20.24, 21.84, "Centuries before computers,"),
    (22.16, 25.20, "scholars pieced it together from the reports of the Companions."),
    (25.92, 26.96, "Follow that sequence…"), (27.40, 29.84, "and the Quran opens with a single command."),
    (30.56, 33.28, "The first verses arrive like sparks in the night —"), (34.03, 36.00, "brief, rhythmic, radiant."),
    (36.64, 40.08, "And again and again, the early surahs open with an oath:"),
    (40.72, 41.44, "by the dawn…"), (41.96, 42.96, "by the morning light…"), (43.52, 44.64, "by time itself."),
    (45.44, 50.00, "In these early verses, He is called most often, simply, your Lord."),
    (50.64, 53.84, "In the surah of the Pen, among the very first to descend,"),
    (54.24, 56.56, "the word Lord is spoken ten times…"), (57.08, 59.20, "and the name Allah, not once."),
    (60.08, 61.60, "Then the years unfold."), (62.16, 64.80, "Thirteen in Makkah. Ten in Madinah."),
    (65.36, 69.04, "And the verses lengthen — patient, detailed, deliberate —"),
    (69.60, 72.16, "until a single verse fills an entire page:"),
    (72.80, 76.16, "the Verse of Debt, one hundred and twenty-eight words."),
    (76.88, 79.60, "Now the name of Allah resounds through the text,"),
    (80.00, 82.32, "more than four times as often as at the start."),
    (82.88, 87.04, "And verse after verse comes to rest upon His Most Beautiful Names."),
    (87.84, 90.56, "And the oaths that once opened so many surahs?"),
    (91.12, 94.80, "Of the last twenty-four revealed, not one begins with an oath."),
]
CLOSE_PHRASES = [
    (0.00, 3.28, "Four signs, each changing step by step,"), (3.64, 5.28, "and all in the same direction —"),
    (5.76, 8.88, "in quiet harmony with an order recorded centuries"), (8.96, 11.36, "before anyone could count a single word."),
    (12.08, 15.60, "The text itself bears witness to the order of its revelation."),
    (16.16, 19.92, "And the Quran tells us, in its own words, how it came down:"),
]
PHRASES = HOOK_PHRASES + [(mid(a), mid(b), t) for a, b, t in MID_PHRASES] + [(clo(a), clo(b), t) for a, b, t in CLOSE_PHRASES]
CUES = {"bloom": 2.24, **{k: mid(v) for k, v in {
            "orderMushaf": 9.12, "reorder": 17.72, "command": 27.40, "sparks": 30.56, "oathsIntro": 36.64, "dawn": 40.72,
            "morning": 41.96, "time": 43.52, "lord": 49.36, "pen": 50.64, "ten": 54.24, "allahNot": 57.08, "notOnce": 58.48,
            "years": 60.08, "makkah": 62.16, "madinah": 63.84, "lengthen": 65.36, "page": 69.60, "debt": 72.80,
            "allahFills": 76.88, "names": 82.88, "oathsGone": 87.84, "notOne": 93.20}.items()},
        "harmony": clo(0.0), "witness": clo(12.08), "describes": clo(16.16)}

# ---- the sequence: narration parts cut in the pauses, recitation in between, with breathing room
SEQ = [("gap", 0.5), ("narr", 0.00, mid(30.30)), ("gap", 0.8), ("rec", "R1"), ("gap", 1.0),
       ("narr", mid(30.30), mid(45.20)), ("gap", 0.8), ("rec", "R2"), ("gap", 1.0),
       ("narr", mid(45.20), mid(76.50)), ("gap", 0.8), ("rec", "R3"), ("gap", 1.0),
       ("narr", mid(76.50), mid(87.45)), ("gap", 0.7), ("rec", "R4"), ("gap", 1.0),
       ("narr", mid(87.45), None), ("gap", 0.8), ("rec", "R5"), ("gap", 5.0)]

# recitations: (ref, file start, file end, fade in, fade out, words shown)
REC = {
    "R1": [("96:1", 0.0, None, 0, 0.05)],
    "R2": [("93:1", 0.0, None, 0, 0.05), ("gap", 0.35), ("93:2", 0.0, None, 0, 0.05)],
    "R3": [("2:282", 0.0, 5.95, 0, 0.30)],
    "R4": [("2:282", 140.40, 144.85, 0.08, 0.05)],
    "R5": [("17:106", 0.0, None, 0, 0.05)],
}

narr_full = np.concatenate([load(HOOK), np.zeros(int(GAP_A * SR)), load(MIDDLE, MID0, MID1), np.zeros(int(GAP_B * SR)), load(CLOSING)])
parts, t, timeline_narr, rec_out = [], 0.0, [], {}
for item in SEQ:
    if item[0] == "gap":
        parts.append(np.zeros(int(item[1] * SR))); t += item[1]
    elif item[0] == "narr":
        a, b = item[1], item[2] if item[2] is not None else len(narr_full) / SR
        x = fade(norm(narr_full[int(a * SR):int(b * SR)].copy(), -19.0), 0.02, 0.08)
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
import wave
with wave.open(str(AUD / "voice.wav"), "wb") as wv:
    wv.setnchannels(2); wv.setsampwidth(2); wv.setframerate(SR); wv.writeframes(pcm.tobytes())


def to_global(src):
    for seg in timeline_narr:
        if seg["src0"] <= src < seg["src1"]:
            return round(seg["t0"] + src - seg["src0"], 3)
    raise ValueError(src)


sahih = lambda ref: AYAHS[ref]["english"]
e282 = sahih("2:282")
TL = {
    "duration": round(t, 3), "fps": 30, "width": 1080, "height": 1920,
    "captions": [{"t0": to_global(a), "t1": to_global(b), "text": s} for a, b, s in PHRASES],
    "cues": {k: to_global(v) for k, v in CUES.items()},
    "rec": rec_out,
    "ayahs": {ref: {"words": ayah_words(ref), "en": sahih(ref)} for ref in ["96:1", "93:1", "93:2", "2:282", "17:106"]},
    "translations": {  # Sahih International, as displayed during each recitation
        "R1": sahih("96:1").rstrip(" -") + " —",
        "R2": sahih("93:1") + ", " + (sahih("93:2")[0].lower() + sahih("93:2")[1:]).rstrip(",") + ".",
        "R3": e282.split(",")[0] + "…",
        "R4": e282[e282.rindex("And Allah is"):],
        "R5": sahih("17:106"),
    },
    "oaths": [{"ref": "89:1", "name": "Al-Fajr", "cue": "dawn"}, {"ref": "93:1", "name": "Ad-Duha", "cue": "morning"},
              {"ref": "103:1", "name": "Al-ʿAsr", "cue": "time"}],
    "oathText": {r: ayah_words(r) for r in ["89:1", "93:1", "103:1"]},
}
(HERE / "timeline.js").write_text("const TL = " + json.dumps(TL, ensure_ascii=False) + ";\n", encoding="utf-8")
print("duration", TL["duration"], "s | recitations:", {k: (v["t0"], v["t1"], len(v["words"])) for k, v in rec_out.items()})
print("translations:", json.dumps(TL["translations"], ensure_ascii=False, indent=1))
