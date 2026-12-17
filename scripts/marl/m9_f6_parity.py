"""Faz 12 F6: M9 politikalarinin yayimlama oncesi esligi (plan phase-12-plan.md §4 F6; on kayit phase-12-m9-prereg.md
§4, §7). ANA venv ya da Docker imaji; ag yok; gercek depolara (data/marl/forward) YAZMAZ.

Kabul olcutu S2 (Faz 11 §3 S2 ile ayni): ayni gozlemde loc (tanh oncesi) ve eylem (logit) en buyuk mutlak farki
<= 1e-6, 48/48 uye politika (m9 arsivi 36 + m8-2026-final 12). Defter bit-esligi bilgi olarak raporlanir (M8 devri,
Faz 11 §3.10: dikkatli iki kolda float32 son basamak farki; burada butun uyeler iletisimsiz MLP).

Kipler:
  obs    (bu makine): her uyenin KENDI defter gidisinde (uretim yolu: `sim_ledger.PolicyStrategy`, tam nakitle baslar)
         her karar satirindaki gozlem, sade ileri gecis (FrozenPolicy) loc/eylemi; tohumlu rastgele gozlem (doygunluk
         yoklamasi). Cikti `results/phase12_f6/obs.npz` + `obs_index.json` (git disi).
  local  (bu makine; once venv-marl'da `m9_f6_ref.py`): FrozenPolicy <-> egitim yigini (BenchMARL `load_policy`,
         DETERMINISTIC) ayni gozlemde -> `--out` (S2 yerel). VDS referansini da yazar (`measurements/phase12-f6/
         vds_ref.json`): uyelerin gidis ciktilari (float32, base64) + 91 stratejili defterin pencere serileri.
  vds    (varsayilan; Docker imajinda): arsivleri on kayitli listeye karsi dogrular, ayni girdiden ayni gidisi kurar,
         FrozenPolicy ciktilarini ve defter serilerini referansla karsilastirir. JSON stdout'a; cikis 0 = S2 gecti.

Pencere: karar satirlari 2026-11-02..2026-11-09 (panel_m8'in son 6 satiri; yurutme 11-03..11-09, 5 seans). M9 icin
egitim verisi; hicbir wf-v1 test penceresinde (2026 testi 10-30'da biter) ve ileri veride (2026-11-23'ten) degil.
Basarim hesaplanmaz ve yazilmaz: yalniz iki ortamin ayni sayiyi uretip uretmedigi. Uretim gibi iş parcacigi sayisi
sabitlenmez (gunluk is sabitlemez); kullanilan deger kaydedilir.

    python scripts/marl/m9_f6_parity.py obs
    venv-marl\\Scripts\\python scripts/marl/m9_f6_ref.py
    python scripts/marl/m9_f6_parity.py local --out docs/development/measurements/phase12-f6/s2_local.json
    docker exec rltrading python scripts/marl/m9_f6_parity.py vds [--out <yol>]
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
import platform
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
os.chdir(ROOT)

import numpy as np  # noqa: E402

from marl import forward_m9 as FM9  # noqa: E402
from marl import forward_panel as FP  # noqa: E402
from marl import frozen as FZ  # noqa: E402
from marl import panel as PN  # noqa: E402
from marl import sim_ledger as SL  # noqa: E402

WINDOW = ('2026-11-02', '2026-11-09')       # karar satirlari (ilk, son); son satir yalniz yurutme gunu
TOL = 1e-6                                  # S2 olcutu (Faz 11 §3 S2)
K_RAND = 256
RAND_SEED = 20261217
WORK = os.path.join('results', 'phase12_f6')
OBS_NPZ = os.path.join(WORK, 'obs.npz')
OBS_INDEX = os.path.join(WORK, 'obs_index.json')
REF_DIR = os.path.join(WORK, 'ref')
VDS_REF = os.path.join('docs', 'development', 'measurements', 'phase12-f6', 'vds_ref.json')
SERIES = ('R', 'X', 'value', 'turnover')


# --- ortak -----------------------------------------------------------------------------------------------------------
def members() -> list:
    return [s for s in FM9.strategy_ids() if s.startswith('policy/')]


def key(sid: str) -> str:
    return sid.replace('/', '__')


def market():
    arrays = PN.load_npz(FP.PANEL_M8)
    mk = SL.Market(arrays)
    r0, te = mk.row_of(WINDOW[0]), mk.row_of(WINDOW[1])
    if te != len(mk.dates) - 1 or te - r0 != 5:
        raise SystemExit(f"esik penceresi beklenen satirlarda degil: r0 {r0}, te {te}, T {len(mk.dates)}")
    return mk, r0, te


def file_sha(p: str) -> str:
    return FZ.file_sha256(p)


def f32_b64(a) -> str:
    return base64.b64encode(np.ascontiguousarray(a, dtype='<f4').tobytes()).decode('ascii')


def b64_f32(s: str, shape) -> np.ndarray:
    return np.frombuffer(base64.b64decode(s), dtype='<f4').reshape(shape)


def env_info() -> dict:
    import torch
    commit, dirty = os.environ.get('GIT_COMMIT') or None, None
    if commit is None:
        try:
            run = lambda *a: subprocess.run(['git', *a], capture_output=True, text=True, timeout=10).stdout  # noqa: E731
            commit = run('rev-parse', 'HEAD').strip() or None
            dirty = bool(run('status', '--porcelain').strip()) if commit else None
        except Exception:   # imajda git yok: commit GIT_COMMIT build-arg'indan
            commit = None
    return {'python': platform.python_version(), 'numpy': np.__version__, 'torch': torch.__version__,
            'torch_threads': torch.get_num_threads(), 'machine': platform.machine(), 'system': platform.system(),
            'git_commit': commit, 'git_dirty': dirty}


class _Rec:
    """FrozenPolicy vekili: her `act` cagrisinda gozlem, loc ve eylemi kaydeder (uretim cagrisi degismez)."""

    def __init__(self, fp):
        self.fp, self.log = fp, []

    def act(self, o):
        a = self.fp.act(o)
        self.log.append((np.asarray(o, dtype=np.float32).copy(), np.asarray(self.fp.loc(o)).copy(),
                         np.asarray(a).copy()))
        return a

    def __getattr__(self, k):
        return getattr(self.fp, k)


def trajectory(mk, r0: int, te: int, sid: str) -> dict:
    """Uyenin kendi defter gidisi (tam nakitle baslar): her karar satirinda gozlem, loc, eylem + gunluk seriler."""
    strat = FM9.make_strategy(sid)
    rec = _Rec(strat.policy)
    strat.policy = rec
    _, rows = SL.run(mk, strat, SL.LedgerState.start(r0, mk.N, meta={'sid': sid}), te)
    obs, loc, act = (np.stack([x[i] for x in rec.log]) for i in range(3))
    return {'obs': obs, 'loc': loc, 'act': act, 'rows': rows, 'fp': rec.fp}


def ledger_series(mk, r0: int, te: int) -> dict:
    out = {}
    for sid in FM9.strategy_ids():
        _, rows = SL.run(mk, FM9.make_strategy(sid), SL.LedgerState.start(r0, mk.N, meta={'sid': sid}), te)
        out[sid] = {k: [float(r[k]) for r in rows] for k in SERIES}
        out[sid]['w_sha256'] = hashlib.sha256(np.stack([r['w'] for r in rows]).astype('<f8').tobytes()).hexdigest()
    return out


def obs_sha(o) -> str:
    return hashlib.sha256(np.ascontiguousarray(o, dtype='<f4').tobytes()).hexdigest()


# --- obs: bu makinede gozlem + sade ileri gecis ------------------------------------------------------------------------
def cmd_obs() -> None:
    ver = FM9.verify()
    mk, r0, te = market()
    os.makedirs(WORK, exist_ok=True)
    arrs, index, x_rand = {}, {}, None
    for sid in members():
        tr = trajectory(mk, r0, te, sid)
        fp = tr['fp']
        if x_rand is None:
            g = np.random.default_rng(RAND_SEED)
            x_rand = (3.0 * g.standard_normal((K_RAND, fp.n_agents, fp.obs_dim))).astype(np.float32)
            arrs['rand_obs'] = x_rand
        elif x_rand.shape[1:] != (fp.n_agents, fp.obs_dim):
            raise SystemExit(f"{sid}: gozlem boyutu farkli {(fp.n_agents, fp.obs_dim)}")
        k = key(sid)
        arrs[f'{k}__obs'], arrs[f'{k}__loc'], arrs[f'{k}__act'] = tr['obs'], tr['loc'], tr['act']
        arrs[f'{k}__rand_loc'], arrs[f'{k}__rand_act'] = fp.loc(x_rand), fp.act(x_rand)     # toplu (M8 S2 gibi)
        arm, seed = sid.split('/')[1], int(sid.split('/')[2][1:])
        name, sub = FM9.SOURCE[arm]
        p = {(q['arm'], q['seed']): q for q in FM9._manifest(name)['policies']}[(sub, f's{seed}')]
        index[sid] = {'dir': os.path.join(FM9._archive_dir(name), sub, f's{seed}').replace(os.sep, '/'),
                      'ckpt': p['ckpt'], 'params_sha': p['params_sha'], 'kind': fp.kind, 'archive': name}
    np.savez_compressed(OBS_NPZ, **arrs)
    with open(OBS_INDEX, 'w', encoding='utf-8') as fh:
        json.dump({'window': WINDOW, 'rows': [r0, te], 'k_rand': K_RAND, 'rand_seed': RAND_SEED, 'archives': ver,
                   'policies': index}, fh, indent=1)
    print(f"gozlem yazildi: {len(index)} politika, gidis {te - r0} karar, rastgele {K_RAND}; {OBS_NPZ}")


# --- local: FrozenPolicy <-> egitim yigini (S2) + VDS referansi --------------------------------------------------------
def cmd_local(out: str | None) -> int:
    with open(OBS_INDEX, encoding='utf-8') as fh:
        idx = json.load(fh)
    z = np.load(OBS_NPZ)
    rows = []
    for sid, p in idx['policies'].items():
        k = key(sid)
        ref = np.load(os.path.join(REF_DIR, f'{k}.npz'))
        if str(ref['params_sha']) != p['params_sha']:
            raise SystemExit(f"{sid}: referans baska politikadan")
        r = {'sid': sid, 'kind': p['kind']}
        for part, (lo, ac) in (('traj', ('loc', 'act')), ('rand', ('rand_loc', 'rand_act'))):
            mine_l, mine_a = z[f'{k}__{lo}'], z[f'{k}__{ac}']
            ref_l, ref_a = ref[f'{part}_loc'].reshape(mine_l.shape), ref[f'{part}_action'].reshape(mine_a.shape)
            r[part] = {'n_obs': int(mine_l.shape[0]), 'call': 'tek' if part == 'traj' else 'toplu',
                       'max_abs_loc': float(np.max(np.abs(mine_l - ref_l))),
                       'max_abs_action': float(np.max(np.abs(mine_a - ref_a))),
                       'action_bitwise_equal': bool(np.array_equal(mine_a, ref_a))}
        r['pass'] = max(r[q][m] for q in ('traj', 'rand') for m in ('max_abs_loc', 'max_abs_action')) <= TOL
        rows.append(r)
    worst = lambda q, m: max(x[q][m] for x in rows)   # noqa: E731
    summary = {'n_policies': len(rows), 'n_pass': sum(x['pass'] for x in rows), 'tolerance': TOL,
               'max_abs_loc': max(worst('traj', 'max_abs_loc'), worst('rand', 'max_abs_loc')),
               'max_abs_action': max(worst('traj', 'max_abs_action'), worst('rand', 'max_abs_action')),
               'n_action_bitwise_equal_both': sum(x['traj']['action_bitwise_equal'] and
                                                  x['rand']['action_bitwise_equal'] for x in rows),
               'by_kind': {kd: sum(x['kind'] == kd for x in rows) for kd in sorted({x['kind'] for x in rows})}}
    print('S2 yerel ozet:', json.dumps(summary, ensure_ascii=False))
    ok = summary['n_pass'] == summary['n_policies']
    env = env_info()
    if out:
        os.makedirs(os.path.dirname(out) or '.', exist_ok=True)
        with open(out, 'w', encoding='utf-8') as fh:
            json.dump({'plan': 'phase-12-plan.md §4 F6; on kayit phase-12-m9-prereg.md §7', 'window': idx['window'],
                       'rows': idx['rows'], 'archives': idx['archives'],
                       'reference': 'scripts/marl/m9_f6_ref.py (venv-marl, BenchMARL load_policy, DETERMINISTIC)',
                       'observations': 'uyenin kendi defter gidisi (sim_ledger.PolicyStrategy, tam nakitle baslar) '
                                       f'+ rastgele N(0, 3^2) tohum {RAND_SEED}, {K_RAND} gozlem',
                       'env': env, 'summary': summary, 'policies': rows}, fh, indent=1, ensure_ascii=False)
    if ok:
        write_vds_ref(idx, z, env)
    return 0 if ok else 1


def write_vds_ref(idx: dict, z, env: dict) -> None:
    mk, r0, te = market()
    pol = {}
    for sid in idx['policies']:
        k = key(sid)
        o, lo, ac = z[f'{k}__obs'], z[f'{k}__loc'], z[f'{k}__act']
        pol[sid] = {'shape': list(lo.shape), 'obs_sha256': [obs_sha(x) for x in o], 'loc_f32': f32_b64(lo),
                    'act_f32': f32_b64(ac)}
    ref = {'plan': 'phase-12-plan.md §4 F6', 'window': list(WINDOW), 'rows': [r0, te], 'tolerance': TOL,
           'panel_m8_sha256': file_sha(FP.PANEL_M8), 'archives': idx['archives'], 'env': env,
           'note': 'yerel FrozenPolicy ciktilari (ANA venv, uretim cagrisi: tek gozlem); egitim yigini ile S2 esligi '
                   's2_local.json. Defter serileri 91 strateji, kesirli, 100.000 TL.',
           'policies': pol, 'ledger': ledger_series(mk, r0, te)}
    os.makedirs(os.path.dirname(VDS_REF), exist_ok=True)
    with open(VDS_REF, 'w', encoding='utf-8') as fh:
        json.dump(ref, fh, indent=0, ensure_ascii=False)
    print(f"VDS referansi yazildi: {VDS_REF} ({os.path.getsize(VDS_REF) // 1024} KB)")


# --- vds: referansla karsilastirma ---------------------------------------------------------------------------------
def compare(ref: dict) -> dict:
    try:
        ver = FM9.verify()
    except FileNotFoundError as e:
        return {'status': 'arsiv_yok', 'error': str(e)}
    if {k: v['manifest_sha256'] for k, v in ver.items()} != \
            {k: v['manifest_sha256'] for k, v in ref['archives'].items()}:
        return {'status': 'arsiv_farkli', 'archives': ver}
    if file_sha(FP.PANEL_M8) != ref['panel_m8_sha256']:
        return {'status': 'girdi_farkli', 'detail': 'panel_m8.npz SHA referanstan farkli'}
    mk, r0, te = market()
    pol, worst_l, worst_a, n_bit, n_obs_eq = {}, 0.0, 0.0, 0, 0
    for sid, p in ref['policies'].items():
        tr = trajectory(mk, r0, te, sid)
        rl, ra = b64_f32(p['loc_f32'], p['shape']), b64_f32(p['act_f32'], p['shape'])
        dl, da = float(np.max(np.abs(tr['loc'] - rl))), float(np.max(np.abs(tr['act'] - ra)))
        obs_eq = [obs_sha(x) for x in tr['obs']] == p['obs_sha256']
        bit = bool(np.array_equal(tr['act'], ra) and np.array_equal(tr['loc'], rl))
        pol[sid] = {'max_abs_loc': dl, 'max_abs_action': da, 'bitwise_equal': bit, 'obs_equal': obs_eq}
        worst_l, worst_a = max(worst_l, dl), max(worst_a, da)
        n_bit += bit
        n_obs_eq += obs_eq
    led = ledger_series(mk, r0, te)
    by_kind, n_led_bit, max_led = {}, 0, {k: 0.0 for k in SERIES}
    for sid, s in ref['ledger'].items():
        mine = led[sid]
        eq = all(mine[k] == s[k] for k in SERIES) and mine['w_sha256'] == s['w_sha256']
        n_led_bit += eq
        kind = sid.split('/')[0]
        by_kind.setdefault(kind, {'n': 0, 'bit_es': 0})
        by_kind[kind]['n'] += 1
        by_kind[kind]['bit_es'] += eq
        for k in SERIES:
            max_led[k] = max(max_led[k], float(np.max(np.abs(np.asarray(mine[k]) - np.asarray(s[k])))))
    s2_ok = worst_l <= TOL and worst_a <= TOL
    return {'status': 'gecti' if s2_ok else 'kaldi',
            's2': {'n_policies': len(pol), 'tolerance': TOL, 'max_abs_loc': worst_l, 'max_abs_action': worst_a,
                   'n_bitwise_equal': n_bit, 'n_obs_equal': n_obs_eq},
            'ledger': {'status': 'bit_es' if n_led_bit == len(ref['ledger']) else 'fark_var',
                       'n_strategies': len(ref['ledger']), 'n_bit_es': n_led_bit, 'by_kind': by_kind,
                       'max_abs_diff': max_led},
            'archives': ver, 'window': ref['window'], 'env': env_info(), 'ref_env': ref['env'], 'policies': pol}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument('mode', nargs='?', default='vds', choices=('obs', 'local', 'vds'))
    ap.add_argument('--out', default=None)
    ap.add_argument('--ref', default=VDS_REF)
    a = ap.parse_args()
    if a.mode == 'obs':
        cmd_obs()
        return
    if a.mode == 'local':
        sys.exit(cmd_local(a.out))
    with open(a.ref, encoding='utf-8') as fh:
        ref = json.load(fh)
    res = compare(ref)
    show = {k: v for k, v in res.items() if k != 'policies'}
    print(json.dumps(show, indent=1, ensure_ascii=False, default=str))
    if a.out:
        os.makedirs(os.path.dirname(a.out) or '.', exist_ok=True)
        with open(a.out, 'w', encoding='utf-8') as fh:
            json.dump(res, fh, indent=1, ensure_ascii=False, default=str)
    sys.exit(0 if res['status'] == 'gecti' else 1)


if __name__ == '__main__':
    main()
