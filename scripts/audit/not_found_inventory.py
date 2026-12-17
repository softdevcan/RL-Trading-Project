"""Faz 12 A1 (ikinci yari, statik): API rotalarinda 404 donduren yerlerin envanteri (denetim U32).

`dashboard/api_client` yardimcilari her hatada `None` dondurdugu icin sayfa 404'u 500'den ayiramaz. Bazi uclar 404'u
"kaynak yok" yerine "henuz bos" anlaminda kullaniyor; C'deki tipli sonuc tasimasinda her 4xx'i hata sayan bir duzeltme
o ekranlari kirar. Bu betik rota isleyicilerini (dekoratorlu islevler) AST ile tarar ve her `HTTPException(404)` icin
rota, islev, satir ve `detail` ifadesini yazar. Siniflama (kaynak yok / bos anlaminda) elle yapilir ve rapora yazilir.

    python scripts/audit/not_found_inventory.py --out docs/development/measurements/phase12-a/not_found_inventory.json
"""
from __future__ import annotations

import argparse
import ast
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ROUTES = ROOT / "app" / "api" / "routes"
METHODS = ("get", "post", "put", "patch", "delete")


def _route(fn: ast.AST) -> str | None:
    for d in getattr(fn, "decorator_list", []):
        if (isinstance(d, ast.Call) and isinstance(d.func, ast.Attribute) and d.func.attr in METHODS
                and d.args and isinstance(d.args[0], ast.Constant)):
            return f"{d.func.attr.upper()} {d.args[0].value}"
    return None


def _status(call: ast.Call) -> int | None:
    for kw in call.keywords:
        if kw.arg == "status_code" and isinstance(kw.value, ast.Constant):
            return kw.value.value
    if call.args:
        a0 = call.args[0]
        if isinstance(a0, ast.Constant):
            return a0.value
        if isinstance(a0, ast.Attribute) and "NOT_FOUND" in a0.attr:
            return 404
    return None


def scan() -> list[dict]:
    rows = []
    for f in sorted(ROUTES.glob("*.py")):
        src = f.read_text(encoding="utf-8")
        for fn in ast.walk(ast.parse(src)):
            route = _route(fn) if isinstance(fn, (ast.FunctionDef, ast.AsyncFunctionDef)) else None
            if not route:
                continue
            for sub in ast.walk(fn):
                name = getattr(sub, "func", None)
                name = getattr(name, "id", getattr(name, "attr", "")) if name is not None else ""
                if isinstance(sub, ast.Call) and name == "HTTPException" and _status(sub) == 404:
                    det = next((ast.get_source_segment(src, kw.value) for kw in sub.keywords if kw.arg == "detail"), None)
                    if det is None and len(sub.args) > 1:
                        det = ast.get_source_segment(src, sub.args[1])
                    rows.append({"file": f.name, "line": sub.lineno, "route": route, "handler": fn.name,
                                 "detail": " ".join((det or "").split())[:160]})
    return rows


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    rows = scan()
    for r in rows:
        print(f"{r['file']}:{r['line']:<5} {r['route']:<45} {r['detail'][:70]}")
    print(len(rows), "nokta")
    if a.out:
        Path(a.out).write_text(json.dumps({"method": "scripts/audit/not_found_inventory.py (AST, statik)",
                                           "points": rows}, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
