"""Faz 12 D1: kullanicinin sanal portfoyleri (tasarim `docs/development/phase-12-d1-design.md` §5).

Her rol, yalniz KENDI portfoyleri: hedef daima oturumdaki kullanicidir, govdeden ya da sorgudan kullanici kimligi alinmaz.
Baskasinin portfoyu 404 (var oldugu soylenmez). Istemciden `sid` alinmaz, yanitta `sid` yoktur; strateji katalog kimligiyle
(`m9/ogrenen`) secilir. Ortak arastirma defterine hicbir sey yazilmaz.
"""
from __future__ import annotations

import logging
from functools import wraps

from fastapi import APIRouter, HTTPException, Query, status
from pydantic import BaseModel

from app.auth.deps import CurrentUser
from app.services import virtual_portfolios as VP

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/portfolios", tags=["portfolios"])


class NewPortfolio(BaseModel):
    """Fazla alanlar (ör. `sid`, baslangic gunu) yok sayilir."""
    strategy: str
    capital: float = VP.DEFAULT_CAPITAL


def _http(fn):
    @wraps(fn)
    def inner(*a, **k):
        try:
            return fn(*a, **k)
        except VP.PortfolioError as exc:
            raise HTTPException(exc.code, str(exc)) from exc
    return inner


def _audit(action: str, user, rec: dict) -> None:
    try:
        from app.auth import service
        from app.auth.db import session_scope
        with session_scope() as db:
            service.audit(db, action, user=user, target=rec['id'],
                          detail={k: rec[k] for k in ('strategy', 'capital', 'start_date', 'close_date')})
    except Exception as exc:  # pragma: no cover - denetim kaydi kritik yol degil
        logger.warning("Sanal portfoy islemi denetim kaydina yazilamadi: %s", exc)


@router.get("")
@_http
def list_portfolios(user: CurrentUser, before: str | None = Query(None, max_length=32)):
    """Aciklar ve kapananlarin 20'serlik sayfasi, sinirlar, nesil basina ilk olasi gun, guncellik."""
    return VP.listing(user.id, before)


@router.post("", status_code=status.HTTP_201_CREATED)
@_http
def create_portfolio(user: CurrentUser, body: NewPortfolio):
    rec = VP.create(user.id, body.strategy, body.capital)
    _audit("portfolio.create", user, rec)
    return VP._head(rec)


@router.get("/{pid}")
@_http
def get_portfolio(user: CurrentUser, pid: str, day: str | None = Query(None, max_length=10)):
    return VP.detail(user.id, pid, day)


@router.post("/{pid}/close")
@_http
def close_portfolio(user: CurrentUser, pid: str):
    rec = VP.close(user.id, pid)
    _audit("portfolio.close", user, rec)
    return VP._head(rec)


@router.delete("/{pid}")
@_http
def cancel_portfolio(user: CurrentUser, pid: str):
    """Yalniz ilk gunu gelmemis portfoy; kayit silinir."""
    rec = VP.cancel(user.id, pid)
    _audit("portfolio.cancel", user, rec)
    return {"status": "cancelled", "id": pid}
