"""
Smoke test - canli uclarin temel kontrolu.

Calistir: backend acikken (python run_server.py) ardindan:
    python tests/test_smoke.py

Cikti: PASS/FAIL satir satir. Hata varsa exit code 1.

Test edilen endpoint'ler (yalniz okuma):
  - /health, /api (health.py)
  - /api/trading/data/{status, list, catalog}
  - /api/marl/{catalog, forward/status}, /api/jobs
  - arsivlenen hat (Faz 12 E): /api/trading/models, /api/prediction/models, /api/hyperopt/studies -> 404
"""

import os
import sys

# Repo kokunu sys.path'e ekle (testler farkli cwd'lerden cagrilabilir)
_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_PROJECT_ROOT = os.path.dirname(_THIS_DIR)
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)

import requests  # noqa: E402

API_BASE = os.environ.get("API_BASE_URL", "http://localhost:8888")
TIMEOUT = 15


def _check(method: str, path: str, expected_codes=(200,), payload=None) -> bool:
    """Tek bir endpoint cek; PASS/FAIL yazdir; bool dondur."""
    url = f"{API_BASE}{path}"
    try:
        if method.upper() == "GET":
            resp = requests.get(url, timeout=TIMEOUT)
        else:
            resp = requests.post(url, json=payload or {}, timeout=TIMEOUT)
    except Exception as exc:
        print(f"  FAIL  {method:4s} {path:55s} -> connection error: {exc}")
        return False

    if resp.status_code in expected_codes:
        print(f"  PASS  {method:4s} {path:55s} -> {resp.status_code}")
        return True
    else:
        print(
            f"  FAIL  {method:4s} {path:55s} -> {resp.status_code} "
            f"(beklenen: {expected_codes})"
        )
        return False


def main() -> int:
    print("=" * 78)
    print("SMOKE TEST — Backend endpoint dogrulamasi")
    print(f"Hedef: {API_BASE}")
    print("=" * 78)

    results = []

    print("\n[1] Health & root")
    results.append(_check("GET", "/health"))
    results.append(_check("GET", "/api"))

    print("\n[2] Piyasa verisi")
    for name in ("status", "list", "catalog"):
        results.append(_check("GET", f"/api/trading/data/{name}"))

    print("\n[3] Ileri test ve is merkezi")
    for path in ("/api/marl/catalog", "/api/marl/forward/status", "/api/jobs"):
        results.append(_check("GET", path))

    print("\n[4] Arsivlenen hat kayitli degil")
    for path in ("/api/trading/models", "/api/prediction/models", "/api/hyperopt/studies"):
        results.append(_check("GET", path, expected_codes=(404,)))

    print("\n" + "=" * 78)
    passed = sum(1 for r in results if r)
    total = len(results)
    if passed == total:
        print(f"SONUC: {passed}/{total} PASS — tum endpoint'ler saglikli.")
        print("=" * 78)
        return 0
    else:
        print(f"SONUC: {passed}/{total} PASS — {total - passed} endpoint hatali.")
        print("=" * 78)
        return 1


if __name__ == "__main__":
    sys.exit(main())
