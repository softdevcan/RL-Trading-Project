"""Faz 12 E PR 3: iki rolun yolculugu gercek tarayicida, bastan sona (pytest degil). Kabul olcutleri: phase-12-b3-journey.md §8.

    python tests/test_e2e_journeys.py            # ~1 dk; Chrome gerekir (`CHROME_PATH`), stiller CDN'den gelir (internet)
    python tests/test_e2e_journeys.py --shots D  # her adimin goruntusu D dizinine

Gercek uygulama yerel bir kapida acilir; kimlik veritabani ve calisma alanlari gecicidir. Tiklama ve yazma gercek fare/klavye olayidir.
Veri guncellemesi sahtedir (ag yok, `data/` yazilmaz); "Simdi calistir" dugmesine basilmaz. Portfoy adimlarinda saat ve "bugunun paneli"
sahtedir (dondurulmus M8 paneli, `test_portfolios` ile ayni duzenek); panel yoksa test ATLANMAZ, hata verir.
  1. Arastirmaci: giris -> Basla'daki durum satirlari API'nin gercek degerleriyle ayni -> menudeki her sayfa tiklanarak acilir (hata blogu yok)
     -> Isler'de iki neslin gecmisi.
  2. Veri guncelleme iki sekmede: Veri'de baslat, Isler'de surdugunu gor, ikinci istek nedeniyle reddedilir, bitince gecmise yazilir.
  3. Hesap acma -> standart kullanici gecici parolayla girer -> parola degismeden hicbir sayfa acilmaz -> Basla dort adimi gosterir.
  4. Stratejiler -> portfoy baslat -> Portfoylerim -> sonraki seansta deger gelir ve API ile ayni -> gun sec -> kapat. Liste nesle gore gruplu;
     nesiller arasi fark beyani onay sayfasinda ve Rehber'de.
  5. Standart rol: menude yalniz acik sayfalar; arastirma sayfalari "Yetkisiz", uclari 403; arsivlenen adres not gosterir; katalog disi strateji 422.
  6. Geri / ileri / yenileme; tema dugmesi kalici; oturum dusunce ilk tiklama girise goturur, giris ayni sayfaya doner.
  7. 390 px: iki rolde her sayfada yatay tasma yok; ust cubugun her kontrolu ve zilin listesi ekranin icinde (U40).
  8. Butun yolculukta konsol hatasi ya da beklenmeyen basarisiz istek yok; ileri defter ve piyasa verisi dosyalari bayt bayt ayni.
"""
from __future__ import annotations

import dataclasses
import hashlib
import json
import os
import shutil
import socket
import sys
import tempfile
import threading
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tests")]
os.chdir(ROOT)
SHOTS = sys.argv[sys.argv.index("--shots") + 1] if "--shots" in sys.argv else None

_TMP = tempfile.mkdtemp(prefix="rlt_e2e_")
os.environ.update({"AUTH_DB_URL": f"sqlite:///{Path(_TMP, 'auth.db').as_posix()}", "JWT_SECRET_KEY": "test-secret-key-not-for-production",
                   "AUTH_ENABLED": "True", "COOKIE_SECURE": "False", "WORKSPACE_ISOLATION": "True",
                   "WORKSPACES_DIR": os.path.join(_TMP, "workspaces"), "BOOTSTRAP_ADMIN_EMAIL": "", "BOOTSTRAP_ADMIN_PASSWORD": "",
                   "MARL_FORWARD_AUTORUN": "False"})

import uvicorn  # noqa: E402

from _browser import Chrome  # noqa: E402
from app.auth.db import init_db, session_scope  # noqa: E402
from app.auth.models import Role  # noqa: E402
from app.auth.service import create_user  # noqa: E402
from app.api.routes import data as DR  # noqa: E402
from app.main import app  # noqa: E402
from app.services import jobs, virtual_portfolios as VP  # noqa: E402
from dashboard import routes as R  # noqa: E402
from dashboard.components import portfolio_view as PV  # noqa: E402
from dashboard.components.fmt import d_full  # noqa: E402
from marl import forward_catalog as C, forward_job as FJ, forward_views as V, generations as G  # noqa: E402
from marl import panel as PN, portfolio_book as PB  # noqa: E402

ADMIN, USER = ("arastirmaci@test.local", "AdminPass1"), ("yeni@test.local", "Yolculuk2026")
OPEN = {"/", "/strategies", "/portfolios", "/portfolios/new", "/portfolios/<pid>", "/guide", "/account"}       # standart rolun sayfalari
USER_MENU = ["/dash/", "/dash/strategies", "/dash/portfolios", "/dash/guide", "/dash/account", "/logout"]
GEN_NOTE = "önceden planlanmış bir karşılaştırma değildir"
passed = failed = 0


def check(name, bad):
    """`bad`: saglanmayan kosullarin listesi."""
    global passed, failed
    print(f"[{'OK' if not bad else 'HATA'}] {name}" + ("" if not bad else f"\n       {bad}"), flush=True)
    passed, failed = passed + (not bad), failed + bool(bad)


def missing(**conds) -> list:
    return [k for k, ok in conds.items() if not ok]


def digest() -> dict:
    """Testin dokunmamasi gereken dosyalar: ileri defterler ve piyasa verisi."""
    return {str(p): hashlib.sha256(p.read_bytes()).hexdigest() for d in ("data/marl/forward", "data/bist", "data/macro", "data/gold")
            for p in sorted(Path(d).rglob("*")) if p.is_file()}


# --- sahte saat, panel ve veri guncellemesi ------------------------------------------------------------------------------
STATE = {"until": None, "now": None}                                     # until None: gercek ileri panel ve saat
FULL = PN.load_npz(V.PANEL_M8)
real_market, real_stamp, real_now = V._forward_market, PB.input_stamp, VP.now
V._forward_market = lambda: (FJ.truncate(FULL, STATE["until"]), str(FULL["dates"][-1])) if STATE["until"] else real_market()
PB.input_stamp = lambda: (STATE["until"],) if STATE["until"] else real_stamp()
VP.now = lambda: STATE["now"] or real_now()
gate = threading.Event()


def fake_update(request):
    jobs.update_step(request.sources[0])
    gate.wait(30)
    return {"status": "success", "results": {s: {"mode": request.mode, "new_rows": 3, "total_rows": 10} for s in request.sources}}


DR._update_data_locked = fake_update


def real_time() -> None:
    G.BY_NAME = {g.name: g for g in G.ALL}
    STATE.update(until=None, now=None)
    PB.clear()


def at(day: str, hour: int) -> None:
    G.BY_NAME = {g.name: dataclasses.replace(g, forward_start="2026-06-01") for g in G.ALL}       # ileri test sahte saatten once basladi
    STATE.update(until=day, now=datetime(*map(int, day.split("-")), hour, tzinfo=C.TRT))
    PB.clear()


# --- yardimcilar ---------------------------------------------------------------------------------------------------------
def shot(p, name):
    if SHOTS:
        os.makedirs(SHOTS, exist_ok=True)
        p.screenshot(os.path.join(SHOTS, f"{name}.png"))


def login(p, who, target="/dash/"):
    p.goto(f"/login?next={target}", dash=False)
    submit_login(p, who)


def submit_login(p, who):
    p.fill("#email", who[0])
    p.fill("#password", who[1])
    p.click("button[type=submit]")


def title(p) -> str:
    return p.text(".page-title")


def open_menu(p, page) -> None:
    """Menuden tiklayarak acar; kapali grubu once acar."""
    link = f'#sidebar a[href="{page.href}"]'
    if not p.ev(f"!!document.querySelector('{link}').checkVisibility()"):
        p.click("#sidebar .sidebar-group-toggle")
    p.click(link)
    p.wait(f"location.pathname === '{page.href}'")
    p.settle()


def overflow(p) -> int:
    return p.ev("document.documentElement.scrollWidth - window.innerWidth")


def outside(p, sel) -> list:
    """`sel`in ekran disina tasan ya da kenari baska bir seyin altinda kalan gorunur ogeleri (yana kayan tablolarin ici haric)."""
    return p.ev(f"""[...document.querySelectorAll({json.dumps(sel)})].filter(e => {{ const r = e.getBoundingClientRect(), y = r.top + r.height / 2;
      if (!r.width || e.closest('.pf-scroll, .dash-table-container')) return false;
      if (r.left < 0 || r.right > window.innerWidth) return true;
      return y > 0 && y < window.innerHeight && [r.left + 6, r.right - 6].some(x => {{ const h = document.elementFromPoint(x, y);
        return h && !e.contains(h) && !h.contains(e); }}); }}).map(e => e.id || e.className)""")


# --- yolculuklar ---------------------------------------------------------------------------------------------------------
def researcher(a) -> None:
    login(a, ADMIN)
    a.wait("location.pathname === '/dash/'")
    a.settle()
    st = a.fetch("GET", "/api/marl/forward/status")[1]
    a.wait("document.querySelectorAll('#home-day li').length >= 3", "Basla durum satirlari")
    rows, m9 = a.text("#home-day"), st["generations"]["m9"]
    mc = (st.get("last_run") or {}).get("margin_coverage") or {}
    want = {"m8": f"{st['n_sessions']} / {st['read_sessions']} seans" if st["n_sessions"] else d_full(st["forward_start"]),
            "m9": f"{m9['n_sessions']} / {m9['read_sessions']} seans" if m9.get("n_sessions") else d_full(m9["forward_start"]),
            "marj": d_full(mc["horizon_end"]) if mc.get("horizon_end") else "Fiyat marjı denetimi", "veri": "Eğitim paneli"}
    text = rows + a.text("#home-day-data")
    bad = [f"Basla {k}: {w!r} yok" for k, w in want.items() if w not in text]
    shot(a, "1-basla-arastirmaci")
    for page in [p for p in R.PAGES if p.in_menu]:
        open_menu(a, page)
        if not title(a) or a.ev("!!document.querySelector('#page-content .state-error, #page-content .alert-danger')") or overflow(a) > 0:
            bad.append(f"{page.path}: baslik {title(a)!r}, tasma {overflow(a)}, {a.text('#page-content')[:200]}")
        if page.module == "jobs":
            a.wait("document.querySelectorAll('#jobs-forward .pf-group').length === 2", "Isler: M8 ve M9 bloklari")
            runs = a.fetch("GET", "/api/jobs")[1]["forward"]["runs"]
            got = a.ev("document.querySelectorAll('#jobs-forward tbody tr').length")
            bad += [] if got == len(runs["m8"]) + len(runs["m9"]) else [f"Isler: {got} satir, API {[len(x) for x in runs.values()]}"]
            shot(a, "1-isler")
    check(f"1. arastirmaci: Basla satirlari gercek durumla ayni; menudeki {sum(p.in_menu for p in R.PAGES)} sayfa hatasiz; Isler'de iki nesil", bad)


def data_update(a) -> None:
    b = a.tab()
    a.goto("/dash/data")
    b.goto("/dash/research/jobs")
    a.click("#data-incremental-btn")
    b.goto("/dash/research/jobs")
    b.wait("document.querySelector('#jobs-data').innerText.includes('Güncelleme sürüyor')", "Isler: suren guncelleme")
    shot(b, "2-isler-suruyor")
    b.goto("/dash/data")
    b.click("#data-incremental-btn")
    b.wait("document.querySelector('#data-action-result').innerText.includes('zaten çalışıyor')", "ikinci istek nedeniyle reddedilir")
    gate.set()
    a.wait("document.querySelector('#data-action-result').innerText.length > 5", "Veri: sonuc")
    a.settle()
    done = a.text("#data-action-result")
    b.goto("/dash/research/jobs")
    b.wait("document.querySelector('#jobs-data tbody tr')", "Isler: gecmis")
    hist = b.text("#jobs-data tbody tr")
    check("2. veri guncelleme: Veri'de baslar, ikinci sekmede Isler ilerlemeyi gosterir, ikinci istek nedeniyle reddedilir, gecmise yazilir",
          missing(sonuc="başarısız" not in done.lower(), gecmis="tamamlandı" in hist and ADMIN[0] in hist, suren="sürüyor" not in b.text("#jobs-data")))
    a.take_errors(), b.take_errors()


def first_login(a, u) -> None:
    a.goto("/dash/users")
    a.fill("#users-new-email", USER[0])
    a.fill("#users-new-name", "Yeni Kullanıcı")
    a.click("#users-create-btn")
    a.wait("document.querySelector('#users-alert code')", "gecici parola")
    temp = a.text("#users-alert code")
    login(u, (USER[0], temp))
    u.wait("location.pathname === '/change-password'", "zorunlu parola degisimi")
    locked = []
    for path in ("/dash/", "/dash/strategies"):
        u.goto(path, dash=False)
        locked.append(u.path())
    api = u.fetch("GET", "/api/portfolios")[0]
    u.goto("/change-password", dash=False)
    shot(u, "3-parola")
    for sel, value in (("#current_password", temp), ("#new_password", USER[1]), ("#confirm_password", USER[1])):
        u.fill(sel, value)
    u.click("button[type=submit]")
    u.wait("location.pathname === '/dash/' || location.pathname === '/login'", "parola degisti")
    if u.path() == "/login":
        submit_login(u, USER)
        u.wait("location.pathname === '/dash/'")
    u.settle()
    steps = u.ev("[...document.querySelectorAll('.pf-steps li')].map(e => e.className)")
    shot(u, "3-basla-kullanici")
    check("3. yeni hesap: gecici parola -> zorunlu degisim (once hicbir sayfa ve uc acik degil) -> Basla'da dort adim",
          missing(kilit=locked == ["/change-password"] * 2, api=api == 403, adim=len(steps) == 4 and "pf-step-sirada" in steps[0],
                  baslik=title(u) == "Başla") + ([f"kilit {locked} api {api}"] if locked != ["/change-password"] * 2 or api != 403 else []))


def portfolio(u) -> str:
    at("2026-10-05", 11)
    open_menu(u, R.BY_PATH["/strategies"])
    u.click('#page-content a[href="/dash/portfolios/new?strategy=m8/ogrenen"]')
    u.wait("location.pathname === '/dash/portfolios/new'")
    u.settle()
    u.fill("#pfn-capital", "1.000")
    u.wait("document.querySelector('#pfn-capital-msg').innerText.includes('arasında olmalı')", "sermaye siniri uyarisi")
    u.fill("#pfn-capital", "250.000")
    u.wait("document.querySelector('#pfn-summary').innerText.includes('250.000')", "onay ozeti")
    confirm, how = u.text("#pfn-summary"), u.text("#page-content")
    shot(u, "4-onay")
    u.click("#pfn-create")
    u.wait("/^\\/dash\\/portfolios\\/[0-9a-f]{32}$/.test(location.pathname)", "portfoy sayfasi")
    u.settle()
    pid = u.path().rsplit("/", 1)[1]
    wait = u.text("#pf-body")
    u.goto("/dash/portfolios")
    listed = u.text("#page-content")
    at("2026-10-07", 20)                                                   # iki seans sonra, aksam
    u.click(f'#page-content a[href="/dash/portfolios/{pid}"]')
    u.wait("document.querySelector('#pf-chart .main-svg')", "deger grafigi")
    u.settle()
    det = u.fetch("GET", f"/api/portfolios/{pid}")[1]
    page = u.text("#pf-body")
    shot(u, "4-portfoy")
    u.click("#pf-day")
    first = PV.d_long(det["dates"][0])
    u.click('[role="option"], .dash-dropdown-option', first)
    u.wait(f"document.querySelector('#pf-day-body').innerText.includes({json.dumps(first)})", "gun ozeti")
    day = u.fetch("GET", f"/api/portfolios/{pid}?day={det['dates'][0]}")[1]["day"]
    day_text = u.text("#pf-day-body")
    u.click("#pf-action")
    u.click("#pf-confirm")
    u.wait("document.querySelector('#pf-body').innerText.includes('kapandı')", "portfoy kapandi")
    u.settle()
    u.goto("/dash/portfolios")
    after = u.text("#page-content")
    shot(u, "4-portfoylerim")
    open_menu(u, R.BY_PATH["/guide"])
    guide = u.ev("document.querySelector('#page-content').textContent")
    check("4. portfoy: vitrin -> onay -> bekliyor -> iki seans sonra deger = API -> gun secimi -> kapatma; nesle gore grup; nesil beyani iki yerde",
          missing(onay="6 Ekim 2026" in confirm and "değiştirilemez" in confirm, beyan=GEN_NOTE in how, rehber=GEN_NOTE in guide,
                  bekliyor="Vazgeç" in wait and "6 Ekim 2026" in wait, liste="M8" in listed and "(1 / 5)" in listed,
                  seans=det["n_sessions"] == 2 and det["first_date"] == "2026-10-06", deger=PV.tl(det["value"]) in page,
                  gun=PV.tl(day["value"]) in day_text, kapali="(0 / 5)" in after and "Kapananlar (1)" in after))
    return pid


def limits_of_user(u) -> None:
    u.goto("/dash/")
    links = u.ev("[...document.querySelectorAll('#sidebar a')].map(a => a.getAttribute('href'))")
    bad = [] if links == USER_MENU else [f"menu {links}"]
    if u.ev("!!document.querySelector('#topbar-notify')"):
        bad.append("zil gorunuyor")
    closed = [p for p in R.PAGES if p.path not in OPEN]
    for page in closed:
        u.goto(page.href)
        if "Yetkisiz erişim" not in u.text("#page-content"):
            bad.append(f"{page.path} acildi")
    for path in R.ARCHIVED:
        u.goto(R.PREFIX + path)
        if "Bu sayfa arşivlendi" not in u.text("#page-content") or "Araştırma bölümü" in u.text("#page-content"):
            bad.append(f"arsiv notu {path}")
    u.take_errors()
    apis = [("GET", p) for p in ("/api/marl/forward/status", "/api/marl/forward/view", "/api/marl/forward/product?sid=rule/ew",
                                 "/api/marl/forward/m9/view", "/api/marl/forward/m9/product", "/api/jobs", "/api/trading/data/status")]
    codes = {p: u.fetch(m, p)[0] for m, p in [*apis, ("POST", "/api/marl/forward/run"), ("POST", "/api/trading/data/update")]}
    bad += [f"{p} -> {c}" for p, c in codes.items() if c != 403]
    off = [u.fetch("POST", "/api/portfolios", {"strategy": s, "capital": 100_000})[0] for s in ("policy/m9/s201", "m9/yok")]
    bad += [] if off == [422, 422] else [f"katalog disi {off}"]
    expected = {f"http {c}" for c in (403, 422)}
    bad += [e for e in u.take_errors() if e[:8] not in expected]
    check(f"5. standart rol: menu 4 sayfa; {len(closed)} arastirma sayfasi 'Yetkisiz', {len(codes)} uc 403; "
          f"{len(R.ARCHIVED)} arsiv adresi not gosterir; katalog disi strateji 422", bad)


def navigation(u) -> None:
    u.goto("/dash/")
    open_menu(u, R.BY_PATH["/strategies"])
    open_menu(u, R.BY_PATH["/portfolios"])
    seen = []
    for js in ("history.back()", "history.back()", "history.forward()", "location.reload()"):
        before = u.path()
        u.ev(js)
        u.wait("document.readyState === 'complete'" if "reload" in js else f"location.pathname !== '{before}'")
        time.sleep(0.3)
        u.settle()
        seen.append((u.path(), title(u)))
    want = [("/dash/strategies", "Stratejiler"), ("/dash/", "Başla"), ("/dash/strategies", "Stratejiler"), ("/dash/strategies", "Stratejiler")]
    theme, themes = "document.documentElement.getAttribute('data-theme') || 'system'", []
    for _ in range(3):
        u.click("#theme-toggle")
        time.sleep(0.2)
        themes.append(u.ev(theme))
    u.click("#theme-toggle")
    time.sleep(0.5)
    kept = u.ev(theme)
    u.goto("/dash/strategies")
    same = u.ev(theme) == kept
    u.take_errors()
    u.cmd("Network.clearBrowserCookies")                                   # oturum dustu; acik sekme bunu bilmiyor
    u.click('#sidebar a[href="/dash/portfolios"]')
    u.wait("location.pathname === '/login'", "oturum dusunce girise yonlenir")
    submit_login(u, USER)
    u.wait("location.pathname.startsWith('/dash/')")
    u.settle()
    back = (u.path(), title(u))
    # Dash 4.1 sayfa kodu 401 govdesini iki kez okur; yonlenmeden once yetisirse istisna duser (yuk altinda goruldu).
    odd = [e for e in u.take_errors() if not e.startswith(("http 401", "konsol")) and "body stream already read" not in e]
    check("6. geri / ileri / yenileme dogru sayfada; tema dugmesi uc durumu dolasir ve kalici; oturum dusunce giris, sonra ayni sayfa",
          missing(gezinme=seen == want, tema=sorted(themes) == ["dark", "light", "system"] and same,
                  donus=back == ("/dash/portfolios", "Portföylerim"), istek=not odd) + ([f"{seen}"] if seen != want else [])
          + ([f"{back}"] if back[0] != "/dash/portfolios" else []) + odd)


def phone(a, u) -> None:
    real_time()                                                            # arastirma sayfalari gercek ileri paneli okur
    bad = []
    for who, p, ok in (("arastirmaci", a, lambda x: True), ("kullanici", u, lambda x: x.path in OPEN)):
        p.size(390, 844)
        for page in [x for x in R.PAGES if ok(x) and not x.has_param]:
            p.goto(page.href)
            cut = outside(p, "#topbar button, #topbar .topbar-search, #page-content .btn")
            if overflow(p) > 0 or cut:
                bad.append(f"{who} {page.path}: tasma {overflow(p)}, ekran disi {cut}")
        p.click("#theme-toggle")                                           # gorunur ve tiklanabilir
        shot(p, f"7-telefon-{who}")
    a.click("#topbar-notify button")
    a.wait("document.querySelector('#topbar-notify .dropdown-menu.show')", "zil listesi")
    time.sleep(0.3)
    if outside(a, "#topbar-notify .dropdown-menu"):
        bad.append(f"zil listesi ekran disinda: {a.ev('JSON.stringify(document.querySelector(`#topbar-notify .dropdown-menu`).getBoundingClientRect())')}")
    shot(a, "7-telefon-zil")
    check("7. 390 px: iki rolde her sayfa tasmasiz, dugmeler ve ust cubuk ekranin icinde, zil listesi okunuyor", bad)


def main() -> int:
    before = digest()
    init_db()
    with session_scope() as db:
        create_user(db, email=ADMIN[0], password=ADMIN[1], full_name="Deneme Araştırmacı", role=Role.ADMIN, created_by="test",
                    must_change_password=False)
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning"))
    threading.Thread(target=server.run, daemon=True).start()
    while not server.started:
        time.sleep(0.05)
    t0 = time.time()
    try:
        with Chrome() as chrome:
            a, u = chrome.page(f"http://127.0.0.1:{port}"), chrome.page(f"http://127.0.0.1:{port}")
            errors = []
            for step, pages in ((researcher, (a,)), (data_update, (a,)), (first_login, (a, u)), (portfolio, (u,)), (limits_of_user, (u,)),
                                (navigation, (u,)), (phone, (a, u))):
                t = time.time()
                try:
                    step(*pages)
                except AssertionError as exc:                              # kalan adimlar oncekine bagli: burada durulur
                    for p, n in ((a, "a"), (u, "u")):
                        shot(p, f"HATA-{step.__name__}-{n}")
                    check(f"{step.__name__} yarida kaldi", [str(exc)])
                    break
                finally:
                    print(f"       {step.__name__}: {time.time() - t:.1f} sn", flush=True)
                errors += [f"{step.__name__}: {e}" for p in pages for e in p.take_errors()
                           if not (step is first_login and e.startswith("http 403: /api/portfolios"))]
    finally:
        server.should_exit = True
    changed = [k for k, v in digest().items() if before.get(k) != v] + [k for k in before if not os.path.exists(k)]
    check("8. konsol hatasi ve beklenmeyen basarisiz istek yok; ileri defter ve piyasa verisi bayt bayt ayni", errors + changed)
    print(f"\n{'=' * 60}\nSonuc: {passed} gecti, {failed} kaldi ({time.time() - t0:.0f} sn)")
    return 1 if failed else 0


if __name__ == "__main__":
    code = main()
    shutil.rmtree(_TMP, ignore_errors=True)
    sys.exit(code)
