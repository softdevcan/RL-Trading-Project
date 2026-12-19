"""
Veri sayfası (Faz 11 §3.17 yeniden düzen).

Soru: hangi veri neyi besler, nasıl güncellenir? Sıra:
  1. Kapsam notu: Güncelle yalnız ham piyasa verisini yazar; M8'in dondurulmuş kaynağı ve ileri veri paneli ayrıdır.
  2. Veri haritası (`/trading/data/catalog`): dört grup — ham piyasa (bu sayfa), değerlendirme referans serileri (betik),
     M8 ve ileri veri (dondurulmuş / sunucunun günlük işi), evren — her satırda son tarih, durum, kullanan, güncelleme yolu.
  3. Ham piyasa verisini güncelle: kaynak, hisse, altın seçenekleri, "eğitime hazır mı?" kutusu, tarih aralığı, Güncelle /
     Yeniden indir (yalnız araştırmacı; kurallar data/panel_update.py).
  4. Tüm CSV dosyaları (katlanır; grup sütunlu).
Önceki "Veri Kaynağı Özeti" (haritayla aynı bilgi) ve alttaki "BIST-30 Hisse Listesi" (hisse çipleriyle aynı) kaldırıldı.

API endpoint'leri:
  GET  /api/trading/data/catalog   (harita + ham kaynak durumu, tek istek)
  POST /api/trading/data/update
  GET  /api/trading/data/list

Eski "Veri Üret" düğmesi ve /api/trading/data/generate kaldırıldı (Faz 9 §9.13):
5 sembollü 2018 panelini ham ve göstergeli CSV'nin üzerine yazıyordu. Paneli
tazelemenin yolu "Yeniden İndir (tam)".
"""

import os
from typing import Any
from datetime import date, timedelta

from dash import html, dcc, ctx, no_update
from dash import Input, Output, State
import dash_bootstrap_components as dbc

from dashboard.theme import CARD2, TEXT, TEXT_MUTED, BLUE, RED
from dashboard.components.page_header import create_page_header
from dashboard.components.state_block import create_state_block, error_alert, error_block
from dashboard.auth_context import is_admin
import dashboard.api_client as api
import dashboard.components.fmt as F
from dash.dash_table import DataTable
from dashboard.components.table import TABLE_STYLES, numeric_columns
from app.services.data_catalog import group_of

# BIST-30 sembolleri ve kısa adlar — tek kaynak data/universe/bist30_panel.json (Faz 9 E0, Y11)
from data.bist30_symbols import BIST30_SYMBOLS as _UNIVERSE, STOCK_INFO as _INFO
from data.panel_update import BIST_FETCH_START
BIST30_SYMBOLS = [(s, _INFO.get(s, {}).get('name', s)) for s in _UNIVERSE]

PHASE1_SYMBOLS = ["AKBNK.IS", "THYAO.IS", "TUPRS.IS", "BIMAS.IS", "ASELS.IS"]
ALL_BIST_VALUES = [s for s, _ in BIST30_SYMBOLS]

ALL_SOURCES = [
    {"value": "bist_stocks",  "label": "BIST-30 Hisseleri"},
    {"value": "gold",         "label": "Altın & Döviz"},
    {"value": "macro",        "label": "EVDS + Makro  (Faiz · CPI · PPI · EUR/TRY · BIST-100)"},
    {"value": "fundamental",  "label": "Fundamental  (ROE · ROA · P/E · P/B · D/E)"},
]

# Gold kaynak seçenekleri
GOLD_SOURCES = [
    {"label": "borsapy  (canlidoviz.com — TRY metrikler direkt)", "value": "borsapy"},
    {"label": "yfinance (USD ons direkt, TRY hesaplanmış)",        "value": "yfinance"},
]

# Metrik tanımları: value, label, borsapy_ok
GOLD_METRICS = [
    {"value": "gram_altin_try", "label": "Gram Altın (TRY)",  "borsapy": True},
    {"value": "ons_altin_try",  "label": "Ons Altın (TRY)",   "borsapy": True},
    {"value": "usd_try",        "label": "USD / TRY",          "borsapy": True},
    {"value": "eur_try",        "label": "EUR / TRY",          "borsapy": True},
    {"value": "ons_altin_usd",  "label": "Ons Altın (USD)",   "borsapy": False},
    {"value": "gram_altin_usd", "label": "Gram Altın (USD)",  "borsapy": False},
]

GOLD_DEFAULT_METRICS_BORSAPY  = ["gram_altin_try", "ons_altin_try", "usd_try", "eur_try"]
GOLD_DEFAULT_METRICS_YFINANCE = ["ons_altin_usd", "gram_altin_usd", "usd_try", "eur_try"]

SOURCE_VALUES = [s["value"] for s in ALL_SOURCES]


# ── Layout ─────────────────────────────────────────────────────────────────────

def layout():
    today = date.today()
    admin = is_admin()      # yazma yalnız araştırmacıya; asıl denetim API'de (RequireAdmin)

    return html.Div([
        create_page_header(
            "Veri",
            "Hangi veri neyi besler, nerede durur, nasıl güncellenir.",
            actions=dbc.Button([html.I(className="bi bi-arrow-clockwise me-1"), "Durumu yenile"],
                               id="data-status-refresh-btn", size="sm", color="secondary", outline=True),
        ),
        dbc.Alert([
            html.I(className="bi bi-info-circle me-2"),
            html.Strong("Güncelle düğmesi yalnız ham piyasa verisini yazar. "),
            "M8'in dondurulmuş kaynağı ve ileri veri paneli ayrı tutulur ve bu sayfadan etkilenmez: ileri veri "
            "panelini sunucunun günlük işi her akşam kendisi günceller. Aşağıdaki \"iş günü eksik\" uyarıları "
            "yalnız ilgili satırın verisi içindir.",
        ], color="secondary", className="data-scope-note mb-3"),
        dbc.Card([
            dbc.CardHeader(html.Span("Veri haritası", className="card-title-sm")),
            dbc.CardBody(dcc.Loading(html.Div(id="data-info-panel"), type="dot", color=BLUE)),
        ], className="mb-4"),

        dcc.Store(id="data-status-store"),
        dcc.Store(id="data-earliest-store"),

        # ── Kaynak seçim + durum kartı ─────────────────────────────────────
        dbc.Card([
            dbc.CardHeader(html.Div([
                html.Span("Ham piyasa verisini güncelle", className="card-title-sm"),
                html.Small("Tek ajanlı RL, tahmin hattı ve günlük karar bu dosyaları okur.", className="data-muted"),
            ], className="data-card-head")),
            dbc.CardBody([
                dbc.Row([
                    # Sol: kaynak toggle'ları
                    dbc.Col([
                        dbc.Checklist(
                            id="data-source-checklist",
                            options=[
                                {"label": s["label"], "value": s["value"]}
                                for s in ALL_SOURCES
                            ],
                            value=SOURCE_VALUES,
                            switch=True,
                            inputStyle={"marginRight": "8px"},
                        ),
                    ], md=5),
                    # Sağ: durum badge'leri
                    dbc.Col(
                        html.Div(id="data-source-status-badges"),
                        md=7,
                    ),
                ], className="mb-3"),

                # BIST hisse seçim paneli (bist_stocks seçili olduğunda açılır)
                dbc.Collapse(
                    html.Div([
                        dbc.Row([
                            dbc.Col(
                                html.Span(
                                    "İndirilecek BIST Hisseleri",
                                    className="section-title",
                                ),
                            ),
                            dbc.Col(
                                dbc.Row([
                                    dbc.Col(
                                        html.Small(
                                            id="data-bist-count",
                                            style={"color": TEXT_MUTED},
                                        ),
                                        className="d-flex align-items-center",
                                    ),
                                    dbc.Col(
                                        dbc.ButtonGroup([
                                            dbc.Button(
                                                "Tümü",
                                                id="data-bist-select-all",
                                                size="sm", outline=True, color="secondary",
                                            ),
                                            dbc.Button(
                                                "Phase-1",
                                                id="data-bist-phase1",
                                                size="sm", outline=True, color="secondary",
                                            ),
                                            dbc.Button(
                                                "Temizle",
                                                id="data-bist-clear",
                                                size="sm", outline=True, color="danger",
                                            ),
                                        ]),
                                        width="auto",
                                    ),
                                ], className="align-items-center justify-content-end g-2"),
                                width="auto",
                            ),
                        ], className="align-items-center mb-2"),
                        # Chip-style checklist
                        dbc.Checklist(
                            id="data-bist-symbols",
                            options=[
                                {"label": sym.replace(".IS", ""), "value": sym}
                                for sym, _ in BIST30_SYMBOLS
                            ],
                            value=ALL_BIST_VALUES,
                            inline=True,
                            className="bist-chip-list",
                        ),
                    ], style={
                        "backgroundColor": CARD2,
                        "borderRadius": "6px",
                        "padding": "14px 16px",
                        "marginBottom": "4px",
                    }),
                    id="data-bist-collapse",
                    is_open=True,
                ),

                # Gold seçenekleri paneli (gold seçili olduğunda açılır)
                dbc.Collapse(
                    html.Div([
                        dbc.Row([
                            # Sol: kaynak seçimi
                            dbc.Col([
                                html.Small(
                                    "Veri Kaynağı",
                                    style={"color": TEXT_MUTED, "fontWeight": "600",
                                           "textTransform": "uppercase",
                                           "fontSize": "11px", "letterSpacing": "0.05em",
                                           "display": "block", "marginBottom": "8px"},
                                ),
                                dbc.RadioItems(
                                    id="data-gold-source",
                                    options=list(GOLD_SOURCES),  # type: ignore[arg-type]
                                    value="borsapy",
                                    inputStyle={"marginRight": "6px"},
                                ),
                            ], md=5),
                            # Sağ: metrik seçimi
                            dbc.Col([
                                html.Small(
                                    "Metrikler",
                                    style={"color": TEXT_MUTED, "fontWeight": "600",
                                           "textTransform": "uppercase",
                                           "fontSize": "11px", "letterSpacing": "0.05em",
                                           "display": "block", "marginBottom": "8px"},
                                ),
                                dbc.Checklist(
                                    id="data-gold-metrics",
                                    options=[
                                        {
                                            "label": m["label"],
                                            "value": m["value"],
                                            "disabled": False,
                                        }
                                        for m in GOLD_METRICS
                                    ],
                                    value=GOLD_DEFAULT_METRICS_BORSAPY,
                                    inputStyle={"marginRight": "6px"},
                                ),
                            ], md=7),
                        ]),
                    ], style={
                        "backgroundColor": CARD2,
                        "borderRadius": "6px",
                        "padding": "14px 16px",
                        "marginTop": "8px",
                        "marginBottom": "4px",
                    }),
                    id="data-gold-collapse",
                    is_open=False,
                ),

                html.Div(id="data-readiness", className="mt-3"),

                html.Hr(),

                # Aksiyon butonları + tarih aralığı
                dbc.Row([
                    dbc.Col([
                        html.Label(
                            "Tam İndirme İçin Tarih Aralığı",
                            style={"color": TEXT_MUTED, "fontWeight": "600",
                                   "textTransform": "uppercase",
                                   "fontSize": "11px", "letterSpacing": "0.05em"},
                        ),
                        dcc.DatePickerRange(
                            id="data-date-range",
                            first_day_of_week=1,          # Türkiye: hafta pazartesi başlar (§3.16)
                            start_date=BIST_FETCH_START,
                            end_date=str(today),
                            display_format="YYYY-MM-DD",
                            style={"width": "100%"},
                            className="dark-datepicker",
                        ),
                        dbc.ButtonGroup([
                            dbc.Button("1Y",  id="data-btn-1y",  size="sm", outline=True, color="primary"),
                            dbc.Button("3Y",  id="data-btn-3y",  size="sm", outline=True, color="primary"),
                            dbc.Button("5Y",  id="data-btn-5y",  size="sm", outline=True, color="primary"),
                            dbc.Button(
                                [html.I(className="bi bi-calendar-range me-1"), "En eski (altın, döviz)"],
                                id="data-btn-earliest",
                                size="sm", outline=True, color="info",
                            ),
                        ], className="mt-2"),
                        html.Small(
                            f"Altın ve makro seçilen tarihten iner. BIST hisseleri en geç {BIST_FETCH_START} tarihinden "
                            "iner ve dosyadaki geçmiş kısalmaz: eğitim 2013-06'dan başlayan, öncesinde bir yıllık "
                            "geçmişi olan veri ister.",
                            className="data-muted d-block mt-2"),
                        dcc.Loading(
                            html.Div(id="data-earliest-result", className="mt-2"),
                            type="dot",
                            color=BLUE,
                        ),
                    ], md=5),

                    dbc.Col([
                        html.Label("\u200b", style={"display": "block"}),
                        dbc.Button(
                            [html.I(className="bi bi-cloud-download me-2"),
                             "Güncelle (sadece eksik)"],
                            id="data-incremental-btn",
                            color="success", disabled=not admin,
                            className="w-100 mb-2",
                        ),
                        dbc.Button(
                            [html.I(className="bi bi-arrow-repeat me-2"),
                             "Yeniden İndir (tam)"],
                            id="data-full-btn",
                            color="warning", disabled=not admin,
                            outline=True,
                            className="w-100",
                        ),
                        None if admin else html.Small("Piyasa verisi herkes için ortaktır; yalnız araştırmacı günceller.",
                                                      className="data-muted mt-2"),
                    ], md=4, className="d-flex flex-column justify-content-end"),
                ], className="align-items-end g-3"),

                html.Div(id="data-action-result", className="mt-3"),
            ]),
        ], className="mb-4"),

        # ── Tum CSV dosyalari (katlanir) ──────────────────────────────────────
        html.Details([
            html.Summary("Tüm CSV dosyaları (klasör, grup, boyut)", className="data-files-sum"),
            dbc.Card(dbc.CardBody(html.Div(id="data-list-panel")), className="mt-2"),
        ], className="data-files mb-4"),
    ])


# ── Callbacks ─────────────────────────────────────────────────────────────────

def register_callbacks(app):

    # Tarih hızlı seçim
    @app.callback(
        [Output("data-date-range", "start_date"), Output("data-date-range", "end_date")],
        [
            Input("data-btn-1y", "n_clicks"),
            Input("data-btn-3y", "n_clicks"),
            Input("data-btn-5y", "n_clicks"),
        ],
        prevent_initial_call=True,
    )
    def quick_select(y1, y3, y5):
        today = date.today()
        btn = ctx.triggered_id
        if btn == "data-btn-1y":
            start = today - timedelta(days=365)
        elif btn == "data-btn-3y":
            start = today - timedelta(days=3 * 365)
        else:
            start = today - timedelta(days=5 * 365)
        return str(start), str(today)

    # En eski tarih sorgulama
    @app.callback(
        [
            Output("data-earliest-store",  "data"),
            Output("data-earliest-result", "children"),
            Output("data-date-range",      "start_date", allow_duplicate=True),
        ],
        Input("data-btn-earliest", "n_clicks"),
        State("data-gold-source", "value"),
        prevent_initial_call=True,
    )
    def fetch_earliest(n, gold_source):
        if not n:
            return None, "", ""

        source = gold_source or "borsapy"
        r = api.get_earliest_date(source=source)
        if not r.ok:
            return None, error_alert(r, "En eski tarih alınamadı", dismissable=True, className="py-1 mb-0"), no_update
        result = r.data
        if not result.get("earliest"):
            return None, dbc.Alert(
                "Kaynak hiçbir metrik için başlangıç tarihi bildirmedi.",
                color="warning", dismissable=True, className="py-1 mb-0",
            ), no_update

        earliest   = result["earliest"]
        per_metric = result.get("per_metric", {})

        # Metrik detay satırları
        rows = []
        for metric, dt in per_metric.items():
            is_error = dt.startswith("hata")
            rows.append(
                html.Span([
                    html.Small(metric, style={"color": TEXT_MUTED, "marginRight": "6px"}),
                    dbc.Badge(
                        dt,
                        color="danger" if is_error else "secondary",
                        pill=True,
                        style={"fontSize": "11px"},
                    ),
                ], style={"marginRight": "12px", "display": "inline-block",
                          "marginBottom": "4px"}),
            )

        # BIST'in kendi tabani var: 2005 oncesi yfinance verisi TL/YTL
        # denominasyonu yuzunden negatif fiyat iceriyor, cekme aninda oraya
        # cekiliyor. Altin/makro secilen tarihten baslamaya devam eder.
        bist_min = result.get("bist_min_start")
        bist_note = []
        if bist_min and earliest < bist_min:
            bist_note = [html.Div([
                html.Small("BIST verisi ", style={"color": TEXT_MUTED}),
                dbc.Badge(bist_min, color="warning", pill=True,
                          style={"fontSize": "11px", "fontWeight": "600"}),
                html.Small(
                    " tarihinden başlar (öncesi bozuk: TL/YTL denominasyonu). "
                    "Altın ve makro seçilen tarihten başlar.",
                    style={"color": TEXT_MUTED, "marginLeft": "6px"},
                ),
            ], className="mb-1")]

        info = html.Div([
            html.Div([
                html.Small(
                    f"Altın ve döviz için en eski tarih ({source}): ",
                    style={"color": TEXT_MUTED},
                ),
                dbc.Badge(earliest, color="info", pill=True,
                          style={"fontSize": "12px", "fontWeight": "600"}),
                html.Small(
                    " → başlangıç tarihine ayarlandı",
                    style={"color": TEXT_MUTED, "marginLeft": "6px"},
                ),
            ], className="mb-1"),
            *bist_note,
            html.Div(rows),
        ])

        return result, info, earliest

    # BIST collapse açma/kapama
    @app.callback(
        Output("data-bist-collapse", "is_open"),
        Input("data-source-checklist", "value"),
        prevent_initial_call=False,
    )
    def toggle_bist_collapse(selected):
        return "bist_stocks" in (selected or [])

    # Gold collapse açma/kapama
    @app.callback(
        Output("data-gold-collapse", "is_open"),
        Input("data-source-checklist", "value"),
        prevent_initial_call=False,
    )
    def toggle_gold_collapse(selected):
        return "gold" in (selected or [])

    # Gold kaynak değişince: metrikleri güncelle (disabled + default değerler)
    @app.callback(
        [
            Output("data-gold-metrics", "options"),
            Output("data-gold-metrics", "value"),
        ],
        Input("data-gold-source", "value"),
        prevent_initial_call=False,
    )
    def update_gold_metric_options(source):
        is_borsapy = source == "borsapy"
        options = [
            {
                "label": m["label"] + ("" if m["borsapy"] or not is_borsapy else "  (sadece yfinance)"),
                "value": m["value"],
                "disabled": is_borsapy and not m["borsapy"],
            }
            for m in GOLD_METRICS
        ]
        default = GOLD_DEFAULT_METRICS_BORSAPY if is_borsapy else GOLD_DEFAULT_METRICS_YFINANCE
        return options, default

    # BIST hisse sayacı
    @app.callback(
        Output("data-bist-count", "children"),
        Input("data-bist-symbols", "value"),
        prevent_initial_call=False,
    )
    def update_bist_count(selected):
        n = len(selected) if selected else 0
        total = len(BIST30_SYMBOLS)
        return f"{n} / {total} seçili"

    # BIST hızlı seçim butonları
    @app.callback(
        Output("data-bist-symbols", "value"),
        [
            Input("data-bist-select-all", "n_clicks"),
            Input("data-bist-phase1", "n_clicks"),
            Input("data-bist-clear", "n_clicks"),
        ],
        prevent_initial_call=True,
    )
    def bist_quick_select(all_n, phase1_n, clear_n):
        btn = ctx.triggered_id
        if btn == "data-bist-select-all":
            return ALL_BIST_VALUES
        if btn == "data-bist-phase1":
            return PHASE1_SYMBOLS
        return []

    # Durum yenileme
    @app.callback(
        [
            Output("data-status-store", "data"),
            Output("data-source-status-badges", "children"),
            Output("data-source-checklist", "value"),
            Output("data-list-panel", "children"),
            Output("data-info-panel", "children"),
            Output("data-readiness", "children"),
        ],
        Input("data-status-refresh-btn", "n_clicks"),
        Input("data-action-result", "children"),      # güncelleme bitince durum da yenilenir
        prevent_initial_call=False,
    )
    def refresh_status(_n, _result):
        listed = api.get_data_list()
        datasets = (_render_dataset_list(listed.data) if listed.ok
                    else error_block(listed, "Dosya listesi alınamadı"))
        r = api.get_data_catalog()
        if not r.ok:      # kaynak secimi ve onceki durum korunur; hazirlik kutusu "hazir" ya da "bos" demez
            return (no_update, error_block(r, "Durum alınamadı"), no_update, datasets,
                    error_block(r, "Veri haritası alınamadı"), error_alert(r, "Hazırlık denetimi yapılamadı"))
        catalog = r.data
        source_status = catalog.get("status", {})

        default_checked = [
            s["value"]
            for s in ALL_SOURCES
            if source_status.get(s["value"], {}).get("exists", False)
            and not source_status.get(s["value"], {}).get("error")
        ]

        return (
            source_status,
            _render_status_badges(source_status),
            no_update if ctx.triggered_id == "data-action-result" else (default_checked or SOURCE_VALUES),
            datasets,
            render_catalog(catalog),
            render_readiness((source_status.get("bist_stocks") or {}).get("readiness")),
        )

    # Incremental güncelleme
    @app.callback(
        Output("data-action-result", "children"),
        Input("data-incremental-btn", "n_clicks"),
        [
            State("data-source-checklist", "value"),
            State("data-bist-symbols", "value"),
            State("data-gold-source", "value"),
            State("data-gold-metrics", "value"),
        ],
        prevent_initial_call=True,
    )
    def incremental_update(n, selected, bist_symbols, gold_source, gold_metrics):
        if not n:
            return ""
        if not selected:
            return dbc.Alert(
                "Lütfen en az bir kaynak seçin.", color="warning", dismissable=True,
            )
        payload = {"sources": selected, "mode": "incremental"}
        if "bist_stocks" in selected and bist_symbols:
            payload["symbols"] = bist_symbols
        if "gold" in selected:
            payload["gold_source"] = gold_source or "borsapy"
            payload["gold_metrics"] = gold_metrics or GOLD_DEFAULT_METRICS_BORSAPY
        result = api.update_data(payload)
        return _render_update_result(result)

    # Tam indirme
    @app.callback(
        Output("data-action-result", "children", allow_duplicate=True),
        Input("data-full-btn", "n_clicks"),
        [
            State("data-source-checklist", "value"),
            State("data-bist-symbols", "value"),
            State("data-date-range", "start_date"),
            State("data-gold-source", "value"),
            State("data-gold-metrics", "value"),
        ],
        prevent_initial_call=True,
    )
    def full_download(n, selected, bist_symbols, start, gold_source, gold_metrics):
        if not n:
            return ""
        if not selected:
            return dbc.Alert(
                "Lütfen en az bir kaynak seçin.", color="warning", dismissable=True,
            )
        payload = {"sources": selected, "mode": "full", "start_date": start}
        if "bist_stocks" in selected and bist_symbols:
            payload["symbols"] = bist_symbols
        if "gold" in selected:
            payload["gold_source"] = gold_source or "borsapy"
            payload["gold_metrics"] = gold_metrics or GOLD_DEFAULT_METRICS_BORSAPY
        result = api.update_data(payload)
        return _render_update_result(result)


# ── Render yardımcıları ────────────────────────────────────────────────────────

GROUP_ICON = {"ham": "bi bi-cloud-download", "referans": "bi bi-rulers", "m8": "bi bi-lock", "evren": "bi bi-diagram-3"}


def _is_command(text: str) -> bool:
    return text.startswith(("python ", "Komut yok"))


def render_catalog(cat: dict) -> Any:
    """Veri haritası: grup başlığı + açıklama + satır tablosu (saf: katalog sözlüğü -> bileşen)."""
    rows = (cat or {}).get("rows") or []
    if not rows:
        return create_state_block("empty", "Veri haritası boş.")
    out = []
    for g in cat.get("groups", []):
        grows = [r for r in rows if r["group"] == g["key"]]
        if not grows:
            continue
        body = []
        for r in grows:
            upd = r.get("update") or "—"
            body.append(html.Tr([
                html.Td([html.Div(r["name"], className="data-map-name"),
                         html.Div(" · ".join(x for x in (r.get("path"), r.get("source")) if x), className="data-map-sub")]),
                html.Td(r.get("last_date") or "—", className="data-map-date"),
                html.Td(dbc.Badge(r.get("state") or "—", color=r.get("tone") or "secondary", className="data-map-badge")),
                html.Td(r.get("used_by") or "—", className="data-map-used"),
                html.Td(html.Code(upd) if _is_command(upd) else upd, className="data-map-upd"),
            ]))
        out.append(html.Div([
            html.Div([html.I(className=f"{GROUP_ICON.get(g['key'], 'bi bi-folder')} me-2"),
                      html.Span(g["title"], className="data-map-title")], className="data-map-head"),
            html.P(g["note"], className="data-muted mb-2"),
            html.Div(html.Table([
                html.Thead(html.Tr([html.Th("Veri"), html.Th("Son tarih"), html.Th("Durum"), html.Th("Kullanan"),
                                    html.Th("Nasıl güncellenir")])),
                html.Tbody(body),
            ], className="data-map-table"), className="data-map-scroll"),
        ], className="data-map-group"))
    backups = cat.get("backups") or []
    if backups:
        out.append(html.P([html.I(className="bi bi-archive me-2"),
                           f"Yedekler (data/bist): {', '.join(backups)}. Elle alınmış eski panel kopyaları; "
                           "backup_2026-07-27'yi R1 ölçüm betikleri karşılaştırma için okur, silmeyin."],
                          className="data-muted mb-0"))
    return html.Div(out)


def _render_status_badges(source_status: dict) -> Any:
    """Her kaynak için durum badge'i döndür (checklist satırlarıyla hizalı)."""
    if not source_status:
        return html.P(
            "Kaynak durumu yok.",
            style={"color": TEXT_MUTED, "fontSize": "13px"},
        )

    rows = []
    for src in ALL_SOURCES:
        key = src["value"]
        info = source_status.get(key, {})
        exists = info.get("exists", False)
        error = info.get("error")

        # Gold uses 'files' list — aggregate
        if key == "gold" and exists:
            gold_files = info.get("files", [])
            last_dates = [f["last_date"] for f in gold_files if f.get("last_date")]
            last_date = max(last_dates) if last_dates else None
            missings = [f["missing_days"] for f in gold_files if f.get("missing_days") is not None]
            missing = min(missings) if missings else None
        else:
            last_date = info.get("last_date")
            missing = info.get("missing_days")

        # Fundamental verisi tarihsiz snapshot
        if key == "fundamental":
            symbols_f = info.get("symbols", [])
            if error:
                badge = dbc.Badge(f"Hata: {str(error)[:40]}", color="danger", pill=True)
            elif not exists:
                badge = dbc.Badge("Veri yok", color="secondary", pill=True)
            else:
                badge = dbc.Badge(f"Snapshot · {len(symbols_f)} hisse", color="info", pill=True)
        elif error:
            badge = dbc.Badge(f"Hata: {str(error)[:40]}", color="danger", pill=True)
        elif not exists or last_date is None:
            badge = dbc.Badge("Veri yok", color="secondary", pill=True)
        elif missing == 0:
            badge = dbc.Badge("Güncel ✓", color="success", pill=True)
        else:
            badge = dbc.Badge(
                f"Son: {last_date}  ·  {missing} iş günü eksik",
                color="warning", pill=True,
            )

        rows.append(html.Div(badge, style={"marginBottom": "14px", "paddingTop": "2px"}))

    return html.Div(rows)



def render_readiness(r: dict | None) -> Any:
    """"Hisse verisi RL/MARL eğitimine hazır mı?" kutusu (saf: sunucunun denetim sözlüğü -> bileşen)."""
    if not r:
        return None
    warnings = r.get("warnings") or []
    if r.get("ready"):
        return dbc.Alert([
            html.I(className="bi bi-check-circle me-2"), html.Strong("Hisse verisi RL/MARL eğitimine hazır. "),
            f"{r.get('symbols')} hisse {r.get('window_start')} tarihinden beri aynı son güne kadar dolu.",
            *[html.Div(w, className="data-muted") for w in warnings],
        ], color="success", className="mb-0 py-2")
    return dbc.Alert([
        html.I(className="bi bi-exclamation-triangle me-2"), html.Strong("Hisse verisi RL/MARL eğitimine hazır değil."),
        html.Ul([html.Li(x) for x in (r.get("problems") or []) + warnings], className="mb-1 mt-1"),
        html.Small("Eksik gün ve eksik hisse için \"Güncelle\", geç başlayan ya da boşluklu hisse için "
                   "\"Yeniden İndir\" kullanın."),
    ], color="warning", className="mb-0 py-2")


def _bist_issues(res: dict) -> list[str]:
    """Hisse güncellemesinde "tamamlandı" demeden önce söylenmesi gerekenler."""
    short = lambda xs: ", ".join(str(x).replace(".IS", "") for x in xs)   # noqa: E731
    out = []
    if res.get("no_data"):
        out.append(f"Yeni satır gelmeyen {len(res['no_data'])} hisse (tatil ya da kaynak hatası): {short(res['no_data'])}")
    kept = {s: why for s, why in (res.get("kept") or {}).items() if why != "istenmedi"}
    if kept:
        out.append("Eski verisi korunan hisseler: " + "; ".join(f"{short([s])} ({why})" for s, why in kept.items()))
    if res.get("lagging"):
        out.append(f"Panelin son gününden geride kalan {len(res['lagging'])} hisse: {short(res['lagging'])}")
    if res.get("indicator_error"):
        out.append(f"Göstergeli panel yazılamadı, eski hâli duruyor: {res['indicator_error']}")
    return out


def _render_update_result(r: api.Result) -> Any:
    if not r.ok:
        return error_alert(r, "Güncelleme başarısız", dismissable=True, className="")
    result = r.data
    results = result.get("results", {})
    lines = []
    issues = _bist_issues(results.get("bist_stocks") or {})
    failed = bool(issues) or any("error" in r or r.get("data_quality") for r in results.values())
    for src_key, res in results.items():
        src_label = next(
            (s["label"] for s in ALL_SOURCES if s["value"] == src_key),
            {"risk_free": "Risksiz faiz (EVDS)"}.get(src_key, src_key),
        )
        if "error" in res:
            lines.append(html.Li(
                [html.Strong(src_label), f": Hata — {res['error']}"],
                style={"color": RED},
            ))
        elif res.get("mode") == "skip":
            lines.append(html.Li([html.Strong(src_label), ": Zaten güncel.",
                                  *([html.Ul([html.Li(x) for x in issues])] if src_key == "bist_stocks" and issues else [])]))
        else:
            new_rows = res.get("new_rows", res.get("rows", "?"))
            total = res.get("total_rows", "?")
            fetch_from = res.get("fetch_from", "")
            period = f" ({fetch_from} → bugün)" if fetch_from else ""
            if isinstance(new_rows, int) and isinstance(total, int):
                msg = f": +{new_rows:,} yeni satır{period}  ·  toplam {total:,} satır"
            else:
                msg = ": tamamlandı"
            # Faz 9 B2: EVDS cekilemeyip yedek deger yazildiysa sessiz kalma
            dq = res.get("data_quality") or {}
            if dq:
                lines.append(html.Li(
                    [html.Strong(src_label), msg,
                     f" — UYARI: yedek değer kullanıldı ({', '.join(f'{k}: {v}' for k, v in dq.items())})"],
                    style={"color": RED},
                ))
                continue
            if src_key == "bist_stocks" and "updated" in res:
                msg += f"  ·  {len(res['updated'])} hisse güncellendi"
                if res.get("rebased"):
                    msg += (f", {len(res['rebased'])} hissenin geçmişi temettü ya da bölünme nedeniyle baştan indirildi ("
                            + ", ".join(s.replace(".IS", "") for s in res["rebased"]) + ")")
                if res.get("start_used"):
                    msg += f", başlangıç {res['start_used']}"
            lines.append(html.Li([html.Strong(src_label), msg,
                                  *([html.Ul([html.Li(x) for x in issues])] if src_key == "bist_stocks" and issues else [])]))

    return dbc.Alert(
        [
            html.I(className=f"bi {'bi-exclamation-triangle' if failed else 'bi-check-circle'} me-2"),
            html.Strong("Güncelleme bitti, ama eksikler var" if failed else "Güncelleme tamamlandı"),
            html.Ul(lines, className="mb-0 mt-1"),
        ],
        color="warning" if failed else "success", dismissable=True,
    )


def _render_dataset_list(datasets: list) -> Any:
    """Mevcut CSV dosyalari: klasor + ad + boyut + degisiklik, aranabilir/siralanabilir, sayfali tablo.

    Faz 11 §3.15: onceki hali `data/**/*.csv`'nin tamamini (ileri veri onbellegi dahil yuzlerce dosya) alt alta
    yaziyordu; sayfa ~15.000 piksel uzuyordu ve ayni ad (raw_stock_data.csv) farkli klasorlerde ayirt edilemiyordu.
    """
    if not datasets:
        return create_state_block("empty", "Kayıtlı veri seti yok.")
    rows = []
    for ds in datasets:
        path = str(ds.get("filepath") or ds.get("filename") or "")
        folder = os.path.dirname(os.path.relpath(path, "data")) if path else ""
        size = ds.get("size_mb", ds.get("size"))
        rows.append({
            "klasor": (folder or ".").replace(os.sep, "/"),
            "grup": group_of(path),
            "dosya": ds.get("name", ds.get("filename", "—")),
            "boyut": F.num(size, 2) + " MB" if isinstance(size, (int, float)) else str(size or "—"),
            "boyut_mb": size if isinstance(size, (int, float)) else 0,
            "tarih": str(ds.get("modified_at", ds.get("modified", ds.get("created", "—"))))[:16].replace("T", " "),
        })
    rows.sort(key=lambda r: r["tarih"], reverse=True)
    n_dirs = len({r["klasor"] for r in rows})
    total = sum(r["boyut_mb"] for r in rows)
    return html.Div([
        html.P(f"{len(rows)} dosya · {n_dirs} klasör · toplam {F.num(total, 1)} MB. Sütun başlığından sıralayın; "
               "başlığın altındaki kutuya yazarak süzün (örneğin grupta ham).",
               style={"color": TEXT_MUTED, "fontSize": "12px", "marginBottom": "8px"}),
        DataTable(
            columns=[{"name": "Grup", "id": "grup"}, {"name": "Klasör", "id": "klasor"}, {"name": "Dosya", "id": "dosya"},
                     {"name": "Boyut", "id": "boyut"}, {"name": "Değişiklik", "id": "tarih"}],
            data=rows, page_size=12, sort_action="native", filter_action="native",
            filter_options={"case": "insensitive", "placeholder_text": "süz..."},
            **TABLE_STYLES, style_cell_conditional=numeric_columns("boyut"),
        ),
    ])


