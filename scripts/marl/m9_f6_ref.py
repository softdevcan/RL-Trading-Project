"""Faz 12 F6: M9 politikalarinin S2 REFERANSI (venv-marl). Her uye politika (m9 arsivi 36 + m8-2026-final 12) BenchMARL
ile yuklenir (`m3_runner.load_policy`, egitimle ayni yapi) ve `m9_f6_parity.py obs`'un kaydettigi AYNI gozlemlerde
deterministik loc ve eylem uretilir:
  gidis  : uyenin kendi defter gidisi, gun gun tek gozlem (uretim cagrisi gibi; parti 1);
  rastgele: tohumlu N(0, 3^2) gozlem, toplu (M8 S2 `s2_parity_ref.py` ile ayni).
Cikti `results/phase12_f6/ref/<sid>.npz` (git disi). Gozlem bu betikte KURULMAZ (venv-marl'da defter yok): yalniz
okunur. Arsiv basina ayri surec (BenchMARL gorev yapilandirmasi sinif duzeyinde; s2_parity_ref ile ayni onlem).

    venv-marl\\Scripts\\python scripts/marl/m9_f6_ref.py [--archive m9|m8-2026-final]
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time

os.environ.setdefault('OMP_NUM_THREADS', '1')
os.environ.setdefault('MKL_NUM_THREADS', '1')

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
os.chdir(ROOT)

WORK = os.path.join('results', 'phase12_f6')
OBS_NPZ = os.path.join(WORK, 'obs.npz')
OBS_INDEX = os.path.join(WORK, 'obs_index.json')
REF_DIR = os.path.join(WORK, 'ref')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--archive', default=None)
    a = ap.parse_args()
    with open(OBS_INDEX, encoding='utf-8') as fh:
        idx = json.load(fh)
    if a.archive is None:
        for name in sorted({p['archive'] for p in idx['policies'].values()}):
            subprocess.run([sys.executable, os.path.abspath(__file__), '--archive', name], check=True)
        return
    import numpy as np
    import torch
    from tensordict import TensorDict
    from torchrl.envs.utils import ExplorationType, set_exploration_type

    from marl.m3_runner import load_policy

    z = np.load(OBS_NPZ)
    x_rand = torch.as_tensor(z['rand_obs'])
    os.makedirs(REF_DIR, exist_ok=True)
    for sid, p in idx['policies'].items():
        if p['archive'] != a.archive:
            continue
        t0 = time.time()
        k = sid.replace('/', '__')
        exp, _ = load_policy(p['dir'], weights=p['ckpt'])
        pol = exp.policy
        obs = torch.as_tensor(z[f'{k}__obs'])
        loc, act = [], []
        with torch.no_grad(), set_exploration_type(ExplorationType.DETERMINISTIC):
            for o in obs:
                td = pol(TensorDict({('agent', 'observation'): o[None]}, batch_size=[1]))
                loc.append(td['agent', 'loc'][0].clone())
                act.append(td['agent', 'action'][0].clone())
            td = pol(TensorDict({('agent', 'observation'): x_rand}, batch_size=[x_rand.shape[0]]))
        np.savez_compressed(os.path.join(REF_DIR, f'{k}.npz'), params_sha=p['params_sha'], ckpt=p['ckpt'],
                            traj_loc=torch.stack(loc).numpy(), traj_action=torch.stack(act).numpy(),
                            rand_loc=td['agent', 'loc'].numpy(), rand_action=td['agent', 'action'].numpy())
        print(f"{sid}: gidis {obs.shape[0]} gozlem, rastgele {x_rand.shape[0]}, {time.time() - t0:.1f} sn", flush=True)


if __name__ == '__main__':
    main()
