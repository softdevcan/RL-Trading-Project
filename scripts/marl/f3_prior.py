"""Faz 12 F3: onceki denemeler (`prior`) — M9 DSR'inin N'i ve V'si icin (F2 §3 deneme kaydi). ANA venv, yalniz arsiv okur.

Kaynaklar (hepsi 2019 ya da 2020; M8 test yillari OKUNMAZ):
  F0   2021 kati, 2020: 6 kol x {egitimsiz, son nokta}            docs/development/measurements/phase12-f0/f0_policies.json
  F1   2021 kati, 2020: secim izgaralari, kol x 41 nokta           docs/development/measurements/phase12-f1/<kol>/<tohum>/summary.json
  F1b  sonda besli fark stratejileri (ridge, HGB) x {2019, 2020}   docs/development/measurements/phase12-f1/probe.json
  M8   on kayitli yapilandirmalar (5 kol x 2 secim kurali)        YALNIZ SAYI (degerleri test yillarinda; F3 okumaz)
  M8b  boyut olcumu (ic kat, tohum 101-106): 10 nokta x 2019 +    results/marl_m8_noise/s10x/eval/fold_eval.json['validation'],
       secilen noktanin 2020'si                                   docs/development/measurements/phase10-m8/noise_size.json
Ortusme (ayni yapilandirma, farkli tohum): F1 izgarasinin 0. ve 100. noktasi = F0'in egitimsiz / son noktasi (3 kol);
boyut olcumu noktalari = F3 izgarasi (i50 = AD2, i100 = AD1, argmax = M8 secimi). `n_distinct` ortusmeyi bir kez sayar.
N alt sinirdir: M2-M7 gelistirmesi 2019 ve 2020'yi okudu ama tek kayitli kaynakta sayili degil (F2 §3).

  python scripts/marl/f3_prior.py      ->  docs/development/measurements/phase12-f3/prior.json
"""
from __future__ import annotations

import glob
import hashlib
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(ROOT)

import numpy as np  # noqa: E402

MEAS = os.path.join('docs', 'development', 'measurements')
OUT = os.path.join(MEAS, 'phase12-f3', 'prior.json')
F0_ARMS = ('M-none', 'null', 'S-esm', 'S-agr', 'M-gat', 'M-self')
SIZING = [os.path.join('results', 'marl_m8_noise', f's{s}') for s in range(101, 107)]


def _sha(path: str) -> str:
    with open(path, 'rb') as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def _rel(p: str) -> str:
    return p.replace('\\', '/')


def _trial(config: str, window: str, units: list, vals: list, **extra) -> dict:
    v = [x for x in vals if x is not None]
    return {'config': config, 'window': window, 'units': units, 'sr_20bps': vals,
            'mean_sr_20bps': float(np.mean(v)) if v else None, **extra}


def f0() -> dict:
    p = os.path.join(MEAS, 'phase12-f0', 'f0_policies.json')
    with open(p, encoding='utf-8') as fh:
        recs = [r for r in json.load(fh) if str(r['fold']) == '2021']
    trials = []
    for arm in F0_ARMS:
        rr = sorted((r for r in recs if r['arm'] == arm), key=lambda r: r['seed'])
        for pt in ('init', 'final'):
            trials.append(_trial(f'{arm}/{pt}', '2020', [r['seed'] for r in rr],
                                 [r['points'][pt]['val']['sr'] for r in rr]))
    return {'id': 'F0', 'desc': '2021 kati 2020: kol x {egitimsiz, son nokta}', 'file': _rel(p), 'file_sha256': _sha(p),
            'n_trials': len(trials), 'trials': trials}


def f1() -> dict:
    trials, files = [], {}
    for arm in ('M-none', 'S-esm', 'S-agr'):
        paths = sorted(glob.glob(os.path.join(MEAS, 'phase12-f1', arm, 's*', 'summary.json')))
        recs = []
        for p in paths:
            with open(p, encoding='utf-8') as fh:
                recs.append(json.load(fh))
            files[_rel(p)] = _sha(p)
        iters = recs[0]['iters']
        if any(r['iters'] != iters for r in recs):
            raise ValueError(f"{arm}: izgaralar farkli")
        for k, it in enumerate(iters):
            trials.append(_trial(f'{arm}/iter{it}', '2020', [f"s{r['seed']}" if not str(r['seed']).startswith('s')
                                                             else r['seed'] for r in recs],
                                 [r['curve']['val']['sr'][k] for r in recs],
                                 overlaps=('F0 ' + arm + ('/init' if it == 0 else '/final')) if it in (0, 100) else None))
    return {'id': 'F1', 'desc': '2021 kati 2020: secim izgaralari (kol x 41 nokta; M8 10 noktasi bunun alt kumesi)',
            'files': files, 'n_trials': len(trials), 'n_overlap': sum(t['overlaps'] is not None for t in trials),
            'trials': trials}


def probe() -> dict:
    p = os.path.join(MEAS, 'phase12-f1', 'probe.json')
    with open(p, encoding='utf-8') as fh:
        pr = json.load(fh)
    trials = []
    for model, wins in pr['results']['cross_section'].items():
        for w, year in (('inner_2019', '2019'), ('val_2020', '2020')):
            trials.append(_trial(f'F1b/{model}/besli', year, ['-'], [wins[w]['quintile']['net_sr']],
                                 gross_sr=wins[w]['quintile']['gross_sr']))
    return {'id': 'F1b', 'desc': 'gozlem sinyali sondasi: besli fark stratejileri (maliyet sonrasi)', 'file': _rel(p),
            'file_sha256': _sha(p), 'n_trials': len(trials), 'trials': trials}


def m8() -> dict:
    return {'id': 'M8', 'desc': 'M8 on kayitli yapilandirmalari: 5 kol x 2 secim kurali (M8 tasarimi §6.5, N = 10)',
            'n_trials': 10, 'trials': None,
            'note': 'degerleri test yillarinda (2021+); F3 okumaz (plan §4 F). Yalniz sayi.'}


def sizing() -> dict:
    p_ns = os.path.join(MEAS, 'phase10-m8', 'noise_size.json')
    with open(p_ns, encoding='utf-8') as fh:
        ns = json.load(fh)
    files = {_rel(p_ns): _sha(p_ns)}
    per = {}
    for d in SIZING:
        p = os.path.join(d, 'eval', 'fold_eval.json')
        with open(p, encoding='utf-8') as fh:
            val = json.load(fh)['validation']          # yalniz 2019 (ic kat dogrulamasi)
        files[_rel(p)] = _sha(p)
        per[os.path.basename(d)] = {int(v['iter']): v['metric'] for v in val}
    seeds = sorted(per)
    trials = [_trial(f'M-none/i{it}', '2019', seeds, [per[s][it] for s in seeds],
                     overlaps={50: 'F3 AD2', 100: 'F3 AD1'}.get(it, 'F3 izgara'))
              for it in range(10, 101, 10)]
    trials.append(_trial('M-none/M8-secim', '2020', seeds, [ns['per_seed'][s]['test_sharpe_2020'] for s in seeds],
                         overlaps='F3 AD1 <-> M8 secimi satiri (2020)'))
    return {'id': 'M8b', 'desc': 'M8 boyut olcumu (ic kat; tohum 101-106): 10 nokta x 2019 + secilen nokta x 2020',
            'files': files, 'n_trials': len(trials), 'trials': trials,
            'note': 'ayni ic kat ve yapilandirma (M8 tasarimi §3.1-3.2); 2020 bu olcumun test yiliydi'}


def main() -> None:
    src = [f0(), f1(), probe(), m8(), sizing()]
    n_total = sum(s['n_trials'] for s in src)
    n_overlap_f1 = src[1]['n_overlap']
    out = {'protocol': 'phase-12-f2-candidates.md v0.4 §3 (deneme kaydi: prior)', 'sources': src,
           'n_total': n_total, 'n_distinct': n_total - n_overlap_f1,
           'distinct_note': ('F1 izgarasinin 0./100. noktasi F0 ile ayni yapilandirma (kol x nokta) oldugu icin bir kez '
                             'sayildi. Boyut olcumu noktalari F3 izgarasiyla ortusur; F3 satirlari eklenirken o ortusme '
                             'ayrica dusulur.'),
           'lower_bound': ('N alt sinirdir: M2-M7 gelistirmesi 2019 ve 2020\'yi okudu ama tek kayitli kaynakta sayili '
                           'degil. Sonuc metnine: "N alt sinir oldugu icin DSR iyimser yondedir."')}
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, 'w', encoding='utf-8') as fh:
        json.dump(out, fh, indent=1, ensure_ascii=False)
    print({s['id']: s['n_trials'] for s in src}, 'toplam', n_total, 'ayri', out['n_distinct'], '->', _rel(OUT))


if __name__ == '__main__':
    sys.exit(main())
