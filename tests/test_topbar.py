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
  7. Zil callback'i: bos durum, suren bir veri guncellemesiyle rozet ve menu (bildirimlerin kurallari test_jobs.py'de).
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
        check("Kenar cubugunda calisan surum yazar", f'"v{c.get("/health").json()["version"]}"' in layout)

        print("\n3) Kirinti")
        r = fire(c, "topbar-crumb", ["/dash/data"])
        check("Kirinti callback'i calisti", r.status_code == 200, f"(got {r.status_code})")
        crumb = r.json()["response"]["topbar-crumb"]["children"]
        check("Grup dogru", crumb[0]["props"]["children"] == "Araştırma",
              f"(got {crumb[0]['props']['children']!r})")
        check("Sayfa adi dogru", crumb[2]["props"]["children"] == "Veri",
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
        r = fire(c, "url.pathname", ["/dash/data"], ["/dash/"])
        check("Secim yonlendiriyor",
              r.json()["response"].get("url", {}).get("pathname") == "/dash/data",
              f"(got {r.json()['response']})")
        check("Kutu bosaltiliyor",
              r.json()["response"].get("topbar-search", {}).get("value") is None)

        # Ayni sayfa secilirse url'e ayni degeri yazmak display_page'i bosuna
        # tetiklerdi; no_update ile yanitta url hic yer almaz.
        r = fire(c, "url.pathname", ["/dash/data"], ["/dash/data"])
        check("Ayni sayfa yeniden cizilmiyor", "url" not in r.json()["response"],
              f"(got {r.json()['response']})")

        # Sozluk terimi (K28 R4): paletin icinde, Rehber'e capayla gider. Rehber'deyken
        # yalniz capa degisir (sayfa yeniden cizilmez); baska sayfaya gecis capayi temizler.
        from dashboard.pages.guide import load_content  # noqa: E402
        n_terms = len(load_content()[1])
        check("Sozluk terimleri paletin icinde", layout.count("Sözlük · ") == n_terms
              or layout.count("Sözlük · ") == n_terms, f"({n_terms} terim beklendi)")
        r = fire(c, "url.pathname", ["/dash/guide#terim-sharpe"], ["/dash/data"])
        url = r.json()["response"].get("url", {})
        check("Terim secimi Rehber'e capayla gidiyor",
              url.get("pathname") == "/dash/guide" and url.get("hash") == "#terim-sharpe", f"(got {url})")
        r = fire(c, "url.pathname", ["/dash/guide#terim-faz"], ["/dash/guide"])
        url = r.json()["response"].get("url", {})
        check("Rehber'deyken yalniz capa degisiyor",
              "pathname" not in url and url.get("hash") == "#terim-faz", f"(got {url})")
        r = fire(c, "url.pathname", ["/dash/data"], ["/dash/guide"])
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
    check("Kapali grup katlanir (Arastirma) ve her maddesi icinde",
          [g for g, _ in folded] == [R.RESEARCH]
          and all(len(x) == 1 and type(x[0]).__name__ == "Details" and len(x[0].children) == 1 + len(dict(R.menu(True))[g])
                  and not getattr(x[0], "open", False) for g, x in folded), str(folded)[:300])

    print("\n8) Bildirim zili")
    # Gunluk isin gecmisi bu makinenin gercek kaydindan okunur; burada bos sayilir (zildeki is satirlari test_jobs.py'de)
    from app.services import jobs as _jobs
    _jobs.runs = lambda generation: []
    with TestClient(app) as c:
        login(c, "root@test.local", "RootPass1234")
        r = fire(c, "topbar-notify.children", [1])
        check("Zil callback'i calisti", r.status_code == 200, f"(got {r.status_code})")
        badge = r.json()["response"]["topbar-notify-badge"]
        check("Bos durumda rozet gizli, aciklayici satir var",
              "is-empty" in badge["className"] and "Yeni bildirim yok" in r.text, f"(got {badge})")
        _jobs.update_started(["gold", "macro"], "incremental")
        r = fire(c, "topbar-notify.children", [2])
        badge = r.json()["response"]["topbar-notify-badge"]
        text = json.dumps(r.json(), ensure_ascii=False)
        check("Suren is: rozet sayaci, tur sinifi ve menu ogesi",
              badge["children"] == "1" and "is-info" in badge["className"] and "Veri güncellemesi sürüyor" in text
              and "/dash/research/jobs" in text, f"(got {badge})")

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
