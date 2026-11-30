"""scripts/thesis/ozgunluk.py: tez on taramasi tek akista (Zotero'suz, sahte derlemle).

Kosu: python tests/test_ozgunluk.py
Denetler: kopya yakalama, tirnakli alinti haric, taslak donusum uyarisi, kendi belge uyarisi,
atifsiz paragraf, \\yazilacak sayimi, LaTeX temizligi (yorum, denklem, cite), Turkce kucuk harf.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts" / "thesis"))
import ozgunluk as o  # noqa: E402

ok = 0


def check(cond, msg):
    global ok
    if not cond:
        print(f"FAIL: {msg}")
        sys.exit(1)
    ok += 1
    print(f"ok  {msg}")


KAYNAK = ("multi agent reinforcement learning allows each asset to be modelled as an agent that observes "
          "its local market state and exchanges learned messages with its neighbours before acting")
KENDI = ("bu tez borsa istanbul otuz endeksinde hisse basina bir ajan kullanan cok ajanli bir cerceve "
         "kurar ve iletisimin katkisini on kayitli testlerle olcer")
TASLAK = ("- iddia: tek ajanli yaklasim tum varliklari tek bir gozlem vektorunde gorur ve tek bir eylem "
          "vektoruyle karar verir bu yapi olceklenmeyi zorlastirir")

sources = {"SAHTE Kaynak": o.shingles(o.tokens(KAYNAK))}
own = {"seminer.md": o.shingles(o.tokens(KENDI))}

# 1) Kaynaktan atifsiz kopya yakalanir; ayni metin tirnak icinde haric tutulur
tex_kopya = "Giris cumlesi burada yer alir. " + KAYNAK + " sonra yazarin kendi yorumu gelir."
r = o.scan_chapter(tex_kopya, None, sources, own)
check(r["kaynak"] and r["kaynak"][0]["pay"] > 0.5 and r["durum"] == "UYARI", "kaynak kopyasi yakalanir")
tex_alinti = "Giris cumlesi burada yer alir. ``" + KAYNAK + "'' \\cite{X} sonra yazarin kendi yorumu gelir."
r = o.scan_chapter(tex_alinti, None, sources, own)
check(not r["kaynak"] and r["alinti_kelime"] >= 20, "tirnakli alinti eslesmeden haric, alinti sayilir")

# 2) Taslak birebir birakilirsa donusum uyarisi; yeniden yazilmissa uyari yok
r = o.scan_chapter(TASLAK.replace("- iddia:", "") + " \\cite{A}", TASLAK, {}, {})
check(any(w.startswith("TASLAK") for w in r["uyarilar"]), "taslak birebir -> donusum uyarisi")
yeniden = ("Tek ajanli kurulumda butun hisseler ayni gozlemde toplanir; ajan kararlarini da tek bir "
           "eylemle verir. Varlik sayisi buyudukce bu tasarim zorlanir \\cite{A}.")
r = o.scan_chapter(yeniden, TASLAK, {}, {})
check(r["taslak"]["pay"] == 0 and not r["uyarilar"], "yeniden yazilmis metin -> uyari yok")

# 3) Kendi onceki belgemizle (seminer) ortak pay uyarisi
r = o.scan_chapter(KENDI + " \\cite{A}", None, {}, own)
check(any(w.startswith("KENDI") for w in r["uyarilar"]), "kendi belgesiyle ortaklik uyarisi")

# 4) Atifsiz uzun paragraf listelenir, atifli olan listelenmez
uzun = " ".join(["kelime"] * 45)
r = o.scan_chapter(uzun + "\n\n" + uzun + " \\cite{B}", None, {}, {})
check(len(r["atifsiz_paragraf"]) == 1, "atifsiz paragraf sayisi 1")

# 5) LaTeX temizligi: yorum, denklem, \yazilacak, \underline argumani
tex = ("% yorum satiri gorunmez\n\\underline{Problem durumu}\n\\yazilacak{doldur {ic} burada}\n"
       "Metin $x^2$ ve \\begin{equation}a=b\\end{equation} sonu. Yuzde 5\\% oran.")
d = o.detex(tex)
toks = o.tokens(d["text"])
check(d["yazilacak"] == 1 and "yorum" not in toks and "doldur" not in toks and "problem" in toks
      and "oran" in toks and "a" not in toks, "detex: yorum/denklem/yazilacak atilir, \\underline argumani kalir")

# 6) Turkce kucuk harf: I -> ı, İ -> i
check(o.tokens("IŞIK İstanbul") == ["ışık", "istanbul"], "Turkce kucuk harf donusumu")

print(f"\n{ok} kontrol gecti")
