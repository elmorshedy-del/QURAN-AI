#!/usr/bin/env bash
# Re-downloads the recitation clips (Mishary Alafasy) and their word timings from quran.com.
set -e; cd "$(dirname "$0")/audio"
for k in 96:1 93:1 93:2 2:282 17:106; do
  s=${k%%:*}; a=${k##*:}; f=$(printf "%03d%03d" "$s" "$a")
  curl -sS --retry 3 "https://api.quran.com/api/v4/recitations/7/by_ayah/$k?fields=segments" > "seg_$f.json"
  curl -sS --retry 3 -o "rec_$f.mp3" "https://verses.quran.com/Alafasy/mp3/$f.mp3"
done
