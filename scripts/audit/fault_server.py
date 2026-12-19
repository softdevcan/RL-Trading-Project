"""Faz 12 A2b: hata enjeksiyonlu denetim sunucusu (yalniz yerel denetim; uretim kodu degismez).

Faz 12 C1'den beri butun ic cagrilar `dashboard/api_client._fetch`'ten gecer ve `Result` doner. Bu betik onu sarar ve bir kontrol dosyasina gore
cevabi bozar; sayfanin bu durumda ne gosterdigi (hata mi, gecerli durum mu) gozlenir.

Kontrol dosyasi (`RLT_FAULT_FILE`, her cagrida yeniden okunur; sunucu yeniden baslatilmaz):
    {"rules": [{"match": "<yol regex>", "mode": "none" (500) | "http:<kod>" | "empty_dict" | "empty_list" | "slow:<sn>"}]}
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
            path = args[1]                       # _fetch(method, path, ...)
            mode = _mode_for(path)
            if mode is None:
                return fn(*args, **kwargs)
            trace.write("fault", {"helper": name, "path": path, "mode": mode})
            if mode == "none":
                return api.Result(500)
            if mode.startswith("http:"):
                return api.Result(int(mode.split(":", 1)[1]), {"detail": "enjekte hata"})
            if mode == "empty_dict":
                return api.Result(200, {})
            if mode == "empty_list":
                return api.Result(200, [])
            if mode.startswith("slow:"):
                time.sleep(float(mode.split(":", 1)[1]))
                return fn(*args, **kwargs)
            return fn(*args, **kwargs)
        inner.__name__ = name
        return inner

    api._fetch = wrap("_fetch", api._fetch)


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
