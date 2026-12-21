"""In-process ASGI client wrappers for all FastAPI backend endpoints.

Dash and FastAPI share one Python process (Dash is mounted under /dash via
WSGIMiddleware), so routing calls through a real TCP/HTTP round-trip was
pure overhead. This module instead talks to the FastAPI `app` object
directly over httpx's ASGI transport: same routing/validation/exception
behavior as a real request, no socket involved.
"""

import asyncio
import contextvars
import os
import threading
from dataclasses import dataclass
from typing import Any, Dict, List, Optional

import httpx

# Base path for API routes (kept for compatibility with callers/logging).
API_BASE = os.environ.get("API_BASE_URL", "http://localhost:8888/api")
TIMEOUT = 30  # seconds

import logging as _logging
_api_log = _logging.getLogger(__name__)
# Every Dash callback makes an in-process ASGI call now; httpx's default
# INFO-level "HTTP Request: ..." line per call would otherwise flood logs.
_logging.getLogger("httpx").setLevel(_logging.WARNING)

def _asgi_transport() -> httpx.ASGITransport:
    """Lazily resolve the FastAPI app (avoids circular import at module load)."""
    from app.main import app as _fastapi_app
    return httpx.ASGITransport(app=_fastapi_app)


def _run(coro):
    """Run an async call from Dash's synchronous callback context.

    A fresh client/loop per call keeps this safe to invoke from any thread
    Dash schedules callbacks on, at the cost of the (cheap, in-process)
    ASGI handshake each time — no TCP socket, no connection pool to manage.
    """
    return asyncio.run(coro)


def _forward_auth() -> tuple[Dict[str, str], Dict[str, str]]:
    """Tarayicinin oturumunu ic ASGI cagrisina tasi.

    Dash callback'i Flask istek baglaminda calisir; oradaki cerezleri
    (oturum + CSRF) FastAPI'ye ilettigimizde AuthGateMiddleware istegi ayni
    kullanici adina dogrular ve calisma alani (workspace) baglamini kurar.
    Erisim jetonu ic cagri icin yeniden uretilir: kullaniciyi dis kapi zaten
    dogruladi. Geri cagirma surerken erisim dolsa da ic cagri oturumu
    yenilemez; yenileseydi yeni cerez tarayiciya ulasamaz, tarayicinin
    yenileme jetonu bosa harcanirdi (U24).
    Baglam yoksa (test, arka plan is parcacigi) bos doner — auth kapaliysa
    zaten gerekmez.
    """
    try:
        from flask import has_request_context, request as flask_request

        if not has_request_context():
            return {}, {}
        cookies = dict(flask_request.cookies)
        headers: Dict[str, str] = {}
        from app.auth.security import create_access_token
        from app.auth.workspace import get_current_user
        from app.core.config import get_settings

        user = get_current_user()
        if user:
            cookies[get_settings().SESSION_COOKIE_NAME] = create_access_token(user["id"], user["email"], user["role"])
        csrf = cookies.get(get_settings().CSRF_COOKIE_NAME)
        if csrf:
            # /api/* yazma istekleri double-submit CSRF dogrulamasindan gecer.
            headers["X-CSRF-Token"] = csrf
        return headers, cookies
    except Exception:  # Flask baglami yok / auth kapali
        return {}, {}


def _trace_headers() -> Dict[str, str]:
    """Denetim izlemesi acikken (RLT_TRACE_DIR, Faz 12 A0b) ic cagriya onu tetikleyen geri cagirmanin
    ciktisini ekler; kapaliyken bos. app/core/trace.py sunucu kaydinda `from_callback` olarak yazar."""
    if not os.environ.get("RLT_TRACE_DIR"):
        return {}
    try:
        from dash import callback_context as _ctx

        outs = _ctx.outputs_list
        first = outs[0] if isinstance(outs, list) and outs else outs
        if isinstance(first, list):
            first = first[0] if first else {}
        oid = first.get("id") if isinstance(first, dict) else None
        label = f"{oid}.{first.get('property')}" if oid is not None else "?"
        return {"X-RLT-Trace": str(label)[:200]}
    except Exception:
        return {"X-RLT-Trace": "(geri-cagirma-disi)"}


def _client(cookies: Dict[str, str], headers: Dict[str, str]) -> httpx.AsyncClient:
    return httpx.AsyncClient(
        transport=_asgi_transport(),
        base_url="http://dash-internal/api",
        cookies=cookies,
        headers=headers,
    )


# ── Tipli sonuc (Faz 12 C1) ────────────────────────────────────────────────

@dataclass(frozen=True)
class Result:
    """Bir ic API cagrisinin sonucu: `ok` ise `data`, degilse kullaniciya gosterilecek `reason`.

    Hata ile bos sonuc karismasin diye dogruluk degeri YOK (`r or {}`, `if not r` TypeError verir) ve basarisiz
    sonucta `data` okunamaz: cagiran once `ok`'a bakmak zorunda (U25).
    """

    status: int                         # HTTP kodu; 0 = sure doldu, yanit gelmedi
    body: Any = None
    timeout: Optional[float] = None     # yalniz status 0'da: beklenen sure (sn)

    @property
    def ok(self) -> bool:
        return 200 <= self.status < 300

    def __bool__(self) -> bool:
        raise TypeError("Result'in dogruluk degeri yok: `.ok` sorun (hata ile bos sonuc karisir)")

    @property
    def data(self) -> Any:
        if not self.ok:
            raise RuntimeError(f"basarisiz sonucun verisi okunamaz (HTTP {self.status}); once `.ok` sorun")
        return self.body

    @property
    def reason(self) -> str:
        """Kullaniciya gosterilecek neden: sunucunun gerekcesi, yoksa turun cumlesi."""
        if self.status == 0:
            return f"Sunucu {self.timeout:g} saniye içinde yanıt vermedi; işlem arka planda sürüyor olabilir."
        if self.status == 401:
            return "Oturum doğrulanamadı. Sayfayı yenileyip tekrar deneyin."
        detail = self.body.get("detail") if isinstance(self.body, dict) else None
        if isinstance(detail, list):    # istek dogrulama hatasi (422)
            detail = "; ".join(str(d.get("msg", d)).removeprefix("Value error, ") if isinstance(d, dict) else str(d)
                               for d in detail)
        if detail:
            return str(detail)
        return {403: "Bu işlem için yetkiniz yok.", 404: "Kayıt bulunamadı."}.get(
            self.status, f"Sunucu hatası ({self.status}). Ayrıntı sunucu kaydında.")


def _fetch(method: str, path: str, *, json: Optional[Dict] = None, params: Optional[Dict] = None,
           timeout: Optional[float] = TIMEOUT, unwrap: Optional[str] = None) -> Result:
    """Tek cagri yolu. Hicbir hata yutulmaz, hicbiri disari firlatilmaz: hepsi `Result`.

    Zaman asimi (U33): ASGI tasiyicisi httpx'in sure sinirini uygulamaz ve senkron bir uc iptal edilemez; bu yuzden
    cagri ayri is parcaciginda kosar, sure dolunca birakilir (is sunucuda surebilir). `timeout=None`: sinirsiz, yerinde.
    `unwrap`: basarili govdedeki tek alan (`{"users": [...]}` -> liste).
    """
    headers, cookies = _forward_auth()
    headers = {**headers, **_trace_headers()}

    async def _do() -> Result:
        async with _client(cookies, headers) as client:
            r = await client.request(method, path, json=json, params=params)
            try:
                body = r.json()
            except ValueError:
                body = None if r.is_success else {"detail": r.text[:300]}
            return Result(r.status_code, body)

    box: Dict[str, Result] = {}
    ctx = contextvars.copy_context()    # calisma alani baglami is parcacigina tasinir

    def work() -> None:
        try:
            box["r"] = ctx.run(_run, _do())
        except Exception:               # ucta yakalanmamis istisna: gercek sunucuda 500 olurdu
            _api_log.exception("%s %s%s failed", method, API_BASE, path)
            box["r"] = Result(500)

    if timeout is None:
        work()
    else:
        t = threading.Thread(target=work, daemon=True, name=f"api {method} {path}")
        t.start()
        t.join(timeout)
    res = box["r"] if "r" in box else Result(0, timeout=timeout)
    if not res.ok:
        # 422 govdesi gercek nedeni tasir; kayda yazilmazsa hata ayiklama tahmine kalir
        _api_log.warning("%s %s%s failed: %s | response=%s", method, API_BASE, path,
                         res.status or f"sure doldu ({timeout} sn)", str(res.body)[:500])
    elif unwrap is not None:
        res = Result(res.status, (res.body or {}).get(unwrap) or [])
    return res


# ── Kullanici yonetimi (admin) ─────────────────────────────────────────────

def list_users() -> Result:
    return _fetch("GET", "/admin/users", unwrap="users")


def create_user(payload: Dict) -> Result:
    return _fetch("POST", "/admin/users", json=payload)


def update_user(user_id: str, payload: Dict) -> Result:
    return _fetch("PATCH", f"/admin/users/{user_id}", json=payload)


def reset_user_password(user_id: str, password: Optional[str] = None) -> Result:
    return _fetch("POST", f"/admin/users/{user_id}/password", json={"password": password})


def delete_user(user_id: str) -> Result:
    return _fetch("DELETE", f"/admin/users/{user_id}")


def get_audit_log(limit: int = 100) -> Result:
    return _fetch("GET", "/admin/audit", params={"limit": limit}, unwrap="entries")


# ── Kendi hesabi (her rol) ───────────────────────────────────
# Yetki kontrolu uc noktada: hedef her zaman oturumdaki kullanici, govdeden
# kullanici kimligi gecilmez (bkz. app/api/routes/account.py).

def get_account() -> Result:
    """Profil alanlari + calisma alani kullanimi (tek cagri)."""
    return _fetch("GET", "/account/me")


def update_profile(full_name: str) -> Result:
    return _fetch("PATCH", "/account/profile", json={"full_name": full_name})


def get_own_sessions() -> Result:
    return _fetch("GET", "/account/sessions")


def get_own_activity(limit: int = 20) -> Result:
    return _fetch("GET", "/account/activity", params={"limit": limit}, unwrap="entries")


def get_notifications() -> Result:
    """Ust cubuk zili. Ucuz uc: yalnizca bellekteki calisma durumlarini okur."""
    return _fetch("GET", "/account/notifications", unwrap="items")


def revoke_other_sessions() -> Result:
    return _fetch("POST", "/account/sessions/revoke-others")


# ── Piyasa verisi (arastirmaci) ────────────────────────────────────────────


def get_data_catalog() -> Result:
    """Faz 11 §3.17: gruplu veri haritasi + ham kaynak durumu ('status')."""
    return _fetch("GET", "/trading/data/catalog", timeout=60)


def get_data_list() -> Result:
    return _fetch("GET", "/trading/data/list", timeout=60, unwrap="datasets")


def update_data(payload: Dict) -> Result:
    return _fetch("POST", "/trading/data/update", json=payload, timeout=900)   # 30 hisse + göstergeler + makro


def get_earliest_date(source: str = "borsapy") -> Result:
    """Belirtilen kaynak için en eski mevcut veri tarihini döndür.
    Uzun sürebilir (period='max' sorgusu), timeout=90s."""
    return _fetch("GET", "/trading/data/earliest", params={"source": source}, timeout=90)


# ── Faz 11: MARL ileri veri simulasyonu ──────────────────────────────────────

def get_marl_catalog() -> Result:
    """Strateji vitrini (her oturum): nesiller, sabit sirali stratejiler, guncellik. Tohum/kol/uye anahtari yok."""
    return _fetch("GET", "/marl/catalog")


def get_marl_forward_status() -> Result:
    """Gunluk isin ayrintili durumu; yalniz arastirmaci (standart rolde 403)."""
    return _fetch("GET", "/marl/forward/status")


def run_marl_forward() -> Result:
    return _fetch("POST", "/marl/forward/run")


def get_jobs() -> Result:
    """Is merkezi (Faz 12 E): gunluk ileri test isi ve veri guncellemeleri, durum + gecmis. Yalniz arastirmaci."""
    return _fetch("GET", "/jobs")


def get_marl_forward_view(window: str, keys: List[str]) -> Result:
    # 2026 penceresinin ilk hesabi ~10 sn (sonra onbellek)
    return _fetch("GET", "/marl/forward/view", params={"window": window, "keys": ",".join(keys)}, timeout=120)


def get_marl_product(sid: str, capital: float, window: str) -> Result:
    return _fetch("GET", "/marl/forward/product", params={"sid": sid, "capital": capital, "window": window}, timeout=120)


def get_marl_m9_view(keys: List[str]) -> Result:
    """Ikinci simulasyon (M9) gorunumu (Faz 12 D2)."""
    return _fetch("GET", "/marl/forward/m9/view", params={"keys": ",".join(keys)}, timeout=120)


def get_marl_m9_product(sid: str, capital: float) -> Result:
    return _fetch("GET", "/marl/forward/m9/product", params={"sid": sid, "capital": capital}, timeout=120)


# ── Faz 12 D1: sanal portfoyler (her rol, yalniz oturum sahibininkiler) ──────

def get_virtual_portfolios(before: Optional[str] = None) -> Result:
    """Aciklar, kapananlarin 20'serlik sayfasi, sinirlar, nesil basina ilk olasi gun, guncellik."""
    return _fetch("GET", "/portfolios", params={"before": before} if before else None, timeout=60)


def get_virtual_portfolio(pid: str, day: Optional[str] = None) -> Result:
    return _fetch("GET", f"/portfolios/{pid}", params={"day": day} if day else None, timeout=60)


def create_virtual_portfolio(strategy: str, capital: float) -> Result:
    return _fetch("POST", "/portfolios", json={"strategy": strategy, "capital": capital})


def close_virtual_portfolio(pid: str) -> Result:
    return _fetch("POST", f"/portfolios/{pid}/close")


def cancel_virtual_portfolio(pid: str) -> Result:
    return _fetch("DELETE", f"/portfolios/{pid}")
