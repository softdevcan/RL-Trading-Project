"""FastAPI bagimliliklari: aktif kullanici cozumleme ve rol kontrolu.

Yetki matrisi
-------------
user   : standart kullanici. Kendi hesabi (`/api/account/*`), strateji vitrini (`/api/marl/catalog`), kendi sanal
         portfoyleri (`/api/portfolios/*`) ve vitrin sayfasi gelene kadar M8 ileri test gorunumu. Baska hicbir `/api` ucu acik degil.
admin  : arastirmaci. Veri, egitim, HPO, tahmin, ileri testler, kullanici yonetimi, denetim kaydi.

Arastirma yonlendiricileri (trading, hyperopt, prediction, config, items) `app/main.py`'de kayit aninda `RESEARCHER_ONLY`
alir: yeni uc eklenince kapali baslar. Kullaniciya acik uclarin listesi `tests/test_roles.py`'de birebir sabit.

Token iki yerden okunur:
  1. Oturum cerezi (tarayici / Dash)  2. Authorization: Bearer (script, CI)
"""

from __future__ import annotations

from typing import Annotated, Callable

from fastapi import Depends, HTTPException, Request, status
from starlette.requests import HTTPConnection
from sqlalchemy.orm import Session

from app.auth import security
from app.auth.db import get_db
from app.auth.models import Role, User
from app.auth.service import get_user
from app.core.config import get_settings


def extract_token(request: HTTPConnection) -> str | None:
    """Access token: once Authorization header, sonra oturum cerezi. HTTP istegi ve websocket icin ayni."""
    header = request.headers.get("Authorization", "")
    if header.lower().startswith("bearer "):
        return header[7:].strip() or None
    return request.cookies.get(get_settings().SESSION_COOKIE_NAME)


def _unauthorized(detail: str = "Kimlik dogrulama gerekli") -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail=detail,
        headers={"WWW-Authenticate": "Bearer"},
    )


def get_optional_user(
    request: Request, db: Annotated[Session, Depends(get_db)]
) -> User | None:
    """Kullaniciyi cozer ama yoksa hata vermez (acik uc noktalar icin)."""
    if not get_settings().AUTH_ENABLED:
        return None
    token = extract_token(request)
    if not token:
        return None
    try:
        payload = security.decode_token(token, expected_type=security.ACCESS_TOKEN_TYPE)
    except security.TokenError:
        return None
    user = get_user(db, payload.get("sub", ""))
    if user is None or not user.is_active:
        return None
    return user


def get_current_user(
    request: HTTPConnection, db: Annotated[Session, Depends(get_db)]
) -> User:
    """Zorunlu kimlik. AUTH_ENABLED=False iken sanal admin dondurur ki
    mevcut kod/testler auth kapaliyken calismaya devam etsin.

    `HTTPConnection`: ayni bagimlilik HTTP ve websocket uclarinda calisir."""
    settings = get_settings()
    if not settings.AUTH_ENABLED:
        return User(id="local", email="local@localhost", full_name="Local",
                    password_hash="", role=Role.ADMIN, is_active=True,
                    must_change_password=False)

    token = extract_token(request)
    if not token:
        raise _unauthorized()
    try:
        payload = security.decode_token(token, expected_type=security.ACCESS_TOKEN_TYPE)
    except security.TokenError as exc:
        raise _unauthorized("Oturum suresi doldu" if str(exc) == "token_expired"
                            else "Gecersiz oturum") from exc

    user = get_user(db, payload.get("sub", ""))
    if user is None:
        raise _unauthorized("Kullanici bulunamadi")
    if not user.is_active:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Hesap devre disi")
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


def require_role(*roles: str) -> Callable[..., User]:
    """Belirtilen rollerden birini zorunlu kilar. admin her zaman gecer."""
    allowed = set(roles) | {Role.ADMIN}

    def _dep(user: CurrentUser) -> User:
        if user.role not in allowed:
            raise HTTPException(
                status.HTTP_403_FORBIDDEN,
                "Bu işlem için yetkiniz yok (gerekli rol: "
                + ", ".join(Role.LABELS[r] for r in sorted(roles)) + ")",
            )
        return user

    return _dep


# Arastirmaci (saklanan deger `admin`)
_researcher = require_role(Role.ADMIN)
RequireAdmin = Annotated[User, Depends(_researcher)]
# Yonlendirici duzeyinde ayni denetim: include_router(..., dependencies=[RESEARCHER_ONLY])
RESEARCHER_ONLY = Depends(_researcher)


def require_password_ok(user: CurrentUser) -> User:
    """Ilk giriste parola degistirmeden veri ucu kullanilmasin."""
    if user.must_change_password:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Once parolanizi degistirin")
    return user
