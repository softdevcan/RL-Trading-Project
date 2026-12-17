"""Faz 12 F3 AD7 (aile disi BETIMSEL teshis; F2 belgesi phase-12-f2-candidates.md §2.3): KL ile erken durdurma, S-esm,
2021 kati, tohum 201-204. YALNIZ venv-marl. Test OKUNMAZ (F1 bekcisi: f1_lib.fold_rows -> f0_lib.window_rows).

Kural (kosudan once): ortak KL hedefi 0,10; bir gradyan adimindan sonra yaklasik ortak KL 0,15'i asarsa o iterasyonun
kalan adimlari atlanir (`marl.m3_runner.install_kl_stop`; SB3 target_kl kurali). Iterasyon basina atlanan adim sayisi
kaydedilir. Egitim, degerlendirme ve ozet F1'in kendi islevleriyle (`f1_dynamics.train/evaluate/summarize`; betik
degismedi): yalniz egitim kurulumuna kanca takilir. Kontrol: F1'in ayni tohumlu S-esm kayitlari (arsiv).

  --probe  tek iterasyon, durdurma YOK, s201: adim basina KL. Yalniz KL okunur, basarim okunmaz, deneme sayilmaz.
           Ilk guncellemeden sonraki KL (2. adimin kaybi) > 1,5 (durdurma esiginin 10 kati) -> "bu yolla sinanamadi",
           dort tohumluk kosu yapilmaz.
  --run    sonda gectiyse: 4 tohum, F1 dinamik kaydi + egitim/dogrulama degerlendirmesi, durdurma 0,15.
  --read   F1 Tablo 1 etiketi (f1_lib.classify) + ilk iterasyon KL'si + atlanan adim payi; F1 kontroluyle yan yana.
           `--register`: deneme kaydina (trials.jsonl) tek betimsel satir (AD7 x 2020), bir kez.

  venv-marl/Scripts/python scripts/marl/f3_ad7.py --probe
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import sys
import time

import f1_dynamics as F  # noqa: E402  (ortam degiskenleri, sys.path, os.chdir(ROOT))
import numpy as np  # noqa: E402

import f0_lib as L0  # noqa: E402
import f1_lib as L1  # noqa: E402
import f3_lib as L3  # noqa: E402

STOP, TARGET, PROBE_LIMIT = 0.15, 0.10, 1.5
ARM, SEEDS, PROBE_SEED = 'S-esm', (201, 202, 203, 204), 201
OUT = os.path.join('results', 'phase12_f3', 'ad7')
F1_ARCHIVE = os.path.join('docs', 'development', 'measurements', 'phase12-f1')
TRIALS = os.path.join('docs', 'development', 'measurements', 'phase12-f3', 'trials.jsonl')
CFG = {'arm': ARM, 'kl_stop': STOP, 'kl_target': TARGET, 'ckpt': 'final'}
_STATE: dict = {'kl_stop': None, 'record': False, 'exp': None, 'rec': None}


def _kl_recorder():
    from benchmarl.experiment.callback import Callback

    class KLRecorder(Callback):
        """Pasif: her iterasyonun adim basina kl_approx ve kirpma orani (RNG kullanmaz)."""

        def __init__(self):
            super().__init__()
            self.iters = []

        def on_train_end(self, td, group):
            row = {}
            for k in ('kl_approx', 'clip_fraction', 'kl_skipped'):
                if k in td.keys():
                    row[k] = [float(x) for x in td[k].detach().float().cpu().reshape(td.batch_size[0], -1).mean(dim=1)]
            self.iters.append(row)

    return KLRecorder()


def _install() -> None:
    """f1_dynamics.train'in kurdugu EGITIM deneyine kanca takar (kontrol noktali kurulum); degerlendirme kurulumu aynen."""
    from marl import m3_runner as M

    if getattr(M.build_experiment, '_f3_ad7', False):
        return
    orig = M.build_experiment

    def patched(*a, **k):
        exp = orig(*a, **k)
        if k.get('checkpoints'):
            if _STATE['kl_stop'] is not None:
                M.install_kl_stop(exp, _STATE['kl_stop'])
            if _STATE['record']:
                rec = _kl_recorder()
                rec.experiment = exp
                exp.callbacks.append(rec)
                _STATE['rec'] = rec
            _STATE['exp'] = exp
        return exp

    patched._f3_ad7 = True
    M.build_experiment = patched


def probe(device: str) -> dict:
    _install()
    _STATE.update(kl_stop=None, record=True)
    run = os.path.join(OUT, 'probe', ARM, f's{PROBE_SEED}')
    t0 = time.time()
    F.train(run, ARM, PROBE_SEED, F.FPB, 1, device)                # tek iterasyon (6000 kare), kontrol noktasi 1
    it1 = _STATE['rec'].iters[0]
    kl = it1['kl_approx']
    res = {'arm': ARM, 'seed': PROBE_SEED, 'fold': L1.FOLD, 'device': device, 'kl_per_step_iter1': kl,
           'clip_per_step_iter1': it1.get('clip_fraction'), 'kl_after_first_update': kl[1] if len(kl) > 1 else None,
           'limit': PROBE_LIMIT, 'stop': STOP, 'target': TARGET,
           'passed': bool(len(kl) > 1 and kl[1] <= PROBE_LIMIT), 'performance_read': False,
           'seconds': round(time.time() - t0, 1)}
    res['decision'] = ('dort tohumluk teshis kosulur' if res['passed']
                       else 'bu yolla sinanamadi (ilk guncelleme durdurma esiginin 10 katini asiyor)')
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, 'probe.json'), 'w', encoding='utf-8') as fh:
        json.dump(res, fh, indent=1)
    return res


def run(device: str) -> None:
    with open(os.path.join(OUT, 'probe.json'), encoding='utf-8') as fh:
        if not json.load(fh)['passed']:
            raise SystemExit("on sonda gecmedi: AD7 'bu yolla sinanamadi'; dort tohumluk kosu yapilmaz (F2 §2.3)")
    _install()
    _STATE.update(kl_stop=STOP, record=True)
    for seed in SEEDS:
        d = os.path.join(OUT, ARM, f's{seed}')
        if not (os.path.exists(os.path.join(d, 'train.json')) and os.path.exists(os.path.join(d, 'policy.pt'))):
            rec = F.train(d, ARM, seed, F.FRAMES, F.N_CKPT, device)
            st = _STATE['exp'].kl_stop_state
            with open(os.path.join(d, 'kl_stop.json'), 'w', encoding='utf-8') as fh:
                json.dump({'stop': STOP, 'target': TARGET, 'per_iter': st['per_iter'], 'skips': st['skips'],
                           'kl_at_stop': st['kl_at_stop'], 'kl_per_step': _STATE['rec'].iters}, fh)
            print(f"egitim {ARM} s{seed}: {rec['wall_seconds']} sn, atlanan adim payi "
                  f"{sum(st['skips']) / (st['per_iter'] * len(st['skips'])):.3f}", flush=True)
        F.evaluate(d, ('train', 'val'))
        F.summarize(d)


def _label(summaries: list) -> dict:
    d = {w: L0.paired([s['final'][w]['sr'] - s['init'][w]['sr'] for s in summaries]) for w in ('train', 'val')}
    return {'label': L1.classify(d['train'], d['val']), 'train_final_minus_init': d['train'],
            'val_final_minus_init': d['val']}


def read() -> dict:
    ad7 = {s: json.load(open(os.path.join(OUT, ARM, f's{s}', 'summary.json'), encoding='utf-8')) for s in SEEDS}
    ctl = {s: json.load(open(os.path.join(F1_ARCHIVE, ARM, f's{s}', 'summary.json'), encoding='utf-8')) for s in SEEDS}
    ks = {s: json.load(open(os.path.join(OUT, ARM, f's{s}', 'kl_stop.json'), encoding='utf-8')) for s in SEEDS}
    skip_share = {s: sum(k['skips']) / (k['per_iter'] * len(k['skips'])) for s, k in ks.items()}
    first_kl = {s: ks[s]['kl_per_step'][0].get('kl_approx') for s in SEEDS}
    out = {'rule': 'F2 §2.3 AD7: betimsel, aile disi; etiket C disinda ise M9 a yalniz betimsel kol', 'arm': ARM,
           'seeds': list(SEEDS), 'ad7': _label(list(ad7.values())), 'control_f1': _label(list(ctl.values())),
           'skip_share': skip_share, 'first_iter_kl_per_step': first_kl,
           'opt_flags_ad7': {s: ad7[s].get('opt_flags') for s in SEEDS}, 'test_read': False}
    with open(os.path.join(OUT, 'ad7_reading.json'), 'w', encoding='utf-8') as fh:
        json.dump(out, fh, indent=1)
    return out


def register() -> str:
    """Deneme kaydi satiri (F2 §3: betimsel satirlar da N'e girer): AD7 x 2020, son nokta, 4 tohum. Bir kez."""
    have = []
    if os.path.exists(TRIALS):
        with open(TRIALS, encoding='utf-8') as fh:
            have = [json.loads(x) for x in fh if x.strip()]
    if any(r['config'] == 'AD7' and r['fold'] == L1.FOLD for r in have):
        return 'AD7 satiri zaten var, eklenmedi'
    sm, R, rf = [], [], []
    for s in SEEDS:
        d = os.path.join(OUT, ARM, f's{s}')
        sm.append(json.load(open(os.path.join(d, 'summary.json'), encoding='utf-8')))
        tr = json.load(open(os.path.join(d, 'train.json'), encoding='utf-8'))
        with np.load(os.path.join(d, 'eval', tr['checkpoints'][-1]['file'].replace('.pt', '_val.npz'))) as z:
            R.append(z['R'])
            rf.append(z['rf'])
    p = os.path.join(OUT, f'series_AD7_{L3.FOLDS[L1.FOLD]["year"]}.npz')
    np.savez(p, units=np.asarray([f's{s}' for s in SEEDS]), R=np.stack(R), rf=np.stack(rf))
    import hashlib
    with open(p, 'rb') as fh:
        sha = hashlib.sha256(fh.read()).hexdigest()
    row = L3.trial_row('AD7', CFG, L1.FOLD, [f's{s}' for s in SEEDS], [x['final']['val']['sr'] for x in sm],
                       [x['final']['val']['sr_0bps'] for x in sm], 'betimsel', p.replace('\\', '/'), sha, True)
    row.update({'overlap': [], 'same_as': None})
    with open(TRIALS, 'a', encoding='utf-8') as fh:
        fh.write(json.dumps(row, ensure_ascii=False) + '\n')
    return '1 satir eklendi (AD7)'


def main() -> None:
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument('--probe', action='store_true')
    g.add_argument('--run', action='store_true')
    g.add_argument('--read', action='store_true')
    ap.add_argument('--train-device', default='cuda')
    ap.add_argument('--register', action='store_true', help='--read ile: deneme kaydina AD7 satiri')
    a = ap.parse_args()
    if a.probe:
        r = probe(a.train_device)
        print('ilk guncellemeden sonraki KL', r['kl_after_first_update'], '| sinir', PROBE_LIMIT, '|', r['decision'])
    elif a.run:
        run(a.train_device)
    else:
        r = read()
        print('AD7', r['ad7']['label'], '| F1 kontrol', r['control_f1']['label'], '| atlanan pay', r['skip_share'])
        if a.register:
            print('deneme kaydi:', register())


if __name__ == '__main__':
    sys.exit(main())
