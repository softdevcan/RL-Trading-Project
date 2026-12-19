"""
Sanal portföyün ortak parçaları (Faz 12 D1; tasarım phase-12-d1-design.md §2.5, §6): güncellik çipi, portföy tablosu, değer
grafiği ve "Bu benzetim nasıl çalışır" paneli. Başla, Stratejiler, Portföylerim, Portföy başlat ve Portföy sayfaları kullanır.

- Nesle göre gruplanır; nesiller arası fark, sıralama ya da "en iyi" YOK (B3 §3.4). 1/N farkı yalnız portföyün kendi ilk
  gününden koşan 1/N'e göredir.
- Grafikte tek vurgulu çizgi vardır; kıyaslar gridir ve lejanttan gizlenemez (B1 kalıp 4).
- Burada deney sonucu sayısı yazılmaz; sayılar API yanıtından gelir.
"""
from __future__ import annotations

import plotly.graph_objects as go
from dash import html

from dashboard.components import fmt
from dashboard.components.fmt import d_full, d_long, d_short
from dashboard.theme import apply_theme_template, empty_figure, plot_palette

FRESH = {"guncel": ("ok", "bi bi-check-circle", ""), "gecikti": ("warn", "bi bi-exclamation-circle", " · gecikti"),
         "durdu": ("bad", "bi bi-x-circle", " · durdu")}
RESULT_TIME = "o akşam, genellikle 19.00–21.00 arasında"


# ── biçim ────────────────────────────────────────────────────────────────────
def tl(x) -> str:
    return fmt.money(x, 0)


def signed_tl(x) -> str:
    return "0 TL" if round(x) == 0 else fmt.signed_money(x, 0)


def ret(x, d: int = 2) -> str:
    """Oran -> '+%1,20'; yuvarlanınca sıfır olan işaretsiz."""
    if x is None:
        return "—"
    return "%" + fmt.num(0, d) if round(abs(x) * 100, d) == 0 else fmt.signed_pct(x * 100, d)


def points(x) -> str:
    """İki getirinin farkı -> '−0,30 puan'."""
    if x is None:
        return "—"
    v = round(x * 100, 2)
    return ("" if v == 0 else "+" if v > 0 else fmt.MINUS) + fmt.num(v) + " puan"


def tone(x) -> str:
    """Yuvarlanmış işarete göre renk: ekranda sıfır görünen sayı renksiz."""
    v = round((x or 0) * 100, 2)
    return "profit" if v > 0 else "loss" if v < 0 else "neutral"


def tone_class(x) -> str:
    return {"profit": " sim-pos", "loss": " sim-neg"}.get(tone(x), "")


# ── güncellik ────────────────────────────────────────────────────────────────
def freshness_chip(fr: dict | None) -> html.Span:
    """Son başarılı günlük güncelleme; iş ayrıntısı yok. Renk tek başına anlam taşımaz: gecikme yazıyla da söylenir."""
    fr = fr or {}
    kind, icon, late = FRESH.get(fr.get("state"), ("none", "bi bi-question-circle", ""))
    text = f"Günlük güncelleme: {d_full(fr['last_update'])}{late}" if fr.get("last_update") else "Günlük güncelleme: henüz yok"
    return html.Span([html.I(className=icon), text], className=f"pf-chip pf-chip-{kind}",
                     title="Fiyatlar ve portföy değerleri her işlem günü akşam 19.00'dan sonra güncellenir.")


# ── portföy durumu ve tablosu ────────────────────────────────────────────────
def status_text(p: dict) -> str:
    """Saf: tek satırlık durum."""
    s = p["status"]
    if s == "bekliyor":
        return f"Başlamadı · en erken {d_full(p['earliest_session'])}"
    if s == "kapandi":
        return f"Kapandı · {d_full(p['close_date'])}"
    if s == "hesaplanamadi":
        return f"Hesaplanamadı: {p.get('reason') or 'nedeni bilinmiyor'}"
    return {"acik": "Açık", "kapaniyor": "Kapanıyor"}.get(s, s)


def portfolio_table(rows: list) -> html.Div:
    def line(p):
        n = p.get("n_sessions") or 0
        num = [("—", "")] * 4 if not n else [
            (str(n), ""), (tl(p["value"]), ""), (ret(p["total_return"]), tone_class(p["total_return"])),
            (points(p["diff_ew"]), tone_class(p["diff_ew"]))]
        return html.Tr([
            html.Td([html.A(p["label"], href=f"/dash/portfolios/{p['id']}", className="pf-link"),
                     html.Div(status_text(p), className="sim-muted small")]),
            html.Td(tl(p["capital"]), className="home-num"),
            *[html.Td(t, className="home-num" + c) for t, c in num]])
    head = ["Portföy", "Sermaye", "Seans", "Değer", "Getiri", "1/N'e göre"]
    return html.Div(html.Table([
        html.Thead(html.Tr([html.Th(h, className="home-num" if i else None) for i, h in enumerate(head)])),
        html.Tbody([line(p) for p in rows])], className="home-table pf-table"), className="pf-scroll")


def grouped(rows: list, empty: str) -> html.Div:
    """Nesle göre gruplar, sabit sırada (sıralama değil)."""
    if not rows:
        return html.Div([html.Span(empty, className="sim-muted"), " ",
                         html.A("Stratejilere bakın", href="/dash/strategies", className="pf-link")])
    out = []
    for gen in sorted({p["generation"] for p in rows}):
        mine = [p for p in rows if p["generation"] == gen]
        out += [html.Div(f"{mine[0]['generation_label']} stratejileri", className="pf-group"), portfolio_table(mine)]
    return html.Div(out)


# ── grafik ───────────────────────────────────────────────────────────────────
def value_figure(dates: list, capital: float, main: tuple, refs: list, theme: str | None = None):
    """`main` = (ad, değerler): mavi, kalın. `refs` = [(ad, değerler, biçim)]: gri; biçim 'ew' | 'bh' | 'ref' | 'diger'.
    'diger' çizgileri lejantta tek maddedir, adları fareyle görünür."""
    if not dates:
        return empty_figure("Henüz seans yok")
    p = plot_palette(theme)
    styles = {"ew": (p["muted"], 2, "dash"), "bh": (p["muted"], 1.8, "dot"), "ref": (p["line"], 1.6, "dashdot"),
              "diger": (p["line"], 1.3, "solid")}
    x = ["Başlangıç"] + [d_full(d) for d in dates]
    fig, other = apply_theme_template(go.Figure(), theme), False      # önce tema: şablon kenar boşluğunu da yazıyor
    for name, vals, kind in refs:
        color, width, dash = styles[kind]
        fig.add_trace(go.Scatter(x=x, y=[capital, *vals], mode="lines", line={"color": color, "width": width, "dash": dash},
                                 name="Öteki stratejiler" if kind == "diger" else name, showlegend=kind != "diger" or not other,
                                 hovertemplate="%{y:,.0f} TL<extra>" + name + "</extra>"))
        other = other or kind == "diger"
    fig.add_trace(go.Scatter(x=x, y=[capital, *main[1]], name=main[0], mode="lines+markers" if len(dates) <= 10 else "lines",
                             line={"color": p["blue"], "width": 3}, marker={"size": 8},
                             hovertemplate="%{y:,.0f} TL<extra>" + main[0] + "</extra>"))
    ticks = sorted({round(i * (len(x) - 1) / 6) for i in range(7)})
    fig.update_layout(height=340, margin={"l": 70, "r": 16, "t": 10, "b": 30}, hovermode="x unified", separators=",.",
                      xaxis={"type": "category", "tickvals": [x[i] for i in ticks], "tickangle": 0,
                             "ticktext": [x[0] if i == 0 else d_short(dates[i - 1]) for i in ticks]},
                      yaxis={"tickformat": ",.0f", "title": "Değer (TL)"},
                      legend={"orientation": "h", "y": -0.14, "x": 0, "font": {"size": 12},
                              "itemclick": False, "itemdoubleclick": False})
    return fig


# ── metin ────────────────────────────────────────────────────────────────────
def first_session_text(day: str) -> str:
    return (f"İlk işlem günü en erken {d_long(day)}; resmi tatilse sonraki işlem günü. Alım o günün açılış fiyatından "
            f"yapılır, ilk sonuç {RESULT_TIME} görünür.")


HOW = (
    "Sanal paradır: gerçek emir verilmez, yatırım tavsiyesi değildir.",
    "Karar günün kapanış fiyatıyla verilir, alım satım ertesi işlem gününün açılışında yapılır. Hisseler tam sayı lot alınır.",
    "Bir alım ve satımın toplam maliyeti, işlem tutarının binde 2'si (20 baz puan) sayılır.",
    "Her emir açılış fiyatından gerçekleşmiş sayılır. Tabandan açılan hisse o gün satılamaz.",
    "Nakitte kalan para gecelik faiz kazanır.",
    "Fiyatlar temettü ve bölünme için düzeltilmiştir: temettü ayrıca nakit olarak yatmaz, getiriye yansır. Bu yüzden ekrandaki "
    "fiyat zamanla borsadaki fiyattan ayrılabilir.",
    "Birkaç haftalık sonuç büyük ölçüde şanstır; geçmiş getiri güvence değildir.",
    "M8'in öğrenen stratejisi tek bir eğitimdir. Hangi eğitimin gösterileceği kuralı, ileri test başladıktan sonra yazıldı.",
    "M8 ve M9 portföylerinin farkı, önceden planlanmış bir karşılaştırma değildir.",
)


def how_panel(is_open: bool = False) -> html.Details:
    return html.Details([html.Summary("Bu benzetim nasıl çalışır?", className="sim-explain-sum"),
                         html.Ul([html.Li(t) for t in HOW], className="sim-explain-list mt-2")],
                        open=is_open)
