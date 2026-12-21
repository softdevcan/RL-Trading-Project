"""Ust cubuk testi (pytest degil, dogrudan `python` ile).

    python tests/test_topbar.py

Ne dogrular (Faz 8, G):
  1. Ust cubuk DOM'da; gorunum anahtari TASINDI, cogaltilmadi (tek kopya).
  2. Kirinti (grup > sayfa) her rota icin dogru; bilinmeyen rotada bos kalir.
  3. Baglamsal eylem belgelenen akisi izliyor; akista karsiligi olmayan
     sayfada slot bos.
  4. Arama secenekleri role duyarli: admin grubu yalnizca admin'e gorunur.
  5. Aramadan secim url'i degistirip kutuyu bosaltiyor; ayni sayfa secilirse
     sayfa bosuna yeniden cizilmiyor (no_update). Sozluk terimleri (K28 R4)
     paletin icinde; secim Rehber'e `#terim-<id>` capasiyla gidiyor, Rehber'deyken
     yalniz capa degisiyor, baska sayfaya gecis capayi temizliyor.
  6. Yapisal bekci: kenar cubugundaki her menu maddesinin kirinti karsiligi
     var. Menuye madde eklenip buraya eklenmezse ust cubuk sessizce bosalir. Kapali gelen gruplar (Faz 12 E)
     `<details>`; maddeleri yine DOM'da.
  7. Bildirimler: /api/account/notifications bellekteki calisma durumlarindan
     ne uretiyor (suren/hatali/yeni biten), "yakinda bitti" penceresi disinda
     kalan kosum zilde asili kaliyor mu, baska kullanicinin kosumu siziyor mu,
     ve zil callback'i rozeti/menuyu dogru dolduruyor mu.
"""

from __future__ import annotations

import json
import os
import shutil
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

_TMP = tempfile.mkdtemp(prefix="rlt_topbar_test_")

os.environ["AUTH_DB_URL"] = f"sqlite:///{os.path.join(_TMP, 'auth.db').replace(os.sep, '/')}"
os.environ["JWT_SECRET_KEY"] = "test-secret-key-not-for-production"
os.environ["AUTH_ENABLED"] = "True"
os.environ["WORKSPACES_DIR"] = os.path.join(_TMP, "workspaces")
os.environ["BOOTSTRAP_ADMIN_EMAIL"] = ""
os.environ["BOOTSTRAP_ADMIN_PASSWORD"] = ""

from app.core.config import get_settings  # noqa: E402

get_settings.cache_clear()

from fastapi.testclient import TestClient  # noqa: E402

from app.auth import security  # noqa: E402
from app.auth.db import init_db, reset_engine, session_scope  # noqa: E402
from app.auth.models import Role  # noqa: E402
from app.auth.service import create_user  # noqa: E402

PASSED: list[str] = []
FAILED: list[str] = []


def check(name: str, condition: bool, detail: str = "") -> None:
    if condition:
        PASSED.append(name)
        print(f"  [OK]   {name}")
    else:
        FAILED.append(name)
        print(f"  [FAIL] {name} {detail}")


def login(client: TestClient, email: str, password: str) -> bool:
    return client.post("/auth/login",
                       json={"email": email, "password": password}).status_code == 200


def _outputs_of(key: str):
    """`..a.p...b.q..` / `a.p` -> Dash'in bekledigi output spec."""
    def one(part: str) -> dict:
        cid, _, prop = part.partition(".")
        return {"id": cid, "property": prop.split("@")[0]}
    if key.startswith("..") and key.endswith(".."):
        return [one(part) for part in key[2:-2].split("...")]
    return one(key)


def main() -> int:
    print("1) Kurulum")
    reset_engine()
    security.reset_secret_cache()
    init_db()
    with session_scope() as db:
        create_user(db, email="user@test.local", password="UserPass1234",
                    full_name="Ali Veli", role=Role.USER, created_by="test",
                    must_change_password=False)
        create_user(db, email="root@test.local", password="RootPass1234",
                    full_name="Root Admin", role=Role.ADMIN, created_by="test",
                    must_change_password=False)
    check("Kullanicilar olusturuldu", True)

    from app.main import app, _dash_app  # noqa: E402
    from dashboard import routes as R  # noqa: E402

    def fire(client: TestClient, fragment: str, inputs: list, states: list | None = None):
        key = next(k for k in _dash_app.callback_map if fragment in k)
        entry = _dash_app.callback_map[key]
        body = {
            "output": key,
            "outputs": _outputs_of(key),
            "inputs": [dict(d, value=v) for d, v in zip(entry["inputs"], inputs)],
            "state": [dict(d, value=v)
                      for d, v in zip(entry.get("state") or [], states or [])],
            "changedPropIds": [f"{d['id']}.{d['property']}" for d in entry["inputs"]],
        }
        return client.post("/dash/_dash-update-component", json=body,
                           headers={"X-CSRF-Token": client.cookies.get("rlt_csrf") or ""})

    print("\n2) Yerlesim ve tasinan gorunum anahtari")
    with TestClient(app) as c:
        check("Giris basarili", login(c, "root@test.local", "RootPass1234"))
        layout = c.get("/dash/_dash-layout").text
        check("Ust cubuk DOM'da", '"topbar"' in layout)
        # Tasima, cogaltma degil: iki kopya kalirsa biri tiklaninca digerinin
        # etiketi guncellenmez ve tema anahtari tutarsiz gorunur.
        check("Gorunum anahtari tek kopya", layout.count('"theme-toggle"') == 1,
              f"(got {layout.count(chr(34) + 'theme-toggle' + chr(34))})")
        check("Arama kutusu DOM'da", '"topbar-search"' in layout)
        check("Kenar cubugu hesap satiri duruyor", "sidebar-account" in layout)

        print("\n3) Kirinti")
        r = fire(c, "topbar-crumb", ["/dash/training"])
        check("Kirinti callback'i calisti", r.status_code == 200, f"(got {r.status_code})")
        crumb = r.json()["response"]["topbar-crumb"]["children"]
        check("Grup dogru", crumb[0]["props"]["children"] == "Eski hat",
              f"(got {crumb[0]['props']['children']!r})")
        check("Sayfa adi dogru", crumb[2]["props"]["children"] == "Eğitim",
              f"(got {crumb[2]['props']['children']!r})")

        r = fire(c, "topbar-crumb", ["/dash/"])
        crumb = r.json()["response"]["topbar-crumb"]["children"]
        check("Ana sayfa kirintisi: grup adi yok, yalniz sayfa (Faz 12 E)",
              [x["props"]["children"] for x in crumb] == ["Başla"], f"(got {crumb})")

        r = fire(c, "topbar-crumb", ["/dash/bilinmeyen"])
        check("Bilinmeyen rotada kirinti bos",
              r.json()["response"]["topbar-crumb"]["children"] == [],
              f"(got {r.json()['response']['topbar-crumb']['children']})")

        print("\n4) Baglamsal eylem")
        r = fire(c, "topbar-crumb", ["/dash/data"])
        actions = r.json()["response"]["topbar-actions"]["children"]
        check("Veri sayfasinda sonraki adim var", bool(actions))
        check("Sonraki adim Isler'e goturuyor",
              actions and actions[0]["props"]["href"] == "/dash/research/jobs",
              f"(got {actions[0]['props']['href'] if actions else None})")

        r = fire(c, "topbar-crumb", ["/dash/account"])
        check("Hesabim akista degil, slot bos",
              r.json()["response"]["topbar-actions"]["children"] == [])

        print("\n5) Arama")
        r = fire(c, "url.pathname", ["/dash/models"], ["/dash/"])
        check("Secim yonlendiriyor",
              r.json()["response"].get("url", {}).get("pathname") == "/dash/models",
              f"(got {r.json()['response']})")
        check("Kutu bosaltiliyor",
              r.json()["response"].get("topbar-search", {}).get("value") is None)

        # Ayni sayfa secilirse url'e ayni degeri yazmak display_page'i bosuna
        # tetiklerdi; no_update ile yanitta url hic yer almaz.
        r = fire(c, "url.pathname", ["/dash/models"], ["/dash/models"])
        check("Ayni sayfa yeniden cizilmiyor", "url" not in r.json()["response"],
              f"(got {r.json()['response']})")

        # Sozluk terimi (K28 R4): paletin icinde, Rehber'e capayla gider. Rehber'deyken
        # yalniz capa degisir (sayfa yeniden cizilmez); baska sayfaya gecis capayi temizler.
        from dashboard.pages.guide import load_content  # noqa: E402
        n_terms = len(load_content()[1])
        check("Sozluk terimleri paletin icinde", layout.count("Sözlük · ") == n_terms
              or layout.count("Sözlük · ") == n_terms, f"({n_terms} terim beklendi)")
        r = fire(c, "url.pathname", ["/dash/guide#terim-sharpe"], ["/dash/models"])
        url = r.json()["response"].get("url", {})
        check("Terim secimi Rehber'e capayla gidiyor",
              url.get("pathname") == "/dash/guide" and url.get("hash") == "#terim-sharpe", f"(got {url})")
        r = fire(c, "url.pathname", ["/dash/guide#terim-faz"], ["/dash/guide"])
        url = r.json()["response"].get("url", {})
        check("Rehber'deyken yalniz capa degisiyor",
              "pathname" not in url and url.get("hash") == "#terim-faz", f"(got {url})")
        r = fire(c, "url.pathname", ["/dash/models"], ["/dash/guide"])
        check("Sayfa secimi capayi temizliyor",
              r.json()["response"].get("url", {}).get("hash") == "", f"(got {r.json()['response']})")

    print("\n6) Arama secenekleri role duyarli")
    with TestClient(app) as c:
        login(c, "user@test.local", "UserPass1234")
        # JSON unicode kacisli gelir; Turkce etiket (Faz 11 §3.14) icin coz
        layout = json.dumps(c.get("/dash/_dash-layout").json(), ensure_ascii=False)
        check("user Yonetim grubunu gormuyor", "Yönetim" not in layout)
    with TestClient(app) as c:
        login(c, "root@test.local", "RootPass1234")
        layout = json.dumps(c.get("/dash/_dash-layout").json(), ensure_ascii=False)
        check("admin Yonetim grubunu goruyor", "Yönetim" in layout)

    print("\n7) Yapisal bekci")
    # Menu, kirinti ve siradaki adim tek tablodan (dashboard/routes.py); adresler tekil, hedefler gecerli olmali
    hrefs = [p.href for p in R.PAGES]
    check("Rota tablosunda adresler tekil", len(hrefs) == len(set(hrefs)), f"{hrefs}")
    missing = [p.href for _g, pages in R.menu(True) for p in pages if R.find(p.href) is not p]
    check("Her menu maddesinin kirintisi var", not missing, f"eksik: {missing}")
    bad = [p.href for p in R.PAGES if p.next and p.next[2] not in R.BY_PATH]
    check("Sonraki adim haritasi gecerli rotalara isaret ediyor", not bad, f"gecersiz: {bad}")
    from dashboard.components import sidebar as SB  # noqa: E402
    folded = [(g, SB._group(g, pages, i)) for i, (g, pages) in enumerate(R.menu(True)) if g in R.COLLAPSED]
    check("Kapali gruplar katlanir (Arastirma, Eski hat) ve her maddesi icinde",
          [g for g, _ in folded] == [R.RESEARCH, R.LEGACY]
          and all(len(x) == 1 and type(x[0]).__name__ == "Details" and len(x[0].children) == 1 + len(dict(R.menu(True))[g])
                  and not getattr(x[0], "open", False) for g, x in folded), str(folded)[:300])

    print("\n8) Bildirimler (/api/account/notifications + zil)")
    # Bildirimler kalici bir tablodan degil, BELLEKTEKI calisma durumlarindan
    # uretiliyor. Test de o sozlukleri dogrudan kurup ucun ne cikardigina bakar.
    import time as _time

    from app.api.routes.account import NOTIFY_RECENT_SECONDS
    from app.api.routes.trading import _empty_training_state, _training_states
    from app.services.prediction_service import _training_state as pred_state
    from app.auth.models import User

    with session_scope() as db:
        uid = db.query(User).filter(User.email == "root@test.local").first().id      # zil arastirmacida (Faz 12 B2)
        other = db.query(User).filter(User.email == "user@test.local").first().id

    # Gunluk isin gecmisi bu makinenin gercek kaydindan okunur; burada bos sayilir (zildeki is satirlari test_jobs.py'de)
    from app.services import jobs as _jobs
    _jobs.runs = lambda generation: []

    def notifications(client: TestClient) -> list:
        r = client.get("/api/account/notifications")
        return r.json().get("items", []) if r.status_code == 200 else [{"http": r.status_code}]

    with TestClient(app) as c:
        check("Giris (bildirim)", login(c, "root@test.local", "RootPass1234"))

        _training_states.clear()
        pred_state.clear()
        check("Hicbir sey calismiyorken zil bos", notifications(c) == [],
              f"(got {notifications(c)})")

        _training_states[uid] = {**_empty_training_state(), "is_training": True,
                                 "state": "running", "current_step": 43,
                                 "total_steps": 100}
        items = notifications(c)
        check("Suren egitim bildiriliyor",
              any(i["id"] == "rl-training" for i in items), f"(got {items})")
        check("Ilerleme yuzdesi tasiniyor",
              any("%43" in (i.get("body") or "") for i in items), f"(got {items})")

        _training_states[uid] = {**_empty_training_state(), "state": "error",
                                 "error": "CUDA out of memory"}
        items = notifications(c)
        check("Hata bildiriliyor", any(i["kind"] == "error" for i in items),
              f"(got {items})")
        check("Hata metni tasiniyor",
              any("CUDA" in (i.get("body") or "") for i in items), f"(got {items})")

        _training_states[uid] = {**_empty_training_state(), "state": "completed",
                                 "finished_ts": _time.time()}
        check("Yeni biten egitim bildiriliyor",
              any(i["id"] == "rl-done" for i in notifications(c)))

        # Pencere disinda kalan kosum zilde asili kalmamali
        _training_states[uid] = {**_empty_training_state(), "state": "completed",
                                 "finished_ts": _time.time() - NOTIFY_RECENT_SECONDS - 60}
        check("Eski kosum zilde asili kalmiyor", notifications(c) == [],
              f"(got {notifications(c)})")

        # Damgasiz "completed" gosterilmez: ne zaman bittigini bilmiyoruz
        _training_states[uid] = {**_empty_training_state(), "state": "completed"}
        check("Zaman damgasiz bitis gosterilmiyor", notifications(c) == [],
              f"(got {notifications(c)})")

        print("\n  -- tahmin egitimi --")
        _training_states.clear()
        pred_state[(uid, "AKBNK.IS", "daily", "yfinance")] = {
            "state": "running", "source": "yfinance",
            "started_at": "2026-08-30T10:00:00", "finished_at": None,
            "error": None, "result": None,
        }
        items = notifications(c)
        check("Suren tahmin egitimi bildiriliyor",
              any("AKBNK.IS" in i["title"] for i in items), f"(got {items})")

        # Baska kullanicinin kosumu sizmamali
        pred_state[(other, "THYAO.IS", "daily", "yfinance")] = {
            "state": "running", "source": "yfinance",
            "started_at": "2026-08-30T10:00:00", "finished_at": None,
            "error": None, "result": None,
        }
        _training_states[other] = {**_empty_training_state(), "is_training": True,
                                   "state": "running", "current_step": 1,
                                   "total_steps": 10}
        items = notifications(c)
        check("Baska kullanicinin tahmin egitimi sizmiyor",
              not any("THYAO.IS" in i["title"] for i in items), f"(got {items})")
        check("Baska kullanicinin RL egitimi sizmiyor",
              not any(i["id"] == "rl-training" for i in items), f"(got {items})")

        print("\n  -- zil callback'i --")
        r = fire(c, "topbar-notify.children", [1])
        check("Zil callback'i calisti", r.status_code == 200, f"(got {r.status_code})")
        resp = r.json()["response"] if r.status_code == 200 else {}
        check("Rozet sayaci dolduruldu",
              resp.get("topbar-notify-badge", {}).get("children") == "1",
              f"(got {resp.get('topbar-notify-badge')})")
        check("Rozet turu sinifa yansiyor",
              "is-info" in (resp.get("topbar-notify-badge", {}).get("className") or ""),
              f"(got {resp.get('topbar-notify-badge')})")
        check("Menu ogesi uretildi", "AKBNK.IS" in r.text)

        pred_state.clear()
        _training_states.clear()
        r = fire(c, "topbar-notify.children", [2])
        resp = r.json()["response"]
        check("Bos durumda rozet gizli",
              "is-empty" in resp["topbar-notify-badge"]["className"],
              f"(got {resp['topbar-notify-badge']})")
        check("Bos durumda aciklayici satir var", "Yeni bildirim yok" in r.text)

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
