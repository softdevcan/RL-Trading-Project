"""
Stratejiler: vitrin (Faz 12 D1; B3 belgesi §3.1). Her oturum açar. Kaynak yalnız `GET /api/marl/catalog`.

- Nesil başına bir kart: ileri testin başından beri 100.000 TL'nin seyri ve sabit sıralı tablo (bir öğrenen strateji + dört
  kural). Nesiller aynı grafikte ya da tabloda karşılaştırılmaz; sıralama ve "en iyi" yok.
- Yükte tohum, kol ya da eğitim üyesi yok (`marl/forward_catalog.py`); K-F12-10 bu sayfada böyle sağlanır.
- M8'in kat değerlendirmesi cümlesi `snapshot.json` `m8_ozet`'ten (`m8_results.plain_answers`); elle sayı yok.
"""
from __future__ import annotations

import dash_bootstrap_components as dbc
from dash import Input, Output, dcc, html

import dashboard.api_client as api
from dashboard.components import plain
from dashboard.components import portfolio_view as PV
from dashboard.components.fmt import MINUS, d_full, num
from dashboard.components.m8_results import load_m8_summary, plain_answers
from dashboard.components.page_header import create_page_header
from dashboard.components.state_block import create_state_block, error_block
from dashboard.theme import empty_figure

GENERATIONS = ("m8", "m9")
BENCH = "ew"                            # 1/N çizgisi hep çizilir (B3 §3.1)


def _key(s: dict) -> str:
    return s["id"].partition("/")[2]


def describe(s: dict) -> str:
    """Tek cümlelik açıklama: öğrenen strateji için katalogdan, kurallar için sade dil katmanından."""
    return s["description"] or plain.STRATEGIES.get(f"rule/{_key(s)}", ("", ""))[1]


def figure(gen: dict, pick: str | None, theme: str | None = None):
    """Saf: seçili satır mavi, ötekiler gri."""
    rows = gen["strategies"]
    if not rows or not gen["dates"]:
        return empty_figure("Henüz ileri veri seansı yok")
    main = next((s for s in rows if s["id"] == pick), rows[0])
    refs = [(s["label"], s["value"], "ew" if _key(s) == BENCH else "diger") for s in rows if s is not main]
    if gen["reference"]:
        refs.append((gen["reference"]["label"], gen["reference"]["value"], "ref"))
    return PV.value_figure(gen["dates"], gen["capital"], (main["label"], main["value"]), refs, theme)


def table(gen: dict) -> html.Div:
    def line(s):
        x = s["excess_sharpe"]
        sharpe = "—" if x is None else (MINUS if round(x, 2) < 0 else "") + num(x)
        devir = "—" if s["turnover"] is None else "%" + num(s["turnover"] * 100, 1)
        cells = [(PV.ret(s["cum_return"]), PV.tone_class(s["cum_return"])), (sharpe, ""), (PV.ret(s["max_drawdown"]), ""),
                 (devir, "")]
        return html.Tr([
            html.Td([html.Strong(s["label"]), html.Div(describe(s), className="sim-muted small")]),
            *[html.Td(t, className="home-num" + c) for t, c in cells],
            html.Td(dbc.Button("Portföy başlat", href=f"/dash/portfolios/new?strategy={s['id']}", color="secondary",
                               outline=True, size="sm"), className="home-num")])

    def tip(label, uid, term):
        return [label, " ", plain.info(f"st-i-{gen['id']}-{uid}", term=term)]
    head = [("Strateji", None), ("Getiri", "home-num"), (tip("Sharpe", "sharpe", "sharpe"), "home-num"),
            ("En büyük düşüş", "home-num"), (tip("Günlük devir", "devir", "devir"), "home-num"), ("", None)]
    return html.Div(html.Table([html.Thead(html.Tr([html.Th(h, className=c) for h, c in head])),
                                html.Tbody([line(s) for s in gen["strategies"]])], className="home-table"),
                    className="pf-scroll")


def evaluation_note() -> html.Div | None:
    """M8'in 2021-2026 değerlendirmesinin sade cümlesi: hiçbir öğrenen kol kuralları geçmedi (plan §4 D1)."""
    a = next((x for x in plain_answers(load_m8_summary()) if x.get("terim") == "sharpe"), None)
    if a is None:
        return None
    return html.Div([html.Strong(f"{a['soru']} {a['yanit']} "), a["metin"], " ",
                     " · ".join(f"{k}: {v}" for k, v in a["sayi"]), ". ", a["not"]], className="sim-note mt-3")


def generation_card(gen: dict, min_sharpe: int) -> dbc.Card:
    start, n = d_full(gen["forward_start"]), gen["n_sessions"]
    title = f"{gen['label']} · ileri test {start}" + (f" · {n} seans" if n else "")
    if not gen["available"]:
        body = [create_state_block("empty", "Bu neslin stratejileri bu sunucuda kurulu değil.")]
    else:
        if n:
            body = [
                html.P(f"İleri testin başından beri ({start}) 100.000 TL'nin seyri; sizin portföyünüz değildir.",
                       className="sim-muted small mb-2"),
                dbc.RadioItems(id=f"st-pick-{gen['id']}", inline=True, className="sim-range mb-1",
                               value=gen["strategies"][0]["id"],
                               options=[{"label": s["label"], "value": s["id"]} for s in gen["strategies"]]),
                dcc.Graph(id=f"st-chart-{gen['id']}", figure=figure(gen, None), config={"displayModeBar": False})]
        else:
            body = [create_state_block("empty", "Henüz ileri veri seansı yok.",
                                       f"İlk işlem günü {start}; ilk sonuç {PV.RESULT_TIME} görünür. Portföyü şimdiden "
                                       "başlatabilirsiniz; ilk günü bu tarihten önce olmaz.")]
        body += [table(gen), html.P(f"Sıra sabittir, sıralama değildir. Sharpe {min_sharpe} seanstan önce gösterilmez. Getiriler "
                                    "işlem maliyeti düşülmüş hâldedir.", className="sim-muted small mt-2 mb-0")]
        if gen["id"] == "m8":
            body.append(evaluation_note())
    return dbc.Card([dbc.CardHeader(html.Span(title, className="card-title-sm")), dbc.CardBody(body)],
                    id=f"st-{gen['id']}", className="mb-4")


def layout():
    r = api.get_marl_catalog()
    head = ("Stratejiler", "Sanal parayla izleyebileceğiniz portföyler: yapay zekâ ve öğrenme içermeyen basit kurallar, aynı "
                           "hisseler ve aynı işlem maliyetiyle")
    if not r.ok:
        return html.Div([create_page_header(*head), error_block(r, "Stratejiler alınamadı")])
    cat = r.data
    return html.Div([
        create_page_header(*head, actions=PV.freshness_chip(cat["freshness"])),
        *[generation_card(g, cat["min_sharpe_sessions"]) for g in cat["generations"]],
        dbc.Card(dbc.CardBody(PV.how_panel())),
    ])


def register_callbacks(app):
    def wire(gid: str):
        def pick_strategy(pick):
            r = api.get_marl_catalog()
            if not r.ok:
                return empty_figure("Stratejiler alınamadı")
            return figure(next(g for g in r.data["generations"] if g["id"] == gid), pick)
        pick_strategy.__name__ = f"pick_{gid}"
        app.callback(Output(f"st-chart-{gid}", "figure"), Input(f"st-pick-{gid}", "value"),
                     prevent_initial_call=True)(pick_strategy)
    for g in GENERATIONS:
        wire(g)
