"""Faz 12 F1 orkestratoru: tek komut, kaldigi yerden surer, paralel, sonunda birlestirir. YALNIZ venv-marl ile calistir.

Ev makinesi (GPU; 2 kol x 4 tohum, kosu basina ~6 dk egitim + ~12 dk CPU egri):
  venv-marl/Scripts/python scripts/marl/run_f1.py --out-dir results/phase12_f1 --workers 3
Once duman testi (2 iterasyon, CPU; boru hattini dener, bilimsel degil):
  venv-marl/Scripts/python scripts/marl/run_f1.py --out-dir results/phase12_f1_smoke --smoke
Yalniz birlestirme:
  venv-marl/Scripts/python scripts/marl/run_f1.py --out-dir results/phase12_f1 --merge-only

Birlestirme `<out-dir>/f1_summary.json`: kol basina egitim ve dogrulama penceresinde (son - ilk) Sharpe'in tohum ozeti ve
ONCEDEN YAZILAN karar tablosundaki satir (`f1_lib.classify`, tasarim phase-12-f1-design.md §3), optimizasyon bayraklari,
secim gurultusu, M8 eslik denetimi. TEST OKUNMAZ (yalniz 2021 kati; bekci f1_lib.fold_rows).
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

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT)
sys.path.insert(0, HERE)

import f0_lib as L0  # noqa: E402
import f1_lib as L1  # noqa: E402
from run_f0 import L_sha, env_check, git_head  # noqa: E402

SEEDS = (201, 202, 203, 204)          # M8 ana tohumlari: F1 kosulari M8 kosularini yeniden uretir (m8_parity)
CONTROL_SEEDS = (201, 202)            # v0.2 (Fable): S-agr yalniz Tablo 2 kontrolu, 2 tohum
F0_ARCHIVE = os.path.join('docs', 'development', 'measurements', 'phase12-f0', 'f0_policies.json')


def health2(recs_by_arm: dict, f0_path: str = F0_ARCHIVE, thr: float = 0.15) -> dict:
    """Tasarim v0.2 saglik 2: ayni politikada F0'in CPU 'ilk' cekilisi - F1 iterasyon 0 (gercek baslangic), pencere basina
    esli fark. change_state (esik 0,15) 'duz' -> F0'in 2021 okumasi baslatma cekilisine duyarsiz; degilse F0'in 2021
    farklari F1'in gercek baslangiciyla yeniden raporlanir. m8_parity tutmazsa sonuc yalniz betimsel."""
    if not os.path.exists(f0_path):
        return {'status': 'f0_arsivi_yok'}
    with open(f0_path, encoding='utf-8') as fh:
        f0 = {(r['arm'], str(r['seed'])): r for r in json.load(fh) if str(r['fold']) == L1.FOLD}
    out: dict = {'thr': thr}
    def _ok(mp):
        return bool(mp) and mp.get('n', 0) > 0 and mp.get('n_matched') == mp.get('n') and mp.get('final_policy_match')
    parity_ok = all(_ok(r.get('m8_parity')) for recs in recs_by_arm.values() for r in recs)
    for w in ('train', 'val'):
        d = []
        for arm, recs in recs_by_arm.items():
            for r in recs:
                f = f0.get((arm, f"s{r['seed']}"))
                a = ((f or {}).get('points', {}).get('init', {}).get(w) or {}).get('sr')
                b = ((r.get('init') or {}).get(w) or {}).get('sr')
                if a is not None and b is not None:
                    d.append(a - b)
        p = L0.paired(d)
        out[w] = {'paired_f0cpu_minus_f1init': p, 'state': L1.change_state(p, thr)}
    out['insensitive'] = all(out[w]['state'] == 'duz' for w in ('train', 'val'))
    out['m8_parity_all'] = parity_ok
    out['reading'] = ('kanit' if parity_ok else 'betimsel (m8_parity tutmadi: iterasyon 0 M8 baslangici sayilmaz)')
    return out


def run_job(arm: str, seed: int, out_dir: str, extra: list[str]) -> tuple[str, int, float]:
    log_dir = os.path.join(out_dir, 'logs')
    os.makedirs(log_dir, exist_ok=True)
    tag = f"{arm}_s{seed}"
    t0 = time.time()
    with open(os.path.join(log_dir, f'{tag}.log'), 'a', encoding='utf-8') as log:
        cmd = [sys.executable, os.path.join(HERE, 'f1_dynamics.py'), '--arm', arm, '--seed', str(seed),
               '--out-dir', out_dir, *extra]
        log.write(f"\n# {time.strftime('%Y-%m-%d %H:%M:%S')} {' '.join(cmd)}\n")
        log.flush()
        rc = subprocess.run(cmd, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT).returncode
    return tag, rc, time.time() - t0


def merge(out_dir: str) -> dict:
    out: dict = {'arms': {}}
    recs_by_arm: dict = {}
    for arm in L1.ARMS:
        recs = []
        d = os.path.join(out_dir, arm)
        if not os.path.isdir(d):
            continue
        for s in sorted(os.listdir(d)):
            p = os.path.join(d, s, 'summary.json')
            if os.path.exists(p):
                with open(p, encoding='utf-8') as fh:
                    recs.append(json.load(fh))
        if not recs:
            continue
        recs_by_arm[arm] = recs
        control = arm in L1.CONTROL_ARMS
        arm_out: dict = {'n_seeds': len(recs), 'seeds': [r['seed'] for r in recs],
                         'role': 'kontrol (yalniz Tablo 2)' if control else 'ana'}
        for w in ('train', 'val'):
            for m in ('sr', 'sr_0bps', 'turnover'):
                diffs = [(r['final'][w] or {}).get(m, None) for r in recs]
                inits = [(r['init'][w] or {}).get(m, None) for r in recs]
                arm_out[f'{w}.final_minus_init.{m}'] = L0.paired(
                    [f - i for f, i in zip(diffs, inits) if f is not None and i is not None])
            arm_out[f'{w}.trend_spearman'] = [r['trend_spearman'][w] for r in recs]
        if not control:
            # v0.2: Tablo 1 IKINCIL (birincil 2021 okumasi F0: read_f0 'same_config_2021'); kural ve esik degismedi
            arm_out['decision_row_secondary'] = L1.classify(arm_out['train.final_minus_init.sr'],
                                                            arm_out['val.final_minus_init.sr'])
            arm_out['turnover_reading'] = {w: L1.turnover_reading(arm_out[f'{w}.final_minus_init.sr'],
                                                                  arm_out[f'{w}.final_minus_init.sr_0bps'])
                                           for w in ('train', 'val')}
            grid = [r['selection_noise'].get('m8_grid10') for r in recs]
            arm_out['selection_reading'] = (L1.selection_reading([g for g in grid if g])
                                            if all(grid) else {'label': 'belirsiz', 'note': 'm8_grid10 eksik'})
        arm_out['opt_flags'] = {str(r['seed']): r['opt_flags'] for r in recs}
        arm_out['budget'] = recs[0].get('budget')
        arm_out['reference'] = {str(r['seed']): r.get('reference') for r in recs}
        arm_out['selection_noise'] = {str(r['seed']): r['selection_noise'] for r in recs}
        arm_out['m8_parity'] = {str(r['seed']): r['m8_parity'] for r in recs}
        out['arms'][arm] = arm_out
    out['health2_init_draw'] = health2(recs_by_arm)
    out['health'] = {'test_read': False, 'fold': L1.FOLD}
    out['provenance'] = {'git_head': git_head(), 'machine': platform.machine(), 'python': sys.version.split()[0],
                         'created': time.strftime('%Y-%m-%d %H:%M:%S'),
                         'script_sha256': {fn: L_sha(os.path.join(HERE, fn))
                                           for fn in ('f0_lib.py', 'f1_lib.py', 'f1_dynamics.py', 'run_f1.py')}}
    out['note'] = ("Karar tablolari kosudan once yazildi (phase-12-f1-design.md §3; v0.2 degisiklikleri F0 sonrasi, §5). "
                   "Tablo 1 ikincil: birincil 2021 okumasi F0. Tohumlar ayni piyasa yolunu paylasir; SE yalniz tohum "
                   "gurultusunu gorur. Dogrulama yili 2020 (2021 kati), betimsel. Test OKUNMADI.")
    with open(os.path.join(out_dir, 'f1_summary.json'), 'w', encoding='utf-8') as fh:
        json.dump(out, fh, indent=1, default=str)
    return out


def print_table(summary: dict) -> None:
    for arm, m in summary['arms'].items():
        def g(k):
            v = m.get(k) or {}
            return f"{(v.get('mean') if v.get('mean') is not None else float('nan')):+.3f}+-{(v.get('se_seed') or float('nan')):.3f}"
        fl = {s: {k: v for k, v in f.items() if k in ('adim_kucuk', 'adim_buyuk', 'doygun') and v}
              for s, f in m['opt_flags'].items()}
        print(f"{arm:7s} n {m['n_seeds']} | egitim(son-ilk) {g('train.final_minus_init.sr')} | "
              f"dogr.(son-ilk) {g('val.final_minus_init.sr')} | Tablo1(ikincil) {m.get('decision_row_secondary', '-')} | "
              f"Tablo3 {(m.get('selection_reading') or {}).get('label', '-')} | bayrak {fl}")
    h = summary.get('health2_init_draw') or {}
    print('saglik 2 (F0 CPU ilk - F1 iterasyon 0):', {w: (h.get(w) or {}).get('state') for w in ('train', 'val')},
          'duyarsiz' if h.get('insensitive') else '', h.get('reading', h.get('status', '')))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument('--out-dir', required=True)
    ap.add_argument('--workers', type=int, default=3, help='GPU 8 GB: 3 es zamanli egitim (M8 ile ayni)')
    ap.add_argument('--arms', default=','.join(L1.ARMS))
    ap.add_argument('--seeds', default=','.join(map(str, SEEDS)))
    ap.add_argument('--smoke', action='store_true', help='bir kol, bir tohum, 2 iterasyon, CPU')
    ap.add_argument('--merge-only', action='store_true')
    a = ap.parse_args()
    os.chdir(ROOT)
    if not a.merge_only:
        problems = env_check()
        if problems:
            print('KURULUM SORUNU:\n  ' + '\n  '.join(problems))
            sys.exit(2)
        arms = [x for x in a.arms.split(',') if x in L1.ARMS]
        seeds = [int(s) for s in a.seeds.split(',') if s]
        extra = ['--smoke'] if a.smoke else []
        jobs = [(arm, s) for s in seeds for arm in arms
                if arm not in L1.CONTROL_ARMS or s in CONTROL_SEEDS]
        if a.smoke:
            jobs = jobs[:1]
        print(f"{len(jobs)} is, {a.workers} paralel; cikti {a.out_dir}", flush=True)
        t0, failed = time.time(), []
        with ThreadPoolExecutor(max_workers=max(1, a.workers)) as ex:
            for fu in as_completed([ex.submit(run_job, arm, s, a.out_dir, extra) for arm, s in jobs]):
                tag, rc, sec = fu.result()
                print(f"  {'tamam' if rc == 0 else 'HATA'} {tag} ({sec:.0f} sn)", flush=True)
                if rc != 0:
                    failed.append(tag)
        print(f"bitti {time.time() - t0:.0f} sn; basarisiz: {failed or 'yok'}")
    print_table(merge(a.out_dir))


if __name__ == '__main__':
    main()
