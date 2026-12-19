"""Faz 12 D1 tasarim olcumu (docs/development/phase-12-d1-design.md §3): sanal portfoyun hesabi.

Pencere: M8'in 2026 test satirlari (panel_m8; Faz 10'da okunmus, gecmis). Ileri defter ve ileri panel OKUNMAZ; getiri ya da
Sharpe raporlanmaz, yalniz farklar ve sureler. Salt okuma.
  1 sure     : Market kurulumu, strateji yukleme, tam sayi adimi ve gun dokumu (ms/seans); tek seanslik portfoy
               (strateji + 1/N + al-tut + gun dokumu, 14 baslangicin ortancasi ve en buyugu)
  2 yol      : gec baslayan portfoyun agirliklari, pencere basindan kosan ayni stratejiye ne kadar yakin (0,5 x L1);
               kesirli defter ve 100.000 TL tam lot, 14 baslangic gunu
  3 sermaye  : tam sayi lotun kesirli defterden sapmasi, sermayeye gore
  4 devam    : yarida JSON'a yazilip surdurulen tam sayi kosusu tam kosuyla bit-es mi

    venv/Scripts/python scripts/marl/d1_probe.py --out docs/development/measurements/phase12-d1/probe.json
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from marl import forward_catalog as C  # noqa: E402
from marl import forward_job as FJ  # noqa: E402
from marl import forward_m9 as FM9  # noqa: E402
from marl import forward_views as V  # noqa: E402
from marl import panel as PN  # noqa: E402
from marl import sim_ledger as SL  # noqa: E402

STRATEGIES = {**{f'm8/{k}': s for k, s in C._SIDS['m8'].items()}, 'm9/ogrenen': C._SIDS['m9']['ogrenen']}
LATE_STARTS = tuple(range(10, 150, 10))          # pencere basindan kac seans sonra baslayan portfoy
LAGS = (1, 5, 23, 60)                            # baslangictan sonra kacinci seans (23: bir ay donumu kesin gecmis)
CAPITALS = (1e3, 5e3, 1e4, 2.5e4, 5e4, 1e5, 1e6, 1e7)
CAPITAL_SESSIONS = 60


def make(cid: str):
    sid = STRATEGIES[cid]
    return FM9.make_strategy(sid) if cid.startswith('m9/') else FJ.make_strategy(sid)


def timed(f):
    t = time.perf_counter()
    r = f()
    return r, time.perf_counter() - t


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', required=True)
    a = ap.parse_args()
    ts, te = V._test_rows()
    mk, t_mk = timed(lambda: SL.Market(PN.load_npz(V.PANEL_M8)))
    out = {'window': [str(mk.dates[ts]), str(mk.dates[te])], 'n_sessions': int(te - ts), 'market_build_s': round(t_mk, 3),
           'timing': {}, 'path': {}, 'capital': {}, 'resume_bit_equal': {}}
    start = lambda r0, cap=1e5, integer=False: SL.LedgerState.start(r0, mk.N, cap, integer=integer)   # noqa: E731
    refs = [make('m8/ew'), make('m8/bh')]
    for cid in STRATEGIES:
        st, t_load = timed(lambda: make(cid))
        st.target(mk, start(ts), ts, SL.A.step_growth(mk.px, ts)[0], float(mk.rf[ts + 1]))            # normalize onbellegi
        (_, full), t_int = timed(lambda: SL.run(mk, st, start(ts, integer=True), te))
        _, t_book = timed(lambda: V.daily_book(full, mk.symbols, 1e5))
        out['timing'][cid] = {'load_s': round(t_load, 3), 'integer_ms_per_session': round(1e3 * t_int / len(full), 2),
                              'daily_book_ms_per_session': round(1e3 * t_book / len(full), 2)}
        one = []
        for late in LATE_STARTS:
            runs, t_run = timed(lambda: [SL.run(mk, x, start(ts + late, integer=True), ts + late + 1)[1] for x in (st, *refs)])
            one.append(1e3 * (t_run + timed(lambda: V.daily_book(runs[0], mk.symbols, 1e5))[1]))
        out['timing'][cid]['one_session_portfolio_ms'] = {'median': round(float(np.median(one)), 2), 'max': round(max(one), 2)}
        # 2 yol: ayni gunlerin kapanis agirliklari
        out['path'][cid] = {}
        for mode, integer in (('kesirli', False), ('tam_lot', True)):
            _, base = SL.run(mk, st, start(ts, integer=integer), te)
            by_row, path = {r['row']: r['w'] for r in base}, {k: [] for k in LAGS}
            for late in LATE_STARTS:
                _, rows = SL.run(mk, st, start(ts + late, integer=integer), min(te, ts + late + max(LAGS)))
                for k in LAGS:
                    if k <= len(rows):
                        path[k].append(0.5 * float(np.abs(rows[k - 1]['w'] - by_row[rows[k - 1]['row']]).sum()))
            out['path'][cid][mode] = {f'seans_{k}': {'n': len(v), 'min': round(min(v), 5), 'max': round(max(v), 5)}
                                      for k, v in path.items()}
        # 3 sermaye
        end = ts + CAPITAL_SESSIONS
        _, fr = SL.run(mk, st, start(ts), end)
        cap = {}
        for c in CAPITALS:
            _, it = SL.run(mk, st, start(ts, c, integer=True), end)
            d = np.array([x['R'] - y['R'] for x, y in zip(it, fr)])
            cap[f'{c:g}'] = {'final_gap_pct': round(100 * abs(it[-1]['value'] / c - fr[-1]['value'] / 1e5), 3),
                             'daily_gap_std_bps': round(1e4 * float(d.std(ddof=1)), 2),
                             'mean_weight_gap': round(float(np.mean([r['weight_gap'] for r in it])), 4),
                             'mean_cash': round(float(np.mean([r['cash_weight'] for r in it])), 4),
                             'mean_cash_fractional': round(float(np.mean([r['cash_weight'] for r in fr])), 4)}
        out['capital'][cid] = cap
        # 4 devam
        s1, r1 = SL.run(mk, st, start(ts, integer=True), ts + 80)
        _, r2 = SL.run(mk, st, SL.LedgerState.from_json(s1.to_json()), te)
        out['resume_bit_equal'][cid] = [r['value'] for r in r1 + r2] == [r['value'] for r in full]
    with open(a.out, 'w', encoding='utf-8', newline='\n') as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
