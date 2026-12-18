"""Künye ayrıntıları: cilt, sayı, sayfa (ya da makale numarası) ve tam başlık; Crossref'ten ya da yayıncının sayfasından.

Girdi : data/resolved.json (DOI'ler) ve data/kunye_url.tsv (anahtar<TAB>yayıncı sayfası ya da DOI; kaydında DOI
        olmayan PMLR / NeurIPS / JMLR gibi kaynaklar için; sayfadaki citation_* etiketleri ve BibTeX bloğu okunur)
Çıktı : data/kunye.json — {anahtar: {doi ya da url, title, container, year, volume, number, pages}}
        gen_final.py yalnız BibTeX çıktısında kullanır; literatür tablosu değişmez.

Kullanım:
    python scripts/literature/kunye.py            eksik anahtarları çeker
    python scripts/literature/kunye.py --hepsi    hepsini yeniden çeker

Kural: kaynaktaki başlık resolved.json'daki başlıkla uyuşmayan kayıt YAZILMAZ, ekrana basılır. Yıl farkı yazılır
ama düzeltilmez (çevrim içi / basılı yıl ayrımı); düzeltme meta.py'de elle yapılır. İstekler yalnız DOI ya da
yayıncı adresi taşır; istemci adı geneldir, kişisel iletişim bilgisi gönderilmez.
"""
import html
import importlib.util
import json
import re
import sys
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

DATA = Path(__file__).resolve().parent / "data"
OUT = DATA / "kunye.json"
URLS = DATA / "kunye_url.tsv"
API = "https://api.crossref.org/works/"
AGENT = "bibliography-metadata/1.0"


def words(s: str) -> list[str]:
    s = re.sub(r"<[^>]+>", "", html.unescape(s or ""))
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return re.findall(r"[a-z0-9]+", s)


def same_title(ours: str, theirs: str) -> bool:
    """Aynı başlık mı: biri ötekinin başıysa (alt başlık kesilmiş) ya da sözcüklerin en az %80'i ortaksa."""
    a, b = words(ours), words(theirs)
    if not a or not b:
        return False
    k = min(len(a), len(b))
    if a[:k] == b[:k]:
        return True
    return len(set(a) & set(b)) / len(set(a) | set(b)) >= 0.8


def doi_of(rec: dict) -> str:
    d = re.sub(r"^https?://(dx\.)?doi\.org/", "", (rec.get("doi") or "").strip(), flags=re.I)
    if not d and (rec.get("ident") or "").startswith("doi:"):
        d = rec["ident"][4:]
    d = d.lower()
    return d if d.startswith("10.") and not d.startswith("10.48550") else ""  # arXiv DOI'leri Crossref'te yok


def clean(s: str) -> str:
    s = re.sub(r"<[^>]+>", "", html.unescape(s or ""))
    return re.sub(r"\s+", " ", re.sub(r"\s+-\s+[A-Z]+ '\d\d$", "", s)).strip()  # "... - ICML '05" kuyruğu atılır


def fetch(src: str) -> dict | None:
    """DOI -> Crossref kaydı (dict); adres -> sayfadaki citation_* etiketleri. Kayıt yoksa None."""
    url = src if src.startswith("http") else API + urllib.parse.quote(src, safe="/")
    req = urllib.request.Request(url, headers={"User-Agent": AGENT})
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                body = resp.read().decode("utf-8", "replace")
            return parse_page(src, body) if src.startswith("http") else parse(json.loads(body)["message"])
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            time.sleep(2 * (attempt + 1))
        except (urllib.error.URLError, TimeoutError):
            time.sleep(2 * (attempt + 1))
    raise RuntimeError(f"yanıt yok: {src}")


def parse(msg: dict) -> dict:
    title, sub = (msg.get("title") or [""])[0], (msg.get("subtitle") or [""])
    sub = sub[0] if sub else ""
    if sub and not set(words(sub)) <= set(words(title)):
        title = f"{title.rstrip(' :')}: {sub}"
    pages = (msg.get("page") or msg.get("article-number") or "").strip()
    # Yıl cildin yılıdır: önce sayının tarihi, sonra basılı, en son çevrim içi tarih
    sayi = msg.get("journal-issue") or {}
    date = next((d for d in (sayi.get("published-print"), sayi.get("published-online"), msg.get("published-print"),
                             msg.get("published"), msg.get("issued")) if d and (d.get("date-parts") or [[None]])[0][0]), {})
    container = clean((msg.get("container-title") or [""])[0])
    volume = (msg.get("volume") or "").strip()
    if not volume and (m := re.fullmatch(r"(Advances in Neural Information Processing Systems) (\d+)", container)):
        container, volume = m.groups()
    rec = {
        "doi": msg["DOI"].lower(),
        "title": clean(title),
        "container": container,
        "year": (date.get("date-parts") or [[None]])[0][0],
        "volume": volume,
        "number": (msg.get("issue") or "").strip(),
        "pages": re.sub(r"\s*[-–—]+\s*", "--", pages),
    }
    return {k: v for k, v in rec.items() if v}


def parse_page(url: str, body: str) -> dict:
    tags: dict[str, str] = {}
    for tag in re.findall(r"<meta\b[^>]*>", body, re.I):
        at = {k.lower(): a or b for k, a, b in re.findall(r"([\w-]+)\s*=\s*(?:\"([^\"]*)\"|'([^']*)')", tag)}
        if at.get("name", "").startswith("citation_"):
            tags.setdefault(at["name"][9:], html.unescape(at.get("content", "")).strip())
    bib = re.search(r"@InProceedings\{.*?\n\}", body, re.S)  # PMLR: tam kitap adı ve cilt yalnız burada
    for k in ("booktitle", "volume"):
        if bib and not tags.get(k) and (m := re.search(rf"^\s*{k}\s*=\s*\{{(.*?)\}},?\s*$", bib.group(), re.M)):
            tags[k] = m.group(1)
    first, last = tags.get("firstpage", ""), tags.get("lastpage", "")
    rec = {
        "url": url,
        "title": clean(tags.get("title", "")),
        "container": clean(tags.get("journal_title") or tags.get("booktitle") or tags.get("inbook_title") or tags.get("conference_title") or ""),
        "year": int(m.group()) if (m := re.search(r"\d{4}", tags.get("publication_date", ""))) else None,
        "volume": tags.get("volume", ""),
        "number": tags.get("issue", ""),
        "pages": f"{first}--{last}" if first and last and first != last else first,
    }
    return {k: v for k, v in rec.items() if v}


def main() -> None:
    resolved = json.loads((DATA / "resolved.json").read_text(encoding="utf-8"))
    old = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() and "--hepsi" not in sys.argv else {}
    spec = importlib.util.spec_from_file_location("meta", Path(__file__).with_name("meta.py"))
    meta = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(meta)
    title = {k: meta.MANUAL.get(k, {}).get("title") or r.get("title") or "" for k, r in resolved.items()}  # gen_final.py ile aynı öncelik

    src = {k: d for k, r in resolved.items() if (d := doi_of(r))}
    if URLS.exists():  # elle eklenen kaynak, kayıttaki DOI'den önce gelir
        src |= dict(line.split("\t") for line in URLS.read_text(encoding="utf-8").splitlines() if line.strip())
    todo = {k: s for k, s in src.items() if s not in (old.get(k, {}).get("doi"), old.get(k, {}).get("url"))}
    print(f"{len(resolved)} kayıt; kaynağı bilinen {len(src)}; çekilecek {len(todo)}")
    with ThreadPoolExecutor(4) as pool:
        got = dict(zip(todo, pool.map(fetch, todo.values())))

    new, warn = dict(old), []
    for key, rec in got.items():
        if rec is None:
            warn.append(f"{key}: kayıt yok ({todo[key]})")
            continue
        if not same_title(title[key], rec.get("title", "")):
            warn.append(f"{key}: BAŞLIK UYUŞMUYOR, yazılmadı\n    bizde   : {title[key]}\n    kaynakta: {rec.get('title')}")
            continue
        if rec.get("year") and resolved[key].get("year") and rec["year"] != resolved[key]["year"]:
            warn.append(f"{key}: yıl farklı (bizde {resolved[key]['year']}, kaynakta {rec['year']})")
        new[key] = rec
    OUT.write_text(json.dumps(dict(sorted(new.items())), ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(f"yazıldı: {OUT.name}, {len(new)} kayıt")
    print("\n".join(warn) if warn else "uyarı yok")


if __name__ == "__main__":
    main()
