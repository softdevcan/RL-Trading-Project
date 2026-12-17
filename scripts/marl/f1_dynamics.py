"""Faz 12 F1 (egitim dinamigi): bir (kol, tohum) icin M8 yapilandirmasiyla egitim + tani kaydi + yogun egri. YALNIZ venv-marl.

Soru (plan phase-12-plan.md Â§4 F1): politika egitim penceresinde ogreniyor mu, ogrendigini dogrulama yilina tasiyor mu, ve
ogrenmiyorsa neden (optimizasyon mu, elestirmen mi, eylem doygunlugu mu, sinyal mi)? Karar tablosu KOSUDAN ONCE yazildi:
`docs/development/phase-12-f1-design.md` Â§3.

Egitim M8'in `train_m3.py` kat kosusuyla AYNI (panel_m8, 600k kare, 6000/parti, 10 epoch, lr 5e-4, 20 bps, toplu ortam,
`build_experiment`); yalniz kontrol noktasi 40 (M8'in 10 noktasi bu izgaranin alt kumesi) ve pasif bir tani geri cagirmasi
eklenir (RNG kullanmaz). Saglik denetimi: ayni tohumda M8 kosusunun 10 kontrol noktasinin params_sha'si yeniden uretilir mi
(`m8_parity`; GPU belirlenimciligine bagli, eslesmezse yalniz not).

Kayit (iterasyon basina, `diag.jsonl`): KL (yaklasik) ve kirpma orani (ilk/son epoch, ortalama), entropi, ESS, kayiplar,
politika ve elestirmen gradyan normu, aciklanan varyans (ilk epoch, toplama anindaki deger), on-tanh std (scale), eylem
doygunlugu (|a| > 0,95 B, B = 5 + ln N), adim odulu. Egri (`eval/ckpt_XXXX.json`, 41 nokta: egitimsiz + 40): EGITIM ve
DOGRULAMA penceresinde deterministik tek gecis -> 20 bps / maliyetsiz Sharpe, devir, etkin hisse, 1/N'e uzaklik, nakit, odul
ayrisimi, deterministik doygunluk. Dogrulama gunluk serisi `eval/val_series.npz` (F1b secim gurultusu).

TEST OKUNMAZ: yalniz 2021 kati; `f1_lib.fold_rows` -> `f0_lib.window_rows` bekcisi.

  venv-marl/Scripts/python scripts/marl/f1_dynamics.py --arm M-none --seed 201 --out-dir results/phase12_f1
  venv-marl/Scripts/python scripts/marl/f1_dynamics.py --arm S-esm --seed 201 --out-dir results/phase12_f1_smoke --smoke
Hepsi icin tek komut: scripts/marl/run_f1.py.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sys
import time

os.environ.setdefault('OMP_NUM_THREADS', '1')
os.environ.setdefault('MKL_NUM_THREADS', '1')
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT)
sys.path.insert(0, HERE)
os.chdir(ROOT)

import numpy as np  # noqa: E402

import f0_lib as L0  # noqa: E402
import f1_lib as L1  # noqa: E402

PANEL = os.path.join('data', 'marl', 'panel_m8.npz')
FRAMES, FPB, EPOCHS, LR, COST, N_CKPT = 600_000, 6000, 10, 5e-4, 20.0, 40
M8_ROOT = os.path.join('results', 'marl_m8', L1.FOLD)


def _sha(path: str) -> str:
    with open(path, 'rb') as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def train_args(arm: str, seed: int, frames: int, device: str) -> argparse.Namespace:
    """train_m3.py'nin M8 kat kosusundaki argumanlari (run_m8.train_cmd); yalniz F1'in kullandigi alanlar."""
    sarl = L1.SARL.get(arm, 'none')
    return argparse.Namespace(panel=PANEL, alpha=0.25, cost_bps=COST, episode_len=252, use_state=False, pred_path=None,
                              extras_path=None, batched_env=True, sarl=sarl, comm='none', hidden=110, seed=seed,
                              frames=frames, train_device=device)


class _Diag:
    """Pasif tani geri cagirmasi (BenchMARL Callback). RNG kullanmaz; yalniz ayrilmis (detach) tensorleri okur."""

    def __new__(cls, path: str, bound: float):
        from benchmarl.experiment.callback import Callback

        class Diag(Callback):
            def __init__(self):
                super().__init__()
                self.path, self.bound, self.it, self.row, self.first = path, bound, 0, {}, True

            def on_batch_collected(self, batch):
                import torch
                with torch.no_grad():
                    act = batch['agent', 'action'].float()
                    scale = batch['agent', 'scale'].float()
                    loc = batch['agent', 'loc'].float()
                    rew = batch['next', 'agent', 'reward'].float()
                    self.row = {'iter': self.it + 1,
                                'sat_act': float((act.abs() > 0.95 * self.bound).float().mean()),
                                'act_abs_over_B': float((act.abs() / self.bound).mean()),
                                'scale_mean': float(scale.mean()), 'scale_min': float(scale.min()),
                                'scale_max': float(scale.max()),
                                'loc_abs_mean': float(loc.abs().mean()),
                                'sat_det': float((torch.tanh(loc).abs() > 0.95).float().mean()),
                                'reward_mean': float(rew.mean()), 'reward_std': float(rew.std())}
                self.first = True

            def on_train_step(self, sub, group):
                if not self.first:
                    return None
                self.first = False
                import torch
                with torch.no_grad():
                    v = sub[group, 'state_value'].float().reshape(-1)
                    vt = sub[group, 'value_target'].float().reshape(-1)
                    adv = sub[group, 'advantage'].float().reshape(-1)
                    var = float(vt.var())
                    self.row.update(ev=(None if var == 0 else float(1 - (vt - v).var() / var)),
                                    adv_mean=float(adv.mean()), adv_std=float(adv.std()))
                return None

            def on_train_end(self, td, group):
                self.it += 1
                r = dict(self.row, iter=self.it, frames=int(self.experiment.total_frames))
                for k in ('kl_approx', 'clip_fraction', 'entropy', 'ESS', 'loss_objective', 'loss_critic',
                          'loss_entropy', 'grad_norm_loss_objective', 'grad_norm_loss_critic'):
                    if k in td.keys():
                        x = td[k].detach().float().cpu().numpy().reshape(td.batch_size[0], -1).mean(axis=1)
                        r[f'{k}_first'], r[f'{k}_last'], r[f'{k}_mean'] = float(x[0]), float(x[-1]), float(x.mean())
                r['kl_last'] = r.get('kl_approx_last')
                r['clip_last'] = r.get('clip_fraction_last')
                r['grad_pi_mean'] = r.get('grad_norm_loss_objective_mean')
                with open(self.path, 'a', encoding='utf-8') as fh:
                    fh.write(json.dumps(r) + '\n')

        return Diag()


def train(run: str, arm: str, seed: int, frames: int, n_ckpt: int, device: str) -> dict:
    import torch

    import train_m3 as T
    from marl import obs_spec as OS
    from marl import panel as PN
    from marl.m3_runner import build_experiment, save_policy
    from marl.weights import logit_bound

    torch.set_num_threads(1)
    a = train_args(arm, seed, frames, device)
    arrays = PN.load_npz(PANEL)
    rows = L1.fold_rows(arrays['dates'], OS.WARMUP_ROWS)
    tcfg = T.train_task_cfg(a, rows['train'][1], OS.WARMUP_ROWS)
    model = T.sarl_model(a, len(arrays['symbols'])) if a.sarl != 'none' else None
    build = dict(algo='mappo', seed=seed, frames=frames, frames_per_batch=FPB, epochs=EPOCHS, n_envs=10, parallel=False,
                 init_std=0.12, lr=LR, model=model)
    if os.path.isdir(run):                                   # yarida kalan egitim: bastan (kosu ~6 dk)
        shutil.rmtree(run)
    ckpt = os.path.join(run, 'ckpt')
    os.makedirs(ckpt)
    exp = build_experiment(tcfg, train_device=device, sampling_device='cpu', **build, checkpoints=n_ckpt,
                           checkpoint_dir=ckpt)
    init_sd = {k: (v.detach().cpu().clone() if torch.is_tensor(v) else v)       # m3_runner._checkpoint_saver ile ayni
               for k, v in exp.policy.state_dict().items()}
    torch.save(init_sd, os.path.join(ckpt, 'ckpt_0000.pt'))
    diag = _Diag(os.path.join(run, 'diag.jsonl'), float(logit_bound(len(arrays['symbols']))))
    diag.experiment = exp
    exp.callbacks.append(diag)
    t0 = time.perf_counter()
    exp.run()
    wall = time.perf_counter() - t0
    from marl.frozen import state_digest
    rec = {'arm': arm, 'seed': seed, 'fold': L1.FOLD, 'build': build, 'task_cfg': tcfg, 'rows': rows,
           'train_window': [str(arrays['dates'][rows['train'][0]]), str(arrays['dates'][rows['train'][1]])],
           'panel_sha256': arrays['sha256'], 'n_symbols': len(arrays['symbols']), 'wall_seconds': round(wall, 1),
           'frames': exp.total_frames,
           'policy_sha256': T.policy_digest(exp), 'init_params_sha': state_digest(init_sd),
           'provenance': T.provenance(),
           'env': {'torch': torch.__version__, 'device': device,
                   'gpu': torch.cuda.get_device_name(0) if torch.cuda.is_available() else None}}
    save_policy(exp, tcfg, {'build': build, 'provenance': rec['provenance'], 'policy_sha256': rec['policy_sha256']}, run)
    with open(os.path.join(ckpt, 'index.json'), encoding='utf-8') as fh:
        index = json.load(fh)
    rec['checkpoints'] = [{'iter': 0, 'frames': 0, 'file': 'ckpt_0000.pt', 'params_sha': rec['init_params_sha']}] + index
    rec['m8_parity'] = m8_parity(arm, seed, index, rec['policy_sha256'], frames)
    with open(os.path.join(run, 'train.json'), 'w', encoding='utf-8') as fh:
        json.dump(rec, fh, indent=1, default=str)
    return rec


def m8_parity(arm: str, seed: int, index: list, policy_sha: str, frames: int) -> dict | None:
    """Ayni (kol, tohum) M8 kosusunun kontrol noktasi ozetleri yeniden uretildi mi (tani kancasinin pasif oldugunun kaniti)."""
    p = os.path.join(M8_ROOT, arm, f's{seed}', 'train.json')
    if frames != FRAMES or not os.path.exists(p):
        return None
    with open(p, encoding='utf-8') as fh:
        m8 = json.load(fh)
    want = {c['iter']: c['params_sha'] for c in m8.get('checkpoints') or []}
    got = {c['iter']: c['params_sha'] for c in index}
    match = sorted(i for i in want if got.get(i) == want[i])
    return {'m8_iters': sorted(want), 'matched': match, 'n_matched': len(match), 'n': len(want),
            'final_policy_match': m8.get('policy_sha256') == policy_sha, 'm8_device': m8['args'].get('train_device')}


def rollout(policy, env_cfg: dict) -> dict:
    """`f0_untrained_reference.rollout_with_weights` gecisi + ajan-ortalama odul ve deterministik eylem doygunlugu."""
    import torch
    from torchrl.envs import PettingZooWrapper
    from torchrl.envs.utils import ExplorationType, set_exploration_type, step_mdp

    from marl.benchmarl_task import make_env

    base = make_env(env_cfg)
    if base.mode != 'eval':
        raise ValueError("degerlendirme ortami mode='eval' olmali")
    core = getattr(base, 'inner', base)
    B = float(core.bound)
    env = PettingZooWrapper(env=base, categorical_actions=True, return_state=False, use_mask=False)
    out = {k: [] for k in ('R', 'X', 'rf', 'turnover', 'reward', 'sat', 'act_abs')}
    W = []
    with torch.no_grad(), set_exploration_type(ExplorationType.DETERMINISTIC):
        td = env.reset()
        for _ in range(base.end_row - base.start_row):
            td = policy(td)
            act = td['agent', 'action'].float()
            td = env.step(td)
            li = base.last_info
            out['R'].append(li['R'])
            out['X'].append(li['X'])
            out['rf'].append(li['rf'])
            out['turnover'].append(li['turnover'])
            out['reward'].append(float(td['next', 'agent', 'reward'].float().mean()))
            out['sat'].append(float((act.abs() > 0.95 * B).float().mean()))
            out['act_abs'].append(float((act.abs() / B).mean()))
            W.append(np.asarray(core.w, dtype=float).copy())
            if bool(td['next', 'done'].all()):
                break
            td = step_mdp(td)
    res = {k: np.asarray(v, dtype=float) for k, v in out.items()}
    res['W'] = np.vstack(W)
    return res


def evaluate(run: str, windows: tuple) -> None:
    import torch

    from marl.m3_runner import build_experiment

    with open(os.path.join(run, 'train.json'), encoding='utf-8') as fh:
        tr = json.load(fh)
    tc, b, rows = tr['task_cfg'], tr['build'], tr['rows']
    for w in windows:                                        # bekci: kayitli satirlar yeniden denetlenir
        L0.window_rows(w, tuple(rows['train']), tuple(rows['val']), tuple(rows['test_refused']))
    exp = build_experiment(tc, algo=b['algo'], seed=b['seed'], frames=b['frames_per_batch'],
                           frames_per_batch=b['frames_per_batch'], epochs=b['epochs'], n_envs=1,
                           init_std=b['init_std'], lr=b.get('lr'), model=b.get('model'))
    norm = os.path.join(run, 'norm_stats.json')
    ev_dir = os.path.join(run, 'eval')
    os.makedirs(ev_dir, exist_ok=True)
    for c in tr['checkpoints']:
        out = os.path.join(ev_dir, c['file'].replace('.pt', '.json'))
        if os.path.exists(out):
            continue
        sd = torch.load(os.path.join(run, 'ckpt', c['file']), map_location='cpu')
        exp.policy.load_state_dict(sd)
        rec = {'iter': c['iter'], 'frames': c['frames'], 'file': c['file'], 'params_sha': c['params_sha']}
        series = {}
        for w in windows:
            cfg = {k: v for k, v in tc.items() if k != 'use_state'}
            cfg.update(mode='eval', norm_stats_path=norm, start_row=int(rows[w][0]), end_row=int(rows[w][1]))
            t0 = time.time()
            r = rollout(exp.policy, cfg)
            m = L0.score_series(r['R'], r['X'], r['turnover'])
            m.update(L0.weight_metrics(r['W']))
            m['reward_parts'] = L1.reward_decomposition(r['reward'], r['X'], r['R'], r['rf'], r['turnover'],
                                                        float(tc['alpha']), float(tc['reward_scale']))
            m['sat_det'] = float(r['sat'].mean())
            m['act_abs_over_B'] = float(r['act_abs'].mean())
            m['w_mean'] = [float(x) for x in r['W'].mean(axis=0)]        # Tablo 6: sabit yogunlasma portfoyu (v0.2)
            m['seconds'] = round(time.time() - t0, 2)
            rec[w] = m
            series[w] = r
        if 'val' in series:
            np.savez_compressed(out.replace('.json', '_val.npz'), R=series['val']['R'], rf=series['val']['rf'],
                                turnover=series['val']['turnover'])
        tmp = out + '.tmp'
        with open(tmp, 'w', encoding='utf-8') as fh:
            json.dump(rec, fh, indent=1)
        os.replace(tmp, out)
        print(c['file'], {w: round(rec[w]['sr'] or float('nan'), 3) for w in windows}, flush=True)


def n_symbols(tr: dict) -> int:
    if tr.get('n_symbols'):
        return int(tr['n_symbols'])
    from marl import panel as PN
    return len(PN.load_npz(tr['task_cfg']['panel_path'])['symbols'])


_REF_CACHE: dict = {}


def references(tr: dict, p_init: dict, p_final: dict) -> dict:
    """Tablo 6 (v0.2, betimsel): her pencerede 1/N (rule_series 'ew', M8 ile ayni) ve ilk/son politikanin zaman ortalamali
    agirliklarinin SABIT portfoyu (ortamin muhasebesi, `f1_lib.static_series`). Okuma: son politika - sabit_son = dinamik
    pay (zamanlama/gunluk sinyal); sabit_son - sabit_ilk = sabit yogunlasma payi."""
    from marl import panel as PN
    from marl.rule_baselines import rule_series

    if 'arr' not in _REF_CACHE:
        _REF_CACHE['arr'] = PN.load_npz(tr['task_cfg']['panel_path'])
    arr = _REF_CACHE['arr']
    rows = tr['rows']
    out = {}
    for w in ('train', 'val'):
        if w not in rows or not p_init.get(w) or not p_final.get(w):
            continue
        L0.window_rows(w, tuple(rows['train']), tuple(rows['val']), tuple(rows['test_refused']))   # bekci
        s, e = int(rows[w][0]), int(rows[w][1])
        key = (w, s, e)
        if key not in _REF_CACHE:
            ew = rule_series(arr, s, e, 'ew', cost_bps_roundtrip=float(tr['task_cfg']['cost_bps_roundtrip']))
            _REF_CACHE[key] = L0.score_series(ew['R'], ew['X'], ew['turnover'])
        o = {'ew': _REF_CACHE[key], 'policy_init': p_init[w]['sr'], 'policy_final': p_final[w]['sr']}
        for name, p in (('static_init', p_init[w]), ('static_final', p_final[w])):
            if p.get('w_mean'):
                st = L1.static_series(arr, s, e, np.asarray(p['w_mean']) / np.sum(p['w_mean']),
                                      cost_bps_roundtrip=float(tr['task_cfg']['cost_bps_roundtrip']))
                o[name] = L0.score_series(st['R'], st['X'], st['turnover'])
        if 'static_init' in o and 'static_final' in o:
            o['dynamic_part_final'] = o['policy_final'] - o['static_final']['sr']
            o['static_concentration_part'] = o['static_final']['sr'] - o['static_init']['sr']
        out[w] = o
    return out


def summarize(run: str) -> dict:
    with open(os.path.join(run, 'train.json'), encoding='utf-8') as fh:
        tr = json.load(fh)
    pts = []
    for c in tr['checkpoints']:
        p = os.path.join(run, 'eval', c['file'].replace('.pt', '.json'))
        with open(p, encoding='utf-8') as fh:
            pts.append(json.load(fh))
    diag = [json.loads(x) for x in open(os.path.join(run, 'diag.jsonl'), encoding='utf-8') if x.strip()]
    sel = {}
    vals = [os.path.join(run, 'eval', c['file'].replace('.pt', '_val.npz')) for c in tr['checkpoints']]
    if all(os.path.exists(v) for v in vals):
        Z = [np.load(v) for v in vals]
        Rm, rfm = np.vstack([z['R'] for z in Z]), np.vstack([z['rf'] for z in Z])
        m8grid = [i for i, c in enumerate(tr['checkpoints']) if c['iter'] and c['iter'] % 10 == 0]
        # v0.2 (Fable): birincil izgara M8'in 10 noktasi; 41 noktalik izgara betimsel (komsu noktalar neredeyse ayni politika)
        sel = {'all_descriptive': {'split_half': L1.split_half(Rm, rfm), 'bootstrap': L1.block_bootstrap_selection(Rm, rfm)}}
        if len(m8grid) >= 2:                                 # duman kosusunda M8 izgarasi yok
            sel['m8_grid10'] = {'split_half': L1.split_half(Rm[m8grid], rfm[m8grid]),
                                'bootstrap': L1.block_bootstrap_selection(Rm[m8grid], rfm[m8grid])}
    it = [p['iter'] for p in pts]
    curve = {w: {m: [p.get(w, {}).get(m) for p in pts] for m in ('sr', 'sr_0bps', 'turnover', 'cash', 'eff_n', 'sat_det')}
             for w in ('train', 'val')}
    rows = tr['rows']
    budget = {'iterations': len(diag), 'epochs': tr['build']['epochs'], 'minibatches_per_epoch': 1,
              'grad_steps': len(diag) * int(tr['build']['epochs']), 'frames': tr.get('frames'),
              'train_days': int(rows['train'][1] - rows['train'][0]),
              'frames_per_train_day': (None if not tr.get('frames') else
                                       round(tr['frames'] / max(1, rows['train'][1] - rows['train'][0]), 1))}
    s = {'arm': tr['arm'], 'seed': tr['seed'], 'iters': it, 'curve': curve,
         'trend_spearman': {w: L1.spearman(it, [np.nan if v is None else v for v in curve[w]['sr']]) for w in curve},
         'init': {w: pts[0].get(w) for w in ('train', 'val')}, 'final': {w: pts[-1].get(w) for w in ('train', 'val')},
         'opt_flags': L1.optimization_flags(diag, act_dims=(n_symbols(tr) if tr['task_cfg'].get('single_agent') else 1)),
         'budget': budget, 'reference': references(tr, pts[0], pts[-1]),
         'selection_noise': sel, 'm8_parity': tr.get('m8_parity'),
         'train_wall_seconds': tr['wall_seconds'], 'n_diag_rows': len(diag),
         'script_sha256': {fn: _sha(os.path.join(HERE, fn)) for fn in ('f0_lib.py', 'f1_lib.py', 'f1_dynamics.py')}}
    with open(os.path.join(run, 'summary.json'), 'w', encoding='utf-8') as fh:
        json.dump(s, fh, indent=1)
    return s


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument('--arm', choices=tuple(L1.ARMS), required=True)
    ap.add_argument('--seed', type=int, required=True)
    ap.add_argument('--out-dir', required=True)
    ap.add_argument('--fold', default=L1.FOLD, help='yalniz 2021 kabul edilir (bekci)')
    ap.add_argument('--train-device', default='cuda')
    ap.add_argument('--smoke', action='store_true', help='2 iterasyon, 2 nokta, CPU; boru hattini dener (bilimsel degil)')
    a = ap.parse_args()
    if a.fold != L1.FOLD:
        raise L1.WindowGuardError(f"F1 yalniz {L1.FOLD} katinda: {a.fold}")
    frames, n_ckpt, device = (2 * FPB, 2, 'cpu') if a.smoke else (FRAMES, N_CKPT, a.train_device)
    run = os.path.join(a.out_dir, a.arm, f's{a.seed}')
    done_train = os.path.exists(os.path.join(run, 'train.json')) and os.path.exists(os.path.join(run, 'policy.pt'))
    if not done_train:
        rec = train(run, a.arm, a.seed, frames, n_ckpt, device)
        print(f"egitim {a.arm} s{a.seed}: {rec['wall_seconds']} sn, M8 eslik {rec['m8_parity']}", flush=True)
    evaluate(run, ('train', 'val'))
    s = summarize(run)
    print(json.dumps({k: s[k] for k in ('arm', 'seed', 'trend_spearman', 'opt_flags', 'm8_parity')}, default=str), flush=True)


if __name__ == '__main__':
    main()
