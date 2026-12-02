#!/usr/bin/env bash
# Re-downloads raw Ibn Kathir (English + Arabic) from spa5k/tafsir_api, then run build_tafsir.py.
set -e; cd "$(dirname "$0")"
for lang in en ar; do mkdir -p raw/tafsir/$lang; done
for s in $(seq 1 114); do
  curl -sS --retry 3 -o raw/tafsir/en/$s.json https://raw.githubusercontent.com/spa5k/tafsir_api/main/tafsir/en-tafisr-ibn-kathir/$s.json
  curl -sS --retry 3 -o raw/tafsir/ar/$s.json https://raw.githubusercontent.com/spa5k/tafsir_api/main/tafsir/ar-tafsir-ibn-kathir/$s.json
done
