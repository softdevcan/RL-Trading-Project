"""
Faz 12 C1 — pano iletim katmani (plan phase-12-b3-journey.md §5.3, §8 adim 3; denetim U7, U8, U24, U25, U33, U38, U39).

Soru: bir API cagrisi basarisiz olunca kullanici bunu goruyor mu, yoksa sayfa "kayit yok / kapali / baslamadi" gibi
gecerli bir durum mu gosteriyor?

  1. Result: hata ile bos sonuc ayri; dogruluk degeri yok; basarisiz sonucun verisi okunamaz; neden cumleleri.
  2. Zaman asimi gercek: yavas uc beklenen surede birakilir. Uctaki istisna disari firlamaz, 500 olur; ic metin sizmaz.
  3. Hata matrisi: kalan sayfalarin API kullanan her geri cagirmasi dort hatayla (500, 403, 401, sure asimi) kosulur:
     sunucunun nedeni ekranda, gecerli durum cumlesi gorunmez. Kapsam olculur: kalan her `api.*` islevi en az bir kez bozulur.
  4. Basarili ve bos yanit hata gibi gorunmez (ters yon).
  5. Kullanicilar: dugme gorulen durumu degistirir (U38), ikinci okuma yok.
  6. Mandal: kalan sayfalarda tipli olmayan cagri yalniz AZALABILIR; arsiv yardimcilarini kullanan islev listesi buyuyemez.
  7. Oturum bitince: geri cagirma 401, sayfa yenilemesi /login?next=<sayfa>; bekci betigi sayfada yuklu.

Calistirma: python tests/test_transport.py     (~15 sn; ag yok, gecici kimlik veritabani)
"""
from __future__ import annotations

import ast
import os
import shutil
import sys
import tempfile
import time
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)
_TMP = tempfile.mkdtemp(prefix="rlt_transport_")
os.environ.update(AUTH_DB_URL=f"sqlite:///{os.path.join(_TMP, 'auth.db').replace(os.sep, '/')}",
                  JWT_SECRET_KEY="test-secret-key-not-for-production", AUTH_ENABLED="True",
                  WORKSPACES_DIR=os.path.join(_TMP, "workspaces"), BOOTSTRAP_ADMIN_EMAIL="", BOOTSTRAP_ADMIN_PASSWORD="")
os.environ.pop("MARL_FORWARD_AUTORUN", None)

import httpx  # noqa: E402
from fastapi import FastAPI, HTTPException  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

import dashboard.api_client as api  # noqa: E402
from dashboard.components import srv_store, topbar  # noqa: E402
from dashboard.pages import (account, data, generations, home, jobs, portfolio, portfolio_new, portfolios,  # noqa: E402
                             simulation, simulation_m9, strategies, users)

passed = failed = 0
Result = api.Result


def check(name, ok, detail=""):
    global passed, failed
    print(f"[{'OK' if ok else 'FAIL'}] {name}" + (f" {detail}" if detail and not ok else ""))
    passed, failed = passed + bool(ok), failed + (not ok)


def raises(exc, f):
    try:
        f()
    except exc:
        return True
    return False


class Recorder:
    """Dash uygulamasi yerine: geri cagirmalari adiyla toplar."""

    def __init__(self):
        self.fns = {}

    def callback(self, *a, **k):
        return lambda f: self.fns.setdefault(f.__name__, f)

    def clientside_callback(self, *a, **k):
        pass


def fns(mod):
    r = Recorder()
    mod.register_callbacks(r)
    return r.fns


# ── 1, 2: iletim ─────────────────────────────────────────────────────────────────────────────────────────────────────
def transport_checks():
    ok, empty, bad = Result(200, {"a": 1}), Result(200, []), Result(500)
    check("1a. bos sonuc basarili, hata basarisiz; `or {}` / `if not r` TypeError; hatada .data okunamaz",
          ok.ok and empty.ok and not bad.ok and ok.data == {"a": 1} and empty.data == []
          and raises(TypeError, lambda: bad or {}) and raises(TypeError, lambda: not empty)
          and raises(RuntimeError, lambda: bad.data))
    r = {"sunucu": Result(409, {"detail": "Son araştırmacı"}).reason, "liste": Result(422, {"detail": [
            {"msg": "Value error, Geçersiz"}, {"msg": "kısa"}]}).reason,
         "403": Result(403).reason, "401": Result(401, {"detail": "Kimlik dogrulama gerekli"}).reason,
         "500": bad.reason, "sure": Result(0, timeout=30).reason}
    check("1b. neden cumleleri", r["sunucu"] == "Son araştırmacı" and r["liste"] == "Geçersiz; kısa" and "yetkiniz" in r["403"]
          and "yenile" in r["401"] and "Sunucu hatası (500)" in r["500"] and "30 saniye" in r["sure"], str(r))

    stub = FastAPI()

    @stub.get("/api/yavas")
    def slow():
        time.sleep(3)
        return {}

    @stub.get("/api/patlar")
    def boom():
        raise RuntimeError("https://ic-adres/?key=GIZLI")

    @stub.get("/api/ret")
    def refuse():
        raise HTTPException(409, "dolu")

    @stub.get("/api/liste")
    def rows():
        return {"rows": [1, 2]}
    with mock.patch.object(api, "_asgi_transport", lambda: httpx.ASGITransport(app=stub)), \
            mock.patch.object(api._api_log, "exception"):
        t0 = time.perf_counter()
        slow_r = api._fetch("GET", "/yavas", timeout=0.3)
        waited = time.perf_counter() - t0
        boom_r, ret_r = api._fetch("GET", "/patlar"), api._fetch("GET", "/ret")
        rows_r, legacy = api._fetch("GET", "/liste", unwrap="rows"), (api._get("/ret"), api._raw("GET", "/ret"))
    check("2. sure dolunca cagri birakilir (3 sn'lik uc, 0,3 sn sinir); istisna 500 olur ve metni sizmaz; ret nedeni gelir",
          slow_r.status == 0 and waited < 2 and boom_r.status == 500 and "GIZLI" not in boom_r.reason
          and ret_r.reason == "dolu" and rows_r.data == [1, 2]
          and legacy == (None, {"ok": False, "status": 409, "body": {"detail": "dolu"}}),
          str((slow_r, round(waited, 2), boom_r, ret_r, rows_r, legacy)))


# ── 3, 4: sayfalar ───────────────────────────────────────────────────────────────────────────────────────────────────
VALID = ("AUTH_ENABLED", "Kimlik doğrulama kapal", "Aktif oturum bilgisi yok", "Kayıtlı etkinlik yok", "Yeni bildirim yok",
         "Kullanıcı yok", "arşivi bu sunucuda yok", "Henüz ileri veri seansı yok", "Bu pencerede veri yok", "Veri yok",
         "Kayıtlı veri seti yok", "Veri haritası boş", "Kaynak durumu yok", "Henüz veri yok", "UNKNOWN", "0 / 126",
         "0 / 252", "güncellendi", "başlatıldı", "silindi", "yapıldı", "Portföy yüklenmedi", "eğitimine hazır",
         "Henüz açık portföyünüz yok", "Portföy bulunamadı", "henüz yok", "Önce bir strateji", "kurulu değil", "kurulu bir strateji",
         "Bu gün emir yok", "Sıradaki adım", "hiç çalışmadı", "Henüz kayıt yok", "henüz çalışmadı", "indirilmemiş", "kayıt yok")


def trig(id_, value=1):
    return SimpleNamespace(triggered_id=id_, triggered=[{"value": value}])


def scenarios():
    """(ad, geri cagirma ciktisini ureten islev). Her biri `api._fetch` bozukken kosulur."""
    A, U, D, H, S, M, T = (fns(m) for m in (account, users, data, home, simulation, simulation_m9, topbar))
    J, G = fns(jobs), fns(generations)
    V, P, N, L = (fns(m) for m in (strategies, portfolio, portfolio_new, portfolios))
    pid, info = "a" * 32, {"names": {"m8/ew": "M8 · 1/N"}, "starts": {"m8": "2026-12-21"},
                           "limits": {"min_capital": 25e3, "max_capital": 1e7}}

    def wizard():            # katalog gelir, portfoy listesi gelmez
        with mock.patch.object(api, "get_marl_catalog", lambda: Result(200, {"generations": []})):
            return portfolio_new.layout()
    ids = [{"type": "users-role-select", "id": "u1"}]

    def act(kind, **extra):
        def run():
            with mock.patch.object(users, "ctx", trig({"type": kind, "id": "u1", **extra})):
                return U["_actions"]([1], [1], [1], [1], ["user"], ids, 0)
        return run

    def data_refresh():
        with mock.patch.object(data, "ctx", trig("data-status-refresh-btn")):
            return D["refresh_status"](1, None)
    book9, book8 = {"token": "yok9", "sid": "rule/ew", "capital": 1e5}, {"token": "yok8", "sid": "rule/ew",
                                                                            "capital": 1e5, "window": "forward"}
    return [
        ("hesap", lambda: A["load_account"](0)), ("hesap adi", lambda: A["save_name"](1, "Yeni Ad", 0)),
        ("oturumlar", lambda: A["load_sessions"](0)), ("etkinlik", lambda: A["load_activity"](0)),
        ("oturum kapat", lambda: A["revoke_others"](1, 0)),
        ("kullanici listesi", lambda: U["_load"](1, 0)), ("kullanici ac", lambda: U["_create"](1, "a@b.c", "", "user", 0)),
        ("rol", act("users-save-btn")), ("parola", act("users-reset-btn")),
        ("durum", act("users-toggle-btn", active=True)), ("sil", act("users-delete-btn")),
        ("veri durumu", data_refresh), ("en eski", lambda: D["fetch_earliest"](1, "borsapy")),
        ("guncelle", lambda: D["incremental_update"](1, ["gold"], [], None, None)),
        ("tam indirme", lambda: D["full_download"](1, ["gold"], [], "2013-06-03", None, None)),
        ("gunun durumu", lambda: H["update_day"](0)), ("egitim paneli satiri", lambda: H["update_data"](0)),
        ("basla (arastirmaci)", home.research_layout), ("nesiller", lambda: G["update_table"](0)),
        ("isler", lambda: J["refresh"](0, None)), ("isler yoklama", lambda: J["refresh"](3, None)),
        ("simdi calistir", lambda: J["run_now"](1)),
        ("simulasyon gorunum", lambda: S["load_view"]("forward")), ("2026 penceresi", lambda: S["load_view"]("test2026")),
        ("portfoy", lambda: S["update_book"]("forward", "M-none", 201, 1e5)),
        ("grafik (defter dusmus)", lambda: S["update_chart"](book8, None, None, "all", "M-none", 201)),
        ("bant", lambda: S["poll"]("forward", 1)),
        ("M9 gorunum", lambda: M["load_view"](1)), ("M9 portfoy", lambda: M["update_book"]("rule/ew", 1e5)),
        ("M9 grafik (defter dusmus)", lambda: M["update_chart"](book9, None, None, "all", "rule/ew", [])),
        ("M9 bant", lambda: simulation_m9.banner(simulation.forward_status())),
        ("bildirimler", lambda: T["refresh_notifications"](0)),
        ("basla", home.start_layout), ("stratejiler", strategies.layout),
        ("strateji grafigi", lambda: V["pick_m8"]("m8/ew")), ("portfoylerim", portfolios.layout),
        ("daha eski", lambda: L["load_older"](1, pid)), ("portfoy baslat sayfasi", portfolio_new.layout),
        ("portfoy baslat sayfasi (liste)", wizard), ("portfoy olustur", lambda: N["create"](1, "m8/ew", "100.000", info)),
        ("sanal portfoy", lambda: portfolio.layout(pid)), ("portfoy gunu", lambda: P["pick_day"]("2026-12-21", pid)),
        ("portfoy kapat", lambda: P["act"](1, {"pid": pid, "action": "close"})),
        ("portfoyden vazgec", lambda: P["act"](1, {"pid": pid, "action": "cancel"})),
    ]


FAULTS = {"500": Result(500), "403": Result(403, {"detail": "Yetki yok (test)"}), "401": Result(401, {"detail": "x"}),
          "sure": Result(0, timeout=30)}
SHORT = {"grafik (defter dusmus)", "M9 grafik (defter dusmus)",      # grafik basligi: nedensiz kisa cumle
         "strateji grafigi"}


def typed_functions() -> set:
    """api_client'ta `Result` donen genel islevler."""
    tree = ast.parse((ROOT / "dashboard" / "api_client.py").read_text(encoding="utf-8"))
    return {n.name for n in tree.body if isinstance(n, ast.FunctionDef) and not n.name.startswith("_")
            and isinstance(n.returns, ast.Name) and n.returns.id == "Result"}


def page_checks():
    srv_store.clear()
    used, bad = set(), []
    typed = typed_functions()
    runs = 0
    for admin in (True, False):
        patches = [mock.patch.object(m, "is_admin", lambda a=admin: a) for m in (home, data)]
        for p in patches:
            p.start()
        for label, fault in FAULTS.items():
            def broken(name):
                def f(*a, **k):
                    used.add(name)
                    return fault
                return f
            with mock.patch.multiple(api, **{n: broken(n) for n in typed}):
                for name, run in scenarios():
                    runs += 1
                    try:
                        text = str(run())
                    except Exception as e:  # noqa: BLE001
                        bad.append((name, label, f"{type(e).__name__}: {e}"))
                        continue
                    hit = [v for v in VALID if v in text]
                    said = fault.reason in text or (name in SHORT and "alınamadı" in text)
                    if hit or not said:
                        bad.append((name, label, f"gecerli durum cumlesi {hit}" if hit else "hata soylenmiyor: " + text[:160]))
        for p in patches:
            p.stop()
    check(f"3a. hata matrisi: {runs} kosum, hicbirinde hata gecerli bir durum gibi gorunmuyor", not bad,
          "\n    " + "\n    ".join(map(str, bad[:12])))
    check(f"3b. kapsam: tipli {len(typed)} islevin hepsi en az bir kez bozuldu", used == typed, str(sorted(typed - used)))
    with mock.patch.multiple(api, get_marl_forward_status=lambda: Result(0, timeout=30)):
        s = simulation.forward_status()
        page = str(simulation.layout())
        poll_off = fns(simulation)["poll"]("forward", 1)[1]
    check("3c. durum okunamayinca pencere 'ileri veri'de kalir (U8) ve yoklama kapanmaz",
          "error" in s and "value='forward'" in page and "Geçmiş pencere" not in page and type(poll_off).__name__ == "NoUpdate",
          str((s, type(poll_off).__name__)))

    empty = {"get_own_activity": Result(200, []), "get_own_sessions": Result(200, {"sessions": []}),
             "get_notifications": Result(200, []), "list_users": Result(200, []), "get_audit_log": Result(200, []),
             "get_marl_m9_view": Result(200, {"dates": []}), "get_marl_forward_view": Result(200, {"dates": []}),
             "get_virtual_portfolios": Result(200, {"open": [], "closed": [], "closed_total": 0, "next": None, "unreadable": [],
                                                    "freshness": {"state": "yok", "last_update": None},
                                                    "limits": {"open": 0, "max_open": 5}})}
    with mock.patch.multiple(api, **{k: (lambda *a, _v=v, **kw: _v) for k, v in empty.items()}):
        A, U, T = fns(account), fns(users), fns(topbar)
        txt = [str(A["load_activity"](0)), str(A["load_sessions"](0)), str(T["refresh_notifications"](0)),
               str(U["_load"](1, 0)), str(fns(simulation_m9)["load_view"](1)), str(fns(simulation)["load_view"]("test2026")),
               str(portfolios.layout()), str(home.start_layout())]
    want = ["Kayıtlı etkinlik yok", "Aktif oturum bilgisi yok", "Yeni bildirim yok", "Kullanıcı yok",
            "Henüz ileri veri seansı yok", "Bu pencerede veri yok", "Henüz açık portföyünüz yok", "Sıradaki adım"]
    wrong = [(w, t[:120]) for w, t in zip(want, txt) if w not in t or "alınamadı" in t]
    check("4. bos ama basarili yanit hata gibi gorunmuyor", not wrong, str(wrong))

    sent = []
    with mock.patch.multiple(api, update_user=lambda uid, p: sent.append((uid, p)) or Result(200, {"user": {}}),
                             list_users=lambda: sent.append("OKUMA") or Result(500)):
        for shown in (True, False):
            with mock.patch.object(users, "ctx", trig({"type": "users-toggle-btn", "id": "u1", "active": shown})):
                fns(users)["_actions"]([1], [1], [1], [1], ["user"], [{"type": "users-role-select", "id": "u1"}], 0)
    btn = str(users._user_row({"id": "u1", "is_active": False}))
    check("5. aktif/pasif dugmesi gorulen durumu degistirir, ikinci okuma yok (U38)",
          sent == [("u1", {"is_active": False}), ("u1", {"is_active": True})] and "'active': False" in btn, str(sent))


# ── 6: mandal ────────────────────────────────────────────────────────────────────────────────────────────────────────
# Arsive gidecek sayfalarin islevleri (K-F12-5). Liste yalniz KISALIR.
LEGACY = {
    "apply_decision", "apply_decision_raw", "cancel_hyperopt_study", "cross_validate", "delete_hyperopt_study",
    "delete_model", "evaluate_prediction", "generate_report", "get_best_models", "get_config_algorithms",
    "get_config_feature_groups", "get_config_phases", "get_config_reward_types", "get_daily_decision", "get_data_info",
    "get_data_status", "get_decisions_history", "get_gold_history", "get_gold_prices", "get_hyperopt_data_range",
    "get_hyperopt_progress", "get_hyperopt_studies", "get_hyperopt_study", "get_latest_portfolio", "get_model_comparison",
    "get_model_metrics", "get_models", "get_portfolio", "get_portfolio_history", "get_prediction_active_trainings",
    "get_prediction_chart_data", "get_prediction_history", "get_prediction_models", "get_prediction_performance",
    "get_prediction_symbols", "get_prediction_train_status", "get_price_history", "get_search_spaces",
    "get_training_estimate", "get_training_status", "make_prediction", "optimize_prediction", "reset_portfolio",
    "start_hyperopt", "start_training", "train_ensemble", "train_prediction",
}
KEPT = [ROOT / "dashboard" / "pages" / f"{m}.py" for m in (
    "account", "data", "experiments", "generations", "guide", "home", "jobs", "portfolio", "portfolio_new", "portfolios",
    "simulation", "simulation_m9", "strategies", "users")] + sorted((ROOT / "dashboard" / "components").glob("*.py"))


def api_calls(src: str) -> set:
    return {n.func.attr for n in ast.walk(ast.parse(src)) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
            and isinstance(n.func.value, ast.Name) and n.func.value.id == "api"}


def ratchet_checks():
    src = (ROOT / "dashboard" / "api_client.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    old = {f.name for f in tree.body if isinstance(f, ast.FunctionDef) and not f.name.startswith("_")
           and any(isinstance(c, ast.Call) and isinstance(c.func, ast.Name) and c.func.id in ("_get", "_post", "_raw")
                   for c in ast.walk(f))}
    check(f"6a. eski yardimcilari kullanan islevler listede ve yeni eklenmemis ({len(old)})", old == LEGACY,
          f"yeni {sorted(old - LEGACY)}, kalkmis (listeden silin) {sorted(LEGACY - old)}")
    typed = typed_functions()
    untyped = {(f.name, c) for f in KEPT for c in api_calls(f.read_text(encoding="utf-8")) - typed if c != "Result"}
    check("6b. kalan sayfalarda tipli olmayan cagri yok", not untyped, str(sorted(untyped)))


# ── 7: oturum ────────────────────────────────────────────────────────────────────────────────────────────────────────
def session_checks():
    from app.auth import security
    from app.auth.db import init_db, reset_engine, session_scope
    from app.auth.models import Role
    from app.auth.service import create_user
    from app.core.config import get_settings
    get_settings.cache_clear()
    reset_engine()
    security.reset_secret_cache()
    init_db()
    with session_scope() as db:
        create_user(db, email="u@test.local", password="TestPass12", full_name="U", role=Role.USER, created_by="test",
                    must_change_password=False)
    from app.main import app
    js = (ROOT / "dashboard" / "assets" / "session-guard.js").read_text(encoding="utf-8")
    with TestClient(app, follow_redirects=False) as c:
        cb = c.post("/dash/_dash-update-component", json={}, headers={"X-Requested-With": "XMLHttpRequest"})
        page = c.get("/dash/simulation", headers={"Accept": "text/html"})
        c.post("/auth/login", json={"email": "u@test.local", "password": "TestPass12"})
        index = c.get("/dash/", headers={"Accept": "text/html"}).text
    check("7. oturum yokken geri cagirma 401, sayfa /login?next=<sayfa>; bekci betigi sayfada ve 401'i dinliyor",
          cb.status_code == 401 and page.status_code == 302 and page.headers["location"] == "/login?next=/dash/simulation"
          and "session-guard" in index and "=== 401" in js and "_dash-update-component" in js and "location.reload" in js,
          str((cb.status_code, page.status_code, page.headers.get("location"), "session-guard" in index)))
    reset_engine()


if __name__ == "__main__":
    try:
        transport_checks()
        page_checks()
        ratchet_checks()
        session_checks()
    finally:
        shutil.rmtree(_TMP, ignore_errors=True)
    print(f"\n{'=' * 60}\nSonuc: {passed} gecti, {failed} kaldi")
    raise SystemExit(1 if failed else 0)
