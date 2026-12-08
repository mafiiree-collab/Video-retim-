#!/usr/bin/env bash
# Kullanim: ./download_audio.sh <sure_no> <klasor>
# config.json: audio_mode "surah" -> tek tam sure dosyasi (audio_url), yoksa everyayah ayet ayet
set -euo pipefail
S=$1; OUT=$2
mkdir -p "$OUT"
MODE=$(python3 -c "import json;print(json.load(open('config.json')).get('audio_mode',''))")
if [ "$MODE" = "surah" ]; then
  URL=$(python3 -c "import json;print(json.load(open('config.json'))['audio_url'].format(s=$S))")
  F=$(printf "%03d" "$S")
  curl -sfL --retry 6 --retry-delay 5 -o "$OUT/$F.mp3" "$URL"
  ls -la "$OUT/$F.mp3"; exit 0
fi
KARI=$(python3 -c "import json;print(json.load(open('config.json'))['audio_folder'])")
N=$(python3 -c "import json;print(len(json.load(open('data/quran_ar.json'))[$S-1]))")
{ echo "001001"; for a in $(seq 1 "$N"); do printf "%03d%03d\n" "$S" "$a"; done; } | sort -u |
  xargs -P 8 -I{} sh -c '[ -s "'"$OUT"'/{}.mp3" ] || curl -sfL --retry 5 --retry-delay 3 -o "'"$OUT"'/{}.mp3" "https://everyayah.com/data/'"$KARI"'/{}.mp3"'
echo "indirildi: $(ls "$OUT" | wc -l) dosya"
