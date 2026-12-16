"""Denetim izlemesi (Faz 12 A0b). Varsayilan KAPALI: `RLT_TRACE_DIR` yoksa hicbir sey yapmaz.

Acikken her HTTP istegi (tarayicidan gelen ve panonun surec ici `api_client` cagrilari) bir JSON satiri olarak
`<RLT_TRACE_DIR>/server.jsonl` dosyasina yazilir: yontem, yol, durum, yanit boyutu, sure. Dash geri cagirma
istekleri (`_dash-update-component`) icin hangi ciktinin istendigi; ic cagrilar icin onlari tetikleyen geri
cagirmanin kimligi (`X-RLT-Trace` basligi, `dashboard/api_client.py`) da yazilir. Boylece pano -> API katmani,
tarayicinin goremedigi yerde olculur.

Yalniz yerel denetim sunucusu icindir; uretimde ortam degiskeni verilmez.
"""

from __future__ import annotations

import json
import os
import threading
import time

TRACE_HEADER = "x-rlt-trace"
_LOCK = threading.Lock()


def trace_dir() -> str:
    return os.environ.get("RLT_TRACE_DIR", "")


def enabled() -> bool:
    return bool(trace_dir())


def write(kind: str, rec: dict) -> None:
    d = trace_dir()
    if not d:
        return
    rec = {"t": round(time.time(), 4), **rec}
    line = json.dumps(rec, ensure_ascii=False)
    with _LOCK:
        with open(os.path.join(d, f"{kind}.jsonl"), "a", encoding="utf-8") as f:
            f.write(line + "\n")


def _dash_output(body: bytes) -> str | None:
    try:
        payload = json.loads(body.decode("utf-8"))
    except Exception:
        return None
    out = payload.get("output")
    return out if isinstance(out, str) else None


class RequestTraceMiddleware:
    """Saf ASGI ara katmani: govdeyi akistan dusurmeden sure ve boyut olcer."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        path = scope.get("path", "")
        is_dash_cb = path.endswith("_dash-update-component")
        headers = {k.decode("latin-1"): v.decode("latin-1") for k, v in scope.get("headers", [])}
        req_body = bytearray()
        state = {"status": None, "bytes": 0}

        async def _receive():
            msg = await receive()
            if is_dash_cb and msg.get("type") == "http.request" and len(req_body) < 65536:
                req_body.extend(msg.get("body", b""))
            return msg

        async def _send(msg):
            if msg["type"] == "http.response.start":
                state["status"] = msg["status"]
            elif msg["type"] == "http.response.body":
                state["bytes"] += len(msg.get("body", b""))
            await send(msg)

        t0 = time.perf_counter()
        try:
            await self.app(scope, _receive, _send)
        finally:
            rec = {
                "method": scope.get("method"),
                "path": path,
                "query": scope.get("query_string", b"").decode("latin-1")[:300],
                "status": state["status"],
                "bytes": state["bytes"],
                "ms": round((time.perf_counter() - t0) * 1000, 1),
                "internal": headers.get("host") == "dash-internal",
            }
            if is_dash_cb:
                rec["dash_output"] = _dash_output(bytes(req_body))
            if TRACE_HEADER in headers:
                rec["from_callback"] = headers[TRACE_HEADER]
            write("server", rec)
