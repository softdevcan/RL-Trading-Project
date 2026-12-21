"""
Nesiller (Faz 12 E; B3 §4.2): eğitilip dondurulmuş model nesillerinin yayımlama durumu. Yalnız araştırmacı, salt okuma.

Sabit bilgiler (ön kayıt etiketi, arşiv, ilk gün, okuma seansı, sunucu eşliği) `snapshot.json` `nesiller` alanından
(`scripts/build_guide.py`; kaynak `marl/generations.py`, arşiv listeleri ve eşlik ölçümleri). Seans sayısı
`/api/marl/forward/status`'tan. Nesiller birbiriyle karşılaştırılmaz: bu tablo durum gösterir, başarım göstermez.
Yayımlama düğmesi yoktur: yayımlama bir protokoldür, düğme sırayı atlatabilir (B3 §4).
"""
from __future__ import annotations

import dash_bootstrap_components as dbc
from dash import Input, Output, dcc, html

from dashboard.components.fmt import d_full, num
from dashboard.components.forward_view import earliest_reading, forward_status, month_text
from dashboard.components.page_header import create_page_header
from dashboard.components.state_block import create_state_block
from dashboard.pages.experiments import load_snapshot

STEPS = (("Ön kayıt", "Kollar, ölçütler ve okuma kuralı yazılır; belge git etiketiyle sabitlenir."),
         ("Dondurma ve arşiv", "Eğitilen politikalar SHA listesiyle arşivlenir, bir daha değiştirilmez."),
         ("Sunucu eşliği", "Aynı girdide sunucunun çıktısı eğitim makinesininkiyle karşılaştırılır."),
         ("Dağıtım", "Sürüm etiketi itilir. İleri test, ön kayıtta yazılı ilk günde başlar."))


def _sci(x: float) -> str:
    """1.64e-07 -> '1,6·10⁻⁷'; 1e-06 -> '10⁻⁶'."""
    m, e = f"{x:.1e}".split("e")
    sup = str(abs(int(e))).translate(str.maketrans("0123456789", "⁰¹²³⁴⁵⁶⁷⁸⁹"))
    return f"{'' if m == '1.0' else num(float(m), 1) + '·'}10{'⁻' if int(e) < 0 else ''}{sup}"


def parity_text(p: dict | None) -> str:
    if not p:
        return "ölçüm yok"
    diff = "fark yok" if p["fark"] == 0 else f"en büyük fark {_sci(p['fark'])}"
    return f"{'Geçti' if p['gecti'] else 'Kaldı'} ({diff}, eşik {_sci(p['esik'])})"


def table(gens: list, st: dict) -> html.Div:
    """Saf: snapshot `nesiller` + durum -> tablo. Durum okunamadıysa seans ve okuma sütunu bunu söyler."""
    live = {"m8": st, **(st.get("generations") or {})}
    rows = []
    for g in gens:
        s, unknown = live.get(g["ad"]) or {}, st.get("error")
        bad = unknown or s.get("error") or not s
        merged = {"forward_start": g["ilk_gun"], "read_sessions": g["okuma_seansi"], **({} if bad else s)}
        rows.append(html.Tr([
            html.Td([html.Strong(g["ad"].upper()), html.Div(g["baslik"].partition("(")[2].rstrip(")"), className="home-muted")]),
            html.Td(html.Code(g["on_kayit"])),
            html.Td([html.Div(f"{a['ad']} ({a['politika']} politika)") for a in g["arsivler"]]
                    + ([html.Div("bu sunucuda yok", className="sim-neg")] if s.get("available") is False else [])),
            html.Td(d_full(g["ilk_gun"])),
            html.Td("alınamadı" if bad else f"{int(s.get('n_sessions') or 0)} / {g['okuma_seansi']}", className="home-num"),
            html.Td("—" if bad else month_text(earliest_reading(merged))),
            html.Td(parity_text(g["eslik"]), title=(g["eslik"] or {}).get("kaynak", "")),
        ]))
    head = ("Nesil", "Ön kayıt", "Dondurulmuş arşiv", "İleri test başlangıcı", "Seans", "Okuma, en erken", "Sunucu eşliği")
    return html.Div(html.Table([
        html.Thead(html.Tr([html.Th(h, className="home-num" if h == "Seans" else "") for h in head])),
        html.Tbody(rows)], className="home-table gen-table"), className="pf-scroll")


def layout():
    return html.Div([
        dcc.Interval(id="gen-interval", interval=300_000, n_intervals=0),
        create_page_header("Nesiller", "Dondurulmuş model nesilleri: ön kayıt, arşiv, ileri testin ilerlemesi ve sunucu eşliği"),
        dbc.Card([
            dbc.CardHeader(html.Span("Yayımlanmış nesiller", className="card-title-sm")),
            dbc.CardBody([
                html.Div(create_state_block("loading"), id="gen-table"),
                html.P("Okuma, pencere dolunca ön kayıtlı kurala göre bir kez yapılır. Ay, kalan iş günlerinden "
                       "hesaplanır; resmî tatiller sayılmadığı için daha geç olabilir. Seans sütunu ilerlemeyi "
                       "gösterir, başarımı değil; nesiller burada karşılaştırılmaz.", className="home-muted mb-0 mt-3"),
            ]),
        ], className="mb-4"),
        dbc.Card([
            dbc.CardHeader(html.Span("Yeni bir nesil nasıl yayımlanır?", className="card-title-sm")),
            dbc.CardBody([
                html.Ol([html.Li([html.Strong(name + ". "), text]) for name, text in STEPS], className="gen-steps"),
                html.P(["Sıra atlanmasın diye panoda yayımlama düğmesi yoktur. Adımların komutları: ",
                        html.Code("docs/deployment/ci-cd.md"), " §4."], className="home-muted mb-0"),
            ]),
        ]),
    ])


def register_callbacks(app):
    @app.callback(Output("gen-table", "children"), Input("gen-interval", "n_intervals"))
    def update_table(_n):
        st = forward_status()
        out = [table(load_snapshot()["nesiller"], st)]
        if st.get("error"):
            out.insert(0, dbc.Alert(f"İleri testin durumu alınamadı: {st['error']}", color="danger", className="py-2"))
        return out
