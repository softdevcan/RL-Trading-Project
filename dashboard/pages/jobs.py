"""
İşler (Faz 12 E; B3 §4 adım 8): tek iş merkezi. Yalnız araştırmacı.

Günlük ileri test işinin (M8, ardından M9) durumu ve geçmişi, elle başlatma, veri güncellemesinin ilerlemesi (U20) ve
geçmişi. Veri `GET /api/jobs`'tan tek istekte (`app/services/jobs.py`). Sayfa açılışta durumu sorar: iş sürerken sayfadan
çıkılıp dönülse de ilerleme görünür. Yoklama iş sürerken 5 sn, değilse 60 sn.
"""
from __future__ import annotations

from datetime import datetime

import dash_bootstrap_components as dbc
from dash import Input, Output, dcc, html, no_update

import dashboard.api_client as api
from dashboard.components.fmt import TRT, d_short, dt_trt
from dashboard.components.forward_view import RUN_STATUS, job_alerts, margin_state, run_time
from dashboard.components.metric_card import create_metric_card
from dashboard.components.page_header import create_page_header
from dashboard.components.state_block import create_state_block, error_alert, error_block
from dashboard.pages.data import ALL_SOURCES

FAST, SLOW = 5_000, 60_000
SHOWN = 10                          # ilk bakışta; kalanı "Daha eski" altında
SOURCES = {**{s["value"]: s["label"].split("  (")[0] for s in ALL_SOURCES}, "risk_free": "Risksiz faiz"}
STATUS_CLASS = {"yazildi": "sim-pos", "hata": "sim-neg", "panel_hatasi": "sim-neg"}


def _dur(sec) -> str:
    if sec is None:
        return "—"
    sec = int(round(sec))
    return f"{sec} sn" if sec < 60 else f"{sec // 60} dk {sec % 60} sn"


def _table(head: tuple, rows: list, empty: str) -> html.Div:
    """Son `SHOWN` kayıt açık, kalanı katlanır; sütun genişlikleri iki tabloda aynı."""
    if not rows:
        return html.P(empty, className="home-muted mb-0")
    thead = html.Thead(html.Tr([html.Th(h) for h in head]))
    mk = lambda rs: html.Div(html.Table([thead, html.Tbody(rs)], className="home-table job-table"), className="pf-scroll")  # noqa: E731
    out = [mk(rows[:SHOWN])]
    if len(rows) > SHOWN:
        out.append(html.Details([html.Summary(f"Daha eski {len(rows) - SHOWN} kayıt"), mk(rows[SHOWN:])], className="job-older"))
    return html.Div(out)


def run_table(runs: list, empty: str) -> html.Div:
    """Saf: `jobs.run_row` satırları -> tablo."""
    rows = []
    for r in runs:
        days = r["new_dates"]
        new = "—" if not days else ", ".join(d_short(d) for d in days) if len(days) <= 3 else f"{len(days)} gün"
        rows.append(html.Tr([
            html.Td(run_time(r) or "—"),
            html.Td(RUN_STATUS.get(r["status"], r["status"] or "—"), className=STATUS_CLASS.get(r["status"], "")),
            html.Td(new), html.Td("—" if r["n_sessions"] is None else str(r["n_sessions"])), html.Td(_dur(r["seconds"])),
            html.Td("; ".join(r["notes"]) or "—"),
        ]))
    return _table(("Bitiş", "Sonuç", "Yazılan gün", "Toplam seans", "Süre", "Not"), rows, empty)


def update_progress(u: dict | None):
    """Saf: süren veri güncellemesi, kaynak kaynak."""
    if not u:
        return None
    items = []
    for s in u["sources"]:
        icon, text, cls = (("bi bi-check-circle-fill", "bitti", "pf-step-tamam") if s in u["done"] else
                           ("bi bi-arrow-repeat", "indiriliyor", "pf-step-sirada") if s == u["current"] else
                           ("bi bi-circle", "sırada", ""))
        items.append(html.Li([html.I(className=icon), html.Span(SOURCES.get(s, s), className="pf-step-text"),
                              html.Span(text, className="home-muted")], className=f"pf-step {cls}"))
    kind = "Eksik günler" if u["mode"] == "incremental" else "Tam indirme"
    return html.Div([html.Div(f"Güncelleme sürüyor · {kind} · başlangıç {dt_trt(u['started'])}", className="job-now"),
                     html.Ul(items, className="pf-steps")], className="mb-3")


def update_table(runs: list) -> html.Div:
    rows = []
    for r in runs:
        res = r.get("results") or {}
        notes = [f"{SOURCES.get(s, s)}: {x['text']}" for s, x in res.items()] + ([r["error"]] if r.get("error") else [])
        done = "tamamlandı" if r["ok"] else "hata" if r.get("error") else "eksikle bitti"
        rows.append(html.Tr([
            html.Td(dt_trt(r["finished"])), html.Td(done, className="sim-pos" if r["ok"] else "sim-neg"),
            html.Td("eksik günler" if r.get("mode") == "incremental" else "tam"), html.Td(_dur(r.get("seconds"))),
            html.Td(r.get("by") or "—"), html.Td([html.Div(n) for n in notes] or "—"),
        ]))
    return _table(("Bitiş", "Sonuç", "Tür", "Süre", "Başlatan", "Kaynaklar"), rows,
                  "Henüz kayıt yok. Güncellemeler 2.41.0 sürümünden itibaren kaydediliyor.")


def cards(fwd: dict, now: datetime) -> list:
    """Saf: günlük iş, zamanlayıcı ve marj denetimi."""
    last = (fwd["runs"]["m8"] or [{}])[0]
    on = bool(fwd.get("scheduler"))
    m_state, m_value, m_text = margin_state(fwd.get("margin"), now.date())
    tone = {"bad": "loss", "warn": "warn"}
    items = [
        ("Günlük iş", "Çalışıyor" if fwd["running"] else RUN_STATUS.get(last.get("status"), last.get("status") or "Kayıt yok").capitalize(),
         "Birkaç dakika sürebilir" if fwd["running"] else run_time(last) or "Henüz çalışmadı", "loss" if last.get("status") == "hata" else "neutral",
         "bi bi-calendar-check"),
        ("Zamanlayıcı", "Açık" if on else "Kapalı",
         f"İş günleri {fwd['cutoff_hour_trt']}:00 TRT'den sonra · bugün {fwd['attempts_today']} deneme" if on
         else "Bu sunucuda iş yalnız elle başlatılır", "neutral" if on else "warn", "bi bi-clock"),
        ("Fiyat marjı denetimi", m_value, m_text, tone.get(m_state, "neutral"), "bi bi-shield-check"),
    ]
    return [dbc.Col(create_metric_card(title, value, sub, tone=t, icon=ic), md=4, className="mb-3") for title, value, sub, t, ic in items]


def layout():
    return html.Div([
        dcc.Interval(id="jobs-interval", interval=SLOW, n_intervals=0),
        dcc.Store(id="jobs-kick"),
        create_page_header("İşler", "Günlük ileri test işi ve piyasa verisi güncellemeleri: durum ve geçmiş",
                           actions=dbc.Button([html.I(className="bi bi-play-circle me-2"), "Şimdi çalıştır"], id="jobs-run-btn",
                                              color="primary", size="sm", title="Günlük ileri test işini şimdi başlatır")),
        html.Div(id="jobs-run-msg", className="mb-2"),
        html.Div(id="jobs-alerts"),
        dbc.Row(id="jobs-cards", className="g-3"),
        dbc.Card([
            dbc.CardHeader(html.Span("Günlük ileri test işi", className="card-title-sm")),
            dbc.CardBody(create_state_block("loading"), id="jobs-forward"),
        ], className="mb-4"),
        dbc.Card([
            dbc.CardHeader(html.Div([html.Span("Piyasa verisi güncellemeleri", className="card-title-sm"),
                                     html.A("Veri sayfasından başlatılır", href="/dash/data", className="pf-link small")],
                                    className="home-card-head")),
            dbc.CardBody(create_state_block("loading"), id="jobs-data"),
        ]),
    ])


def register_callbacks(app):
    @app.callback(Output("jobs-run-msg", "children"), Output("jobs-kick", "data"), Input("jobs-run-btn", "n_clicks"),
                  prevent_initial_call=True)
    def run_now(n):
        if not n:
            return no_update, no_update
        r = api.run_marl_forward()
        if not r.ok:
            return error_alert(r, "İş başlatılamadı"), n
        msg = "İş başlatıldı; ilerleme aşağıda." if r.data.get("started") else "İş zaten çalışıyor."
        return dbc.Alert(msg, color="info", className="py-2 mb-0"), n

    @app.callback(Output("jobs-alerts", "children"), Output("jobs-cards", "children"), Output("jobs-forward", "children"),
                  Output("jobs-data", "children"), Output("jobs-run-btn", "disabled"), Output("jobs-interval", "interval"),
                  Input("jobs-interval", "n_intervals"), Input("jobs-kick", "data"))
    def refresh(n, _kick):
        r = api.get_jobs()
        if not r.ok:                # eski tablo ekranda kalır, üstünde neden bayat olduğu yazar
            first = create_state_block("error", "Alınamadı") if not n else no_update
            return error_block(r, "İşlerin durumu alınamadı"), no_update, first, first, no_update, no_update
        fwd, data = r.data["forward"], r.data["data"]
        body = [html.Div("M8", className="pf-group"), run_table(fwd["runs"]["m8"], "Bu sunucuda M8 günlük işi hiç çalışmadı."),
                html.Div("M9", className="pf-group mt-3"),
                run_table(fwd["runs"]["m9"], "Bu sunucuda M9 günlük işi hiç çalışmadı.")]
        busy = bool(fwd["running"] or data["running"])
        no_archive = [] if fwd["available"] else [dbc.Alert("Dondurulmuş M8 arşivi bu sunucuda yok; günlük iş çalışamaz.",
                                                            color="secondary", className="mb-3")]
        return (no_archive + job_alerts(fwd), cards(fwd, datetime.now(TRT)), body,
                [x for x in (update_progress(data["running"]), update_table(data["runs"])) if x is not None],
                bool(fwd["running"]) or not fwd["available"], FAST if busy else SLOW)
