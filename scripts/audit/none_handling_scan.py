"""Faz 12 A1 (statik): pano sayfalarinda `api.*` cagri noktalarinin `None` (= hata) isleyisi.

`dashboard/api_client` yardimcilari her hatada (4xx, 5xx, zaman asimi) `None` dondurur. Sayfa bu `None`'u bos sonucla
karistirirsa hata "veri yok / baslatilmadi / kapali" gibi gecerli bir durum olarak gorunur (denetim U7, U13, U23).

Siniflar (cagri basina, sezgisel):
  or_empty    `api.f(...) or {}` / `or []` / `or ""`      -> hata ile bos AYNI (risk)
  not_check   sonuc degiskeni `if not x` / `if x` ile      -> hata ile bos AYNI (risk; mesaj ayrilmiyorsa)
  is_none     `x is None` / `x is not None` ile ayriliyor  -> AYRILIYOR (iyi)
  ok_field    `x.get("ok")` / `x["ok"]` (ham yardimci)     -> AYRILIYOR (iyi)
  unchecked   sonuc dogrudan kullaniliyor                 -> cokme riski (U9 olcumunde gorulmedi)
  discarded   sonuc kullanilmiyor (ornegin POST)           -> hata TAMAMEN yutuluyor (risk)

Kullanim: python scripts/audit/none_handling_scan.py [--out <json>]
"""

from __future__ import annotations

import argparse
import ast
import json
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FILES = sorted((ROOT / "dashboard" / "pages").glob("*.py")) + [ROOT / "dashboard" / "components" / "topbar.py"]
EMPTY = (ast.Dict, ast.List, ast.Tuple, ast.Set)


def _is_api_call(node: ast.AST) -> str | None:
    if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
            and isinstance(node.func.value, ast.Name) and node.func.value.id == "api"):
        return node.func.attr
    return None


def _parents(tree: ast.AST) -> dict:
    par = {}
    for n in ast.walk(tree):
        for c in ast.iter_child_nodes(n):
            par[c] = n
    return par


def _enclosing_func(node, par):
    while node in par:
        node = par[node]
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            return node
    return None


def classify(src: str, node: ast.Call, par: dict) -> tuple[str, str]:
    p = par.get(node)
    # api.f() or {}
    if isinstance(p, ast.BoolOp) and isinstance(p.op, ast.Or) and p.values[0] is node:
        rhs = p.values[-1]
        if isinstance(rhs, EMPTY) or (isinstance(rhs, ast.Constant) and rhs.value in ("", 0, None)):
            return "or_empty", ""
    if isinstance(p, ast.Expr):
        return "discarded", ""
    var = None
    if isinstance(p, ast.Assign) and len(p.targets) == 1 and isinstance(p.targets[0], ast.Name):
        var = p.targets[0].id
    elif isinstance(p, ast.AnnAssign) and isinstance(p.target, ast.Name):
        var = p.target.id
    if var is None:
        if isinstance(p, ast.Return):
            return "returned", ""
        seg = ast.get_source_segment(src, p) if p is not None else None
        return "inline", (seg or type(p).__name__)[:80]
    fn = _enclosing_func(node, par)
    body = ast.get_source_segment(src, fn) if fn is not None else src
    v = re.escape(var)
    if re.search(rf"\b{v}\s+is\s+(not\s+)?None\b", body):
        return "is_none", var
    if re.search(rf"\b{v}(\.get\(\s*[\"']ok[\"']|\[\s*[\"']ok[\"']\s*\])", body):
        return "ok_field", var
    if re.search(rf"\bif\s+not\s+{v}\b|\bif\s+{v}\b|\b{v}\s+or\b|\bnot\s+{v}\b|\bif\s+{v}\s+and\b", body):
        return "not_check", var
    return "unchecked", var


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="docs/development/measurements/phase12-a/none_handling.json")
    a = ap.parse_args()
    rows = []
    for f in FILES:
        src = f.read_text(encoding="utf-8")
        tree = ast.parse(src)
        par = _parents(tree)
        for node in ast.walk(tree):
            fn = _is_api_call(node)
            if not fn:
                continue
            cls, var = classify(src, node, par)
            efn = _enclosing_func(node, par)
            rows.append({"file": f.name, "line": node.lineno, "api": fn, "class": cls, "var": var,
                         "in_func": efn.name if efn else None})
    by_cls = Counter(r["class"] for r in rows)
    by_file = {}
    for r in rows:
        by_file.setdefault(r["file"], Counter())[r["class"]] += 1
    out = {"summary": dict(by_cls), "by_file": {k: dict(v) for k, v in by_file.items()}, "calls": rows}
    p = ROOT / a.out
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({"summary": out["summary"], "by_file": out["by_file"]}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
