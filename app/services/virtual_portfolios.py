"""Faz 12 D1: sanal portfoy kayitlari (tasarim `docs/development/phase-12-d1-design.md` §2, §4).

Saklanan tek sey kayittir: `workspaces/<kullanici>/portfolios/<id>.json` (strateji, defter kimligi, sermaye, ilk gun, kapanis
gunu, sahip). Deger saklanmaz; `marl/portfolio_book.py` ortak panelden hesaplar. Kurallar:
  - ilk gun = olusturma gununden SONRAKI takvim gunu (Istanbul), neslin ileri baslangicindan once degil;
  - kapatma, kapatildigi gunun kapanisiyla (kotu gun atlanamaz); silme yok;
  - yalniz ilk gunu gelmemis portfoyden vazgecilebilir (kayit silinir);
  - en cok 5 acik portfoy.
Kayit yalniz oturum sahibinin kendi dizininde aranir; ortak dizin hic okunmaz ve yazilmaz.
"""
from __future__ import annotations

import json
import logging
import math
import os
import re
import threading
import time
import uuid
from datetime import date, datetime, timedelta

from app.auth import workspace as ws

logger = logging.getLogger(__name__)

SCHEMA = 1
MIN_CAPITAL, MAX_CAPITAL, DEFAULT_CAPITAL = 25_000.0, 10_000_000.0, 100_000.0
MAX_OPEN = 5
PAGE = 20
_ID = re.compile(r'^[0-9a-f]{32}$')
_FIELDS = {'schema', 'id', 'strategy', 'sid', 'capital', 'start_date', 'created_at', 'close_date', 'owner'}


class PortfolioError(Exception):
    """Kullaniciya gosterilecek ret; `code` HTTP durumu."""

    def __init__(self, code: int, message: str):
        super().__init__(message)
        self.code = code


NOT_FOUND = 'Portföy bulunamadı'


# --- kilit ve zaman ----------------------------------------------------------------------------------------------------
_locks: dict[str, threading.Lock] = {}
_locks_guard = threading.Lock()


def _user_lock(user_id: str) -> threading.Lock:
    with _locks_guard:
        return _locks.setdefault(user_id, threading.Lock())


def now() -> datetime:
    """Istanbul saati; sunucunun kendi saat dilimi farkli olsa da gun siniri budur."""
    from marl.forward_catalog import TRT
    return datetime.now(TRT)


def first_weekday(day: str) -> str:
    """Sayfadaki 'en erken' gunu: hafta sonu atlanir, resmi tatil bilinmez."""
    d = date.fromisoformat(day)
    while d.weekday() >= 5:
        d += timedelta(days=1)
    return d.isoformat()


def start_date_for(gen: str, at: datetime) -> str:
    from marl import generations as G
    return max((at.date() + timedelta(days=1)).isoformat(), G.BY_NAME[gen].forward_start)


# --- dosya -------------------------------------------------------------------------------------------------------------
def _dir(user_id: str, create: bool = False) -> str:
    try:
        return ws.resolve('portfolios', user_id, create=create)
    except ws.NoWorkspace:
        raise PortfolioError(409, 'Kullanıcı çalışma alanı kapalı; sanal portföy saklanamaz') from None


def _write(path: str, rec: dict) -> None:
    tmp = f'{path}.{uuid.uuid4().hex}.tmp'
    try:
        with open(tmp, 'w', encoding='utf-8', newline='\n') as fh:
            json.dump(rec, fh, ensure_ascii=False, indent=1)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)


def _load(path: str, pid: str) -> dict:
    """Kaydi okur ve bicimini denetler; bozuksa ValueError."""
    from marl import generations as G
    with open(path, encoding='utf-8') as fh:
        rec = json.load(fh)
    if not isinstance(rec, dict) or set(rec) != _FIELDS or rec['schema'] != SCHEMA or rec['id'] != pid:
        raise ValueError('alanlar beklenenden farkli')
    if str(rec['strategy']).partition('/')[0] not in G.BY_NAME or not isinstance(rec['sid'], str):
        raise ValueError('strateji taninmiyor')
    date.fromisoformat(rec['start_date'])
    datetime.fromisoformat(rec['created_at'])
    if rec['close_date'] is not None:
        date.fromisoformat(rec['close_date'])
    if not (isinstance(rec['capital'], (int, float)) and math.isfinite(rec['capital']) and rec['capital'] > 0):
        raise ValueError('sermaye gecersiz')
    return rec


def _records(user_id: str) -> tuple[list, list]:
    """(okunan kayitlar, okunamayan kimlikler). Sahibi uymayan kayit okunamayan sayilir; icerigi disari cikmaz."""
    d = _dir(user_id)
    good, bad = [], []
    for name in sorted(os.listdir(d)) if os.path.isdir(d) else []:
        pid, ext = os.path.splitext(name)
        if ext != '.json' or not _ID.match(pid):
            continue
        try:
            rec = _load(os.path.join(d, name), pid)
            if rec['owner'] != user_id:
                raise ValueError('sahip uymuyor')
            good.append(rec)
        except (ValueError, KeyError, TypeError, OSError) as exc:
            logger.warning('sanal portfoy kaydi okunamadi: %s (%s)', pid, exc)
            bad.append(pid)
    return good, bad


def find(user_id: str, pid: str) -> dict:
    """Oturum sahibinin kaydi. Baskasininki, olmayan ve sahibi uymayan ayni yanit: 404."""
    if not _ID.match(pid or ''):
        raise PortfolioError(404, NOT_FOUND)
    path = os.path.join(_dir(user_id), f'{pid}.json')
    if not os.path.isfile(path):
        raise PortfolioError(404, NOT_FOUND)
    try:
        rec = _load(path, pid)
    except (ValueError, KeyError, TypeError, OSError) as exc:
        logger.warning('sanal portfoy kaydi okunamadi: %s (%s)', pid, exc)
        raise PortfolioError(409, 'Portföy kaydı okunamadı') from exc
    if rec['owner'] != user_id:
        logger.warning('sanal portfoy kaydinin sahibi dizin sahibiyle uymuyor: %s', pid)
        raise PortfolioError(404, NOT_FOUND)
    return rec


# --- islemler ----------------------------------------------------------------------------------------------------------
def create(user_id: str, strategy: str, capital: float) -> dict:
    from marl import forward_catalog as C
    from marl import portfolio_book as PB
    try:
        gen, sid = C.resolve(strategy)
    except ValueError:
        raise PortfolioError(422, 'Böyle bir strateji yok') from None
    if not (math.isfinite(capital) and MIN_CAPITAL <= capital <= MAX_CAPITAL):
        raise PortfolioError(422, 'Sermaye 25.000 ile 10.000.000 TL arasında olmalı')
    if not PB.available(gen):
        raise PortfolioError(409, 'Bu strateji bu sunucuda kurulu değil')
    with _user_lock(user_id):
        d = _dir(user_id, create=True)
        if sum(r['close_date'] is None for r in _records(user_id)[0]) >= MAX_OPEN:
            raise PortfolioError(409, f'En çok {MAX_OPEN} açık portföyünüz olabilir. Yeni bir tane için birini kapatın.')
        at = now()
        rec = {'schema': SCHEMA, 'id': uuid.uuid4().hex, 'strategy': strategy, 'sid': sid, 'capital': round(float(capital), 2),
               'start_date': start_date_for(gen, at), 'created_at': at.isoformat(timespec='seconds'), 'close_date': None,
               'owner': user_id}
        _write(os.path.join(d, f"{rec['id']}.json"), rec)
    return rec


def close(user_id: str, pid: str) -> dict:
    """Bugunun kapanisiyla kapatir. Ilk gunu gelmemis portfoy kapatilmaz, ondan vazgecilir (`cancel`)."""
    with _user_lock(user_id):
        rec, today = find(user_id, pid), now().date().isoformat()
        if rec['close_date'] is not None:
            raise PortfolioError(409, 'Portföy zaten kapatılmış')
        if today < rec['start_date']:
            raise PortfolioError(409, 'Portföy henüz başlamadı; kapatmak yerine vazgeçebilirsiniz')
        rec = {**rec, 'close_date': today}
        _write(os.path.join(_dir(user_id), f'{pid}.json'), rec)
    return rec


def cancel(user_id: str, pid: str) -> dict:
    """Ilk gunu gelmemis portfoyun kaydini siler: hic seans gormedigi icin gizlenen bir sonuc yoktur."""
    with _user_lock(user_id):
        rec = find(user_id, pid)
        if rec['close_date'] is not None or now().date().isoformat() >= rec['start_date']:
            raise PortfolioError(409, 'Portföy başladı; artık yalnız kapatılabilir')
        os.remove(os.path.join(_dir(user_id), f'{pid}.json'))
    return rec


# --- gorunum -----------------------------------------------------------------------------------------------------------
def _head(rec: dict) -> dict:
    """Kaydin disari cikan kismi: `sid` ve `owner` YOK."""
    from marl import forward_catalog as C
    gen = rec['strategy'].partition('/')[0]
    return {'id': rec['id'], 'strategy': rec['strategy'], 'label': C.label(rec['strategy']), 'generation': gen,
            'generation_label': C.TITLES[gen], 'capital': rec['capital'], 'created_at': rec['created_at'],
            'start_date': rec['start_date'], 'earliest_session': first_weekday(rec['start_date']),
            'close_date': rec['close_date'], 'can_cancel': rec['close_date'] is None and now().date().isoformat() < rec['start_date']}


def _book(rec: dict, with_book: bool = False) -> dict:
    from marl import portfolio_book as PB
    return PB.get(rec['strategy'].partition('/')[0], rec['sid'], rec['capital'], rec['start_date'], rec['close_date'], with_book)


def _summary(rec: dict) -> dict:
    """Liste satiri. Tek portfoyun hesabi yapilamazsa satir durumuyla kalir, otekiler etkilenmez."""
    from marl import portfolio_book as PB
    out = _head(rec)
    try:
        b = _book(rec)
    except PB.Unavailable as exc:
        return {**out, 'status': 'hesaplanamadi', 'reason': str(exc)}
    except Exception:
        logger.exception('sanal portfoy hesaplanamadi: %s', rec['id'])
        return {**out, 'status': 'hesaplanamadi', 'reason': 'Hesap sırasında bir hata oluştu'}
    return {**out, **{k: v for k, v in b.items() if k not in ('dates', 'series', 'book')}, 'dates': b['dates'],
            'values': b['series']['value']}


def listing(user_id: str, before: str | None = None) -> dict:
    """Aciklar + kapananlarin 20'serlik sayfasi (en yeni once). `before`: onceki sayfanin `next`'i."""
    from marl import forward_catalog as C
    from marl import generations as G
    from marl import portfolio_book as PB
    recs, bad = _records(user_id)
    opened = sorted((r for r in recs if r['close_date'] is None), key=lambda r: r['created_at'], reverse=True)
    closed = sorted((r for r in recs if r['close_date'] is not None), key=lambda r: (r['close_date'], r['created_at'], r['id']),
                    reverse=True)
    first = 0
    if before:
        ids = [r['id'] for r in closed]
        if before not in ids:
            raise PortfolioError(422, 'Liste değişti; sayfayı yenileyin')
        first = ids.index(before) + 1
    page = closed[first:first + PAGE]
    t0 = time.perf_counter()
    out = {'open': [_summary(r) for r in opened], 'closed': [_summary(r) for r in page]}
    took = time.perf_counter() - t0
    if took > PB.SLOW_SEC:
        logger.warning('sanal portfoy listesi yavas: %d acik, %d kapali, %.1f sn (tasarim §3.3)', len(opened), len(page), took)
    at = now()
    return {**out, 'closed_total': len(closed), 'next': page[-1]['id'] if first + PAGE < len(closed) else None,
            'unreadable': bad, 'freshness': C.freshness(at),
            'limits': {'min_capital': MIN_CAPITAL, 'max_capital': MAX_CAPITAL, 'default_capital': DEFAULT_CAPITAL,
                       'max_open': MAX_OPEN, 'open': len(opened)},
            'starts': {g.name: first_weekday(start_date_for(g.name, at)) for g in G.ALL}}


def detail(user_id: str, pid: str, day: str | None = None) -> dict:
    """Seri, kiyaslar ve secilen gunun dokumu (varsayilan son gun)."""
    from marl import forward_catalog as C
    from marl import portfolio_book as PB
    rec = find(user_id, pid)
    try:
        b = _book(rec, with_book=True)
    except PB.Unavailable as exc:
        raise PortfolioError(409, str(exc)) from exc
    out = {**_head(rec), **{k: v for k, v in b.items() if k != 'book'}, 'day': None, 'freshness': C.freshness()}
    if 'book' in b:
        try:
            out['day'] = PB.day_view(b['book'], day)
        except ValueError:
            raise PortfolioError(422, 'Portföyün böyle bir işlem günü yok') from None
    elif day:
        raise PortfolioError(422, 'Portföyün böyle bir işlem günü yok')
    return out
