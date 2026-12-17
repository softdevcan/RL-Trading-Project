"""Faz 12/F1 okuyucu: kayitli ciktilardan EK betimsel hesaplar (phase-12-f1-design.md §3.1; ana venv).

`run_f1.py` birlestirmesi (`f1_summary.json`) is kodunun SHA'sini tutar; kosu sirasinda o dosyalar degistirilmedi. Bu
okuyucu hakem-rl ikinci okumasinin (2026-12-17) notlarini yeniden egitim olmadan hesaplar:
  1. Tablo 6'nin ileriye bakmayan surumu (yalniz dogrulama): ilk ve son politikanin EGITIM penceresi zaman ortalamali
     agirliginin sabit portfoyu 2020'de (`val_trainw`). Pencerenin kendi ortalamasini kullanan surum (`summary.reference`)
     ileriye bakar: sabit pay ust sinir, dinamik pay alt sinir. Ikisi yan yana.
  2. Ayrisim maliyetsiz Sharpe'ta da (sr_0bps). Sharpe toplanabilir degil: betimsel, karar tablosuna girmez.
  3. Notr etiket adlari (`read_f0.LABELS`); kurallar ve esikler degismedi.
Test penceresi OKUNMAZ: yalniz train/val satirlari, `f0_lib.window_rows` bekcisiyle.

    python scripts/marl/read_f1.py --in-dir results/phase12_f1 --out results/phase12_f1/f1_reading.json
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
sys.path.insert(0, ROOT)
import f0_lib as L0  # noqa: E402
import f1_lib as L1  # noqa: E402
from read_f0 import LABELS, _sha, git_head, label  # noqa: E402

M = ('sr', 'sr_0bps')
_ARR: dict = {}


def _json(p: str) -> dict:
    with open(p, encoding='utf-8') as fh:
        return json.load(fh)


def find_runs(in_dir: str) -> list[tuple[str, int, str]]:
    out = []
    for p in sorted(glob.glob(os.path.join(in_dir, '*', 's*'))):
        if os.path.isfile(os.path.join(p, 'summary.json')) and os.path.isfile(os.path.join(p, 'train.json')):
            out.append((os.path.basename(os.path.dirname(p)), int(os.path.basename(p)[1:]), p))
    return out


def _arrays(panel_path: str) -> dict:
    p = panel_path if os.path.isabs(panel_path) else os.path.join(ROOT, panel_path)
    if p not in _ARR:
        from marl import panel as PN
        _ARR[p] = PN.load_npz(p)
    return _ARR[p]


def run_extra(path: str) -> dict:
    tr, sm = _json(os.path.join(path, 'train.json')), _json(os.path.join(path, 'summary.json'))
    rows = tr['rows']
    tr_rows, va_rows, te_rows = tuple(rows['train']), tuple(rows['val']), tuple(rows['test_refused'])
    L0.window_rows('train', tr_rows, va_rows, te_rows)                       # bekci
    vs, ve = L0.window_rows('val', tr_rows, va_rows, te_rows)
    cost = float(tr['task_cfg']['cost_bps_roundtrip'])
    arr = _arrays(tr['task_cfg']['panel_path'])
    out: dict = {'val_trainw': {}, 'lookahead': {}}
    # 1. ileriye bakmayan: EGITIM penceresi agirlik ortalamasinin sabit portfoyu, dogrulama satirlarinda
    for pt in ('init', 'final'):
        wm = (sm.get(pt) or {}).get('train', {}).get('w_mean')
        if not wm:
            continue
        u = np.asarray(wm, dtype=float)
        st = L1.static_series(arr, vs, ve, u / u.sum(), cost_bps_roundtrip=cost)
        out['val_trainw'][f'static_{pt}'] = L0.score_series(st['R'], st['X'], st['turnover'])
    vt = out['val_trainw']
    if 'static_init' in vt and 'static_final' in vt:
        pf = sm['final']['val']
        for m in M:
            vt[f'dynamic_part_final_{m}'] = pf[m] - vt['static_final'][m]
            vt[f'concentration_part_{m}'] = vt['static_final'][m] - vt['static_init'][m]
    # 2. ileriye bakan surum (summary.reference), 20 bps ve maliyetsiz
    for w, r in (sm.get('reference') or {}).items():
        if 'static_final' not in r or 'static_init' not in r:
            continue
        pi, pf = sm['init'][w], sm['final'][w]
        out['lookahead'][w] = {m: {'ew': r['ew'][m], 'policy_init': pi[m], 'policy_final': pf[m],
                                   'static_init': r['static_init'][m], 'static_final': r['static_final'][m],
                                   'dynamic_part_final': pf[m] - r['static_final'][m],
                                   'concentration_part': r['static_final'][m] - r['static_init'][m]} for m in M}
    out['policy_turnover'] = {w: {'init': sm['init'][w]['turnover'], 'final': sm['final'][w]['turnover']}
                              for w in ('train', 'val')}
    return out


def arm_table(per_seed: dict) -> dict:
    """Tohum basina ek hesaplardan kol ozeti (L0.paired: ortalama, tohum SE'si, n_pos, isaret cevirme p; betimsel)."""
    def col(get):
        xs = []
        for v in per_seed.values():
            try:
                xs.append(get(v))
            except (KeyError, TypeError):
                pass
        return L0.paired(xs)
    t: dict = {'lookahead': {}, 'val_trainw': {}}
    for w in ('train', 'val'):
        t['lookahead'][w] = {m: {k: col(lambda v, w=w, m=m, k=k: v['lookahead'][w][m][k])
                                 for k in ('ew', 'policy_init', 'policy_final', 'static_init', 'static_final',
                                           'dynamic_part_final', 'concentration_part')} for m in M}
    for m in M:
        t['val_trainw'][m] = {
            'static_init': col(lambda v, m=m: v['val_trainw']['static_init'][m]),
            'static_final': col(lambda v, m=m: v['val_trainw']['static_final'][m]),
            'dynamic_part_final': col(lambda v, m=m: v['val_trainw'][f'dynamic_part_final_{m}']),
            'concentration_part': col(lambda v, m=m: v['val_trainw'][f'concentration_part_{m}'])}
    return t


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--in-dir', default='results/phase12_f1')
    ap.add_argument('--out', default=None)
    a = ap.parse_args()
    summ = _json(os.path.join(a.in_dir, 'f1_summary.json'))
    runs = find_runs(a.in_dir)
    per: dict = {}
    for arm, seed, path in runs:
        per.setdefault(arm, {})[str(seed)] = run_extra(path)
    arms_out = {}
    for arm, ps in per.items():
        s = summ['arms'].get(arm, {})
        arms_out[arm] = {
            'role': s.get('role'), 'seeds': sorted(ps, key=int),
            'decision_row_secondary': s.get('decision_row_secondary'),
            'decision_label_secondary': label(s['decision_row_secondary']) if s.get('decision_row_secondary') else None,
            'per_seed': ps, 'table6': arm_table(ps)}
    out = {
        'rule': ('phase-12-f1-design.md §3.1 (v0.2-r1): Tablo 6 betimsel; ileriye bakan surumde sabit pay ust sinir, dinamik '
                 'pay alt sinir; val_trainw ileriye bakmayan surum (yalniz dogrulama). Etiketler notr adla (LABELS). '
                 'Yalniz 2021 kati; test OKUNMADI.'),
        'labels': LABELS, 'arms': arms_out,
        'health': {'test_read': False, 'fold': L1.FOLD, 'n_runs': len(runs)},
        'input': {'f1_summary_sha256': _sha(os.path.join(a.in_dir, 'f1_summary.json')),
                  'f1_summary_provenance': summ.get('provenance')},
        'provenance': {'git_head': git_head(), 'created': time.strftime('%Y-%m-%d %H:%M:%S'),
                       'script_sha256': {fn: _sha(os.path.join(HERE, fn))
                                         for fn in ('read_f1.py', 'read_f0.py', 'f0_lib.py', 'f1_lib.py')}},
    }
    dst = a.out or os.path.join(a.in_dir, 'f1_reading.json')
    with open(dst, 'w', encoding='utf-8') as fh:
        json.dump(out, fh, indent=1)

    def f(d):
        return 'yok' if d.get('mean') is None else (f"{d['mean']:+.3f}" + (f"+-{d['se_seed']:.3f}" if d.get('se_seed') else ''))
    for arm, o in arms_out.items():
        t6 = o['table6']
        print(f"\n== {arm} ({o['role']}, n {len(o['seeds'])}) | Tablo 1 ikincil: {o['decision_label_secondary']}")
        for w in ('train', 'val'):
            for m in M:
                L = t6['lookahead'][w][m]
                print(f"  {w:5s} {m:7s} 1/N {f(L['ew'])} | politika ilk {f(L['policy_init'])} son {f(L['policy_final'])} | "
                      f"sabit(ileriye bakan) ilk {f(L['static_init'])} son {f(L['static_final'])} | dinamik {f(L['dynamic_part_final'])} "
                      f"yogunlasma {f(L['concentration_part'])}")
        for m in M:
            V = t6['val_trainw'][m]
            print(f"  val   {m:7s} sabit(egitim agirligi) ilk {f(V['static_init'])} son {f(V['static_final'])} | "
                  f"dinamik {f(V['dynamic_part_final'])} yogunlasma {f(V['concentration_part'])}")
    print('\nyazildi:', dst)


if __name__ == '__main__':
    main()
