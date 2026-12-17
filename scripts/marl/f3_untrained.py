"""Faz 12 F3: egitimsiz politika agirliklari (AD5-egitimsiz betimsel satiri, F2 §3). YALNIZ venv-marl. Egitim YOK, okuma YOK.

F0 ile AYNI kurulum (`f0_untrained_reference.run_seed`): kosunun meta.json'undaki yapilandirma ve tohumla
`m3_runner.build_experiment(..., n_envs=1)`; olusan egitimsiz agirliklar `ckpt/ckpt_0000.pt` olarak yazilir, meta.json ve
norm_stats.json kaynak kosudan kopyalanir. Boylece ana venv'deki `FrozenPolicy` / `sim_ledger` bu dizini kosu dizini gibi
okur. Esitlik: 2021 katinda bu agirliklarla defter, F0 arsivindeki 'init' Sharpe'larini bit-es uretmeli
(`run_f3_eval.py --parity`).

  venv-marl/Scripts/python scripts/marl/f3_untrained.py --folds inner,2021
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import sys

os.environ.setdefault('OMP_NUM_THREADS', '1')
os.environ.setdefault('MKL_NUM_THREADS', '1')
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)

import f3_lib as L  # noqa: E402


def make(fold: str, seed: int) -> dict:
    import torch

    from marl.frozen import state_digest
    from marl.m3_runner import build_experiment

    src = L.run_dir(fold, 20, seed)
    out = L.run_dir(fold, 20, seed, arm='untrained')
    if os.path.exists(os.path.join(out, 'untrained.json')):
        return {'fold': fold, 'seed': seed, 'status': 'var'}
    with open(os.path.join(src, 'meta.json'), encoding='utf-8') as fh:
        meta = json.load(fh)
    tc, b = meta['task_cfg'], meta['build']
    if int(b['seed']) != seed:
        raise ValueError(f"tohum uyusmuyor: {src}")
    exp = build_experiment(tc, algo=b['algo'], seed=b['seed'], frames=b['frames_per_batch'],
                           frames_per_batch=b['frames_per_batch'], epochs=b['epochs'], n_envs=1,
                           init_std=b['init_std'], lr=b.get('lr'), model=b.get('model'))
    sd = exp.policy.state_dict()
    os.makedirs(os.path.join(out, 'ckpt'), exist_ok=True)
    torch.save(sd, os.path.join(out, 'ckpt', 'ckpt_0000.pt'))
    for f in ('meta.json', 'norm_stats.json'):
        shutil.copyfile(os.path.join(src, f), os.path.join(out, f))
    rec = {'fold': fold, 'seed': seed, 'source': src.replace('\\', '/'), 'params_sha': state_digest(sd),
           'build': {k: b.get(k) for k in ('algo', 'seed', 'frames_per_batch', 'epochs', 'init_std', 'lr', 'model')},
           'n_envs': 1, 'note': 'f0_untrained_reference.run_seed ile ayni kurulum'}
    with open(os.path.join(out, 'untrained.json'), 'w', encoding='utf-8') as fh:
        json.dump(rec, fh, indent=1)
    return dict(rec, status='yazildi')


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument('--folds', default='inner,2021')
    ap.add_argument('--seeds', default=','.join(str(s) for s in L.UNIT_SEEDS))
    a = ap.parse_args()
    for fold in a.folds.split(','):
        if fold not in L.FOLDS:
            raise L.WindowGuardError(f"kat '{fold}' yasak")
        for s in (int(x) for x in a.seeds.split(',')):
            r = make(fold, s)
            print(fold, s, r['status'], r.get('params_sha', '')[:12], flush=True)


if __name__ == '__main__':
    main()
