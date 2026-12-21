"""Auth katmani ucdan uca duman testi (pytest degil, dogrudan `python` ile).

    python tests/test_auth.py

Gecici bir SQLite DB kullanir; proje verisine dokunmaz.
"""

from __future__ import annotations

import os
import shutil
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# --- Izole ortam: gercek auth.db ve workspaces/ dizinine dokunma ------------
_TMP = tempfile.mkdtemp(prefix="rlt_auth_test_")
os.environ["AUTH_DB_URL"] = f"sqlite:///{os.path.join(_TMP, 'auth.db').replace(os.sep, '/')}"
os.environ["JWT_SECRET_KEY"] = "test-secret-key-not-for-production"
os.environ["AUTH_ENABLED"] = "True"
os.environ["WORKSPACES_DIR"] = os.path.join(_TMP, "workspaces")
os.environ["BOOTSTRAP_ADMIN_EMAIL"] = ""
os.environ["BOOTSTRAP_ADMIN_PASSWORD"] = ""

from app.core.config import get_settings  # noqa: E402

get_settings.cache_clear()

from fastapi.testclient import TestClient  # noqa: E402

from app.auth.db import init_db, reset_engine, session_scope  # noqa: E402
from app.auth.models import Role  # noqa: E402
from app.auth.service import create_user  # noqa: E402
from app.auth import security  # noqa: E402

PASSED: list[str] = []
FAILED: list[str] = []


def check(name: str, condition: bool, detail: str = "") -> None:
    if condition:
        PASSED.append(name)
        print(f"  [OK]   {name}")
    else:
        FAILED.append(name)
        print(f"  [FAIL] {name} {detail}")


def run_create_admin(*argv: str, password: str, answer: str = "e") -> int:
    """`scripts/create_admin.py`'yi ayni surecte, istemleri sahte yanitlarla kosturur."""
    import importlib.util
    from unittest import mock
    path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts", "create_admin.py")
    spec = importlib.util.spec_from_file_location("create_admin_under_test", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    with mock.patch.object(sys, "argv", ["create_admin.py", *argv]), \
            mock.patch.object(module, "prompt_password", lambda: password), \
            mock.patch("builtins.input", lambda _="": answer):
        return module.main()


def account_state(email: str) -> dict:
    """Hesabin rolu, acik oturum sayisi ve denetim kayitlari (eylem, ayrinti)."""
    import json
    from sqlalchemy import select
    from app.auth.models import AuditLog
    from app.auth.service import get_user_by_email, list_sessions
    with session_scope() as db:
        user = get_user_by_email(db, email)
        if user is None:
            return {"role": None, "sessions": 0, "audit": []}
        rows = db.execute(select(AuditLog).where(AuditLog.target == email).order_by(AuditLog.id)).scalars()
        return {"role": user.role, "sessions": len(list_sessions(db, user.id)),
                "audit": [(a.action, json.loads(a.detail) if a.detail else {}) for a in rows]}


def renewal_checks(c: TestClient) -> None:
    """Erisim jetonunun suresi dolduktan sonraki ILK istek (Faz 12 GY2, denetim U24).

    Iki bicim: "dustu" (tarayici suresi gecen cerezi gondermez) ve "bayat" (cerez duruyor, jetonun suresi gecmis).
    """
    from unittest import mock
    from flask import Flask
    import dashboard.api_client as api
    from app.auth import routes
    from app.auth.service import get_user_by_email
    from app.auth.workspace import use_workspace

    who, password = "yenile@test.local", "RenewPass123"
    with session_scope() as db:
        create_user(db, email=who, password=password, role=Role.USER, created_by="test", must_change_password=False)
        uid = get_user_by_email(db, who).id
    with mock.patch.object(get_settings(), "ACCESS_TOKEN_EXPIRE_MINUTES", -1):
        stale = security.create_access_token(uid, who, Role.USER)

    def expired(form: str) -> dict:
        """Yeni giris yapar; erisimi dolmus bir tarayicinin ilk istegindeki basliklari dondurur."""
        c.cookies.clear()
        routes._login_hits.clear()                    # IP basina giris siniri bu bolumun konusu degil
        c.post("/auth/login", json={"email": who, "password": password})
        refresh, csrf = c.cookies.get("rlt_refresh"), c.cookies.get("rlt_csrf")
        c.cookies.clear()
        cookie = f"rlt_refresh={refresh}; rlt_csrf={csrf}" + (f"; rlt_session={stale}" if form == "bayat" else "")
        return {"Cookie": cookie, "X-CSRF-Token": csrf}

    def active() -> int:
        return account_state(who)["sessions"]

    bad = []
    for form in ("dustu", "bayat"):
        for method, path, body in (("GET", "/api/account/me", None), ("GET", "/auth/me", None),
                                   ("PATCH", "/api/account/profile", {"full_name": "Yeni Ad"})):
            hdr, n = expired(form), active()
            first = c.request(method, path, json=body, headers=hdr)
            again = c.get("/api/account/me")          # yanittaki cerezlerle
            if (first.status_code, again.status_code, active()) != (200, 200, n):
                bad.append((form, path, first.status_code, again.status_code, active() - n))
    check("Yenilenen oturumda ilk API istegi gecer, oturum sayisi artmaz", not bad, f"({bad})")

    bad = []
    for form in ("dustu", "bayat"):
        hdr, n = expired(form), active()
        r = c.post("/dash/_dash-update-component", headers=hdr, json={
            "output": "account-sessions-body.children", "outputs": {"id": "account-sessions-body", "property": "children"},
            "inputs": [{"id": "account-tick", "property": "data", "value": 0}], "changedPropIds": ["account-tick.data"]})
        if r.status_code != 200 or "bu tarayıcı" not in str(r.json()) or active() != n:
            bad.append((form, r.status_code, active() - n, r.text[:200]))
    check("Yenilenen oturumda ilk geri cagirma veriyi gosterir, yetim oturum birakmaz", not bad, f"({bad})")

    # Erisim, geri cagirma surerken dolarsa: ic cagri yenileme YAPMAZ (yeni cerez tarayiciya ulasamazdi).
    hdr, n = expired("bayat"), active()
    with Flask("t").test_request_context(headers={"Cookie": hdr["Cookie"]}), use_workspace(uid, who, Role.USER):
        inner = api.get_own_sessions()
    still = c.get("/auth/me", headers=hdr).status_code
    check("Geri cagirma surerken dolan erisimde ic cagri gecer, tarayicinin yenileme jetonu harcanmaz",
          inner.ok and [s for s in inner.data["sessions"] if s["current"]] and active() == n and still == 200,
          f"({inner.status}, {active() - n}, {still})")

    # Kapi istegi reddetse de yenilenen cerez tarayiciya gider.
    hdr = expired("dustu")
    r = c.patch("/api/account/profile", json={"full_name": "X"}, headers={"Cookie": hdr["Cookie"]})   # CSRF basligi yok
    again = c.get("/auth/me", headers={"Cookie": f"rlt_session={c.cookies.get('rlt_session')}"})
    check("Reddedilen ilk istek de yenilenen oturumu tarayiciya verir", (r.status_code, again.status_code) == (403, 200),
          f"({r.status_code}, {again.status_code})")

    # Uc kendi oturum cerezini yazdiysa kapi yenilenen cerezi ustune yazmaz.
    hdr, n = expired("dustu"), active()
    r = c.post("/auth/logout", headers=hdr)
    check("Erisim dolmusken cikis oturumu gercekten kapatir",
          r.status_code == 200 and not c.cookies.get("rlt_session") and not c.cookies.get("rlt_refresh")
          and active() == n - 1, f"({r.status_code}, {sorted(c.cookies.keys())}, {active() - n})")
    hdr = expired("dustu")
    r = c.post("/auth/change-password", headers=hdr, json={"current_password": password, "new_password": "RenewPass456"})
    refresh = c.cookies.get("rlt_refresh")
    c.cookies.clear()
    again = c.get("/auth/me", headers={"Cookie": f"rlt_refresh={refresh}"})
    check("Erisim dolmusken parola degisir; kalan tek oturum tarayicidaki",
          (r.status_code, again.status_code, active()) == (200, 200, 1), f"({r.status_code}, {again.status_code}, {active()})")


def _new_user(email: str, password: str) -> str:
    from app.auth.service import get_user_by_email
    with session_scope() as db:
        create_user(db, email=email, password=password, role=Role.USER, created_by="test", must_change_password=False)
        return get_user_by_email(db, email).id


def _open_device(c: TestClient, email: str, password: str) -> dict:
    """Yeni bir tarayici gibi giris yapar; yenileme jetonunu ve cerez basliklarini dondurur."""
    from app.auth import routes
    c.cookies.clear()
    routes._login_hits.clear()
    r = c.post("/auth/login", json={"email": email, "password": password})
    assert r.status_code == 200, r.text
    csrf = c.cookies.get("rlt_csrf")
    out = {"refresh": c.cookies.get("rlt_refresh"), "X-CSRF-Token": csrf,
           "Cookie": f"rlt_session={c.cookies.get('rlt_session')}; rlt_refresh={c.cookies.get('rlt_refresh')}; rlt_csrf={csrf}"}
    c.cookies.clear()
    return out


def _renew(c: TestClient, token: str, way: str) -> tuple[int, str | None]:
    """Yenileme jetonunu iki yoldan birinde kullanir: acik uc ya da sayfa isteginde sessiz yenileme."""
    c.cookies.clear()
    hdr = {"Cookie": f"rlt_refresh={token}"}
    r = c.post("/auth/refresh", headers=hdr) if way == "uc" else c.get("/auth/me", headers=hdr)
    fresh = c.cookies.get("rlt_refresh")
    c.cookies.clear()
    return r.status_code, fresh


WAYS = ("uc", "sessiz")


def closing_checks(c: TestClient) -> None:
    """Kapatilan oturum hemen ve butunuyle kapanir (Faz 12 guvenlik paketi).

    Her cihazda uc jeton var: simdiki, az once yenilenmis onceki ve ayni anda yenilenmis kardesi. Kasitli kapatmadan
    sonra hicbiri iki yolun hicbirinde yeni oturum acmaz.
    """
    import threading
    import time
    from datetime import timedelta
    from app.auth import service
    from app.auth.models import AuditLog, SessionToken, utcnow

    who, password = "kapat@test.local", "ClosePass123"
    uid = _new_user(who, password)
    adm = _open_device(c, "admin@test.local", "AdminPass123")
    as_admin = {"Cookie": adm["Cookie"], "X-CSRF-Token": adm["X-CSRF-Token"]}

    def device() -> tuple[list[str], dict]:
        dev = _open_device(c, who, password)
        code, current = _renew(c, dev["refresh"], "uc")
        code2, sibling = _renew(c, dev["refresh"], "sessiz")          # paralel istek: kisa pencere icinde olagan
        assert (code, code2) == (200, 200), (code, code2)
        return [dev["refresh"], current, sibling], dev

    def logout(dev: dict, tokens: list[str]) -> int:
        return c.post("/auth/logout", headers={"Cookie": f"rlt_refresh={tokens[1]}"}).status_code

    def change(dev: dict, tokens: list[str]) -> int:
        nonlocal password
        old, password = password, password + "x"
        return c.post("/auth/change-password", headers={"Cookie": dev["Cookie"]},
                      json={"current_password": old, "new_password": password}).status_code

    def reset(dev: dict, tokens: list[str]) -> int:
        nonlocal password
        password += "y"
        return c.post(f"/api/admin/users/{uid}/password", headers=as_admin, json={"password": password}).status_code

    def patch(**body) -> int:
        return c.patch(f"/api/admin/users/{uid}", headers=as_admin, json=body).status_code

    ways_to_close = {
        "cikis": logout,
        "parola degisimi": change,
        "rol degisimi": lambda d, t: max(patch(role=Role.ADMIN), patch(role=Role.USER)),
        "pasiflestirip acma": lambda d, t: max(patch(is_active=False), patch(is_active=True)),
        "yonetici kapatmasi": lambda d, t: c.post(f"/api/admin/users/{uid}/revoke-sessions", headers=as_admin).status_code,
        "parola sifirlama": reset,
    }
    bad = []
    for name, close in ways_to_close.items():
        tokens, dev = device()
        other, _ = device()
        code = close(dev, tokens)
        c.cookies.clear()
        with session_scope() as db:                                   # sifirlama ilk giriste degisim ister; konu bu degil
            service.get_user(db, uid).must_change_password = False
        if code != 200:
            bad.append((name, "kapatma", code))
        bad += [(name, way, i) for i, tok in enumerate(tokens) for way in WAYS if _renew(c, tok, way)[0] != 401]
        kept = _renew(c, other[1], "uc")[0]
        if kept != (200 if name == "cikis" else 401):
            bad.append((name, "oteki cihaz", kept))
    check("Kapatilan oturumun hicbir jetonu yenilenmez; cikis oteki cihazi kapatmaz", not bad, f"({bad})")

    # Kisa pencere gectikten sonra eski jeton gelirse: butun oturumlar kapanir ve kaydi kalir, iki yolda da.
    bad = []
    for way in WAYS:
        tokens, _ = device()
        other, _ = device()
        with session_scope() as db:
            for row in db.query(SessionToken).filter(SessionToken.user_id == uid, SessionToken.revoked_at.isnot(None)):
                row.revoked_at = utcnow() - timedelta(seconds=service.REFRESH_REUSE_GRACE_SEC + 1)
            n = db.query(AuditLog).filter(AuditLog.action == "session.reuse_detected").count()
        code = _renew(c, tokens[0], way)[0]
        with session_scope() as db:
            logged = db.query(AuditLog).filter(AuditLog.action == "session.reuse_detected").count() - n
        after = [_renew(c, t, w)[0] for t in (tokens[1], tokens[2], other[1]) for w in WAYS]
        if (code, logged, account_state(who)["sessions"], set(after)) != (401, 1, 0, {401}):
            bad.append((way, code, logged, account_state(who)["sessions"], after))
    check("Eski jeton gec gelirse butun oturumlar kapanir ve denetim kaydi kalir (iki yolda)", not bad, f"({bad})")

    # Yenileme ile kapatma cakisirsa: hangisi once yazarsa yazsin oturum kapali kalir.
    left = []
    for first in ("yenileme", "kapatma"):
        tokens, _ = device()
        wrote = threading.Event()

        def renew() -> None:
            with session_scope() as db:
                try:
                    service.rotate_session(db, tokens[0])
                except service.AuthError:
                    pass
                wrote.set()
                time.sleep(0.4 if first == "yenileme" else 0)

        def close() -> None:
            with session_scope() as db:
                service.revoke_all_sessions(db, uid)
                wrote.set()
                time.sleep(0.4 if first == "kapatma" else 0)
        order = (renew, close) if first == "yenileme" else (close, renew)
        one = threading.Thread(target=order[0])
        one.start()
        wrote.wait(5)
        order[1]()
        one.join()
        left.append(account_state(who)["sessions"])
    check("Yenileme ile kapatma cakisinca da oturum kapali kalir", left == [0, 0], f"(acik kalan: {left})")


def login_guard_checks(c: TestClient, app) -> None:
    """Giris siniri gercek istemci adresine gore calisir; parola denetimi sunucuyu bekletmez, sirayla kosar."""
    import threading
    from unittest import mock
    from app.auth import routes
    from app.auth.models import AuditLog

    edge, npm = "172.71.1.1", ("172.20.0.5", 4000)          # Cloudflare kenari, sunucudaki ters vekil
    # (dogrudan baglanan, X-Forwarded-For, beklenen istemci)
    cases = [
        (npm, f"198.51.100.7, {edge}", "198.51.100.7"),                       # olagan yol
        (npm, f"203.0.113.9, 198.51.100.7, {edge}", "198.51.100.7"),          # istemcinin kendi yazdigi oge sayilmaz
        (npm, f"203.0.113.9, {edge}, {edge}", edge),                          # tek CDN adimi atlanir
        (npm, "203.0.113.9, 198.51.100.7", "198.51.100.7"),                   # CDN'siz vekil
        (npm, "203.0.113.9, 172.20.0.1", "172.20.0.1"),                       # tek ozel adim atlanir
        (npm, "2001:db8::7, 2606:4700::1", "2001:db8::7"),
        (npm, None, npm[0]),
        (("198.51.100.7", 1), "203.0.113.9", "198.51.100.7"),                 # vekilsiz: baslik okunmaz
        (("testclient", 1), "203.0.113.9", "testclient"),
    ]
    from starlette.requests import Request
    from app.auth.client_ip import client_ip
    bad = []
    for peer, fwd, want in cases:
        headers = [(b"x-forwarded-for", fwd.encode())] if fwd else []
        got = client_ip(Request({"type": "http", "client": peer, "headers": headers}))
        if got != want:
            bad.append((peer[0], fwd, got, want))
    check("Istemci adresi vekil zincirinin sonundan okunur", not bad, f"({bad})")

    routes._login_hits.clear()
    proxied = TestClient(app, base_url="http://test", follow_redirects=False, client=npm)
    with mock.patch.object(security.bcrypt, "checkpw", lambda *_: False):
        codes = [proxied.post("/auth/login", json={"email": f"yok{i}@test.local", "password": "x"},
                              headers={"X-Forwarded-For": f"203.0.113.{i}, 198.51.100.7, {edge}"}).status_code
                 for i in range(routes._LOGIN_MAX_PER_IP + 1)]
        v6 = [proxied.post("/auth/login", json={"email": f"yok{i}@test.local", "password": "x"},
                           headers={"X-Forwarded-For": f"2001:db8:1:2::{i + 1:x}, {edge}"}).status_code
              for i in range(routes._LOGIN_MAX_PER_IP + 1)]
    with session_scope() as db:
        ips = {a.ip for a in db.query(AuditLog).filter(AuditLog.email.like("yok%@test.local"))}
    want = [401] * routes._LOGIN_MAX_PER_IP + [429]
    check("Giris siniri baslik degistirilerek asilmaz; denetim kaydinda gercek adres var",
          codes == want and v6 == want and {i for i in ips if ":" not in i} == {"198.51.100.7"}, f"({codes}; {v6}; {ips})")

    # Parola denetimi surerken sunucu baska istege yanit verir.
    who, password = "bekle@test.local", "WaitPass123"
    _new_user(who, password)
    dev = _open_device(c, who, password)
    real, entered, release, threads = security.bcrypt.checkpw, threading.Event(), threading.Event(), []
    slow = {
        "giris": lambda: c.post("/auth/login", json={"email": who, "password": "yanlis"}),
        "parola degisimi": lambda: c.post("/auth/change-password", headers={"Cookie": dev["Cookie"]},
                                          json={"current_password": "yanlis", "new_password": "Baska12345"}),
    }
    bad = []
    for name, call in slow.items():
        entered.clear(), release.clear()

        def held(*a):
            entered.set()
            return release.wait(5) and real(*a)
        with mock.patch.object(security.bcrypt, "checkpw", held):
            t = threading.Thread(target=call)
            t.start()
            entered.wait(10)
            done = threading.Event()
            h = threading.Thread(target=lambda: (c.get("/health"), done.set()))
            h.start()
            if not done.wait(2):
                bad.append(name)
            release.set()
            t.join(), h.join()
    check("Parola denetimi surerken sunucu baska istege yanit verir", not bad, f"(bekleten: {bad})")

    # Es zamanli denemeler hesap kilidini asamaz; kayitli ve kayitsiz adres ayni isi yapar.
    c.cookies.clear()
    routes._login_hits.clear()
    calls: list[str] = []

    def counted(fn, label):
        return lambda *a, **k: (calls.append(label), fn(*a, **k))[1]
    with mock.patch.object(security.bcrypt, "checkpw", counted(real, "denetle")), \
            mock.patch.object(security.bcrypt, "hashpw", counted(security.bcrypt.hashpw, "uret")):
        work = {}
        for email in (who, "hicyok@test.local"):
            calls.clear()
            c.post("/auth/login", json={"email": email, "password": "yanlis"})
            work[email] = list(calls)
        calls.clear()
        _new_user("kilit@test.local", password)
        calls.clear()
        routes._login_hits.clear()
        threads = [threading.Thread(target=lambda: c.post("/auth/login", json={"email": "kilit@test.local", "password": "yanlis"}))
                   for _ in range(12)]
        [t.start() for t in threads], [t.join() for t in threads]
    tried = calls.count("denetle")
    check("Kayitli ve kayitsiz adreste ayni parola isi yapilir", work[who] == work["hicyok@test.local"] == ["denetle"], f"({work})")
    check("Es zamanli denemeler hesap kilidini asamaz", tried == get_settings().LOGIN_MAX_ATTEMPTS, f"(denenen parola: {tried})")


def main() -> int:
    reset_engine()
    security.reset_secret_cache()
    init_db()

    with session_scope() as db:
        create_user(db, email="admin@test.local", password="AdminPass123",
                    role=Role.ADMIN, created_by="test", must_change_password=False)
        create_user(db, email="standart@test.local", password="ViewerPass123",
                    role=Role.USER, created_by="test", must_change_password=False)

    from app.main import app  # auth middleware yuklu FastAPI uygulamasi

    # TestClient: ASGI uygulamasini senkron olarak surer, cerezleri saklar.
    with TestClient(app, base_url="http://test", follow_redirects=False) as c:

        print("\n1) Korumasiz erisim engelleniyor mu")
        r = c.get("/api/account/me")
        check("API kimliksiz -> 401", r.status_code == 401, f"(got {r.status_code})")

        r = c.get("/dash/", headers={"accept": "text/html"})
        check("Dash kimliksiz -> /login yonlendirme",
              r.status_code == 302 and "/login" in r.headers.get("location", ""),
              f"(got {r.status_code} {r.headers.get('location')})")

        r = c.get("/login")
        check("/login herkese acik", r.status_code == 200)

        r = c.get("/health")
        check("/health acik (healthcheck)", r.status_code == 200)

        print("\n2) Hatali giris")
        r = c.post("/auth/login", json={"email": "admin@test.local", "password": "yanlis"})
        check("Yanlis parola -> 401", r.status_code == 401, f"(got {r.status_code})")
        check("Cerez verilmedi", c.cookies.get("rlt_session") is None)

        print("\n3) Basarili giris")
        r = c.post("/auth/login", json={"email": "admin@test.local", "password": "AdminPass123"})
        check("Giris -> 200", r.status_code == 200, f"(got {r.status_code}: {r.text[:120]})")
        check("Oturum cerezi set edildi", c.cookies.get("rlt_session") is not None)
        check("CSRF cerezi set edildi", c.cookies.get("rlt_csrf") is not None)
        csrf = c.cookies.get("rlt_csrf")

        r = c.get("/auth/me")
        me = r.json() if r.status_code == 200 else {}
        check("/auth/me admin dondu", me.get("email") == "admin@test.local" and me.get("role") == "admin",
              f"(got {me})")
        check("Parola hash'i disari sizmiyor", "password_hash" not in me)

        r = c.get("/api/account/me")
        check("Giris sonrasi API erisimi", r.status_code == 200, f"(got {r.status_code})")

        print("\n4) CSRF korumasi")
        # Eskiden /api/trading/data/generate kullaniliyordu (Faz 9 §9.13'te kaldirildi).
        # CSRF middleware rota eslesmesinden ONCE calistigi icin var olmayan bir uc da
        # 403 donerdi; kontrol bu yuzden asagida basligiyla 201 alan AYNI uca bakar ve
        # reddedilen istegin yan etkisi olmadigini dogrular.
        r = c.post("/api/admin/users", json={"email": "csrf@test.local", "role": "user"})
        check("CSRF header'siz POST -> 403", r.status_code == 403, f"(got {r.status_code})")
        r = c.get("/api/admin/users")
        emails = [u.get("email") for u in r.json().get("users", [])] if r.status_code == 200 else None
        check("Reddedilen POST kullanici acmadi",
              emails is not None and "csrf@test.local" not in emails, f"(got {r.status_code}: {emails})")

        print("\n5) Yetkilendirme (RBAC)")
        r = c.get("/api/admin/users")
        check("Admin kullanici listesini gorur", r.status_code == 200, f"(got {r.status_code})")

        r = c.post("/api/admin/users",
                   json={"email": "new@test.local", "role": "user"},
                   headers={"X-CSRF-Token": csrf})
        created = r.json() if r.status_code == 201 else {}
        check("Admin kullanici acabiliyor", r.status_code == 201, f"(got {r.status_code}: {r.text[:160]})")
        check("Gecici parola tek seferlik donuyor", bool(created.get("temporary_password")))
        check("Calisma alani olusturuldu",
              bool(created.get("workspace")) and os.path.isdir(created["workspace"]),
              f"(got {created.get('workspace')})")

        c.post("/auth/logout", headers={"X-CSRF-Token": csrf})
        c.cookies.clear()

        r = c.post("/auth/login", json={"email": "standart@test.local", "password": "ViewerPass123"})
        check("Standart kullanici giris yapabiliyor", r.status_code == 200)
        r = c.get("/api/admin/users")
        check("Standart kullanici yonetim ucuna erisemiyor -> 403", r.status_code == 403, f"(got {r.status_code})")
        r = c.get("/openapi.json")
        check("Standart kullanici /openapi.json goremiyor -> 403", r.status_code == 403, f"(got {r.status_code})")

        print("\n6) Ilk giriste parola degistirme zorunlulugu")
        c.cookies.clear()
        temp_password = created.get("temporary_password", "")
        r = c.post("/auth/login", json={"email": "new@test.local", "password": temp_password})
        body = r.json() if r.status_code == 200 else {}
        check("Yeni kullanici giris yapti", r.status_code == 200, f"(got {r.status_code})")
        check("change-password'e yonlendiriliyor", body.get("next") == "/change-password", f"(got {body.get('next')})")
        r = c.get("/api/account/me")          # standart role acik uc: ret yalniz parola kosulundan
        check("Parola degistirmeden API kapali -> 403", r.status_code == 403, f"(got {r.status_code})")

        r = c.post("/auth/change-password",
                   json={"current_password": temp_password, "new_password": "BrandNew123"},
                   headers={"X-CSRF-Token": c.cookies.get("rlt_csrf")})
        check("Parola degistirildi", r.status_code == 200, f"(got {r.status_code}: {r.text[:160]})")
        r = c.get("/api/account/me")
        check("Degisiklik sonrasi API acildi", r.status_code == 200, f"(got {r.status_code})")

        print("\n7) Zayif parola reddi")
        c.cookies.clear()
        c.post("/auth/login", json={"email": "admin@test.local", "password": "AdminPass123"})
        r = c.post("/api/admin/users",
                   json={"email": "weak@test.local", "password": "12345"},
                   headers={"X-CSRF-Token": c.cookies.get("rlt_csrf")})
        check("Zayif parola reddedildi -> 400", r.status_code == 400, f"(got {r.status_code})")

        print("\n8) Cikis")
        r = c.post("/auth/logout", headers={"X-CSRF-Token": c.cookies.get("rlt_csrf")})
        check("Cikis 200", r.status_code == 200)
        c.cookies.clear()
        r = c.get("/api/account/me")
        check("Cikis sonrasi API kapali", r.status_code == 401, f"(got {r.status_code})")

        print("\n9) create_admin.py: rol yalniz acikca istenince degisir")
        who = "new@test.local"   # role=user; 6. bolumde acilan oturumu duruyor
        before = account_state(who)
        rc = run_create_admin("--email", who, "--reset-password", password="ResetPass123")
        after = account_state(who)
        check("Rolsuz sifirlama rolu korur", rc == 0 and before["role"] == after["role"] == Role.USER,
              f"(rc {rc}; {before['role']} -> {after['role']})")
        check("Sifirlama acik oturumlari kapatir", before["sessions"] > 0 and after["sessions"] == 0,
              f"({before['sessions']} -> {after['sessions']})")
        c.cookies.clear()
        r = c.post("/auth/login", json={"email": who, "password": "ResetPass123"})
        check("Yeni parola gecerli", r.status_code == 200, f"(got {r.status_code})")

        rc = run_create_admin("--email", who, password="ResetPass456")   # istemdeki 'e' yolu
        check("Istemle sifirlama da rolu korur", rc == 0 and account_state(who)["role"] == Role.USER)

        rc = run_create_admin("--email", who, "--reset-password", "--role", "admin", password="ResetPass789")
        state = account_state(who)
        changes = [d for action, d in state["audit"] if action == "user.update" and d.get("via") == "cli"]
        check("Acik --role degisir ve eski/yeni rol kaydedilir",
              rc == 0 and state["role"] == Role.ADMIN
              and [(d.get("old_role"), d.get("role")) for d in changes] == [(Role.USER, Role.ADMIN)],
              f"({state['role']}; {changes})")

        rc = run_create_admin("--email", "yazimhatasi@test.local", "--reset-password", password="ResetPass123")
        check("Kayitsiz e-postada sifirlama hesap acmaz",
              rc == 1 and account_state("yazimhatasi@test.local")["role"] is None, f"(rc {rc})")
        rc = run_create_admin("--email", "ilk@test.local", password="FirstPass123")
        check("Yeni hesapta varsayilan rol admin", rc == 0 and account_state("ilk@test.local")["role"] == Role.ADMIN)

        print("\n10) Oturum sessizce yenilenirken ilk istek")
        renewal_checks(c)

        print("\n11) Kapatilan oturum")
        closing_checks(c)

        print("\n12) Giris siniri ve parola denetimi")
        login_guard_checks(c, app)

    print("\n" + "=" * 60)
    print(f"  Gecen: {len(PASSED)}   Kalan: {len(FAILED)}")
    if FAILED:
        for name in FAILED:
            print(f"   - {name}")
    print("=" * 60)
    return 1 if FAILED else 0


if __name__ == "__main__":
    try:
        code = main()
    finally:
        shutil.rmtree(_TMP, ignore_errors=True)
    raise SystemExit(code)
