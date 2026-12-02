# «النص يحمل ساعته الداخلية»: the video

A 60-second vertical video (1080×1920, 30 fps) on the strongest finding in `../PATTERNS.md`: along the traditional
revelation order, four independent signals move together (verse length, «رب» → «الله», oath openings, divine-name endings).

- `inner_clock.mp4`: the finished video. `cover.png`: a cover frame for social posts.
- `clock.html`: the animation. Every frame is a pure function of time, `render(t)`, so capture is frame-exact.
- `timeline.js`: scene times shared by the picture and the sound.
- `data.js`: the per-surah signals and the exact Uthmani text of every on-screen quote, built by `build_data.py`
  from `../quran.jsonl`, `../chronology.json` and the Quranic Arabic Corpus morphology.
- `render.js`: `node render.js video out.mp4` renders every frame through ffmpeg, and `node render.js preview DIR t1 t2 …` saves stills.
- `sound.py`: sound design without music (clock ticks, whooshes, a glint for each oath, impacts).
- `fonts/`: Amiri Quran, Amiri and IBM Plex Sans Arabic (SIL Open Font License).

Rebuild:

```bash
python3 build_data.py
node render.js video silent.mp4
python3 sound.py
ffmpeg -i silent.mp4 -i sound.wav -c:v copy -c:a aac -b:a 192k -shortest -movflags +faststart inner_clock.mp4
```

Every on-screen number matches `../PATTERNS.md` (Egyptian-order stages of 48/21/21/24 surahs), and every quoted ayah is
cited [السورة: الآية] and taken verbatim from the dataset.
