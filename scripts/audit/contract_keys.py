"""Faz 12 A1 (statik yari): pano sayfalari `api.*` sonucundan HANGI anahtar yollarini okuyor? Saf AST; uygulamayi calistirmaz.

Cagri noktasi basina sonuc degiskeni bulunur (`x = api.f(...)`, `x = api.f(...) or {}`), sonra ayni islevde o degiskenden
okunan sabit anahtarlar yol olarak toplanir:
  x["a"]            -> ("a",)            sert okuma (yoksa KeyError)
  x.get("a")        -> ("a",)            yumusak okuma (yoksa varsayilan; U26 sinifi: kart hep "—")
  x.get("a", {}).get("b") / x["a"]["b"]  -> ("a", "b")
  for r in x / for r in x.get("rows", [])  ->  r'den okunanlar ("[]", ...) / ("rows", "[]", ...)
Dinamik anahtarlar (degisken, f-string) sayilmaz; `ApiRead.dynamic` ile isaretlenir. Kayitli yanit semasiyla
karsilastirma `tests/test_api_contract.py`'de.

    python scripts/audit/contract_keys.py [dosya ...]     # ozet yazdirir
"""
from __future__ import annotations

import ast
import sys
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


@dataclass
class ApiRead:
    file: str
    line: int
    api: str
    var: str | None
    paths: dict = field(default_factory=dict)        # yol (tuple) -> 'hard' | 'soft'
    dynamic: int = 0                                 # sabit olmayan anahtarla okuma sayisi
    groups: list = field(default_factory=list)       # yedek zincirleri: biri yeterli (x.get(a, x.get(b)), a or b)


def _const(node) -> str | None:
    return node.value if isinstance(node, ast.Constant) and isinstance(node.value, str) else None


def _api_name(node) -> str | None:
    if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and isinstance(node.func.value, ast.Name)
            and node.func.value.id == "api"):
        return node.func.attr
    return None


class _Unwrap(ast.NodeTransformer):
    """Tipli sonuc (api_client.Result, Faz 12 C1) saydamdir: `r.data` -> `r`."""

    def visit_Attribute(self, node):
        self.generic_visit(node)
        return node.value if node.attr == "data" and isinstance(node.value, (ast.Name, ast.Call)) else node


def _access_chain(node, names: dict):
    """node bir okuma zinciriyse (kok degisken, yol, tur, dinamik mi) dondurur. names: degisken -> onek yolu."""
    steps, kinds, dyn = [], [], False
    cur = node
    while True:
        if isinstance(cur, ast.Subscript):
            k = _const(cur.slice)
            if k is None:
                dyn = True
                k = "?"
            steps.append(k)
            kinds.append("hard")
            cur = cur.value
        elif (isinstance(cur, ast.Call) and isinstance(cur.func, ast.Attribute) and cur.func.attr == "get"
              and cur.args):
            k = _const(cur.args[0])
            if k is None:
                dyn = True
                k = "?"
            steps.append(k)
            kinds.append("soft")
            cur = cur.func.value
        elif isinstance(cur, ast.BoolOp) and isinstance(cur.op, ast.Or):     # (x.get("a") or {}).get("b")
            cur = cur.values[0]
        else:
            break
    if isinstance(cur, ast.Name) and cur.id in names and steps:
        return cur.id, names[cur.id] + tuple(reversed(steps)), ("soft" if "soft" in kinds else "hard"), dyn
    return None


def _iter_source(node, names: dict):
    """for r in <ifade>: ifade bir degisken ya da onun okuma zinciriyse onek yolu (sonuna '[]')."""
    if isinstance(node, ast.BoolOp) and isinstance(node.op, ast.Or):
        node = node.values[0]
    if isinstance(node, ast.Name) and node.id in names:
        return names[node.id] + ("[]",)
    ch = _access_chain(node, names)
    if ch:
        return ch[1] + ("[]",)
    return None


def _callee_params(call: ast.Call, names: dict, funcs: dict) -> list[tuple[ast.AST, str, tuple]]:
    """g(x, ...) / g(k=x) cagrisinda izlenen ad ya da zincir arguman olarak verildiyse (g dugumu, parametre adi, onek)."""
    if not (isinstance(call.func, ast.Name) and call.func.id in funcs):
        return []
    g = funcs[call.func.id]
    params = [a.arg for a in g.args.posonlyargs + g.args.args]
    out = []

    def prefix_of(expr):
        if isinstance(expr, ast.BoolOp) and isinstance(expr.op, ast.Or):
            expr = expr.values[0]
        if isinstance(expr, ast.Name) and expr.id in names:
            return names[expr.id]
        ch = _access_chain(expr, names)
        return ch[1] if ch else None
    for i, arg in enumerate(call.args):
        pre = prefix_of(arg)
        if pre is not None and i < len(params):
            out.append((g, params[i], pre))
    for kw in call.keywords:
        pre = prefix_of(kw.value)
        if pre is not None and kw.arg in params:
            out.append((g, kw.arg, pre))
    return out


def _fallback_groups(fn: ast.AST, names: dict) -> list:
    """Yedek zincirleri: `r.get("a", r.get("b", ...))` ve `r.get("a") or r.get("b")` -> {yol_a, yol_b} (ayni ust yol)."""
    groups = []

    def chains_in(expr):
        out = []
        if isinstance(expr, ast.BoolOp) and isinstance(expr.op, ast.Or):
            for v in expr.values:
                out += chains_in(v)
            return out
        ch = _access_chain(expr, names)
        if ch:
            out.append(ch[1])
            if (isinstance(expr, ast.Call) and isinstance(expr.func, ast.Attribute) and expr.func.attr == "get"
                    and len(expr.args) > 1):
                out += chains_in(expr.args[1])
        return out
    for n in ast.walk(fn):
        if isinstance(n, (ast.BoolOp, ast.Call)):
            ps = chains_in(n)
            parents = {p[:-1] for p in ps}
            if len(ps) > 1 and len(parents) == 1:
                groups.append(frozenset(ps))
    # yalniz en buyuk gruplar (ic ice cagrilar alt gruplar uretir)
    return [g for g in set(groups) if not any(g < h for h in groups)]


def _func_reads(fn: ast.AST, var: str, prefix: tuple = (), funcs: dict | None = None, depth: int = 2,
                seen: frozenset = frozenset(), groups_out: list | None = None) -> tuple[dict, int]:
    """fn icinde `var`dan okunan yollar (onek + yol). funcs verilirse ayni dosyadaki yardimci islevlere `depth` duzey
    izlenir (arguman -> parametre). `groups_out` verilirse yedek zinciri gruplari eklenir."""
    names = {var: tuple(prefix)}
    # dongu ve atama ile turetilen adlar (iki gecis: sira bagimsiz yaklasik)
    for _ in range(2):
        for n in ast.walk(fn):
            if isinstance(n, (ast.For, ast.comprehension)) and isinstance(n.target, ast.Name):
                src = _iter_source(n.iter, names)
                if src is not None:
                    names.setdefault(n.target.id, src)
            if isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name):
                ch = _access_chain(n.value, names)
                if ch and n.targets[0].id not in names:
                    names[n.targets[0].id] = ch[1]
                elif isinstance(n.value, ast.Name) and n.value.id in names:        # data = r.data
                    names.setdefault(n.targets[0].id, names[n.value.id])
    paths: dict = {}
    dyn = 0
    for n in ast.walk(fn):
        ch = _access_chain(n, names)
        if not ch:
            continue
        _, path, kind, d = ch
        dyn += int(d)
        prev = paths.get(path)
        paths[path] = "hard" if "hard" in (prev, kind) else "soft"
    if groups_out is not None:
        groups_out += _fallback_groups(fn, names)
    if funcs and depth > 0:
        for n in ast.walk(fn):
            if not isinstance(n, ast.Call):
                continue
            for g, param, pre in _callee_params(n, names, funcs):
                key = (g.name, param, pre)
                if key in seen:
                    continue
                sub, d = _func_reads(g, param, pre, funcs, depth - 1, seen | {key}, groups_out)
                dyn += d
                for p, k in sub.items():
                    prev = paths.get(p)
                    paths[p] = "hard" if "hard" in (prev, k) else "soft"
    # yalniz en uzun yollar kalsin degil: ara yollar da okunmustur (x["a"]["b"] -> ("a",) de gerekir)
    for p in list(paths):
        for i in range(1, len(p)):
            paths.setdefault(p[:i], paths[p])
    return paths, dyn


def scan(path: Path) -> list[ApiRead]:
    src = path.read_text(encoding="utf-8")
    tree = _Unwrap().visit(ast.parse(src))
    par = {c: n for n in ast.walk(tree) for c in ast.iter_child_nodes(n)}
    funcs = {n.name: n for n in tree.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}
    # sarmalayici: `return api.f(...)` (ya da `or {}`) donduren modul islevi -> cagrisi api cagrisi gibi izlenir
    wrappers = {}
    for name, f in funcs.items():
        for n in ast.walk(f):
            if isinstance(n, ast.Return) and n.value is not None:
                v = n.value.values[0] if isinstance(n.value, ast.BoolOp) and isinstance(n.value.op, ast.Or) else n.value
                if _api_name(v):
                    wrappers[name] = _api_name(v)
    out = []
    for node in ast.walk(tree):
        api = _api_name(node)
        if not api and isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in wrappers:
            api = f"{wrappers[node.func.id]}<-{node.func.id}"
        if not api:
            continue
        p = par.get(node)
        if isinstance(p, ast.Return):                      # sarmalayicinin kendi donusu: cagiranlarda izlenir
            continue
        if isinstance(p, ast.BoolOp) and isinstance(p.op, ast.Or):
            if isinstance(par.get(p), ast.Return):
                continue
            p = par.get(p)
        var = None
        if isinstance(p, ast.Assign) and len(p.targets) == 1 and isinstance(p.targets[0], ast.Name):
            var = p.targets[0].id
        fn = node
        while fn in par and not isinstance(fn, (ast.FunctionDef, ast.AsyncFunctionDef)):
            fn = par[fn]
        rec = ApiRead(file=path.name, line=node.lineno, api=api, var=var)
        if var and isinstance(fn, (ast.FunctionDef, ast.AsyncFunctionDef)):
            rec.paths, rec.dynamic = _func_reads(fn, var, (), funcs, groups_out=rec.groups)
        elif isinstance(p, ast.Call) and isinstance(p.func, ast.Name) and p.func.id in funcs:   # g(api.f())
            g = funcs[p.func.id]
            params = [a.arg for a in g.args.posonlyargs + g.args.args]
            slot = [params[i] for i, a in enumerate(p.args) if i < len(params) and
                    (a is node or (isinstance(a, ast.BoolOp) and a.values[0] is node))]
            slot += [k.arg for k in p.keywords if k.value is node or
                     (isinstance(k.value, ast.BoolOp) and k.value.values[0] is node)]
            if slot:
                rec.var = f"{g.name}({slot[0]})"
                rec.paths, rec.dynamic = _func_reads(g, slot[0], (), funcs, depth=1, groups_out=rec.groups)
        else:                                              # dogrudan zincir: api.f().get("a")
            ch_node = p if p is not None else node
            names = {"__api__": ()}
            fake = ast.Name(id="__api__")
            # api.f() dugumunu sahte adla degistirip zinciri oku
            for n in ast.walk(ch_node):
                for fld, val in ast.iter_fields(n):
                    if val is node:
                        setattr(n, fld, fake)
            ch = _access_chain(ch_node, names)
            if ch:
                rec.paths = {ch[1][:i]: ch[2] for i in range(1, len(ch[1]) + 1)}
        out.append(rec)
    return out


DEFAULT_FILES = [ROOT / "dashboard" / "pages" / f for f in
                 ("academic.py", "account.py", "data.py", "generations.py", "guide.py", "home.py", "jobs.py", "portfolio.py", "portfolio_new.py",
                  "portfolios.py", "prediction.py", "simulation.py", "simulation_m9.py", "strategies.py", "users.py")] + [ROOT / "dashboard" / "components" / "topbar.py"]


if __name__ == "__main__":
    files = [Path(f) for f in sys.argv[1:]] or DEFAULT_FILES
    for f in files:
        for r in scan(f):
            ks = sorted(".".join(p) + ("" if k == "hard" else "?") for p, k in r.paths.items())
            print(f"{r.file}:{r.line} {r.api} var={r.var} dyn={r.dynamic} {ks}")
