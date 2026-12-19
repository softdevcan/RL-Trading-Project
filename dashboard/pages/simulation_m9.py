"""
İkinci sanal para simülasyonu: M9 (Faz 12 D2; ön kayıt docs/development/phase-12-m9-prereg.md, plan §4 D2).

M9, birinci simülasyonun ana kolunun (MARL iletişimsiz) 2026-11-09'a kadarki veriyle yeniden eğitilmiş 12 kopyasıdır.
Ürün portföyü 4 kopyanın günlük hedef ağırlıklarının ortalamasıdır (1. grup topluluğu, K-F4-2). İleri test
2027-01-04'ten 252 işlem günü; okuma pencere dolunca bir kez. Bu sayfa ARA GÖRÜNÜMDÜR (ön kayıt §9): okuma sayılmaz,
hiçbir karar ona göre değişmez.

Kurallar (ön kayıt §4, plan §4 D2):
- M8-son-nokta stratejileri (m8final) M8'in ileri okumasından önce gösterilmez; API zaten vermez.
- M8 ile M9 aynı grafikte karşılaştırılmaz (nesil karşılaştırması yok). M8 sayfasına yalnız bağlantı var.
- Kural portföyleri her zaman yanında; tablo sabit sırada, sıralama yok.

API: GET /api/marl/forward/status (`generations.m9`) | /api/marl/forward/m9/view | /api/marl/forward/m9/product
Çizim fonksiyonları M8 sayfasınınkilerdir (saf; defter sözlüğü -> bileşen). Kimlikler `sim9-` önekli.
"""

from __future__ import annotations

import dash_bootstrap_components as dbc
from dash import Input, Output, State, ctx, dcc, html, no_update

import dashboard.api_client as api
from dashboard.components import plain, srv_store
from dashboard.components.page_header import create_page_header
from dashboard.components.state_block import error_alert
from dashboard.pages.simulation import (RANGES, RUN_STATUS, book_from, compare_table, d_full, day_panel, forward_status,
                                        holdings_block, job_alerts, kpi_cards, main_figure, no_book_text, pct, sel_index,
                                        select_view, spct, weights_figure)
from dashboard.theme import empty_figure

PRODUCT_SID = "ensemble/m9/g201"                 # ön kayıt K-F4-2 (API durumu da verir)
DEFAULT_KEYS = ["ensemble/m9", "rule/ew", "rule/minvar"]
ALL_KEYS = list(plain.M9_ORDER)                  # sabit sıra (SIRALAMA DEĞİL); m8final yok (ön kayıt §4)
UNIT_NOTE = "gruplar üyelerinin ortalaması ± std (topluluk ve sabit portföy 3 grup, tek eğitimler 12 tohum)"
NOTE = ("İkinci simülasyonun ileri testi 4 Ocak 2027'den itibaren TAM 252 işlem günü dolunca ön kayıtlı kurala göre "
        "bir kez okunur. Bu sayfadaki sayılar o okumanın yerine geçmez; hiçbir karar bunlara bakılarak değişmez.")


def _m9_status(status: dict) -> dict:
    return ((status or {}).get("generations") or {}).get("m9") or {}


def banner(status: dict) -> list:
    """Ortak uyarılar (panel ve marj M8 ile ortak; M9 uyarıları servis tarafından eklenir) + M9 ilerleme şeridi."""
    m9 = _m9_status(status)
    if (status or {}).get("error"):          # ortak durum okunamadı: seans sayısı uydurulmaz
        return job_alerts(status)
    if m9.get("error"):
        return job_alerts(status) + [dbc.Alert(f"İkinci simülasyonun durumu okunamadı: {m9['error']}",
                                               color="warning", className="mb-0")]
    if m9.get("available") is False:
        return job_alerts(status) + [dbc.Alert(
            "M9'un dondurulmuş politikaları bu sunucuda yok (data/marl/frozen/m9). İlk yürütme gününden (4 Ocak "
            "2027) önce kopyalanmalı.", color="secondary", className="mb-0")]
    n, need = int(m9.get("n_sessions") or 0), int(m9.get("read_sessions") or 252)
    last = m9.get("last_run") or {}
    run_txt = RUN_STATUS.get(last.get("status"), last.get("status") or "—")
    fin = (last.get("finished_trt") or "")[:16].replace("T", " ")     # TRT (§3.14)
    meta = f"Son defter günü {m9.get('last_date') or '—'} · son çalışma {run_txt} {fin + ' TRT' if fin else ''}"
    bar = html.Div([
        html.Div([html.Span("İleri veri seansı", className="sim-muted"),
                  html.Strong(f"{n} / {need}", className="sim-num")], className="sim-progress-head"),
        dbc.Progress(value=min(100.0, n / need * 100), className="sim-progress"),
        html.Div(f"İlk gün {d_full(m9.get('forward_start') or '2027-01-04')} · {meta}", className="sim-muted small"),
    ], className="sim-banner-side")
    return job_alerts(status) + [html.Div([
        html.Div([html.I(className="bi bi-info-circle sim-banner-icon"),
                  html.Div([html.Div("Ara görünüm — sonuç değildir", className="sim-banner-title"),
                            html.Div(NOTE, className="sim-muted small")])], className="sim-banner-main"),
        bar,
    ], className="sim-banner")]


def focus_options(view_all: dict | None) -> list:
    """İncelenebilecek stratejiler: önce ürün portföyü, sonra grupların üyeleri (sabit sıra), sonra kurallar."""
    opts = [{"label": f"Önerilen portföy · {plain.m9_name('ensemble/m9')}, grup 201–204", "value": PRODUCT_SID}]
    for row in (view_all or {}).get("table") or []:
        for m in row.get("members") or []:
            if m["sid"] == PRODUCT_SID:
                continue
            opts.append({"label": f"{plain.m9_name(row['key'])} · {m.get('unit') or 'tohum'} {m['seed'][1:]}",
                         "value": m["sid"]})
    opts += [{"label": plain.name(k), "value": k} for k in plain.RULE_KEYS]
    return opts


def relabel(view: dict) -> dict:
    """Görünümün etiketleri sayfanın tek kaynağından (plain); API etiketi yalnız yedek."""
    lines = {k: {**v, "label": plain.m9_name(k)} for k, v in (view.get("lines") or {}).items()}
    table = [{**r, "label": plain.m9_name(r["key"])} for r in view.get("table") or []]
    return {**view, "lines": lines, "table": table}


def focus_label(sid: str, options: list) -> str:
    return next((o["label"] for o in options or [] if o["value"] == sid), sid)


def render_panels(book: dict, view: dict, sel, sid: str, label: str):
    """Grafik dışındaki defter bölümleri; M8 sayfasının saf çizim fonksiyonlarıyla (kol kartı yok: focus=None)."""
    i = sel_index(book, sel)
    donut, legend, table = holdings_block(book, i)
    sub = f"{d_full(book['dates'][i])} kapanışı · {label} · 1 lot = 1 pay"
    diff = book.get("diff") or {}
    if diff.get("final_diff_pct") is not None:
        sub += (f" · kesirli deftere göre son değer farkı {spct(diff['final_diff_pct'])}, yıllık izleme hatası "
                f"{pct(diff.get('tracking_error_ann') or 0, 2)}, {diff.get('n_orders') or 0} emir")
    return (kpi_cards(book, view, i), day_panel(book, i, sid.startswith("rule/")), donut, legend, table,
            weights_figure(book, i, "all"), sub, i == 0, i == len(book["dates"]) - 1)


def layout():
    status = forward_status()
    m9 = _m9_status(status)
    return html.Div([
        dcc.Store(id="sim9-init", data=1), dcc.Store(id="sim9-view-all"), dcc.Store(id="sim9-view"),
        dcc.Store(id="sim9-book"), dcc.Store(id="sim9-sel"),
        create_page_header("İkinci Simülasyon (M9)",
                           "Yeniden eğitilmiş model ile basit kurallar, aynı sanal parayla, aynı günlerde ve aynı işlem "
                           "maliyetiyle yatırım yapıyor",
                           actions=dbc.Button([html.I(className="bi bi-arrow-left me-2"), "Birinci simülasyon (M8)"],
                                              href="/dash/simulation", color="secondary", outline=True, size="sm")),
        dbc.Card(dbc.CardBody([
            html.Div("M9 nedir?", className="card-title-sm mb-2"),
            html.Ul([html.Li(t, className="mb-1") for t in plain.M9_EXPLAIN], className="sim-muted small mb-2"),
            html.Details([html.Summary("Bu stratejiler ne? (sade açıklama)", className="sim-explain-sum"),
                          html.Div(plain.m9_strategy_list("sim"), className="mt-2")], className="sim-explain"),
            html.Details([html.Summary("Terimler nasıl okunur?", className="sim-explain-sum"),
                          html.Div(plain.how_to_read(["tohum", "baseline-1n", "kural-portfoyleri",
                                                      "ileri-veri-testi", "sharpe"], cls="sim"),
                                   className="mt-2")], className="sim-explain"),
        ]), className="mb-3"),
        dbc.Card(dbc.CardBody(html.Div(id="sim9-banner", children=banner(status))), className="mb-4"),
        html.Div([html.Div("Portföyün içine bakın", className="sim-section-title"),
                  html.Div("Varsayılan, önerilen portföydür. Gerçek lot sayılarıyla gün gün ne aldığını, ne sattığını "
                           "ve ne kazandığını görün. " + plain.NOTES["m9_product"], className="sim-muted small")],
                 className="sim-section"),
        dbc.Card(dbc.CardBody(dbc.Row([
            dbc.Col([html.Label("İncelenen portföy", className="section-title"),
                     dcc.Dropdown(id="sim9-focus", options=focus_options(None),
                                  value=m9.get("product_sid") or PRODUCT_SID, clearable=False)],
                    lg=8, md=8, className="mb-2"),
            dbc.Col([html.Label("Sermaye (TL)", className="section-title"),
                     dbc.Input(id="sim9-capital", type="number", value=100_000, min=1_000, step=1_000, debounce=True)],
                    lg=4, md=4, className="mb-2"),
        ], className="g-3")), className="mb-3"),
        dcc.Loading(target_components={"sim9-book-msg": "children"}, delay_show=250,
                    overlay_style={"visibility": "visible", "opacity": 0.6}, children=html.Div([
            html.Div(id="sim9-book-msg"),
            dbc.Row(id="sim9-kpis", className="g-3"),
            dbc.Row([
                dbc.Col(dbc.Card([
                    dbc.CardHeader(html.Div([
                        html.Div([html.Span("Portföy değeri", className="card-title-sm"),
                                  html.Div("Kalın mavi çizgi incelenen portföy (tam lot); kesikli çizgiler aynı "
                                           "sermayeyle kıyas. Bir güne tıklayın.", className="sim-muted small")]),
                        dbc.RadioItems(id="sim9-range", options=RANGES, value="all", inline=True,
                                       className="sim-range"),
                    ], className="sim-card-head")),
                    dbc.CardBody(dcc.Graph(id="sim9-chart", figure=empty_figure(),
                                           config={"displayModeBar": False}, style={"height": "600px"})),
                ], className="h-100"), lg=8, className="mb-3"),
                dbc.Col(dbc.Card(dbc.CardBody([
                    html.Div([
                        html.Span("Gün özeti", className="card-title-sm"),
                        html.Div([
                            dbc.Button(html.I(className="bi bi-chevron-left"), id="sim9-prev", color="secondary",
                                       outline=True, size="sm", title="Önceki gün"),
                            dbc.Button(html.I(className="bi bi-chevron-right"), id="sim9-next", color="secondary",
                                       outline=True, size="sm", title="Sonraki gün", className="ms-1"),
                        ]),
                    ], className="sim-day-head"),
                    html.Div(id="sim9-day"),
                ]), className="h-100"), lg=4, className="mb-3"),
            ]),
            dbc.Card([
                dbc.CardHeader(html.Div([
                    html.Div([html.Span("Portföyümde ne var", className="card-title-sm"),
                              html.Div(id="sim9-hold-sub", className="sim-muted small")]),
                ], className="sim-card-head")),
                dbc.CardBody(dbc.Row([
                    dbc.Col([dcc.Graph(id="sim9-donut", figure=empty_figure(), config={"displayModeBar": False},
                                       style={"height": "230px"}),
                             html.Div(id="sim9-donut-legend", className="sim-legend")], lg=3, className="mb-3"),
                    dbc.Col(html.Div(id="sim9-hold-table"), lg=9),
                ])),
            ], className="mb-3"),
            dbc.Card([
                dbc.CardHeader(html.Span("Dağılım zamanla", className="card-title-sm")),
                dbc.CardBody(dcc.Graph(id="sim9-weights", figure=empty_figure(), config={"displayModeBar": False},
                                       style={"height": "260px"})),
            ], className="mb-3"),
        ])),
        html.Div([html.Div("Stratejileri karşılaştırın", className="sim-section-title"),
                  html.Div("Aynı pencere ve maliyette grup ortalaması ± std. Sıra sabittir, sıralama değildir.",
                           className="sim-muted small")], className="sim-section"),
        dbc.Card([
            dbc.CardHeader(html.Span("Strateji karşılaştırması", className="card-title-sm")),
            dbc.CardBody([
                html.Label("Grafikte kesikli çizgi olarak gösterilenler (tablo hepsini gösterir)",
                           className="section-title"),
                dcc.Dropdown(id="sim9-keys", options=[{"label": plain.m9_name(k), "value": k} for k in ALL_KEYS],
                             value=DEFAULT_KEYS, multi=True, clearable=False, className="mb-2"),
                dcc.Loading(html.Div(id="sim9-table")),
            ]),
        ], className="mb-3"),
    ])


# ── sunucu tarafı veri (srv_store; M8 sayfasıyla aynı düzen) ──────────────────
NO_SESSION = "Henüz ileri veri seansı yok (ilk yürütme günü 4 Ocak 2027, 19:00 TRT sonrası işlenir)"


def _read_view() -> tuple[dict | None, str]:
    """(görünüm, "") ya da (None, neden); okunamadı ile "henüz seans yok" ayrı."""
    r = api.get_marl_m9_view(ALL_KEYS)
    if not r.ok:
        return None, f"Simülasyon verisi alınamadı. {r.reason}"
    v = r.data
    return (relabel(v), "") if v.get("dates") else (None, NO_SESSION)


def _fetch_view_all(ref: dict):
    return _read_view()[0]


def view_all_of(ref):
    if ref and ref.get("empty"):
        return ref
    return srv_store.get(ref, _fetch_view_all)


def view_of(ref):
    def rebuild(r):
        va = view_all_of(r.get("all"))
        return select_view(va, r.get("shown") or []) if va and not va.get("empty") else None
    return srv_store.get(ref, rebuild)


def _fetch_book(ref: dict):
    r = api.get_marl_m9_product(ref["sid"], float(ref["capital"]))
    return book_from(r.data) if r.ok and r.data.get("dates") and r.data.get("book") else None


def book_of(ref):
    return srv_store.get(ref, _fetch_book)


def register_callbacks(app):
    @app.callback(Output("sim9-view-all", "data"), Output("sim9-focus", "options"), Input("sim9-init", "data"))
    def load_view(_):
        v, why = _read_view()
        if not v:
            return {"empty": why}, focus_options(None)
        return srv_store.put(v), focus_options(v)

    @app.callback(
        Output("sim9-view", "data"), Output("sim9-table", "children"), Output("sim9-keys", "options"),
        Input("sim9-view-all", "data"), Input("sim9-keys", "value"),
    )
    def update_view(ref, keys):
        v = view_all_of(ref)
        if not v:
            return no_update, no_update, no_update
        if v.get("empty"):
            return None, html.P(v["empty"], className="sim-muted small"), no_update
        labels = v.get("labels") or {}
        opts = [{"label": plain.m9_name(k), "value": k} for k in ALL_KEYS if k in labels]
        shown = [k for k in (keys or []) if k in labels]
        sub = select_view(v, shown)
        tips = {"n": plain.note_text("m9_col_n"), "ret": plain.note_text("m9_col_ret")}
        note = UNIT_NOTE
        if v.get("sharpe_hidden"):     # plan §9.2.13 K3 (K-F12-10): veri katmani vermez; nedeni notta ve ipucunda
            note += " · " + plain.note_text("m9_sharpe_hidden")
            tips["sharpe"] = plain.note_text("m9_sharpe_hidden")
        return srv_store.put(sub, all=ref, shown=shown), compare_table(v, shown, unit_note=note, tips=tips), opts

    @app.callback(
        Output("sim9-book", "data"), Output("sim9-sel", "data"), Output("sim9-book-msg", "children"),
        Input("sim9-focus", "value"), Input("sim9-capital", "value"),
    )
    def update_book(sid, capital):
        if not sid or not capital or float(capital) <= 0:
            return None, None, dbc.Alert("Strateji ve pozitif sermaye girin.", color="warning", className="py-2")
        r = api.get_marl_m9_product(sid, float(capital))
        if not r.ok:
            return None, None, error_alert(r, "Portföy hesaplanamadı", className="py-2")
        p = r.data
        if not p.get("dates") or not p.get("book"):
            note = p.get("note") or "Bu pencerede veri yok."
            if note.startswith("ileri veri"):
                note = "Henüz ileri veri seansı yok: ilk yürütme günü 4 Ocak 2027."
            return None, None, html.P(note, className="sim-muted")
        book = book_from(p)
        return srv_store.put(book, dates=book["dates"], sid=sid, capital=float(capital)), None, None

    @app.callback(
        Output("sim9-sel", "data", allow_duplicate=True),
        Input("sim9-chart", "clickData"), Input("sim9-prev", "n_clicks"), Input("sim9-next", "n_clicks"),
        State("sim9-sel", "data"), State("sim9-book", "data"), prevent_initial_call=True,
    )
    def select_day(click, _p, _n, sel, book):
        if not book:
            return no_update
        dates, trig = book["dates"], ctx.triggered_id
        if trig == "sim9-chart":
            try:
                x = str(click["points"][0]["x"])[:10]
            except (TypeError, KeyError, IndexError):
                return no_update
            return x if x in dates else no_update
        if not ctx.triggered or not ctx.triggered[0].get("value"):
            return no_update
        i = sel_index(book, sel)
        i = max(0, i - 1) if trig == "sim9-prev" else min(len(dates) - 1, i + 1)
        return dates[i]

    @app.callback(
        Output("sim9-chart", "figure"),
        Input("sim9-book", "data"), Input("sim9-view", "data"), Input("sim9-sel", "data"), Input("sim9-range", "value"),
        State("sim9-focus", "value"), State("sim9-focus", "options"),
    )
    def update_chart(bref, vref, sel, rng, sid, options):
        book, view = book_of(bref), view_of(vref)
        if not book or not book.get("dates"):
            return empty_figure(no_book_text(bref))
        return main_figure(book, view, sel_index(book, sel), rng or "all", focus_label(sid, options))

    @app.callback(
        Output("sim9-kpis", "children"), Output("sim9-day", "children"),
        Output("sim9-donut", "figure"), Output("sim9-donut-legend", "children"), Output("sim9-hold-table", "children"),
        Output("sim9-weights", "figure"), Output("sim9-hold-sub", "children"),
        Output("sim9-prev", "disabled"), Output("sim9-next", "disabled"),
        Input("sim9-book", "data"), Input("sim9-view", "data"), Input("sim9-sel", "data"),
        State("sim9-focus", "value"), State("sim9-focus", "options"),
    )
    def update_panels(bref, vref, sel, sid, options):
        book, view = book_of(bref), view_of(vref)
        if not book or not book.get("dates"):
            e = empty_figure(no_book_text(bref))
            return ([], html.P("Gün seçmek için önce portföy yüklenmeli.", className="sim-muted"), e, [], None, e,
                    "", True, True)
        return render_panels(book, view, sel, sid or PRODUCT_SID, focus_label(sid, options))
