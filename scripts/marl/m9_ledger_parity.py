"""Faz 12 F5 (M9 on kaydi v1.0 §4, §7; ilk yurutme gunu oncesi kosul 3): defter topluluk yolu esligi. ANA venv.

OKUMA YOK: Sharpe ya da fark yazdirmaz; yalniz eslesme sayilari.

`marl/sim_ledger.py`'nin M9 strateji siniflari, F3 degerlendiricisinin (`run_f3_eval.py` + `f3_lib`) 2020 serilerini
(2021 kati, dogrulama penceresi = tasarim penceresi) BIT-ES uretmeli:
  - EnsembleStrategy <-> AD4 (3 grup, M-none, son politika)               [on kayit §4 kosul 3, §7]
  - StaticStrategy   <-> AD4 dosyalarindaki sabit portfoy (static_u)       [K3 kolu]
  - SmoothStrategy   <-> AD5 (12 tohum, eta 0,25)                          [AD5 kolu]
Karsilastirma `np.array_equal` (tolerans yok): R, X, rf, devir, nakit agirligi, satis engeli (sabit portfoyde F3
dosyasinda olan R, X, devir). Uye kosularinin egitim penceresi ve maliyeti kat bekcisinden gecer (`check_run_meta`).
M8 yolu (PolicyStrategy, RuleStrategy, step, run) bu siniflarla degismez; `tests/test_marl_sim_ledger.py` ayrica kosulur.

  python scripts/marl/m9_ledger_parity.py --out docs/development/measurements/phase12-f5/ledger_parity.json
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
import time

os.environ.setdefault('OMP_NUM_THREADS', '1')
os.environ.setdefault('MKL_NUM_THREADS', '1')
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)

import numpy as np  # noqa: E402

import f3_lib as L  # noqa: E402

PANEL = os.path.join('data', 'marl', 'panel_m8.npz')
EVAL = os.path.join('results', 'phase12_f3', 'eval', '2021', 'M-none')
FOLD, ETA = '2021', 0.25
KEYS = ('R', 'X', 'rf', 'turnover', 'cash_weight', 'n_sell_blocked')
STATIC_KEYS = ('R', 'X', 'turnover')


def _sha(path: str) -> str:
    h = hashlib.sha256()
    with open(path, 'rb') as fh:
        for b in iter(lambda: fh.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def _git(*a) -> str:
    return subprocess.run(['git', *a], capture_output=True, text=True).stdout.strip()


def market():
    """run_f3_eval.market ile AYNI kurulum: panel kat sinirinda kesilir (2020-12-31)."""
    from marl import panel as PN
    from marl import sim_ledger as SL

    arrays = PN.load_npz(PANEL)
    rows = L.fold_rows(arrays['dates'], FOLD)
    cut = L.truncate_panel(arrays, rows['limit'])
    return SL.Market(cut), rows


def member(seed: int, rows: dict):
    from marl import sim_ledger as SL

    d = L.run_dir(FOLD, 20, seed)
    with open(os.path.join(d, 'meta.json'), encoding='utf-8') as fh:
        L.check_run_meta(json.load(fh), rows, 20)
    return SL.PolicyStrategy(d, 'policy.pt', sid=f'policy/M-none/s{seed}')


def compare(got: dict, ref, keys: tuple, prefix: str) -> dict:
    eq = {k: bool(np.array_equal(np.asarray(got[k], dtype=float), ref[f'{prefix}{k}'])) for k in keys}
    return {'equal': all(eq.values()), 'per_key': eq}


def run() -> dict:
    from marl import sim_ledger as SL

    mk, rows = market()
    se = L.window(rows, FOLD, 'val')
    out = {'ensemble': {}, 'static': {}, 'smooth': {}}
    for g in L.GROUPS['M-none']:
        ref = np.load(os.path.join(EVAL, 'AD4', f'g{g[0]}.npz'))
        ens = SL.EnsembleStrategy([member(s, rows) for s in g], sid=f'ensemble/M-none/g{g[0]}')
        out['ensemble'][f'g{g[0]}'] = compare(L.run_window(mk, ens, se), ref, KEYS, 'val_')
        stat = SL.StaticStrategy(ref['static_u'], sid=f'static/M-none/g{g[0]}')
        out['static'][f'g{g[0]}'] = compare(L.run_window(mk, stat, se), ref, STATIC_KEYS, 'static_val_')
    for s in L.UNIT_SEEDS:
        ref = np.load(os.path.join(EVAL, 'AD5', f's{s}.npz'))
        sm = SL.SmoothStrategy(member(s, rows), ETA, sid=f'smooth/M-none/s{s}')
        out['smooth'][f's{s}'] = compare(L.run_window(mk, sm, se), ref, KEYS, 'val_')
    for k in ('ensemble', 'static', 'smooth'):
        out[k] = {'n': len(out[k]), 'n_equal': sum(v['equal'] for v in out[k].values()), 'units': out[k]}
    out['window'] = {'fold': FOLD, 'name': 'val', 'rows': [int(se[0]), int(se[1])],
                     'first_exec': str(mk.dates[se[0] + 1]), 'last_exec': str(mk.dates[se[1]])}
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default=None)
    a = ap.parse_args()
    t0 = time.time()
    porcelain = _git('status', '--porcelain')
    res = run()
    res['all_equal'] = all(res[k]['n_equal'] == res[k]['n'] for k in ('ensemble', 'static', 'smooth'))
    res.update({'protocol': 'phase-12-m9-prereg.md v1.0 §4 (kosul 3), §7; F3 2020 serileri (tasarim penceresi)',
                'eta': ETA, 'script_sha256': _sha(os.path.abspath(__file__)),
                'ledger_sha256': _sha(os.path.join('marl', 'sim_ledger.py')),
                'commit': _git('rev-parse', 'HEAD'), 'clean': porcelain == '',
                'seconds': round(time.time() - t0, 1)})
    for k in ('ensemble', 'static', 'smooth'):
        print(f"{k}: {res[k]['n_equal']}/{res[k]['n']} bit-es")
    print('hepsi esit:', res['all_equal'], '| temiz agac:', res['clean'])
    if a.out:
        os.makedirs(os.path.dirname(a.out), exist_ok=True)
        with open(a.out, 'w', encoding='utf-8') as fh:
            json.dump(res, fh, indent=1, ensure_ascii=False)
    sys.exit(0 if res['all_equal'] else 1)


if __name__ == '__main__':
    main()
