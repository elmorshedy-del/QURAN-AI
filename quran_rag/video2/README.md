# «In the Order of Revelation»: the narrated video

A vertical film (1080×1920, 30 fps, about 3 min 9 s) on the first finding in `../PATTERNS.md`: the text itself bears
witness to the order of its revelation. It makes one point, plainly:

1. The Quran came down over 23 years. The Mushaf runs roughly from the longest surah to the shortest, but the order of
   revelation was kept separately, in reports from the Companions and their students: history, not word study.
2. Every verse is a point of light, laid out in that remembered order and split into four stages (the first 48 surahs,
   the next 21, the next 21, the last 24). Five measurements fill a table beside it, stage by stage: words per verse,
   «رب» and «الله» per 1,000 words, surahs that open with an oath, verses that end on a name of God.
3. All five move in one direction at every step. Change alone would not be surprising; the surprise is that it follows
   the remembered order. The surahs are then shuffled on screen: in 2,000,000 random orders, only 39 moved step by step
   on all five. The remembered order does.
4. Two witnesses that never met, the memory of the early Muslims and the words of the text, tell the same story. It is
   a sign, not a proof (the honest limits are said aloud), and the film closes on 17:106.

- English narration: one ElevenLabs take (voice "George"), `audio/point.mp3`, with its character timestamps in
  `audio/point_timestamps.json`. Captions and visual cues are found by their words in that text (`build_timeline.py`).
- Recitation: Mishary Alafasy, with word timings from quran.com, so each recited word lights up as it is heard.
  `fetch_audio.sh` re-downloads the clips (they are not committed).
- `build_verses.py` writes `verses.js`: per-verse flags, the five measurements per stage, the random-order test
  (seeded, the same draw as `../patterns.py`) and the few random orders shown on screen.
- `build_timeline.py` cuts the take at its pauses, inserts the recitations, writes `audio/voice.wav` and `timeline.js`.
- `story.html` draws every frame from time alone. `render.js` captures the frames through ffmpeg.

Rebuild:

```bash
./fetch_audio.sh && python3 build_verses.py && python3 build_timeline.py
node render.js video silent.mp4
ffmpeg -i silent.mp4 -i audio/voice.wav -c:v copy -c:a aac -b:a 192k -shortest -movflags +faststart in_the_order_of_revelation.mp4
```

Sound is voice and recitation only: no music and no sound effects.
