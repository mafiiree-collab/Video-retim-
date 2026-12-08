#!/usr/bin/env bash
# Kullanim: ./download_audio.sh <sure_no> <klasor>
# everyayah.com'dan karinin ayet ayet seslerini indirir (+ Besmele icin 001001.mp3)
set -euo pipefail
S=$1; OUT=$2
KARI=$(python3 -c "import json;print(json.load(open('config.json'))['audio_folder'])")
N=$(python3 -c "import json;print(len(json.load(open('data/quran_ar.json'))[$S-1]))")
mkdir -p "$OUT"
{ echo "001001"; for a in $(seq 1 "$N"); do printf "%03d%03d\n" "$S" "$a"; done; } | sort -u |
  xargs -P 8 -I{} sh -c '[ -s "'"$OUT"'/{}.mp3" ] || curl -sfL --retry 5 --retry-delay 3 -o "'"$OUT"'/{}.mp3" "https://everyayah.com/data/'"$KARI"'/{}.mp3"'
echo "indirildi: $(ls "$OUT" | wc -l) dosya"
