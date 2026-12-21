"""
Faz 12 E — tek is merkezi: `app/services/jobs.py`, `/api/jobs`, Isler sayfasi ve ust cubuk zili birlikte.

  1. Gunluk isin gecmisi: gunluk dosyasindan yeniden eskiye; panel satirlari atlanir; hata, durdurulan gun, sure ve arsiv
     notu satirda; beklenen durus (kesim saati oncesi) not degil. Dosyaya satir eklenince gorunur. Standart kullanici 403.
  2. Veri guncellemesi gercek uctan, cekiciler sahte: surerken /api/jobs, sayfa (5 sn yoklama) ve zil hangi kaynakta
     oldugunu soyler, ikinci istek 409; bitince kayit denetim tablosunda, basarili/eksikli/hatali ayri yazilir, yoklama 60 sn.
  3. Zil: gunluk isin uyarisi arastirmacida gorunur, standart kullanicida hic is satiri yok; gunluk okunamazsa zil dusmez.
  4. Sayfa durumlari (saf): marj denetimi gecerli / yenilenmeli / doldu / yok; egitim paneli satiri; en erken okuma tarihi.

Calistirma: python tests/test_jobs.py     (~10 sn; ag yok, gercek deftere ve veriye dokunmaz)
"""
from __future__ import annotations

import json
import os
import re
import shutil
import sys
import tempfile
import threading
from datetime import date
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)
_TMP = tempfile.mkdtemp(prefix="rlt_jobs_")
os.environ.update(AUTH_DB_URL=f"sqlite:///{os.path.join(_TMP, 'auth.db').replace(os.sep, '/')}",
                  JWT_SECRET_KEY="test-secret-key-not-for-production", AUTH_ENABLED="True",
                  WORKSPACES_DIR=os.path.join(_TMP, "workspaces"), BOOTSTRAP_ADMIN_EMAIL="", BOOTSTRAP_ADMIN_PASSWORD="")
os.environ.pop("MARL_FORWARD_AUTORUN", None)

from fastapi.testclient import TestClient  # noqa: E402

from app.auth.db import init_db, reset_engine, session_scope  # noqa: E402
from app.auth.models import AuditLog, Role  # noqa: E402
from app.auth.service import create_user  # noqa: E402
from app.main import _dash_app, app  # noqa: E402
from app.services import jobs  # noqa: E402
from dashboard.components import forward_view as FV  # noqa: E402
from dashboard.pages import home  # noqa: E402
from dashboard.pages import jobs as jobs_page  # noqa: E402
from marl import generations as G  # noqa: E402

passed = failed = 0


def check(name, ok, detail=""):
    global passed, failed
    print(f"[{'OK' if ok else 'FAIL'}] {name}" + (f"\n    {detail}" if detail and not ok else ""))
    passed, failed = passed + bool(ok), failed + (not ok)


def login(c, who, pw):
    assert c.post("/auth/login", json={"email": who, "password": pw}).status_code == 200


def headers(c):
    return {"X-CSRF-Token": c.cookies.get("rlt_csrf") or "", "X-Requested-With": "XMLHttpRequest"}


def fire(c, fragment, inputs):
    key = next(k for k in _dash_app.callback_map if re.search(r"(^|\.)" + re.escape(fragment), k))
    entry = _dash_app.callback_map[key]
    one = lambda x: dict(zip(("id", "property"), x.split("@")[0].rsplit(".", 1)))   # noqa: E731
    r = c.post("/dash/_dash-update-component", headers=headers(c), json={
        "output": key, "outputs": [one(x) for x in key[2:-2].split("...")] if key.startswith("..") else one(key),
        "inputs": [dict(d, value=v) for d, v in zip(entry["inputs"], inputs)], "state": [],
        "changedPropIds": [f"{entry['inputs'][0]['id']}.{entry['inputs'][0]['property']}"]})
    assert r.status_code == 200, r.text[:300]
    return r.json()["response"]


def text(x) -> str:
    return json.dumps(x, ensure_ascii=False)


init_db()
with session_scope() as db:
    create_user(db, email="admin@test.local", password="AdminPass1", full_name="A", role=Role.ADMIN, created_by="test",
                must_change_password=False)
    create_user(db, email="user@test.local", password="UserPassw1", full_name="U", role=Role.USER, created_by="test",
                must_change_password=False)

LOGS = {g: os.path.join(_TMP, f"{g}.jsonl") for g in ("m8", "m9")}
mock.patch.dict(G.BY_NAME, {g: SimpleNamespace(log_path=p) for g, p in LOGS.items()}).start()


def rec(day, status, start="19:05:00", end="19:07:30", **kw):
    return {"kind": "ledger", "as_of": f"{day}T{start}+03:00", "status": status, "started": f"{day}T{start}",
            "finished": f"{day}T{end}", **kw}


def write(gen, *rows):
    with open(LOGS[gen], "a", encoding="utf-8") as fh:
        fh.writelines(json.dumps(r) + "\n" for r in rows)


# ── 1 ────────────────────────────────────────────────────────────────────────────────────────────────────────────────
write("m8", {"kind": "panel", "date": "2026-12-16", "x": [1] * 50},
      rec("2026-12-16", "yazildi", ledger={"new_dates": ["2026-12-15", "2026-12-16"], "n_sessions": 18}),
      rec("2026-12-17", "panel_hatasi", panel_update={"error": "yanit yok", "stopped": [
          {"date": "2026-12-17", "reason": "isy_bekleniyor"}, {"date": "2026-12-18", "reason": "kesim_saati_oncesi"}]}))
write("m9", rec("2026-12-17", "baslamadi", archive_missing=True))
with TestClient(app) as c:
    r_none = c.get("/api/jobs").status_code
    login(c, "user@test.local", "UserPassw1")
    r_user = c.get("/api/jobs").status_code
    bell_user = c.get("/api/account/notifications").json()["items"]
with TestClient(app) as c:
    login(c, "admin@test.local", "AdminPass1")
    fwd = c.get("/api/jobs").json()["forward"]
    m8, m9 = fwd["runs"]["m8"], fwd["runs"]["m9"]
    write("m8", rec("2026-12-18", "hata", error="defter kilitli"))
    m8b = c.get("/api/jobs").json()["forward"]["runs"]["m8"]
    page = text(fire(c, "jobs-alerts.children", [0, None]))
check("1. gunluk isin gecmisi: yeniden eskiye, sure ve notlarla; eklenen satir hemen gorunur; oturumsuz 401, standart 403",
      (r_none, r_user) == (401, 403) and [r["status"] for r in m8] == ["panel_hatasi", "yazildi"]
      and m8[1]["seconds"] == 150 and m8[1]["new_dates"] == ["2026-12-15", "2026-12-16"] and m8[1]["n_sessions"] == 18
      and m8[0]["notes"] == ["17.12: İş Yatırım verisi henüz yok"] and m9[0]["notes"] == ["dondurulmuş arşiv bu sunucuda yok"]
      and [r["status"] for r in m8b] == ["hata", "panel_hatasi", "yazildi"] and m8b[0]["notes"] == ["defter kilitli"]
      and all(w in page for w in ("defter kilitli", "2 dk 30 sn", "15 Ara, 16 Ara", "veri alınamadı", "arşiv bu sunucuda yok")),
      str((r_none, r_user, m8, m9, page[:400])))

# ── 2 ────────────────────────────────────────────────────────────────────────────────────────────────────────────────
entered, release = threading.Event(), threading.Event()


class Gold:
    def __init__(self, *a, **k):
        pass

    def fetch_incremental(self):
        return {"mode": "incremental", "new_rows": 3}


class Macro:
    fail = False

    def __init__(self, *a, **k):
        pass

    def fetch_macro_data(self, save=True):
        entered.set()
        assert release.wait(20)
        raise RuntimeError("EVDS yanıt vermedi")

    def fetch_risk_free(self, save=True):
        raise RuntimeError("EVDS yanıt vermedi")


import data.gold_fetcher as GF  # noqa: E402
import data.macro_fetcher as MF  # noqa: E402

out = {}
with mock.patch.object(GF, "GoldFetcher", Gold), mock.patch.object(MF, "MacroDataFetcher", Macro), TestClient(app) as c:
    login(c, "admin@test.local", "AdminPass1")
    post = lambda src: c.post("/api/trading/data/update", json={"sources": src, "mode": "incremental"}, headers=headers(c))  # noqa: E731
    t = threading.Thread(target=lambda: out.update(first=post(["gold", "macro"]).status_code))
    t.start()
    ok_enter = entered.wait(20)
    run = c.get("/api/jobs").json()["data"]["running"]
    second = post(["gold"]).status_code
    live = fire(c, "jobs-alerts.children", [1, None])
    bell = c.get("/api/account/notifications").json()["items"]
    release.set()
    t.join(20)
    clean = post(["gold"]).status_code
    with mock.patch.object(Gold, "fetch_incremental", side_effect=RuntimeError("disk dolu")):
        broken = post(["gold"]).status_code
    data = c.get("/api/jobs").json()["data"]
    after = fire(c, "jobs-alerts.children", [2, None])
    bell2 = c.get("/api/account/notifications").json()["items"]
hist = data["runs"]
with session_scope() as db:                    # kesik kayit (audit 4000 karakterde keser)
    db.add(AuditLog(action=jobs.UPDATE_ACTION, email="admin@test.local", success=False, detail='{"sources": ["go'))
cut = jobs.update_history()
check("2a. surerken: tamamlanan ve suren kaynak API'de, sayfada (5 sn yoklama) ve zilde; ikinci istek 409",
      ok_enter and run["done"] == ["gold"] and run["current"] == "macro" and second == 409
      and "indiriliyor" in text(live) and live["jobs-interval"]["interval"] == 5_000
      and any(i["id"] == "data-running" and "1 / 2" in i["body"] for i in bell), str((run, second, bell)))
check("2b. bitince: kayitlar yeniden eskiye (hata, temiz, eksikli), kim ve ne kadar surdu; kesik kayit sayfayi dusurmez; yoklama 60 sn; zil hatayi soyler",
      out.get("first") == clean == 200 and broken == 500 and data["running"] is None
      and [(h["ok"], h["error"]) for h in hist] == [(False, "disk dolu"), (True, None), (False, None)]
      and hist[1]["results"] == {"gold": {"ok": True, "text": "3 satır"}} and "EVDS yanıt vermedi" in hist[2]["results"]["macro"]["text"]
      and all(h["by"] == "admin@test.local" and h["seconds"] is not None and h["seconds"] < 60 for h in hist)
      and len(cut) == 4 and cut[0]["error"] == "ayrıntı okunamadı" and "ayrıntı okunamadı" in str(jobs_page.update_table(cut))
      and after["jobs-interval"]["interval"] == 60_000 and all(w in text(after) for w in ("disk dolu", "eksikle bitti", "tamamlandı"))
      and any(i["id"] == "data-done" and i["kind"] == "error" and "disk dolu" in i["body"] for i in bell2),
      str((out, clean, broken, data["running"], hist, bell2)))

# ── 3 ────────────────────────────────────────────────────────────────────────────────────────────────────────────────
job_bell = [i for i in bell2 if i["id"].startswith("forward-")]
with TestClient(app) as c:
    login(c, "admin@test.local", "AdminPass1")
    with mock.patch.object(jobs, "runs", side_effect=ValueError("bozuk satir")):
        r = c.get("/api/account/notifications")
check("3. zil: gunluk isin hatasi ve eksik arsiv arastirmacida; standart kullanicida is satiri yok; okunamayan gunluk soylenir",
      bell_user == [] and any("defter kilitli" in i["body"] for i in job_bell) and any("(M9)" in i["body"] for i in job_bell)
      and all(i["href"] == "/dash/research/jobs" for i in job_bell)
      and r.status_code == 200 and any("bozuk satir" in i["body"] for i in r.json()["items"]), str((bell_user, job_bell, r.text[:300])))

# ── 4 ────────────────────────────────────────────────────────────────────────────────────────────────────────────────
mc = {"horizon_end": "2027-01-14"}
margin = [FV.margin_state(m, d)[0] for m, d in ((mc, date(2027, 1, 7)), (mc, date(2027, 1, 8)), (mc, date(2027, 1, 14)),
                                                (mc, date(2027, 1, 15)), (None, date(2027, 1, 1)))]
panel = [home.data_row({"bist_stocks": s})[0] for s in (
    {"exists": True, "last_date": "2026-12-18", "missing_days": 0}, {"exists": True, "last_date": "2026-12-10", "missing_days": 6},
    {"exists": True, "last_date": "2026-12-18", "missing_days": 0, "readiness": {"ready": False}}, {"exists": False}, {"error": "x"})]
m8s = {"forward_start": "2026-11-23", "read_sessions": 126}
reading = [str(FV.earliest_reading(s)) for s in (
    m8s, {**m8s, "n_sessions": 19, "last_date": "2026-12-17"}, {**m8s, "n_sessions": 126, "last_date": "2027-06-03"})]
rows = home.day_rows({"error": "baglanti yok"}, date(2026, 12, 21))
ran = {**m8s, "n_sessions": 19, "last_date": "2026-12-17", "last_run": {"status": "yazildi", "margin_coverage": mc}}
idle = [home.day_rows({**ran, "alerts": a}, date(2026, 12, 21))[0][0] for a in ([], [{"code": "is_calismiyor", "text": "x"}])]
check("4. sayfa durumlari: marj denetimi son 6 gunde uyarir, dolunca hata; egitim paneli bes durum; okuma tarihi ilk gunden, "
      "ilerlemeden ve dolunca son gunden; durum okunamazsa gecerli satir uretilmez; gunlerdir calismayan is 'tamam' gorunmez",
      margin == ["ok", "warn", "warn", "bad", "none"] and panel == ["ok", "info", "warn", "none", "bad"]
      and reading == ["2027-05-17", "2027-05-17", "2027-06-03"] and [r[0] for r in rows] == ["bad"]
      and idle == ["ok", "warn"], str((margin, panel, reading, rows, idle)))

reset_engine()
shutil.rmtree(_TMP, ignore_errors=True)
print(f"\n{'=' * 60}\nSonuc: {passed} gecti, {failed} kaldi")
sys.exit(1 if failed else 0)
