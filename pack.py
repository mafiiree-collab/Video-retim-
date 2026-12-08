#!/usr/bin/env python3
"""Bir dilin videolarini zip(ler)e koyar. GitHub'da bir dosya en fazla 2 GB olabilir;
daha buyukse otomatik parcalara boler (or. Abdullah_Basfar_uz_1-qism_001-040.zip).
Kullanim: python pack.py <dil> <klasor> <cikti_klasoru>
"""
import json, os, re, sys, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
CFG = json.load(open(os.path.join(HERE, "config.json"), encoding="utf-8"))
NAMES = json.load(open(os.path.join(HERE, "data", "surah_names.json"), encoding="utf-8"))
LIMIT = int(1.9 * 1024 ** 3)
KL = json.load(open(os.path.join(HERE, "kariler.json"), encoding="utf-8"))
CFG["zip_prefix"] = KL["reciters"][os.environ.get("KARI") or KL["order"][0]]["zip"]

lang, src, dst = sys.argv[1:4]
os.makedirs(dst, exist_ok=True)
nk = CFG["languages"][lang].get("names", "en")
if nk not in ("uz", "tr", "en"):
    nk = "en"


def clean(t):
    t = t.replace("ʻ", "").replace("'", "").replace("â", "a").replace("î", "i").replace("û", "u")
    t = t.replace("İ", "I").replace("ı", "i").replace("ş", "s").replace("ç", "c").replace("ğ", "g").replace("ö", "o").replace("ü", "u")
    return re.sub(r"[^A-Za-z0-9]+", "-", t).strip("-")


items = []
for f in sorted(os.listdir(src)):
    m = re.match(rf"^(\d{{3}})_{re.escape(lang)}\.mp4$", f)
    if not m:
        continue
    s = int(m.group(1))
    nice = f"{s:03}_{clean(NAMES[nk][s - 1])}_{CFG['zip_prefix']}_{lang}"
    files = [(os.path.join(src, f), nice + ".mp4")]
    for ext, suf in (("_thumb.jpg", "_kapak.jpg"), (".txt", "_baslik.txt")):
        p = os.path.join(src, f"{s:03}_{lang}{ext}")
        if os.path.exists(p):
            files.append((p, nice + suf))
    items.append((s, files, sum(os.path.getsize(p) for p, _ in files)))

if not items:
    sys.exit("video yok")

groups, cur, size = [], [], 0
for it in items:
    if cur and size + it[2] > LIMIT:
        groups.append(cur); cur, size = [], 0
    cur.append(it); size += it[2]
groups.append(cur)

full = len(items) == 114
pre = f"{CFG['zip_prefix']}_{lang}"
for i, g in enumerate(groups, 1):
    a, b = g[0][0], g[-1][0]
    rng = f"{a:03}" if a == b else f"{a:03}-{b:03}"
    if len(groups) == 1:
        name = pre + (".zip" if full else f"_{rng}.zip")
    else:
        name = f"{pre}_{i}-qism_{rng}.zip"
    with zipfile.ZipFile(os.path.join(dst, name), "w", zipfile.ZIP_STORED) as z:
        for _, files, _ in g:
            for p, arc in files:
                z.write(p, arc)
                if p.endswith(".mp4"):
                    os.remove(p)  # disk dolmasin
    print(name)
