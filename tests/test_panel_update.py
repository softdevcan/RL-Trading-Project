"""Ortak BIST panelinin guncelleme yolu (Faz 12 C2 + P8): data/panel_update.py, DataFetcher, /data/update, Veri sayfasi.

    python tests/test_panel_update.py

Ag yok; gercek `data/` dizinine YAZMAZ. Kaynak sahtedir: her hissenin "gercek" serisi (hisse, gun) ikilisinden
hesaplanir, boylece her guncelleme sirasindan sonra dosyanin gercek seriyle birebir ayni olmasi istenebilir.
"""

from __future__ import annotations

import os
import shutil
import sys
import tempfile
from datetime import date, timedelta
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.chdir(ROOT)

TMP = tempfile.mkdtemp(prefix="rlt_panel_update_")
os.environ.update(AUTH_DB_URL=f"sqlite:///{os.path.join(TMP, 'auth.db').replace(os.sep, '/')}",
                  JWT_SECRET_KEY="test-secret-key-not-for-production", AUTH_ENABLED="True",
                  WORKSPACES_DIR=os.path.join(TMP, "workspaces"), BOOTSTRAP_ADMIN_EMAIL="", BOOTSTRAP_ADMIN_PASSWORD="",
                  MARL_FORWARD_AUTORUN="False")

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import data.data_fetcher as dfm  # noqa: E402
from data import panel_update as pu  # noqa: E402
from data.bist30_symbols import BIST30_SYMBOLS as ALL  # noqa: E402

RAW, IND = pu.PANEL_FILES
FIVE = ["AKBNK.IS", "THYAO.IS", "TUPRS.IS", "BIMAS.IS", "ASELS.IS"]
TODAY = date.today()
PASSED: list[str] = []
FAILED: list[str] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    (PASSED if ok else FAILED).append(name)
    print(f"  [{'OK' if ok else 'FAIL'}]   {name} {'' if ok else detail}")


# ── sahte kaynak ─────────────────────────────────────────────────────────────
DOWN: set[str] = set()                 # cevap vermeyen hisseler
SHORT: dict[str, str] = {}             # hisse -> kaynagin dondurdugu en eski gun
IPO = {"ODAS.IS": "2013-05-21"}
EXDIV: dict[str, tuple] = {}           # hisse -> (hak kullanim gunu, carpan): kaynak o gunden oncesini yeniden olcekler
CALLS: list[tuple] = []


def truth(sym: str, start: str, end: str) -> pd.DataFrame:
    """[start, end) is gunlerinde hissenin serisi; deger yalniz (hisse, gun)'e bagli."""
    days = pd.bdate_range(max(start, IPO.get(sym, "2005-01-03")), pd.Timestamp(end) - timedelta(days=1), name="date")
    n = days.to_numpy().astype("datetime64[D]").astype(int)
    close = 50 + ALL.index(sym) + 8 * np.sin(n / 17.0) + 3 * np.sin(n / 5.0)
    if sym in EXDIV:
        close = np.where(days < pd.Timestamp(EXDIV[sym][0]), close * EXDIV[sym][1], close)
    return pd.DataFrame({"open": close * 0.998, "high": close * 1.01, "low": close * 0.99, "close": close,
                         "volume": 1000.0 + n % 97}, index=days)


def fake_fetch(self, symbol, max_retries=3):
    CALLS.append((symbol, self.start_date, self.end_date))
    if symbol in DOWN:
        return None
    df = truth(symbol, max(self.start_date, SHORT.get(symbol, "")), self.end_date)
    return df.tz_localize("Europe/Istanbul") if len(df) else None


_orig_init = dfm.DataFetcher.__init__


def fresh(name: str) -> str:
    """Yeni bos veri dizini; bundan sonraki her DataFetcher oraya yazar."""
    path = os.path.join(TMP, name)
    os.makedirs(path)

    def init(self, *a, **kw):
        _orig_init(self, *a, **kw)
        self.data_dir = path
    dfm.DataFetcher.__init__ = init
    dfm.DataFetcher._cache.clear()
    DOWN.clear(), SHORT.clear(), CALLS.clear(), EXDIV.clear()
    return path


def seed(symbols: list[str], end: str, start: str = "2012-01-02") -> None:
    df = pd.concat({s: truth(s, start, end) for s in symbols}, names=["symbol", "date"])
    dfm.DataFetcher().save_data(df, RAW)


def panel(filename: str = RAW) -> pd.DataFrame:
    return dfm.DataFetcher().load_data(filename)


def matches_truth(symbols: list[str], start: str = "2012-01-02", filename: str = RAW) -> str:
    """'' = dosya bu hisselerin gercek serisiyle birebir ayni; degilse ilk fark."""
    got = panel(filename)
    if set(got.index.get_level_values("symbol")) != set(symbols):
        return f"hisse kumesi farkli: {len(set(got.index.get_level_values('symbol')))}"
    for s in symbols:
        g, t = got.xs(s, level="symbol"), truth(s, start, str(TODAY))
        if len(g) != len(t) or not (g.index == t.index).all():
            return f"{s}: {len(g)} gun, beklenen {len(t)}"
        if not np.allclose(g["close"], t["close"], rtol=1e-12):
            return f"{s}: kapanis farkli"
    return ""


dfm.DataFetcher._fetch_with_retry = fake_fetch
ago = lambda n: str((pd.Timestamp(TODAY) - pd.offsets.BDay(n)).date())   # noqa: E731

print("\n1) Artimli guncelleme hisse bazinda (U19)")
fresh("u19")
seed(FIVE, ago(150))
rep = dfm.DataFetcher().fetch_incremental(list(ALL))
check("5 hisselik eski dosya + 30 hisselik guncelleme: 30 hissenin gecmisi tam",
      matches_truth(list(ALL)) == "" and len(rep["new_symbols"]) == 25 and not rep["no_data"] and not rep["lagging"],
      matches_truth(list(ALL)) + str({k: v for k, v in rep.items() if k != 'updated'}))

fresh("single")
seed(list(ALL), ago(40), start="2024-01-02")
one = dfm.DataFetcher().fetch_incremental(["AKBNK.IS"])
check("tek hisselik guncelleme digerlerine dokunmaz, geride kalanlari soyler",
      one["updated"] == ["AKBNK.IS"] and len(one["lagging"]) == 29, str(one)[:300])
dfm.DataFetcher().fetch_incremental(list(ALL))
bad = matches_truth(list(ALL), "2024-01-02")
check("ardindan toplu guncelleme: hicbir hissede bosluk yok", bad == "", bad)
CALLS.clear()
again = dfm.DataFetcher().fetch_incremental(list(ALL))
check("guncel dosyada cekim yapilmaz", again["mode"] == "skip" and not CALLS, str(again)[:200])

fresh("down")
seed(list(ALL), ago(10), start="2024-01-02")
DOWN.update(["TUPRS.IS", "ASELS.IS"])
rep = dfm.DataFetcher().fetch_incremental(list(ALL))
check("cevap vermeyen hisse raporlanir", set(rep["no_data"]) == DOWN and set(rep["lagging"]) == DOWN, str(rep)[:300])
DOWN.clear()
rep = dfm.DataFetcher().fetch_incremental(list(ALL))
bad = matches_truth(list(ALL), "2024-01-02")
check("sonraki guncelleme kaldigi yerden tamamlar", rep["updated"] == ["ASELS.IS", "TUPRS.IS"] and bad == "", bad)

fresh("rebase")
seed(list(ALL), ago(10), start="2024-01-02")
EXDIV.update({"TCELL.IS": (ago(5), 0.951), "ASELS.IS": (ago(5), 0.9987), "FROTO.IS": (ago(5), 0.5)})
CALLS.clear()
rep = dfm.DataFetcher().fetch_incremental(list(ALL))
bad = matches_truth(list(ALL), "2024-01-02")
check("temettu ve bolunme sonrasi seri tek tabanda; yalniz tabani degisen hisse bastan iner (D5)",
      bad == "" and sorted(rep["rebased"]) == sorted(EXDIV) and len(CALLS) == 33, f"{bad} {rep['rebased']} {len(CALLS)}")
fresh("rebase_fail")
seed(list(ALL), ago(10), start="2024-01-02")
old_close = panel().xs("TCELL.IS", level="symbol")["close"]
EXDIV["TCELL.IS"] = (ago(5), 0.951)
SHORT["TCELL.IS"] = ago(200)
rep = dfm.DataFetcher().fetch_incremental(list(ALL))
check("yeni tabanda tam seri alinamazsa karisik satir yazilmaz, nedeni soylenir",
      panel().xs("TCELL.IS", level="symbol")["close"].equals(old_close) and set(rep["kept"]) == {"TCELL.IS"}
      and set(rep["lagging"]) == {"TCELL.IS"} and not rep["no_data"], str(rep)[-300:])

print("\n2) Tam indirme paneli daraltamaz (P8, E6)")
fresh("full")
seed(list(ALL), ago(30), start="2010-01-04")
df, rep = dfm.DataFetcher(start_date=ago(1250)).fetch_full(FIVE)
got = panel()
check("5 hisselik tam indirme: 30 hisse duruyor, sira evren sirasi",
      list(got.index.get_level_values("symbol").unique()) == list(ALL) and len(rep["kept"]) == 25
      and sorted(rep["updated"]) == sorted(FIVE), str(rep)[:300])
check("son 5 yil secilse de gecmis kisalmaz", rep["start_used"] == "2010-01-04"
      and got.xs("AKBNK.IS", level="symbol").index.min() == pd.Timestamp("2010-01-04"), rep["start_used"])
DOWN.add("SISE.IS")
SHORT["EKGYO.IS"] = "2020-01-01"
df, rep = dfm.DataFetcher(start_date="2012-01-01").fetch_full(list(ALL))
check("indirilemeyen ve kisa gelen hissenin eski serisi korunur, nedeni yazilir",
      set(rep["kept"]) == {"SISE.IS", "EKGYO.IS"} and "2020-01-01" in rep["kept"]["EKGYO.IS"]
      and len(panel().xs("EKGYO.IS", level="symbol")) == len(truth("EKGYO.IS", "2010-01-04", ago(30))), str(rep["kept"]))
DOWN.clear(), SHORT.clear()
dfm.DataFetcher(start_date="2012-01-01").fetch_full(list(ALL))
check("kaynak duzelince yeniden indirme eksiksiz (eksik sonuc onbellege girmemis)",
      matches_truth(list(ALL), "2010-01-04") == "", matches_truth(list(ALL), "2010-01-04"))
fresh("empty")
df, rep = dfm.DataFetcher(start_date=ago(1250)).fetch_full(list(ALL))
check("bos dizinde son 5 yil secilse de panel egitime hazir", rep["start_used"] == pu.BIST_FETCH_START
      and pu.readiness(df)["ready"], str(pu.readiness(df)["problems"]))
n_before = int((pd.DatetimeIndex(df.xs("AKBNK.IS", level="symbol").index) < pd.Timestamp("2013-06-01")).sum())
check("BIST_FETCH_START pencereden once >= 252 seans birakir", n_before >= 252, str(n_before))

print("\n3) save_data: son savunma (betikler ve testler dahil, U14)")
path = os.path.join(fresh("guard"), RAW)
seed(list(ALL), ago(5))
before = open(path, "rb").read()
small = pd.concat({s: truth(s, "2018-01-01", str(TODAY)) for s in FIVE}, names=["symbol", "date"])
refused = 0
for frame in (small, pd.concat({s: truth(s, "2012-01-02", ago(9)) for s in ALL}, names=["symbol", "date"])):
    try:
        dfm.DataFetcher().save_data(frame, RAW)
    except pu.PanelShrinkError:
        refused += 1
check("hisse dusuren ve son gunu geri alan yazma reddedilir, dosya bayt bayt ayni",
      refused == 2 and open(path, "rb").read() == before, str(refused))
full = pd.concat({s: truth(s, "2012-01-02", str(TODAY)) for s in ALL}, names=["symbol", "date"])
with mock.patch.object(pd.DataFrame, "to_csv", side_effect=OSError("disk dolu")):
    try:
        dfm.DataFetcher().save_data(full, RAW)
    except OSError:
        pass
check("yarida kalan yazma dosyayi bozmaz", open(path, "rb").read() == before and len(os.listdir(os.path.dirname(path))) == 1)

print("\n4) Hazirlik denetimi")
good = pu.readiness(full)
holes = full[~((full.index.get_level_values("symbol") == "AKBNK.IS")
               & (full.index.get_level_values("date") >= "2020-01-01") & (full.index.get_level_values("date") < "2020-08-01"))]
pgsus = full[~((full.index.get_level_values("symbol") == "PGSUS.IS")
               & (full.index.get_level_values("date") >= "2013-06-03") & (full.index.get_level_values("date") < "2013-07-23"))]
late = pd.concat({s: truth(s, "2016-12-19", str(TODAY)) for s in ALL}, names=["symbol", "date"])
spike = full.copy()
spike.loc[("AKBNK.IS", pd.Timestamp("2020-01-02")), ["open", "high", "low", "close"]] = -1.0
states = {k: pu.readiness(v) for k, v in dict(hole=holes, pgsus=pgsus, late=late, small=small, spike=spike).items()}
check("tam panel hazir", good["ready"] and not good["warnings"], str(good))
check("7 aylik bosluk, gec baslangic (U15), 5 hisse ve bozuk fiyat hazir degil",
      not any(states[k]["ready"] for k in ("hole", "late", "small", "spike")), str(states))
check("PGSUS'un bilinen 2013 boslugu yalniz uyari", states["pgsus"]["ready"] and "PGSUS" in states["pgsus"]["warnings"][0],
      str(states["pgsus"]))

print("\n5) API: yetki ve uctan uca")
from fastapi.testclient import TestClient  # noqa: E402
from app.api.routes import data as data_routes  # noqa: E402
from app.auth import security  # noqa: E402
from app.auth.db import init_db, reset_engine, session_scope  # noqa: E402
from app.auth.models import Role  # noqa: E402
from app.auth.service import create_user  # noqa: E402
from app.main import app  # noqa: E402

reset_engine()
security.reset_secret_cache()
init_db()
with session_scope() as db:
    for who, role in (("admin", Role.ADMIN), ("user", Role.USER)):
        create_user(db, email=f"{who}@test.local", password="TestPass1234", role=role, created_by="test",
                    must_change_password=False)
apidir = fresh("api")
seed(list(ALL), ago(3))
body = {"sources": ["bist_stocks"], "mode": "full", "symbols": FIVE, "start_date": ago(1250)}


def post(who: str, payload: dict):
    with TestClient(app, base_url="http://test") as c:
        assert c.post("/auth/login", json={"email": f"{who}@test.local", "password": "TestPass1234"}).status_code == 200
        hdr = {"X-CSRF-Token": c.cookies.get("rlt_csrf")}
        r = c.post("/api/trading/data/update", json=payload, headers=hdr)
        st = c.get("/api/trading/data/status").json()          # standart rolde 403 (Faz 12 B2)
        return r, (st.get("status") or {}).get("bist_stocks")


with mock.patch.object(data_routes._settings, "BIST_DIR", apidir):
    before = open(os.path.join(apidir, RAW), "rb").read()
    codes = [post("user", {**body, "mode": m})[0].status_code for m in ("full", "incremental")]
    check("standart kullanici 403 alir, dosya degismez",
          codes == [403, 403] and open(os.path.join(apidir, RAW), "rb").read() == before, str(codes))
    r, _ = post("admin", {**body, "symbols": ["YOKBOYLE.IS"]})
    check("evren disi hisse 422", r.status_code == 422 and "YOKBOYLE" in r.text, r.text[:200])
    r, st = post("admin", body)
    res = r.json()["results"]["bist_stocks"]
    check("arastirmacinin 5 hisselik tam indirmesi: 30 hisse kalir, geride kalanlar soylenir",
          r.status_code == 200 and len(st["symbols"]) == 30 and len(res["lagging"]) == 25
          and "indicator_error" not in res and not st["readiness"]["ready"], str(res)[:300])
    r, st = post("admin", {"sources": ["bist_stocks"], "mode": "incremental"})
    check("ardindan guncelleme: iki dosya da tam, panel hazir",
          matches_truth(list(ALL)) == "" and matches_truth(list(ALL), filename=IND) == "" and st["readiness"]["ready"],
          matches_truth(list(ALL)) + str(st["readiness"]))

print("\n6) Tahmin tazelemesi ve fundamental dosyasi ayni kurala uyar")
from app.services import prediction_service as ps  # noqa: E402
from data.fundamental_fetcher import FundamentalDataFetcher  # noqa: E402

pred = fresh("pred")
target = pd.Timestamp(ago(1))
check("dosya yoksa tek hisselik ortak panel acilmaz",
      ps._refresh_stock_bist("AKBNK.IS", None, target)["mode"] == "n/a" and not os.listdir(pred))
seed(list(ALL), ago(8))
out = ps._refresh_stock_bist("GARANTIX.IS", None, target)
check("evren disi hisse ortak dosyaya eklenmez", out["mode"] == "n/a" and not CALLS, str(out))
ps._refresh_stock_bist("AKBNK.IS", None, target)
out = ps._refresh_stock_bist("THYAO.IS", None, target)
check("bir hisse guncelken geride kalan digeri de tazelenir", out.get("updated") == ["THYAO.IS"], str(out)[:200])
ff = FundamentalDataFetcher.__new__(FundamentalDataFetcher)
ff.data_dir = os.path.join(TMP, "fund")
os.makedirs(ff.data_dir)
ff.save_data(pd.DataFrame({"roe": range(30)}, index=pd.Index(ALL, name="symbol"), dtype=float), "fundamental_data.csv")
ff.save_data(pd.DataFrame({"roe": [99.0]}, index=pd.Index(["AKBNK.IS"], name="symbol")), "fundamental_data.csv")
fund = ff.load_data()
check("tek hisselik fundamental yazimi digerlerini korur", len(fund) == 30 and fund.loc["AKBNK.IS", "roe"] == 99.0)

print("\n7) Veri sayfasi")
from dashboard.pages import data as page  # noqa: E402


def buttons(admin: bool) -> list:
    with mock.patch.object(page, "is_admin", lambda: admin):
        root = page.layout()
    return [c.disabled for c in root._traverse() if getattr(c, "id", None) in ("data-incremental-btn", "data-full-btn")]


check("guncelleme dugmeleri yalniz arastirmaciya acik", buttons(True) == [False, False] and buttons(False) == [True, True])
partial = page._render_update_result(page.api.Result(200, {"status": "success", "results": {"bist_stocks": {
    "mode": "incremental", "new_rows": 10, "total_rows": 100, "updated": ["AKBNK.IS"], "no_data": ["THYAO.IS"],
    "lagging": {"THYAO.IS": "2026-01-02"}}}}))
clean = page._render_update_result(page.api.Result(200, {"status": "success", "results": {"bist_stocks": {
    "mode": "incremental", "new_rows": 10, "total_rows": 100, "updated": ["AKBNK.IS"], "no_data": [], "lagging": {}}}}))
check("eksik varken 'tamamlandi' denmez", partial.color == "warning" and "THYAO" in str(partial)
      and "Güncelleme tamamlandı" not in str(partial) and clean.color == "success", str(partial)[:300])
refused_view = page._render_update_result(page.api.Result(403, {"detail": "Bu islem icin yetkiniz yok"}))
check("ret nedeni gosterilir", "yetkiniz yok" in str(refused_view) and refused_view.color == "danger")
check("hazirlik kutusu", page.render_readiness(good).color == "success"
      and page.render_readiness(states["late"]).color == "warning" and "2016-12-19" in str(page.render_readiness(states["late"])))

shutil.rmtree(TMP, ignore_errors=True)
print("\n" + "=" * 60 + f"\n  Gecen: {len(PASSED)}   Kalan: {len(FAILED)}\n" + "=" * 60)
sys.exit(1 if FAILED else 0)
