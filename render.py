#!/usr/bin/env python3
"""Bir sure icin kelime takipli Kur'an videosu uretir.

Kullanim:
  python render.py --sure 2 --audio audio/ --out out/
  (audio/ klasorunde 001001.mp3 ... seklinde ayet ayet sesler olmali)

Cikti: out/002.mp4, out/002_<dil>.srt, out/002_thumb.jpg, out/002.json (baslik vs.)
"""
import argparse, gzip, json, os, re, subprocess, sys, tempfile, shutil
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(HERE, "data")
CFG = json.load(open(os.path.join(HERE, "config.json"), encoding="utf-8"))

W, H = CFG["width"], CFG["height"]
FPS = CFG["fps"]
MARK = re.compile(r"^[ۖ-ۭ٠-٩۰-۹\d]+$")

Q = json.load(open(os.path.join(D, "quran_ar.json"), encoding="utf-8"))
NAMES = json.load(open(os.path.join(D, "surah_names.json"), encoding="utf-8"))
KL = json.load(open(os.path.join(HERE, "kariler.json"), encoding="utf-8"))
KARI = os.environ.get("KARI") or KL["order"][0]
REC = KL["reciters"][KARI]
TIM = json.loads(gzip.decompress(open(os.path.join(D, REC["timings"]), "rb").read()))
VOC = ("يَا", "هَا", "وَيَا")


def verse_words(rs, ra, sg):
    """Metni kelimelere boler ve karinin zamanlamasindaki kelime sayisina uydurur.
    Bazi zamanlamalar "يَا أَيُّهَا" gibi nida kelimelerini tek kelime sayar."""
    w = [t for t in Q[rs - 1][ra - 1].split() if not MARK.match(t)]
    if not sg:
        return w, sg
    m = max(sg[1::4])
    if m == len(w):
        return w, sg
    mg, i = [], 0
    while i < len(w):
        if w[i] in VOC and i + 1 < len(w):
            mg.append(w[i] + " " + w[i + 1]); i += 2
        else:
            mg.append(w[i]); i += 1
    if m == len(mg):
        return mg, sg
    # nadir durum: zamanlamayi orantili dagit
    n, out = len(w), []
    for x in range(0, len(sg), 4):
        a = min(n - 1, sg[x] * n // m); b = max(a + 1, min(n, sg[x + 1] * n // m))
        out += [a, b, sg[x + 2], sg[x + 3]]
    return w, out


FONT_DIRS = [D, "/usr/share/fonts/truetype/noto", "/usr/share/fonts/opentype/noto"]


def F(name, size):
    for d in FONT_DIRS:
        if os.path.exists(os.path.join(d, name)):
            return ImageFont.truetype(os.path.join(d, name), size, layout_engine=ImageFont.Layout.RAQM)
    raise SystemExit("Yazi tipi yok: " + name)


# ---------------- metin yardimcilari ----------------
def strip_comment(t):
    """Mealdeki parantez icindeki uzun aciklamalari atar (Sodik mealinde cok var)."""
    prev = None
    while prev != t:
        prev = t
        t = re.sub(r"\s*\([^()]*\)", "", t)
        t = re.sub(r"\s*\[[^\[\]]*\]", "", t) if CFG.get("strip_brackets") else t
    t = re.sub(r"<[^>]+>", "", t)  # html/dipnot
    return re.sub(r"\s+", " ", t).strip()


CYR = {"а":"a","б":"b","в":"v","г":"g","д":"d","е":"e","ё":"yo","ж":"j","з":"z","и":"i","й":"y","к":"k","л":"l","м":"m","н":"n","о":"o","п":"p","р":"r","с":"s","т":"t","у":"u","ф":"f","х":"x","ц":"ts","ч":"ch","ш":"sh","щ":"sh","ъ":"ʼ","ы":"i","ь":"","э":"e","ю":"yu","я":"ya","ў":"oʻ","қ":"q","ғ":"gʻ","ҳ":"h"}


def uz_latin(t):
    """O'zbek kirill -> lotin (meal ve altyazi icin)."""
    out = []
    for i, ch in enumerate(t):
        lo = ch.lower()
        if lo not in CYR:
            out.append(ch); continue
        r = CYR[lo]
        if lo == "е" and (i == 0 or not t[i - 1].isalpha()):
            r = "ye"
        if ch != lo and r:
            nxt = t[i + 1] if i + 1 < len(t) else ""
            r = r.upper() if (nxt.isupper() and len(r) > 1) else r[0].upper() + r[1:]
        out.append(r)
    return "".join(out)


def tr_text(lang, s, a, TR):
    src = CFG["languages"][lang]["source"]
    t = strip_comment(TR[src][CFG_IDX(s, a)])
    if CFG["languages"][lang].get("latin"):
        t = uz_latin(t)
    return t


def CFG_IDX(s, a):
    return sum(len(x) for x in Q[: s - 1]) + a - 1


def wrap(text, font, maxw, direction=None):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if font.getlength(t, direction=direction) <= maxw or not cur:
            cur = t
        else:
            lines.append(cur); cur = w
    if cur:
        lines.append(cur)
    return lines


# ---------------- arapca yerlesim ----------------
class ArLayout:
    """Kelimeleri sagdan sola satirlara dizer, her kelimenin konumunu bilir."""

    def __init__(self, words, size, maxw):
        self.font = F(CFG["arabic_font"], size)
        self.size = size
        self.sp = self.font.getlength(" ", direction="rtl") * 1.15
        self.ws = [self.font.getlength(w, direction="rtl") for w in words]
        self.lines, cur, cw = [], [], 0
        for i, w in enumerate(self.ws):
            add = w + (self.sp if cur else 0)
            if cur and cw + add > maxw:
                self.lines.append(cur); cur, cw = [], 0; add = w
            cur.append(i); cw += add
        if cur:
            self.lines.append(cur)
        self.lh = int(size * CFG["arabic_line_height"])

    def line_of(self, i):
        for k, ln in enumerate(self.lines):
            if i in ln:
                return k
        return 0


# ---------------- arka plan ----------------
def make_bg():
    c1, c2 = CFG["bg_top"], CFG["bg_bottom"]
    bg = Image.new("RGB", (W, H))
    px = ImageDraw.Draw(bg)
    for y in range(H):
        f = y / (H - 1)
        px.line([(0, y), (W, y)], fill=tuple(int(c1[k] + (c2[k] - c1[k]) * f) for k in range(3)))
    # yumusak isik
    glow = Image.new("L", (W, H), 0)
    ImageDraw.Draw(glow).ellipse([W * 0.15, -H * 0.5, W * 0.85, H * 0.45], fill=70)
    glow = glow.filter(ImageFilter.GaussianBlur(160))
    bg = Image.composite(Image.new("RGB", (W, H), (120, 170, 235)), bg, glow)
    return bg


# ---------------- kare cizimi ----------------
def draw_frame(bg, header, ar, words, state, page_lines, trans_lines, tfont, badge, progress, counter, nlines_ar, nlines_tr, tdir=None):
    im = bg.copy()
    d = ImageDraw.Draw(im, "RGBA")
    M = CFG["margin"]
    # ust bilgi
    d.text((M, 60), header["title"], font=F("Inter-Bold.otf", 54), fill=(255, 255, 255))
    d.text((M, 128), header["reciter"], font=F("Inter-Regular.otf", 34), fill=(180, 205, 240))
    af = F(CFG["arabic_font"], 84)
    d.text((W - M, 40), header["ar"], font=af, fill=(255, 255, 255), anchor="ra", direction="rtl")

    # ayet rozeti
    bf = F("Inter-Bold.otf", 32)
    bw = d.textlength(badge, font=bf) + 48
    lh_tr = int(tfont.size * (1.75 if tdir else 1.42))
    block = 70 + nlines_ar * ar.lh + 50 + nlines_tr * lh_tr
    top = int(230 + max(0, (H - 120 - 230 - block) / 2)) + 70
    d.rounded_rectangle([W / 2 - bw / 2, top - 70, W / 2 + bw / 2, top - 18], radius=26, fill=(52, 132, 222))
    d.text((W / 2, top - 44), badge, font=bf, fill=(255, 255, 255), anchor="mm")

    # arapca satirlar
    y = top + ar.lh * 0.72
    for ln in page_lines:
        idx = ar.lines[ln]
        lw = sum(ar.ws[i] for i in idx) + ar.sp * (len(idx) - 1)
        x = W / 2 + lw / 2  # sag kenar
        for i in idx:
            wx = x - ar.ws[i]
            st = state[i]
            if st == 1:
                pad = ar.size * 0.18
                d.rounded_rectangle([wx - pad, y - ar.size * 0.95, x + pad, y + ar.size * 0.42],
                                    radius=int(ar.size * 0.3), fill=(255, 255, 255, 34))
                col = tuple(CFG["color_current"])
            elif st == 2:
                col = tuple(CFG["color_read"])
            else:
                col = tuple(CFG["color_wait"])
            d.text((wx, y), words[i], font=ar.font, fill=col, anchor="ls", direction="rtl")
            x = wx - ar.sp
        y += ar.lh

    # meal
    ty = top + nlines_ar * ar.lh + 50
    lh = lh_tr
    for t in trans_lines:
        d.text((W / 2, ty), t, font=tfont, fill=(232, 238, 248), anchor="ma", direction=tdir)
        ty += lh

    # alt: sayac + ilerleme
    sf = F("Inter-Medium.otf", 30)
    by = H - 62
    d.text((M, by), counter, font=sf, fill=(210, 222, 240), anchor="lm")
    x0, x1 = M + 190, W - M
    d.rounded_rectangle([x0, by - 5, x1, by + 5], radius=5, fill=(255, 255, 255, 50))
    d.rounded_rectangle([x0, by - 5, x0 + max(10, (x1 - x0) * progress), by + 5], radius=5, fill=(255, 255, 255, 230))
    return im


# ---------------- ana ----------------
def word_states(sg, n, t):
    """Uygulamadaki timStat ile ayni mantik: 2=okundu 1=okunuyor 0=bekliyor."""
    st = [0] * n
    for x in range(0, len(sg), 4):
        w0, w1, a0, a1 = sg[x:x + 4]
        if t < a0:
            continue
        for j in range(w0, n):
            st[j] = 0
        for j in range(w0, min(w1, n)):
            st[j] = 2 if t >= a1 else 1
    last = max([j for j in range(n) if st[j] == 2], default=-1)
    for j in range(last):
        if not st[j]:
            st[j] = 2
    return st


def dur_ms(path):
    out = subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                   "-of", "default=nw=1:nk=1", path]).decode().strip()
    return int(float(out) * 1000)


def srt_time(ms):
    h, ms = divmod(int(ms), 3600000); m, ms = divmod(ms, 60000); s, ms = divmod(ms, 1000)
    return f"{h:02}:{m:02}:{s:02},{ms:03}"


def split_chunks(text, maxlen):
    words, out, cur = text.split(), [], ""
    for w in words:
        if cur and len(cur) + 1 + len(w) > maxlen:
            out.append(cur); cur = w
        else:
            cur = (cur + " " + w).strip()
    if cur:
        out.append(cur)
    return out or [""]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sure", type=int, required=True)
    ap.add_argument("--audio", required=True)
    ap.add_argument("--out", default="out")
    ap.add_argument("--dil", default=CFG["screen_language"], help="ekrana yazilacak meal dili (config languages)")
    ap.add_argument("--ayet", default="", help="test icin ayet araligi, or. 1-5 veya 282")
    args = ap.parse_args()
    s = args.sure
    os.makedirs(args.out, exist_ok=True)
    TR = json.load(open(os.path.join(D, "translations.json"), encoding="utf-8"))
    extra = os.path.join(D, "translations_extra.json")
    if os.path.exists(extra):
        TR.update(json.load(open(extra, encoding="utf-8")))
    langs = [l for l in CFG["languages"] if CFG["languages"][l]["source"] in TR]
    screen = args.dil
    LC = CFG["languages"][screen]
    if LC["source"] not in TR:
        sys.exit(f"{screen} meali yok (once fetch_translations.py calistir)")
    tfile = LC.get("font", "Inter-Regular.otf")
    tdir = "rtl" if LC.get("rtl") else None

    ayets = list(range(1, len(Q[s - 1]) + 1))
    if args.ayet:
        a, _, b = args.ayet.partition("-")
        ayets = list(range(int(a), int(b or a) + 1))

    # oynatma listesi: (anahtar, ses dosyasi, arapca, zamanlama, meal anahtari)
    # oynatma listesi: (anahtar, sure, ayet, sure_ms, zamanlama, ses_dosyasi)
    items, audio_files = [], []
    if os.path.exists(os.path.join(args.audio, f"{s:03}.mp3")) and TIM.get("~s", {}).get(str(s)):
        # tam sure dosyasi: ayet sinirlari TIM["~s"] icinde
        path = os.path.join(args.audio, f"{s:03}.mp3")
        if not os.path.exists(path):
            sys.exit(f"Ses yok: {path}")
        fdur = dur_ms(path); audio_files.append(path)
        L = TIM["~s"][str(s)]
        if L[0][0] > 0:
            if s not in (1, 9):
                items.append(("b", 1, 1, L[0][0], "all"))
            else:
                items.append(("i", s, 1, L[0][0], "none"))
        for a in range(1, len(L) + 1):
            end = L[a][0] if a < len(L) else fdur
            items.append((str(a), s, a, max(1, end - L[a - 1][0]), TIM.get(f"{s}:{a}") or []))
    else:
        if s not in (1, 9) and CFG.get("bismillah", True):
            items.append(("b", 1, 1, None, None))
        for a in ayets:
            items.append((str(a), s, a, None, None))

    bg = make_bg()
    sn = lambda lang: (NAMES.get(lang) or NAMES["en"])[s - 1]
    title_name = sn(CFG["languages"][screen].get("names", screen))
    if CFG["languages"][screen].get("latin"):
        title_name = uz_latin(title_name)
    rec = {k: REC[k] for k in ("uz", "tr", "ru", "en", "ar")}
    header = {"title": CFG["title_tpl"].format(name=title_name, n=s),
              "reciter": rec.get(screen, rec.get(screen.split("-")[0], rec["en"])), "ar": NAMES["ar"][s - 1],
              "label": LC.get("label", "")}

    tmp = tempfile.mkdtemp()
    concat_img, concat_aud = [], list(audio_files)
    subs = {l: [] for l in langs}
    clock = 0
    total = len(Q[s - 1])
    maxw = W - 2 * CFG["margin"] - 40
    fno = 0
    for key, rs, ra, dur, sg in items:
        if dur is None:
            path = os.path.join(args.audio, f"{rs:03}{ra:03}.mp3")
            if not os.path.exists(path):
                sys.exit(f"Ses yok: {path}")
            dur = dur_ms(path)
            concat_aud.append(path)
            sg = TIM.get(f"{rs}:{ra}") or []
        fixed = sg if isinstance(sg, str) else None
        if fixed:
            sg = []
        words, sg = verse_words(rs, ra, sg)
        n = len(words)
        # Arapca yazi boyutu: sigana kadar kucult, sigmazsa sayfala
        for size in range(CFG["arabic_max"], CFG["arabic_min"] - 1, -4):
            ar = ArLayout(words, size, maxw)
            if len(ar.lines) <= CFG["arabic_max_lines"]:
                break
        pages = [list(range(i, min(i + CFG["arabic_max_lines"], len(ar.lines))))
                 for i in range(0, len(ar.lines), CFG["arabic_max_lines"])]
        # meal
        ttxt = tr_text(screen, rs, ra, TR) if key != "b" or True else ""
        tchunks = None
        for tsize in range(CFG["trans_max"], CFG["trans_min"] - 1, -2):
            tfont = F(tfile, tsize)
            tl = wrap(ttxt, tfont, W - 2 * CFG["margin"], tdir)
            if len(tl) <= CFG["trans_max_lines"]:
                tchunks = [tl]; break
        if tchunks is None:
            tchunks = [tl[i:i + CFG["trans_max_lines"]] for i in range(0, len(tl), CFG["trans_max_lines"])]
        badge = f"{rs}:{ra}"
        if key == "b":
            badge = CFG.get("bismillah_badge", "Bismillah")
        ayno = int(key) if key.isdigit() else 0

        # durum degisim anlari
        cuts = sorted(set([0] + [x for k in range(0, len(sg), 4) for x in sg[k + 2:k + 4]] ))
        cuts = [c for c in cuts if c < dur] + [dur]
        segs = []
        for i in range(len(cuts) - 1):
            t0, t1 = cuts[i], cuts[i + 1]
            if t1 - t0 < 1:
                continue
            st = word_states(sg, n, t0) if sg else ([0] * n if fixed == "none" else [2] * n)
            if segs and segs[-1][2] == st:
                segs[-1][1] = t1
            else:
                segs.append([t0, t1, st])
        if not segs:
            segs = [[0, dur, [0] * n]]
        for t0, t1, st in segs:
            cur = [i for i in range(n) if st[i] == 1]
            lastread = max([i for i in range(n) if st[i] == 2], default=0)
            focus = cur[0] if cur else lastread
            pg = next((p for p in pages if ar.line_of(focus) in p), pages[0])
            frac = (focus + 1) / max(n, 1) if any(st) else 0
            tc = tchunks[min(len(tchunks) - 1, int(frac * len(tchunks)))] if len(tchunks) > 1 else tchunks[0]
            prog = ((ayno - 1 + frac) / total) if ayno else 0
            im = draw_frame(bg, header, ar, words, st, pg, tc, tfont, badge, max(0, prog),
                            f"{ayno} / {total}" if ayno else f"0 / {total}",
                            max(len(p) for p in pages), max(len(c) for c in tchunks), tdir)
            p = os.path.join(tmp, f"f{fno:06}.png"); fno += 1
            im.save(p, compress_level=1)
            concat_img.append((p, (t1 - t0) / 1000))

        # altyazilar (her dil)
        for l in (langs if CFG.get("make_srt") else []):
            txt = tr_text(l, rs, ra, TR)
            ch = split_chunks(txt, CFG["srt_chunk_chars"])
            tot = sum(len(c) for c in ch) or 1
            t = clock
            for c in ch:
                d_ = dur * len(c) / tot
                subs[l].append((t, t + d_, c)); t += d_
        clock += dur
        print(f"{key} tamam ({len(segs)} kare)", flush=True)

    # ffmpeg girdileri
    with open(os.path.join(tmp, "img.txt"), "w") as f:
        for p, du in concat_img:
            f.write(f"file '{p}'\nduration {du:.3f}\n")
        f.write(f"file '{concat_img[-1][0]}'\n")
    with open(os.path.join(tmp, "aud.txt"), "w") as f:
        for p in concat_aud:
            f.write(f"file '{os.path.abspath(p)}'\n")
    base = f"{s:03}_{screen}"
    out = os.path.join(args.out, base + ".mp4")
    subprocess.check_call(["ffmpeg", "-y", "-v", "error",
                           "-f", "concat", "-safe", "0", "-i", os.path.join(tmp, "aud.txt"), "-vn", "-map", "0:a",
                           "-c:a", "aac", "-b:a", "128k", os.path.join(tmp, "a.m4a")])
    subprocess.check_call(["ffmpeg", "-y", "-v", "error",
                           "-f", "concat", "-safe", "0", "-i", os.path.join(tmp, "img.txt"),
                           "-i", os.path.join(tmp, "a.m4a"),
                           "-vf", f"fps={FPS},format=yuv420p", "-c:v", "libx264", "-preset", "veryfast",
                           "-tune", "stillimage", "-crf", "20", "-c:a", "copy", "-shortest",
                           "-movflags", "+faststart", out])
    for l, rows in (subs.items() if CFG.get("make_srt") else []):
        with open(os.path.join(args.out, f"{s:03}_{l}.srt"), "w", encoding="utf-8") as f:
            for i, (a, b, t) in enumerate(rows, 1):
                f.write(f"{i}\n{srt_time(a)} --> {srt_time(b)}\n{t}\n\n")
    make_thumb(s, bg, header, os.path.join(args.out, base + "_thumb.jpg"))
    shutil.rmtree(tmp)
    print("Bitti:", out)


def make_thumb(s, bg, header, path):
    im = bg.copy(); d = ImageDraw.Draw(im)
    d.text((W / 2, H * 0.40), NAMES["ar"][s - 1], font=F(CFG["arabic_font"], 260), fill=(255, 255, 255),
           anchor="mm", direction="rtl")
    d.text((W / 2, H * 0.68), header["title"], font=F("Inter-Bold.otf", 96), fill=(255, 255, 255), anchor="mm")
    d.text((W / 2, H * 0.80), header["reciter"], font=F("Inter-Medium.otf", 56), fill=(190, 212, 245), anchor="mm")
    if header.get("label"):
        lf = F("Inter-Bold.otf", 44); lw = d.textlength(header["label"], font=lf) + 60
        d.rounded_rectangle([W / 2 - lw / 2, H * 0.89 - 34, W / 2 + lw / 2, H * 0.89 + 34], radius=34, fill=(52, 132, 222))
        d.text((W / 2, H * 0.89), header["label"], font=lf, fill=(255, 255, 255), anchor="mm")
    im.resize((1280, 720), Image.LANCZOS).save(path, quality=90)


if __name__ == "__main__":
    main()
