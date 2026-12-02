#!/usr/bin/env bash
# Word-by-word morphology (roots, dictionary forms, grammar) from the Quranic Arabic Corpus v0.4
# (corpus.quran.com, GNU GPL), via github.com/mustafa0x/quran-morphology. Kept out of git.
set -e; cd "$(dirname "$0")"; mkdir -p raw/morphology
curl -sS --retry 3 -o raw/morphology/quran-morphology.txt https://raw.githubusercontent.com/mustafa0x/quran-morphology/master/quran-morphology.txt
