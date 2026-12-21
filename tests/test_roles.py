"""Faz 12 B2: iki rol (arastirmaci = admin, standart kullanici = user). Bagimsiz betik; ag yok.

    python tests/test_roles.py

Ne dogrular:
  1. Goc: eski `viewer` hesabi acilista `user` olur, oturumlari kapanir, denetim kaydi yazilir; ikinci acilis bir sey yapmaz.
  2. API: uygulamadaki HER /api ve /items ucu tek tek istenir. Standart kullaniciya acik olanlar asagidaki listeyle birebir
     ayni; kalan hepsi 403, oturumsuz hepsi 401. Yeni uc eklenince liste bilincli guncellenmeden acik kalamaz.
     Arastirmaci ayni uclarda 403 almaz (okuma uclari). Canli ilerleme baglantisi (websocket) da rol ister.
  3. Sayfalar: rota tablosundaki her sayfa iki rolle acilir; standart kullaniciya kapali olanlar "Yetkisiz erisim".
     Menu, arama, kirinti ve siradaki adim kapali sayfayi gostermez; zil yalniz arastirmacida.
  4. Strateji vitrini: nesil basina 1 ogrenen + 4 kural, sabit sira; yukte tohum, kol ya da uye anahtari yok; kisa
     pencerede Sharpe yok; katalog disi kimlik reddedilir. Guncellik: gunluk kayitlarindan, hafta sonu ve uyari kurallari.
  5. Rol degisimi hesabin oturumlarini kapatir; kalkan rol API'den ve betikten verilemez.
  6. Standart kullaniciya acik her sayfa yalniz ona acik uclari cagirir (403 uretmez); hicbirinde tohum, kol ya da uye
     kimligi ve arastirmaci sayfalarina baglanti yok.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import sys
import tempfile
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

_TMP = tempfile.mkdtemp(prefix="rlt_roles_")
os.environ.update({"AUTH_DB_URL": f"sqlite:///{os.path.join(_TMP, 'auth.db').replace(os.sep, '/')}",
                   "JWT_SECRET_KEY": "test-secret-key-not-for-production", "AUTH_ENABLED": "True",
                   "WORKSPACES_DIR": os.path.join(_TMP, "workspaces"), "BOOTSTRAP_ADMIN_EMAIL": "",
                   "BOOTSTRAP_ADMIN_PASSWORD": ""})
os.environ.pop("MARL_FORWARD_AUTORUN", None)

from app.core.config import get_settings  # noqa: E402

get_settings.cache_clear()

from fastapi.routing import APIRoute, APIWebSocketRoute  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from starlette.websockets import WebSocketDisconnect  # noqa: E402

from app.auth import security  # noqa: E402
from app.auth.db import init_db, reset_engine, session_scope  # noqa: E402
from app.auth.models import AuditLog, Role, SessionToken, User  # noqa: E402
from app.auth.service import create_session, create_user  # noqa: E402

passed = failed = 0


def check(name, ok, detail=""):
    global passed, failed
    print(f"[{'OK' if ok else 'HATA'}] {name}" + (f"  {detail}" if detail and not ok else ""))
    passed, failed = passed + bool(ok), failed + (not ok)


PW = "TestPass1234"
# Standart kullaniciya acik API uclari. Liste bilincli kisa: kendi hesabi, vitrin ve kendi sanal portfoyleri.
OPEN = {
    ("GET", "/api/account/me"), ("PATCH", "/api/account/profile"), ("GET", "/api/account/sessions"),
    ("GET", "/api/account/activity"), ("GET", "/api/account/notifications"),
    ("POST", "/api/account/sessions/revoke-others"),
    ("GET", "/api/marl/catalog"),
    ("GET", "/api/portfolios"), ("POST", "/api/portfolios"), ("GET", "/api/portfolios/{pid}"),
    ("POST", "/api/portfolios/{pid}/close"), ("DELETE", "/api/portfolios/{pid}"),
}


def login(c, who):
    return c.post("/auth/login", json={"email": f"{who}@test.local", "password": PW}).status_code == 200


def hdr(c):
    return {"X-CSRF-Token": c.cookies.get("rlt_csrf") or "", "X-Requested-With": "XMLHttpRequest"}


def open_sessions(email):
    with session_scope() as db:
        u = db.query(User).filter(User.email == email).first()
        return db.query(SessionToken).filter(SessionToken.user_id == u.id, SessionToken.revoked_at.is_(None)).count()


def main():
    reset_engine()
    security.reset_secret_cache()
    init_db()
    with session_scope() as db:
        for who, role in (("arastirmaci", Role.ADMIN), ("kullanici", Role.USER), ("eski", Role.USER), ("degisen", Role.USER)):
            create_user(db, email=f"{who}@test.local", password=PW, full_name=who, role=role, created_by="test",
                        must_change_password=False)
    with session_scope() as db:            # goc oncesi durum: kalkan rol ve acik oturumu
        old = db.query(User).filter(User.email == "eski@test.local").first()
        old.role = "viewer"
        create_session(db, old)

    from app.main import _dash_app, app
    from dashboard import routes as R

    # 1 goc ----------------------------------------------------------------------------------------------------------
    def migrations():
        with session_scope() as db:
            return [json.loads(a.detail) for a in db.query(AuditLog).filter(AuditLog.target == "eski@test.local").all()]
    with TestClient(app):
        pass
    with session_scope() as db:
        role = db.query(User).filter(User.email == "eski@test.local").first().role
    first = migrations()
    with TestClient(app):
        pass
    check("1. goc: viewer -> user, oturum kapandi, denetim kaydi tek",
          role == Role.USER and open_sessions("eski@test.local") == 0 and len(first) == 1
          and first[0].get("old_role") == "viewer" and migrations() == first, f"{role} {first}")

    # 2 API ----------------------------------------------------------------------------------------------------------
    api = sorted({(m, r.path) for r in app.routes if isinstance(r, APIRoute) and r.path.startswith(("/api", "/items"))
                  for m in r.methods if m != "HEAD"} - {("GET", "/api")})      # /api: kok bilgi ucu, asagida ayri

    def call(c, method, path):
        return c.request(method, re.sub(r"\{[^}]+\}", "x", path), headers=hdr(c)).status_code

    with TestClient(app) as anon:
        leak = [x for x in api if call(anon, *x) != 401]
    with TestClient(app) as c:
        login(c, "kullanici")
        got = {x for x in api if x != ("POST", "/api/account/sessions/revoke-others") and call(c, *x) != 403}
        got |= {x for x in api if x[1].endswith("revoke-others") and call(c, *x) != 403}
        check(f"2a. {len(api)} uc: standart kullaniciya acik olanlar listeyle birebir ({len(OPEN)})", got == OPEN,
              f"fazla {sorted(got - OPEN)} eksik {sorted(OPEN - got)}")
        msg = c.get("/api/trading/models").json().get("detail", "")
        check("2b. ret nedeni rolu Turkce soyler", "Araştırmacı" in msg, msg)
        # websocket
        ws_paths = [r.path for r in app.routes if isinstance(r, APIWebSocketRoute)]

        def ws_open(client, path):
            try:
                with client.websocket_connect(re.sub(r"\{[^}]+\}", "x", path)) as s:
                    s.send_text("ping")
                    return s.receive_json().get("message_type") == "pong"
            except WebSocketDisconnect:
                return False
        ws_user = [ws_open(c, p) for p in ws_paths]
    with TestClient(app) as c:
        ws_anon = [ws_open(c, p) for p in ws_paths]
        login(c, "arastirmaci")
        ws_adm = [ws_open(c, p) for p in ws_paths]
        closed = [x for x in api if x[0] == "GET" and x not in OPEN and "gold" not in x[1] and "earliest" not in x[1]
                  and "price-history" not in x[1] and call(c, *x) in (401, 403)]
    check("2c. oturumsuz her uc 401", not leak, str(leak[:5]))
    check("2d. arastirmaci okuma uclarinda 401/403 almiyor", not closed, str(closed[:5]))
    check("2e. websocket: oturumsuz ve standart kullanici baglanamiyor, arastirmaci baglaniyor",
          ws_paths and not any(ws_anon) and not any(ws_user) and all(ws_adm), f"{ws_paths} {ws_anon} {ws_user} {ws_adm}")

    # 3 sayfalar -------------------------------------------------------------------------------------------------------
    def fire(c, fragment, inputs, states=()):
        key = next(k for k in _dash_app.callback_map if re.search(r"(^|\.)" + re.escape(fragment), k))
        entry = _dash_app.callback_map[key]

        def one(part):
            cid, _, prop = part.partition(".")
            return {"id": cid, "property": prop.split("@")[0]}
        outs = [one(x) for x in key[2:-2].split("...")] if key.startswith("..") else one(key)
        r = c.post("/dash/_dash-update-component", headers=hdr(c), json={
            "output": key, "outputs": outs, "inputs": [dict(d, value=v) for d, v in zip(entry["inputs"], inputs)],
            "state": [dict(d, value=v) for d, v in zip(entry.get("state") or [], states)],
            "changedPropIds": [f"{d['id']}.{d['property']}" for d in entry["inputs"]]})
        return json.dumps(r.json(), ensure_ascii=False) if r.status_code == 200 else f"HTTP {r.status_code}"

    closed_pages = {p.href for p in R.PAGES if not p.open_to_all}
    res = {}
    for who in ("kullanici", "arastirmaci"):
        with TestClient(app) as c:
            login(c, who)
            res[who] = {"page": {p.href: "Yetkisiz" in fire(c, "page-content.children", [p.href]) for p in R.PAGES},
                        "crumb": {p.href: fire(c, "topbar-crumb.children", [p.href]) for p in R.PAGES},
                        "layout": json.dumps(c.get("/dash/_dash-layout").json(), ensure_ascii=False)}
    u, a = res["kullanici"], res["arastirmaci"]
    check("3a. standart kullaniciya acik sayfalar: Basla, Stratejiler, Portfoylerim (+ baslat, portfoy), Rehber, Hesabim",
          {p.href for p in R.PAGES if p.open_to_all} == {"/dash/", "/dash/strategies", "/dash/portfolios", "/dash/portfolios/new",
                                                         "/dash/portfolios/<pid>", "/dash/guide", "/dash/account"})
    check("3b. kapali sayfa adresi yazilinca da acilmiyor; arastirmaciya hepsi acik",
          {h for h, no in u["page"].items() if no} == closed_pages and not any(a["page"].values()),
          str({h for h, no in u["page"].items() if no} ^ closed_pages))
    check("3c. menu ve arama: kapali sayfa yok, arastirmacida hepsi var",
          not [h for h in closed_pages if f'"{h}"' in u["layout"]] and all(f'"{h}"' in a["layout"] for h in closed_pages),
          str([h for h in closed_pages if f'"{h}"' in u["layout"]]))
    check("3d. kirinti ve siradaki adim kapali sayfayi gostermiyor",
          not [h for h in closed_pages for t in u["crumb"].values() if f'"{h}"' in t]
          and all('"topbar-page"' not in u["crumb"][h] for h in closed_pages)
          and all('"topbar-page"' in t for t in a["crumb"].values()))
    check("3e. zil yalniz arastirmacida", '"topbar-notify"' not in u["layout"] and '"topbar-notify"' in a["layout"])
    check("3f. rol etiketi Turkce", "Araştırmacı" in a["layout"] and "Araştırmacı" not in u["layout"]
          and "Kullanıcı" in u["layout"])
    import dashboard.pages as pages_pkg
    mods = {f[:-3] for f in os.listdir(os.path.dirname(pages_pkg.__file__)) if f.endswith(".py") and f != "__init__.py"}
    check("3g. her sayfa modulu tabloda, siradaki adimlar gecerli",
          mods == {p.module for p in R.PAGES} and all(p.next is None or p.next[2] in R.BY_PATH for p in R.PAGES),
          str(mods ^ {p.module for p in R.PAGES}))

    # 4 vitrin -----------------------------------------------------------------------------------------------------------
    from marl import forward_catalog as C
    with TestClient(app) as c:
        login(c, "kullanici")
        r = c.get("/api/marl/catalog")
    cat = r.json() if r.status_code == 200 else {}
    # Dondurulmus arsiv olmayan makinede strateji listesi bos gelir; sizinti denetimi bos listeyle gecmesin diye ayni yuk
    # kurucusu yapay serilerle de cagrilir (defterdeki gibi: uyeler, baska kollar, topluluk, kurallar).
    from marl import generations as G
    line = {"R": [0.01, 0.0], "X": [0.01, 0.0], "value": [101000.0, 101000.0], "turnover": [0.5, 0.0], "cash_weight": [0.0, 0.0]}
    rules = {f"rule/{k}": line for k in ("ew", "bh", "minvar", "hrp")}
    up = {**line, "value": [103000.0, 105000.0]}
    fake = {"m8": {**rules, "policy/M-none/s201": line, "policy/M-none/s202": up, "policy/M-gat/s201": up, "policy/null/s213": up},
            "m9": {**rules, "ensemble/m9/g201": line, "policy/m9/s201": up, "smooth/m9/s201": up, "static/m9/g201": up}}
    built = [C.payload(g, True, {"dates": ["2027-01-04", "2027-01-05"], "series": fake[g.name]}) for g in G.ALL]
    raw = r.text + json.dumps(built)
    gens = {g["id"]: g for g in built}
    ref = gens["m8"]["reference"]
    keys = set(re.findall(r'"([A-Za-z0-9_]+)":', raw))
    bad_words = [w for w in ("policy/", "ensemble/", "rule/", "M-none", "M-gat", "S-esm", "/s2", "/g2", "seed", "member",
                             "sid", "error", "alerts") if w in raw]
    ok_order = all([s["id"] for s in g["strategies"]] == [f"{k}/{x}" for x in ("ogrenen", "ew", "bh", "minvar", "hrp")]
                   for k, g in gens.items() if g["available"])
    check("4a. vitrin: iki nesil, sabit sira, yukte tohum/kol/uye/is ayrintisi yok",
          [g["id"] for g in cat.get("generations", [])] == ["m8", "m9"] and ok_order
          and all(len(g["strategies"]) == 5 and all(s["value"] for s in g["strategies"]) for g in built)
          and ref["value"] == [102000.0, 103000.0] and gens["m9"]["reference"] is None and not bad_words and not keys & {"arm", "seed", "members", "sid", "n"},
          f"{r.status_code} {bad_words}")
    short = {"R": [0.01, -0.02, 0.01, 0.0], "X": [0.01, -0.021, 0.009, 0.0], "value": [101000.0, 99000.0, 100000.0, 100000.0],
             "turnover": [0.5, 0.0, 0.0, 0.0], "cash_weight": [0.0] * 4}
    s4, s20 = C._strategy("m8", "ew", short, 4), C._strategy("m8", "ew", short, 20)
    check("4b. 20 seanstan once Sharpe yok, getiri ve dusus var",
          s4["excess_sharpe"] is None and s20["excess_sharpe"] is not None and s4["cum_return"] == 0.0
          and abs(s4["max_drawdown"] - (99000 / 101000 - 1)) < 1e-12)

    def refused(x):
        try:
            C.resolve(x)
            return False
        except ValueError:
            return True
    check("4c. katalog disi kimlik reddediliyor (uye, baska kol, bos)",
          all(refused(x) for x in ("policy/m9/s201", "m9/policy/m9/s201", "m8/null", "rule/ew", "", "m8", "m8/"))
          and C.resolve("m9/ogrenen") == ("m9", "ensemble/m9/g201") and C.resolve("m8/ew") == ("m8", "rule/ew"))

    log = os.path.join(_TMP, "log.jsonl")

    def fresh(entries, now, m9=None):
        for path, es in ((log, entries), (log + "9", m9 or [])):
            with open(path, "w", encoding="utf-8") as fh:
                for e in es:
                    fh.write(json.dumps({"kind": "ledger", "status": "yazildi", **e}) + "\n")
        f = C.freshness(datetime.fromisoformat(now + "+03:00"), {"m8": log, "m9": log + "9"})
        return f["state"], f["last_update"]
    fri = {"as_of": "2026-12-18T19:20+03:00"}
    stop = {"as_of": "2026-12-21T19:20+03:00", "status": "degisiklik_yok", "margin_coverage": {"limited_by": "check"}}
    cases = {
        "cuma aksami yazildi, pazar": (fresh([fri], "2026-12-20T12:00"), ("guncel", "2026-12-18")),
        "pazartesi 20:00, henuz gelmedi": (fresh([fri], "2026-12-21T20:00"), ("guncel", "2026-12-18")),
        "pazartesi 22:00, gelmedi": (fresh([fri], "2026-12-21T22:00"), ("gecikti", "2026-12-18")),
        "sali 22:00, gelmedi": (fresh([fri], "2026-12-22T22:00"), ("durdu", "2026-12-18")),
        "ogle calismasi aksam sayilmaz": (fresh([{"as_of": "2026-12-21T12:00+03:00"}], "2026-12-21T22:00"),
                                          ("gecikti", "2026-12-18")),
        "hata kaydi basari degil": (fresh([fri, {"as_of": "2026-12-21T19:20+03:00", "status": "hata", "error": "x"}],
                                          "2026-12-21T22:00"), ("gecikti", "2026-12-18")),
        "uyarili calisma basari degil": (fresh([fri, stop], "2026-12-21T22:00"), ("gecikti", "2026-12-18")),
        "kayit yok": (fresh([], "2026-12-21T22:00"), ("yok", None)),
        "M9 basladi ama yazmadi": (fresh([{"as_of": "2027-01-05T19:20+03:00"}], "2027-01-05T22:00",
                                         [{"as_of": "2027-01-04T19:20+03:00"}]), ("gecikti", "2027-01-04")),
    }
    wrong = {k: v for k, v in cases.items() if v[0] != v[1]}
    check(f"4d. guncellik kurallari ({len(cases)} durum)", not wrong, str(wrong))

    # 5 rol degisimi -----------------------------------------------------------------------------------------------------
    with TestClient(app) as c, TestClient(app) as other:
        login(other, "degisen")
        before = open_sessions("degisen@test.local")
        login(c, "arastirmaci")
        with session_scope() as db:
            uid = db.query(User).filter(User.email == "degisen@test.local").first().id
        same = c.patch(f"/api/admin/users/{uid}", json={"role": "user"}, headers=hdr(c)).status_code
        kept = open_sessions("degisen@test.local")
        up = c.patch(f"/api/admin/users/{uid}", json={"role": "admin"}, headers=hdr(c)).status_code
        after = open_sessions("degisen@test.local")
        v1 = c.patch(f"/api/admin/users/{uid}", json={"role": "viewer"}, headers=hdr(c)).status_code
        v2 = c.post("/api/admin/users", json={"email": "y@test.local", "role": "viewer"}, headers=hdr(c)).status_code
    check("5. rol degisince oturumlar kapaniyor (ayni rol yazilinca kalmali); viewer verilemiyor",
          (before, same, kept, up, after, v1, v2) == (1, 200, 1, 200, 0, 422, 422),
          str((before, same, kept, up, after, v1, v2)))

    # 6 standart kullanicinin sayfalari kapali uca gitmiyor --------------------------------------------------------------
    import logging

    class Catch(logging.Handler):
        def __init__(self):
            super().__init__()
            self.msgs = []

        def emit(self, rec):
            self.msgs.append(rec.getMessage())
    h = Catch()
    logging.getLogger("dashboard.api_client").addHandler(h)
    with TestClient(app) as c:
        login(c, "kullanici")
        body = {p.href: fire(c, "page-content.children", [p.href.replace("<pid>", "0" * 32)]) for p in R.PAGES if p.open_to_all}
        body["grafik"] = fire(c, "st-chart-m8.figure", ["m8/ew"]) + fire(c, "st-chart-m9.figure", ["m9/ew"])
        body["hesap"] = fire(c, "account-initials.children", [0, 0]) if any("account-initials" in k for k in _dash_app.callback_map) \
            else ""
    denied = [m for m in h.msgs if "403" in m]
    simple = {k: v for k, v in body.items() if k != "/dash/guide"}         # Rehber deneyleri anlatir; kol adlari orada gecer
    inner = [(k, w) for k, v in simple.items() for w in ("policy/", "ensemble/", "rule/", "M-none", "S-esm", "/s201", "/g201", "126")
             if w in v]
    links = [(k, p) for k, v in simple.items() for p in closed_pages if f'"{p}"' in v]
    check("6. standart kullanicinin sayfalari 403 uretmiyor; ic kimlik, is ayrintisi ve kapali sayfaya baglanti yok",
          not denied and not inner and not links and not any("HTTP " in v for v in body.values())
          and "home-day" not in body["/dash/"] and "Eski hat" not in str(R.menu(False)) and "dört adımda" in body["/dash/"]
          and "Portföy bulunamadı" in body["/dash/portfolios/<pid>"] and "Günlük güncelleme" in body["/dash/strategies"],
          str((denied[:3], inner[:5], links[:5])))

    print(f"\n{'=' * 60}\nSonuc: {passed} gecti, {failed} kaldi")
    return 1 if failed else 0


if __name__ == "__main__":
    try:
        code = main()
    finally:
        reset_engine()
        shutil.rmtree(_TMP, ignore_errors=True)
    raise SystemExit(code)
