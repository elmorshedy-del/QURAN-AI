# Quran RAG corpus (side project)

Full Quran — 114 surahs, 6,236 ayahs — for retrieval / Q&A. Not used by the main app.

- `quran.jsonl` — one ayah per line: `ref` (e.g. `2:255`), surah names, juz, page, revelation type,
  `arabic` (Uthmani script), `arabic_plain` (no diacritics, for search), `english` (Sahih International).
- `surahs/001.md … 114.md` — readable per-surah files (Arabic + English).
- `raw/` — original downloads from api.alquran.cloud (editions: quran-uthmani, quran-simple-clean, en.sahih).
- `build.py` — rebuilds the two outputs from `raw/`. `search.py` — `python3 search.py 2:255`, `2:1-5`, `"mercy"`, or Arabic `رحمة`.

Note: in the Uthmani text the first ayah of each surah (except 1 and 9) begins with the basmala, as that edition ships it.
