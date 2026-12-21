"""
Faz 12 A1 — pano <-> API sozlesme testi (denetim raporu phase-12-ux-audit.md §4 madde 1; U26 sinifi).

Soru: sayfanin API yanitindan okudugu anahtar, API'nin gercekten dondurdugu bicimde var mi? (U26: tahmin sayfasindaki altin
kartlari `price_try`, `usd_per_oz` ... ariyor; yanit `{prices: [...], fetched_at}` -> kartlar hep "—".)

Kontroller:
  1. Kapsam: kalan sayfalarin (K-F12-5 sonrasi: academic, account, data, generations, guide, home, jobs, prediction, simulation,
     simulation_m9 (Faz 12 D2), strategies / portfolios / portfolio_new / portfolio (Faz 12 D1), users + ust cubuk) her `api.*` cagri noktasi siniflanir: okunan yol var / statik izlenemiyor (Store'a, secenek listesine gidiyor).
     Arsive gidecek dort sayfa (training, hyperopt, models, daily_trading) KAPSAM DISI.
  2. Sema kaynagi: response_model'li uclarda OpenAPI semasi (statik, ag yok); digerlerinde kayitli sema
     `tests/fixtures/api_contract_schema.json` (`--record`: tohumlanmis surec ici uygulama, gecici kimlik + calisma alani,
     gercek oturum cerezleriyle `api_client` islevleri; YALNIZ okuma, ag ve yazma yok). Yanit DEGERI kaydedilmez, yalniz
     anahtar yollari.
  3. Sozlesme: okunan her sabit yol semada var. Triyaj edilmis bulgular KNOWN'da gerekcesiyle; yeni bulgu testi kirar,
     duzelen ama KNOWN'da kalan bulgu da kirar (bayat liste).
  4. Mutasyon: sentetik sayfa kaynaginda semada olmayan anahtar okunur -> yakalanir; var olan anahtar -> yakalanmaz.

Calistirma:
    python tests/test_api_contract.py            # statik + kayitli sema (hizli, veri gerektirmez)
    python tests/test_api_contract.py --record   # kayitli semayi yeniden uretir (yerel veri gerekir; sonra testi kos)
    python tests/test_api_contract.py --record get_data_catalog   # yalniz adi verilen islev; eski yollarla birlesim
"""
from __future__ import annotations

import ast
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts" / "audit"))
os.chdir(ROOT)

import contract_keys as CK  # noqa: E402

FIXTURE = ROOT / "tests" / "fixtures" / "api_contract_schema.json"
PAGES = CK.DEFAULT_FILES
OUT_OF_SCOPE = ("training.py", "hyperopt.py", "models.py", "daily_trading.py")   # K-F12-5: arsive gidiyor

# Triyaj edilmis bulgular: (dosya, api islevi, yol) -> gerekce. Bulgu duzelince buradan silinir (yoksa 3b kirilir).
_U26 = "U26: kartlar ust duzeyde fiyat arar; yanit {prices: [GoldPriceItem], fetched_at} (app/schemas/prediction.py)"
_U34 = ("U34: altin grafigi history/data altinda kayit listesi arar; yanit GoldHistoryResponse {symbol, dates, open, "
        "high, low, close, volume} -> grafik API basariliyken de 'Altin gecmisi yok'")
_U35 = ("U35: tahmin grafikleri ust duzeyde actual/predicted/accuracy arar; servis {'chart': ..., 'trend': ...} doner "
        "(app/services/prediction_service.py get_chart_data) -> iki grafik hep bos")
KNOWN: dict[tuple[str, str, str], str] = {
    ("prediction.py", "get_gold_prices", "change_pct|daily_change"): _U26,
    ("prediction.py", "get_gold_prices", "price_try|try_per_gram"): _U26,
    ("prediction.py", "get_gold_prices", "price_usd|usd_per_oz"): _U26,
    ("prediction.py", "get_gold_history", "data|history"): _U34,
    ("prediction.py", "get_gold_history", "history.[]"): _U34,
    ("prediction.py", "get_gold_history", "history.[].date"): _U34,
    ("prediction.py", "get_gold_history", "history.[].price|history.[].try_per_gram|history.[].value"): _U34,
    ("prediction.py", "get_prediction_chart_data", "actual"): _U35,
    ("prediction.py", "get_prediction_chart_data", "predicted"): _U35,
    ("prediction.py", "get_prediction_chart_data", "dates"): _U35,
    ("prediction.py", "get_prediction_chart_data", "accuracy|accuracy_history"): _U35,
    ("prediction.py", "get_prediction_chart_data", "mae|mae_history"): _U35,
    ("prediction.py", "make_prediction", "detail"): ("U25 sinifi: sayfa hata govdesindeki 'detail'i okur ama _post hatayi "
                                                     "None'a cevirir; 'detail' hic gelmez (C: tipli sonuc)"),
    ("simulation.py", "get_marl_product", "note"): ("isteğe bagli, bulgu degil: yalniz bos pencerede gelir "
                                                    "(marl/forward_views.py 'note'); kayit dolu pencereden"),
    ("simulation_m9.py", "get_marl_m9_product", "note"): ("isteğe bagli, bulgu degil: yalniz ilk yurutme gununden "
                                                          "(2027-01-04) once ya da bos pencerede gelir (forward_views."
                                                          "m9_product 'note'); sema M8 urun kaydindan (SAME_SHAPE)"),
}

passed = failed = 0


def check(name, ok, detail=""):
    global passed, failed
    print(f"[{'OK' if ok else 'FAIL'}] {name}" + (f" {detail}" if detail and not ok else ""))
    passed, failed = passed + bool(ok), failed + (not ok)


# ── sema yardimcilari ────────────────────────────────────────────────────────────────────────────────────────────────
def value_paths(v, prefix=(), depth=6, out=None) -> set:
    """Gercek yanit degeri -> anahtar yollari. Liste: '[]' + ilk 50 ogenin birlesimi. Bos dict/list -> yol yok."""
    out = set() if out is None else out
    if depth == 0:
        return out
    if isinstance(v, dict):
        for k, x in v.items():
            p = prefix + (str(k),)
            out.add(p)
            value_paths(x, p, depth - 1, out)
    elif isinstance(v, list):
        for x in v[:50]:
            out.add(prefix + ("[]",))
            value_paths(x, prefix + ("[]",), depth - 1, out)
    return out


def openapi_paths(schema: dict, comps: dict, prefix=(), depth=8, out=None, seen=frozenset()) -> set:
    """OpenAPI semasi -> yollar. additionalProperties semali -> '*'; acik uclu nesne (ozelliksiz) -> '**' (her sey)."""
    out = set() if out is None else out
    if depth == 0 or not isinstance(schema, dict):
        return out
    if "$ref" in schema:
        name = schema["$ref"].rsplit("/", 1)[-1]
        if name in seen:
            return out
        return openapi_paths(comps.get(name, {}), comps, prefix, depth, out, seen | {name})
    for key in ("anyOf", "oneOf", "allOf"):
        for s in schema.get(key, []):
            openapi_paths(s, comps, prefix, depth, out, seen)
    t = schema.get("type")
    if t == "object" or "properties" in schema:
        props = schema.get("properties", {})
        for k, s in props.items():
            out.add(prefix + (k,))
            openapi_paths(s, comps, prefix + (k,), depth - 1, out, seen)
        ap = schema.get("additionalProperties")
        if isinstance(ap, dict) and ap:
            out.add(prefix + ("*",))
            openapi_paths(ap, comps, prefix + ("*",), depth - 1, out, seen)
        elif (ap is True or ap is None) and not props:
            out.add(prefix + ("**",))
    elif t == "array":
        out.add(prefix + ("[]",))
        openapi_paths(schema.get("items", {}), comps, prefix + ("[]",), depth - 1, out, seen)
    return out


def covered(path: tuple, schema: set) -> bool:
    for i in range(len(path) + 1):
        if path[:i] + ("**",) in schema:
            return True
    for s in schema:
        if len(s) == len(path) and all(a == b or a == "*" for a, b in zip(s, path)):
            return True
    return False


def is_open(schema: set) -> bool:
    return ("**",) in schema


# ── api_client islevi -> uc ve donusum ───────────────────────────────────────────────────────────────────────────────
def client_shapes() -> dict:
    """api_client islevi -> {'method','path','unwrap','raw'}: `unwrap="K"` ya da `data.get("K")` donusu -> unwrap K;
    _raw -> {ok, status, body} sarmali. `_fetch` sonucu (Result) sayfada `.data` ile okunur; cozumleyici onu saydam sayar."""
    src = (ROOT / "dashboard" / "api_client.py").read_text(encoding="utf-8")
    out = {}
    for n in ast.parse(src).body:
        if not isinstance(n, ast.FunctionDef) or n.name.startswith("_"):
            continue
        info = {"method": None, "path": None, "unwrap": None, "raw": False}
        for c in ast.walk(n):
            if isinstance(c, ast.Call) and isinstance(c.func, ast.Name) and c.func.id in (
                    "_get", "_post", "_fetch", "_raw"):
                args = list(c.args)
                m = {"_get": "GET", "_post": "POST"}.get(c.func.id)
                info["unwrap"] = next((CK._const(k.value) for k in c.keywords if k.arg == "unwrap"), info["unwrap"])
                if c.func.id in ("_fetch", "_raw") and args:
                    m = CK._const(args[0])
                    args = args[1:]
                p = args[0] if args else None
                ps = CK._const(p) if p is not None else None
                if isinstance(p, ast.JoinedStr):
                    ps = "".join(v.value if isinstance(v, ast.Constant) else "{}" for v in p.values)
                info.update(method=m, path=("/api" + ps) if ps else None, raw=c.func.id == "_raw")
            if (isinstance(c, ast.Return) and isinstance(c.value, ast.Call) and isinstance(c.value.func, ast.Attribute)
                    and c.value.func.attr == "get" and c.value.args and CK._const(c.value.args[0])):
                info["unwrap"] = CK._const(c.value.args[0])
        out[n.name] = info
    return out


def openapi_schemas() -> dict:
    """(METHOD, yol) -> yol kumesi; acik uclu (dict donen) uclar '**' tasir."""
    from app.main import app
    spec = app.openapi()
    comps = spec.get("components", {}).get("schemas", {})
    out = {}
    for p, ops in spec["paths"].items():
        for m, op in ops.items():
            sch = op.get("responses", {}).get("200", {}).get("content", {}).get("application/json", {}).get("schema")
            key = (m.upper(), re.sub(r"\{[^}]*\}", "{}", p))
            out[key] = openapi_paths(sch, comps) if sch else {("**",)}
    return out


# Ayni cekirdekten ayni bicim (marl/forward_views.py `_view_from`, `_product_book`): M9 uclarinin (Faz 12 D2) semasi M8
# karsiliginin kaydidir. M9 deposu ilk yurutme gununden (2027-01-04) once bos oldugu icin --record M9 yanitindan sema
# cikaramaz; gercek M9 yaniti tests/test_marl_forward_m9.py 7. kontrolde sentetik depoda sayfa islevleriyle cizilir.
SAME_SHAPE = {"get_marl_m9_view": "get_marl_forward_view", "get_marl_m9_product": "get_marl_product"}


def schema_for(func: str, shapes: dict, oa: dict, rec: dict) -> tuple[set | None, str]:
    """api islevinin sayfaya verdigi degerin semasi ve kaynagi ('openapi' | 'kayit' | 'yok')."""
    if func in SAME_SHAPE and func not in rec:
        func = SAME_SHAPE[func]
    if func in rec and not rec[func].get("empty"):
        return {tuple(p) for p in rec[func]["paths"]}, "kayit"
    sh = shapes.get(func)
    if not sh or not sh["path"]:
        return None, "yok"
    s = oa.get((sh["method"], re.sub(r"\{[^}]*\}", "{}", sh["path"])))
    if s is None or is_open(s):
        return None, "yok"
    if sh["unwrap"] and any(p[:1] == (sh["unwrap"],) for p in s):   # liste donen ucta (get_models) acma yok
        s = {p[1:] for p in s if p[:1] == (sh["unwrap"],) and len(p) > 1}
    if sh["raw"]:
        s = {("ok",), ("status",), ("body",)} | {("body",) + p for p in s}
    return s, "openapi"


# ── kayit (--record) ─────────────────────────────────────────────────────────────────────────────────────────────────
READ_CALLS = {   # yalniz okuma; ag gerektirenler (get_earliest_date, altin) kaydedilmez: OpenAPI semasi var ya da beyan
    "get_account": (), "get_own_sessions": (), "get_own_activity": (), "get_notifications": (), "list_users": (),
    "get_audit_log": (), "get_jobs": (), "get_models": (), "get_data_catalog": (), "get_data_list": (),
    "get_best_models": (), "get_model_comparison": (), "get_prediction_models": (), "get_prediction_symbols": (),
    "get_prediction_active_trainings": (), "get_prediction_performance": ("AKBNK.IS",),
    "get_prediction_history": ("AKBNK.IS",), "get_prediction_chart_data": ("AKBNK.IS",),
    "get_marl_forward_status": (), "get_marl_catalog": (),
    "get_virtual_portfolios": (),          # bos liste: satir ve portfoy alanlari test_portfolios 8. kontrolde gercek yanitla
}


def isolate_env() -> str:
    """Gecici kimlik veritabani ve calisma alani; uygulama ice aktarilmadan ONCE (gercek hesaplara dokunulmaz)."""
    tmp = tempfile.mkdtemp(prefix="rlt_api_contract_")
    os.environ.update(AUTH_DB_URL=f"sqlite:///{os.path.join(tmp, 'auth.db').replace(os.sep, '/')}",
                      JWT_SECRET_KEY="test-secret-key-not-for-production", AUTH_ENABLED="True",
                      WORKSPACES_DIR=os.path.join(tmp, "workspaces"), BOOTSTRAP_ADMIN_EMAIL="",
                      BOOTSTRAP_ADMIN_PASSWORD="")
    os.environ.pop("MARL_FORWARD_AUTORUN", None)
    return tmp


def record(tmp: str, only: list[str]) -> None:
    import shutil
    from app.core.config import get_settings
    get_settings.cache_clear()
    from fastapi.testclient import TestClient

    from app.auth import security
    from app.auth.db import init_db, reset_engine, session_scope
    from app.auth.models import Role
    from app.auth.service import create_user
    reset_engine()
    security.reset_secret_cache()
    init_db()
    with session_scope() as db:
        u = create_user(db, email="admin@test.local", password="AdminPass1", full_name="A", role=Role.ADMIN,
                        created_by="test", must_change_password=False)
        uid = u.id
    # tohum: yerel bir calisma alanindaki tahmin modeli (varsa) gecici calisma alanina KOPYALANIR (kaynak salt okunur)
    seeded = None
    for ws in sorted((ROOT / "workspaces").glob("*/models/prediction")) if (ROOT / "workspaces").is_dir() else []:
        if any(ws.glob("AKBNK_IS_daily_*_meta.json")):
            dst = Path(tmp) / "workspaces" / uid / "models" / "prediction"
            shutil.copytree(ws, dst, dirs_exist_ok=True)
            seeded = "AKBNK_IS"
            break
    from flask import Flask

    from app.main import app
    from app.services import jobs            # is merkezi: bir bitmis + bir suren guncelleme (yalniz gecici veritabani, bellek)
    jobs.update_started(["gold"], "incremental")
    jobs.update_finished(u, {"gold": {"rows": 1}})
    jobs.update_started(["gold", "macro"], "incremental")
    jobs.update_step("gold")
    from dashboard import api_client as api
    ctx_app = Flask("api_contract")        # api_client._forward_auth yalniz flask.request cerezlerini okur
    rec: dict = {}
    with TestClient(app) as c:
        # etkinlik tohumu (YALNIZ gecici veritabani): sayfanin okudugu detail alanlarini ureten eylemler
        assert c.post("/auth/login", json={"email": "admin@test.local", "password": "yanlis"}).status_code != 200
        with TestClient(app) as c2:                                        # ikinci oturum (revoke-others icin)
            c2.post("/auth/login", json={"email": "admin@test.local", "password": "AdminPass1"})
        assert c.post("/auth/login", json={"email": "admin@test.local", "password": "AdminPass1"}).status_code == 200
        hdr = {"X-CSRF-Token": c.cookies.get("rlt_csrf") or "", "X-Requested-With": "XMLHttpRequest"}
        c.patch("/api/account/profile", json={"full_name": "B"}, headers=hdr)
        r = c.post("/api/admin/users", json={"email": "u2@test.local", "full_name": "U", "role": "user",
                                              "password": "UserPass12"}, headers=hdr)
        if r.status_code == 200 and isinstance(r.json(), dict) and (r.json().get("user") or {}).get("id"):
            c.patch(f"/api/admin/users/{r.json()['user']['id']}", json={"role": "admin"}, headers=hdr)
        c.post("/api/account/sessions/revoke-others", headers=hdr)
        cookie = "; ".join(f"{k}={v}" for k, v in c.cookies.items())
        calls = dict(READ_CALLS)
        # sayfalarin gercek argumanlari (simulation.ALL_KEYS bicimi); yalniz 'forward' penceresi: 'test2026' onbellek
        # yoksa ortak ileri dizine yazar (forward_views CACHE_DIR), kayit hicbir sey yazmamali
        calls["get_marl_forward_view"] = ("forward", ["M-none", "S-esm", "rule/ew", "rule/minvar", "rule/bh", "rule/hrp"])
        calls["get_marl_product"] = ("policy/M-none/s201", 100000.0, "forward")
        with ctx_app.test_request_context("/", headers={"Cookie": cookie}):
            for fn, args in calls.items():
                try:
                    v = getattr(api, fn)(*args)
                    v = v.data if isinstance(v, api.Result) else v
                except Exception as exc:  # noqa: BLE001
                    rec[fn] = {"paths": [], "empty": True, "error": exc.__class__.__name__}
                    continue
                paths = sorted(value_paths(v))
                rec[fn] = {"paths": [list(p) for p in paths], "empty": not paths, "type": type(v).__name__}
    if only:    # yalniz adi verilen islevler; eski yollarla BIRLESIM (yerel veri eksikse gecerli yol kaybolmasin)
        old = json.loads(FIXTURE.read_text(encoding="utf-8"))["funcs"]
        for k in only:
            paths = sorted({tuple(p) for p in old.get(k, {}).get("paths", []) + rec[k]["paths"]})
            rec[k] = {**rec[k], "paths": [list(p) for p in paths], "empty": not paths}
        rec = {**old, **{k: rec[k] for k in only}}
    head = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    FIXTURE.parent.mkdir(parents=True, exist_ok=True)
    FIXTURE.write_text(json.dumps({"note": "Faz 12 A1: yalniz anahtar yollari (deger yok); --record ile uretilir.",
                                   "git_head": head, "seeded_prediction_model": seeded if not only else json.loads(
                                       FIXTURE.read_text(encoding="utf-8"))["seeded_prediction_model"], "funcs": rec},
                                  indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"kayit: {FIXTURE.relative_to(ROOT)} ({len(rec)} islev; bos: "
          f"{sorted(k for k, v in rec.items() if v['empty'])})")


# ── test ─────────────────────────────────────────────────────────────────────────────────────────────────────────────
def findings(reads, shapes, oa, rec):
    miss, unverified, untracked = [], [], []
    for r in reads:
        base = r.api.split("<-", 1)[0]
        paths = [p for p in r.paths if "?" not in p]
        if not paths:
            untracked.append((r.file, r.line, base))
            continue
        sch, src = schema_for(base, shapes, oa, rec)
        if sch is None:
            unverified.append((r.file, r.line, base))
            continue
        grouped = set().union(*r.groups) if r.groups else set()
        for p in paths:
            if p not in grouped and not covered(p, sch):
                miss.append((r.file, base, ".".join(p), r.paths[p], src, r.line))
        for g in r.groups:                                   # yedek zinciri: biri yeterli
            if not any(covered(p, sch) for p in g if "?" not in p):
                miss.append((r.file, base, "|".join(sorted(".".join(p) for p in g)), "soft", src, r.line))
    return miss, unverified, untracked


def main() -> None:
    tmp = isolate_env()
    if "--record" in sys.argv:
        record(tmp, [a for a in sys.argv[1:] if not a.startswith("--")])
        return
    rec = json.loads(FIXTURE.read_text(encoding="utf-8"))["funcs"] if FIXTURE.exists() else {}
    shapes = client_shapes()
    oa = openapi_schemas()
    reads = [r for f in PAGES for r in CK.scan(f)]
    check("1a kapsam: arsive gidecek sayfalar taranmiyor", not any(r.file in OUT_OF_SCOPE for r in reads))
    miss, unverified, untracked = findings(reads, shapes, oa, rec)
    keys = {(f, a, p) for f, a, p, *_ in miss}
    new = sorted(k for k in keys if k not in KNOWN)
    stale = sorted(k for k in KNOWN if k not in keys)
    check("3a yeni sozlesme bulgusu yok", not new, json.dumps(
        [m for m in miss if (m[0], m[1], m[2]) in set(new)], ensure_ascii=False))
    check("3b KNOWN listesi guncel (duzelen bulgu silinmis)", not stale, str(stale))
    # 4. mutasyon: sentetik sayfa
    tmpd = Path(tempfile.mkdtemp(prefix="rlt_contract_mut_"))
    fake = tmpd / "fake_page.py"
    fake.write_text("def cb():\n    g = api.get_gold_prices()\n    return g.get('price_try'), g.get('fetched_at')\n",
                    encoding="utf-8")
    fm, _, _ = findings(CK.scan(fake), shapes, oa, rec)
    check("4a mutasyon: semada olmayan anahtar yakalanir, olan yakalanmaz",
          [m[2] for m in fm] == ["price_try"], str(fm))
    n_paths = sum(len([p for p in r.paths if "?" not in p]) for r in reads)
    print(f"\nkapsam: {len(reads)} cagri noktasi, {n_paths} okunan yol; bulgu {len(miss)} (KNOWN {len(KNOWN)}); "
          f"sema yok/bos {len(unverified)}: {sorted({u[2] for u in unverified})}; statik izlenemeyen {len(untracked)}")
    for m in sorted(miss):
        print("  bulgu", m)
    print(f"\n{passed} gecti, {failed} kaldi")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
