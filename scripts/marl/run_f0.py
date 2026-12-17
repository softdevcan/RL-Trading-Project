"""Faz 12 F0 orkestratoru: tek komut, kaldigi yerden surer, paralel, sonunda birlestirir. YALNIZ venv-marl ile calistir.

Ev makinesi (bes kat + 2026):
  venv-marl/Scripts/python scripts/marl/run_f0.py --runs-root results/marl_m8 --out-dir results/phase12_f0 --workers 6
Once duman testi (bir kol, bir tohum, yalniz dogrulama; ~15 sn):
  venv-marl/Scripts/python scripts/marl/run_f0.py --runs-root results/marl_m8 --out-dir results/phase12_f0_smoke --smoke
Yalniz birlestirme:
  venv-marl/Scripts/python scripts/marl/run_f0.py --out-dir results/phase12_f0 --merge-only

Is birimi (kat, kol): `f0_untrained_reference.py` ayri surecte; tohum dosyasi varsa atlanir (kaldigi yerden). Gunlukler
`<out-dir>/logs/`. Birlestirme `<out-dir>/f0_summary.json` (kat x kol ozeti + egitimsiz kol farklari + saglik + kaynak).
TEST OKUNMAZ: pencere bekcisi f0_lib.window_rows. Sonuc, isareti ne olursa olsun sinirlilik beyanina girer (plan §2).
"""
from __future__ import annotations

import argparse
import json
import os
import platform
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)
sys.path.insert(0, HERE)

import f0_lib as L  # noqa: E402

ARMS = ('M-none', 'null', 'S-esm', 'S-agr', 'M-gat', 'M-self')
FOLDS = ('2021', '2022', '2023', '2024', '2025', '2026')


def env_check() -> list[str]:
    """Kurulum denetimi (denetim U2): eksik paket ya da veri varsa calismadan once soyler."""
    problems = []
    for mod in ('numpy', 'torch', 'torchrl', 'benchmarl', 'pettingzoo'):
        try:
            __import__(mod)
        except Exception as exc:  # noqa: BLE001
            problems.append(f"paket yok: {mod} ({exc.__class__.__name__})")
    if not os.path.exists(os.path.join(ROOT, 'data', 'marl', 'panel_m8.npz')):
        problems.append("veri yok: data/marl/panel_m8.npz")
    return problems


def find_roots(runs_root: str | None, archive: str | None) -> list[str]:
    roots = []
    if runs_root:
        for f in FOLDS:
            d = os.path.join(runs_root, f)
            if os.path.isdir(d) and any(os.path.isdir(os.path.join(d, a)) for a in ARMS):
                roots.append(d)
    if archive and os.path.isdir(archive):
        roots.append(archive)
    return roots


def git_head() -> str:
    try:
        return subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    except Exception:  # noqa: BLE001
        return ''


def run_job(root: str, arm: str, out_dir: str, extra: list[str]) -> tuple[str, str, int, float]:
    log_dir = os.path.join(out_dir, 'logs')
    os.makedirs(log_dir, exist_ok=True)
    fold_name = os.path.basename(os.path.normpath(root))
    tag = f"{fold_name}_{arm}"
    t0 = time.time()
    with open(os.path.join(log_dir, f'{tag}.log'), 'a', encoding='utf-8') as log:
        cmd = [sys.executable, os.path.join(HERE, 'f0_untrained_reference.py'), '--root', root, '--arm', arm,
               '--out-dir', out_dir, *extra]
        log.write(f"\n# {time.strftime('%Y-%m-%d %H:%M:%S')} {' '.join(cmd)}\n")
        log.flush()
        rc = subprocess.run(cmd, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT).returncode
    return tag, arm, rc, time.time() - t0


def merge(out_dir: str) -> dict:
    recs, bad = [], []
    for dirpath, _, files in os.walk(out_dir):
        for fn in files:
            if fn.endswith('.json') and fn.startswith('s') and os.path.basename(os.path.dirname(dirpath)) in FOLDS:
                p = os.path.join(dirpath, fn)
                try:
                    with open(p, encoding='utf-8') as fh:
                        recs.append(json.load(fh))
                except Exception as exc:  # noqa: BLE001
                    bad.append(f"{p}: {exc}")
    summary = L.aggregate(recs)
    errs = [r.get('reproduction_error_val_sr') for r in recs if r.get('reproduction_error_val_sr') is not None]
    summary['health'] = {
        'n_policies': len(recs), 'unreadable': bad,
        'per_fold_arm': {f: {a: sum(1 for r in recs if str(r['fold']) == f and r['arm'] == a) for a in ARMS}
                         for f in sorted({str(r['fold']) for r in recs})},
        'max_reproduction_error_val_sr': max(errs) if errs else None,
        'test_read': False,
    }
    summary['provenance'] = {'git_head': git_head(), 'machine': platform.machine(), 'python': sys.version.split()[0],
                             'created': time.strftime('%Y-%m-%d %H:%M:%S'),
                             'script_sha256': {fn: L_sha(os.path.join(HERE, fn))
                                               for fn in ('f0_lib.py', 'f0_untrained_reference.py', 'run_f0.py')}}
    summary['note'] = ("Egitim etkisi final - init ile okunur (secilen = 10 noktanin en iyisi, yukari yanli). Tohumlar ayni "
                       "piyasa yolunu paylasir; p yalniz tohum gurultusunu gorur. Dogrulama yili onceki katin test yilidir "
                       "(wf-v1): betimsel. Test pencereleri OKUNMADI.")
    with open(os.path.join(out_dir, 'f0_summary.json'), 'w', encoding='utf-8') as fh:
        json.dump(summary, fh, indent=1)
    return summary


def L_sha(path: str) -> str:
    import hashlib
    with open(path, 'rb') as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def print_table(summary: dict) -> None:
    for f, fo in summary['folds'].items():
        print(f"\n== kat {f}")
        for a, m in fo['arms'].items():
            def g(k):
                v = m.get(k)
                return '   -  ' if v is None else f"{v:+.3f}"
            fm = m.get('train.final_minus_init.sr') or m.get('train.selected_minus_init.sr') or {}
            print(f"  {a:7s} egitim SR init {g('train.init.sr')} sec {g('train.selected.sr')} son {g('train.final.sr')} | "
                  f"dogr. init {g('val.init.sr')} sec {g('val.selected.sr')} son {g('val.final.sr')} | "
                  f"egitim(son-init) {fm.get('mean', float('nan')):+.3f}+-{(fm.get('se_seed') or float('nan')):.3f}")
        for k, v in fo['untrained_contrasts'].items():
            print(f"  egitimsiz {k}: {v['mean']:+.3f} +- {(v['se_seed'] or float('nan')):.3f} (n {v['n']})")
    print('\nsaglik', json.dumps(summary['health'], ensure_ascii=False))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument('--runs-root', default=os.path.join('results', 'marl_m8'))
    ap.add_argument('--archive', default='', help='ek: dondurulmus arsiv (or. data/marl/frozen/m8-2026)')
    ap.add_argument('--out-dir', required=True)
    ap.add_argument('--workers', type=int, default=3, help='surec basina ~1-2 GB bellek; paralel baska is varken dusur')
    ap.add_argument('--arms', default=','.join(ARMS))
    ap.add_argument('--smoke', action='store_true', help='bir kol, bir tohum, yalniz dogrulama')
    ap.add_argument('--merge-only', action='store_true')
    a = ap.parse_args()
    os.chdir(ROOT)
    if not a.merge_only:
        problems = env_check()
        if problems:
            print('KURULUM SORUNU:\n  ' + '\n  '.join(problems))
            sys.exit(2)
        roots = find_roots(a.runs_root, a.archive or None)
        if not roots:
            print(f"kat dizini bulunamadi: {a.runs_root} {a.archive}")
            sys.exit(2)
        arms = [x for x in a.arms.split(',') if x in ARMS]
        extra: list[str] = []
        if a.smoke:
            roots, arms = roots[:1], arms[:1]
            first_seed = sorted(os.listdir(os.path.join(roots[0], arms[0])))[0]
            extra = ['--seeds', first_seed, '--windows', 'val']
        jobs = [(r, arm) for r in roots for arm in arms]
        print(f"{len(jobs)} is ({len(roots)} kat x {len(arms)} kol), {a.workers} paralel; cikti {a.out_dir}", flush=True)
        t0 = time.time()
        failed = []
        with ThreadPoolExecutor(max_workers=max(1, a.workers)) as ex:
            futs = [ex.submit(run_job, r, arm, a.out_dir, extra) for r, arm in jobs]
            for fu in as_completed(futs):
                tag, arm, rc, sec = fu.result()
                print(f"  {'tamam' if rc == 0 else 'HATA'} {tag} ({sec:.0f} sn)", flush=True)
                if rc != 0:
                    failed.append(tag)
        print(f"bitti {time.time() - t0:.0f} sn; basarisiz: {failed or 'yok'} (gunlukler {os.path.join(a.out_dir, 'logs')})")
    summary = merge(a.out_dir)
    print_table(summary)


if __name__ == '__main__':
    main()
