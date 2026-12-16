"""Faz 12 A2b: hata enjeksiyonlu denetim sunucusu (yalniz yerel denetim; uretim kodu degismez).

`dashboard/api_client` yardimcilari (`_get`, `_post`, `_request`) her hatada `None`, `_post_raw`/`_request_raw` ise
`{"ok": False, ...}` dondurur; yani sayfa
acisindan 500, zaman asimi ve ag hatasi AYNI seydir. Bu betik yardimcilari sarar ve bir kontrol dosyasina gore
cevabi bozar; sayfanin bu durumda ne gosterdigi (hata mi, gecerli durum mu) gozlenir.

Kontrol dosyasi (`RLT_FAULT_FILE`, her cagrida yeniden okunur; sunucu yeniden baslatilmaz):
    {"rules": [{"match": "<yol regex>", "mode": "none" | "empty_dict" | "empty_list" | "slow:<sn>"}]}
Ilk eslesen kural uygulanir; eslesme yoksa gercek cagri yapilir. Uygulanan her bozma `<RLT_TRACE_DIR>/fault.jsonl`a
yazilir.

Kullanim (denetim ortam degiskenleriyle):
    RLT_FAULT_FILE=... python scripts/audit/fault_server.py --port 8898
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))


def _rules() -> list[dict]:
    p = os.environ.get("RLT_FAULT_FILE", "")
    if not p or not os.path.exists(p):
        return []
    try:
        return json.loads(Path(p).read_text(encoding="utf-8")).get("rules", [])
    except Exception:
        return []


def _mode_for(path: str) -> str | None:
    for r in _rules():
        if re.search(r.get("match", "$^"), path or ""):
            return r.get("mode")
    return None


def install() -> None:
    import dashboard.api_client as api
    from app.core import trace

    def wrap(name, fn):
        def inner(*args, **kwargs):
            # _request/_request_raw(method, path, ...) ; digerleri (path, ...)
            path = args[1] if name in ("_request", "_request_raw") and len(args) > 1 else (args[0] if args else kwargs.get("path", ""))
            mode = _mode_for(path)
            if mode is None:
                return fn(*args, **kwargs)
            trace.write("fault", {"helper": name, "path": path, "mode": mode})
            if mode == "none":
                if name in ("_post_raw", "_request_raw"):
                    return {"ok": False, "status": 500, "body": {"detail": "enjekte hata"}}
                return None
            if mode == "empty_dict":
                return {}
            if mode == "empty_list":
                return []
            if mode.startswith("slow:"):
                time.sleep(float(mode.split(":", 1)[1]))
                return fn(*args, **kwargs)
            return fn(*args, **kwargs)
        inner.__name__ = name
        return inner

    for name in ("_get", "_post", "_request", "_post_raw", "_request_raw"):
        if hasattr(api, name):
            setattr(api, name, wrap(name, getattr(api, name)))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8898)
    a = ap.parse_args()
    install()
    import uvicorn
    from app.main import app

    uvicorn.run(app, host="127.0.0.1", port=a.port, log_level="warning")


if __name__ == "__main__":
    main()
