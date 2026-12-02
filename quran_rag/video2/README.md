# «In the Order of Revelation»: the narrated video

A vertical film (1080×1920, 30 fps, about 2 min 39 s) on the strongest finding in `../PATTERNS.md`. Each of the
6,236 verses is a point of light, laid out in the order of revelation, and the story plays out on that field:
the verses sort themselves from Mushaf order into revelation order, «اقرأ» opens the first, verses with «رب»
glow pale blue at the beginning and verses with «الله» glow gold toward the end, the oaths spark and then
vanish, the verses swell as they lengthen, the Verse of Debt opens into a page, and a final sweep lights every sign at once: the text itself bears
witness to the order of its revelation.

- English narration: ElevenLabs (voice "George"), three takes joined in the pauses: `audio/hook.mp3` (opening),
  `audio/narration.mp3` (middle), `audio/closing.mp3` (closing). Their phrases and cues are in `build_timeline.py`.
- Recitation: Mishary Alafasy, with word timings from quran.com, so each recited word lights up as it is heard.
  `fetch_audio.sh` re-downloads the clips (they are not committed).
- `build_verses.py` writes `verses.js` (per-verse flags: contains «رب», contains «الله», oath opening,
  divine-name ending). `build_timeline.py` cuts and joins the voice track (`audio/voice.wav`) and writes `timeline.js`.
- `story.html` draws every frame from time alone. `render.js` captures the frames through ffmpeg.

Rebuild:

```bash
./fetch_audio.sh && python3 build_verses.py && python3 build_timeline.py
node render.js video silent.mp4
ffmpeg -i silent.mp4 -i audio/voice.wav -c:v copy -c:a aac -b:a 192k -shortest -movflags +faststart in_the_order_of_revelation.mp4
```

Sound is voice and recitation only: no music and no sound effects.
