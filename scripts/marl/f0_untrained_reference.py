"""Faz 12 F0: egitimsiz politika referansi, egitim ve dogrulama pencerelerinde. YALNIZ venv-marl. Egitim YOK, TEST OKUNMAZ.

Soru (plan phase-12-plan.md §4 F0): M8 politikalari ogrenmiyor mu, yoksa ogrenip genellemiyor mu? Her politika icin ayni
yapilandirma ve tohumla ag kurulur (egitimsiz), sonra secilen kontrol noktasi ve egitim sonu agirliklari (`policy.pt`,
yalniz kosu dizininde) yuklenir; her biri EGITIM penceresinde ve DOGRULAMA yilinda deterministik tek gecisle olculur.
Olculen: maliyet sonrasi (20 bps) ve maliyetsiz fazla getiri Sharpe'i, devir, etkin hisse sayisi, 1/N'e uzaklik, nakit.

Pencere bekcisi `f0_lib.window_rows`: test satirlariyla kesisen pencere reddedilir (M8 §6.8). Kaynak: sistem denetimi
ikinci tur §9 (`audit_init_policy.py`, yalniz denetim dalinda; burada genisletildi).

Kullanim (kol basina AYRI surec; kaldigi yerden surer: var olan tohum dosyasi atlanir):
  venv-marl/Scripts/python scripts/marl/f0_untrained_reference.py --root results/marl_m8/2021 --arm M-none --out-dir <dizin>
  venv-marl/Scripts/python scripts/marl/f0_untrained_reference.py --root data/marl/frozen/m8-2026 --arm M-none --out-dir <dizin>
Hepsi icin tek komut: scripts/marl/run_f0.py.
"""
from __future__ import annotations

import argparse
import glob
import hashlib
import json
import os
import sys
import time

os.environ.setdefault('OMP_NUM_THREADS', '1')
os.environ.setdefault('MKL_NUM_THREADS', '1')
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)

import numpy as np  # noqa: E402

import f0_lib as L  # noqa: E402

ARMS = ('M-none', 'null', 'S-esm', 'S-agr', 'M-gat', 'M-self')
POINTS = ('init', 'selected', 'final')


def _sha(path: str) -> str:
    with open(path, 'rb') as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def rollout_with_weights(policy, env_cfg: dict) -> dict:
    """`marl.m3_runner.deterministic_rollout` ile ayni gecis; ek olarak her adimdan sonraki agirlik vektoru (base.w).

    Kopya bilincli: marl/ cekirdegine (M8 icin bit-es kalmasi gereken kod) dokunmamak icin olcum betiginde tutulur.
    """
    import torch
    from torchrl.envs import PettingZooWrapper
    from torchrl.envs.utils import ExplorationType, set_exploration_type, step_mdp

    from marl.benchmarl_task import make_env

    base = make_env(env_cfg)
    if base.mode != 'eval':
        raise ValueError("degerlendirme ortami mode='eval' olmali (tam pencere)")
    env = PettingZooWrapper(env=base, categorical_actions=True, return_state=False, use_mask=False)
    out = {k: [] for k in ('R', 'X', 'turnover', 'cash_weight')}
    W = []
    with torch.no_grad(), set_exploration_type(ExplorationType.DETERMINISTIC):
        td = env.reset()
        for _ in range(base.end_row - base.start_row):
            td = policy(td)
            td = env.step(td)
            li = base.last_info
            for k in out:
                out[k].append(li[k])
            core = getattr(base, 'inner', base)          # SARL kollari: SarlPortfolioEnv cekirdegi .inner'da tasir
            W.append(np.asarray(core.w, dtype=float).copy())
            if bool(td['next', 'done'].all()):
                break
            td = step_mdp(td)
    res = {k: np.asarray(v, dtype=float) for k, v in out.items()}
    res['W'] = np.vstack(W) if W else np.zeros((0, 2))
    return res


def _measure(policy, task_cfg: dict, norm_stats: str, rows: tuple[int, int]) -> dict:
    cfg = {k: v for k, v in task_cfg.items() if k != 'use_state'}
    cfg.update(mode='eval', norm_stats_path=norm_stats, start_row=int(rows[0]), end_row=int(rows[1]))
    t0 = time.time()
    r = rollout_with_weights(policy, cfg)
    rec = L.score_series(r['R'], r['X'], r['turnover'])
    rec.update(L.weight_metrics(r['W']))
    rec['seconds'] = round(time.time() - t0, 2)
    return rec


def run_seed(d: str, windows: tuple, points: tuple) -> dict:
    import torch

    from marl.m3_runner import build_experiment

    with open(os.path.join(d, 'meta.json'), encoding='utf-8') as fh:
        meta = json.load(fh)
    run = os.path.isdir(os.path.join(d, 'ckpt'))           # kosu dizini (ckpt/, eval/) ya da dondurulmus arsiv
    with open(os.path.join(d, 'eval', 'fold_eval.json') if run else os.path.join(d, 'fold_eval.json'), encoding='utf-8') as fh:
        fe = json.load(fh)
    tc = meta['task_cfg']
    train_rows = (int(tc['start_row']), int(tc['end_row']))
    val_rows = tuple(fe['rows']['val'])
    test_rows = tuple(fe['rows']['test']) if fe.get('rows', {}).get('test') else None
    rows = {w: L.window_rows(w, train_rows, val_rows, test_rows) for w in windows}   # bekci: once hepsi denetlenir
    b = meta['build']
    exp = build_experiment(tc, algo=b['algo'], seed=b['seed'], frames=b['frames_per_batch'],
                           frames_per_batch=b['frames_per_batch'], epochs=b['epochs'], n_envs=1,
                           init_std=b['init_std'], lr=b.get('lr'), model=b.get('model'))
    norm = os.path.join(d, 'norm_stats.json')
    sel_file = (os.path.join(d, 'ckpt', fe['selection']['file']) if run
                else glob.glob(os.path.join(d, 'ckpt_*.pt'))[0])
    weights = {'selected': sel_file}
    if run and os.path.exists(os.path.join(d, 'policy.pt')):
        weights['final'] = os.path.join(d, 'policy.pt')
    rec = {'fold': fe['fold'], 'arm': None, 'seed': os.path.basename(d.rstrip('/\\')), 'rows': {w: list(r) for w, r in rows.items()},
           'test_rows_refused': list(test_rows) if test_rows else None, 'windows_dates': fe.get('windows'),
           'selection': {'file': os.path.basename(sel_file), 'step': fe['selection'].get('step'),
                         'recorded_val_sr': fe['selection'].get('metric'), 'sha256': _sha(sel_file)},
           'points': {}}
    for pt in points:
        if pt == 'init':
            pass                                          # build_experiment'in kurdugu egitimsiz agirliklar
        elif pt in weights:
            exp.policy.load_state_dict(torch.load(weights[pt], map_location='cpu'))
        else:
            continue
        rec['points'][pt] = {w: _measure(exp.policy, tc, norm, rows[w]) for w in windows}
    sv = rec['points'].get('selected', {}).get('val', {}).get('sr')
    rv = rec['selection']['recorded_val_sr']
    rec['reproduction_error_val_sr'] = None if sv is None or rv is None else abs(sv - rv)
    return rec


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', required=True, help='kat kosu dizini (results/marl_m8/<kat>) ya da dondurulmus arsiv')
    ap.add_argument('--arm', choices=ARMS, required=True)
    ap.add_argument('--out-dir', required=True)
    ap.add_argument('--seeds', default='', help='virgulle (s201,s202); bos = hepsi')
    ap.add_argument('--windows', default='train,val')
    ap.add_argument('--points', default='init,selected,final')
    a = ap.parse_args()
    windows = tuple(w for w in a.windows.split(',') if w)
    points = tuple(p for p in a.points.split(',') if p)
    for w in windows:
        if w not in L.ALLOWED_WINDOWS:
            raise L.WindowGuardError(f"pencere '{w}' yasak")
    arm_dir = os.path.join(a.root, a.arm)
    seeds = sorted(s for s in os.listdir(arm_dir) if os.path.isdir(os.path.join(arm_dir, s)))
    if a.seeds:
        want = set(a.seeds.split(','))
        seeds = [s for s in seeds if s in want]
    for s in seeds:
        d = os.path.join(arm_dir, s)
        probe = os.path.join(d, 'eval', 'fold_eval.json') if os.path.isdir(os.path.join(d, 'ckpt')) else os.path.join(d, 'fold_eval.json')
        with open(probe, encoding='utf-8') as fh:
            fold = json.load(fh)['fold']
        out = os.path.join(a.out_dir, str(fold), a.arm, f'{s}.json')
        if os.path.exists(out):
            print('var, atlandi:', out, flush=True)
            continue
        t0 = time.time()
        rec = run_seed(d, windows, points)
        rec['arm'] = a.arm
        rec['script_sha256'] = _sha(os.path.abspath(__file__))
        rec['lib_sha256'] = _sha(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'f0_lib.py'))
        rec['wall_seconds'] = round(time.time() - t0, 1)
        os.makedirs(os.path.dirname(out), exist_ok=True)
        tmp = out + '.tmp'
        with open(tmp, 'w', encoding='utf-8') as fh:
            json.dump(rec, fh, indent=1)
        os.replace(tmp, out)
        p = rec['points']
        brief = {pt: {w: (None if v[w]['sr'] is None else round(v[w]['sr'], 3)) for w in v} for pt, v in p.items()}
        print(fold, a.arm, s, brief, 'yeniden uretim', rec['reproduction_error_val_sr'], f"{rec['wall_seconds']} sn", flush=True)


if __name__ == '__main__':
    main()
