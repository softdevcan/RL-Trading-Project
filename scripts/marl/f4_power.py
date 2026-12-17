"""Faz 12 F4: M9 ileri sinamasinin guc olcumu (ANA venv). Yalniz F3 degerlendirme serilerini okur: ic kat ve 2021 katinin
DOGRULAMA dizileri (2019 ve 2020; tasarim pencereleri, F2 §0). Test yillari, ileri defter ve kol siralamasi okunmaz.

Iki olcu (F2 §6.5 ve F4 taslagi):
- K1 (AD4'un ileri sinamasi): T = gruplar uzerinden ortalama [SR(topluluk_g) - uyelerin SR ortalamasi], 20 bps. Gruplar
  sabit (F3'teki AD4 yontemi). "Etki surerse" gucu: pencere gunleri F3'teki 2019 ve 2020 gunlerinden dairesel bloklarla
  (10 seans) yeniden orneklenerek L seanslik yapay pencereler kurulur; T'nin ortalamasi ve standart sapmasi olculur.
- K2 (M9 toplulugu <-> M8 toplulugu) gurultu tabani: ayni yapilandirmanin iki farkli tohum grubunun topluluklari arasindaki
  fark (2020; F3 ana gruplari g201/g205/g209 <-> bos kol gruplari g213/g217/g221). Iki duzeyli: gun bloklari + cift
  cekilisi. Gercek etki yokken farkin yayilimi; buradan en kucuk saptanabilir fark (MDE80) hesaplanir.

Guc normal yaklasimla verilir: guc = Phi(ort / sd - z_alfa); MDE80 = (z_alfa + z_0,80) * sd. Varsayim: ileri penceredeki
gunler 2019/2020 gunlerine benzer (rejim varsayimi, beyan).

  python scripts/marl/f4_power.py
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import time

os.environ.setdefault('OMP_NUM_THREADS', '1')
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)

import numpy as np  # noqa: E402

import f3_lib as L  # noqa: E402

EVAL = os.path.join('results', 'phase12_f3', 'eval')
OUT = os.path.join('docs', 'development', 'measurements', 'phase12-f4', 'power_m9.json')
LIMIT_ROW = {'inner': 1650, '2021': 1901}          # F3 saglik kaydi: kat siniri satirlari (2019-12-31, 2020-12-31)
LENGTHS, B, BLOCK, SEED = (126, 252), 4000, 10, 0
Z = {0.05: 1.6448536269514722, 0.10: 1.2815515655446004}
Z2_05, Z80 = 1.959963984540054, 0.8416212335729143


def _load(fold: str, arm: str, cfg: str, unit: str) -> np.ndarray:
    """Dogrulama penceresinin 20 bps gunluk fazla getirisi; pencere bekcisi: satir siniri kat sinirini asamaz."""
    if fold not in LIMIT_ROW:
        raise L.WindowGuardError(f"kat '{fold}' yasak")
    with np.load(os.path.join(EVAL, fold, arm, cfg, f'{unit}.npz')) as z:
        if int(z['val_rows'][1]) > LIMIT_ROW[fold]:
            raise L.WindowGuardError(f'{fold}/{arm}/{cfg}/{unit}: satir {int(z["val_rows"][1])} > {LIMIT_ROW[fold]}')
        return L.excess(z['val_R'], z['val_X'], z['val_turnover'], 20.0)


def windows(n: int, length: int, b: int = B, block: int = BLOCK, seed: int = SEED) -> np.ndarray:
    """[b, length] dairesel blok indisleri, n gunden length uzunlukta."""
    rng = np.random.default_rng(seed)
    k = -(-length // block)
    starts = rng.integers(0, n, size=(b, k))
    idx = (starts[:, :, None] + np.arange(block)[None, None, :]) % n
    return idx.reshape(b, k * block)[:, :length]


def _sr(Xe: np.ndarray, idx: np.ndarray) -> np.ndarray:
    return L.boot_sharpe(Xe, idx)                    # [U, b]


def k1(fold: str, arm: str = 'M-none') -> dict:
    groups = L.GROUPS[arm]
    ens = np.stack([_load(fold, arm, 'AD4', f'g{g[0]}') for g in groups])
    mem = [np.stack([_load(fold, arm, 'AD1', f's{s}') for s in g]) for g in groups]
    n = ens.shape[1]
    full = np.arange(n)[None, :]
    obs = float(np.mean([_sr(ens[i:i + 1], full)[0, 0] - _sr(mem[i], full)[:, 0].mean() for i in range(len(groups))]))
    out = {'n_days': n, 'observed_full_window': obs}
    for length in LENGTHS:
        idx = windows(n, length)
        T = np.mean([_sr(ens[i:i + 1], idx)[0] - _sr(mem[i], idx).mean(axis=0) for i in range(len(groups))], axis=0)
        m, sd = float(np.nanmean(T)), float(np.nanstd(T, ddof=1))
        out[str(length)] = {'mean': m, 'sd': sd, 'share_positive': float(np.mean(T > 0)),
                            'power_one_sided': {str(a): _phi(m / sd - z) for a, z in Z.items()},
                            'mde80_one_sided': {str(a): (z + Z80) * sd for a, z in Z.items()}}
    return out


def k2_noise() -> dict:
    main = np.stack([_load('2021', 'M-none', 'AD4', f'g{g[0]}') for g in L.GROUPS['M-none']])
    null = np.stack([_load('2021', 'null', 'AD4', f'g{g[0]}') for g in L.GROUPS['null']])
    n = main.shape[1]
    full = np.arange(n)[None, :]
    obs = (_sr(main, full)[:, 0] - _sr(null, full)[:, 0])
    out = {'n_days': n, 'pairs': [[f'g{a[0]}', f'g{b[0]}'] for a, b in zip(L.GROUPS['M-none'], L.GROUPS['null'])],
           'observed_full_window_per_pair': [float(v) for v in obs], 'observed_full_window_mean': float(obs.mean())}
    rng = np.random.default_rng(SEED + 1)
    for length in LENGTHS:
        idx = windows(n, length)
        D = _sr(main, idx) - _sr(null, idx)                     # [3, b]
        draws = rng.integers(0, D.shape[0], size=(D.shape[1], D.shape[0]))
        T2 = np.take_along_axis(D, draws.T, axis=0).mean(axis=0)
        T_day = D.mean(axis=0)
        out[str(length)] = {'sd_two_level': float(np.std(T2, ddof=1)), 'sd_day_only': float(np.std(T_day, ddof=1)),
                            'mde80_two_sided_05': (Z2_05 + Z80) * float(np.std(T2, ddof=1)),
                            'mde80_two_sided_05_day_only': (Z2_05 + Z80) * float(np.std(T_day, ddof=1))}
    return out


def _phi(x: float) -> float:
    from math import erf, sqrt
    return 0.5 * (1 + erf(x / sqrt(2)))


def _git() -> dict:
    def run(*a):
        return subprocess.run(['git', *a], capture_output=True, text=True, cwd=ROOT).stdout.strip()
    return {'commit': run('rev-parse', 'HEAD'), 'clean': run('status', '--porcelain') == ''}


def main() -> None:
    t0 = time.time()
    with open(os.path.abspath(__file__), 'rb') as fh:
        sha = hashlib.sha256(fh.read()).hexdigest()
    res = {'protocol': 'F4 taslagi: M9 ileri sinamasinin gucu (K1 AD4, K2 gurultu tabani)',
           'source': 'results/phase12_f3/eval (yalniz dogrulama dizileri: 2019 ic kat, 2020 2021 kati)',
           'settings': {'lengths': list(LENGTHS), 'B': B, 'block': BLOCK, 'seed': SEED, 'cost_bps': 20},
           'assumption': 'ileri pencerenin gunleri 2019/2020 gunlerine benzer; K1 gucu "etki surerse" gucudur',
           'k1': {'2019': k1('inner'), '2020': k1('2021'), '2020_null_groups': k1('2021', 'null')},
           'k2_noise_2020': k2_noise(), 'script_sha256': sha, **_git(), 'test_read': False,
           'seconds': None}
    res['seconds'] = round(time.time() - t0, 1)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, 'w', encoding='utf-8') as fh:
        json.dump(res, fh, indent=1)
    for y in ('2019', '2020', '2020_null_groups'):
        r = res['k1'][y]
        print(f"K1 {y}: gozlenen {r['observed_full_window']:+.3f} | " + ' | '.join(
            f"L{n}: ort {r[str(n)]['mean']:+.3f} sd {r[str(n)]['sd']:.3f} guc(0,05) {r[str(n)]['power_one_sided']['0.05']:.2f}"
            f" guc(0,10) {r[str(n)]['power_one_sided']['0.1']:.2f}" for n in LENGTHS))
    k = res['k2_noise_2020']
    print(f"K2 gurultu 2020: gozlenen {k['observed_full_window_mean']:+.3f} | " + ' | '.join(
        f"L{n}: sd {k[str(n)]['sd_two_level']:.3f} MDE80 {k[str(n)]['mde80_two_sided_05']:.3f}" for n in LENGTHS))
    print('yazildi', OUT, res['seconds'], 'sn')


if __name__ == '__main__':
    main()
