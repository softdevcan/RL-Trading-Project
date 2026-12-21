"""
Sade dil katmanı (Faz 11 §3.18): Deneyler ve ileri test sayfasının ÜSTÜ alan dışından birinin (hoca, yatırımcı,
meraklı) okuyabileceği dilde; ayrıntı aşağı doğru artar.

- Strateji adları ve tek cümlelik açıklamalar TEK YER burası (ileri test, Deneyler ve Stratejiler ithal eder). Teknik kod
  (M-none, S-esm, ...) adın sonunda parantezde kalır ki akademik okur M8 belgeleriyle eşleştirebilsin.
- Terim tanımları ELLE YAZILMAZ: `dashboard/content/glossary.yaml` `sade` alanından okunur (K28 tek kaynak) ve
  Rehber'deki terim çapasına (`/dash/guide#terim-<id>`) bağlanır.
- Burada deney sonucu sayısı YOK; sayılar çağıranın verdiği kaynaktan (snapshot.json m8_ozet, /forward/view).
"""

from __future__ import annotations

import logging
import os

import dash_bootstrap_components as dbc
import yaml
from dash import html

_log = logging.getLogger(__name__)
CONTENT_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "content")

# anahtar -> (sade ad, tek cümle, grup). Grup: ai_multi | ai_single | control | rule
STRATEGIES = {
    "M-none": ("Çok ajanlı · iletişimsiz (M-none)",
               "Her hisseye ayrı bir ajan karar verir. Ajanlar aynı öğrenilmiş modeli paylaşır ama birbirine bilgi "
               "göndermez.", "ai_multi"),
    "M-gat": ("Çok ajanlı · komşulara bakan (M-gat)",
              "Her ajan, aynı sektördeki ve fiyatı birlikte hareket eden hisselerin ajanlarından bilgi alır.",
              "ai_multi"),
    "M-self": ("Çok ajanlı · iletişim kontrolü (M-self)",
               "M-gat ile aynı büyüklükte ama her ajan yalnız kendine bakar; iletişimin bir şey katıp katmadığını "
               "ayırmak için.", "ai_multi"),
    "S-esm": ("Tek ajanlı · eş yapı (S-esm)",
              "Bütün portföy kararını tek bir ajan verir; ağ yapısı çok ajanlı modelinkiyle aynı.", "ai_single"),
    "S-agr": ("Tek ajanlı · tek büyük ağ (S-agr)",
              "Bütün portföy kararını tek bir ajan verir; 30 hissenin hepsini tek büyük ağla birlikte görür.",
              "ai_single"),
    "null": ("Kontrol grubu (boş kol)",
             "Çok ajanlı iletişimsiz modelin ayrı tohumlarla eğitilmiş ikinci kopyası. Aday değildir: iki kopya "
             "arasındaki fark, sonuçların şansa ne kadar bağlı olduğunu gösterir.", "control"),
    "rule/ew": ("Eşit ağırlık (1/N)", "Parayı 30 hisseye eşit böler ve her gün yeniden eşitler.", "rule"),
    "rule/bh": ("Al ve tut", "İlk gün parayı eşit böler, sonra hiç işlem yapmaz.", "rule"),
    "rule/minvar": ("En düşük oynaklık (min-varyans)",
                    "Son bir yılın verisine göre en az dalgalanan hisse karışımını seçer; ayda bir günceller.", "rule"),
    "rule/hrp": ("Risk dengeli (HRP)",
                 "Benzer hisseleri gruplar, riski gruplar arasında dengeli dağıtır; ayda bir günceller.", "rule"),
}
ORDER = list(STRATEGIES)          # sabit sıra: yapay zekâ, kontrol, kurallar (SIRALAMA DEĞİL)
GROUPS = {"ai_multi": "Yapay zekâ · çok ajanlı", "ai_single": "Yapay zekâ · tek ajanlı", "control": "Kontrol grubu",
          "rule": "Basit kurallar (öğrenme yok)"}
AI_KEYS = [k for k, v in STRATEGIES.items() if v[2] in ("ai_multi", "ai_single")]
RULE_KEYS = [k for k, v in STRATEGIES.items() if v[2] == "rule"]
SEED_NOTE = ("Her yapay zekâ modeli 12 kez, 12 farklı rastgele başlangıçla (tohum) eğitildi; aksi yazmadıkça "
             "12'sinin ortalaması gösterilir.")

# Faz 12 D2: ikinci simülasyon (M9; ön kayıt phase-12-m9-prereg.md §2). Anahtar = görünüm grubu (strateji öneki);
# parantezde ön kayıttaki kol adı. Kurallar STRATEGIES'ten. M8-son-nokta grupları M8'in ileri okumasından önce
# gösterilmez (API vermez); burada da yok.
M9_STRATEGIES = {
    "ensemble/m9": ("M9 topluluk (M9-topluluk)",
                    "Aynı modelin 4 ayrı eğitiminin her gün verdiği hedef ağırlıkların ortalaması. Önerilen portföy "
                    "1. gruptur (eğitim 201–204).", "ai_multi"),
    "policy/m9": ("M9 tek eğitim (M9-üye)",
                  "Topluluğun üyeleri tek tek: aynı model, 12 farklı rastgele başlangıç (tohum).", "ai_multi"),
    "smooth/m9": ("M9 tek eğitim · yumuşatılmış (AD5)",
                  "Tek eğitimin hedefine her gün yalnız dörtte bir yaklaşır; alım satımı azaltmanın başka bir yolu.",
                  "ai_multi"),
    "static/m9": ("Sabit portföy",
                  "Topluluğun eğitim dönemindeki ortalama ağırlıklarını hiç değiştirmeden tutar. Günlük kararların "
                  "bir şey katıp katmadığını ayırmak için.", "control"),
    "ensemble/untrained": ("Eğitimsiz topluluk",
                           "Eğitime hiç başlamamış başlangıç politikalarının topluluğu. Ortalama almanın tek başına "
                           "ne kazandırdığını ayırmak için.", "control"),
    "policy/untrained": ("Eğitimsiz tek politika", "Eğitime hiç başlamamış başlangıç politikası.", "control"),
    "ensemble/m9null": ("Kontrol topluluğu (M9-boş)",
                        "M9 ile aynı ayarlarla, yalnız farklı tohumlarla eğitilmiş ikinci kopyaların topluluğu. Aday "
                        "değildir: iki kopya arasındaki fark, sonuçların şansa ne kadar bağlı olduğunu gösterir.",
                        "control"),
    "policy/m9null": ("Kontrol tek eğitim (M9-boş)", "Kontrol kolunun eğitimleri tek tek.", "control"),
}
M9_ORDER = list(M9_STRATEGIES) + RULE_KEYS     # sabit sıra (SIRALAMA DEĞİL)
M9_GROUPS = {"ai_multi": "Yapay zekâ · M9", "control": "Kontrol grubu", "rule": "Basit kurallar (öğrenme yok)"}
# Sayfanın üstündeki sade anlatım; sonuç SAYISI yok (eleme turu nitel, plan §9.2.6; sabit portföy kıyası betimsel)
M9_EXPLAIN = [
    "M9, birinci simülasyondaki çok ajanlı iletişimsiz modelin 9 Kasım 2026'ya kadarki verilerle yeniden eğitilmiş "
    "hâlidir. Aynı ayarlarla, farklı rastgele başlangıçlarla 12 kez eğitildi.",
    "Önerilen portföy, 4 eğitimin her gün verdiği hedef ağırlıkların ortalamasıdır (topluluk). Ortalama, tek tek "
    "eğitimlerin gün gün oynayan kararlarını yumuşatır: daha az alım satım, daha az işlem maliyeti.",
    "Eleme turunda (2019 ve 2020 verisi) topluluk tek eğitimlerden daha az işlem yaptı ve maliyet sonrası daha iyi "
    "sonuç verdi. Aynı topluluğun ortalama ağırlıklarını hiç değiştirmeden tutan sabit portföy ise betimsel olarak "
    "daha iyiydi. İleri test topluluğun tek eğitimlere göre farkını daha önce görülmemiş veride sınar.",
    "Yanında karşılaştırma için tek tek eğitimler, kontrol grupları ve basit kurallar durur. Hepsi aynı günlerde, aynı "
    "işlem maliyetiyle işlem yapar.",
]


# ⓘ okuma notları: nasıl okunur, sonuç sayısı YOK (sayılar ekranda kaynağından gelir)
NOTES = {
    "summary": ("Her nokta bir strateji. Yapay zekâda nokta 12 eğitimin ortalaması, yatay çizgi aralarındaki yayılım "
                "(± std); kurallar tek seridir. Bir noktaya tıklayınca o strateji aşağıda incelenir; alttaki düğmeyle "
                "günleri tek tek oynatabilirsiniz."),
    "drawdown": "Portföyün o güne kadarki en yüksek değerinden yaşadığı en derin düşüş: yatırımcının gördüğü en kötü an.",
    "total": "Başlangıçtan bu yana kâr ya da zarar; alım-satım maliyeti düşülmüş olarak.",
    "arm_mean": ("Seçili kolun 12 ayrı eğitiminin ortalaması. İncelenen portföy bunlardan yalnız biridir; tek bir "
                 "eğitime bakarak kollar karşılaştırılmaz."),
    "seeds": ("Her nokta incelenen kolun bir eğitimi (tohum); halkalı olan şu an incelenen. Bir noktaya tıklayınca o "
              "eğitime geçilir."),
    "diff": ("Aynı günlerde stratejinin değeri eksi 1/N'in değeri. Bantların üst üste binmesine bakmaktan daha doğru bir "
             "kıyas, çünkü bütün stratejiler aynı piyasa günlerini yaşıyor."),
    "col_n": "Kaç seri: yapay zekâda 12 eğitim, kurallarda 1.",
    "col_plot": "Bu strateji yukarıdaki grafikte kesikli çizgi olarak çiziliyor mu.",
    "col_ret": "Pencere başından bugüne toplam getiri; yapay zekâda 12 eğitimin ortalaması ± std.",
    "col_cash": "Portföyün ortalama ne kadarının nakitte durduğu.",
    "run": "Sunucu her işlem günü akşam (19:00 TRT sonrası) günün kapanış fiyatlarıyla defteri günceller.",
    "margin": ("Borsa'nın günlük fiyat sınırı her ay birincil kaynaktan yeniden denetlenir; bu tarihten sonrası için "
               "defter yeni bir denetim olmadan yazılmaz."),
    "m9_product": ("Burada portföy gerçek lot sayılarıyla (tam sayı) tutulur. İleri testin okuduğu araştırma defteri "
                   "ise kesirli ağırlıkla tutulur; ikisi biraz farklıdır, fark portföy tablosunun başlığında yazar."),
    "m9_col_n": "Kaç seri: topluluk ve sabit portföyde 3 grup, tek eğitimlerde 12 tohum, kurallarda 1.",
    "m9_col_ret": "Pencere başından bugüne toplam getiri; gruplarda üyelerin ortalaması ± std.",
    "m9_sharpe_hidden": ("Tek eğitim satırlarında Sharpe, M8'in ileri okumasından (~Mayıs 2027) önce gösterilmez: "
                         "topluluğun ve üyelerinin Sharpe'ı yan yana, M9'un birincil testini erken okuturdu (ön kayıt)."),
}


def note_text(key: str = "", term: str = "", extra: str = "") -> str:
    """Düz metin not (DataTable başlık ipucu gibi bileşen alamayan yerler için)."""
    t = NOTES.get(key) or str((glossary().get(term) or {}).get("sade", "")).strip()
    return (t + (" " + extra if extra else "")).strip()


def name(key: str) -> str:
    return STRATEGIES.get(key, (key,))[0]


def group(key: str) -> str:
    return STRATEGIES.get(key, ("", "", "rule"))[2]


def m9_name(key: str) -> str:
    """İkinci simülasyon (M9) strateji grubu ya da kural adı."""
    return M9_STRATEGIES.get(key, STRATEGIES.get(key, (key,)))[0]


def m9_strategy_list(cls: str = "sim") -> html.Div:
    """M9 sayfasının stratejileri: sade açıklama, gruplu ve sabit sırada (kurallar STRATEGIES'ten)."""
    allv = {**M9_STRATEGIES, **{k: STRATEGIES[k] for k in RULE_KEYS}}
    out = []
    for gkey, glabel in M9_GROUPS.items():
        rows = [html.Li([html.Strong(v[0]), html.Span(" — " + v[1])]) for k, v in allv.items() if v[2] == gkey]
        out += [html.Div(glabel, className=f"{cls}-explain-group"), html.Ul(rows, className=f"{cls}-explain-list")]
    return html.Div(out)


_GLOSSARY: dict | None = None


def glossary() -> dict:
    """{id: {'terim', 'sade'}} — glossary.yaml'dan, bir kez okunur. Dosya yoksa boş (sayfa yine kurulur)."""
    global _GLOSSARY
    if _GLOSSARY is None:
        try:
            with open(os.path.join(CONTENT_DIR, "glossary.yaml"), encoding="utf-8") as fh:
                _GLOSSARY = {t["id"]: t for t in yaml.safe_load(fh)}
        except (OSError, ValueError, TypeError, KeyError) as exc:
            _log.warning("glossary.yaml okunamadi: %s", exc)
            _GLOSSARY = {}
    return _GLOSSARY


def term_href(term_id: str) -> str:
    return f"/dash/guide#terim-{term_id}"


def info(uid: str, term: str | None = None, text: str | None = None, title: str | None = None,
         cls: str = "sim") -> html.Span:
    """ⓘ işareti: üstüne gelince (ya da klavyeyle odaklanınca) kısa açıklama açılır.
    `term` verilirse başlık ve metin sözlükten (`sade`); `text` sözlükte olmayan, sonuç sayısı İÇERMEYEN okuma notu."""
    g = glossary().get(term) if term else None
    body = text or (str(g.get("sade", "")).strip() if g else "")
    if not body:
        return html.Span()
    head = title or (g["terim"] if g else None)
    pop = ([dbc.PopoverHeader(head)] if head else []) + [dbc.PopoverBody(body)]
    return html.Span([html.I(className="bi bi-info-circle"),
                      dbc.Popover(pop, target=uid, trigger="hover focus", placement="top")],
                     id=uid, tabIndex=0, className=f"{cls}-info", role="button", **{"aria-label": head or "Açıklama"})


def how_to_read(term_ids: list, cls: str = "home") -> html.Div:
    """'Nasıl okunur' şeridi: her terim için sözlükteki sade tanım + Rehber bağlantısı."""
    g = glossary()
    items = []
    for tid in term_ids:
        t = g.get(tid)
        if not t:
            continue
        items.append(html.Div([
            html.A(t["terim"], href=term_href(tid), className=f"{cls}-term-name"),
            html.Div(str(t.get("sade", "")).strip(), className=f"{cls}-term-text"),
        ], className=f"{cls}-term"))
    return html.Div(items, className=f"{cls}-terms")


def strategy_list(cls: str = "sim") -> html.Div:
    """Stratejilerin sade açıklaması, gruplu ve sabit sırada."""
    out = []
    for gkey, glabel in GROUPS.items():
        rows = [html.Li([html.Strong(v[0]), html.Span(" — " + v[1])]) for k, v in STRATEGIES.items() if v[2] == gkey]
        out += [html.Div(glabel, className=f"{cls}-explain-group"), html.Ul(rows, className=f"{cls}-explain-list")]
    out.append(html.P(SEED_NOTE, className=f"{cls}-muted small mb-0"))
    return html.Div(out)
