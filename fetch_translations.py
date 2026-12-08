#!/usr/bin/env python3
"""Uygulamada olmayan dillerin meallerini api.quran.com'dan indirir.
Cikti: data/translations_extra.json  ({"extra.kk": [6236 satir], ...})
       data/translations_extra_meta.json (mütercim adlari, aciklamaya yazilir)
"""
import json, os, re, sys, time, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
CFG = json.load(open(os.path.join(HERE, "config.json"), encoding="utf-8"))
API = "https://api.quran.com/api/v4"

# dil kodu -> api.quran.com'daki dil adi (ilk eslesen ceviri alinir; config'de "api_id" verilirse o kullanilir)
LANG_NAMES = {"kk": "kazakh", "tg": "tajik", "ky": "kyrgyz", "az": "azeri", "id": "indonesian",
              "ms": "malay", "ur": "urdu", "fa": "persian", "bn": "bengali", "ar": "arabic",
              "sq": "albanian", "bs": "bosnian", "ha": "hausa", "so": "somali"}


def get(url):
    for i in range(5):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "kuran-video/1.0", "Accept": "application/json"})
            return json.load(urllib.request.urlopen(req, timeout=60))
        except Exception as e:
            print("tekrar:", url, e, file=sys.stderr); time.sleep(3 * (i + 1))
    raise SystemExit("indirilemedi: " + url)


def clean(t):
    t = re.sub(r"<sup[^>]*>.*?</sup>", "", t or "", flags=re.S)
    t = re.sub(r"<[^>]+>", "", t)
    return re.sub(r"\s+", " ", t).strip()


def main():
    res = get(API + "/resources/translations")["translations"]
    out, meta = {}, {}
    for code, conf in CFG["languages"].items():
        src = conf["source"]
        if not src.startswith("extra."):
            continue
        tid = conf.get("api_id")
        if not tid:
            want = LANG_NAMES.get(code, "")
            cands = [r for r in res if (r.get("language_name") or "").lower() == want]
            if not cands:
                print(f"[{code}] ceviri bulunamadi, atlandi"); continue
            tid = cands[0]["id"]; meta[src] = cands[0].get("translated_name", {}).get("name") or cands[0].get("name")
        rows = get(f"{API}/quran/translations/{tid}")["translations"]
        lines = [clean(r["text"]) for r in rows]
        if len(lines) != 6236:
            print(f"[{code}] {len(lines)} satir geldi (6236 olmali), atlandi"); continue
        out[src] = lines
        print(f"[{code}] tamam: id={tid} {meta.get(src, '')}")
    json.dump(out, open(os.path.join(HERE, "data", "translations_extra.json"), "w", encoding="utf-8"), ensure_ascii=False)
    json.dump(meta, open(os.path.join(HERE, "data", "translations_extra_meta.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
