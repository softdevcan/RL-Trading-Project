"""Tez bolumleri icin yerel ozgunluk on taramasi (Turnitin'den ONCE).

Kullanim (repo kokunden):
    python scripts/thesis/ozgunluk.py                      # tum bolumler, ozet ekrana
    python scripts/thesis/ozgunluk.py ch1 ch2 --spans       # secili bolumler + eslesen diziler
    python scripts/thesis/ozgunluk.py --save                # JSON'u measurements altina yazar
    python scripts/thesis/ozgunluk.py --zotero D:/Zotero/storage

Ne denetler (her bolum = docs/thesis/latex/bolum/<ad>.tex):
  1. TASLAK   : bolum metni ile docs/thesis/taslak/<ad>-taslak.md arasinda n kelimelik ortak diziler.
                Yuksek oran = taslak henuz yazarin kendi cumlelerine donusturulmemis.
  2. KAYNAK   : Zotero tam metin onbellegi (storage/*/.zotero-ft-cache) ile ortak diziler, kaynak basina.
                Turnitin'in yaptiginin kucuk bir kopyasi; yalniz elimizdeki tam metinlere karsi.
  3. KENDI    : kendi onceki belgelerimiz (docs/thesis/*.md; seminer metinleri dahil) ile ortak diziler.
                Seminer raporu daha once Turnitin'e depolu girdiyse tez onunla eslesir (oz-intihal).
  4. ATIF     : >= 40 kelimelik ve \\cite icermeyen paragraflar (bilgi; literatur bolumunde onemli).
  5. KALINTI  : \\yazilacak{...} sayisi.
Tirnak icindeki dogrudan alintilar (``..'', \u201c..\u201d, \\enquote{..}) eslesmeden haric tutulur
(Gazi benzerlik formundaki "tirnak icindeki ifadeler haric" olcutuyle ayni).

Esikler IC HEDEFTIR (resmi degil): resmi sinir Gazi FBE'de toplam %20 (Turnitin).
Akis ve kurallar: docs/thesis/taslak/README.md.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import re
import sqlite3
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BOLUM = ROOT / "docs" / "thesis" / "latex" / "bolum"
TASLAK = ROOT / "docs" / "thesis" / "taslak"
KENDI = ROOT / "docs" / "thesis"
# literature-table: uretilen kunye tablosu (kaynak basliklariyla esler);
# yz-kullanim-kaydi: beyan paragrafi teze aynen girer
KENDI_HARIC = {"literature-table.md", "yz-kullanim-kaydi.md"}
OUT = ROOT / "docs" / "development" / "measurements" / "thesis-originality"
ZOTERO = Path.home() / "Zotero" / "storage"

ICERIK_BOLUMLERI = ["ch1", "ch2", "ch3", "ch4", "sonuc", "ozet", "abstract"]
N = 8  # ortak dizi uzunlugu (kelime)

# Ic hedefler (resmi degil; gerekce taslak/README.md)
ESIK_TASLAK = 0.20        # bolum kelimelerinin taslakla ortak dizide kalan payi
ESIK_TASLAK_DIZI = 15     # taslakla bu uzunlukta (kelime) tek bir ortak dizi
ESIK_KAYNAK = 0.01        # tek kaynakla ortak pay
ESIK_KENDI = 0.05         # kendi onceki belgelerimizle ortak pay
ATIF_MIN_KELIME = 40

DROP_ENVS = ("equation", "equation*", "align", "align*", "table", "table*", "figure", "figure*",
             "tabular", "eqnarray", "eqnarray*", "verbatim", "lstlisting")
KEEP_ARG = ("chapter", "section", "subsection", "subsubsection", "underline", "textit", "textbf",
            "emph", "textsc", "mbox", "caption", "footnote", "item")


# --------------------------------------------------------------------------- metin temizligi
def _match_brace(s: str, i: int) -> int:
    """s[i] == '{' icin eslesen '}' indeksi (yoksa len(s)-1)."""
    depth = 0
    for j in range(i, len(s)):
        c = s[j]
        if c == "\\":
            continue
        if c == "{" and (j == 0 or s[j - 1] != "\\"):
            depth += 1
        elif c == "}" and (j == 0 or s[j - 1] != "\\"):
            depth -= 1
            if depth == 0:
                return j
    return len(s) - 1


def _replace_cmd(s: str, name: str, keep: bool) -> tuple[str, int]:
    """\\name[opt]{arg} -> arg (keep) ya da ' '. Ic ice parantez guvenli. Sayiyi da dondurur."""
    out, i, count = [], 0, 0
    pat = re.compile(r"\\" + re.escape(name) + r"\*?(\[[^\]]*\])?\s*\{")
    while True:
        m = pat.search(s, i)
        if not m:
            out.append(s[i:])
            break
        out.append(s[i:m.start()])
        b = m.end() - 1
        e = _match_brace(s, b)
        out.append((" " + s[b + 1:e] + " ") if keep else " ")
        i = e + 1
        count += 1
    return "".join(out), count


def strip_comments(tex: str) -> str:
    return "\n".join(re.sub(r"(?<!\\)%.*", "", line) for line in tex.splitlines())


QUOTE_RES = (re.compile(r"``(.+?)''", re.S), re.compile(r"\u201c(.+?)\u201d", re.S),
             re.compile(r'"([^"\n]+?)"'))


def detex(tex: str) -> dict:
    """LaTeX -> duz metin. Alintilar ayri doner; \\yazilacak sayilir."""
    s = strip_comments(tex)
    s, n_yaz = _replace_cmd(s, "yazilacak", keep=False)
    for env in DROP_ENVS:
        s = re.sub(r"\\begin\{" + re.escape(env) + r"\}.*?\\end\{" + re.escape(env) + r"\}", " ", s, flags=re.S)
    s = re.sub(r"\$\$.*?\$\$|\\\[.*?\\\]|\$[^$]*\$", " ", s, flags=re.S)
    quotes = []
    # \enquote{...} -> alinti
    out, i = [], 0
    for m in re.finditer(r"\\enquote\s*\{", s):
        if m.start() < i:
            continue
        e = _match_brace(s, m.end() - 1)
        out.append(s[i:m.start()])
        quotes.append(s[m.end():e])
        out.append(" ")
        i = e + 1
    out.append(s[i:])
    s = "".join(out)
    for qre in QUOTE_RES:
        quotes += qre.findall(s)
        s = qre.sub(" ", s)
    for name in ("cite", "citep", "citet", "ref", "eqref", "label", "input", "include", "vspace",
                 "hspace", "includegraphics", "url", "begin", "end"):
        s, _ = _replace_cmd(s, name, keep=False)
    for name in KEEP_ARG:
        s, _ = _replace_cmd(s, name, keep=True)
    s = re.sub(r"\\[a-zA-Z@]+\*?", " ", s)
    s = re.sub(r"[{}~\\]", " ", s)
    return {"text": s, "quotes": quotes, "yazilacak": n_yaz}


def detex_md(md: str) -> str:
    s = re.sub(r"```.*?```", " ", md, flags=re.S)
    s = re.sub(r"`[^`]*`", " ", s)
    s = re.sub(r"\]\([^)]*\)", "] ", s)
    return s


def tokens(text: str) -> list[str]:
    t = text.replace("I", "ı").replace("İ", "i").lower()
    return re.findall(r"[^\W\d_]+", t)


def shingles(toks: list[str], n: int = N) -> set[int]:
    return {hash(" ".join(toks[i:i + n])) for i in range(len(toks) - n + 1)}


def coverage(toks: list[str], ref: set[int], n: int = N) -> tuple[list[bool], float]:
    cov = [False] * len(toks)
    for i in range(len(toks) - n + 1):
        if hash(" ".join(toks[i:i + n])) in ref:
            for j in range(i, i + n):
                cov[j] = True
    return cov, (sum(cov) / len(toks)) if toks else 0.0


def spans(toks: list[str], cov: list[bool]) -> list[dict]:
    out, i = [], 0
    while i < len(cov):
        if cov[i]:
            j = i
            while j < len(cov) and cov[j]:
                j += 1
            out.append({"kelime": j - i, "metin": " ".join(toks[i:min(j, i + 25)]) + (" …" if j - i > 25 else "")})
            i = j
        else:
            i += 1
    return sorted(out, key=lambda d: -d["kelime"])


def uncited_paragraphs(tex: str) -> list[str]:
    s = strip_comments(tex)
    s, _ = _replace_cmd(s, "yazilacak", keep=False)
    out = []
    for para in re.split(r"\n\s*\n", s):
        if "\\cite" in para:
            continue
        toks = tokens(detex(para)["text"])
        if len(toks) >= ATIF_MIN_KELIME:
            out.append(" ".join(toks[:12]) + " …")
    return out


# --------------------------------------------------------------------------- derlemler
def zotero_titles(storage: Path) -> dict[str, str]:
    db = storage.parent / "zotero.sqlite"
    if not db.exists():
        return {}
    q = """SELECT i.key, v.value FROM items i
           JOIN itemAttachments a ON a.itemID = i.itemID
           JOIN itemData d ON d.itemID = a.parentItemID
           JOIN fields f ON f.fieldID = d.fieldID AND f.fieldName = 'title'
           JOIN itemDataValues v ON v.valueID = d.valueID"""
    try:
        con = sqlite3.connect(f"file:{db.as_posix()}?mode=ro", uri=True, timeout=2)
        rows = dict(con.execute(q).fetchall())
        con.close()
        return rows
    except Exception:
        return {}  # Zotero acikken kilitli olabilir; anahtar adlari kullanilir


def load_sources(storage: Path) -> dict[str, set[int]]:
    if not storage.exists():
        return {}
    titles = zotero_titles(storage)
    out = {}
    for f in sorted(storage.glob("*/.zotero-ft-cache")):
        key = f.parent.name
        try:
            toks = tokens(f.read_text(encoding="utf-8", errors="ignore"))
        except OSError:
            continue
        if len(toks) >= N:
            out[f"{key} {titles.get(key, '')}".strip()] = shingles(toks)
    return out


def load_own(own_dir: Path) -> dict[str, set[int]]:
    out = {}
    for f in sorted(own_dir.glob("*.md")):
        if f.name in KENDI_HARIC or f.name == "CLAUDE.md":
            continue
        toks = tokens(detex_md(f.read_text(encoding="utf-8", errors="ignore")))
        if len(toks) >= N:
            out[f.name] = shingles(toks)
    return out


# --------------------------------------------------------------------------- tarama
def scan_chapter(tex: str, taslak_md: str | None, sources: dict, own: dict, want_spans: bool = False) -> dict:
    d = detex(tex)
    toks = tokens(d["text"])
    res = {"kelime": len(toks), "alinti_kelime": sum(len(tokens(q)) for q in d["quotes"]),
           "yazilacak": d["yazilacak"], "uyarilar": []}
    if not toks:
        res["durum"] = "BOS"
        return res

    if taslak_md is not None:
        cov, frac = coverage(toks, shingles(tokens(detex_md(taslak_md))))
        sp = spans(toks, cov)
        res["taslak"] = {"pay": round(frac, 4), "en_uzun_dizi": sp[0]["kelime"] if sp else 0}
        if want_spans:
            res["taslak"]["diziler"] = sp[:10]
        if frac > ESIK_TASLAK or (sp and sp[0]["kelime"] >= ESIK_TASLAK_DIZI):
            res["uyarilar"].append("TASLAK: donusturme tamamlanmamis (taslakla ortak pay/dizi esigi asildi)")

    def per_corpus(corpus: dict, esik: float, etiket: str) -> list[dict]:
        rows = []
        for name, ref in corpus.items():
            cov, frac = coverage(toks, ref)
            if frac > 0:
                row = {"belge": name, "pay": round(frac, 4)}
                if want_spans:
                    row["diziler"] = spans(toks, cov)[:5]
                rows.append(row)
                if frac > esik:
                    res["uyarilar"].append(f"{etiket}: {name} ile ortak pay {frac:.1%} > {esik:.0%}")
        return sorted(rows, key=lambda r: -r["pay"])[:10]

    res["kaynak"] = per_corpus(sources, ESIK_KAYNAK, "KAYNAK")
    res["kendi"] = per_corpus(own, ESIK_KENDI, "KENDI")
    res["atifsiz_paragraf"] = uncited_paragraphs(tex)
    res["durum"] = "UYARI" if res["uyarilar"] else "TEMIZ"
    return res


def _git_commit() -> str:
    try:
        return subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    except Exception:
        return ""


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("bolumler", nargs="*", default=ICERIK_BOLUMLERI)
    ap.add_argument("--zotero", type=Path, default=ZOTERO)
    ap.add_argument("--spans", action="store_true", help="eslesen dizileri de yaz")
    ap.add_argument("--save", action="store_true", help=f"JSON'u {OUT.relative_to(ROOT)} altina yaz")
    ap.add_argument("--strict", action="store_true", help="uyari varsa cikis kodu 1")
    a = ap.parse_args(argv)

    sources, own = load_sources(a.zotero), load_own(KENDI)
    report = {"tarih": dt.date.today().isoformat(), "commit": _git_commit(),
              "betik_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
              "n": N, "esikler": {"taslak": ESIK_TASLAK, "taslak_dizi": ESIK_TASLAK_DIZI,
                                  "kaynak": ESIK_KAYNAK, "kendi": ESIK_KENDI},
              "derlem": {"zotero_dizin": str(a.zotero), "kaynak_sayisi": len(sources),
                         "kendi_belgeler": sorted(own)},
              "bolumler": {}}
    for b in a.bolumler:
        f = BOLUM / f"{b}.tex"
        if not f.exists():
            print(f"[atla] {f.relative_to(ROOT)} yok", file=sys.stderr)
            continue
        t = TASLAK / f"{b}-taslak.md"
        report["bolumler"][b] = scan_chapter(f.read_text(encoding="utf-8"),
                                             t.read_text(encoding="utf-8") if t.exists() else None,
                                             sources, own, a.spans)

    print(f"Derlem: {len(sources)} Zotero tam metni, {len(own)} kendi belgesi; n = {N} kelime")
    for b, r in report["bolumler"].items():
        tas = r.get("taslak", {})
        top = r.get("kaynak", [{}])[0] if r.get("kaynak") else {}
        print(f"- {b:8s} {r['durum']:6s} kelime {r['kelime']:5d} | yazilacak {r['yazilacak']:2d}"
              f" | taslak {tas.get('pay', 0):.1%} (en uzun {tas.get('en_uzun_dizi', 0)})"
              f" | en yakin kaynak {top.get('pay', 0):.1%} | atifsiz paragraf {len(r.get('atifsiz_paragraf', []))}")
        for w in r["uyarilar"]:
            print(f"    ! {w}")
    if a.save:
        OUT.mkdir(parents=True, exist_ok=True)
        p = OUT / f"ozgunluk_{report['tarih']}.json"
        p.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"Yazildi: {p.relative_to(ROOT)}")
    any_warn = any(r["uyarilar"] for r in report["bolumler"].values())
    return 1 if (a.strict and any_warn) else 0


if __name__ == "__main__":
    sys.exit(main())
