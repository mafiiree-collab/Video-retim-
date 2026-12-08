#!/usr/bin/env python3
"""Hazir videolari YouTube'a yukler (gunluk kota dolana kadar), kaldigi yeri yukleme.json'a yazar.

Gerekli ortam degiskenleri (GitHub Secrets): YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN
Kota (gunluk 10.000 birim): video 1600, kapak 50, oynatma listesi 50 -> gunde ~5 video.
Sira: config.json video_languages sirasiyla, her dilde 1..114.
"""
import json, os, sys, glob, urllib.request, urllib.parse, urllib.error

HERE = os.path.dirname(os.path.abspath(__file__))
CFG = json.load(open(os.path.join(HERE, "config.json"), encoding="utf-8"))
YT = CFG["youtube"]
KL = json.load(open(os.path.join(HERE, "kariler.json"), encoding="utf-8"))
REC = KL["reciters"][os.environ.get("KARI") or KL["order"][0]]
YT["reciter"] = {k: REC[k] for k in ("uz", "tr", "ru", "en", "ar")}
YT["tags"] = ["Quran", "Qur'on", "Kuran", REC["en"], REC["uz"], REC["ar"], "word by word", "Quran tilovat", "Kuran meali"]
NAMES = json.load(open(os.path.join(HERE, "data", "surah_names.json"), encoding="utf-8"))
Q = json.load(open(os.path.join(HERE, "data", "quran_ar.json"), encoding="utf-8"))
META_F = os.path.join(HERE, "data", "translations_extra_meta.json")
TMETA = json.load(open(META_F, encoding="utf-8")) if os.path.exists(META_F) else {}
STATE_F = os.path.join(HERE, "yukleme.json")
STATE = json.load(open(STATE_F)) if os.path.exists(STATE_F) else {}
BUDGET = int(os.environ.get("KOTA", YT.get("daily_quota", 9500)))
used = 0
TOK = None
CREDIT = {"uz.sodik": "Muhammad Sodiq Muhammad Yusuf", "tr.diyanet": "Diyanet İşleri Başkanlığı",
          "ru.kuliev": "Эльмир Кулиев", "en.sahih": "Saheeh International"}


def save():
    json.dump(STATE, open(STATE_F, "w"), indent=1, ensure_ascii=False)


def token():
    data = urllib.parse.urlencode({"client_id": os.environ["YT_CLIENT_ID"], "client_secret": os.environ["YT_CLIENT_SECRET"],
                                   "refresh_token": os.environ["YT_REFRESH_TOKEN"], "grant_type": "refresh_token"}).encode()
    return json.load(urllib.request.urlopen("https://oauth2.googleapis.com/token", data))["access_token"]


def req(method, url, body=None, headers=None):
    h = {"Authorization": "Bearer " + TOK}
    h.update(headers or {})
    try:
        resp = urllib.request.urlopen(urllib.request.Request(url, data=body, method=method, headers=h), timeout=1800)
        return resp, resp.read()
    except urllib.error.HTTPError as e:
        msg = e.read().decode(errors="replace")
        if "quotaExceeded" in msg:
            print("Gunluk kota doldu, yarin devam."); save(); sys.exit(0)
        raise SystemExit(f"YouTube hatasi {e.code}: {msg[:800]}")


def pick(d, lang):
    return d.get(lang) or d.get(lang.split("-")[0]) or d["en"]


def fmt(tpl, s, lang):
    L = CFG["languages"][lang]
    name = (NAMES.get(L.get("names", "en")) or NAMES["en"])[s - 1]
    src = L["source"]
    return tpl.format(n=s, name=name, ar=NAMES["ar"][s - 1], ayat=len(Q[s - 1]), reciter=pick(YT["reciter"], lang),
                      translator=CREDIT.get(src) or TMETA.get(src) or "quran.com", label=L.get("label", ""))


def upload_video(s, lang, mp4):
    global used
    code = CFG["languages"][lang].get("yt", lang)
    snippet = {"title": fmt(pick(YT["title"], lang), s, lang)[:100],
               "description": fmt(pick(YT["description"], lang), s, lang)[:4900],
               "tags": YT["tags"], "categoryId": YT.get("category", "27"), "defaultLanguage": code, "defaultAudioLanguage": "ar"}
    body = json.dumps({"snippet": snippet, "status": {"privacyStatus": YT["privacy"], "selfDeclaredMadeForKids": False}}).encode()
    resp, _ = req("POST", "https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status",
                  body, {"Content-Type": "application/json; charset=UTF-8", "X-Upload-Content-Type": "video/mp4",
                         "X-Upload-Content-Length": str(os.path.getsize(mp4))})
    with open(mp4, "rb") as f:
        _, out = req("PUT", resp.headers["Location"], f.read(), {"Content-Type": "video/mp4"})
    used += 1600
    return json.loads(out)["id"]


def main():
    global TOK, used
    TOK = token()
    for mp4 in sorted(glob.glob(os.path.join("dl", "*.mp4"))):
        base = os.path.basename(mp4)[:-4]           # 002_uz
        s, lang = int(base[:3]), base[4:]
        st = STATE.setdefault(f"{lang}/{s}", {})
        if not st.get("video"):
            if used + 1600 > BUDGET: break
            st["video"] = upload_video(s, lang, mp4); save()
            print(f"{lang} {s}: https://youtu.be/{st['video']}")
        vid = st["video"]
        thumb = os.path.join("dl", base + "_thumb.jpg")
        if YT.get("thumbnail") and not st.get("thumb") and os.path.exists(thumb) and used + 50 <= BUDGET:
            try:
                req("POST", f"https://www.googleapis.com/upload/youtube/v3/thumbnails/set?videoId={vid}",
                    open(thumb, "rb").read(), {"Content-Type": "image/jpeg"}); st["thumb"] = True
            except SystemExit as e:
                print("Kapak yuklenemedi (kanal telefonla dogrulanmamis olabilir):", e); st["thumb"] = "hata"
            used += 50; save()
        pl = YT.get("playlist_ids", {}).get(lang)
        if pl and not st.get("playlist") and used + 50 <= BUDGET:
            req("POST", "https://www.googleapis.com/youtube/v3/playlistItems?part=snippet",
                json.dumps({"snippet": {"playlistId": pl, "resourceId": {"kind": "youtube#video", "videoId": vid}}}).encode(),
                {"Content-Type": "application/json"})
            st["playlist"] = True; used += 50; save()
    save()
    print("Kullanilan kota:", used)


if __name__ == "__main__":
    main()
