"""
Ana sayfa "Başla", role göre iki görünüm. İkisinde de kullanıcının portföyleri ve sistemin kısa tanımı var.

- Standart kullanıcı (Faz 12 D1, B3 belgesi §3.4; `start_layout`): simülasyona dört adım. Yalnız `/api/portfolios` okur.
  Adımların durumu ziyaretten değil veriden çıkar (`start_steps`).
- Araştırmacı (Faz 12 E, B3 §4.1; `research_layout`): üstte "Günün durumu" (günlük iş, seans sayıları, marj denetimi, okuma
  tarihleri, eğitim paneli) ve gizlenmeyen uyarılar. Her satır işin yapıldığı sayfaya bağlanır (`day_rows`, `data_row`).
  M8 sonuçları Deneyler'de, strateji ayrıntısı İleri test sayfalarında, iş geçmişi İşler'de.

API: GET /api/portfolios; araştırmacıda ayrıca /api/marl/forward/status ve /api/trading/data/catalog (kendi geri
çağırmalarında; yavaşlarsa sayfayı bekletmez).
"""

from __future__ import annotations

from datetime import date, datetime

import dash_bootstrap_components as dbc
from dash import Input, Output, dcc, html

import dashboard.api_client as api
from dashboard.auth_context import is_admin
from dashboard.components import portfolio_view as PV
from dashboard.components.fmt import TRT, d_full
from dashboard.components.forward_view import (RUN_STATUS, earliest_reading, forward_status, job_alerts, margin_state,
                                               month_text, run_time)
from dashboard.components.page_header import create_page_header
from dashboard.components.state_block import create_state_block, error_block

INTRO = ("Borsa İstanbul'un en büyük 30 hissesi (BIST-30) arasında parayı nasıl paylaştıracağını deneme-yanılmayla kendi "
         "kendine öğrenen yapay zekâ modelleri (pekiştirmeli öğrenme) eğitiyor ve bunları, öğrenme içermeyen basit "
         "kurallarla aynı koşullarda karşılaştırıyoruz: aynı hisseler, aynı günler, aynı işlem maliyeti.")
ICONS = {"ok": ("bi bi-check-circle-fill", "Tamam"), "warn": ("bi bi-exclamation-circle-fill", "Dikkat"),
         "bad": ("bi bi-x-circle-fill", "Sorun"), "info": ("bi bi-calendar3", "Bilgi"), "none": ("bi bi-circle", "Yok")}


# ── araştırmacı: günün durumu ────────────────────────────────────────────────
def _run_row(name: str, st: dict, running: bool, stale: bool) -> tuple:
    """Bir neslin günlük iş satırı: son çalışma ve seans sayısı. `stale`: iş günlerdir çalışmadı; son sonuç iyi olsa da
    satır "tamam" görünmez."""
    link = ("İşler", "/dash/research/jobs")
    if st.get("error"):
        return ("bad", f"{name} günlük işi: durumu okunamadı ({st['error']})", *link)
    if st.get("available") is False:
        return ("bad", f"{name} günlük işi: dondurulmuş arşivi bu sunucuda yok", *link)
    last, n = st.get("last_run") or {}, int(st.get("n_sessions") or 0)
    code = last.get("status")
    state = {"hata": "bad", "panel_hatasi": "warn"}.get(code, "none" if not code else "warn" if stale else "ok")
    parts = ["çalışıyor" if running else RUN_STATUS.get(code, code or "henüz çalışmadı")]
    if run_time(last):
        parts.append(run_time(last))
    parts.append(f"{n} / {st.get('read_sessions')} seans" if n else f"ilk gün {d_full(st['forward_start'])}")
    return ("info" if running else state, f"{name} günlük işi: " + " · ".join(parts), *link)


def margin_row(mc: dict | None, today: date) -> tuple:
    state, value, text = margin_state(mc, today)
    return (state, f"Fiyat marjı denetimi: {value[0].lower() + value[1:]} · {text}", "İşler", "/dash/research/jobs")


def day_rows(st: dict, today: date) -> list:
    """Saf: `/api/marl/forward/status` -> [(durum, metin, bağlantı metni, adres)]. Okunamadıysa tek satır: durum bilinmiyor."""
    if st.get("error"):
        return [("bad", "Günlük işin durumu alınamadı", "İşler", "/dash/research/jobs")]
    m9 = (st.get("generations") or {}).get("m9") or {}
    gens = [("M8", st)] + ([("M9", m9)] if m9 else [])
    stale = any(a.get("code") == "is_calismiyor" for a in st.get("alerts") or [])
    rows = [_run_row(name, g, bool(st.get("running")), stale) for name, g in gens]
    rows.append(margin_row((st.get("last_run") or {}).get("margin_coverage"), today))
    reads = [f"{name} {month_text(earliest_reading(g))} ({g['read_sessions']} seans)" for name, g in gens if g.get("read_sessions")]
    if reads:
        rows.append(("info", "Okumalar, en erken: " + " · ".join(reads), "Nesiller", "/dash/research/generations"))
    return rows


def data_row(status: dict) -> tuple:
    """Saf: katalogdaki `bist_stocks` durumu -> eğitim paneli satırı. İleri testin paneli ayrıdır."""
    s, link = status.get("bist_stocks") or {}, ("Veri", "/dash/data")
    if s.get("error"):
        return ("bad", f"Eğitim paneli okunamadı: {s['error']}", *link)
    if not s.get("exists") or not s.get("last_date"):
        return ("none", "Eğitim paneli bu sunucuda indirilmemiş (ileri testi etkilemez)", *link)
    late, ready = int(s.get("missing_days") or 0), (s.get("readiness") or {}).get("ready")
    text = f"Eğitim paneli: son gün {d_full(s['last_date'])}" + (f" · {late} iş günü eksik" if late else " · güncel")
    return ("warn" if ready is False else "ok" if not late else "info",
            text + (" · eğitime hazır değil" if ready is False else ""), *link)


def _day_item(state: str, text: str, link: str, href: str) -> html.Li:
    icon, said = ICONS[state]
    return html.Li([html.I(className=icon, title=said), html.Span(said, className="visually-hidden"),
                    html.Span(text, className="pf-step-text"),
                    html.A(link, href=href, className="btn btn-sm btn-outline-secondary")], className=f"pf-step home-day-{state}")


def research_layout():
    return html.Div([
        dcc.Interval(id="home-interval", interval=300_000, n_intervals=0),     # defter günde bir değişir
        create_page_header("Başla", "Sistemin bugünkü durumu ve sanal portföyleriniz"),
        html.Div(id="home-alerts"),
        dbc.Card([
            dbc.CardHeader(html.Span("Günün durumu", className="card-title-sm")),
            dbc.CardBody([html.Ul(id="home-day", className="pf-steps", children=create_state_block("loading")),
                          html.Ul(id="home-day-data", className="pf-steps home-day-data")]),
        ], className="mb-4"),
        *_common(api.get_virtual_portfolios()),
    ])


# ── standart kullanıcı ───────────────────────────────────────────────────────
def start_steps(listing: dict | None) -> list:
    """Saf: [(durum, metin, bağlantı metni, adres)]; durum 'tamam' | 'sirada' | ''. `listing` None: portföyler okunamadı,
    hiçbir adım tamamlanmış ya da bekliyor gösterilmez."""
    mine = (listing or {}).get("open", []) + (listing or {}).get("closed", [])
    has, seen = bool(mine), any(p.get("n_sessions") for p in mine)
    waiting = [p["earliest_session"] for p in mine if p["status"] == "bekliyor"]
    first = "İlk işlem gününü bekleyin" + (f" (en erken {d_full(min(waiting))}; o akşam görünür)"
                                           if waiting and not seen else "; sonuç o akşam görünür")
    done = [has, has, seen, False]
    rows = [("Stratejilere bakın", "Stratejiler", "/dash/strategies"),
            ("Birini seçip sanal parayla portföy başlatın", "Portföy başlat", "/dash/portfolios/new"),
            (first, None, None), ("Her akşam sonucu izleyin", "Portföylerim", "/dash/portfolios")]
    nxt = done.index(False)
    return [("tamam" if done[i] else "sirada" if listing is not None and i == nxt else "", *r) for i, r in enumerate(rows)]


def _step(i: int, state: str, text: str, link: str | None, href: str | None) -> html.Li:
    icon = {"tamam": "bi bi-check-circle-fill", "sirada": "bi bi-arrow-right-circle"}.get(state, "bi bi-circle")
    said = {"tamam": "Tamam", "sirada": "Sıradaki adım"}.get(state)
    return html.Li([
        html.I(className=icon, title=said), html.Span(f"{i}. {text}", className="pf-step-text"),
        *([html.Span(said, className="visually-hidden")] if said else []),
        *([html.A(link, href=href, className="btn btn-sm " + ("btn-primary" if state == "sirada"
                                                              else "btn-outline-secondary"))] if link else []),
    ], className=f"pf-step pf-step-{state or 'bos'}")


def _common(r) -> list:
    """İki görünümün ortak altı: portföyler ve sistemin kısa tanımı."""
    return [
        dbc.Card([
            dbc.CardHeader(html.Span("Portföylerim", className="card-title-sm")),
            dbc.CardBody(PV.grouped(r.data["open"], "Henüz açık portföyünüz yok.") if r.ok
                         else error_block(r, "Portföyleriniz alınamadı")),
        ], className="mb-4"),
        dbc.Card(dbc.CardBody([
            html.Div("Bu sistem ne yapar?", className="home-intro-title"),
            html.P(INTRO, className="home-intro"),
            html.Div(html.A("Rehber: nasıl çalışır, sınırları ne, terimler ne demek", href="/dash/guide",
                            className="pf-link"), className="mt-2"),
        ])),
    ]


def start_layout():
    r = api.get_virtual_portfolios()
    data = r.data if r.ok else None
    return html.Div([
        create_page_header("Başla", "BIST-30 stratejilerini sanal parayla deneyin; gerçek emir verilmez",
                           actions=PV.freshness_chip(data["freshness"]) if data else None),
        dbc.Card([
            dbc.CardHeader(html.Span("Sanal parayla simülasyona dört adımda başlayın", className="card-title-sm")),
            dbc.CardBody(html.Ul([_step(i, *s) for i, s in enumerate(start_steps(data), 1)], className="pf-steps")),
        ], className="mb-4"),
        *_common(r),
    ])


# ── sayfa ────────────────────────────────────────────────────────────────────
def layout():
    return research_layout() if is_admin() else start_layout()


def register_callbacks(app):
    @app.callback(Output("home-day", "children"), Output("home-alerts", "children"), Input("home-interval", "n_intervals"))
    def update_day(_n):
        st = forward_status()
        return [_day_item(*r) for r in day_rows(st, datetime.now(TRT).date())], job_alerts(st)

    @app.callback(Output("home-day-data", "children"), Input("home-interval", "n_intervals"))
    def update_data(_n):
        r = api.get_data_catalog()
        row = data_row(r.data.get("status") or {}) if r.ok else (
            "bad", f"Eğitim panelinin durumu alınamadı: {r.reason}", "Veri", "/dash/data")
        return _day_item(*row)
