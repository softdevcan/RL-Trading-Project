"""Faz 12 A3: denetim izleme kaydinin (app/core/trace.py, server.jsonl) zaman penceresi ozeti.

Bir sayfa acilisi ya da eylem icin: tarayicidan gelen Dash geri cagirmalari (sayi, sure p50/p95/maks, yanit
boyutu), bunlarin tetikledigi surec ici API cagrilari (yol, sure, durum, boyut) ve 4xx/5xx yanitlar.

Kullanim:
    python scripts/audit/trace_summary.py <server.jsonl> --since <epoch> [--until <epoch>] [--label ad]
        [--append measurements.json]
"""

from __future__ import annotations

import argparse
import json
import statistics
from collections import defaultdict
from pathlib import Path


def _pct(xs: list[float], q: float) -> float | None:
    if not xs:
        return None
    xs = sorted(xs)
    k = max(0, min(len(xs) - 1, round(q * (len(xs) - 1))))
    return xs[k]


def summarize(recs: list[dict]) -> dict:
    cbs = [r for r in recs if r.get("dash_output") is not None or r["path"].endswith("_dash-update-component")]
    internal = [r for r in recs if r.get("internal")]
    other = [r for r in recs if r not in cbs and r not in internal]
    by_cb = defaultdict(list)
    for r in internal:
        by_cb[r.get("from_callback", "?")].append(r)
    api_rows = []
    for r in internal:
        api_rows.append({"path": r["path"], "query": r.get("query", ""), "status": r["status"], "ms": r["ms"],
                         "bytes": r["bytes"], "from_callback": r.get("from_callback")})
    cb_ms = [r["ms"] for r in cbs]
    return {
        "dash_callbacks": len(cbs),
        "callback_ms_p50": _pct(cb_ms, 0.5),
        "callback_ms_p95": _pct(cb_ms, 0.95),
        "callback_ms_max": max(cb_ms) if cb_ms else None,
        "callback_bytes_total": sum(r["bytes"] for r in cbs),
        "callback_bytes_max": max((r["bytes"] for r in cbs), default=0),
        "slowest_callbacks": sorted(({"output": r.get("dash_output"), "ms": r["ms"], "bytes": r["bytes"],
                                      "status": r["status"]} for r in cbs), key=lambda x: -x["ms"])[:8],
        "internal_api_calls": len(internal),
        "internal_api_ms_total": round(sum(r["ms"] for r in internal), 1),
        "api": sorted(api_rows, key=lambda x: -x["ms"]),
        "errors": [{"path": r["path"], "status": r["status"], "internal": r.get("internal"),
                    "from_callback": r.get("from_callback"), "output": r.get("dash_output")}
                   for r in recs if (r.get("status") or 0) >= 400],
        "other_requests": len(other),
        "other_bytes": sum(r["bytes"] for r in other),
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("trace")
    ap.add_argument("--since", type=float, required=True)
    ap.add_argument("--until", type=float, default=None)
    ap.add_argument("--label", default="")
    ap.add_argument("--append", default="")
    a = ap.parse_args()
    recs = []
    for line in Path(a.trace).read_text(encoding="utf-8").splitlines():
        try:
            r = json.loads(line)
        except json.JSONDecodeError:
            continue
        if r["t"] >= a.since and (a.until is None or r["t"] <= a.until):
            recs.append(r)
    s = {"label": a.label, "since": a.since, "until": a.until, **summarize(recs)}
    if a.append:
        p = Path(a.append)
        data = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {"runs": []}
        data["runs"].append(s)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    short = {k: v for k, v in s.items() if k not in ("api",)}
    short["api_top"] = s["api"][:10]
    print(json.dumps(short, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
