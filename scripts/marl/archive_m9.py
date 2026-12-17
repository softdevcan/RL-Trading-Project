"""Faz 12 F5 (M9 on kaydi v1.0 §2, §7; ilk yurutme gunu oncesi kosul 2): M9 ve M8-son-nokta politika arsivleri. ANA venv.

OKUMA YOK: performans hesaplanmaz; sabit portfoy icin yalniz egitim penceresindeki ortalama agirlik.

  python scripts/marl/archive_m9.py --out docs/development/measurements/phase12-f5/archives.json

Arsivler (git disi, ortak, salt okunur; `marl/frozen.py` duzeni, `verify_archive` ile denetlenir):
  data/marl/frozen/m9/
    m9/s201..s212        policy.pt (son politika) + meta.json, norm_stats.json, train.json        [M9-uye]
    m9null/s213..s224    ayni                                                                     [M9-bos]
    untrained/s201..s212 ckpt_0000.pt (egitimsiz; M9 yapilandirmasi ve tohumu, F0 kurulumu)
                         + meta.json, norm_stats.json, untrained.json                             [Egitimsiz]
    manifest.json        politikalar + gruplar + sabit portfoy hedefleri (static_u, grup basina; K3)
  data/marl/frozen/m8-2026-final/
    M-none/s201..s212    ckpt_0100.pt + meta.json, norm_stats.json, train.json                    [M8-son-nokta]
    manifest.json

Kopyadan once kaynak denetimi:
  - M9 politika ozeti (`frozen.state_digest`) = egitim kaydindaki 100. kontrol noktasinin ozeti (son nokta) ve
    egitim manifest'i 24/24 tamam, tek commit, temiz agac;
  - egitimsiz ozet = untrained.json; meta.json / norm_stats.json M9 kosusununkiyle bayt-es;
  - M8 ckpt_0100 ozeti = M8 index.json kaydi = M8 policy.pt ozeti.
Sabit portfoy (on kayit §2, F3 kurulumu): ARSIVLENMIS M9 uyeleriyle kurulan topluluk (`sim_ledger.EnsembleStrategy`)
M9 egitim penceresinde (karar 59..3362, yurutme 60..3363; panel_m8 m8-v1) kosulur; yurutulen agirligin ortalamasi
`f3_lib.static_u` ile normalize edilir. Hedefler manifest'e yazilir; manifest SHA'si cikti JSON'unda (commit'lenir).
Arsiv ustune yazilmaz: hedefte manifest varsa yalniz dogrulanir.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import time
from datetime import datetime

os.environ.setdefault('OMP_NUM_THREADS', '1')
os.environ.setdefault('MKL_NUM_THREADS', '1')
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)

import numpy as np  # noqa: E402

from marl import frozen as FZ  # noqa: E402

PREREG = 'docs/development/phase-12-m9-prereg.md'
PREREG_TAG = 'm9-prereg-v1'
TRAIN = os.path.join('results', 'phase12_m9', 'train')
UNTRAINED = os.path.join('results', 'phase12_m9', 'untrained')
M8_RUNS = os.path.join('results', 'marl_m8', '2026', 'M-none')
PANEL = os.path.join('data', 'marl', 'panel_m8.npz')
M9_NAME, M8F_NAME = 'm9', 'm8-2026-final'
GROUPS = {'m9': ((201, 202, 203, 204), (205, 206, 207, 208), (209, 210, 211, 212)),
          'm9null': ((213, 214, 215, 216), (217, 218, 219, 220), (221, 222, 223, 224))}
SEEDS = {'m9': tuple(range(201, 213)), 'm9null': tuple(range(213, 225)), 'untrained': tuple(range(201, 213)),
         'M-none': tuple(range(201, 213))}
STATIC_WINDOW = (59, 3363)            # on kayit §3: etkin egitim satirlari 59..3363 (karar 59..3362)
FINAL_ITER = 100


def _git(*a) -> str:
    return subprocess.run(['git', *a], capture_output=True, text=True, cwd=ROOT).stdout.strip()


def _json(path: str) -> dict:
    with open(path, encoding='utf-8') as fh:
        return json.load(fh)


def _rel(p: str) -> str:
    return p.replace(os.sep, '/')


# --- kaynak denetimi -------------------------------------------------------------------------------------------------
def check_training() -> dict:
    man = _json(os.path.join(TRAIN, 'train_manifest.json'))
    done = {(r['job'], int(r['seed'])) for r in man['runs'] if r['status'] == 'tamam'}
    want = {(job, s) for job in ('m9', 'm9null') for s in SEEDS[job]}
    if not want <= done:
        raise SystemExit(f"egitim eksik: {sorted(want - done)}")
    if len(man['commits']) != 1 or not man['all_clean']:
        raise SystemExit(f"egitim tek commit / temiz agac degil: {man['commits']}, temiz {man['all_clean']}")
    return {'commit': man['commits'][0], 'n_done': len(want), 'restarted': man.get('restarted', []),
            'manifest_sha256': FZ.file_sha256(os.path.join(TRAIN, 'train_manifest.json'))}


def final_digest(run: str) -> str:
    """Son politika ozeti; egitim kaydindaki 100. kontrol noktasi ozetiyle ayni olmali (son nokta = ckpt_0100)."""
    tr = _json(os.path.join(run, 'train.json'))
    last = [c for c in tr['checkpoints'] if int(c['iter']) == FINAL_ITER]
    dg = FZ.ckpt_digest(os.path.join(run, 'policy.pt'))
    if len(last) != 1 or last[0]['params_sha'] != dg:
        raise SystemExit(f"{_rel(run)}: policy.pt ozeti 100. kontrol noktasiyla ayni degil")
    return dg


# --- arsiv -----------------------------------------------------------------------------------------------------------
def copy_policy(src: str, dest: str, ckpt_src: str, ckpt_name: str, extra: tuple) -> dict:
    os.makedirs(dest, exist_ok=True)
    files = {}
    for s, name in [(os.path.join(src, ckpt_src), ckpt_name)] + [(os.path.join(src, f), f) for f in extra]:
        shutil.copy2(s, os.path.join(dest, name))
        files[name] = FZ.file_sha256(os.path.join(dest, name))
        if files[name] != FZ.file_sha256(s):
            raise SystemExit(f"kopya SHA farkli: {_rel(s)}")
    return files


def m9_entries() -> list:
    out = []
    for arm in ('m9', 'm9null'):
        for s in SEEDS[arm]:
            run = os.path.join(TRAIN, arm, f's{s}')
            out.append({'arm': arm, 'seed': f's{s}', 'src': run, 'ckpt_src': 'policy.pt', 'ckpt': 'policy.pt',
                        'params_sha': final_digest(run), 'extra': ('meta.json', 'norm_stats.json', 'train.json')})
    for s in SEEDS['untrained']:
        run = os.path.join(UNTRAINED, f's{s}')
        rec = _json(os.path.join(run, 'untrained.json'))
        src_m9 = os.path.join(TRAIN, 'm9', f's{s}')
        for f in ('meta.json', 'norm_stats.json'):
            if FZ.file_sha256(os.path.join(run, f)) != FZ.file_sha256(os.path.join(src_m9, f)):
                raise SystemExit(f"egitimsiz s{s}: {f} M9 kosusununkiyle ayni degil")
        dg = FZ.ckpt_digest(os.path.join(run, 'ckpt', 'ckpt_0000.pt'))
        if dg != rec['params_sha'] or int(rec['seed']) != s:
            raise SystemExit(f"egitimsiz s{s}: ozet ya da tohum untrained.json ile ayni degil")
        out.append({'arm': 'untrained', 'seed': f's{s}', 'src': run, 'ckpt_src': os.path.join('ckpt', 'ckpt_0000.pt'),
                    'ckpt': 'ckpt_0000.pt', 'params_sha': dg,
                    'extra': ('meta.json', 'norm_stats.json', 'untrained.json')})
    return out


def m8f_entries() -> list:
    out = []
    for s in SEEDS['M-none']:
        run = os.path.join(M8_RUNS, f's{s}')
        idx = _json(os.path.join(run, 'ckpt', 'index.json'))
        rec = [c for c in idx if int(c['iter']) == FINAL_ITER]
        dg = FZ.ckpt_digest(os.path.join(run, 'ckpt', 'ckpt_0100.pt'))
        if len(rec) != 1 or rec[0]['params_sha'] != dg or FZ.ckpt_digest(os.path.join(run, 'policy.pt')) != dg:
            raise SystemExit(f"M8 s{s}: ckpt_0100 ozeti index.json / policy.pt ile ayni degil")
        out.append({'arm': 'M-none', 'seed': f's{s}', 'src': run, 'ckpt_src': os.path.join('ckpt', 'ckpt_0100.pt'),
                    'ckpt': 'ckpt_0100.pt', 'params_sha': dg, 'extra': ('meta.json', 'norm_stats.json', 'train.json')})
    return out


def build(dest: str, entries: list, meta: dict) -> dict:
    if os.path.exists(dest) and os.listdir(dest):
        raise SystemExit(f"hedef bos degil: {_rel(dest)} (arsiv ustune yazilmaz)")
    policies = []
    for e in entries:
        files = copy_policy(e['src'], os.path.join(dest, e['arm'], e['seed']), e['ckpt_src'], e['ckpt'], e['extra'])
        policies.append({'arm': e['arm'], 'seed': e['seed'], 'ckpt': e['ckpt'], 'params_sha': e['params_sha'],
                         'source': _rel(e['src']), 'files': files})
    man = {**meta, 'n_policies': len(policies), 'policies': policies}
    with open(os.path.join(dest, 'manifest.json'), 'w', encoding='utf-8') as fh:
        json.dump(man, fh, indent=1, ensure_ascii=False)
    return man


def expected(entries: list) -> dict:
    """verify_archive 'forward' bicimi: {kol: {tohum: {'ckpt', 'params_sha'}}} (kaynak denetiminden)."""
    out = {}
    for e in entries:
        out.setdefault(e['arm'], {})[e['seed']] = {'ckpt': e['ckpt'], 'params_sha': e['params_sha']}
    return out


# --- sabit portfoy ---------------------------------------------------------------------------------------------------
def static_targets(dest: str) -> dict:
    """Arsivdeki M9 uyeleriyle topluluk, egitim penceresinde; yurutulen agirlik ortalamasi -> f3_lib.static_u."""
    import f3_lib as L
    from marl import panel as PN
    from marl import sim_ledger as SL

    arrays = PN.load_npz(PANEL)
    mk = SL.Market(arrays)
    s, e = STATIC_WINDOW
    if len(mk.dates) != 3364 or str(mk.dates[-1]) != '2026-11-09':
        raise SystemExit(f"panel beklenen M9 egitim paneli degil: {len(mk.dates)} satir, son {mk.dates[-1]}")
    out = {}
    for g in GROUPS['m9']:
        members = [SL.PolicyStrategy(os.path.join(dest, 'm9', f's{x}'), 'policy.pt', sid=f'policy/m9/s{x}') for x in g]
        ens = SL.EnsembleStrategy(members, sid=f'ensemble/m9/g{g[0]}')
        _, rows = SL.run(mk, ens, SL.LedgerState.start(s, mk.N), e)
        W = np.vstack([r['w'] for r in rows])
        out[f'g{g[0]}'] = [float(x) for x in L.static_u(W.mean(axis=0))]
    return {'window_rows': list(STATIC_WINDOW), 'first_exec': str(mk.dates[s + 1]), 'last_exec': str(mk.dates[e]),
            'panel_sha256': arrays.get('sha256'), 'symbols': list(mk.symbols), 'u': out,
            'note': 'u[0] = nakit; F3 kurulumu (yurutulen agirlik ortalamasi, f3_lib.static_u)'}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default=None)
    a = ap.parse_args()
    t0 = time.time()
    porcelain = _git('status', '--porcelain')
    tag = _git('rev-parse', '--verify', '--quiet', f'{PREREG_TAG}^{{commit}}')
    if not tag:
        raise SystemExit(f"{PREREG_TAG} etiketi yok")
    train = check_training()
    res = {'protocol': 'phase-12-m9-prereg.md v1.0 §2, §7 (ilk yurutme gunu oncesi kosul 2)', 'prereg_tag': PREREG_TAG,
           'prereg_tag_commit': tag, 'training': train}
    m9e, m8e = m9_entries(), m8f_entries()
    common = {'prereg': f'{PREREG} v1.0 ({PREREG_TAG})', 'built': datetime.now().isoformat(timespec='seconds'),
              'commit': _git('rev-parse', 'HEAD')}
    m9_dest = os.path.join(FZ.FROZEN_ROOT, M9_NAME)
    m8_dest = os.path.join(FZ.FROZEN_ROOT, M8F_NAME)
    built = {}
    if not os.path.exists(os.path.join(m9_dest, 'manifest.json')):
        build(m9_dest, m9e, {'name': M9_NAME, **common, 'groups': {k: [list(g) for g in v] for k, v in GROUPS.items()},
                             'training_commit': train['commit'],
                             'training_manifest_sha256': train['manifest_sha256']})
        man = _json(os.path.join(m9_dest, 'manifest.json'))
        man['static_u'] = static_targets(m9_dest)
        with open(os.path.join(m9_dest, 'manifest.json'), 'w', encoding='utf-8') as fh:
            json.dump(man, fh, indent=1, ensure_ascii=False)
        built[M9_NAME] = True
    if not os.path.exists(os.path.join(m8_dest, 'manifest.json')):
        build(m8_dest, m8e, {'name': M8F_NAME, 'fold': '2026', **common,
                             'note': 'M8 2026 kati M-none son kontrol noktasi (ckpt_0100). M8 ileri defter politikalari '
                                     '(m8-2026, secilmis noktalar) DEGIL; M8 arsivi, defteri ve on kaydi degismez.'})
        built[M8F_NAME] = True
    for name, dest, ent in ((M9_NAME, m9_dest, m9e), (M8F_NAME, m8_dest, m8e)):
        exp = expected(ent)
        rep = FZ.verify_archive(dest, forward=exp, digest=True)
        man = _json(os.path.join(dest, 'manifest.json'))
        res[name] = {'built_now': bool(built.get(name)), 'path': _rel(dest),
                     'manifest_sha256': FZ.file_sha256(os.path.join(dest, 'manifest.json')), **rep,
                     'policies': {f"{p['arm']}/{p['seed']}": {'ckpt': p['ckpt'], 'params_sha': p['params_sha'],
                                                             'files': p['files']} for p in man['policies']}}
        if name == M9_NAME:
            res[name]['static_u'] = man['static_u']
    res.update({'script_sha256': FZ.file_sha256(os.path.abspath(__file__)), 'commit': _git('rev-parse', 'HEAD'),
                'clean': porcelain == '', 'seconds': round(time.time() - t0, 1)})
    for name in (M9_NAME, M8F_NAME):
        r = res[name]
        print(f"{name}: {r['n_policies']} politika, {r['n_files']} dosya, ozet denetimi {r['digest_checked']}, "
              f"on kayit listesi {r['forward_checked']}, manifest {r['manifest_sha256'][:12]}")
    print('temiz agac:', res['clean'])
    if a.out:
        os.makedirs(os.path.dirname(a.out), exist_ok=True)
        with open(a.out, 'w', encoding='utf-8') as fh:
            json.dump(res, fh, indent=1, ensure_ascii=False)


if __name__ == '__main__':
    main()
