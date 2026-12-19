"""
Portföylerim (Faz 12 D1; tasarım phase-12-d1-design.md §6). Her oturum yalnız kendi portföylerini görür; kaynak
`GET /api/portfolios`. Açıklar nesle göre gruplanır; kapananlar gizlenmez, 20'şer sayfalanır (§3.3).
"""
from __future__ import annotations

import dash_bootstrap_components as dbc
from dash import Input, Output, Patch, State, dcc, html, no_update

import dashboard.api_client as api
from dashboard.components import portfolio_view as PV
from dashboard.components.page_header import create_page_header
from dashboard.components.state_block import error_alert, error_block

HIDDEN = {"display": "none"}


def limit_text(limits: dict) -> str:
    return f"En çok {limits['max_open']} açık portföyünüz olabilir. Yeni bir tane için birini kapatın."


def layout():
    r = api.get_virtual_portfolios()
    head = ("Portföylerim", "Sanal parayla başlattığınız portföyler; değerler her işlem günü akşam güncellenir")
    if not r.ok:
        return html.Div([create_page_header(*head), error_block(r, "Portföyleriniz alınamadı")])
    d, limits = r.data, r.data["limits"]
    full = limits["open"] >= limits["max_open"]
    notes = [dbc.Alert(limit_text(limits), color="info", className="mb-3")] if full else []
    if d["unreadable"]:
        notes.append(dbc.Alert(f"{len(d['unreadable'])} portföy kaydı okunamadı. Ötekiler etkilenmedi.", color="danger",
                               className="mb-3"))
    new = None if full else dbc.Button([html.I(className="bi bi-plus-circle me-2"), "Portföy başlat"],
                                       href="/dash/portfolios/new", color="primary", size="sm")
    parts = [
        create_page_header(*head, actions=[PV.freshness_chip(d["freshness"]), new]), *notes,
        dbc.Card([dbc.CardHeader(html.Span(f"Açık portföyler ({limits['open']} / {limits['max_open']})", className="card-title-sm")),
                  dbc.CardBody(PV.grouped(d["open"], "Henüz açık portföyünüz yok."))], className="mb-4")]
    if d["closed_total"]:
        parts.append(dbc.Card([
            dbc.CardHeader(html.Span(f"Kapananlar ({d['closed_total']})", className="card-title-sm")),
            dbc.CardBody([html.Div([PV.grouped(d["closed"], "")], id="pfl-closed"),
                          dcc.Store(id="pfl-next", data=d["next"]),
                          html.Div(id="pfl-msg"),
                          dbc.Button("Daha eski", id="pfl-more", color="secondary", outline=True, size="sm", className="mt-2",
                                     style={} if d["next"] else HIDDEN)]),
        ], className="mb-4"))
    return html.Div(parts)


def register_callbacks(app):
    @app.callback(Output("pfl-closed", "children"), Output("pfl-next", "data"), Output("pfl-more", "style"),
                  Output("pfl-msg", "children"), Input("pfl-more", "n_clicks"), State("pfl-next", "data"),
                  prevent_initial_call=True, running=[(Output("pfl-more", "disabled"), True, False)])
    def load_older(n, before):
        if not n or not before:
            return no_update, no_update, no_update, no_update
        r = api.get_virtual_portfolios(before)
        if not r.ok:
            return no_update, no_update, no_update, error_alert(r, "Daha eski portföyler alınamadı", className="py-2 mt-2 mb-0")
        more = Patch()
        more.append(PV.grouped(r.data["closed"], ""))
        return more, r.data["next"], {} if r.data["next"] else HIDDEN, None
