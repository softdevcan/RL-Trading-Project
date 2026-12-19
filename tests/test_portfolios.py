"""Faz 12 D1 PR 1: sanal portfoyun hesabi, kaydi ve API'si (pytest degil). Tasarim phase-12-d1-design.md §7, kabul 1-5.

    python tests/test_portfolios.py

Ana venv, ag yok. Gercek ileri deftere dokunmaz ve okumaz: "bugunun paneli" olarak dondurulmus M8 paneli (son gun 2026-11-09)
kullanilir, saat sahtedir. Dondurulmus arsiv ve panel GEREKIR; yoksa test ATLANMAZ, hata verir (tasarim §3.2).
  1. Hesap = bugunku urun gorunumunun cekirdegi (`forward_views._product_book`): iki nesil, beser strateji, deger ve gun dokumu
     bit-es; kiyaslar ayni ilk gun ve ayni lot kuraliyla.
  2. Sabit portfoylerin lotlari literal degerlerle ayni (kod, kutuphane ya da imaj degisikligini yakalar).
  3. Yeni seans eski gunleri degistirmez; kapatma kurallari: islem gunu, hafta sonu, is durmusken, hic seans gormeden; kapat +
     yeniden baslat hicbir seansi atlamaz.
  4. Ilk gun: hafta ici sabah/aksam, gece yarisi sonrasi, cuma, hafta sonu -> her zaman sonraki gun; M9 >= 2027-01-04.
  5. Kayit: 5 siniri eszamanli istekte de tutar; yarida kesilen yazma eski kaydi bozmaz; vazgec / kapat sinirlari; bozuk ve
     sahibi uymayan kayit otekileri dusurmez.
  6. API: iki kullanici; baskasininki 404; katalog disi ve sinir disi 422; govdedeki `sid` yok sayilir; hicbir yanitta sid, tohum,
     kol ya da uye anahtari yok; gun dokumu ozdesligi; denetim kaydi; kullanici alani kapaliyken 409.
  7. 1.000 kapali kayitla liste en cok 25 portfoy hesaplar; yeni seans kesinlesmisleri yeniden hesaplatmaz.
  8. Sayfalar (Faz 12 D1 PR 2), gercek API ve sayfanin kendi islevleriyle uctan uca: Basla adimlari, sihirbaz, bekleyen / acik /
     kapali portfoy sayfasi, gun secimi, kapatma, ayni stratejiyle yeniden baslatma, 1/N portfoyunde fark karti yok, baskasininki
     bulunamadi. Sermaye yazimi ve sinir uyarisi; metindeki maliyet koddaki sabitle ayni; sayfalarda ic kimlik yok.
"""
from __future__ import annotations

import dataclasses
import json
import os
import sys
import tempfile
import threading
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

_TMP = tempfile.mkdtemp(prefix="rlt_portfolios_")
os.environ["AUTH_DB_URL"] = f"sqlite:///{os.path.join(_TMP, 'auth.db').replace(os.sep, '/')}"
os.environ["JWT_SECRET_KEY"] = "test-secret-key-not-for-production"
os.environ["AUTH_ENABLED"] = "True"
os.environ["WORKSPACE_ISOLATION"] = "True"
os.environ["WORKSPACES_DIR"] = os.path.join(_TMP, "workspaces")
os.environ["BOOTSTRAP_ADMIN_EMAIL"] = ""
os.environ["BOOTSTRAP_ADMIN_PASSWORD"] = ""
os.environ.pop("MARL_FORWARD_AUTORUN", None)

import numpy as np  # noqa: E402

from app.core.config import get_settings  # noqa: E402

get_settings.cache_clear()

from app.services import virtual_portfolios as VP  # noqa: E402
from marl import forward_catalog as C  # noqa: E402
from marl import forward_job as FJ  # noqa: E402
from marl import forward_views as V  # noqa: E402
from marl import generations as G  # noqa: E402
from marl import panel as PN  # noqa: E402
from marl import portfolio_book as PB  # noqa: E402
from marl import sim_ledger as SL  # noqa: E402

passed = failed = 0


def check(name, ok, detail=""):
    global passed, failed
    print(f"[{'OK' if ok else 'HATA'}] {name}" + (f"\n       {detail}" if detail and not ok else ""), flush=True)
    passed, failed = passed + bool(ok), failed + (not ok)


def raises(code, fn):
    try:
        fn()
    except VP.PortfolioError as exc:
        return exc.code == code
    return False


FULL = PN.load_npz(V.PANEL_M8)
LAST = str(FULL["dates"][-1])
STATE = {"until": LAST, "stamp": 0, "now": datetime(2026, 10, 5, 11, 0, tzinfo=C.TRT)}


def panel(until):
    return FJ.truncate(FULL, until), LAST


V._forward_market = lambda: panel(STATE["until"])
PB.input_stamp = lambda: (STATE["until"], STATE["stamp"])
REAL_NOW, VP.now = VP.now, lambda: STATE["now"]


def at(day, hour=11, minute=0, until=None):
    y, m, d = map(int, day.split("-"))
    STATE["now"] = datetime(y, m, d, hour, minute, tzinfo=C.TRT)
    if until:
        STATE["until"] = until


MK = SL.Market(FULL, verified_until=LAST)
MAKE = PB._Market(("t",)).maker
DATES = [str(d) for d in MK.dates]
CAP = 100_000.0

# 1 ----------------------------------------------------------------------------------------------------------------------
START = "2026-09-01"
r0, te = FJ.start_row(MK.dates, START), len(DATES) - 1
bad, res = [], {}
for gen, keys in C._SIDS.items():
    for key, sid in keys.items():
        a = PB.compute(MK, MAKE(gen), sid, CAP, START, with_book=True)
        b = V._product_book(MK, r0, te, lambda: MAKE(gen)(sid), sid, "", CAP, "forward")
        res[f"{gen}/{key}"] = a
        if a["series"]["value"] != b["value_integer"] or a["book"] != b["book"] or a["dates"] != b["dates"]:
            bad.append(f"{gen}/{key}")
        if a["series"]["ew"] != res[f"{gen}/ogrenen"]["series"]["ew"]:
            bad.append(f"{gen}/{key} kiyas")
ew = res["m8/ew"]
check("1. hesap = urun gorunumu cekirdegi (10 strateji, deger + gun dokumu bit-es); 1/N portfoyunun kiyasi kendisi, farki yok",
      not bad and len(res) == 10 and ew["n_sessions"] == te - r0 and ew["first_date"] == START
      and ew["diff_ew"] is None and ew["series"]["value"] == ew["series"]["ew"] and res["m8/bh"]["diff_ew"] is not None
      and ew["status"] == PB.OPEN, str(bad))

# 2 ----------------------------------------------------------------------------------------------------------------------
LOTS = json.load(open(os.path.join("tests", "golden", "portfolio_lots.json"), encoding="utf-8"))
got = {k: {"cash": round(res[k]["book"]["cash"][-1], 2), "value": round(res[k]["value"], 2), "lots": res[k]["book"]["lots"][-1]}
       for k in LOTS["portfolios"]}
diff = [k for k in got if got[k] != LOTS["portfolios"][k]]
check(f"2. sabit portfoylerin son gun lotlari, nakdi ve degeri literal ({', '.join(got)})",
      len(got) == 4 and LOTS["start_date"] == START and LOTS["capital"] == CAP and not diff, str(diff))

# 3 ----------------------------------------------------------------------------------------------------------------------
sid = C._SIDS["m9"]["ogrenen"]


def calc(until, start, close=None, s=sid):
    arr, _ = panel(until)
    mk = SL.Market(arr, verified_until=LAST)
    return PB.compute(mk, PB._Market.maker(type("X", (), {"_made": {}})(), "m9"), s, CAP, start, close)


short, full = calc("2026-10-16", START), res["m9/ogrenen"]
n = short["n_sessions"]
ok3 = short["series"]["value"] == full["series"]["value"][:n] and short["series"]["bh"] == full["series"]["bh"][:n] and 0 < n < full["n_sessions"]
# islem gununde kapatma: o gunun verisi gelmeden 'kapaniyor', gelince o gun dahil ve sonra degismez
wait, done, later = calc("2026-10-13", START, "2026-10-14"), calc("2026-10-14", START, "2026-10-14"), calc(LAST, START, "2026-10-14")
ok3 &= wait["status"] == PB.CLOSING and wait["last_date"] == "2026-10-13" and done["status"] == later["status"] == PB.CLOSED
ok3 &= done == later and done["last_date"] == "2026-10-14"
# hafta sonu kapatma: son seans cuma, pazartesi gelince kesinlesir; is durmusken kapatma: eksik gunler sonradan islenir
ok3 &= calc("2026-10-16", START, "2026-10-17")["status"] == PB.CLOSING
sat = calc("2026-10-19", START, "2026-10-17")
ok3 &= sat["status"] == PB.CLOSED and sat["last_date"] == "2026-10-16"
stuck = calc("2026-10-08", START, "2026-10-14")
ok3 &= stuck["status"] == PB.CLOSING and stuck["last_date"] == "2026-10-08" and later["n_sessions"] > stuck["n_sessions"]
ok3 &= later["series"]["value"][:stuck["n_sessions"]] == stuck["series"]["value"]
# hic seans gormeden (ilk gun 29 Ekim tatili) kapanan; kapat + yeniden baslat: arada atlanan seans yok
none = calc(LAST, "2026-10-29", "2026-10-29")
ok3 &= "2026-10-29" not in DATES and none["status"] == PB.CLOSED and none["n_sessions"] == 0 and none["value"] == CAP
again = calc(LAST, "2026-10-15")
ok3 &= DATES.index(again["first_date"]) == DATES.index(later["last_date"]) + 1
check("3. yeni seans eski gunleri degistirmiyor; kapatma islem gunu / hafta sonu / is durmusken / hic seans gormeden dogru; "
      "kapat + yeniden baslat seans atlamiyor", ok3)

# 4 ----------------------------------------------------------------------------------------------------------------------
cases = [("2026-12-21", 8, 0), ("2026-12-21", 20, 0), ("2026-12-22", 0, 30), ("2026-12-22", 2, 59), ("2026-12-25", 12, 0),
         ("2026-12-26", 12, 0), ("2026-12-27", 23, 59), ("2027-01-01", 10, 0), ("2027-01-04", 9, 0), ("2027-02-10", 9, 0)]
ok4 = True
for day, h, m in cases:
    at(day, h, m)
    for gen in ("m8", "m9"):
        s = VP.start_date_for(gen, VP.now())
        e = VP.first_weekday(s)
        ok4 &= s > day and datetime.fromisoformat(e).weekday() < 5 and e >= s and (gen == "m8" or s >= "2027-01-04")
ok4 &= REAL_NOW().utcoffset().total_seconds() == 3 * 3600                   # sunucu saat dilimi degil, Istanbul
check("4. ilk gun her zaman olusturma gununden sonra; M9 en erken 2027-01-04; gosterilen gun hafta sonu degil", ok4)

# gecmis pencerede calisabilmek icin ileri baslangic geriye alinir (yalniz bu test)
G.BY_NAME = {g.name: dataclasses.replace(g, forward_start="2026-06-01") for g in G.ALL}

# 5 ----------------------------------------------------------------------------------------------------------------------
U = "a" * 32
at("2026-10-05", until="2026-10-05")
errs, made = [], []


def worker():
    try:
        made.append(VP.create(U, "m8/ew", 50_000)["id"])
    except VP.PortfolioError as exc:
        errs.append(exc.code)


th = [threading.Thread(target=worker) for _ in range(12)]
[t.start() for t in th]
[t.join() for t in th]
d = VP._dir(U)
ok5 = len(made) == 5 and errs == [409] * 7 and len(os.listdir(d)) == 5
p0 = made[0]
raw = open(os.path.join(d, f"{p0}.json"), encoding="utf-8").read()
ok5 &= raises(409, lambda: VP.close(U, p0))                                # baslamadi: kapatilamaz
at("2026-10-06")
ok5 &= raises(409, lambda: VP.cancel(U, p0))                               # ilk gun geldi: vazgecilemez
real = os.replace
os.replace = lambda a, b: (_ for _ in ()).throw(OSError("disk"))
try:
    VP.close(U, p0)
    ok5 = False
except OSError:
    pass
finally:
    os.replace = real
ok5 &= open(os.path.join(d, f"{p0}.json"), encoding="utf-8").read() == raw and not [f for f in os.listdir(d) if f.endswith(".tmp")]
ok5 &= VP.close(U, p0)["close_date"] == "2026-10-06" and raises(409, lambda: VP.close(U, p0))
new = VP.create(U, "m8/bh", 25_000)                                        # kapanan yeri acar; ertesi gun baslar
ok5 &= new["start_date"] == "2026-10-07" and VP.cancel(U, new["id"])["id"] == new["id"] and raises(404, lambda: VP.find(U, new["id"]))
# bozuk kayit ve sahibi uymayan kayit: listede 'okunamadi', otekiler calisir
open(os.path.join(d, "b" * 32 + ".json"), "w").write("{yarim")
alien = {**VP.find(U, made[1]), "id": "c" * 32, "owner": "d" * 32}
VP._write(os.path.join(d, "c" * 32 + ".json"), alien)
at("2026-10-09", until="2026-10-08")
L = VP.listing(U)
ok5 &= L["unreadable"] == ["b" * 32, "c" * 32] and len(L["open"]) == 4 and len(L["closed"]) == 1
ok5 &= raises(409, lambda: VP.find(U, "b" * 32)) and raises(404, lambda: VP.find(U, "c" * 32)) and raises(404, lambda: VP.find(U, "../x"))
ok5 &= all(x["status"] == PB.OPEN and x["n_sessions"] == 3 for x in L["open"]) and L["closed"][0]["status"] == PB.CLOSED \
    and L["closed"][0]["n_sessions"] == 1 and L["limits"]["open"] == 4 and L["next"] is None
check("5. kayit: 12 eszamanli istekte 5 portfoy; yarida kesilen yazma temiz; vazgec yalniz ilk gunden once, kapat yalniz sonra; "
      "bozuk / sahipsiz kayit otekileri dusurmuyor", ok5)

# 6 ----------------------------------------------------------------------------------------------------------------------
from fastapi.testclient import TestClient  # noqa: E402

from app.auth import security  # noqa: E402
from app.auth.db import init_db, reset_engine, session_scope  # noqa: E402
from app.auth.models import AuditLog, Role, User  # noqa: E402
from app.auth.service import create_user  # noqa: E402
from app.main import app  # noqa: E402

reset_engine()
security.reset_secret_cache()
init_db()
with session_scope() as db:
    for who, role in (("ali", Role.USER), ("veli", Role.USER), ("arastirmaci", Role.ADMIN)):
        create_user(db, email=f"{who}@test.local", password="UserPassw1", full_name=who, role=role, created_by="test",
                    must_change_password=False)
    ids = {u.full_name: u.id for u in db.query(User).all()}

seen = []


def call(c, method, path, **kw):
    r = c.request(method, f"/api/portfolios{path}", headers={"X-CSRF-Token": c.cookies.get("rlt_csrf") or "",
                                                             "X-Requested-With": "XMLHttpRequest"}, **kw)
    seen.append(r.text)
    return r


def login(c, who):
    return c.post("/auth/login", json={"email": f"{who}@test.local", "password": "UserPassw1"}).status_code == 200


at("2026-10-05", until="2026-10-05")
with TestClient(app) as c, TestClient(app) as v:
    ok6 = call(c, "GET", "").status_code == 401 and login(c, "ali") and login(v, "veli")
    empty = call(c, "GET", "").json()
    ok6 &= empty["open"] == empty["closed"] == [] and empty["limits"]["max_open"] == 5 and empty["starts"]["m8"] == "2026-10-06"
    r = call(c, "POST", "", json={"strategy": "m9/ogrenen", "capital": 250_000, "sid": "rule/ew", "start_date": "2026-06-01", "owner": "x"})
    pid = r.json().get("id")
    rec = VP.find(ids["ali"], pid)
    ok6 &= r.status_code == 201 and rec["sid"] == C._SIDS["m9"]["ogrenen"] and rec["start_date"] == "2026-10-06" and rec["owner"] == ids["ali"]
    ok6 &= r.json()["can_cancel"] and call(c, "GET", f"/{pid}").json()["status"] == PB.WAITING
    ok6 &= [call(c, "POST", "", json=b).status_code for b in (
        {"strategy": "policy/M-none/s201"}, {"strategy": "m9/yok"}, {"strategy": "m8/ew", "capital": 24_999},
        {"strategy": "m8/ew", "capital": 10_000_001}, {"strategy": "m8/ew", "capital": "x"}, {})] == [422] * 6
    # baskasi: okuma, kapatma, vazgecme 404; kendi listesinde gorunmez; arastirmaci da goremez
    ok6 &= [call(v, *x).status_code for x in (("GET", f"/{pid}"), ("POST", f"/{pid}/close"), ("DELETE", f"/{pid}"))] == [404] * 3
    ok6 &= call(v, "GET", "").json()["open"] == []
    login(v, "arastirmaci")
    ok6 &= call(v, "GET", f"/{pid}").status_code == 404 and call(v, "GET", "").json()["open"] == []
    # bes seans sonra: ozet, gun dokumu ve ozdeslik
    at("2026-10-12", 20, until="2026-10-12")
    row = call(c, "GET", "").json()["open"][0]
    det = call(c, "GET", f"/{pid}").json()
    ok6 &= row["status"] == PB.OPEN and row["n_sessions"] == 5 == len(row["values"]) and row["value"] == det["series"]["value"][-1] == det["day"]["value"]
    prev = 250_000.0
    for i, day in enumerate(det["dates"]):
        dv = call(c, "GET", f"/{pid}", params={"day": day}).json()["day"]
        ok6 &= abs(sum(h["day_pnl"] for h in dv["holdings"]) + dv["cash_interest"] - dv["commission"] - dv["day_change"]) < 1e-6
        ok6 &= abs(sum(h["value"] for h in dv["holdings"]) + dv["cash"] - dv["value"]) < 1e-6 and abs(dv["value"] - prev - dv["day_change"]) < 1e-9
        prev = dv["value"]
    total = sum(h["total_pnl"] for h in det["day"]["holdings"])
    ok6 &= len(det["day"]["holdings"]) > 5 and np.isfinite(total)
    ok6 &= call(c, "GET", f"/{pid}", params={"day": "2026-10-11"}).status_code == 422
    ok6 &= call(c, "DELETE", f"/{pid}").status_code == 409 and call(c, "POST", f"/{pid}/close").json()["close_date"] == "2026-10-12"
    ok6 &= call(c, "GET", "").json()["closed"][0]["status"] == PB.CLOSED
    w = call(c, "POST", "", json={"strategy": "m8/ew"}).json()
    ok6 &= w["capital"] == 100_000 and call(c, "DELETE", f"/{w['id']}").json()["status"] == "cancelled"
    leaks = [k for k in ('"sid"', "owner", ids["ali"], "policy/", "ensemble/", "rule/", "s201", "g201", "M-none") if any(k in t for t in seen)]
    with session_scope() as db:
        acts = [a.action for a in db.query(AuditLog).filter(AuditLog.action.like("portfolio.%")).order_by(AuditLog.id).all()]
    ok6 &= not leaks and acts == ["portfolio.create", "portfolio.close", "portfolio.create", "portfolio.cancel"]
    object.__setattr__(get_settings(), "WORKSPACE_ISOLATION", False)
    off = [call(c, "GET", "").status_code, call(c, "POST", "", json={"strategy": "m8/ew"}).status_code, call(c, "GET", f"/{pid}").status_code]
    object.__setattr__(get_settings(), "WORKSPACE_ISOLATION", True)
    ok6 &= off == [409] * 3 and not os.path.exists("portfolios")
check("6. API: 401 / 404 / 409 / 422 sinirlari, govdedeki sid ve baslangic gunu yok sayiliyor, gun dokumu ozdesligi, yanitlarda ic kimlik yok, "
      "denetim kaydi", ok6, f"sizan: {leaks} denetim: {acts} alan kapali: {off}")

# 7 ----------------------------------------------------------------------------------------------------------------------
U2 = "e" * 32
d2 = VP._dir(U2, create=True)
for i in range(1000):
    k = f"{i:032x}"
    VP._write(os.path.join(d2, f"{k}.json"), {"schema": 1, "id": k, "strategy": "m8/ew", "sid": "rule/ew", "capital": 50_000.0 + i,
              "start_date": "2026-10-06", "created_at": f"2026-10-05T10:{i // 60 % 60:02d}:{i % 60:02d}+03:00",
              "close_date": "2026-10-07", "owner": U2})
at("2026-10-12")
for i in range(5):
    VP.create(U2, "m8/ew", 60_000 + i)
at("2026-10-14", until="2026-10-14")
count, orig = [0], PB.compute


def counted(*a, **k):
    count[0] += 1
    return orig(*a, **k)


PB.compute = counted
PB.clear()
P1 = VP.listing(U2)
n1 = count[0]
VP.listing(U2)
n2 = count[0]
at("2026-10-15", until="2026-10-15")
VP.listing(U2)
n3 = count[0]
P2 = VP.listing(U2, P1["next"])
n4 = count[0]
ids1, ids2 = [x["id"] for x in P1["closed"]], [x["id"] for x in P2["closed"]]
check(f"7. 1.000 kapali + 5 acik: ilk liste {n1} hesap (en cok 25), tekrar {n2 - n1}, yeni seansta {n3 - n2} (yalniz aciklar), sonraki sayfa {n4 - n3}",
      n1 <= 25 and n2 == n1 and n3 - n2 <= 5 and n4 - n3 == 20 and P1["closed_total"] == 1000 and len(ids1) == len(ids2) == 20
      and not set(ids1) & set(ids2) and raises(422, lambda: VP.listing(U2, "f" * 32)), f"{n1} {n2} {n3} {n4}")

# 8 ----------------------------------------------------------------------------------------------------------------------
from types import SimpleNamespace  # noqa: E402
from unittest import mock  # noqa: E402

from flask import Flask  # noqa: E402

from dashboard.components import portfolio_view as PW  # noqa: E402
from dashboard.pages import home, portfolio, portfolio_new, portfolios, strategies  # noqa: E402


def callbacks(mod):
    out = {}
    mod.register_callbacks(SimpleNamespace(callback=lambda *a, **k: lambda f: out.setdefault(f.__name__, f)))
    return out


forms = {"100.000": 100_000.0, "100000": 100_000.0, " 1.250.000,50 TL": 1_250_000.5, "25 000": 25_000.0, "100.5": None, "1.00.000": None,
         "-5": None, "": None, None: None, "1e6": None, "yüz": None}
ok8 = {"yazim": {k: portfolio_new.parse_capital(k) for k in forms} == forms}
lim = {"min_capital": 25_000.0, "max_capital": 10_000_000.0}
ok8["sinir"] = [bool(portfolio_new.capital_error(t, lim)) for t in ("24.999", "25.000", "10.000.000", "10.000.001", "abc")] \
    == [True, False, False, True, True]
ok8["maliyet"] = any(f"binde {SL.COST_BPS_ROUNDTRIP / 10:.0f}'si ({SL.COST_BPS_ROUNDTRIP:.0f} baz puan)" in t for t in PW.HOW)
ok8["okunamadi"] = [s[0] for s in home.start_steps(None)] == [""] * 4
texts = []


def text(x):
    texts.append(str(x))
    return texts[-1]


N, P = callbacks(portfolio_new), callbacks(portfolio)
at("2026-10-05", until="2026-10-05")
PB.clear()
with TestClient(app) as c, TestClient(app) as v:
    login(c, "veli"), login(v, "ali")

    def session(client):
        return Flask("sayfa").test_request_context("/", headers={"Cookie": "; ".join(f"{k}={x}" for k, x in client.cookies.items())})
    with session(c):
        info = {"names": {s: s for s in ("m8/ogrenen", "m8/ew")}, "starts": {"m8": "2026-10-06"}, "limits": lim}
        steps = [[s[0] for s in home.start_steps(portfolios.api.get_virtual_portfolios().data)]]
        ok8["sihirbaz"] = "M8 · Öğrenen strateji (M8)" in text(portfolio_new.layout()) and "6 Ekim 2026" in text(
            portfolio_new.summary("m8/ew", "100.000", info)) and N["preselect"]("?strategy=m8/ew", info) == "m8/ew" \
            and N["preselect"]("?strategy=policy/x", info) is portfolio_new.no_update
        href, _ = N["create"](1, "m8/ogrenen", "250.000", info)
        bad_href, warn = N["create"](1, "m8/ew", "1.000", info)
        href_ew, _ = N["create"](1, "m8/ew", "100.000", info)
        pid, pid_ew = href.rsplit("/", 1)[1], href_ew.rsplit("/", 1)[1]
        ok8["olusturma"] = bad_href is portfolio_new.no_update and "arasında olmalı" in text(warn) and len(pid) == 32
        wait = text(portfolio.layout(pid))
        steps.append([s[0] for s in home.start_steps(portfolios.api.get_virtual_portfolios().data)])
        ok8["bekleyen"] = "Vazgeç" in wait and "İlk işlem günü en erken 6 Ekim 2026" in wait and "pf-chart" not in wait
        at("2026-10-12", 20, until="2026-10-12")
        page, page_ew = text(portfolio.layout(pid)), text(portfolio.layout(pid_ew))
        steps.append([s[0] for s in home.start_steps(portfolios.api.get_virtual_portfolios().data)])
        det = portfolio.api.get_virtual_portfolio(pid).data
        ok8["acik"] = all(w in page for w in (PW.tl(det["value"]), PW.ret(det["total_return"]), PW.points(det["diff_ew"]), "1/N'e göre ",
                                              "ilk işlem günü 6 Eki 2026", "Portföyü kapat")) and "Vazgeç" not in page
        ok8["1/N"] = "1/N'e göre " not in page_ew and [t.name for t in portfolio.chart(portfolio.api.get_virtual_portfolio(
            pid_ew).data).data] == ["Al-tut", "Portföyünüz"] and [t.name for t in portfolio.chart(det).data] == [
            "1/N eşit ağırlık", "Al-tut", "Portföyünüz"]
        ok8["cizgi"] = list(portfolio.chart(det).data[-1].y) == [250_000.0, *det["series"]["value"]]
        day = text(P["pick_day"](det["dates"][1], pid))
        d1 = portfolio.api.get_virtual_portfolio(pid, det["dates"][1]).data["day"]
        ok8["gun"] = "7 Ekim 2026" in day and PW.tl(d1["value"]) in day and all(h["symbol"] in day for h in d1["holdings"])
        lst = text(portfolios.layout()) + text(home.start_layout())
        ok8["liste"] = lst.count(f"/dash/portfolios/{pid}") == 2 and "Açık portföyler (2 / 5)" in lst
        after, msg, go = P["act"](1, {"pid": pid, "action": "close"})
        ok8["kapat"] = msg is None and go is portfolio.no_update and "12 Eki 2026 günü kapandı" in text(after) \
            and "/dash/portfolios/new?strategy=m8/ogrenen" in texts[-1] and "pf-action" not in texts[-1]
        again_html, again_msg, _ = P["act"](1, {"pid": pid, "action": "close"})       # ikinci sekme: ret nedeni ekranda
        ok8["ikinci kapat"] = "Portföy kapatılamadı: " in text(again_msg) and "kapandı" in text(again_html)
        href2, _ = N["create"](1, "m8/ogrenen", "250.000", info)
        _, _, go = P["act"](1, {"pid": href2.rsplit("/", 1)[1], "action": "cancel"})
        ok8["vazgec"] = go == "/dash/portfolios" and "Portföy bulunamadı" in text(portfolio.layout(href2.rsplit("/", 1)[1]))
        text(strategies.layout())
        ok8["ic kimlik yok"] = not [(w, i) for w in ("policy/", "ensemble/", "rule/", "M-none", "s201", "g201", "'sid'", "seed")
                                    for i, t in enumerate(texts) if w in t]
    with session(v):
        ok8["baskasi"] = "Portföy bulunamadı" in str(portfolio.layout(pid)) and pid not in str(portfolios.layout())
ok8["adimlar"] = steps == [["sirada", "", "", ""], ["tamam", "tamam", "sirada", ""], ["tamam", "tamam", "tamam", "sirada"]]
with mock.patch.object(portfolios.api, "get_virtual_portfolio", lambda *a: portfolios.api.Result(500)):
    ok8["hata"] = "Portföy alınamadı" in str(portfolio.layout(pid)) and "bulunamadı" not in str(portfolio.layout(pid))
wrong = [k for k, x in ok8.items() if not x]
check(f"8. sayfalar uctan uca ({len(ok8)} kosul): baslat, bekle, izle, gun sec, kapat, yeniden baslat; sayilar API yanitindan", not wrong,
      f"{wrong} adimlar: {steps}")

print(f"\n{'=' * 60}\nSonuc: {passed} gecti, {failed} kaldi")
sys.exit(1 if failed else 0)
