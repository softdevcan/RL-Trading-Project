"""Tek iş merkezi (Faz 12 E; B3 belgesi §4 adım 8): İşler sayfası ve üst çubuk zili buradan okur.

İki tür iş var:
  - Günlük ileri test işi (M8, ardından M9). Geçmişi nesillerin günlük dosyalarından okunur; burada hiçbir şey yazılmaz.
  - Elle başlatılan veri güncellemesi. Süren durumu bellekte, kaynak kaynak; biten her güncelleme denetim kaydına
    (`data.update`) yazılır, geçmiş oradan okunur. Kimlik doğrulama kapalıysa (yalnız geliştirme) geçmiş tutulmaz.
"""
from __future__ import annotations

import json
import logging
import os
import threading
from datetime import datetime, timezone

logger = logging.getLogger(__name__)

HISTORY = 30                        # sayfada iş türü başına en çok kayıt
UPDATE_ACTION = "data.update"

_lock = threading.Lock()
_update: dict | None = None         # süren ya da bu süreçte son biten güncelleme


# ── günlük ileri test işi ────────────────────────────────────────────────────
def _read_runs(path: str) -> list:
    """Günlükteki iş kayıtları, yeniden eskiye. Panel satırları (gün başına ~7 KB) ayrıştırılmaz."""
    out = []
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            if '"ledger"' in line:
                d = json.loads(line)
                if d.get("kind") == "ledger":
                    out.append(d)
    return out[::-1]


def runs(generation: str) -> list:
    """Neslin iş kayıtları (günlük değişmedikçe önbellekten)."""
    from app.services import file_summary
    from marl import generations as G
    path = G.BY_NAME[generation].log_path
    return file_summary.get(path, "runs", lambda: _read_runs(path)) if os.path.exists(path) else []


def _seconds(a: str | None, b: str | None) -> float | None:
    try:                            # iki damga aynı türden: günlükte saat dilimsiz, denetim kaydında dilimli
        return max(0.0, (datetime.fromisoformat(b) - datetime.fromisoformat(a)).total_seconds())
    except (TypeError, ValueError):
        return None


def run_row(d: dict) -> dict:
    """Saf: günlük kaydı -> tablo satırı."""
    from app.services.marl_forward import to_trt
    from marl.forward_job import GATE_TEXT, GATE_WAIT
    led, pu = d.get("ledger") or {}, d.get("panel_update") or {}
    notes = [str(x) for x in (d.get("error"),) if x]
    notes += [f"{s['date'][8:10]}.{s['date'][5:7]}: {GATE_TEXT.get(s.get('reason'), s.get('reason'))}" for s in pu.get("stopped") or []
              if s.get("reason") not in GATE_WAIT]
    if d.get("archive_missing"):
        notes.append("dondurulmuş arşiv bu sunucuda yok")
    return {"finished_trt": to_trt(d.get("finished")), "status": d.get("status"), "new_dates": led.get("new_dates") or [],
            "n_sessions": led.get("n_sessions"), "seconds": _seconds(d.get("started"), d.get("finished")), "notes": notes}


def forward_alerts() -> list:
    """Son çalışmaların uyarıları; `marl_forward.info()['alerts']` ile aynı kurallar, defter dosyaları okunmadan (zil)."""
    from marl import forward_job as FJ
    from marl import forward_m9 as M9
    m8, m9 = runs("m8"), runs("m9")
    return FJ.run_alerts(m8[0] if m8 else None) + M9.alerts(m9[0] if m9 else None)


# ── veri güncellemesi ────────────────────────────────────────────────────────
def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def update_started(sources: list, mode: str) -> None:
    global _update
    with _lock:
        _update = {"sources": list(sources), "mode": mode, "current": None, "done": [], "started": _now(), "finished": None,
                   "ok": None, "results": {}}


def update_step(source: str) -> None:
    """Sıradaki kaynağa geçildi; önceki bitti."""
    with _lock:
        if _update and _update["finished"] is None:
            if _update["current"]:
                _update["done"].append(_update["current"])
            _update["current"] = source


def bist_issues(res: dict) -> list[str]:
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


def summarize(results: dict) -> dict:
    """Saf: uç yanıtının `results` alanı -> kaynak başına {ok, text}. Kısmi sorunlar da söylenir."""
    out = {}
    for src, r in results.items():
        r = r or {}
        bad = [str(r["error"])] if r.get("error") else bist_issues(r) if src == "bist_stocks" else []
        bad += ["yedek değer kullanıldı"] if r.get("data_quality") else []
        rows = r.get("new_rows", r.get("rows"))
        text = "; ".join(bad) or ("zaten güncel" if r.get("mode") == "skip" else
                                  f"{rows} satır" if isinstance(rows, int) else "tamamlandı")
        out[src] = {"ok": not bad, "text": text[:200]}
    return out


def update_finished(user, results: dict | None = None, error: str | None = None) -> None:
    global _update
    res = summarize(results or {})
    with _lock:
        if _update is None:
            return
        _update.update(current=None, finished=_now(), results=res, error=(error or "")[:300] or None,
                       ok=error is None and all(x["ok"] for x in res.values()))
        rec = {k: _update[k] for k in ("sources", "mode", "started", "results", "error")}
        ok = _update["ok"]
    try:
        from app.auth import service
        from app.auth.db import session_scope
        from app.core.config import get_settings
        if get_settings().AUTH_ENABLED:
            with session_scope() as db:
                service.audit(db, UPDATE_ACTION, user=user, success=ok, detail=rec)
    except Exception as exc:  # noqa: BLE001 — denetim kaydı güncellemenin kendisini düşürmez
        logger.warning("Veri güncellemesi denetim kaydına yazılamadı: %s", exc)


def update_state() -> dict | None:
    with _lock:
        return json.loads(json.dumps(_update)) if _update else None


def _detail(text: str | None) -> dict:
    try:                            # `service.audit` 4000 karakterde keser; kesik kayıt sayfayı düşürmez
        return json.loads(text or "{}")
    except ValueError:
        return {"error": "ayrıntı okunamadı"}


def update_history(limit: int = HISTORY) -> list:
    from app.core.config import get_settings
    if not get_settings().AUTH_ENABLED:
        return []
    from sqlalchemy import desc, select

    from app.auth.db import session_scope
    from app.auth.models import AuditLog, as_utc
    with session_scope() as db:
        rows = db.execute(select(AuditLog).where(AuditLog.action == UPDATE_ACTION).order_by(desc(AuditLog.ts)).limit(limit)).scalars()
        out = [{**_detail(a.detail), "finished": as_utc(a.ts).isoformat(timespec="seconds"), "by": a.email,
                "ok": a.success} for a in rows]
    return [{**r, "seconds": _seconds(r.get("started"), r["finished"])} for r in out]


# ── sayfa ────────────────────────────────────────────────────────────────────
def overview() -> dict:
    from app.services import marl_forward
    info = marl_forward.info()
    state = update_state()
    keep = ("available", "scheduler", "running", "cutoff_hour_trt", "attempts_today", "alerts")
    return {
        "forward": {**{k: info.get(k) for k in keep}, "margin": (info.get("last_run") or {}).get("margin_coverage"),
                    "runs": {g: [run_row(d) for d in runs(g)[:HISTORY]] for g in ("m8", "m9")}},
        "data": {"running": state if state and state["finished"] is None else None, "runs": update_history()},
    }
