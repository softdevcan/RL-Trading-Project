"""Faz 12 F3 egitim duzenleyicisi (F2 belgesi phase-12-f2-candidates.md §3, v0.4). YALNIZ venv-marl.

Yalniz EGITIR. Degerlendirme ve okuma YOK: `eval_fold_m8.py` cagrilmaz (test penceresi okunmaz), dogrulama yili okunmaz.
`train_m3.py --checkpoints 10` yalniz egitim penceresini gorur ve politika agirligini yazar (marl/CLAUDE.md).

Isler (yapilandirma M8 §1 referans MAPPO; tek fark egitim maliyeti ve egitim sonu):
  parity : ic kat, tohum 101, 20 bps. M8 boyut olcumunun kosusunu (results/marl_m8_noise/s101) yeniden uretmeli:
           kontrol noktasi params_sha'lari ve son politika SHA'si esit (F2 §3 Sira 2, Fable). Tutmazsa toplu kosu YOK.
  inner  : ic kat (egitim ..2018-12-31), s201-212; 20 bps (ic kat kontrolu) + 40 / 60 bps (AD6a / AD6b)
  f2021  : 2021 kati (egitim ..2019-12-31), s201-212; 40 / 60 bps (AD6a / AD6b; 20 bps kontrolu M8 kosulari)
Cikti results/phase12_f3/train/<kat>/c<bps>/s<tohum>/ (train_m3: ckpt/, policy.pt, meta.json, norm_stats.json, train.json,
run.log). Kaldigi yerden surer: train.json + policy.pt olan kosu atlanir.

  venv-marl/Scripts/python scripts/marl/run_f3_train.py --jobs parity
  venv-marl/Scripts/python scripts/marl/run_f3_train.py --jobs inner,f2021 --workers 3
  venv-marl/Scripts/python scripts/marl/run_f3_train.py --manifest-only
Kosular temiz agactan yapilir (F2 §3 Sira 3); train.json commit ve git durumunu kendisi yazar.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))

PANEL = os.path.join('data', 'marl', 'panel_m8.npz')
FRAMES = 600_000
CHECKPOINTS = 10
LR = '5e-4'
OUT_ROOT = os.path.join('results', 'phase12_f3', 'train')
# Egitim sonlari: ikisi de 2021 katinin egitim penceresi (..2019) icinde. Baska bir tarih bekci tarafindan reddedilir.
TRAIN_END = {'inner': '2018-12-31', '2021': '2019-12-31'}
UNIT_SEEDS = tuple(range(201, 213))
COSTS = {'inner': (20, 40, 60), '2021': (40, 60)}
PARITY = {'fold': 'inner', 'bps': 20, 'seed': 101,
          'reference': os.path.join('results', 'marl_m8_noise', 's101', 'train.json')}


class TrainGuardError(ValueError):
    """Izin verilen egitim pencerelerinin disina cikan is."""


def run_dir(fold: str, bps: int, seed: int) -> str:
    if fold == 'parity':
        return os.path.join(OUT_ROOT, 'parity', f's{seed}')
    return os.path.join(OUT_ROOT, fold, f'c{bps}', f's{seed}')


def train_cmd(fold: str, bps: int, seed: int, out_dir: str, device: str, py: str = sys.executable) -> list:
    """M8 egitim komutu (run_m8.train_cmd / run_noise_m8.train_cmd) ile ayni; yalniz --train-end ve --cost-bps degisir."""
    f = PARITY['fold'] if fold == 'parity' else fold
    if f not in TRAIN_END:
        raise TrainGuardError(f"kat '{fold}' yok; yalniz {tuple(TRAIN_END)}")
    if int(bps) not in (20, 40, 60):
        raise TrainGuardError(f"egitim maliyeti {bps} bps on kayitta yok")
    return [py, 'scripts/marl/train_m3.py', '--panel', PANEL, '--train-end', TRAIN_END[f],
            '--checkpoints', str(CHECKPOINTS), '--frames', str(FRAMES), '--seed', str(int(seed)), '--cost-bps', str(int(bps)),
            '--lr', LR, '--batched-env', '--train-device', device, '--save-dir', out_dir,
            '--out', os.path.join(out_dir, 'train.json')]


def jobs(groups) -> list:
    """(kat, bps, tohum) listesi. 'parity' tek is; 'inner' 36; 'f2021' 24."""
    out = []
    for g in groups:
        if g == 'parity':
            out.append(('parity', PARITY['bps'], PARITY['seed']))
        elif g == 'inner':
            out += [('inner', b, s) for s in UNIT_SEEDS for b in COSTS['inner']]
        elif g == 'f2021':
            out += [('2021', b, s) for s in UNIT_SEEDS for b in COSTS['2021']]
        else:
            raise TrainGuardError(f"is grubu '{g}' yok")
    return out


def done(d: str) -> bool:
    return os.path.exists(os.path.join(d, 'train.json')) and os.path.exists(os.path.join(d, 'policy.pt'))


def run_job(job: tuple, device: str, wait) -> tuple:
    fold, bps, seed = job
    d = run_dir(fold, bps, seed)
    if done(d):
        return job, 0, 0.0, 'var'
    os.makedirs(d, exist_ok=True)
    if wait is not None:
        wait()
    cmd = train_cmd(fold, bps, seed, d, device)
    t0 = time.time()
    with open(os.path.join(d, 'run.log'), 'a', encoding='utf-8') as log:
        log.write(f"\n# {time.strftime('%Y-%m-%d %H:%M:%S')} {' '.join(cmd[1:])}\n")
        log.flush()
        rc = subprocess.run(cmd, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT).returncode
    return job, rc, time.time() - t0, 'kosuldu'


def _load(p: str) -> dict | None:
    if not os.path.exists(p):
        return None
    with open(p, encoding='utf-8') as fh:
        return json.load(fh)


def run_record(fold: str, bps: int, seed: int) -> dict:
    """Bir kosunun kaynak kaydi (yerel yol yok)."""
    d = run_dir(fold, bps, seed)
    t = _load(os.path.join(d, 'train.json'))
    if t is None:
        return {'fold': fold, 'bps': bps, 'seed': seed, 'status': 'yok'}
    porcelain = t.get('git_status_porcelain') or ''
    return {'fold': fold, 'bps': bps, 'seed': seed, 'status': 'tamam' if done(d) else 'eksik',
            'dir': d.replace(os.sep, '/'), 'commit': t.get('commit'), 'clean': porcelain.strip() == '',
            'train_end': (t.get('args') or {}).get('train_end'), 'cost_bps': (t.get('args') or {}).get('cost_bps'),
            'wall_seconds': t.get('wall_seconds'), 'panel_sha256': t.get('panel_sha256'),
            'policy_sha256': t.get('policy_sha256'),
            'params_sha': [c.get('params_sha') for c in (t.get('checkpoints') or [])]}


def parity_check(rec: dict, ref_path: str = PARITY['reference']) -> dict:
    """Ic kat esligi: kontrol noktasi params_sha'lari ve son politika SHA'si M8 boyut olcumu kosusuyla esit mi."""
    ref = _load(ref_path)
    if ref is None:
        return {'ok': False, 'reason': f'referans yok: {ref_path}'}
    ref_p = [c.get('params_sha') for c in (ref.get('checkpoints') or [])]
    got = rec.get('params_sha') or []
    n_match = sum(1 for a, b in zip(ref_p, got) if a == b)
    out = {'n': len(ref_p), 'n_matched': n_match, 'final_policy_match': rec.get('policy_sha256') == ref.get('policy_sha256'),
           'panel_match': rec.get('panel_sha256') == ref.get('panel_sha256'),
           'reference_commit': ref.get('commit'), 'commit': rec.get('commit')}
    out['ok'] = bool(out['n'] == CHECKPOINTS and n_match == out['n'] and out['final_policy_match'] and out['panel_match'])
    return out


def manifest(groups=('parity', 'inner', 'f2021')) -> dict:
    recs = [run_record(f, b, s) for f, b, s in jobs(groups)]
    par = next((r for r in recs if r['fold'] == 'parity'), None)
    commits = sorted({r['commit'] for r in recs if r.get('commit') and r['fold'] != 'parity'})
    out = {'runs': recs, 'n_done': sum(r['status'] == 'tamam' for r in recs), 'n_jobs': len(recs),
           'commits': commits, 'all_clean': all(r.get('clean') for r in recs if r['status'] == 'tamam'),
           'parity': parity_check(par) if par and par['status'] == 'tamam' else {'ok': False, 'reason': 'kosulmadi'},
           'note': ('F3 egitimi (F2 §3). Yalniz egitim penceresi; dogrulama ve test okunmadi. AD6 kosulari egitim '
                    'maliyetiyle egitildi, degerlendirme maliyeti degerlendiricide 20 bps (ve 40 bps duyarlilik).')}
    os.makedirs(OUT_ROOT, exist_ok=True)
    with open(os.path.join(OUT_ROOT, 'train_manifest.json'), 'w', encoding='utf-8') as fh:
        json.dump(out, fh, indent=1)
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument('--jobs', default='parity', help='virgulle: parity, inner, f2021')
    ap.add_argument('--workers', type=int, default=3, help='GPU 8 GB: 3 es zamanli egitim (M8 ile ayni)')
    ap.add_argument('--train-device', default='cuda')
    ap.add_argument('--gpu-busy-pct', type=int, default=80)
    ap.add_argument('--max-wait', type=int, default=12 * 3600)
    ap.add_argument('--manifest-only', action='store_true')
    a = ap.parse_args()
    os.chdir(ROOT)
    groups = [g for g in a.jobs.split(',') if g]
    if not a.manifest_only:
        if not os.path.exists(PANEL):
            raise SystemExit(f'panel yok: {PANEL}')
        todo = jobs(groups)
        if 'parity' not in groups and ('inner' in groups or 'f2021' in groups):
            par = run_record('parity', PARITY['bps'], PARITY['seed'])
            chk = parity_check(par) if par['status'] == 'tamam' else {'ok': False, 'reason': 'kosulmadi'}
            if not chk['ok']:
                raise SystemExit(f'ic kat esligi gecmedi ya da kosulmadi: {chk}. Once --jobs parity.')
        sys.path.insert(0, HERE)
        from run_m4a import wait_gpu  # noqa: E402  (nvidia-smi; GPU doluysa bekler)
        wait = (lambda: wait_gpu(a)) if a.train_device == 'cuda' else None
        print(f"{len(todo)} is, {a.workers} paralel, cihaz {a.train_device}", flush=True)
        t0, failed = time.time(), []
        with ThreadPoolExecutor(max_workers=max(1, a.workers)) as ex:
            for fu in as_completed([ex.submit(run_job, j, a.train_device, wait) for j in todo]):
                job, rc, sec, how = fu.result()
                print(f"  {'tamam' if rc == 0 else 'HATA'} {job} {how} ({sec:.0f} sn)", flush=True)
                if rc != 0:
                    failed.append(job)
        print(f"bitti {time.time() - t0:.0f} sn; basarisiz: {failed or 'yok'}", flush=True)
    m = manifest()
    print(f"manifest: {m['n_done']}/{m['n_jobs']} tamam, commit {m['commits']}, temiz {m['all_clean']}, "
          f"esitlik {m['parity']}", flush=True)
    if 'parity' in groups and not m['parity'].get('ok'):
        sys.exit(3)


if __name__ == '__main__':
    main()
