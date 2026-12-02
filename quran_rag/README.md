# Quran RAG corpus (side project)

Full Quran — 114 surahs, 6,236 ayahs — for retrieval / Q&A. Not used by the main app.

- `quran.jsonl` — one ayah per line: `ref` (e.g. `2:255`), surah names, juz, page, revelation type,
  `arabic` (Uthmani script), `arabic_plain` (no diacritics, for search), `english` (Sahih International).
- `surahs/001.md … 114.md` — readable per-surah files (Arabic + English).
- `tafsir_ibn_kathir_en.jsonl` / `tafsir_ibn_kathir_ar.jsonl` — Tafsir Ibn Kathir (English abridged translation / original Arabic),
  one passage per line with `ref` like `2:8-9` (Ibn Kathir often explains several ayahs together; repeats are merged).
- `tafsir/en/001.md …`, `tafsir/ar/001.md …` — readable per-surah tafsir.
- `raw/` — original downloads from api.alquran.cloud (editions: quran-uthmani, quran-simple-clean, en.sahih).
- `build.py` — rebuilds the two outputs from `raw/`. `search.py` — `python3 search.py 2:255`, `2:1-5`, `"mercy"`, Arabic `رحمة`, `tafsir 2:255`, `tafsir-ar 2:255`, `tafsir "Musa"`.
- Tafsir source: github.com/spa5k/tafsir_api. Raw tafsir (~130 MB) is gitignored; `download_tafsir.sh` then `build_tafsir.py` recreate it.
- `PATTERNS.md` — the write-up, in Arabic: the most striking patterns first, scholars' theories tested, and iʿjāz
  (numerical, linguistic, scientific, prophetic) claims checked against the data and against Ibn Kathir; every quoted
  ayah is cited [surah: ayah] and verified against the text. `patterns.py` reproduces every number in it.
- `chronology.json` — revelation order per surah: Egyptian standard and Nöldeke (with his four periods), from Wikipedia's
  "List of chapters in the Quran" (cross-checked against Tanzil metadata, `raw/meta/quran-data.js`, CC BY 3.0).
- Word-level morphology (roots, dictionary forms, grammar) comes from the Quranic Arabic Corpus (GPL); it is gitignored,
  `download_morphology.sh` fetches it.
- `video2/`: «In the Order of Revelation», the narrated film of the first finding (English narration, Alafasy
  recitation): every verse as a point of light in the remembered order of revelation, five measurements filling a table
  stage by stage, and 2,000,000 random orders against the remembered one. `video/` holds the earlier data-style cut.

Note: in the Uthmani text the first ayah of each surah (except 1 and 9) begins with the basmala, as that edition ships it.
