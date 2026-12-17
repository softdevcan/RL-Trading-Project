"""Faz 12 F5: M9 egitim duzenleyicisi (on kayit docs/development/phase-12-m9-prereg.md §3, §7). YALNIZ venv-marl.

Yalniz EGITIR; degerlendirme ve okuma yok. Yapilandirma M8 ile birebir (`run_m8.train_cmd`); tek fark egitim sonu.

Isler:
  parity : tohum 201 ve 202, egitim sonu 2024-12-31 (M8 2026 kati), M9 kosulariyla ayni aygit ve bayraklar. M8'in kosularini
           (results/marl_m8/2026/M-none/s201, s202) yeniden uretmeli: 10 kontrol noktasinin params_sha'si, son politika SHA'si
           ve panel SHA'si esit. Yalniz SHA karsilastirilir, basarim okunmaz. Tutmazsa M9 kosulari baslamaz (on kayit §7).
  m9     : s201-212, egitim sonu 2026-11-09 (panel_m8'in son satiri), 20 bps gidis-donus.
  m9null : s213-224, ayni yapilandirma (bos kol).
Yapi denetimi (manifest, M9 yolu): her M9 kosusunun args'i, gorev yapilandirmasi ve norm_stats surumu M8 referansiyla
(2026 M-none s201) tohum, pencere ve yol disinda ayni; egitim penceresi ve norm_stats satirlari 59..3363
(2013-08-27..2026-11-09); 10 kontrol noktasi M8 ile ayni iterasyon ve karede, dosyalari var.
Cikti results/phase12_m9/train/<is>/s<tohum>/ (train_m3: ckpt/, policy.pt, meta.json, norm_stats.json, train.json, run.log).
Kaldigi yerden surer: biten kosu atlanir; yarim kalan kosu kontrol noktasindan SURDURULMEZ. Yarim dizin silinmez, yanina
`s<tohum>.yarim<k>` adiyla tasinir ve kosu bos dizinde ayni tohumla sifirdan baslar (`n_starts` = 1 + tasinan dizin sayisi).
`--repro`: yeniden baslatilmis her kosu results/phase12_m9/train/repro/<is>/s<tohum>/ altinda ayni komutla bir kez daha
sifirdan kosulur; manifest `repro` bolumu SHA'lari karsilastirir (on kayit §3). Kosular temiz agactan yapilir; train.json
commit ve git durumunu kendisi yazar.

  venv-marl/Scripts/python scripts/marl/run_m9_train.py --self-test
  venv-marl/Scripts/python scripts/marl/run_m9_train.py --jobs parity
  venv-marl/Scripts/python scripts/marl/run_m9_train.py --jobs m9,m9null --workers 3
  venv-marl/Scripts/python scripts/marl/run_m9_train.py --manifest-only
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
FRAMES, CHECKPOINTS, LR, BPS = 600_000, 10, '5e-4', 20
OUT_ROOT = os.path.join('results', 'phase12_m9', 'train')
M9_TRAIN_END = '2026-11-09'
JOBS = {'parity': {'train_end': '2024-12-31', 'seeds': (201, 202)},
        'm9': {'train_end': M9_TRAIN_END, 'seeds': tuple(range(201, 213))},
        'm9null': {'train_end': M9_TRAIN_END, 'seeds': tuple(range(213, 225))}}
M8_REF_DIR = os.path.join('results', 'marl_m8', '2026', 'M-none')
WARMUP_ROW, M9_END_ROW = 59, 3363                     # 2013-08-27 .. 2026-11-09 (panel_m8: 3364 satir)
M9_WINDOW = ['2013-08-27', M9_TRAIN_END]
# M8 referansindan farki serbest olan alanlar (gerisi ayni olmali)
FREE_ARGS = {'seed', 'train_end', 'save_dir', 'out'}
FREE_TASK = {'end_row', 'panel_path'}


class TrainGuardError(ValueError):
    """On kayitta olmayan is, pencere ya da tohum."""


def run_dir(job: str, seed: int) -> str:
    return os.path.join(OUT_ROOT, job, f's{seed}')


def train_cmd(job: str, seed: int, out_dir: str, device: str, py: str = sys.executable) -> list:
    """`run_m8.train_cmd(kat, 'M-none', ...)` ile ayni bayraklar; egitim sonu isten gelir."""
    if job not in JOBS:
        raise TrainGuardError(f"is '{job}' yok; yalniz {tuple(JOBS)}")
    if int(seed) not in JOBS[job]['seeds']:
        raise TrainGuardError(f"tohum {seed} '{job}' isinde yok")
    return [py, 'scripts/marl/train_m3.py', '--panel', PANEL, '--train-end', JOBS[job]['train_end'],
            '--checkpoints', str(CHECKPOINTS), '--frames', str(FRAMES), '--seed', str(int(seed)), '--cost-bps', str(BPS),
            '--lr', LR, '--batched-env', '--train-device', device, '--save-dir', out_dir,
            '--out', os.path.join(out_dir, 'train.json')]


def jobs(groups) -> list:
    out = []
    for g in groups:
        if g not in JOBS:
            raise TrainGuardError(f"is grubu '{g}' yok")
        out += [(g, s) for s in JOBS[g]['seeds']]
    return out


def done(d: str) -> bool:
    return os.path.exists(os.path.join(d, 'train.json')) and os.path.exists(os.path.join(d, 'policy.pt'))


def _load(p: str) -> dict | None:
    if not os.path.exists(p):
        return None
    with open(p, encoding='utf-8') as fh:
        return json.load(fh)


def partial_dirs(d: str) -> list:
    base, name = os.path.split(d)
    if not os.path.isdir(base):
        return []
    return sorted(x for x in os.listdir(base) if x.startswith(name + '.yarim'))


def prepare_dir(d: str) -> str | None:
    """Bos kosu dizini hazirlar. Yarim kalmis (bitmemis, bos olmayan) dizin silinmez, `<d>.yarim<k>` olarak tasinir;
    tasinan yol doner. Biten dizine dokunulmaz."""
    moved = None
    if os.path.isdir(d) and not done(d) and os.listdir(d):
        moved = f"{d}.yarim{len(partial_dirs(d)) + 1}"
        os.rename(d, moved)
    os.makedirs(d, exist_ok=True)
    return moved


def run_job(job: tuple, device: str, wait, d: str | None = None) -> tuple:
    g, seed = job
    d = d or run_dir(g, seed)
    if done(d):
        return job, 0, 0.0, 'var'
    prepare_dir(d)
    if wait is not None:
        wait()
    cmd = train_cmd(g, seed, d, device)
    t0 = time.time()
    with open(os.path.join(d, 'run.log'), 'a', encoding='utf-8') as log:
        log.write(f"\n# {time.strftime('%Y-%m-%d %H:%M:%S')} {' '.join(cmd[1:])}\n")
        log.flush()
        rc = subprocess.run(cmd, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT).returncode
    return job, rc, time.time() - t0, 'kosuldu'


def n_starts(d: str) -> int:
    """Baslangic sayisi: tasinan yarim dizinler + (varsa) gecerli dizindeki run.log baslangic satirlari."""
    p = os.path.join(d, 'run.log')
    cur = 0
    if os.path.exists(p):
        with open(p, encoding='utf-8', errors='replace') as fh:
            cur = sum(1 for ln in fh if ln.startswith('# '))
    return len(partial_dirs(d)) + cur


def repro_dir(g: str, seed: int) -> str:
    return os.path.join(OUT_ROOT, 'repro', g, f's{seed}')


def repro_check(recs: list) -> dict:
    """Yeniden baslatilmis kosularin ayri dizindeki tekrari: kontrol noktasi params_sha'lari ve son politika SHA'si."""
    out = {}
    for r in recs:
        if r.get('n_starts', 0) <= 1 or r['status'] != 'tamam':
            continue
        t = _load(os.path.join(repro_dir(r['job'], r['seed']), 'train.json'))
        key = f"{r['job']}/s{r['seed']}"
        if t is None:
            out[key] = {'status': 'kosulmadi'}
            continue
        ps = [c.get('params_sha') for c in (t.get('checkpoints') or [])]
        out[key] = {'status': 'tamam', 'params_match': ps == r.get('params_sha'),
                    'policy_match': t.get('policy_sha256') == r.get('policy_sha256')}
    return out


def run_record(g: str, seed: int) -> dict:
    """Bir kosunun kaynak kaydi (yerel yol yok)."""
    d = run_dir(g, seed)
    t = _load(os.path.join(d, 'train.json'))
    if t is None:
        return {'job': g, 'seed': seed, 'status': 'yok', 'n_starts': n_starts(d)}
    porcelain = t.get('git_status_porcelain') or ''
    return {'job': g, 'seed': seed, 'status': 'tamam' if done(d) else 'eksik', 'dir': d.replace(os.sep, '/'),
            'n_starts': n_starts(d), 'commit': t.get('commit'), 'clean': porcelain.strip() == '',
            'train_end': (t.get('args') or {}).get('train_end'), 'cost_bps': (t.get('args') or {}).get('cost_bps'),
            'wall_seconds': t.get('wall_seconds'), 'panel_sha256': t.get('panel_sha256'),
            'policy_sha256': t.get('policy_sha256'),
            'params_sha': [c.get('params_sha') for c in (t.get('checkpoints') or [])]}


def parity_check(rec: dict, ref_path: str | None = None) -> dict:
    ref_path = ref_path or os.path.join(M8_REF_DIR, f"s{rec['seed']}", 'train.json')
    ref = _load(ref_path)
    if ref is None:
        return {'ok': False, 'reason': f'referans yok: {ref_path}'}
    ref_p = [c.get('params_sha') for c in (ref.get('checkpoints') or [])]
    got = rec.get('params_sha') or []
    n_match = sum(1 for a, b in zip(ref_p, got) if a == b)
    out = {'n': len(ref_p), 'n_matched': n_match, 'final_policy_match': rec.get('policy_sha256') == ref.get('policy_sha256'),
           'panel_match': rec.get('panel_sha256') == ref.get('panel_sha256'),
           'reference': ref_path.replace(os.sep, '/'), 'reference_commit': ref.get('commit'), 'commit': rec.get('commit')}
    out['ok'] = bool(out['n'] == CHECKPOINTS and n_match == out['n'] and out['final_policy_match'] and out['panel_match'])
    return out


def structure_issues(got: dict, ref: dict, train_end: str, end_row: int, window: list) -> list:
    """M9 yolunun yapi denetimi; got/ref: {'train', 'meta', 'norm', 'ckpt_files'} (train.json, meta.json, norm_stats.json,
    ckpt/ dosya adlari). Bos liste = gecti. Cikti degeri okunmaz."""
    out = []
    ta, ra = got['train'].get('args') or {}, ref['train'].get('args') or {}
    diff = sorted(k for k in set(ta) | set(ra) if k not in FREE_ARGS and ta.get(k) != ra.get(k))
    if diff:
        out.append(f'args farkli: {diff}')
    if ta.get('train_end') != train_end:
        out.append(f"train_end {ta.get('train_end')} != {train_end}")
    if got['train'].get('train_window') != window:
        out.append(f"train_window {got['train'].get('train_window')} != {window}")
    if got['train'].get('panel_sha256') != ref['train'].get('panel_sha256'):
        out.append('panel SHA farkli')
    tc, rc = got['meta'].get('task_cfg') or {}, ref['meta'].get('task_cfg') or {}
    diff = sorted(k for k in set(tc) | set(rc) if k not in FREE_TASK and tc.get(k) != rc.get(k))
    if diff:
        out.append(f'task_cfg farkli: {diff}')
    if tc.get('end_row') != end_row or tc.get('start_row') != WARMUP_ROW:
        out.append(f"task_cfg satirlari {tc.get('start_row')}..{tc.get('end_row')} != {WARMUP_ROW}..{end_row}")
    n, rn = got['norm'], ref['norm']
    if n.get('version') != rn.get('version') or n.get('fit_rows') != [WARMUP_ROW, end_row] or n.get('fit_dates') != window:
        out.append(f"norm_stats {n.get('version')} {n.get('fit_rows')} {n.get('fit_dates')}")
    gc = [(c.get('iter'), c.get('frames')) for c in got['train'].get('checkpoints') or []]
    rcp = [(c.get('iter'), c.get('frames')) for c in ref['train'].get('checkpoints') or []]
    if gc != rcp or len(gc) != CHECKPOINTS:
        out.append(f'kontrol noktalari {gc} != {rcp}')
    missing = [c.get('file') for c in got['train'].get('checkpoints') or [] if c.get('file') not in got['ckpt_files']]
    if missing:
        out.append(f'kontrol noktasi dosyasi yok: {missing}')
    return out


def _records(d: str) -> dict:
    ck = os.path.join(d, 'ckpt')
    return {'train': _load(os.path.join(d, 'train.json')) or {}, 'meta': _load(os.path.join(d, 'meta.json')) or {},
            'norm': _load(os.path.join(d, 'norm_stats.json')) or {},
            'ckpt_files': set(os.listdir(ck)) if os.path.isdir(ck) else set()}


def structure_check(recs: list) -> dict:
    ref = _records(os.path.join(M8_REF_DIR, 's201'))
    fails = {}
    for r in recs:
        if r['job'] == 'parity' or r['status'] != 'tamam':
            continue
        iss = structure_issues(_records(run_dir(r['job'], r['seed'])), ref, M9_TRAIN_END, M9_END_ROW, M9_WINDOW)
        if iss:
            fails[f"{r['job']}/s{r['seed']}"] = iss
    n = sum(1 for r in recs if r['job'] != 'parity' and r['status'] == 'tamam')
    return {'ok': n > 0 and not fails, 'n_checked': n, 'failures': fails,
            'reference': (M8_REF_DIR + '/s201').replace(os.sep, '/')}


def manifest() -> dict:
    recs = [run_record(g, s) for g, s in jobs(JOBS)]
    pars = [r for r in recs if r['job'] == 'parity']
    main_recs = [r for r in recs if r['job'] != 'parity']
    out = {'runs': recs, 'n_done': sum(r['status'] == 'tamam' for r in main_recs), 'n_jobs': len(main_recs),
           'commits': sorted({r['commit'] for r in main_recs if r.get('commit')}),
           'all_clean': all(r.get('clean') for r in recs if r['status'] == 'tamam'),
           'restarted': [f"{r['job']}/s{r['seed']}" for r in recs if r.get('n_starts', 0) > 1],
           'repro': repro_check(recs),
           'parity': parity_all(pars),
           'structure': structure_check(recs),
           'note': ('M9 egitimi (on kayit §3). Egitim penceresi 2013-06..2026-11-09; dogrulama yili yok, son nokta. '
                    'Degerlendirme ve okuma yapilmadi.')}
    os.makedirs(OUT_ROOT, exist_ok=True)
    with open(os.path.join(OUT_ROOT, 'train_manifest.json'), 'w', encoding='utf-8') as fh:
        json.dump(out, fh, indent=1)
    return out


def parity_all(pars: list) -> dict:
    per = {f"s{r['seed']}": (parity_check(r) if r['status'] == 'tamam' else {'ok': False, 'reason': 'kosulmadi'})
           for r in pars}
    return {'ok': bool(per) and all(v['ok'] for v in per.values()), 'seeds': per}


def self_test() -> None:
    """Komut esligi (run_m8.train_cmd, 2026 kati, M-none) ve bekci. Egitim yok, ag yok."""
    sys.path.insert(0, HERE)
    argv = sys.argv
    sys.argv = [argv[0]]
    try:
        import run_m8                                     # modul duzeyinde os.chdir(ROOT); arguman okumaz
    finally:
        sys.argv = argv
    d = 'X'
    ref = run_m8.train_cmd('2026', 'M-none', 201, d, 'cuda')
    got = train_cmd('parity', 201, d, 'cuda', py=ref[0])
    assert got == ref, (got, ref)
    m9 = train_cmd('m9', 205, d, 'cuda', py=ref[0])
    assert m9[m9.index('--train-end') + 1] == M9_TRAIN_END and [x for x in m9 if x != M9_TRAIN_END] == \
        [x for x in run_m8.train_cmd('2026', 'M-none', 205, d, 'cuda') if x != '2024-12-31'], m9
    for bad in (('parity', 203), ('m9', 213), ('m9null', 201), ('inner', 201)):
        try:
            train_cmd(*bad, d, 'cuda')
        except TrainGuardError:
            continue
        raise AssertionError(f'bekci gecirdi: {bad}')
    import numpy as np
    with np.load(os.path.join(ROOT, PANEL), allow_pickle=True) as z:
        dates = [str(x)[:10] for x in z['dates']]
    assert len(dates) - 1 == M9_END_ROW and dates[-1] == M9_TRAIN_END and dates[WARMUP_ROW] == M9_WINDOW[0], dates[-1]
    # yapi denetimi: M8 s202, M8 s201 referansina karsi kendi penceresiyle gecer; tek alan bozulunca yakalanir
    ref = _records(os.path.join(ROOT, M8_REF_DIR, 's201'))
    got = _records(os.path.join(ROOT, M8_REF_DIR, 's202'))
    m8_win = ['2013-08-27', '2024-12-31']
    assert structure_issues(got, ref, '2024-12-31', 2899, m8_win) == [], structure_issues(got, ref, '2024-12-31', 2899, m8_win)
    assert structure_issues(got, ref, M9_TRAIN_END, M9_END_ROW, M9_WINDOW), 'M8 kosusu M9 penceresinden gecmemeli'
    import copy
    for mut in ('norm', 'task', 'args', 'ckpt'):
        g2 = copy.deepcopy(got)
        if mut == 'norm':
            g2['norm']['fit_rows'] = [WARMUP_ROW, 2898]
        elif mut == 'task':
            g2['meta']['task_cfg']['alpha'] = 0.0
        elif mut == 'args':
            g2['train']['args']['lr'] = 1e-3
        else:
            g2['ckpt_files'] = g2['ckpt_files'] - {'ckpt_0050.pt'}
        assert structure_issues(g2, ref, '2024-12-31', 2899, m8_win), f'mutasyon yakalanmadi: {mut}'
    # yarim dizin: silinmez, tasinir; n_starts sayar; biten dizine dokunulmaz
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        d1 = os.path.join(tmp, 's205')
        assert prepare_dir(d1) is None and os.path.isdir(d1)
        with open(os.path.join(d1, 'run.log'), 'w', encoding='utf-8') as fh:
            fh.write('# bas\nhata\n')
        os.makedirs(os.path.join(d1, 'ckpt'))
        moved = prepare_dir(d1)
        assert moved and moved.endswith('s205.yarim1') and os.path.exists(os.path.join(moved, 'ckpt'))
        assert os.listdir(d1) == [] and n_starts(d1) == 1
        with open(os.path.join(d1, 'run.log'), 'w', encoding='utf-8') as fh:
            fh.write('# bas\n')
        assert n_starts(d1) == 2
        for f in ('train.json', 'policy.pt'):
            open(os.path.join(d1, f), 'w').close()
        assert prepare_dir(d1) is None and os.path.exists(os.path.join(d1, 'policy.pt')), 'biten dizin tasindi'
    print('oz-test: 7 gecti (M8 komut esligi, M9 penceresi, bekci 4 red, panel satirlari, yapi denetimi M8 s202 gecer + '
          'M9 penceresinden gecmez, 4 mutasyon, yarim dizin tasinir + n_starts + biten dizine dokunulmaz)')


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument('--jobs', default='parity', help='virgulle: parity, m9, m9null')
    ap.add_argument('--workers', type=int, default=3, help='GPU 8 GB: 3 es zamanli egitim (M8 ile ayni)')
    ap.add_argument('--train-device', default='cuda')
    ap.add_argument('--gpu-busy-pct', type=int, default=80)
    ap.add_argument('--max-wait', type=int, default=12 * 3600)
    ap.add_argument('--manifest-only', action='store_true')
    ap.add_argument('--self-test', action='store_true')
    ap.add_argument('--repro', action='store_true', help='yeniden baslatilmis kosulari ayri dizinde bir kez daha kos (§3)')
    a = ap.parse_args()
    os.chdir(ROOT)
    if a.self_test:
        self_test()
        return
    groups = [g for g in a.jobs.split(',') if g]
    if not a.manifest_only:
        if not os.path.exists(PANEL):
            raise SystemExit(f'panel yok: {PANEL}')
        todo = jobs(groups)
        if a.repro:
            todo = [(r['job'], r['seed']) for r in (run_record(g, s) for g, s in jobs(JOBS))
                    if r.get('n_starts', 0) > 1 and r['status'] == 'tamam']
        if 'parity' not in groups:
            par = run_record('parity', 201)
            chk = parity_check(par) if par['status'] == 'tamam' else {'ok': False, 'reason': 'kosulmadi'}
            if not chk['ok']:
                raise SystemExit(f'esitlik gecmedi ya da kosulmadi: {chk}. Once --jobs parity.')
        sys.path.insert(0, HERE)
        from run_m4a import wait_gpu  # noqa: E402  (nvidia-smi; GPU doluysa bekler)
        wait = (lambda: wait_gpu(a)) if a.train_device == 'cuda' else None
        print(f"{len(todo)} is, {a.workers} paralel, cihaz {a.train_device}", flush=True)
        t0, failed = time.time(), []
        with ThreadPoolExecutor(max_workers=max(1, a.workers)) as ex:
            futs = [ex.submit(run_job, j, a.train_device, wait, repro_dir(*j) if a.repro else None) for j in todo]
            for fu in as_completed(futs):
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
