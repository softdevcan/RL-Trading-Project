"""
Portföy (Faz 12 D1; B3 §3.3, tasarım phase-12-d1-design.md §2, §6): değer, 1/N ve al-tut kıyası, eldeki hisseler ve seçilen
günün özeti. Yalnız sahibi görür (başkasınınki API'de 404). Kaynak `GET /api/portfolios/{id}`; gün dökümü gün gün gelir.

Tek eylem: ilk günü gelmemişse "Vazgeç" (kayıt silinir), sonra "Kapat" (o günün kapanışıyla, geri alınamaz). Hangisinin
geçerli olduğunu API belirler; sayfa yalnız `can_cancel` ve `close_date`'e göre düğmeyi çizer.
"""
from __future__ import annotations

import re

import dash_bootstrap_components as dbc
from dash import Input, Output, State, ctx, dcc, html, no_update

import dashboard.api_client as api
from dashboard.components import plain
from dashboard.components import portfolio_view as PV
from dashboard.components.fmt import d_full, d_long, num
from dashboard.components.metric_card import create_metric_card
from dashboard.components.page_header import create_page_header
from dashboard.components.state_block import create_state_block, error_alert, error_block

_ID = re.compile(r"[0-9a-f]{32}")
ACTIONS = {
    "cancel": ("Vazgeç", "Portföyden vazgeçilsin mi?",
               "Portföy henüz başlamadı. Vazgeçerseniz kaydı silinir; aynı stratejiyle yeniden başlatabilirsiniz."),
    "close": ("Portföyü kapat", "Portföy kapatılsın mı?",
              "Portföy bugünün kapanış fiyatlarıyla kapanır; bugün işlem günü değilse son işlem gününün değeri geçerlidir. Geri "
              "alınamaz: kapanan portföy yeniden açılamaz ve silinemez, listenizde kalır. Hisseler satılmış sayılmaz, satış "
              "maliyeti düşülmez."),
}


def action_of(p: dict) -> str | None:
    return None if p["close_date"] else "cancel" if p["can_cancel"] else "close"


def state_note(p: dict) -> str | None:
    """Saf: durumun tam cümlesi (tasarım §6 tablosu); açık ve seans görmüş portföyde None."""
    s, n = p["status"], p["n_sessions"]
    if s == "bekliyor":
        if p["can_cancel"]:
            return PV.first_session_text(p["earliest_session"])
        return (f"İlk işlem gününün verisi bekleniyor (en erken {d_long(p['earliest_session'])}). Sonuç {PV.RESULT_TIME} görünür; "
                "resmi tatilse sonraki işlem günü.")
    if s == "kapaniyor":
        return f"{d_full(p['close_date'])} kapanışıyla kapanıyor; son değer o günün verisi gelince kesinleşir."
    if s == "kapandi":
        if not n:
            return f"{d_full(p['close_date'])} günü, hiç işlem günü görmeden kapandı. Değeri başlangıç sermayesidir."
        return (f"{d_full(p['close_date'])} günü kapandı; son değer {d_full(p['last_date'])} kapanışı. Hisseler satılmış sayılmaz, satış "
                "maliyeti düşülmez.")
    return None


def kpis(p: dict) -> dbc.Row:
    total = p["value"] - p["capital"]
    cards = [
        create_metric_card("Değer", PV.tl(p["value"]), f"{d_full(p['last_date'])} kapanışı · başlangıç {PV.tl(p['capital'])}",
                           icon="bi bi-wallet2"),
        create_metric_card("Toplam getiri", PV.ret(p["total_return"]), f"{PV.signed_tl(total)}, işlem maliyeti dahil",
                           icon="bi bi-graph-up-arrow", tone=PV.tone(p["total_return"])),
        create_metric_card("En büyük düşüş", PV.ret(p["max_drawdown"]), "o güne kadarki en yüksek değerden",
                           icon="bi bi-arrow-down-right"),
        create_metric_card("Seans", str(p["n_sessions"]), f"ilk işlem günü {d_full(p['first_date'])}", icon="bi bi-calendar-check"),
    ]
    if p["diff_ew"] is not None:
        cards.insert(2, create_metric_card(["1/N'e göre ", plain.info("pf-i-ew", term="baseline-1n")], PV.points(p["diff_ew"]),
                                           "aynı ilk gün, sermaye ve lot kuralı", icon="bi bi-sliders", tone=PV.tone(p["diff_ew"])))
    return dbc.Row([dbc.Col(c, xs=12, sm=6, lg=True, className="mb-3") for c in cards])


def chart(p: dict, theme: str | None = None):
    s, key = p["series"], p["strategy"].partition("/")[2]
    refs = [(name, s[k], k) for k, name in (("ew", "1/N eşit ağırlık"), ("bh", "Al-tut")) if k != key]   # kendisiyle kıyas yok
    return PV.value_figure(p["dates"], p["capital"], ("Portföyünüz", s["value"]), refs, theme)


def _tl_class(x: float) -> str:
    return " sim-pos" if round(x) > 0 else " sim-neg" if round(x) < 0 else ""


def day_block(d: dict) -> html.Div:
    """Seçilen günün özeti: değişim, eldeki hisseler, nakit, emirler."""
    trades = d["trades"]
    buys = sum(t["action"] == "BUY" for t in trades)
    orders = [html.Div([
        html.Span("ALIŞ" if t["action"] == "BUY" else "SATIŞ",
                  className="sim-side sim-side-buy" if t["action"] == "BUY" else "sim-side sim-side-sell"),
        html.Span(t["symbol"], className="sim-trade-sym"),
        html.Span(f"{num(t['shares'], 0)} lot × {num(t['price'])}", className="sim-trade-qty"),
        html.Span(PV.tl(t["amount"]), className="sim-trade-amt")], className="sim-trade-row") for t in trades]
    rows = [html.Tr([
        html.Td(html.Strong(h["symbol"])),
        html.Td(num(h["lots"], 0) if h["lots"] else "satıldı", className="home-num"),
        html.Td("—" if h["avg_cost"] is None else num(h["avg_cost"]), className="home-num"),
        html.Td(num(h["price"]), className="home-num"), html.Td(PV.tl(h["value"]), className="home-num"),
        html.Td("%" + num(h["weight"] * 100, 1), className="home-num"),
        *[html.Td(PV.signed_tl(h[k]), className="home-num" + _tl_class(h[k])) for k in ("day_pnl", "total_pnl")],
    ]) for h in d["holdings"]]
    rows.append(html.Tr([html.Td("Nakit"), *[html.Td("") for _ in range(3)], html.Td(PV.tl(d["cash"]), className="home-num"),
                         html.Td("%" + num(d["cash"] / d["value"] * 100, 1), className="home-num"),
                         html.Td(PV.signed_tl(d["cash_interest"]), className="home-num"), html.Td("")]))
    head = ["Hisse", "Lot", "Ort. maliyet", "Kapanış", "Değer", "Ağırlık", "Gün K/Z", "Toplam K/Z"]
    return html.Div([
        html.P([html.Strong(d_long(d["date"])), " · gün sonu ", PV.tl(d["value"]), " · gün ",
                html.Span(PV.signed_tl(d["day_change"]), className=_tl_class(d["day_change"]).strip()),
                f" · işlem maliyeti {PV.tl(d['commission'])} · nakit faizi {PV.signed_tl(d['cash_interest'])}"], className="mb-3"),
        dbc.Row([
            dbc.Col([html.Div("Eldeki hisseler (gün sonu)", className="section-title"),
                     html.Div(html.Table([html.Thead(html.Tr([html.Th(h, className="home-num" if i else None)
                                                              for i, h in enumerate(head)])), html.Tbody(rows)],
                                         className="home-table"), className="pf-scroll"),
                     html.P("Toplam K/Z: portföyün ilk gününden beri, gerçekleşen satışlar dahil, işlem maliyeti hariç.",
                            className="sim-muted small mt-2")], lg=8),
            dbc.Col([html.Div(f"Emirler · {len(trades)}" + (f" ({buys} alış, {len(trades) - buys} satış)" if trades else ""),
                              className="section-title"),
                     html.Div(orders or html.P("Bu gün emir yok.", className="sim-muted mb-0"), className="pf-orders"),
                     html.P("Emirler o günün açılış fiyatından gerçekleşmiş sayılır.", className="sim-muted small mt-2")], lg=4),
        ]),
    ])


def action_bar(p: dict) -> list:
    """Tek eylem düğmesi ve onay penceresi; kapanmış portföyde aynı stratejiyle yeniden başlatma bağlantısı."""
    act = action_of(p)
    if act is None:
        return [dbc.Button("Aynı stratejiyle yeni portföy", href=f"/dash/portfolios/new?strategy={p['strategy']}", color="secondary",
                           outline=True, size="sm")]
    label, title, text = ACTIONS[act]
    return [
        dbc.Button(label, id="pf-action", color="secondary", outline=True, size="sm"),
        dbc.Modal([
            dbc.ModalHeader(dbc.ModalTitle(title)), dbc.ModalBody(text),
            dbc.ModalFooter([dbc.Button("Geri dön", id="pf-dismiss", color="secondary", outline=True),
                             dbc.Button(label, id="pf-confirm", color="danger")]),
        ], id="pf-modal", is_open=False, centered=True),
        dcc.Store(id="pf-act", data={"pid": p["id"], "action": act}),
    ]


def body(p: dict) -> list:
    note = state_note(p)
    out = [create_page_header(p["label"], f"Sanal para · {PV.tl(p['capital'])} · {PV.status_text(p)}",
                              actions=[PV.freshness_chip(p["freshness"]), *action_bar(p)])]
    if note:
        out.append(dbc.Alert(note, color="info", className="mb-3"))
    if not p["n_sessions"]:
        return out + [dbc.Card(dbc.CardBody(PV.how_panel(is_open=True)))]
    days = [{"label": d_long(d), "value": d} for d in reversed(p["dates"])]
    return out + [
        kpis(p),
        dbc.Card([dbc.CardHeader(html.Span("Değerin seyri", className="card-title-sm")), dbc.CardBody([
            dcc.Graph(id="pf-chart", figure=chart(p), config={"displayModeBar": False}),
            html.P("Portföyünüz kendi ilk gününde nakitle başlar. Stratejiler sayfasındaki getiri ileri testin başından hesaplandığı "
                   "için ikisi aynı çıkmaz.", className="sim-muted small mb-0")])], className="mb-4"),
        dbc.Card([dbc.CardHeader(html.Div([
            html.Span("Gün özeti", className="card-title-sm"),
            html.Div(dcc.Dropdown(id="pf-day", options=days, value=p["day"]["date"], clearable=False), className="pf-day")],
            className="sim-card-head")), dbc.CardBody(dcc.Loading(html.Div(day_block(p["day"]), id="pf-day-body")))], className="mb-4"),
        dbc.Card(dbc.CardBody(PV.how_panel())),
    ]


def page(pid: str) -> list:
    r = api.get_virtual_portfolio(pid) if _ID.fullmatch(pid or "") else None
    if r is not None and r.ok:
        return body(r.data)
    back = html.Div(html.A("Portföylerim", href="/dash/portfolios", className="pf-link"), className="text-center")
    if r is None or r.status == 404:
        return [create_state_block("empty", "Portföy bulunamadı.", "Adres yanlış ya da portföyden vazgeçilmiş olabilir."), back]
    return [error_block(r, "Portföy alınamadı"), back]


def layout(pid: str = ""):
    return html.Div([dcc.Store(id="pf-id", data=pid), dcc.Location(id="pf-goto", refresh="callback-nav"),
                     html.Div(id="pf-msg"), html.Div(page(pid), id="pf-body")])


def register_callbacks(app):
    @app.callback(Output("pf-day-body", "children"), Input("pf-day", "value"), State("pf-id", "data"), prevent_initial_call=True)
    def pick_day(day, pid):
        r = api.get_virtual_portfolio(pid, day)
        return day_block(r.data["day"]) if r.ok else error_block(r, "Gün özeti alınamadı")

    @app.callback(Output("pf-modal", "is_open"), Input("pf-action", "n_clicks"), Input("pf-dismiss", "n_clicks"),
                  prevent_initial_call=True)
    def ask(opened, _dismiss):
        return ctx.triggered_id == "pf-action" and bool(opened)

    @app.callback(Output("pf-body", "children"), Output("pf-msg", "children"), Output("pf-goto", "href"),
                  Input("pf-confirm", "n_clicks"), State("pf-act", "data"), prevent_initial_call=True,
                  running=[(Output("pf-confirm", "disabled"), True, False)])
    def act(n, what):
        if not n or not what:
            return no_update, no_update, no_update
        pid = what["pid"]
        if what["action"] == "cancel":
            r = api.cancel_virtual_portfolio(pid)
            if r.ok:
                return no_update, no_update, "/dash/portfolios"
            return page(pid), error_alert(r, "Vazgeçilemedi", className="py-2 mb-3"), no_update
        r = api.close_virtual_portfolio(pid)
        return page(pid), None if r.ok else error_alert(r, "Portföy kapatılamadı", className="py-2 mb-3"), no_update
