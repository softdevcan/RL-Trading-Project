"""
Daily Trading page – model selection, risk mode, portfolio inputs, decisions.

API endpoints used:
  GET  /api/trading/models
  POST /api/trading/daily-decision
  POST /api/trading/apply-decision
  GET  /api/trading/latest-portfolio
  GET  /api/trading/portfolio-history
"""

import json
from datetime import date

import dash
from dash import html, dcc
from dash import Input, Output, State
import dash_bootstrap_components as dbc
from dash.dash_table import DataTable
import plotly.graph_objects as go

from dashboard.theme import (
    TEXT, TEXT_MUTED, GREEN, RED, BLUE, PURPLE, empty_figure, apply_theme_template,
    plot_palette, plot_rgba,
)
from dashboard.components.page_header import create_page_header
from dashboard.pages.archive import LEGACY_NOTE
from dashboard.components.state_block import create_state_block
from dashboard.pages.archive import api
import dashboard.components.fmt as F

from data.bist30_symbols import BIST30_SYMBOLS  # tek kaynak: data/universe/bist30_panel.json (E0, Y11)
DEFAULT_SYMBOLS = BIST30_SYMBOLS[:5]


# ── Layout ────────────────────────────────────────────────────────────────────

def layout():
    return html.Div([
        dcc.Store(id="dt-decision-store", data={}),

        create_page_header("Günlük Karar",
                           "Model kararı al ve kâğıt portföye uygula",
                           note=LEGACY_NOTE),

        dbc.Row([
            # ── Left panel: settings ─────────────────────────────────────────
            dbc.Col([
                dbc.Card([
                    dbc.CardHeader(html.Span("Ayarlar", className="card-title-sm")),
                    dbc.CardBody([
                        # Model selection
                        html.Label("Model", className="section-title"),
                        dcc.Dropdown(id="dt-model-select", options=[], value=None,
                                     placeholder="Model seç...", clearable=False,
                                     style={"marginBottom": "16px"}),

                        # Risk mode
                        html.Label("Risk Modu", className="section-title"),
                        dbc.RadioItems(
                            id="dt-risk-mode",
                            options=[
                                {"label": "Düşük Risk", "value": "conservative"},
                                {"label": "Orta Risk", "value": "moderate"},
                                {"label": "Yüksek Risk", "value": "aggressive"},
                            ],
                            value="moderate",
                            inline=True,
                            className="mb-3",
                        ),

                        # Date
                        html.Label("Tarih", className="section-title"),
                        dcc.DatePickerSingle(
                            id="dt-date",
                            first_day_of_week=1,          # Türkiye: hafta pazartesi başlar (§3.16)
                            date=str(date.today()),
                            display_format="YYYY-MM-DD",
                            className="mb-3",
                            style={"width": "100%"},
                        ),

                        # Max shares slider
                        html.Label("En fazla hisse", className="section-title"),
                        dcc.Slider(
                            id="dt-max-shares",
                            min=1, max=10, step=1, value=5,
                            marks={i: str(i) for i in range(1, 11)},
                            className="mb-3",
                        ),

                        html.Hr(),

                        # Portfoy girisi. Varsayilan: takip edilen kagit
                        # portfoyden gelir — eskiden bakiye her zaman 100.000
                        # varsayilanindan ve bu 5 satirlik formdan kuruluyordu,
                        # yani dunku pozisyonlar bugunku karara hic girmiyordu.
                        # Elle giris tek seferlik deneme icin duruyor.
                        dbc.Checklist(
                            id="dt-manual-portfolio",
                            options=[{"label": "Portföyü elle gir", "value": "manual"}],
                            value=[],
                            switch=True,
                            className="mb-2",
                        ),
                        html.Div(
                            id="dt-manual-hint",
                            children="Karar, takip edilen kâğıt portföyle alınır.",
                            className="section-title",
                            style={"color": TEXT_MUTED, "marginBottom": "8px"},
                        ),
                        dbc.Collapse(
                            html.Div([
                                html.Label("Bakiye (₺)", className="section-title"),
                                dbc.Input(id="dt-balance", type="number", value=100_000,
                                          min=0, className="mb-2"),
                                *[
                                    html.Div([
                                        html.Label(f"Hisse {i+1}", className="section-title"),
                                        dbc.Row([
                                            dbc.Col(dcc.Dropdown(
                                                id=f"dt-sym-{i}",
                                                options=[{"label": s, "value": s} for s in BIST30_SYMBOLS],
                                                value=DEFAULT_SYMBOLS[i] if i < len(DEFAULT_SYMBOLS) else None,
                                                clearable=True,
                                            ), width=7),
                                            dbc.Col(dbc.Input(id=f"dt-qty-{i}", type="number", value=0, min=0,
                                                              placeholder="Adet"), width=5),
                                        ], className="mb-2"),
                                    ])
                                    for i in range(5)
                                ],
                            ]),
                            id="dt-manual-collapse",
                            is_open=False,
                        ),

                        html.Hr(),

                        # Action buttons
                        dbc.Button(
                            [html.I(className="bi bi-calculator me-2"), "Karar Al"],
                            id="dt-decide-btn",
                            color="primary",
                            className="w-100 mb-2",
                        ),
                        dbc.Button(
                            [html.I(className="bi bi-check-circle me-2"), "Uygula"],
                            id="dt-apply-btn",
                            color="success",
                            outline=True,
                            className="w-100 mb-2",
                        ),
                        dbc.Button(
                            [html.I(className="bi bi-download me-2"), "Dışa Aktar (JSON)"],
                            id="dt-export-btn",
                            color="secondary",
                            outline=True,
                            className="w-100",
                        ),
                        dcc.Download(id="dt-download"),
                        html.Div(id="dt-action-result", className="mt-3"),
                    ]),
                ]),
            ], md=4, className="mb-4"),

            # ── Right panel: results ─────────────────────────────────────────
            dbc.Col([
                # Portfoy — "gun sonunda elimizde ne kaldi" sorusunun cevabi.
                # Sayfa acilista durumu sorar (uzun suren isler kuralinin
                # esdegeri: `dcc.Store`'a guvenilmez, gezinince sifirlanir).
                dbc.Card([
                    dbc.CardHeader([
                        html.Span("Portföy", className="card-title-sm"),
                        html.Span(id="dt-portfolio-asof",
                                  style={"color": TEXT_MUTED, "marginLeft": "12px",
                                         "fontSize": "13px"}),
                        dbc.Button(
                            [html.I(className="bi bi-arrow-clockwise")],
                            id="dt-portfolio-refresh",
                            color="secondary",
                            outline=True,
                            size="sm",
                            className="float-end",
                        ),
                    ]),
                    dbc.CardBody(html.Div(id="dt-portfolio-block")),
                ], className="mb-3"),

                # History selector — gecmis kararlari gormek icin tarih dropdown.
                dbc.Card([
                    dbc.CardHeader(html.Span("Geçmiş Kararlar", className="card-title-sm")),
                    dbc.CardBody([
                        dbc.Row([
                            dbc.Col(dcc.Dropdown(
                                id="dt-history-select",
                                options=[],
                                value=None,
                                placeholder="Önceki bir kararı yükle...",
                                clearable=True,
                                                            ), width=9),
                            dbc.Col(dbc.Button(
                                [html.I(className="bi bi-arrow-clockwise me-2"), "Yenile"],
                                id="dt-history-refresh",
                                color="secondary",
                                outline=True,
                                className="w-100",
                            ), width=3),
                        ]),
                    ]),
                ], className="mb-3"),

                # Summary cards
                dbc.Row([
                    dbc.Col(html.Div(id="dt-summary-cards"), className="mb-4"),
                ]),

                # Decision table
                dbc.Card([
                    dbc.CardHeader([
                        html.Span("Karar Ayrıntısı", className="card-title-sm"),
                        html.Span(id="dt-decision-date-badge", style={"color": TEXT_MUTED, "marginLeft": "12px", "fontSize": "13px"}),
                    ]),
                    dbc.CardBody(html.Div(id="dt-decision-table")),
                ], className="mb-4"),

                # Portfolio chart
                dbc.Card([
                    dbc.CardHeader(html.Span("Portföy Geçmişi", className="card-title-sm")),
                    dbc.CardBody(dcc.Graph(id="dt-portfolio-chart", figure=_empty_history(),
                                          config={"displayModeBar": False})),
                ]),
            ], md=8, className="mb-4"),
        ]),
    ])


# ── Callbacks ─────────────────────────────────────────────────────────────────

def register_callbacks(app):

    @app.callback(
        [
            Output("dt-model-select", "options"),
            Output("dt-history-select", "options", allow_duplicate=True),
        ],
        Input("dt-decide-btn", "id"),  # fire once on load
        prevent_initial_call="initial_duplicate",
    )
    def load_models(_):
        models = api.get_models()
        model_opts = [
            {"label": f"[{m.get('algorithm','').upper()}] {m.get('name','')}", "value": m.get("name", "")}
            for m in models
        ]
        # Populate history dropdown at page load so the user can pick a past
        # decision without having to click "Karar Al" first.
        hist = api.get_decisions_history() or {"dates": []}
        hist_opts = [{"label": d, "value": d} for d in (hist.get("dates") or [])]
        return model_opts, hist_opts

    @app.callback(
        [
            Output("dt-decision-table", "children"),
            Output("dt-summary-cards", "children"),
            Output("dt-portfolio-chart", "figure"),
            Output("dt-decision-store", "data"),
            Output("dt-decision-date-badge", "children"),
            Output("dt-history-select", "options"),
        ],
        Input("dt-decide-btn", "n_clicks"),
        [
            State("dt-model-select", "value"),
            State("dt-risk-mode", "value"),
            State("dt-date", "date"),
            State("dt-max-shares", "value"),
            State("dt-balance", "value"),
            State("dt-sym-0", "value"), State("dt-qty-0", "value"),
            State("dt-sym-1", "value"), State("dt-qty-1", "value"),
            State("dt-sym-2", "value"), State("dt-qty-2", "value"),
            State("dt-sym-3", "value"), State("dt-qty-3", "value"),
            State("dt-sym-4", "value"), State("dt-qty-4", "value"),
            State("dt-manual-portfolio", "value"),
        ],
        prevent_initial_call=True,
    )
    def get_decision(decide_n, model, risk, dt, max_shares, balance,
                     s0, q0, s1, q1, s2, q2, s3, q3, s4, q4, manual):
        if not decide_n or not model:
            empty_msg = html.P("Model seçin ve 'Karar Al' butonuna basın.", style={"color": TEXT_MUTED})
            return empty_msg, html.Span(), empty_figure(), {}, html.Span(), dash.no_update

        payload = {
            "model_name": model,
            "risk_mode": risk or "moderate",
            "date": str(dt) if dt else str(date.today()),
            "max_shares_per_trade": int(max_shares or 5),
        }
        # Elle mod kapaliyken bakiye/pozisyon GONDERILMEZ: backend takip edilen
        # kagit portfoyden yukler. Eskiden her karar 100.000 varsayilaniyla ve
        # bu formdaki 5 satirla aliniyordu, dunku pozisyonlar hic girmiyordu.
        if manual:
            holdings = {}
            for sym, qty in [(s0, q0), (s1, q1), (s2, q2), (s3, q3), (s4, q4)]:
                if sym and qty:
                    normalized = sym if "." in sym else f"{sym}.IS"
                    holdings[normalized] = int(qty)
            payload["balance"] = float(balance or 100_000)
            payload["shares"] = holdings

        result = api.get_daily_decision(payload)
        if not result:
            return (
                dbc.Alert("Karar alınamadı.", color="danger"),
                html.Span(), empty_figure(), {},
                html.Span(), dash.no_update,
            )

        table = _render_decision_table(result)
        cards = _render_summary_cards(result)
        chart = _build_portfolio_chart(api.get_portfolio_history())
        # Yeni karar kaydedildi — dropdown listesini yenile ki hemen gorunsun.
        refreshed = api.get_decisions_history() or {"dates": [], "decisions": {}}
        history_options = [{"label": d, "value": d} for d in (refreshed.get("dates") or [])]
        badge = f"({result.get('date', payload['date'])})"
        return table, cards, chart, result, badge, history_options

    # Gecmis karar yuklemesi ayri callback — boylece options refresh edilince
    # dropdown.value=None firing'i karar tablosunu silmez.
    @app.callback(
        [
            Output("dt-decision-table", "children", allow_duplicate=True),
            Output("dt-summary-cards", "children", allow_duplicate=True),
            Output("dt-decision-store", "data", allow_duplicate=True),
            Output("dt-decision-date-badge", "children", allow_duplicate=True),
        ],
        Input("dt-history-select", "value"),
        prevent_initial_call=True,
    )
    def load_history(hist_date):
        if not hist_date:
            return dash.no_update, dash.no_update, dash.no_update, dash.no_update
        history_doc = api.get_decisions_history() or {"decisions": {}}
        entry = (history_doc.get("decisions") or {}).get(hist_date)
        if not entry:
            return (
                dbc.Alert("Seçili tarih için kayıt bulunamadı.", color="warning"),
                html.Span(), {}, html.Span(),
            )
        result = {
            "date": hist_date,
            "decisions": entry.get("decisions", []),
            "portfolio_before": entry.get("portfolio_before", {}),
            "portfolio_after": entry.get("portfolio_after", {}),
            "summary": entry.get("summary", {}),
        }
        table = _render_decision_table(result)
        cards = _render_summary_cards(result)
        badge = f"({hist_date} - arsivden)"
        return table, cards, result, badge

    # Yenile butonu sadece dropdown options'u tazeler — kararlari etkilemez.
    @app.callback(
        Output("dt-history-select", "options", allow_duplicate=True),
        Input("dt-history-refresh", "n_clicks"),
        prevent_initial_call=True,
    )
    def refresh_history_options(_n):
        hist = api.get_decisions_history() or {"dates": []}
        return [{"label": d, "value": d} for d in (hist.get("dates") or [])]

    # Elle giris anahtari: acikken form gorunur, kapaliyken portfoy backend'den.
    @app.callback(
        [Output("dt-manual-collapse", "is_open"),
         Output("dt-manual-hint", "children")],
        Input("dt-manual-portfolio", "value"),
    )
    def toggle_manual_portfolio(value):
        manual = bool(value)
        hint = ("Girilen bakiye ve pozisyonlar kullanılır; portföy ilerlemez."
                if manual else
                "Karar, takip edilen kâğıt portföyle alınır.")
        return manual, hint

    # Portfoy blogu: sayfa acilista ve her uygulamadan sonra tazelenir.
    # `dcc.Store`'a guvenilmez — sayfa her gezinmede yeniden uretilir.
    @app.callback(
        [Output("dt-portfolio-block", "children"),
         Output("dt-portfolio-asof", "children")],
        [Input("dt-portfolio-refresh", "n_clicks"),
         Input("dt-apply-btn", "n_clicks")],
    )
    def refresh_portfolio(_refresh, _applied):
        return _render_portfolio(api.get_portfolio())

    @app.callback(
        [Output("dt-action-result", "children", allow_duplicate=True)],
        Input("dt-apply-btn", "n_clicks"),
        [State("dt-decision-store", "data"),
         State("dt-manual-portfolio", "value")],
        prevent_initial_call=True,
    )
    def apply_decision(n, decision, manual):
        if not n or not decision:
            return [html.Span()]
        decision_date = decision.get("date") if isinstance(decision, dict) else None
        if not decision_date:
            return [dbc.Alert("Önce 'Karar Al' ile bir karar üretilmeli.", color="warning", dismissable=True)]
        if manual:
            # Elle girilen portfoyle uretilen karari kagit portfoye islemek
            # pozisyonu uydurma bir baslangictan ilerletirdi.
            return [dbc.Alert(
                "Elle girilen portföyle alınan karar uygulanamaz — "
                "'Portföyü elle gir' anahtarını kapatıp kararı yenileyin.",
                color="warning", dismissable=True,
            )]
        raw = api.apply_decision_raw(decision_date)
        if not raw.get("ok"):
            detail = (raw.get("body") or {}).get("detail") or "Uygulama başarısız."
            # 409: ertesi seans acilisi henuz yok (Faz 11 S7, K-F11-5) — hata degil, bekleme
            return [dbc.Alert(str(detail), color="info" if raw.get("status") == 409 else "danger",
                              dismissable=True)]
        result = raw.get("body") or {}
        if result.get("already_applied"):
            return [dbc.Alert(
                f"{decision_date} tarihli karar zaten uygulanmış — portföy değişmedi.",
                color="info", dismissable=True,
            )]
        applied = result.get("applied") or {}
        val = result.get("portfolio") or {}
        ex = result.get("execution") or {}
        when = (f"{ex['date']} açılış fiyatıyla " if ex.get("date") else "")
        msg = [html.I(className="bi bi-check-circle me-2"),
               f"{applied.get('executed_trades', 0)} işlem {when}uygulandı. "
               f"Toplam değer {_money(val.get('total_value'))}, "
               f"kâr/zarar {_signed_money(val.get('total_pnl'))} "
               f"({_signed_pct(val.get('total_pnl_pct'))})."]
        skipped = applied.get("skipped") or []
        if skipped:
            msg.append(html.Div(f"Atlanan: {'; '.join(skipped)}",
                                style={"fontSize": "12px", "marginTop": "6px"}))
        return [dbc.Alert(msg, color="success", dismissable=True)]

    @app.callback(
        Output("dt-download", "data"),
        Input("dt-export-btn", "n_clicks"),
        State("dt-decision-store", "data"),
        prevent_initial_call=True,
    )
    def export_decision(n, decision):
        if not n or not decision:
            return None
        return dcc.send_string(json.dumps(decision, indent=2, ensure_ascii=False), filename="trading_decision.json")


# ── Helpers ───────────────────────────────────────────────────────────────────

def _empty_history():
    """§3.15: boş portföy geçmişi 450 px yer kaplamasın; ne zaman dolacağını söyle."""
    fig = empty_figure("Portföy geçmişi yok — ilk 'Uygula'dan sonra çizilir")
    fig.update_layout(height=160)
    return fig


def _money(v):
    return F.money(v)           # Türkçe biçim tek kaynak: dashboard/components/fmt.py (§3.15)


def _signed_money(v):
    return F.signed_money(v)


def _signed_pct(v):
    return F.signed_pct(v)


def _pnl_color(v):
    try:
        f = float(v)
    except (TypeError, ValueError):
        return TEXT_MUTED
    if f > 0:
        return GREEN
    if f < 0:
        return RED
    return TEXT_MUTED


def _render_portfolio(val):
    """Kagit portfoyun ozeti + pozisyon tablosu.

    Ust satirdaki `total_pnl` GERCEK kar/zarardir: pozisyon bugunun fiyatiyla
    degerlenir. Karar kartindaki "gunluk getiri" bunu olcmez — orada alim-satim
    ayni gunun ayni fiyatlariyla simule edilir ve geriye yalnizca komisyon
    kalir.
    """
    if not val:
        return create_state_block("empty", "Portföy okunamadı."), ""

    positions = val.get("positions") or []
    asof = val.get("priced_on")
    asof_text = f"({asof} fiyatlariyla)" if asof else ""

    def metric(label, value, color=TEXT):
        return dbc.Col([
            html.Div(label, className="section-title", style={"color": TEXT_MUTED}),
            html.Div(value, style={"color": color, "fontSize": "18px",
                                   "fontWeight": "600"}),
        ], width=6, lg=3, className="mb-2")

    pnl = val.get("total_pnl")
    summary = dbc.Row([
        metric("Nakit", _money(val.get("cash"))),
        metric("Pozisyon Değeri", _money(val.get("position_value"))),
        metric("Toplam Değer", _money(val.get("total_value"))),
        metric("Kâr/Zarar", f"{_signed_money(pnl)} ({_signed_pct(val.get('total_pnl_pct'))})",
               _pnl_color(pnl)),
    ])

    breakdown = html.Div([
        html.Span(f"Başlangıç {_money(val.get('initial_capital'))}", style={"color": TEXT_MUTED}),
        html.Span(" · ", style={"color": TEXT_MUTED}),
        html.Span(f"gerçekleşmiş {_signed_money(val.get('realized_pnl'))}",
                  style={"color": _pnl_color(val.get("realized_pnl"))}),
        html.Span(" · ", style={"color": TEXT_MUTED}),
        html.Span(f"gerçekleşmemiş {_signed_money(val.get('unrealized_pnl'))}",
                  style={"color": _pnl_color(val.get("unrealized_pnl"))}),
        html.Span(" · ", style={"color": TEXT_MUTED}),
        html.Span(f"komisyon {_money(val.get('total_commission'))}",
                  style={"color": TEXT_MUTED}),
    ], style={"fontSize": "13px", "marginTop": "4px", "marginBottom": "12px"})

    if not positions:
        table = create_state_block(
            "empty",
            "Açık pozisyon yok — karar alıp 'Uygula' dediğinde burada görünür.",
        )
    else:
        header = dbc.Row([
            dbc.Col(html.Small("Sembol", className="section-title"), width=3),
            dbc.Col(html.Small("Adet", className="section-title"), width=1),
            dbc.Col(html.Small("Maliyet", className="section-title"), width=2),
            dbc.Col(html.Small("Fiyat", className="section-title"), width=2),
            dbc.Col(html.Small("Değer", className="section-title"), width=2),
            dbc.Col(html.Small("Kâr/Zarar", className="section-title"), width=2),
        ])
        rows = [header]
        for p in positions:
            price_text = _money(p.get("price"))
            if not p.get("price_available", True):
                # Fiyati cekilemeyen sembol maliyetiyle degerlendi; isaretlenmezse
                # "hic degismemis" gibi okunur.
                price_text += " *"
            rows.append(dbc.Row([
                dbc.Col(html.Span(p.get("symbol", "—"), style={"color": TEXT}), width=3),
                dbc.Col(html.Span(str(p.get("shares", 0)), style={"color": TEXT}), width=1),
                dbc.Col(html.Span(_money(p.get("avg_cost")), style={"color": TEXT_MUTED}), width=2),
                dbc.Col(html.Span(price_text, style={"color": TEXT}), width=2),
                dbc.Col(html.Span(_money(p.get("value")), style={"color": TEXT}), width=2),
                dbc.Col(html.Span(
                    f"{_signed_money(p.get('unrealized_pnl'))} "
                    f"({_signed_pct(p.get('unrealized_pnl_pct'))})",
                    style={"color": _pnl_color(p.get("unrealized_pnl"))}), width=2),
            ], className="py-1"))
        table = html.Div(rows)

    children = [summary, breakdown, table]
    if val.get("missing_prices"):
        children.append(html.Div(
            f"* Fiyatı alınamayan sembol maliyetiyle değerlendi: "
            f"{', '.join(val['missing_prices'])}",
            style={"color": TEXT_MUTED, "fontSize": "12px", "marginTop": "8px"},
        ))
    return html.Div(children), asof_text


def _render_decision_table(result):
    decisions = result.get("decisions", result.get("trades", []))
    if not decisions:
        return create_state_block("empty", "Karar yok.")

    header = dbc.Row([
        dbc.Col(html.Small("Sembol", className="section-title"), width=2),
        dbc.Col(html.Small("İşlem", className="section-title"), width=2),
        dbc.Col(html.Small("Adet", className="section-title"), width=1),
        dbc.Col(html.Small("Fiyat", className="section-title"), width=2),
        dbc.Col(html.Small("Toplam", className="section-title"), width=2),
        dbc.Col(html.Small("Sebep", className="section-title"), width=3),
    ])
    rows = [header]
    for d in decisions:
        action = str(d.get("action", d.get("type", "—"))).upper()
        is_buy = "BUY" in action or "AL" == action
        is_sell = "SELL" in action or "SAT" == action
        color = GREEN if is_buy else RED if is_sell else TEXT_MUTED
        # Backend dondurur: cost (BUY), revenue (SELL); 0 ise diger taraf.
        total_val = d.get("total", d.get("amount"))
        if total_val is None:
            total_val = d.get("cost", 0) if is_buy else d.get("revenue", 0) if is_sell else 0
        shares_val = d.get("quantity", d.get("shares", 0))
        rows.append(dbc.Row([
            dbc.Col(html.Span(d.get("symbol", "—"), className="card-title-sm"), width=2),
            dbc.Col(dbc.Badge(action, style={"backgroundColor": color}, pill=True), width=2),
            dbc.Col(html.Span(str(shares_val), style={"color": TEXT}), width=1),
            dbc.Col(html.Span(F.money(d.get('price', 0)), style={"color": TEXT}), width=2),
            dbc.Col(html.Span(F.money(total_val), style={"color": TEXT}), width=2),
            dbc.Col(html.Span(d.get("reason", ""), style={"color": TEXT_MUTED, "fontSize": "12px"}), width=3),
        ], className="py-2 border-bottom"))
    return html.Div(rows)


def _render_summary_cards(result):
    """Backend response field names: decisions[].cost / .revenue / .executed; summary.daily_return_pct."""
    decisions = result.get("decisions", result.get("trades", []))
    total_buy = 0.0
    total_sell = 0.0
    n_executed = 0
    for d in decisions:
        if not d.get("executed", False):
            continue
        action = str(d.get("action", "")).upper()
        if "BUY" in action or action == "AL":
            total_buy += float(d.get("cost", d.get("total", 0)) or 0)
            n_executed += 1
        elif "SELL" in action or action == "SAT":
            total_sell += float(d.get("revenue", d.get("total", 0)) or 0)
            n_executed += 1

    # API zaten net_change vs. donerse onlari kullan (custom override icin).
    total_buy = result.get("total_buy_amount") or total_buy
    total_sell = result.get("total_sell_amount") or total_sell
    net = result.get("net_change")
    if net is None:
        net = total_sell - total_buy  # nakit akisi: satistan giren - alima cikan

    # Negatif = nakit cikisi (alim agirligi), pozitif = nakit girisi (satis
    # agirligi). Renkle ayirt et, sifirken notr goster.
    if net > 0:
        net_color, net_prefix = GREEN, "+"
    elif net < 0:
        net_color, net_prefix = RED, ""
    else:
        net_color, net_prefix = BLUE, ""

    cards = dbc.Row([
        dbc.Col(_mini_card("Al Toplam", F.money(total_buy), GREEN), xs=6, md=3, className="mb-3"),
        dbc.Col(_mini_card("Sat Toplam", F.money(total_sell), RED), xs=6, md=3, className="mb-3"),
        dbc.Col(_mini_card("Net Nakit Akışı", F.signed_money(net), net_color), xs=6, md=3, className="mb-3"),
        dbc.Col(_mini_card("İşlem Sayısı", str(n_executed), PURPLE), xs=6, md=3, className="mb-3"),
    ])
    # Faz 11 S7 (K13 + K-F11-5): canli gozlem uyarilari ve yurutme zamani notu
    warns = list((result.get("summary") or {}).get("observation_warnings") or [])
    notes = [html.Li(w) for w in warns] + [html.Li(
        "Uygula: işlemler kararın kapanışından değil, ERTESİ SEANSIN AÇILIŞ fiyatıyla yapılır (simülasyon "
        "defteriyle aynı yürütme zamanı). Tutarlar açılış fiyatına göre değişebilir.")]
    return html.Div([cards, dbc.Alert(html.Ul(notes, className="mb-0 small"),
                                      color="warning" if warns else "secondary", className="py-2")])


def _mini_card(title, value, color):
    return dbc.Card(dbc.CardBody([
        html.Small(title, style={"color": TEXT_MUTED, "fontSize": "11px", "textTransform": "uppercase"}),
        html.Div(value, style={"color": color, "fontWeight": "700", "fontSize": "20px"}),
    ]))


def _build_portfolio_chart(history):
    fig = go.Figure()
    records = []
    if isinstance(history, dict):
        records = history.get("history", [])
    elif isinstance(history, list):
        records = history

    if records:
        dates = [r.get("date", str(i)) for i, r in enumerate(records)]
        values = [r.get("value", r.get("portfolio_value", 0)) for r in records]
        fig.add_trace(go.Scatter(
            x=dates, y=values, mode="lines",
            fill="tozeroy",
            fillcolor=plot_rgba("blue", 0.12),
            line={"color": plot_palette()["blue"], "width": 2},
            hovertemplate="<b>%{x}</b><br>%{y:,.0f} TL<extra></extra>",
        ))
    else:
        return _empty_history()

    apply_theme_template(fig)
    fig.update_layout(showlegend=False, height=280, separators=",.")
    return fig
