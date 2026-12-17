"""Faz 12 F4 (on kayit v0.4, Fable G-F B3): EGITIMSIZ topluluk (AD4'un egitimsiz politikalarla kurulmasi) ve K1 olcusu T,
2019 ve 2020 dogrulama pencerelerinde (ANA venv; F3 degerlendiricisinin kendisiyle: `run_f3_eval.run_job`).

Soru: K1'in olctugu "topluluk - uyelerin ortalamasi" farki egitimden mi geliyor, katmandan mi? Egitimsiz topluluk ile
egitimsiz uyeler arasindaki T, egitilmis M-none'inkiyle ayni buyuklukteyse kazanc egitimden degil katmandan gelir.

- Egitimsiz agirliklar: F3'un egitimsiz politikalari (`f3_lib.run_dir(..., arm='untrained')`, s201-212, iki kat).
- Egitimsiz uyeler: F3 degerlendirmesinin U serileri (results/phase12_f3/eval/<kat>/M-none/U/).
- Topluluk: `f3_lib.Config(ckpt='init', ens=4)`, ayni gruplar {201-204}, {205-208}, {209-212}; yalniz 'val' penceresi.
- Pencere bekcisi f3_lib'de (panel kat sinirinda kesilir; yalniz dogrulama). Test yillari ve ileri defter okunmaz.
- Seriler results/phase12_f4/untrained_ad4/<kat>/g<ilk tohum>.npz; ozet measurements/phase12-f4/untrained_ad4.json.
- Ek (egitimin katkisi): egitilmis topluluk (F3 AD4) ile egitimsiz topluluk arasindaki Sharpe farki ve egitilmis toplulugun
  kendi sabit portfoyu (F3 AD4 static_val_*), grup basina, 20 bps.

  python scripts/marl/f4_untrained_ad4.py
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import run_f3_eval as E  # noqa: E402  (os.chdir(ROOT), f3_lib)

import numpy as np  # noqa: E402

import f3_lib as L  # noqa: E402

ROOT = E.ROOT
SER = os.path.join('results', 'phase12_f4', 'untrained_ad4')
OUT = os.path.join('docs', 'development', 'measurements', 'phase12-f4', 'untrained_ad4.json')
CFG = L.Config(ckpt='init', ens=4)
YEAR = {'inner': '2019', '2021': '2020'}


def _sr(x: np.ndarray) -> float:
    return float(L.boot_sharpe(x[None, :], np.arange(x.size)[None, :])[0, 0])


def series(fold: str, unit: tuple) -> dict:
    p = os.path.join(SER, fold, L.unit_id(unit) + '.npz')
    if not os.path.exists(p):
        job = {'fold': fold, 'arm': 'M-none', 'name': 'AD4U', 'unit': list(unit), 'windows': ['val'], 'static': False,
               'cfg': CFG.to_dict()}
        r = E.run_job(job)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        np.savez(p, **r['arrays'])
    with np.load(p) as z:
        return {k: z[k] for k in z.files}


def member(fold: str, seed: int) -> dict:
    with np.load(os.path.join(E.OUT, fold, 'M-none', 'U', f's{seed}.npz')) as z:
        return {k: z[k] for k in z.files}


def excess(a: dict, bps: float) -> np.ndarray:
    return L.excess(a['val_R'], a['val_X'], a['val_turnover'], bps)


def trained(fold: str, unit: tuple) -> dict:
    with np.load(os.path.join(E.OUT, fold, 'M-none', 'AD4', L.unit_id(unit) + '.npz')) as z:
        return {k: z[k] for k in z.files}


def fold_summary(fold: str) -> dict:
    out = {'year': YEAR[fold], 'groups': {}}
    T = {20: [], 0: []}
    D = {'trained_minus_untrained': [], 'trained_minus_static': []}
    for g in L.GROUPS['M-none']:
        ens = series(fold, g)
        tr = trained(fold, g)
        if int(tr['val_rows'][1]) != int(ens['val_rows'][1]):
            raise SystemExit(f'{fold} g{g[0]}: egitilmis/egitimsiz pencere satirlari farkli')
        sr_tr = _sr(excess(tr, 20))
        sr_st = _sr(L.excess(tr['static_val_R'], tr['static_val_X'], tr['static_val_turnover'], 20))
        mems = [member(fold, s) for s in g]
        if int(ens['val_rows'][1]) != int(mems[0]['val_rows'][1]):
            raise SystemExit(f'{fold} g{g[0]}: pencere satirlari farkli')
        rec = {}
        for bps in (20, 0):
            t = _sr(excess(ens, bps)) - float(np.mean([_sr(excess(m, bps)) for m in mems]))
            T[bps].append(t)
            rec[f'T_{bps}bps'] = t
        rec['turnover_ensemble'] = float(np.mean(ens['val_turnover']))
        rec['turnover_members'] = float(np.mean([np.mean(m['val_turnover']) for m in mems]))
        rec['member_mean_sr_20bps'] = float(np.mean([_sr(excess(m, 20)) for m in mems]))
        rec['sr_untrained_ensemble'] = _sr(excess(ens, 20))
        rec['sr_trained_ensemble'] = sr_tr
        rec['sr_trained_static'] = sr_st
        D['trained_minus_untrained'].append(sr_tr - rec['sr_untrained_ensemble'])
        D['trained_minus_static'].append(sr_tr - sr_st)
        out['groups'][f'g{g[0]}'] = rec
    out['T'] = float(np.mean(T[20]))
    out['T0_cost_free'] = float(np.mean(T[0]))
    out['Tm_cost_component'] = out['T'] - out['T0_cost_free']
    out['trained_minus_untrained_ensemble'] = float(np.mean(D['trained_minus_untrained']))
    out['trained_minus_static'] = float(np.mean(D['trained_minus_static']))
    out['n_groups_trained_above_untrained'] = int(np.sum(np.array(D['trained_minus_untrained']) > 0))
    return out


def main() -> None:
    t0 = time.time()

    def git(*a):
        return subprocess.run(['git', *a], capture_output=True, text=True, cwd=ROOT).stdout.strip()
    state = {'commit': git('rev-parse', 'HEAD'), 'clean': git('status', '--porcelain') == ''}   # kosu basindaki durum
    with open(os.path.abspath(__file__), 'rb') as fh:
        sha = hashlib.sha256(fh.read()).hexdigest()
    res = {fold: fold_summary(fold) for fold in ('inner', '2021')}
    ref = os.path.join('docs', 'development', 'measurements', 'phase12-f4', 'power_m9.json')
    with open(ref, encoding='utf-8') as fh:
        pw = json.load(fh)['k1']
    out = {'protocol': 'F4 v0.4 (Fable G-F B3): egitimsiz topluluk T (yalniz 2019/2020 dogrulama)',
           'config': CFG.to_dict(), 'groups': [list(g) for g in L.GROUPS['M-none']], 'folds': res,
           'trained_reference': {'2019': {'T': pw['2019']['observed_full_window'], 'T0': pw['2019']['observed_cost_free']},
                                 '2020': {'T': pw['2020']['observed_full_window'], 'T0': pw['2020']['observed_cost_free']}},
           'script_sha256': sha, **state, 'test_read': False, 'seconds': round(time.time() - t0, 1)}
    with open(OUT, 'w', encoding='utf-8') as fh:
        json.dump(out, fh, indent=1)
    for f, r in res.items():
        tr = out['trained_reference'][r['year']]
        print(f"{r['year']}: egitimsiz T {r['T']:+.3f} (T0 {r['T0_cost_free']:+.3f}, Tm {r['Tm_cost_component']:+.3f}) | "
              f"egitilmis T {tr['T']:+.3f} (T0 {tr['T0']:+.3f}) | SR egitilmis - egitimsiz topluluk "
              f"{r['trained_minus_untrained_ensemble']:+.3f} ({r['n_groups_trained_above_untrained']}/3 grup), "
              f"egitilmis - sabit {r['trained_minus_static']:+.3f}")
    print('yazildi', OUT, out['seconds'], 'sn')


if __name__ == '__main__':
    main()
