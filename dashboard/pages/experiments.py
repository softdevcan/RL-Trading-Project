"""
Deneyler (Faz 12 E; B3 §5.1): araştırmanın ne bulduğu. Yalnız araştırmacı; Rehber'in araştırma kısımları buraya taşındı.

Sıra: M8 nihai testinin sade yanıtları ve özeti (`components/m8_results.py`), deney kartları (etiket + en fazla 2 sayı, her
biri kaynak JSON + alan), aşama çizelgesi (system-map.md'den) ve veri akışı. YALNIZ OKUR: metin `guide.yaml`'dan, sayılar
`snapshot.json`'dan (`scripts/build_guide.py`); API ucu yok, ölçüm dosyası açılmaz. Kart çapası `#deney-<id>`.
"""
from __future__ import annotations

import json
import os
from functools import lru_cache

import dash_bootstrap_components as dbc
from dash import Input, Output, dcc, html

from dashboard.components import m8_results as M8R
from dashboard.components.page_header import create_page_header
from dashboard.pages.guide import CONTENT_DIR, SCROLL_TO_HASH_JS, _section, _term_link, load_content

GUIDE = "/dash/guide"


@lru_cache(maxsize=1)
def load_snapshot() -> dict:
    with open(os.path.join(CONTENT_DIR, "snapshot.json"), encoding="utf-8") as fh:
        return json.load(fh)


STAGE_GROUPS = (("suruyor", "Sürüyor", "bi bi-play-circle"), ("bitti", "Bitti", "bi bi-check-circle"),
                ("planli", "Planlı ya da açık", "bi bi-circle"))
LABEL_CLASS = {"GEÇTİ": "gecti", "KISMİ": "kismi", "GÖZLENMEDİ": "gozlenmedi", "PİLOT_İŞARETİ": "pilot",
               "GEÇMEDİ": "gecmedi", "FARK VAR: MARL": "fark", "FARK VAR: M-none": "fark",
               "FARK GÖZLENMEDİ": "gozlenmedi"}


def section_flow(g: dict, names: dict) -> dbc.Card:
    s = g["akis"]
    steps = []
    for i, a in enumerate(s["adimlar"]):
        if i:
            steps.append(html.Div(html.I(className="bi bi-arrow-right"), className="guide-arrow"))
        box = [html.Div(f"{i + 1}. {a['ad']}", className="guide-step-name"), html.P(a["metin"].strip(), className="guide-step-text")]
        if a.get("terim"):
            box.append(_term_link(a["terim"], names, "guide-link guide-step-link", GUIDE))
        steps.append(html.Div(box, className="guide-step"))
    return _section(s["baslik"], [html.P(s["aciklama"].strip(), className="guide-muted mb-3"),
                                  html.Div(steps, className="guide-flow")], "akis")


def section_stages(g: dict, snap: dict) -> dbc.Card:
    s = g["neredeyiz"]
    cols = []
    for key, title, icon in STAGE_GROUPS:
        rows = [a for a in snap["asamalar"] if a["sinif"] == key]
        if not rows:
            continue
        items = []
        for a in rows:
            body = [html.Div(a["ad"], className="guide-stage-name"), html.Div(a["durum"], className="guide-stage-status")]
            if a.get("siradaki"):
                body.append(html.Div("Sıradaki: " + a["siradaki"], className="guide-stage-next"))
            items.append(html.Li(body, className=f"guide-stage guide-stage-{key}"))
        cols.append(html.Div([html.Div([html.I(className=f"{icon} me-1"), f"{title} ({len(rows)})"],
                                       className=f"guide-stage-head guide-stage-head-{key}"),
                              html.Ul(items, className="guide-stage-list")], className="guide-stage-col"))
    return _section(s["baslik"], [html.P(s["aciklama"].strip(), className="guide-muted mb-3"),
                                  html.Div(cols, className="guide-stages"),
                                  html.P(f"Kaynak: {s['kaynak']}", className="guide-meta mt-2")], "neredeyiz")


def experiment_card(c: dict, names: dict) -> html.Div:
    head = html.Div([html.Span(c["etiket"], className=f"guide-label guide-label-{LABEL_CLASS.get(c['etiket'], 'kismi')}"),
                     html.Span(c["rozet"], className=f"guide-badge guide-badge-{c.get('kademe', 'gelistirme')}")],
                    className="guide-exp-tags")
    nums = [html.Div([html.Div(n["deger"], className="guide-num-value"), html.Div(n["ad"], className="guide-num-name"),
                      html.Div(f"{n['kaynak'].rsplit('/', 1)[-1]} · {n['alan']}", className="guide-num-src",
                               title=n["kaynak"])], className="guide-num") for n in c["sayilar"]]
    links = [_term_link(t, names, "guide-chip", GUIDE) for t in c.get("terimler", [])]
    return html.Div([
        html.Div(c["baslik"], className="guide-exp-title"), head,
        html.P(c["soru"], className="guide-exp-q"),
        html.Div(nums, className="guide-nums"),
        html.P([html.Strong("Okuma: "), c["okuma"]], className="guide-exp-read"),
        html.Div(links, className="guide-chips"),
        html.P(f"Belge: {c['belge']}", className="guide-meta mt-2"),
    ], id=f"deney-{c['id']}", className=f"guide-exp guide-exp-{c.get('kademe', 'gelistirme')}")


def section_experiments(g: dict, snap: dict, names: dict) -> dbc.Card:
    s = g["deneyler"]
    return _section(s["baslik"], [html.P(s["aciklama"].strip(), className="guide-muted mb-3"),
                                  html.Div([experiment_card(c, names) for c in snap["kartlar"]], className="guide-exps")],
                    "deneyler")


def layout():
    guide, terms = load_content()
    snap = load_snapshot()
    names = {t["id"]: t["terim"] for t in terms}
    m8 = M8R.load_m8_summary()
    return html.Div([
        create_page_header("Deneyler", "Ne sorduk, ne bulduk: M8 nihai testi, ara denetimler, aşamalar ve veri akışı"),
        M8R.plain_cards(m8),
        dbc.Card([
            dbc.CardHeader(html.Div([html.Span("M8 nihai testi (2021–2026)", className="card-title-sm"),
                                     html.Span("Ön kayıtlı nihai deney", className="home-badge")], className="home-card-head")),
            dbc.CardBody(M8R.featured_block(m8)),
        ], className="mb-4"),
        section_experiments(guide, snap, names),
        section_stages(guide, snap),
        section_flow(guide, names),
        # sayfa açılışında adresteki çapaya (#deney-<id>) bir kez kaydır; içerik Dash ile sonradan çiziliyor
        dcc.Store(id="exp-scroll-trigger", data=1),
        dcc.Store(id="exp-scroll-done"),
    ])


def register_callbacks(app):
    app.clientside_callback(SCROLL_TO_HASH_JS, Output("exp-scroll-done", "data"),
                            Input("exp-scroll-trigger", "data"), Input("url", "hash"))
