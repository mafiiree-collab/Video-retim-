#!/usr/bin/env python3
"""Karinin bir suresinin seslerini indirir.  Kullanim: KARI=... python download_audio.py <sure> <klasor>
Once everyayah'tan ayet ayet; eksik varsa ve tam sure kaynagi + zamanlamasi varsa tam sure dosyasi."""
import gzip, json, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__))
KL = json.load(open(os.path.join(HERE, "kariler.json"), encoding="utf-8"))
REC = KL["reciters"][os.environ.get("KARI") or KL["order"][0]]
Q = json.load(open(os.path.join(HERE, "data", "quran_ar.json"), encoding="utf-8"))
TIM = json.loads(gzip.decompress(open(os.path.join(HERE, "data", REC["timings"]), "rb").read()))
s, out = int(sys.argv[1]), sys.argv[2]
os.makedirs(out, exist_ok=True)


def get(url, path):
    if os.path.exists(path) and os.path.getsize(path) > 0:
        return True
    r = subprocess.run(["curl", "-sfL", "--retry", "6", "--retry-delay", "4", "-o", path, url])
    if r.returncode == 0 and os.path.exists(path) and subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration", path],
            capture_output=True).returncode != 0:
        r = subprocess.CompletedProcess(r.args, 1)  # bozuk dosya
    if r.returncode or not os.path.exists(path) or os.path.getsize(path) == 0:
        if os.path.exists(path): os.remove(path)
        return False
    return True


has_seg = bool(REC.get("seg_url") and TIM.get("~s", {}).get(str(s)))
if REC.get("everyayah"):
    names = ["001001"] + [f"{s:03}{a:03}" for a in range(1, len(Q[s - 1]) + 1)]
    # ayni kaydin baska klasorleri (zamanlama dosyasinin adi genelde ayni kaydin baska kalitesi)
    import re
    base = re.sub(r"_?\d+kbps.*$", "", REC["everyayah"])
    cands = [REC["everyayah"], os.path.basename(REC["timings"])[:-4]] + [f"{base}_{b}kbps" for b in (192, 128, 64, 48, 40, 32)]
    alts = list(dict.fromkeys(cands))

    def one(n):
        return any(get(f"https://everyayah.com/data/{f}/{n}.mp3", os.path.join(out, n + ".mp3")) for f in alts)
    with ThreadPoolExecutor(8) as ex:
        ok = list(ex.map(one, names))
    if all(ok):
        print("ayet ayet indirildi:", len(names)); sys.exit(0)
    print("eksik ayet:", [n for n, o in zip(names, ok) if not o][:10])
    if not has_seg:
        sys.exit("ses eksik ve tam sure kaynagi yok")
    for n in names[1:]:
        p = os.path.join(out, n + ".mp3")
        if os.path.exists(p): os.remove(p)
if not has_seg:
    sys.exit("ses kaynagi yok")
if not get(REC["seg_url"] + f"{s:03}.mp3", os.path.join(out, f"{s:03}.mp3")):
    sys.exit("tam sure indirilemedi")
print("tam sure indirildi")
