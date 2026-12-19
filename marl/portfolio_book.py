"""Faz 12 D1: kullanicinin sanal portfoyunun hesabi (tasarim `docs/development/phase-12-d1-design.md` §3). SALT OKUMA.

Portfoy kendi ilk islem gununde yalniz nakitten baslar ve strateji onun icin karar verir; ortak defterin yuzdesi
kopyalanmaz. Deger saklanmaz: her seferinde ortak ileri panelden, var olan islevlerle (`sim_ledger.run` tam sayi modu,
`forward_views.daily_book`) kurulur. Panel yalniz sona eklendigi icin gecmis degerler degismez.

Disariya giden hicbir alanda defter kimligi (`sid`) yoktur; onu yalniz kayit tutar.

Onbellek (surec ici): strateji, sermaye, ilk gun, kapanis gunu ve girdi dosyalarinin imzasi. Kesinlesmis portfoyun
anahtarinda imza YOK: yeni seans onu yeniden hesaplatmaz. Hesap tek kilit altinda: ayni anahtari isteyen istekler tek hesabi
bekler.
"""
from __future__ import annotations

import logging
import os
import threading
import time
from collections import OrderedDict

import numpy as np

from marl import forward_job as FJ
from marl import forward_m9 as FM9
from marl import forward_views as V
from marl import generations as G
from marl import sim_ledger as SL

log = logging.getLogger(__name__)

WAITING, OPEN, CLOSING, CLOSED = 'bekliyor', 'acik', 'kapaniyor', 'kapandi'
BENCHMARKS = ('rule/ew', 'rule/bh')
MAX_SUMMARIES, MAX_BOOKS = 256, 16
SLOW_SEC = 2.0                         # tasarim §3.3: ilk listede asilirsa kaldigi yerden surdurme eklenir


class Unavailable(RuntimeError):
    """Dondurulmus arsiv ya da panel bu makinede yok."""


# --- saf cekirdek ------------------------------------------------------------------------------------------------------
def window(dates, start_date: str, close_date: str | None = None) -> tuple[int, int] | None:
    """(ilk karar satiri, son yurutme satiri); portfoy henuz seans gormediyse None.

    Ilk yurutme gunu: `start_date`'e esit ya da sonraki ilk seans. Son gun: `close_date`'e esit ya da onceki son seans."""
    r0 = FJ.start_row(dates, start_date)
    if r0 is None:
        return None
    te = len(dates) - 1 if close_date is None else int(np.searchsorted(np.asarray(dates), close_date, side='right')) - 1
    return (r0, te) if te > r0 else None


def status_of(dates, start_date: str, close_date: str | None) -> str:
    """`kapandi`: panelin son gunu kapanis gunune ulasti, deger artik degismez (tasarim §2.3)."""
    if close_date is not None:
        return CLOSED if str(dates[-1]) >= close_date else CLOSING
    return OPEN if window(dates, start_date) else WAITING


def _drawdown(value: np.ndarray, capital: float) -> float:
    v = np.r_[capital, value]
    return float(np.min(v / np.maximum.accumulate(v) - 1))


def compute(mk, make, sid: str, capital: float, start_date: str, close_date: str | None = None, with_book: bool = False) -> dict:
    """Saf hesap: piyasa + strateji kurucu (`make(sid)`) -> ozet, seriler ve istenirse gun dokumu."""
    out = {'status': status_of(mk.dates, start_date, close_date), 'capital': float(capital), 'n_sessions': 0, 'first_date': None,
           'last_date': None, 'value': float(capital), 'total_return': 0.0, 'day_change': None, 'max_drawdown': 0.0,
           'diff_ew': None, 'dates': [], 'series': {'value': [], 'ew': [], 'bh': []}}
    win = window(mk.dates, start_date, close_date)
    if win is None:
        return out
    r0, te = win

    def run(s):
        return SL.run(mk, make(s), SL.LedgerState.start(r0, mk.N, capital, integer=True), te)[1]
    rows = run(sid)
    v = np.asarray([r['value'] for r in rows])
    ref = {s: (v if s == sid else np.asarray([r['value'] for r in run(s)])) for s in BENCHMARKS}
    prev = float(v[-2]) if len(v) > 1 else float(capital)
    out.update(n_sessions=len(rows), first_date=str(rows[0]['date']), last_date=str(rows[-1]['date']), value=float(v[-1]),
               total_return=float(v[-1] / capital - 1), day_change=float(v[-1] - prev), max_drawdown=_drawdown(v, capital),
               diff_ew=None if sid == 'rule/ew' else float((v[-1] - ref['rule/ew'][-1]) / capital),
               dates=[str(r['date']) for r in rows],
               series={'value': v.tolist(), 'ew': ref['rule/ew'].tolist(), 'bh': ref['rule/bh'].tolist()})
    if with_book:
        out['book'] = V.daily_book(rows, [s.replace('.IS', '') for s in mk.symbols], capital)
    return out


def day_view(book: dict, date: str | None = None) -> dict:
    """`daily_book` ciktisindan tek gun: ozet, emirler ve eldeki hisseler (o gun tamamen satilanlar dahil)."""
    days = book['dates']
    i = len(days) - 1 if date is None else days.index(date)            # bilinmeyen gun: ValueError
    prev = book['value'][i - 1] if i else book['capital']
    rows = []
    for j, s in enumerate(book['symbols']):
        lots, contrib = book['lots'][i][j], book['contrib'][i][j]
        if not lots and not contrib:
            continue
        mark, avg = book['mark'][i][j], book['avg_cost'][i][j]
        rows.append({'symbol': s, 'lots': lots, 'avg_cost': avg if lots else None, 'price': mark, 'value': lots * mark,
                     'weight': lots * mark / book['value'][i], 'day_pnl': contrib,
                     'total_pnl': book['realized'][i][j] + (lots * (mark - avg) if lots else 0.0)})
    rows.sort(key=lambda r: -r['value'])
    return {'date': days[i], 'value': book['value'][i], 'day_change': book['value'][i] - prev, 'cash': book['cash'][i],
            'cash_interest': book['cash_interest'][i], 'commission': book['commission'][i], 'trades': book['trades'][i],
            'holdings': rows}


# --- ortak piyasa ve onbellek ------------------------------------------------------------------------------------------
class _Market:
    def __init__(self, stamp: tuple):
        arrays, until = V._forward_market()
        self.stamp = stamp
        self.mk = SL.Market(arrays, verified_until=until)
        self._made: dict = {}

    def maker(self, gen: str):
        """Strateji ornekleri piyasa basina bir kez kurulur (politika agirliklari ve normalize gozlem yeniden kullanilir)."""
        build = {'m8': FJ.make_strategy, 'm9': FM9.make_strategy}[gen]

        def make(sid: str):
            key = (gen, sid)
            if key not in self._made:
                self._made[key] = build(sid)
            return self._made[key]
        return make


_LOCK = threading.Lock()               # onbellek sozlukleri
_COMPUTE = threading.Lock()            # hesap ve piyasa kurulumu
_market: _Market | None = None
_summaries: OrderedDict = OrderedDict()
_books: OrderedDict = OrderedDict()


def clear() -> None:
    global _market
    with _COMPUTE, _LOCK:
        _market = None
        _summaries.clear()
        _books.clear()


def input_stamp() -> tuple:
    """Girdi dosyalarinin imzasi: ileri panel, marj denetimi, iki neslin arsiv manifestleri."""
    from marl import forward_panel as FP
    from marl import margin_coverage as MC
    paths = [os.path.join(FP.FWD_ROOT, FP.PANEL_FWD), FP.PANEL_M8, MC.CHECKS_PATH]
    paths += [os.path.join(d, 'manifest.json') for g in G.ALL for d in g.archives]
    out = []
    for p in paths:
        try:
            st = os.stat(p)
            out.append((st.st_mtime_ns, st.st_size))
        except OSError:
            out.append(None)
    return tuple(out)


def available(gen: str) -> bool:
    from marl import forward_panel as FP
    return all(os.path.exists(os.path.join(d, 'manifest.json')) for d in G.BY_NAME[gen].archives) and \
        (os.path.exists(os.path.join(FP.FWD_ROOT, FP.PANEL_FWD)) or os.path.exists(FP.PANEL_M8))


def _get(cache: OrderedDict, *keys):
    with _LOCK:
        for k in keys:
            if k in cache:
                cache.move_to_end(k)
                return cache[k]
    return None


def _put(cache: OrderedDict, key, val, cap: int) -> None:
    with _LOCK:
        cache[key] = val
        while len(cache) > cap:
            cache.popitem(last=False)


def get(gen: str, sid: str, capital: float, start_date: str, close_date: str | None = None, with_book: bool = False) -> dict:
    """Onbellekli hesap. Donen sozluk PAYLASILIR; cagiran degistirmez."""
    global _market
    base = (gen, sid, float(capital), start_date, close_date)
    cache, cap = (_books, MAX_BOOKS) if with_book else (_summaries, MAX_SUMMARIES)
    hit = _get(cache, base, base + (input_stamp(),))
    if hit is not None:
        return hit
    if not available(gen):
        raise Unavailable(f'{G.BY_NAME[gen].label}: dondurulmuş arşiv ya da fiyat paneli bu sunucuda yok')
    with _COMPUTE:
        stamp = input_stamp()
        hit = _get(cache, base, base + (stamp,))         # beklerken baska istek hesaplamis olabilir
        if hit is not None:
            return hit
        t0 = time.perf_counter()
        if _market is None or _market.stamp != stamp:
            _market = _Market(stamp)
        out = compute(_market.mk, _market.maker(gen), sid, capital, start_date, close_date, with_book)
        key = base if out['status'] == CLOSED else base + (stamp,)
        _put(cache, key, out, cap)
        log.info('sanal portfoy hesabi: %s seans, %.2f sn%s', out['n_sessions'], time.perf_counter() - t0,
                 ' (gun dokumu)' if with_book else '')
        return out
