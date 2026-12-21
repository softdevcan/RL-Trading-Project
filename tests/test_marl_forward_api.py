"""Faz 11 S4: M8 ileri veri uclari ve uygulama ici tetik (pytest degil).

    python tests/test_marl_forward_api.py

Ne dogrular (ag yok; is tetigi sahte fonksiyonla degistirilir):
  1. Ayar varsayilan KAPALI: uygulama acilisi zamanlayiciyi baslatmaz (testler ve Docker ag/defter islemi yapmaz).
  2. GET /api/marl/forward/status: oturumsuz 401; standart kullanici 403 (Faz 12 B2: is ayrintisi arastirmacida, vitrin
     ucu test_roles'ta); arastirmaci 200 (ozet alanlari). Faz 12 B2a: M9 durumunun alan kumesi
     sabit (getiri, deger ya da Sharpe alani yok; yeni alan eklenince kirilir, gozden gecirilir).
  3. POST /api/marl/forward/run: standart kullanici 403 (RequireAdmin), admin 200 + tetik cagrildi + denetim kaydi.
  4. Zamanlayici kurali: hafta sonu / kesim saatinden once / gun bitti / deneme siniri -> calismaz; hafta ici 19+ calisir.
  5. S5 gorunum ve urun portfoyu uclari (401/200/422) + pano sayfasi ve callback'leri (arsiv varsa). Iki simulasyon (M8 ve M9)
     yalniz arastirmaciya (B3 karar 8; M8 Faz 12 D1'den beri): standart kullanici icin uclar 403 (tek egitim uyesi dahil),
     sayfalar "Yetkisiz erisim", menude ve aramada madde yok. Arastirmaci icin M9 arsivi yoksa 409, varsa 200 + M8-son-nokta
     422, menude madde var ve sayfa + callback zinciri HTTP uzerinden (gercek M9 deposu; ilk yurutme gununden once bos yol,
     dolu depo test_marl_forward_m9 7. kontrol).
"""
from __future__ import annotations

import json
import re
import os
import sys
import tempfile
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

_TMP = tempfile.mkdtemp(prefix="rlt_marl_fwd_api_")
os.environ["AUTH_DB_URL"] = f"sqlite:///{os.path.join(_TMP, 'auth.db').replace(os.sep, '/')}"
os.environ["JWT_SECRET_KEY"] = "test-secret-key-not-for-production"
os.environ["AUTH_ENABLED"] = "True"
os.environ["WORKSPACES_DIR"] = os.path.join(_TMP, "workspaces")
os.environ["BOOTSTRAP_ADMIN_EMAIL"] = ""
os.environ["BOOTSTRAP_ADMIN_PASSWORD"] = ""
os.environ.pop("MARL_FORWARD_AUTORUN", None)

from app.core.config import get_settings  # noqa: E402

get_settings.cache_clear()

from fastapi.testclient import TestClient  # noqa: E402

from app.auth import security  # noqa: E402
from app.auth.db import init_db, reset_engine, session_scope  # noqa: E402
from app.auth.models import AuditLog, Role  # noqa: E402
from app.auth.service import create_user  # noqa: E402

passed = failed = 0


def check(name, ok):
    global passed, failed
    print(f"[{'OK' if ok else 'HATA'}] {name}")
    passed, failed = passed + bool(ok), failed + (not ok)


def login(c, email, pw):
    return c.post("/auth/login", json={"email": email, "password": pw}).status_code == 200


def csrf(c):
    return {"X-CSRF-Token": c.cookies.get("rlt_csrf") or "", "X-Requested-With": "XMLHttpRequest"}


reset_engine()
security.reset_secret_cache()
init_db()
with session_scope() as db:
    create_user(db, email="admin@test.local", password="AdminPass1", full_name="A", role=Role.ADMIN,
                created_by="test", must_change_password=False)
    create_user(db, email="user@test.local", password="UserPassw1", full_name="U", role=Role.USER,
                created_by="test", must_change_password=False)

from app.main import app  # noqa: E402
from app.services import marl_forward as MF  # noqa: E402

calls = []
MF.run_now = lambda reason='manual': calls.append(reason) or True        # ag ve defter yok
MF.available = lambda: True

with TestClient(app) as c:
    check("1. MARL_FORWARD_AUTORUN varsayilan kapali: zamanlayici baslamadi",
          get_settings().MARL_FORWARD_AUTORUN is False and MF._state['scheduler'] is False)
    r0 = c.get("/api/marl/forward/status")
    ok2 = r0.status_code == 401
    ok2 &= login(c, "user@test.local", "UserPassw1")
    ru = c.get("/api/marl/forward/status").status_code
    rv = c.post("/api/marl/forward/run", headers=csrf(c))
    c.post("/auth/logout", headers=csrf(c))
    ok2 &= ru == 403 and login(c, "admin@test.local", "AdminPass1")
    r = c.get("/api/marl/forward/status")
    body = r.json() if r.status_code == 200 else {}
    ok2 &= r.status_code == 200 and {'forward_start', 'read_sessions', 'n_sessions', 'scheduler', 'running'} <= set(body)
    ok2 &= body.get('forward_start') == '2026-11-23' and body.get('read_sessions') == 126
    # B2a: M9 kisminda getiri/deger/Sharpe alani olmamali. Alan kumesi birebir sabit: M9
    # okunamazsa ('error') ya da yeni alan eklenirse kirilir (yuksek sesli; yeni alan bilincli gozden gecirilir).
    m9s = (body.get('generations') or {}).get('m9') or {}
    m9_keys = {'generation', 'label', 'forward_start', 'read_sessions', 'available', 'product_sid', 'n_sessions',
               'last_date', 'n_strategies', 'last_run', 'alerts'}
    lr9 = m9s.get('last_run')
    ok2 &= set(m9s) == m9_keys and (lr9 is None or set(lr9) <= {'as_of', 'status', 'error', 'finished', 'finished_trt'})
    check(f"2. status: oturumsuz {r0.status_code}, standart {ru}, arastirmaci {r.status_code} + ozet alanlari; M9 durum alanlari sabit "
          f"(getiri/Sharpe yok): {sorted(set(m9s) ^ m9_keys) or 'fark yok'}", ok2)
    c.post("/auth/logout", headers=csrf(c))
with TestClient(app) as c:
    login(c, "admin@test.local", "AdminPass1")
    ra = c.post("/api/marl/forward/run", headers=csrf(c))
    with session_scope() as db:
        n_audit = db.query(AuditLog).filter(AuditLog.action == "marl.forward_run").count()
    check(f"3. run: standart {rv.status_code} (403 beklenir), admin {ra.status_code} + tetik + denetim kaydi",
          rv.status_code == 403 and ra.status_code == 200 and ra.json().get('started') is True and calls == ['manual']
          and n_audit == 1)

# 5 S5: gorunum + urun portfoyu uclari ve pano sayfasi (dondurulmus arsiv varsa)
HAVE = os.path.exists(os.path.join('data', 'marl', 'frozen', 'm8-2026', 'manifest.json')) and     os.path.exists(os.path.join('data', 'marl', 'panel_m8.npz'))
if HAVE:
    from app.main import _dash_app

    def fire(client, fragment, inputs, states=None):
        # kimlik sinirinda eslesme: 'sim-chart.figure' ana sayfanin 'home-sim-chart.figure'ini secmesin (§3.14)
        key = next(k for k in _dash_app.callback_map if re.search(r'(^|\.)' + re.escape(fragment), k))
        entry = _dash_app.callback_map[key]

        def one(part):
            cid, _, prop = part.partition(".")
            return {"id": cid, "property": prop.split("@")[0]}
        outs = [one(x) for x in key[2:-2].split("...")] if key.startswith("..") else one(key)
        body = {"output": key, "outputs": outs,
                "inputs": [dict(d, value=v) for d, v in zip(entry["inputs"], inputs)],
                "state": [dict(d, value=v) for d, v in zip(entry.get("state") or [], states or [])],
                "changedPropIds": [f"{d['id']}.{d['property']}" for d in entry["inputs"]]}
        return client.post("/dash/_dash-update-component", json=body, headers=csrf(client))

    with TestClient(app) as c:
        u0 = c.get("/api/marl/forward/view", params={"window": "test2026"}).status_code
        u9 = [c.get(f"/api/marl/forward/m9/{p}").status_code for p in ("view", "product")]
        login(c, "admin@test.local", "AdminPass1")
        rv = c.get("/api/marl/forward/view", params={"window": "test2026", "keys": "M-none,rule/ew"})
        v = rv.json() if rv.status_code == 200 else {}
        ok5 = u0 == 401 and rv.status_code == 200 and v.get('n_sessions') == 207 and v['lines']['M-none']['n'] == 12
        ok5 &= c.get("/api/marl/forward/view", params={"window": "test2026", "keys": "yok"}).status_code == 422
        ok5 &= c.get("/api/marl/forward/view", params={"window": "baska"}).status_code == 422
        rp = c.get("/api/marl/forward/product", params={"sid": "rule/ew", "capital": 100000, "window": "test2026"})
        ok5 &= rp.status_code == 200 and len(rp.json().get('dates', [])) == 207
        pj = rp.json() if rp.status_code == 200 else {}
        hold = pj.get('holdings') or []
        # Lot tablosu muhasebesi: sum(lot * kapanis) + nakit = tam sayi defterinin son degeri; adetler tam sayi, eksi yok
        ok5 &= bool(hold) and all(isinstance(h['lots'], int) and h['lots'] >= 0 for h in hold)
        ok5 &= abs(sum(h['market_value'] for h in hold) + pj['cash_integer_tl'] - pj['value_integer'][-1]) \
            <= 1e-6 * pj['value_integer'][-1]
        ok5 &= c.get("/api/marl/forward/product", params={"sid": "rule/ew", "capital": 0}).status_code == 422
        ok5 &= c.get("/api/marl/forward/product", params={"sid": "policy/x/s1", "capital": 1e5,
                                                           "window": "test2026"}).status_code == 422
        # §3.13 gunluk defter: her gun lot x degerleme + nakit = deger; kol satirinda 12 tohum
        bk = pj.get('book') or {}
        ok5 &= len(bk.get('dates', [])) == 207 and all(
            abs(sum(l * m for l, m in zip(bk['lots'][i], bk['mark'][i])) + bk['cash'][i] - bk['value'][i])
            <= 1e-6 * bk['value'][i] for i in range(len(bk['dates'])))
        ok5 &= len(next(r for r in v['table'] if r['key'] == 'M-none').get('members', [])) == 12
        rpage = fire(c, "page-content.children", ["/dash/simulation"])
        keys = ["M-none", "rule/ew", "rule/minvar"]
        rall = fire(c, "sim-view-all.data", ["test2026"])
        vall = rall.json().get("response", {}).get("sim-view-all", {}).get("data") if rall.status_code == 200 else None
        rview = fire(c, "sim-view.data", [vall, keys, "M-none"], ["test2026"])
        vresp = rview.json().get("response", {}) if rview.status_code == 200 else {}
        vdata = vresp.get("sim-view", {}).get("data")
        rbook = fire(c, "sim-book.data", ["test2026", "M-none", 201, 100000])
        bdata = rbook.json().get("response", {}).get("sim-book", {}).get("data") if rbook.status_code == 200 else None
        rrend = fire(c, "sim-chart.figure", [bdata, vdata, None, "all"], ["M-none", 201])
        fig = (rrend.json().get("response", {}).get("sim-chart", {}).get("figure", {}) if rrend.status_code == 200
               else {})
        rpan = fire(c, "sim-kpis.children", [bdata, vdata, None], ["M-none", 201])
        ok5 &= rpage.status_code == 200 and "İleri test · M8" in json.dumps(rpage.json(), ensure_ascii=False) and "Portföyümde ne var" in json.dumps(
            rpage.json(), ensure_ascii=False)          # yanit unicode kacisli olabilir
        ok5 &= bool(vdata) and bool(bdata) and rrend.status_code == 200 and rpan.status_code == 200 \
            and "Toplam" in rpan.text
        # tablo 10 stratejinin hepsi (S-esm dahil), grafik yalniz secilen 3 (aralik yalniz grafigi yeniden cizer)
        from dashboard.pages import simulation as SP
        from dashboard.components import srv_store
        va, vs = SP.view_all_of(vall) or {}, SP.view_of(vdata) or {}
        ok5 &= len(va.get("table", [])) == 10 and list(vs.get("lines", {})) == keys \
            and "S-esm" in json.dumps(vresp.get("sim-table", {}), ensure_ascii=False)
        # §3.19 tarayiciya yalniz referans gider (defter 2026'da ~1 MB idi); jeton dusse de parametrelerden yeniden kurulur
        ok5 &= len(json.dumps(bdata)) < 10_000 and "token" in bdata and "book" not in bdata
        srv_store.clear()          # sunucu yeniden basladi gibi: callback ayni referansla yine cizmeli
        rre = fire(c, "sim-chart.figure", [bdata, vdata, None, "all"], ["M-none", 201])
        ok5 &= rre.status_code == 200 and len(rre.json().get("response", {}).get("sim-chart", {})
                                                .get("figure", {}).get("data", [])) == 9
        # M-none bant (2) + ort. + 2 kural + incelenen + secili gun isareti + gunluk K/Z + dusus
        ok5 &= len(fig.get("data", [])) == 9
        # Faz 12 D2 ikinci simulasyon. B2a (B3 karar 8): uclar ve sayfa yalniz arastirmaciya (admin). Standart kullanici icin
        # uclar 403 (tek egitim uyesi dahil), sayfa "Yetkisiz erisim", menude ve aramada madde yok (layout ikisini de
        # tasir). Admin icin arsiv yoksa 409, varsa 200 ve M8-son-nokta 422 (on kayit §4); sayfa + callback zinciri HTTP
        # uzerinden. Gercek M9 deposu: ilk yurutme gununden once bos (not), sonra dolu.
        from marl import forward_m9 as FM9

        def denied(email, pw):
            login(c, email, pw)
            codes = [c.get(f"/api/marl/forward/{p}").status_code for p in ("view", "product", "m9/view", "m9/product")]
            codes.append(c.get("/api/marl/forward/product", params={"sid": "policy/M-none/s201", "window": "test2026"}).status_code)
            codes.append(c.get("/api/marl/forward/m9/product", params={"sid": FM9.mem_sid('m9', 201)}).status_code)
            pages = [json.dumps(fire(c, "page-content.children", [f"/dash/{p}"]).json(), ensure_ascii=False)
                     for p in ("simulation", "simulation-m9")]
            lay = json.dumps(c.get("/dash/_dash-layout").json(), ensure_ascii=False)
            return (codes == [403] * 6 and all("Yetkisiz erişim" in t for t in pages) and "İleri test" not in pages[0]
                    and "İleri test" not in pages[1] and "/dash/simulation" not in lay and "/dash/strategies" in lay), codes
        oku, cu = denied("user@test.local", "UserPassw1")
        login(c, "admin@test.local", "AdminPass1")
        lay_a = json.dumps(c.get("/dash/_dash-layout").json(), ensure_ascii=False)
        r9, p9 = c.get("/api/marl/forward/m9/view"), c.get("/api/marl/forward/m9/product")
        x9 = c.get("/api/marl/forward/m9/product", params={"sid": "policy/m8final/s201"}).status_code
        ok9 = u9 == [401, 401] and oku and "/dash/simulation-m9" in lay_a
        print(f"   B2a: standart kullanici {cu} (403 beklenir); admin menude M9: {'/dash/simulation-m9' in lay_a}")
        if FM9.available():
            q9 = p9.json() if p9.status_code == 200 else {}
            ok9 &= r9.status_code == p9.status_code == 200 and x9 == 422 and "m8final" not in r9.text
            ok9 &= q9.get("sid") == FM9.PRODUCT_SID and (bool(q9.get("dates")) or bool(q9.get("note")))
        else:
            ok9 &= r9.status_code == p9.status_code == x9 == 409
        rpage9 = fire(c, "page-content.children", ["/dash/simulation-m9"])
        rall9 = fire(c, "sim9-view-all.data", [1])
        ra9 = rall9.json().get("response", {}) if rall9.status_code == 200 else {}
        vall9, opts9 = ra9.get("sim9-view-all", {}).get("data"), ra9.get("sim9-focus", {}).get("options") or []
        rview9 = fire(c, "sim9-view.data", [vall9, ["ensemble/m9", "rule/ew", "rule/minvar"]])
        vref9 = rview9.json().get("response", {}).get("sim9-view", {}).get("data") if rview9.status_code == 200 else None
        rbook9 = fire(c, "sim9-book.data", [FM9.PRODUCT_SID, 100000])
        bref9 = rbook9.json().get("response", {}).get("sim9-book", {}).get("data") if rbook9.status_code == 200 else None
        rchart9 = fire(c, "sim9-chart.figure", [bref9, vref9, None, "all"], [FM9.PRODUCT_SID, opts9])
        rpan9 = fire(c, "sim9-kpis.children", [bref9, vref9, None], [FM9.PRODUCT_SID, opts9])
        ok9 &= rpage9.status_code == 200 and "İleri test · M9" in json.dumps(rpage9.json(), ensure_ascii=False)
        ok9 &= all(r.status_code == 200 for r in (rall9, rview9, rbook9, rchart9, rpan9))
        ok9 &= bool(opts9) and opts9[0]["value"] == FM9.PRODUCT_SID and "m8final" not in json.dumps(opts9)
        if not (bref9 and vref9):                  # bos depo: sayfa notu ilk yurutme gununu soyler
            ok9 &= "4 Ocak 2027" in json.dumps(rbook9.json(), ensure_ascii=False)
        ok5 &= ok9
    check(f"5. S5 + §3.13: view 401/200 (207 seans, M-none N=12 + 12 tohum satiri), gecersiz anahtar/pencere 422, urun "
          f"200 / sermaye 0 / bilinmeyen strateji 422; lot tablosu ve gunluk defter: lot x kapanis + nakit = deger; "
          f"pano sayfasi + gorunum + defter + render callback'leri 200 (grafik 9 iz); D2 ikinci simulasyon uclari 401; "
          f"B2a standart kullanici 403 + sayfa yetkisiz + menude yok; admin 200 / M8-son-nokta 422 + sayfa ve callback "
          f"zinciri 200", ok5)

    # 6 Faz 12 E: arastirmacinin sayfalari gercek durumla (Basla, Nesiller, Deneyler). M8 ozeti snapshot'tan
    from dashboard.components import m8_results as H
    with TestClient(app) as c:
        login(c, "admin@test.local", "AdminPass1")
        page = {k: json.dumps(fire(c, "page-content.children", [f"/dash/{k}"]).json(), ensure_ascii=False)
                for k in ("", "research/generations", "research/experiments", "research/jobs")}
        day = json.dumps(fire(c, "home-day.children", [0]).json(), ensure_ascii=False)
        gen = json.dumps(fire(c, "gen-table.children", [0]).json(), ensure_ascii=False)
        st = c.get("/api/marl/forward/status").json()
    m8 = H.load_m8_summary()
    f = H.featured(m8)
    bars = H.m8_figure(m8).data[0]
    ok6 = "Günün durumu" in page[""] and "Bu sistem ne yapar?" in page[""] and "Şimdi çalıştır" in page["research/jobs"]
    ok6 &= all(w in page["research/experiments"] for w in ("MARL iletişimsiz (MAPPO)", "Yapay zekâ, basit kurallardan", "exp-m8-chart"))
    # one cikan = bos kol haric en yuksek ortalama; kurallar ondan yukarida; cubuk degerleri ozetle ayni (10 cubuk)
    ok6 &= f["arm"]["kol"] == "M-none" and f["rules_above"] == 4 and len(bars.x) == 10
    ok6 &= sorted(bars.x) == sorted([a["ort"] for a in m8["kollar"]] + [r["ort"] for r in m8["kurallar"]])
    n8, n9 = st.get("n_sessions") or 0, st["generations"]["m9"].get("n_sessions") or 0
    ok6 &= (f"{n8} / {st['read_sessions']} seans" in day or not n8) and "M9 günlük işi" in day and "Okumalar, en erken" in day
    ok6 &= f"{n8} / 126" in gen and f"{n9} / 252" in gen and "m9-prereg-v1" in gen and "m8-2026 (72 politika)" in gen
    lr = st.get("last_run") or {}
    ok6 &= (not lr.get("finished")) or (lr.get("finished_trt") or "").endswith("+03:00")
    check("6. arastirmacinin sayfalari: Basla'nin durum listesi ve Nesiller tablosu API'nin seans sayilariyla ayni; Deneyler'de "
          "one cikan M-none (bos kol haric), 4 kural ustte, M8 grafigi 10 cubuk = snapshot ozeti; son calisma TRT damgali", ok6)
else:
    print("[ATLANDI] 5. dondurulmus arsiv yok")

TRT = MF.TRT
MF._state['attempts'].clear()
MF._state['done'].clear()
mon_20 = datetime(2026, 11, 23, 20, 0, tzinfo=TRT)
ok4 = MF._due(mon_20) and not MF._due(datetime(2026, 11, 23, 18, 59, tzinfo=TRT))
ok4 &= not MF._due(datetime(2026, 11, 28, 20, 0, tzinfo=TRT))                 # cumartesi
MF._state['attempts']['2026-11-23'] = MF.MAX_ATTEMPTS_PER_DAY
ok4 &= not MF._due(mon_20)
MF._state['attempts'].clear()
MF._state['done'].add('2026-11-23')
ok4 &= not MF._due(mon_20) and MF._due(datetime(2026, 11, 24, 19, 30, tzinfo=TRT))
check("4. zamanlayici: hafta ici 19+ calisir; 19 oncesi, hafta sonu, deneme siniri, bitmis gun calismaz", ok4)

print(f"\n{'=' * 60}\nSonuc: {passed} gecti, {failed} kaldi")
sys.exit(1 if failed else 0)
