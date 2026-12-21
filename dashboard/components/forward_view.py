"""İleri testin günlük işiyle ilgili ortak parçalar (Faz 12 E): Başla, İleri test, Nesiller ve İşler sayfaları kullanır.
Kaynak `GET /api/marl/forward/status` (yalnız araştırmacı). M9'un durumu aynı yanıtta `generations.m9`.
"""
from __future__ import annotations

from datetime import date, timedelta

import dash_bootstrap_components as dbc
import numpy as np
from dash import html

import dashboard.api_client as api
from dashboard.components.fmt import MONL, d_full

RUN_STATUS = {"yazildi": "yazıldı", "degisiklik_yok": "değişiklik yok", "baslamadi": "başlamadı",
              "panel_hatasi": "veri alınamadı", "hata": "hata"}              # forward_job durum kodu -> metin
MARGIN_WINDOW_DAYS = 6          # denetim, süresi dolmadan önceki bu kadar günde yenilenir (skill: marj-denetimi)


def forward_status() -> dict:
    """Sayfa üstünün durumu (`/forward/status`). Okunamadıysa {"error": neden}: "arşiv yok"
    ya da "seans yok" gibi geçerli bir durumla karışmaz (U39)."""
    r = api.get_marl_forward_status()
    return r.data if r.ok else {"error": r.reason}


def job_alerts(status: dict) -> list:
    """Günlük işin uyarıları (`forward_job.run_alerts`, §3.20); sorun yoksa boş liste."""
    if (status or {}).get("error"):
        return [dbc.Alert(f"Günlük güncellemenin durumu alınamadı: {status['error']} Aşağıdaki rakamların güncel olup "
                          "olmadığı bilinmiyor.", color="danger", className="mb-3")]
    items = (status or {}).get("alerts") or []
    if not items:
        return []
    return [dbc.Alert([html.Strong("Günlük iş uyarısı"),
                       html.Ul([html.Li(a["text"]) for a in items], className="mb-0")],
                      color="warning", className="mb-3")]


def run_time(last: dict | None) -> str:
    """'2026-12-17T19:07+03:00' -> '17.12.2026 19:07 TRT'; damga yoksa boş. Ham `finished` yazanın yerel saatidir, kullanılmaz."""
    fin = (last or {}).get("finished_trt") or ""
    return f"{fin[8:10]}.{fin[5:7]}.{fin[:4]} {fin[11:16]} TRT" if len(fin) >= 16 else ""


def margin_state(mc: dict | None, today: date) -> tuple:
    """Fiyat marjı denetimi -> (durum, kısa değer, açıklama). Süresi dolarsa günlük defter durur."""
    end = date.fromisoformat(mc["horizon_end"][:10]) if (mc or {}).get("horizon_end") else None
    if end is None:
        return "none", "Kayıt yok", "Günlük iş bu sunucuda henüz marj kaydı üretmedi"
    until, opens = d_full(str(end)), d_full(str(end - timedelta(days=MARGIN_WINDOW_DAYS)))
    if today > end:
        return "bad", "Süresi doldu", f"{until} günü doldu; yenilenene kadar defter ilerlemez"
    if today >= end - timedelta(days=MARGIN_WINDOW_DAYS):
        return "warn", f"{until} gününe kadar", "Şimdi yenilenmeli"
    return "ok", f"{until} gününe kadar", f"{opens} gününden itibaren yenilenmeli"


def earliest_reading(st: dict) -> date:
    """Okuma penceresinin dolabileceği en erken gün: kalan seans kadar iş günü. Resmî tatiller sayılmaz, tarih ancak ileri kayar."""
    n, need = int(st.get("n_sessions") or 0), int(st["read_sessions"])
    if n and st.get("last_date"):
        d = np.busday_offset(st["last_date"][:10], max(0, need - n), roll="backward")
    else:
        d = np.busday_offset(st["forward_start"][:10], need - 1, roll="forward")
    return d.astype(object)


def month_text(d: date) -> str:
    return f"{MONL[d.month - 1]} {d.year}"
