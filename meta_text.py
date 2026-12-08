#!/usr/bin/env python3
"""Elle YouTube'a yukleme icin baslik + aciklama dosyasi yazar: out/<sure>_<dil>.txt"""
import os, sys
os.environ.setdefault("YT_CLIENT_ID", "-"); os.environ.setdefault("YT_CLIENT_SECRET", "-"); os.environ.setdefault("YT_REFRESH_TOKEN", "-")
import upload_youtube as u
s, lang, out = int(sys.argv[1]), sys.argv[2], sys.argv[3]
title = u.fmt(u.pick(u.YT["title"], lang), s, lang)[:100]
desc = u.fmt(u.pick(u.YT["description"], lang), s, lang)
tags = ", ".join(u.YT["tags"])
open(os.path.join(out, f"{s:03}_{lang}.txt"), "w", encoding="utf-8").write(
    f"BASLIK:\n{title}\n\nACIKLAMA:\n{desc}\n\nETIKETLER:\n{tags}\n")
