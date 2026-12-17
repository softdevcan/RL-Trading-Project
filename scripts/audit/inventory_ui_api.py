"""Faz 12 A0: pano sayfasi x geri cagirma x api_client islevi x API ucu envanteri.

Statik (AST) cikarim; uygulamayi calistirmaz. Cikti JSON'u kapsam defterinin iskeletidir:
her uc icin onu cagiran pano islevi ve sayfa, her sayfa icin geri cagirma sayisi, Interval
(yoklama) bilesenleri ve kullandigi api islevleri.

Kullanim:
    python scripts/audit/inventory_ui_api.py [--out docs/development/measurements/phase12-a/inventory.json]
"""

from __future__ import annotations

import argparse
import ast
import json
import re
import subprocess
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ROUTE_FILES = sorted((ROOT / "app" / "api" / "routes").glob("*.py")) + [ROOT / "app" / "auth" / "routes.py"]
PAGES = sorted((ROOT / "dashboard" / "pages").glob("*.py")) + [
    ROOT / "dashboard" / "components" / "topbar.py",
    ROOT / "dashboard" / "components" / "sidebar.py",
    ROOT / "dashboard" / "app.py",
]
API_CLIENT = ROOT / "dashboard" / "api_client.py"
HTTP = {"get", "post", "put", "delete", "patch"}


def _main_prefixes() -> dict[str, str]:
    """app/main.py include_router(<mod>.router, prefix=...) -> modul adi -> on ek."""
    out: dict[str, str] = {}
    src = (ROOT / "app" / "main.py").read_text(encoding="utf-8")
    for m in re.finditer(r"include_router\((\w+)(?:\.router)?(?:,\s*prefix=\"([^\"]*)\")?\)", src):
        out[m.group(1)] = m.group(2) or ""
    return out


def _const_str(node: ast.AST) -> str | None:
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    if isinstance(node, ast.JoinedStr):  # f-string: degiskenleri {} ile goster
        parts = []
        for v in node.values:
            if isinstance(v, ast.Constant):
                parts.append(str(v.value))
            else:
                parts.append("{}")
        return "".join(parts)
    return None


def routes() -> list[dict]:
    prefixes = _main_prefixes()
    alias = {"admin_routes": "admin", "account_routes": "account", "marl_routes": "marl", "auth_router": "auth"}
    mod_prefix = {}
    for k, v in prefixes.items():
        mod_prefix[alias.get(k, k)] = v
    out = []
    for f in ROUTE_FILES:
        mod = "auth" if f.parent.name == "auth" else f.stem
        tree = ast.parse(f.read_text(encoding="utf-8"))
        router_prefix = ""
        for node in ast.walk(tree):
            if (isinstance(node, ast.Assign) and isinstance(node.value, ast.Call)
                    and getattr(node.value.func, "id", None) == "APIRouter"):
                for kw in node.value.keywords:
                    if kw.arg == "prefix":
                        router_prefix = _const_str(kw.value) or ""
        for node in ast.walk(tree):
            if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            for dec in node.decorator_list:
                if not (isinstance(dec, ast.Call) and isinstance(dec.func, ast.Attribute)
                        and dec.func.attr in HTTP and getattr(dec.func.value, "id", "") == "router"):
                    continue
                path = _const_str(dec.args[0]) if dec.args else ""
                full = mod_prefix.get(mod, "") + router_prefix + (path or "")
                src = ast.get_source_segment(f.read_text(encoding="utf-8"), node) or ""
                sig = src.split(":\n", 1)[0]
                deps = sorted(set(re.findall(r"Require\w+|CurrentUser|OptionalUser|get_current_user", sig)))
                out.append({
                    "method": dec.func.attr.upper(), "path": full, "func": node.name,
                    "async": isinstance(node, ast.AsyncFunctionDef), "file": str(f.relative_to(ROOT)).replace("\\", "/"),
                    "line": node.lineno, "deps": deps,
                })
    return out


def api_client_funcs() -> list[dict]:
    tree = ast.parse(API_CLIENT.read_text(encoding="utf-8"))
    out = []
    helpers = {"_get": "GET", "_post": "POST", "_post_raw": "POST", "_request": None, "_get_raw": "GET",
               "_patch": "PATCH", "_delete": "DELETE"}
    for node in tree.body:
        if not isinstance(node, ast.FunctionDef) or node.name.startswith("_"):
            continue
        calls = []
        for sub in ast.walk(node):
            if isinstance(sub, ast.Call) and isinstance(sub.func, ast.Name) and sub.func.id in helpers:
                method = helpers[sub.func.id]
                args = list(sub.args)
                if sub.func.id == "_request" and args:
                    method = _const_str(args[0])
                    args = args[1:]
                path = _const_str(args[0]) if args else None
                calls.append({"method": method, "path": "/api" + path if path else None})
        out.append({"func": node.name, "line": node.lineno, "calls": calls})
    return out


def pages(api_funcs: set[str]) -> list[dict]:
    out = []
    for f in PAGES:
        src = f.read_text(encoding="utf-8")
        tree = ast.parse(src)
        used = sorted({n.attr for n in ast.walk(tree)
                       if isinstance(n, ast.Attribute) and getattr(n.value, "id", "") == "api" and n.attr in api_funcs})
        n_cb = len(re.findall(r"@(?:\w+\.)?callback\(|clientside_callback\(", src))
        intervals = re.findall(r"dcc\.Interval\(\s*id=[\"']([^\"']+)[\"'][^)]*?interval=([\w.\s*]+)", src, re.S)
        stores = re.findall(r"dcc\.Store\(\s*id=[\"']([^\"']+)", src)
        out.append({
            "file": str(f.relative_to(ROOT)).replace("\\", "/"), "lines": src.count("\n") + 1,
            "callbacks": n_cb, "api_used": used,
            "intervals": [{"id": i, "interval": v.strip()} for i, v in intervals], "stores": stores,
        })
    return out


def _norm(p: str) -> str:
    return re.sub(r"\{[^}]*\}", "{}", p.split("?", 1)[0].rstrip("/"))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="docs/development/measurements/phase12-a/inventory.json")
    a = ap.parse_args()
    r = routes()
    c = api_client_funcs()
    p = pages({x["func"] for x in c})

    used_by = defaultdict(list)
    for pg in p:
        for fn in pg["api_used"]:
            used_by[fn].append(pg["file"].rsplit("/", 1)[-1])
    route_idx = {(x["method"], _norm(x["path"])): x for x in r}
    consumers = defaultdict(list)
    unresolved = []
    for fn in c:
        fn["pages"] = sorted(set(used_by.get(fn["func"], [])))
        for call in fn["calls"]:
            if not call["path"]:
                unresolved.append({"func": fn["func"], "reason": "dinamik yol"})
                continue
            key = (call["method"], _norm(call["path"]))
            if key in route_idx:
                consumers[key].append(fn["func"])
            else:
                unresolved.append({"func": fn["func"], "call": call, "reason": "eslesen uc yok"})
    for x in r:
        x["dashboard_funcs"] = sorted(set(consumers.get((x["method"], _norm(x["path"])), [])))

    sha = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    summary = {
        "routes": len(r),
        "routes_used_by_dashboard": sum(1 for x in r if x["dashboard_funcs"]),
        "api_client_funcs": len(c),
        "api_client_funcs_unused_by_pages": sorted(fn["func"] for fn in c if not fn["pages"]),
        "client_calls_without_route": unresolved,
        "write_routes_without_require": sorted(
            f'{x["method"]} {x["path"]}' for x in r
            if x["method"] != "GET" and not any(d.startswith("Require") for d in x["deps"])),
        "sync_def_routes": sorted(f'{x["method"]} {x["path"]}' for x in r if not x["async"]),
        "pages": {pg["file"]: {"callbacks": pg["callbacks"], "api": len(pg["api_used"]),
                               "intervals": len(pg["intervals"])} for pg in p},
    }
    out = {"commit": sha, "summary": summary, "routes": r, "api_client": c, "pages": p}
    path = ROOT / a.out
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
