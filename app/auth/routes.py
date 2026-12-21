"""Kimlik dogrulama uc noktalari ve HTML giris sayfalari.

Sayfalar (tarayici):   GET /login, GET /change-password, GET /logout
API (JSON):            POST /auth/login|logout|refresh|change-password, GET /auth/me

Login formu ayni POST /auth/login ucunu kullanir; icerik tipine gore
(form-encoded -> 303 redirect, JSON -> JSON govde) cevap verilir.
"""

from __future__ import annotations

import asyncio
import logging
import os
import time
from collections import defaultdict, deque
from concurrent.futures import ThreadPoolExecutor
from typing import Annotated
from urllib.parse import urlparse

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.auth import security, service
from app.auth.client_ip import client_ip, subscriber
from app.auth.cookies import clear_auth_cookies, set_auth_cookies, set_theme_cookies
from app.auth.db import get_db, session_scope
from app.auth.models import Theme, User
from app.auth.deps import CurrentUser, get_optional_user
from app.auth.service import AuthError
from app.core.config import get_settings

log = logging.getLogger(__name__)

router = APIRouter(tags=["auth"])
templates = Jinja2Templates(directory=os.path.join(os.path.dirname(__file__), "templates"))

# ── IP bazli giris hiz siniri (hesap kilidine ek katman) ──────────────────
_LOGIN_WINDOW_SEC = 300
_LOGIN_MAX_PER_IP = 15
_login_hits: dict[str, deque[float]] = defaultdict(deque)


# bcrypt ~0,2 sn surer; olay dongusunde kosarsa o sure sunucu kimseye yanit veremez. TEK is parcacigi: denemeler
# sirayla denetlenir, es zamanli istekler hesap kilidinin sayacini atlayamaz.
_password_worker = ThreadPoolExecutor(max_workers=1, thread_name_prefix="parola")


async def _with_password(fn, *args):
    """`fn` kendi DB oturumunu acar: istek iptal olsa da is parcacigi baskasinin kapattigi oturumla kalmaz."""
    return await asyncio.get_running_loop().run_in_executor(_password_worker, fn, *args)


def _rate_limited(ip: str) -> bool:
    now = time.time()
    hits = _login_hits[subscriber(ip)]
    while hits and now - hits[0] > _LOGIN_WINDOW_SEC:
        hits.popleft()
    if len(hits) >= _LOGIN_MAX_PER_IP:
        return True
    hits.append(now)
    return False


def safe_next(target: str | None) -> str:
    """Acik yonlendirme (open redirect) korumasi: yalnizca site-ici yollar."""
    if not target:
        return "/dash/"
    parsed = urlparse(target)
    if parsed.scheme or parsed.netloc or not target.startswith("/") or target.startswith("//"):
        return "/dash/"
    return target


# ── Semalar ───────────────────────────────────────────────────────────────

class LoginRequest(BaseModel):
    email: str
    password: str


class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password: str = Field(min_length=1)


class PreferencesRequest(BaseModel):
    """Gorunum tercihi. Uc gecerli deger disina cikilamaz."""

    theme: str = Field(pattern="^(light|dark|system)$")


# ── HTML sayfalari ────────────────────────────────────────────────────────

@router.get("/login", response_class=HTMLResponse, include_in_schema=False)
async def login_page(
    request: Request,
    db: Annotated[Session, Depends(get_db)],
    next: str = "/dash/",
    error: str = "",
):
    user = get_optional_user(request, db)
    if user is not None:
        dest = "/change-password" if user.must_change_password else safe_next(next)
        return RedirectResponse(dest, status_code=status.HTTP_303_SEE_OTHER)

    setup_needed = service.user_count(db) == 0
    return templates.TemplateResponse(
        request,
        "login.html",
        {"next": safe_next(next), "error": error, "setup_needed": setup_needed},
    )


@router.get("/change-password", response_class=HTMLResponse, include_in_schema=False)
async def change_password_page(request: Request, user: CurrentUser, error: str = ""):
    return templates.TemplateResponse(
        request,
        "change_password.html",
        {"error": error, "forced": user.must_change_password, "email": user.email},
    )


@router.get("/logout", include_in_schema=False)
async def logout_page(request: Request, db: Annotated[Session, Depends(get_db)]):
    """Tarayici icin GET cikis: cerezleri sil, /login'e don."""
    response = RedirectResponse("/login", status_code=status.HTTP_303_SEE_OTHER)
    token = request.cookies.get(get_settings().REFRESH_COOKIE_NAME)
    if token:
        service.revoke_session(db, token)
        db.commit()
    clear_auth_cookies(response)
    return response


# ── JSON / form uc noktalari ──────────────────────────────────────────────

def _login(email: str, password: str, ip: str, user_agent: str) -> tuple[User, str, str]:
    with session_scope() as db:
        try:
            user = service.authenticate(db, email, password, ip=ip)
        except AuthError:
            db.commit()  # audit kaydi ve deneme sayaci korunsun
            raise
        return user, *service.create_session(db, user, ip=ip, user_agent=user_agent)


@router.post("/auth/login")
async def login(request: Request, db: Annotated[Session, Depends(get_db)]):
    ip = client_ip(request)
    content_type = request.headers.get("content-type", "")
    is_form = "application/x-www-form-urlencoded" in content_type or "multipart/form-data" in content_type

    if is_form:
        form = await request.form()
        email = str(form.get("email", ""))
        password = str(form.get("password", ""))
        next_url = safe_next(str(form.get("next", "/dash/")))
    else:
        body = LoginRequest(**(await request.json()))
        email, password = body.email, body.password
        next_url = "/dash/"

    def fail(message: str, code: int):
        if is_form:
            from urllib.parse import quote
            return RedirectResponse(
                f"/login?next={quote(next_url)}&error={quote(message)}",
                status_code=status.HTTP_303_SEE_OTHER,
            )
        return JSONResponse({"detail": message}, status_code=code)

    if _rate_limited(ip):
        service.audit(db, "login", email=email, success=False, ip=ip, detail={"reason": "rate_limited"})
        db.commit()
        return fail("Çok fazla deneme. Birkaç dakika sonra tekrar deneyin.", 429)

    try:
        user, access, refresh = await _with_password(_login, email, password, ip, request.headers.get("user-agent", ""))
    except AuthError as exc:
        return fail(exc.message, exc.status_code)

    destination = "/change-password" if user.must_change_password else next_url
    if is_form:
        response: Response = RedirectResponse(destination, status_code=status.HTTP_303_SEE_OTHER)
    else:
        response = JSONResponse({
            "user": user.to_dict(),
            "access_token": access,
            "token_type": "bearer",
            "next": destination,
        })
    csrf = set_auth_cookies(response, access, refresh)
    # Tercih hesapta durur; cerez yalnizca okuma onbellegidir. Cerezi silinmis
    # (ya da baska makinedeki) tarayici temayi burada geri alir.
    set_theme_cookies(response, user.theme or Theme.DEFAULT)
    if not is_form:
        response.headers["X-CSRF-Token"] = csrf
    return response


@router.post("/auth/logout")
async def logout(request: Request, db: Annotated[Session, Depends(get_db)]):
    token = request.cookies.get(get_settings().REFRESH_COOKIE_NAME)
    if token:
        service.revoke_session(db, token)
        db.commit()
    response = JSONResponse({"status": "ok"})
    clear_auth_cookies(response)
    return response


@router.post("/auth/refresh")
async def refresh_tokens(request: Request, db: Annotated[Session, Depends(get_db)]):
    token = request.cookies.get(get_settings().REFRESH_COOKIE_NAME)
    if not token:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Refresh token yok")
    try:
        access, new_refresh, user = service.rotate_session(
            db, token, ip=client_ip(request), user_agent=request.headers.get("user-agent", "")
        )
    except (AuthError, security.TokenError) as exc:
        db.commit()
        message = getattr(exc, "message", "Oturum geçersiz")
        response = JSONResponse({"detail": message}, status_code=401)
        clear_auth_cookies(response)
        return response
    db.commit()
    response = JSONResponse({"user": user.to_dict(), "access_token": access, "token_type": "bearer"})
    response.headers["X-CSRF-Token"] = set_auth_cookies(response, access, new_refresh)
    return response


@router.get("/auth/me")
async def me(user: CurrentUser) -> dict:
    from app.auth.workspace import workspace_root
    data = user.to_dict()
    data["workspace"] = workspace_root(user.id)
    return data


@router.patch("/auth/preferences")
async def update_preferences(
    request: Request,
    body: PreferencesRequest,
    user: CurrentUser,
    db: Annotated[Session, Depends(get_db)],
) -> Response:
    """Kullanicinin kendi gorunum tercihini gunceller (Faz 8, B.1).

    Her rol kendi tercihini degistirebilir; tema okuma
    yetkisiyle ilgisi olmayan kisisel bir ayardir. Kimse baskasinin
    tercihine yazamaz: hedef her zaman oturumdaki kullanicidir.

    `resolved` istege bagli: tercih "system" iken tarayicinin o an cozdugu
    deger. Sunucu Plotly figurunu bununla dogru palette uretir.
    """
    # AuthGateMiddleware CSRF'i yalnizca /api/* yazmalarinda dogruluyor; bu uc
    # /auth/* altinda ve durum degistiriyor, o yuzden kontrol burada yapilir.
    # (SameSite=Lax zaten capraz siteden PATCH'i keser — bu ikinci katman.)
    if not security.csrf_matches(
        request.cookies.get(get_settings().CSRF_COOKIE_NAME),
        request.headers.get("X-CSRF-Token"),
    ):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "CSRF doğrulaması başarısız")

    db_user = service.get_user(db, user.id)
    if db_user is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Kullanıcı bulunamadı")

    db_user.theme = body.theme
    db.commit()

    resolved = request.headers.get("X-Theme-Resolved", "")
    response = JSONResponse({"status": "ok", "theme": body.theme})
    set_theme_cookies(response, body.theme, resolved if resolved in ("light", "dark") else None)
    return response


def _change_password(user_id: str, current: str, new: str, ip: str, user_agent: str) -> tuple[str, str]:
    with session_scope() as db:
        user = service.get_user(db, user_id)
        if user is None or not security.verify_password(current, user.password_hash):
            service.audit(db, "password.change", user=user, success=False, ip=ip)
            db.commit()
            raise AuthError("bad_password", "Mevcut parola hatalı", 403)
        if new == current:
            raise AuthError("same_password", "Yeni parola eskisiyle aynı olamaz", 400)
        service.set_password(db, user, new)
        # Parola degisti: tum oturumlar kapanir, bu tarayiciya yenisi acilir.
        service.revoke_all_sessions(db, user.id)
        service.audit(db, "password.change", user=user, success=True, ip=ip)
        return service.create_session(db, user, ip=ip, user_agent=user_agent)


@router.post("/auth/change-password")
async def change_password(request: Request, user: CurrentUser):
    content_type = request.headers.get("content-type", "")
    is_form = "application/x-www-form-urlencoded" in content_type or "multipart/form-data" in content_type

    if is_form:
        form = await request.form()
        current_password = str(form.get("current_password", ""))
        new_password = str(form.get("new_password", ""))
        confirm = str(form.get("confirm_password", ""))
    else:
        body = ChangePasswordRequest(**(await request.json()))
        current_password, new_password = body.current_password, body.new_password
        confirm = new_password

    def fail(message: str, code: int = 400):
        if is_form:
            from urllib.parse import quote
            return RedirectResponse(f"/change-password?error={quote(message)}",
                                    status_code=status.HTTP_303_SEE_OTHER)
        return JSONResponse({"detail": message}, status_code=code)

    if new_password != confirm:
        return fail("Yeni parolalar eşleşmiyor")
    try:
        access, refresh = await _with_password(_change_password, user.id, current_password, new_password,
                                               client_ip(request), request.headers.get("user-agent", ""))
    except AuthError as exc:
        return fail(exc.message, exc.status_code)

    if is_form:
        response: Response = RedirectResponse("/dash/", status_code=status.HTTP_303_SEE_OTHER)
    else:
        response = JSONResponse({"status": "ok", "access_token": access})
    set_auth_cookies(response, access, refresh)
    return response
