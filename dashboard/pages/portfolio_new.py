"""
Portföy başlat (Faz 12 D1; B3 §3.2, K-D1-1, K-D1-2): iki alan (strateji, sermaye) ve onay özeti. İlk gün seçilmez, bilgi
olarak gösterilir. Stratejiler sayfasından `?strategy=m9/ogrenen` ile açılınca strateji seçili gelir.

Sınırları API uygular; sayfa aynı sınırları (yanıttaki `limits`) yalnız erken uyarı için kullanır. Sermaye metin alanıdır:
sayı alanında "100.000" yüz lira okunurdu.
"""
from __future__ import annotations

import re
from urllib.parse import parse_qs

import dash_bootstrap_components as dbc
from dash import Input, Output, State, dcc, html, no_update

import dashboard.api_client as api
from dashboard.components import portfolio_view as PV
from dashboard.components.fmt import num
from dashboard.components.page_header import create_page_header
from dashboard.components.state_block import create_state_block, error_alert, error_block
from dashboard.pages.portfolios import limit_text

_PLAIN = re.compile(r"\d+(,\d{1,2})?")
_DOTTED = re.compile(r"\d{1,3}(\.\d{3})+(,\d{1,2})?")


def parse_capital(text) -> float | None:
    """'100.000', '100000', '100.000,50 TL' -> sayı; belirsiz ya da sayı olmayan yazım (ör. '100.5') None."""
    s = re.sub(r"\s|TL$|₺", "", str(text or "").strip(), flags=re.IGNORECASE)
    if not (_PLAIN.fullmatch(s) or _DOTTED.fullmatch(s)):
        return None
    return float(s.replace(".", "").replace(",", "."))


def capital_error(text, limits: dict) -> str | None:
    """Saf: alanın altındaki uyarı; geçerliyse None."""
    v = parse_capital(text)
    if v is None:
        return "Sermayeyi rakamla yazın; örneğin 100.000"
    if not limits["min_capital"] <= v <= limits["max_capital"]:
        return f"Sermaye {num(limits['min_capital'], 0)} ile {num(limits['max_capital'], 0)} TL arasında olmalı"
    return None


def options(catalog: dict) -> list:
    return [{"label": f"{g['label']} · {s['label']}", "value": s["id"]} for g in catalog["generations"] for s in g["strategies"]]


def summary(strategy: str | None, text, info: dict) -> list:
    """Onay özeti: ne başlayacak, ne zaman, ne değiştirilemez."""
    if not strategy:
        return [html.P("Önce bir strateji seçin.", className="sim-muted mb-0")]
    money = "—" if capital_error(text, info["limits"]) else PV.tl(parse_capital(text))
    return [
        html.P([html.Strong(info["names"].get(strategy, strategy)), f" · {money} sanal para"], className="mb-2"),
        html.P(PV.first_session_text(info["starts"][strategy.partition("/")[0]]), className="mb-2"),
        html.P("Strateji, sermaye ve ilk gün sonradan değiştirilemez. Başlayan portföy silinemez, yalnız kapatılabilir; kapanan "
               "portföy listenizde kalır. İlk günü gelmeden vazgeçebilirsiniz.", className="mb-0"),
    ]


def layout():
    cat, mine = api.get_marl_catalog(), api.get_virtual_portfolios()
    head = create_page_header("Portföy başlat", "Bir strateji seçin, sanal sermayenizi yazın")
    for r, what in ((cat, "Stratejiler alınamadı"), (mine, "Portföyleriniz alınamadı")):
        if not r.ok:
            return html.Div([head, error_block(r, what)])
    opts, limits = options(cat.data), mine.data["limits"]
    if not opts:
        return html.Div([head, create_state_block("empty", "Bu sunucuda kurulu bir strateji yok.")])
    if limits["open"] >= limits["max_open"]:
        return html.Div([head, dbc.Alert([limit_text(limits), " ", html.A("Portföylerim", href="/dash/portfolios", className="pf-link")],
                                         color="info")])
    info = {"names": {o["value"]: o["label"] for o in opts}, "starts": mine.data["starts"], "limits": limits}
    default = num(limits["default_capital"], 0)
    return html.Div([
        head, dcc.Store(id="pfn-info", data=info), dcc.Location(id="pfn-goto", refresh="callback-nav"),
        dbc.Row([
            dbc.Col(dbc.Card([dbc.CardHeader(html.Span("Seçiminiz", className="card-title-sm")), dbc.CardBody([
                html.Label("Strateji", htmlFor="pfn-strategy", className="pf-label"),
                dcc.Dropdown(id="pfn-strategy", options=opts, clearable=False, placeholder="Strateji seçin"),
                html.Div(html.A("Stratejilere bakın", href="/dash/strategies", className="pf-link small"), className="mb-3 mt-1"),
                html.Label("Sanal sermaye (TL)", htmlFor="pfn-capital", className="pf-label"),
                dbc.Input(id="pfn-capital", type="text", inputmode="decimal", value=default, debounce=400),
                html.Div(id="pfn-capital-msg", className="pf-field-error"),
                html.Div(f"{num(limits['min_capital'], 0)} – {num(limits['max_capital'], 0)} TL. Hisseler tam lot alındığı için daha "
                         "küçük sermayede paranın önemli bir kısmı nakitte kalır.", className="sim-muted small mt-1"),
            ])], className="h-100"), lg=6, className="mb-4"),
            dbc.Col(dbc.Card([dbc.CardHeader(html.Span("Onay özeti", className="card-title-sm")), dbc.CardBody([
                html.Div(summary(None, default, info), id="pfn-summary", className="mb-3"),
                html.Div(id="pfn-msg"),
                html.Div([dbc.Button("Portföyü başlat", id="pfn-create", color="primary", className="me-2"),
                          dbc.Button("Vazgeç", href="/dash/strategies", color="secondary", outline=True)], className="mt-2"),
            ])], className="h-100"), lg=6, className="mb-4"),
        ]),
        dbc.Card(dbc.CardBody(PV.how_panel(is_open=True))),
    ])


def register_callbacks(app):
    @app.callback(Output("pfn-strategy", "value"), Input("url", "search"), State("pfn-info", "data"))
    def preselect(search, info):
        pick = parse_qs((search or "").lstrip("?")).get("strategy", [None])[0]
        return pick if pick in (info or {}).get("names", {}) else no_update

    @app.callback(Output("pfn-summary", "children"), Output("pfn-capital-msg", "children"), Output("pfn-capital", "invalid"),
                  Output("pfn-msg", "children", allow_duplicate=True),
                  Input("pfn-strategy", "value"), Input("pfn-capital", "value"), State("pfn-info", "data"),
                  prevent_initial_call=True)
    def update_summary(strategy, text, info):
        """Alan degisince onceki denemenin uyarisi da kalkar."""
        bad = capital_error(text, info["limits"])
        return summary(strategy, text, info), bad, bool(bad), None

    @app.callback(Output("pfn-goto", "href"), Output("pfn-msg", "children"), Input("pfn-create", "n_clicks"),
                  State("pfn-strategy", "value"), State("pfn-capital", "value"), State("pfn-info", "data"),
                  prevent_initial_call=True, running=[(Output("pfn-create", "disabled"), True, False)])
    def create(n, strategy, text, info):
        if not n:
            return no_update, no_update
        bad = "Önce bir strateji seçin." if not strategy else capital_error(text, info["limits"])
        if bad:
            return no_update, dbc.Alert(bad, color="warning", className="py-2 mb-0")
        r = api.create_virtual_portfolio(strategy, parse_capital(text))
        if not r.ok:
            return no_update, error_alert(r, "Portföy başlatılamadı")
        return f"/dash/portfolios/{r.data['id']}", no_update
