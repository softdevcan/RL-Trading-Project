"""M8 nihai testinin özeti (2021–2026, 20 bps, ön kayıtlı): Deneyler sayfası ve Stratejiler'deki değerlendirme cümlesi.

Bir SIRALAMA DEĞİL: M8 en iyi kolu seçmez (M8 §6.5). "MARL tek ajandan iyi mi" sorusunu yanıtlar, "basit kurallardan iyi mi"
sorusunu yanıtlamaz (§7.3(b)). Sayılar `dashboard/content/snapshot.json` `m8_ozet` alanından (scripts/build_guide.py üretir;
kaynak JSON + alan yolu). Pano ölçüm dosyası açmaz, elle sayı yazılmaz.
"""
from __future__ import annotations

import json
import logging
import os

import dash_bootstrap_components as dbc
import plotly.graph_objects as go
from dash import dcc, html

from dashboard.components import plain
from dashboard.components.fmt import MINUS, num
from dashboard.components.state_block import create_state_block
from dashboard.theme import apply_theme_template, plot_palette, plot_rgba

_log = logging.getLogger(__name__)

CONTENT_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "content")

RULE_LABELS = {"minvar": "Min-varyans (aylık)", "hrp": "HRP (aylık)", "bh": "Al-tut", "ew": "1/N eşit ağırlık"}
ARM_SHORT = {"M-none": "MARL iletişimsiz (MAPPO)", "null": "Boş kol (negatif kontrol)", "M-self": "MARL kendine dikkat",
             "M-gat": "MARL graf dikkati", "S-agr": "SARL ağırlık", "S-esm": "SARL eşmimari"}
LEARNED_NOTE = ("Boş kol bir negatif kontroldür (aynı yapılandırmanın ikinci tohum grubu), aday model değildir.")


def load_m8_summary() -> dict | None:
    """snapshot.json -> m8_ozet (yoksa None; sayfa yine kurulur)."""
    try:
        with open(os.path.join(CONTENT_DIR, "snapshot.json"), encoding="utf-8") as fh:
            return json.load(fh).get("m8_ozet")
    except (OSError, ValueError) as exc:
        _log.warning("snapshot.json okunamadi: %s", exc)
        return None


def featured(m8: dict) -> dict:
    """Öğrenen kollar arasında (boş kol hariç: negatif kontrol) ortalaması en yüksek kol ve en yüksek kural portföyü."""
    cands = [a for a in m8["kollar"] if a["kol"] != "null"]
    arm = max(cands, key=lambda a: a["ort"])
    rule = max(m8["kurallar"], key=lambda r: r["ort"])
    return {"arm": arm, "rule": rule, "rules_above": sum(r["ort"] > arm["ort"] for r in m8["kurallar"]),
            "n_rules": len(m8["kurallar"])}


def sr(x: float) -> str:
    """Sharpe: Türkçe ondalık virgül, gerçek eksi."""
    return (MINUS if x < 0 else "") + num(x)


def _label_is(m8: dict, h: str, prefix: str) -> bool:
    return str((m8.get("etiketler") or {}).get(h, "")).startswith(prefix)


def plain_answers(m8: dict | None) -> list:
    """Saf: iki soru için {soru, yanit, metin, sayi, not}. Sayılar ve etiketler snapshot.json m8_ozet'ten (elle sayı yok);
    cümleler M8 tasarımı §7.3 yazım kuralına bağlı (H1/H2 'daha iyi portföy seçiyor' diye yazılmaz)."""
    out = []
    if m8:
        f = featured(m8)
        years = f"{m8['katlar'][0]}–{m8['katlar'][-1]}"
        weak = min(m8["kurallar"], key=lambda r: r["ort"])
        allb = f["rules_above"] == f["n_rules"]
        out.append({
            "soru": "Yapay zekâ, basit kurallardan daha iyi yatırım yaptı mı?", "terim": "sharpe",
            "yanit": "Hayır." if allb else ("Kısmen." if f["rules_above"] else "Evet."),
            "metin": (f"{years} arasındaki {len(m8['katlar'])} yıllık sınavda hiçbir yapay zekâ modeli, riske göre "
                      "getiride basit kuralların hiçbirine yetişemedi." if allb else
                      f"{f['n_rules']} basit kuralın {f['rules_above']}'ü en iyi yapay zekâ modelinin üstünde."),
            "sayi": [("En iyi yapay zekâ modeli", sr(f["arm"]["ort"])),
                     (f"En zayıf basit kural ({RULE_LABELS.get(weak['kural'], weak['kural'])})", sr(weak["ort"]))],
            "not": "Riske göre getiri (Sharpe, yüksek = iyi), 6 yıl ortalaması, işlem maliyeti dahil. Maliyetsiz "
                   "durumda en iyi model en basit kurala ancak yetişiyor. Betimsel karşılaştırma: bu soru için önceden "
                   "planlanmış bir istatistik testi yok (M8 §7.3b).",
        })
        arms = {a["kol"]: a["ort"] for a in m8["kollar"]}
        if _label_is(m8, "H1", "FARK_VAR") and _label_is(m8, "H2", "FARK_VAR"):
            yearly = (" Fark her yıl aynı yönde değil." if "yila_bagli" in str(m8["etiketler"].get("H1", "")) else "")
            comm = (" Ajanların birbirine bilgi göndermesi ölçülebilir bir fark yaratmadı."
                    if _label_is(m8, "H3", "FARK_GOZLENMEDI") else "")
            out.append({
                "soru": "Her hisseye ayrı ajan, tek ajandan iyi mi?", "terim": "sarl",
                "yanit": "Evet, 6 yılın ortalamasında.",
                "metin": ("Her hisseye ayrı ajan atayan model, bütün portföyü tek ajanla yöneten iki modelden daha "
                          "yüksek riske göre getiri verdi. Farkın önemli bir kısmı, daha az alım-satım yapıp daha az "
                          "işlem maliyeti ödemesinden geliyor." + yearly + comm),
                "sayi": [(plain.name(k), sr(arms[k])) for k in ("M-none", "S-agr", "S-esm") if k in arms],
                "not": "Ön kayıtlı eşli test, 6 yıl × 12 tohum (M8 H1–H3). Ayrıntı M8 kartlarında.",
            })
    return out


def plain_cards(m8: dict | None) -> dbc.Row:
    """Alan dışından bir okur için: soru, yanıt, tek cümle, sayılar."""
    def card(n, a):
        return dbc.Col(dbc.Card(dbc.CardBody([
            html.Div([a["soru"], " ", plain.info(f"exp-i-q{n}", term=a["terim"], cls="home")], className="home-q"),
            html.Div(a["yanit"], className="home-a"), html.P(a["metin"], className="home-q-text"),
            html.Div([html.Div([html.Span(k, className="home-q-key"), html.Strong(v, className="home-num")],
                               className="home-q-row") for k, v in a["sayi"]], className="home-q-nums"),
            html.Div(a["not"], className="home-q-note"),
        ]), className="h-100 home-q-card"), lg=6, md=12, className="mb-3")
    return dbc.Row([card(n, a) for n, a in enumerate(plain_answers(m8))], id="exp-plain")


def m8_figure(m8: dict, theme: str | None = None):
    """Yatay çubuk: öğrenen kollar ve kural portföyleri, 6 yıl ortalaması fazla Sharpe (20 bps). Öne çıkan kol vurgulu."""
    p = plot_palette(theme)
    top = featured(m8)["arm"]["kol"]
    rows = [(RULE_LABELS.get(r["kural"], r["kural"]), r["ort"], None, "rule") for r in m8["kurallar"]]
    rows += [(ARM_SHORT.get(a["kol"], a["kol"]), a["ort"], a["std"], "top" if a["kol"] == top else
              ("null" if a["kol"] == "null" else "arm")) for a in m8["kollar"]]
    rows.sort(key=lambda r: r[1])
    color = {"rule": p["gold"], "top": p["blue"], "arm": plot_rgba("blue", 0.38, theme), "null": plot_rgba("muted", 0.45, theme)}
    hover = [(f"{n}<br>ort. {sr(v)} · ± std {sr(s)} (72 hücre: 12 tohum × 6 yıl)" if s is not None
              else f"{n}<br>ort. {sr(v)} (6 yıl; kural tek seri)") for n, v, s, _ in rows]
    fig = go.Figure(go.Bar(
        y=[r[0] for r in rows], x=[r[1] for r in rows], orientation="h",
        marker={"color": [color[r[3]] for r in rows]}, text=[sr(r[1]) for r in rows], textposition="outside",
        hovertext=hover, hoverinfo="text", cliponaxis=False))
    fig.add_vline(x=0, line={"color": p["line"], "width": 1})
    lo, hi = min(0.0, min(r[1] for r in rows)), max(r[1] for r in rows)
    pad = 0.12 * (hi - lo)                       # dış etiketler (eksi çubukta solda) eksen yazısına binmesin
    fig.update_layout(height=330, margin={"l": 10, "r": 40, "t": 8, "b": 36}, showlegend=False, separators=",.",
                      xaxis={"title": "Fazla Sharpe, 6 yıl ortalaması (20 bps)", "zeroline": False,
                             "range": [lo - (pad if lo < 0 else 0), hi + pad]},
                      yaxis={"automargin": True}, bargap=0.28)
    apply_theme_template(fig, theme)
    return fig


def featured_block(m8: dict | None):
    if not m8:
        return create_state_block("empty", "M8 özeti bulunamadı (snapshot.json). `python scripts/build_guide.py` koşulmalı.")
    f = featured(m8)
    arm, rule = f["arm"], f["rule"]
    hero = html.Div([
        html.Div([
            html.Div("Öğrenen modeller arasında en yüksek ortalama", className="home-kicker"),
            html.Div(ARM_SHORT.get(arm["kol"], arm["kol"]), className="home-hero-name"),
            html.Div([html.Span(sr(arm["ort"]), className="home-hero-value"),
                      html.Span(f"fazla Sharpe · ± std {sr(arm['std'])} · {m8['hucre_kol_basi']} hücre "
                                f"(12 tohum × {len(m8['katlar'])} yıl) · {m8['maliyet_bps']} bps", className="home-muted")],
                     className="home-hero-line"),
        ], className="home-hero-main"),
        html.Div([
            html.Div("Aynı maliyetle en yüksek kural portföyü", className="home-kicker"),
            html.Div(RULE_LABELS.get(rule["kural"], rule["kural"]), className="home-hero-name"),
            html.Div([html.Span(sr(rule["ort"]), className="home-hero-value home-hero-rule"),
                      html.Span("6 yıl ortalaması, öğrenme yok", className="home-muted")], className="home-hero-line"),
        ], className="home-hero-side"),
    ], className="home-hero")
    note = html.Ul([
        html.Li(f"{f['n_rules']} kural portföyünün {f['rules_above']}'ü öğrenen kolların hepsinin üstünde. M8 \"çok ajanlı "
                "öğrenme tek ajandan iyi mi\" sorusunu yanıtlar; \"basit kurallardan iyi mi\" sorusunu yanıtlamaz."),
        html.Li("Bu bir sıralama değildir: M8 en iyi kolu seçmez. Kol karşılaştırmaları ön kayıtlı eşli testlerle yapıldı; "
                "etiketleri aşağıdaki M8 kartlarında."),
        html.Li(["Tohumlar arası yayılım büyük (± std); tek bir tohum ya da yıl sonuç değildir. ", LEARNED_NOTE]),
    ], className="home-notes")
    return html.Div([
        hero,
        dcc.Graph(id="exp-m8-chart", figure=m8_figure(m8), config={"displayModeBar": False}),
        note,
        html.P(f"Deneme kaydı: {m8['kayitli_deneme']} sonuç (kol × seçim kuralı × yıl × tohum). Çoklu deneme düzeltmesi "
               f"(DSR) {m8['dsr_deneme']} yapılandırmayla hesaplandı; bu sayı alt sınırdır.", className="home-muted mb-1"),
        html.Div(f"Kaynak: {m8['kaynak'].rsplit('/', 1)[-1]} · {m8['on_kayit']}", className="home-src"),
    ])
