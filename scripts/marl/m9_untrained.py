"""Faz 12 F5 (M9 on kaydi v1.0 §2, §7): M9 egitimsiz baslangic politikalari (K4 ve egitimsiz T). YALNIZ venv-marl.
Egitim YOK, okuma YOK.

F0/F3 ile AYNI kurulum (`f3_untrained.make`, `f0_untrained_reference.run_seed`): M9 kosusunun meta.json'undaki
yapilandirma ve tohumla `m3_runner.build_experiment(..., n_envs=1)`; olusan egitimsiz agirliklar `ckpt/ckpt_0000.pt`
olarak yazilir, meta.json ve norm_stats.json kaynak M9 kosusundan kopyalanir (gozlem M9'un egitim penceresiyle
normalize edilir). Tohumlar 201-212 (on kayit §2 "Egitimsiz" satiri). Arsive `archive_m9.py` tasir.
Dizin zaten varsa YENIDEN YAZILMAZ: agirliklar yeniden kurulur ve ozet kayitla (untrained.json) ve dosyadakiyle
karsilastirilir ('dogrulandi'; farkta hata). Egitimsiz agirliklar yalniz tohuma baglidir: F3 katlarindaki ayni tohumlu
egitimsiz agirliklarla ayni ozet (bilgi satiri `f3_same`).

  venv-marl/Scripts/python scripts/marl/m9_untrained.py
"""
from __future__ import annotations

import json
import os
import shutil
import sys

os.environ.setdefault('OMP_NUM_THREADS', '1')
os.environ.setdefault('MKL_NUM_THREADS', '1')
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
os.chdir(ROOT)

SRC = os.path.join('results', 'phase12_m9', 'train', 'm9')
OUT = os.path.join('results', 'phase12_m9', 'untrained')
SEEDS = tuple(range(201, 213))


def make(seed: int) -> dict:
    import torch

    from marl.frozen import ckpt_digest, state_digest
    from marl.m3_runner import build_experiment

    src, out = os.path.join(SRC, f's{seed}'), os.path.join(OUT, f's{seed}')
    with open(os.path.join(src, 'meta.json'), encoding='utf-8') as fh:
        meta = json.load(fh)
    tc, b = meta['task_cfg'], meta['build']
    if int(b['seed']) != seed:
        raise ValueError(f"tohum uyusmuyor: {src}")
    exp = build_experiment(tc, algo=b['algo'], seed=b['seed'], frames=b['frames_per_batch'],
                           frames_per_batch=b['frames_per_batch'], epochs=b['epochs'], n_envs=1,
                           init_std=b['init_std'], lr=b.get('lr'), model=b.get('model'))
    sd = exp.policy.state_dict()
    dg = state_digest(sd)
    f3 = os.path.join('results', 'phase12_f3', 'untrained', '2021', f's{seed}', 'untrained.json')
    f3_same = None
    if os.path.exists(f3):
        with open(f3, encoding='utf-8') as fh:
            f3_same = json.load(fh)['params_sha'] == dg
    if os.path.exists(os.path.join(out, 'untrained.json')):
        with open(os.path.join(out, 'untrained.json'), encoding='utf-8') as fh:
            rec = json.load(fh)
        on_disk = ckpt_digest(os.path.join(out, 'ckpt', 'ckpt_0000.pt'))
        if not (rec['params_sha'] == dg == on_disk):
            raise ValueError(f"s{seed}: yeniden kurulan egitimsiz agirlik kayitla ayni degil")
        return {'seed': seed, 'status': 'dogrulandi', 'params_sha': dg, 'f3_same': f3_same}
    os.makedirs(os.path.join(out, 'ckpt'), exist_ok=True)
    torch.save(sd, os.path.join(out, 'ckpt', 'ckpt_0000.pt'))
    for f in ('meta.json', 'norm_stats.json'):
        shutil.copyfile(os.path.join(src, f), os.path.join(out, f))
    rec = {'seed': seed, 'source': src.replace('\\', '/'), 'params_sha': dg,
           'build': {k: b.get(k) for k in ('algo', 'seed', 'frames_per_batch', 'epochs', 'init_std', 'lr', 'model')},
           'n_envs': 1, 'note': 'f3_untrained.make / f0_untrained_reference.run_seed ile ayni kurulum; M9 norm_stats'}
    with open(os.path.join(out, 'untrained.json'), 'w', encoding='utf-8') as fh:
        json.dump(rec, fh, indent=1)
    return dict(rec, status='yazildi', f3_same=f3_same)


def main() -> None:
    for s in SEEDS:
        r = make(s)
        print(s, r['status'], r.get('params_sha', '')[:12], 'F3 ile ayni' if r.get('f3_same') else '', flush=True)


if __name__ == '__main__':
    main()
