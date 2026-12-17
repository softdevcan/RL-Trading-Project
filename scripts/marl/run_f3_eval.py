"""Faz 12 F3 degerlendirmesi: adaylarin gunluk serileri, iki katta (F2 §3, v0.4). ANA venv (sim_ledger + FrozenPolicy).

OKUMA YOK: bu betik Sharpe ya da fark yazdirmaz. Seriler `results/phase12_f3/eval/<kat>/<kol>/<yapilandirma>/<birim>.npz`
dosyalarina yazilir; okuma `read_f3.py`'dedir (F2 §3 sira: okuyucu ve prior once commit'lenir, kosu temiz agactan).
Tek istisna `--parity` (kosu oncesi denetim): yalniz ZATEN kayitli degerleri (F0 arsivi, M8 boyut olcumu) yeniden uretir
ve eslesme sayisini yazar.

Isler (kat x yapilandirma x birim x pencere; f3_lib.CONFIGS):
  family    AD1, AD2, AD3, AD4, AD6a, AD6b: egitim + dogrulama + kendi sabit portfoyu; AD5: dogrulama (sabiti AD1'inki)
  grid      i10..i100 (M8 10 noktali izgara): dogrulama (M8 secim kurali capraz yari; AD3 uye serileri)
  untrained U (egitimsiz, eta 1): egitim + dogrulama; AD5U (egitimsize AD5): dogrulama
  null      bos kol s213-224, yalniz 2021: AD1-AD5 dogrulama (betimsel replikasyon)
Pencere bekcisi `f3_lib`: panel kat sinirinda kesilir (ic kat 2019-12-31, 2021 kati 2020-12-31), yalniz 'train'/'val',
kosu dizininin egitim penceresi ve maliyeti katla ayni olmali.

  python scripts/marl/run_f3_eval.py --parity
  python scripts/marl/run_f3_eval.py --jobs family,grid,untrained,null --workers 6
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed

os.environ.setdefault('OMP_NUM_THREADS', '1')
os.environ.setdefault('MKL_NUM_THREADS', '1')
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)

import numpy as np  # noqa: E402

import f3_lib as L  # noqa: E402

PANEL = os.path.join('data', 'marl', 'panel_m8.npz')
OUT = os.path.join('results', 'phase12_f3', 'eval')
F0_ARCHIVE = os.path.join('docs', 'development', 'measurements', 'phase12-f0', 'f0_policies.json')
SIZING_RUNS = (os.path.join('results', 'marl_m8_noise', 's101'), os.path.join('results', 'phase12_f3', 'train', 'parity', 's101'))
GROUPS = ('family', 'grid', 'untrained', 'null')


def config_of(name: str) -> L.Config:
    if name in L.CONFIGS:
        return L.CONFIGS[name]
    if name in L.GRID:
        return L.Config(ckpt=name)
    if name == 'U':
        return L.Config(ckpt='init')
    if name == 'AD5U':
        return L.Config(ckpt='init', eta=0.25)
    raise ValueError(f"bilinmeyen yapilandirma: {name}")


def job_list(groups) -> list[dict]:
    bad = set(groups) - set(GROUPS)
    if bad:
        raise L.WindowGuardError(f"bilinmeyen is grubu: {sorted(bad)}")
    jobs = []

    def add(fold, arm, name, windows, static):
        for u in L.units(config_of(name), arm=arm):
            jobs.append({'fold': fold, 'arm': arm, 'name': name, 'unit': list(u), 'windows': list(windows),
                         'static': static})
    for fold in L.FOLDS:
        if 'family' in groups:
            for n in ('AD1', 'AD2', 'AD3', 'AD4', 'AD6a', 'AD6b'):
                add(fold, 'M-none', n, L.WINDOWS, True)
            add(fold, 'M-none', 'AD5', ('val',), False)
        if 'grid' in groups:
            for n in L.GRID:
                add(fold, 'M-none', n, ('val',), False)
        if 'untrained' in groups:
            add(fold, 'M-none', 'U', L.WINDOWS, False)
            add(fold, 'M-none', 'AD5U', ('val',), False)
        if 'null' in groups and fold == L.CHECK_FOLD:
            for n in ('AD1', 'AD2', 'AD3', 'AD4', 'AD5'):
                add(fold, 'null', n, ('val',), False)
    return jobs


def out_path(job: dict) -> str:
    return os.path.join(OUT, job['fold'], job['arm'], job['name'], L.unit_id(tuple(job['unit'])) + '.npz')


def _sha(path: str) -> str:
    with open(path, 'rb') as fh:
        return hashlib.sha256(fh.read()).hexdigest()


_MK: dict = {}


def market(fold: str):
    """(Market, satirlar, kesilmis panel, tam panel SHA'si); surec basina bir kez."""
    if fold not in _MK:
        from marl import panel as PN
        from marl import sim_ledger as SL

        arrays = PN.load_npz(PANEL)
        rows = L.fold_rows(arrays['dates'], fold)
        cut = L.truncate_panel(arrays, rows['limit'])
        _MK[fold] = (SL.Market(cut), rows, cut, arrays.get('sha256'))
    return _MK[fold]


def unit_dirs(job: dict, cfg: L.Config) -> list[str]:
    arm = 'untrained' if cfg.ckpt == 'init' else job['arm']
    return [L.run_dir(job['fold'], cfg.cost, s, arm=arm) for s in job['unit']]


def job_config(job: dict) -> L.Config:
    """Birlesim (O4) isi yapilandirmasini is kaydinda tasir; digerleri adindan."""
    return L.Config(**job['cfg']) if job.get('cfg') else config_of(job['name'])


def combo_jobs(reading_path: str) -> list[dict]:
    """O4 birlesimi: okuma dosyasindaki `combination_config`, iki katta egitim + dogrulama + kendi sabit portfoyu."""
    with open(reading_path, encoding='utf-8') as fh:
        rd = json.load(fh)['reading']
    cfg = rd.get('combination_config')
    if not cfg:
        raise ValueError("okuma dosyasinda birlesim yok (durum O4 ve birlesim gerekli)")
    c = L.Config(**cfg)
    return [{'fold': f, 'arm': 'M-none', 'name': 'COMBO', 'unit': list(u), 'windows': list(L.WINDOWS), 'static': True,
             'cfg': c.to_dict()} for f in L.FOLDS for u in L.units(c)]


def run_job(job: dict, force_wrappers: bool = False) -> dict:
    import f1_lib

    t0 = time.time()
    mk, rows, cut, _ = market(job['fold'])
    cfg = job_config(job)
    dirs = unit_dirs(job, cfg)
    files = {}
    for d in dirs:
        with open(os.path.join(d, 'meta.json'), encoding='utf-8') as fh:
            L.check_run_meta(json.load(fh), rows, cfg.cost)
        for f in L.ckpt_files(cfg.ckpt):
            files[f"{d}/{f}".replace('\\', '/')] = _sha(os.path.join(d, f))
    strat = L.build_strategy(cfg, dirs, force_wrappers=force_wrappers)
    out = {}
    for w in job['windows']:
        r = L.run_window(mk, strat, L.window(rows, job['fold'], w))
        out.update({f'{w}_{k}': v for k, v in r.items()})
    if job['static']:
        u = L.static_u(out['train_w_mean'])
        s, e = L.window(rows, job['fold'], 'val')
        st = f1_lib.static_series(cut, s, e, u)
        out.update({'static_u': u, 'static_val_R': st['R'], 'static_val_X': st['X'],
                    'static_val_turnover': st['turnover']})
    return {'arrays': out, 'policy_files': files, 'seconds': round(time.time() - t0, 1)}


def work(job: dict) -> dict:
    path = out_path(job)
    if os.path.exists(path):
        return {'job': job, 'status': 'var', 'file': path.replace('\\', '/'), 'sha256': _sha(path)}
    r = run_job(job)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + '.tmp.npz'
    np.savez(tmp, **r['arrays'])
    os.replace(tmp, path)
    return {'job': job, 'status': 'yazildi', 'file': path.replace('\\', '/'), 'sha256': _sha(path),
            'policy_files': r['policy_files'], 'seconds': r['seconds']}


# Degerlendirmenin ithal ettigi BUTUN proje modulleri (bir isin sys.modules dokumuyle cikarildi, 2026-12-17): defter,
# politika, gozlem, emir, panel ve F0/F1/F3 kutuphaneleri. Biri degisirse eslik yeniden kosulur (okuyucu SHA'lari karsilastirir).
CODE = ('scripts/marl/f3_lib.py', 'scripts/marl/run_f3_eval.py', 'scripts/marl/f0_lib.py', 'scripts/marl/f1_lib.py',
        'marl/__init__.py', 'marl/accounting.py', 'marl/frozen_policy.py', 'marl/obs_spec.py', 'marl/orders.py',
        'marl/panel.py', 'marl/rule_baselines.py', 'marl/sim_ledger.py', 'marl/weights.py')


def code_shas() -> dict:
    """Degerlendirmeyi ureten kodun SHA'lari; okuyucu kendi kopyasiyla karsilastirir (Fable F3 kapisi, zorunlu 4)."""
    return {fn: _sha(os.path.join(ROOT, *fn.split('/'))) for fn in CODE}


def git_state() -> dict:
    head = subprocess.run(['git', 'rev-parse', 'HEAD'], capture_output=True, text=True).stdout.strip()
    por = subprocess.run(['git', 'status', '--porcelain'], capture_output=True, text=True).stdout.strip()
    return {'commit': head, 'clean': por == '', 'code_sha256': code_shas()}


# ------------------------------------------------------------------------------------------------ kosu oncesi esitlik

def parity() -> dict:
    """(a) AD1 kimlik sarmalayicilariyla (eta 1 + tek uyeli ortalama) 2021 katinda F0 'final' degerleri; (b) egitimsiz U
    ayni sarmalayicilarla F0 'init'; (c) ic kat: M8 boyut olcumu s101'in 10 noktasinin kayitli 2019 Sharpe'i (iki dizin).
    Hepsi BIT-ES (==) istenir; okunan her deger zaten arsivde."""
    with open(F0_ARCHIVE, encoding='utf-8') as fh:
        f0 = {r['seed']: r for r in json.load(fh) if str(r['fold']) == '2021' and r['arm'] == 'M-none'}
    res = {'a_ad1_vs_f0_final': [], 'b_untrained_vs_f0_init': [], 'c_inner_sizing_2019': []}
    for name, point, key in (('AD1', 'final', 'a_ad1_vs_f0_final'), ('U', 'init', 'b_untrained_vs_f0_init')):
        for s in L.UNIT_SEEDS:
            job = {'fold': '2021', 'arm': 'M-none', 'name': name, 'unit': [s], 'windows': list(L.WINDOWS), 'static': False}
            r = run_job(job, force_wrappers=True)['arrays']
            for w in L.WINDOWS:
                ref = f0[f's{s}']['points'][point][w]
                got = {'sr': L.sharpe_exact(r[f'{w}_R'], r[f'{w}_X'], r[f'{w}_turnover']),
                       'sr_0bps': L.sharpe_exact(r[f'{w}_R'], r[f'{w}_X'], r[f'{w}_turnover'], bps=0.0),
                       'n_days': int(r[f'{w}_R'].size)}
                res[key].append({'seed': s, 'window': w, 'equal': all(got[k] == ref[k] for k in got),
                                 'max_abs': max(abs(got[k] - ref[k]) for k in ('sr', 'sr_0bps'))})
    mk, rows, _, _ = market('inner')
    with open(os.path.join(SIZING_RUNS[0], 'eval', 'fold_eval.json'), encoding='utf-8') as fh:
        fe = json.load(fh)                       # yalniz 'rows' ve 'validation' (2019) kullanilir
    if [int(x) for x in fe['rows']['val']] != list(rows['val']):
        raise L.WindowGuardError(f"boyut olcumu dogrulama satirlari {fe['rows']['val']} != ic kat {rows['val']}")
    for d in SIZING_RUNS:
        with open(os.path.join(d, 'meta.json'), encoding='utf-8') as fh:
            L.check_run_meta(json.load(fh), rows, 20)
        for v in fe['validation']:
            strat = L.build_strategy(L.Config(ckpt=f"i{int(v['iter'])}"), [d], force_wrappers=True)
            r = L.run_window(mk, strat, L.window(rows, 'inner', 'val'))
            got = L.sharpe_exact(r['R'], r['X'], r['turnover'])
            res['c_inner_sizing_2019'].append({'dir': d.replace('\\', '/'), 'iter': int(v['iter']),
                                               'equal': got == v['metric'], 'max_abs': abs(got - v['metric'])})
    summ = {k: {'n': len(v), 'n_equal': sum(x['equal'] for x in v), 'max_abs': max(x['max_abs'] for x in v)}
            for k, v in res.items()}
    return {'summary': summ, 'ok': all(s['n'] > 0 and s['n_equal'] == s['n'] for s in summ.values()), 'detail': res,
            **git_state()}


def manifest(results: list) -> dict:
    path = os.path.join(OUT, 'eval_manifest.json')
    old = {}
    if os.path.exists(path):
        with open(path, encoding='utf-8') as fh:
            old = {e['file']: e for e in json.load(fh).get('files', [])}
    for r in results:
        e = old.get(r['file'], {})
        e.update({k: r[k] for k in ('file', 'sha256', 'job') if k in r})
        if r['status'] == 'yazildi':
            e.update({'policy_files': r['policy_files'], 'seconds': r['seconds'], **git_state()})
        old[r['file']] = e
    _, _, _, sha = market('inner')
    rows = {f: {k: (list(v) if isinstance(v, tuple) else v) for k, v in market(f)[1].items()} for f in L.FOLDS}
    m = {'panel_sha256': sha, 'fold_rows': rows, 'limits': {f: L.FOLDS[f]['limit'] for f in L.FOLDS},
         'files': sorted(old.values(), key=lambda e: e['file'])}
    os.makedirs(OUT, exist_ok=True)
    with open(path + '.tmp', 'w', encoding='utf-8') as fh:
        json.dump(m, fh, indent=1)
    os.replace(path + '.tmp', path)
    return m


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument('--parity', action='store_true')
    ap.add_argument('--combo', action='store_true', help='O4 birlesimi (results/phase12_f3/f3_reading.json)')
    ap.add_argument('--jobs', default='family,grid,untrained,null')
    ap.add_argument('--workers', type=int, default=4)
    ap.add_argument('--dry-run', action='store_true')
    a = ap.parse_args()
    if a.parity:
        t0 = time.time()
        p = parity()
        os.makedirs(OUT, exist_ok=True)
        with open(os.path.join(OUT, 'parity.json'), 'w', encoding='utf-8') as fh:
            json.dump(p, fh, indent=1)
        for k, v in p['summary'].items():
            print(f"{k}: {v['n_equal']}/{v['n']} bit-es, en buyuk fark {v['max_abs']:.3g}")
        print('ESITLIK', 'GECTI' if p['ok'] else 'GECMEDI', f"({time.time() - t0:.0f} sn; commit {p['commit'][:7]}, temiz {p['clean']})")
        sys.exit(0 if p['ok'] else 3)
    jobs = (combo_jobs(os.path.join('results', 'phase12_f3', 'f3_reading.json')) if a.combo
            else job_list([g for g in a.jobs.split(',') if g]))
    jobs.sort(key=lambda j: -len(j['unit']) * len(L.ckpt_files(job_config(j).ckpt))
              * (7 if 'train' in j['windows'] else 1))       # agir isler once (egitim penceresi ~6,4 kat uzun)
    print(f"{len(jobs)} is, {a.workers} paralel", flush=True)
    if a.dry_run:
        from collections import Counter
        print(Counter((j['fold'], j['arm'], j['name']) for j in jobs))
        return
    results, t0 = [], time.time()
    with ProcessPoolExecutor(max_workers=a.workers) as ex:
        futs = {ex.submit(work, j): j for j in jobs}
        for i, f in enumerate(as_completed(futs), 1):
            r = f.result()
            results.append(r)
            j = r['job']
            print(f"  [{i}/{len(jobs)}] {j['fold']} {j['arm']} {j['name']} {L.unit_id(tuple(j['unit']))} {r['status']}"
                  f" {r.get('seconds', '')}", flush=True)
    m = manifest(results)
    print(f"bitti {time.time() - t0:.0f} sn; manifest {len(m['files'])} dosya")


if __name__ == '__main__':
    main()
