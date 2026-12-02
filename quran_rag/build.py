"""Merge downloaded editions into one verse-per-line JSONL + markdown per surah."""
import json, pathlib
base = pathlib.Path(__file__).parent
ed = {k: json.load(open(base/"raw"/f"{k}.json"))["data"]["surahs"] for k in ["quran-uthmani","quran-simple-clean","en.sahih"]}
out = open(base/"quran.jsonl","w",encoding="utf-8")
md_dir = base/"surahs"; md_dir.mkdir(exist_ok=True)
n = 0
for su, ss, se in zip(*ed.values()):
    lines = [f"# {su['number']}. {su['englishName']} ({su['name']}) — {su['englishNameTranslation']}",
             f"Revelation: {su['revelationType']} · Ayahs: {len(su['ayahs'])}", ""]
    for au, as_, ae in zip(su["ayahs"], ss["ayahs"], se["ayahs"]):
        rec = {"ref": f"{su['number']}:{au['numberInSurah']}", "surah": su["number"],
               "surah_name_en": su["englishName"], "surah_name_ar": su["name"],
               "ayah": au["numberInSurah"], "global": au["number"], "juz": au["juz"],
               "page": au["page"], "revelation": su["revelationType"],
               "arabic": au["text"].lstrip("\ufeff"), "arabic_plain": as_["text"].lstrip("\ufeff"), "english": ae["text"]}
        out.write(json.dumps(rec, ensure_ascii=False)+"\n"); n += 1
        lines += [f"**{rec['ref']}** {rec['arabic']}", f"> {rec['english']}", ""]
    (md_dir/f"{su['number']:03d}.md").write_text("\n".join(lines), encoding="utf-8")
print(n, "ayahs")
