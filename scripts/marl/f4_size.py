"""Faz 12 F4 (on kayit v0.4, Fable G-F B1): K1 testinin BOYUTU ve GUCU, gercek test yordamiyla (ANA venv).

Yalniz F3 DOGRULAMA dizileri okunur (2019 ic kat, 2020 2021 kati; `f4_power._load` pencere bekcisiyle). Test yillari,
ileri defter ve kol siralamasi okunmaz.

Ic ice benzetim:
- Nufus = bir gun havuzu (2019 ana gruplar, 2020 ana gruplar, 2020 bos kol gruplari; 20 bps gidis-donus). Nufusun grup
  basina T_g'si senaryoyla ayarlanir: topluluk serisine grup basina sabit gunluk kayma d_g eklenir (sd degismez, SR'nin pay
  kismi kayar). Senaryolar: 'bos' (her grubun havuz T_g'si 0), 'yari' (gozlenen T_g'nin yarisi), 'gozlenen' (kayma yok).
- Dis pencere = bir "ileri pencere": havuzdan L gunluk dairesel blok orneklemi (blok 10; N_OUT pencere; senaryolar ayni
  pencereleri paylasir).
- Ic bootstrap = on kayitli test: pencerenin kendi gunleri icinde dairesel blok (blok 10, B_IN tekrar).
- Yordamlar (tek yonlu, H0: T <= 0):
    yuzdelik  p = pay(T* <= 0)                                   (v0.3 on kaydi, F3 AD4 yontemi)
    temel     p = pay(T* >= 2 T^)                                (pivot; yanlilik duzeltmeli)
    bc        p = Phi(Phi^-1(pay(T* <= 0)) - 2 z0), z0 = Phi^-1(pay(T* < T^))   (yanlilik duzeltmeli yuzdelik)
- Olculen: her hucre (havuz x L) ve senaryoda yordam basina red orani (p <= 0,05); bos senaryoda p'lerin %5 yuzdeligi
  ve T^'nin ortalamasi (yanlilik). Betimsel (secime girmez; ilk tam kosudan sonra eklendi, ayni tohumlar): 'celisir' orani
  = T^ < 0 ve yuzdelik bootstrap'in tek yonlu %95 ust siniri < 0 (p_yuzdelik > 0,95).

SECIM KURALI (tam kosudan once yazildi, 2026-12-17; 40 pencerelik duman denemesinden SONRA bu bicime cevrildi: ilk taslak
yalniz nominal 0,05'te gecerli yordamlari sayiyordu, deneme yuzdelik yordamin fazla, temel yordamin az reddettigini
gosterdi; kural butun yordamlari ayni boyutta karsilastiracak bicime getirildi):
  1. Her yordam m icin kalibre esik a*_m = min(0,05; alti hucrenin (3 havuz x 2 L) tutucu esiklerinin en kucugu).
     Hucrenin tutucu esigi: bos senaryoda p <= t oraninin <= 0,05 kaldigi en buyuk p degeri t (p'ler kesikli; 0'da
     yigilma varsa ve o yigilma 0,05'i asiyorsa esik yok, yordam o hucrede hic reddedemez). Boylece m'nin boyutu alti
     hucrenin hepsinde <= 0,05 olur (benzetim hatasi icinde).
  2. Boyuta gore duzeltilmis guc: 'gozlenen' senaryoda p_m <= a*_m orani.
  3. Alti hucredeki en kucuk duzeltilmis gucu en yuksek yordam secilir; esitlikte yuzdelik (v0.3), sonra bc, sonra temel.
  On kayit kurali: p_m <= a*_m (yordam ve esik §5'e sabitlenir).

DOGRULAMA KOSUSU (--validate; Fable G-F ikinci okuma A1; kural kosudan once yazildi, 2026-12-17):
  - Yordam ve esik SABIT: yuzdelik, p <= 0,001 (size_m9.json'daki secim; farkliysa betik durur).
  - Yeni tohum (25261217; ilk kosunun tohum araligiyla ortusmez), ic bootstrap B = 10.000 (gercek testle ayni), dis pencere
    1.000, ayni alti hucre ve uc senaryo.
  - Yalniz boyut ve guc raporlanir; esik bu kosuya gore DEGISMEZ.
  - Herhangi bir hucrede bos senaryodaki red orani 0,064'u (0,05 + 2 benzetim hatasi) asarsa on kayit G-F'e geri doner.
    Asmazsa on kayit §0, §6 ve K-F4-1'in boyut ve guc sayilari bu kosudan yazilir.
  - Cikti measurements/phase12-f4/size_m9_validation.json.

  python scripts/marl/f4_size.py              # secim kosusu (yapildi, commit b910e11)
  python scripts/marl/f4_size.py --validate   # dogrulama kosusu
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import time
from concurrent.futures import ProcessPoolExecutor

os.environ.setdefault('OMP_NUM_THREADS', '1')
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT)
sys.path.insert(0, HERE)
os.chdir(ROOT)

import numpy as np  # noqa: E402
from scipy.stats import norm  # noqa: E402

import f3_lib as L  # noqa: E402
import f4_power as P  # noqa: E402

OUT = os.path.join('docs', 'development', 'measurements', 'phase12-f4', 'size_m9.json')
LENGTHS, N_OUT, B_IN, BLOCK, SEED, ALPHA = (126, 252), 1000, 1000, 10, 20261217, 0.05
POOLS = {'2019': ('inner', 'M-none'), '2020': ('2021', 'M-none'), '2020_null_groups': ('2021', 'null')}
SCENARIOS = ('bos', 'yari', 'gozlenen')
METHODS = ('yuzdelik', 'temel', 'bc')
SQ = np.sqrt(L.PERIODS)
VALIDATE = {'seed': 25261217, 'b_inner': 10_000, 'method': 'yuzdelik', 'threshold': 0.001, 'size_limit': 0.064,
            'out': os.path.join('docs', 'development', 'measurements', 'phase12-f4', 'size_m9_validation.json')}


def _ms(X: np.ndarray, idx: np.ndarray, chunk: int = 1000) -> tuple[np.ndarray, np.ndarray]:
    """X [U, n], idx [B, m] -> ortalama ve sd (ddof 1) [U, B]."""
    U, B = X.shape[0], idx.shape[0]
    m, s = np.empty((U, B)), np.empty((U, B))
    for i in range(0, B, chunk):
        Xs = X[:, idx[i:i + chunk]]
        m[:, i:i + chunk], s[:, i:i + chunk] = Xs.mean(axis=2), Xs.std(axis=2, ddof=1)
    return m, s


def shifts(ens: np.ndarray, mem: list, target: np.ndarray) -> np.ndarray:
    """Grup basina d_g: havuzda SR(ens_g + d_g) - ort SR(mem_g) = target_g. SR = ort / sd * sqrt(252), sd kaymayla degismez."""
    sd = ens.std(axis=1, ddof=1)
    msr = np.array([(m.mean(axis=1) / m.std(axis=1, ddof=1)).mean() * SQ for m in mem])
    return (target + msr) * sd / SQ - ens.mean(axis=1)


def pvalues(Tstar: np.ndarray, That: float) -> dict:
    B = Tstar.size
    a0 = np.clip(np.mean(Tstar <= 0), 0.5 / B, 1 - 0.5 / B)
    z0 = norm.ppf(np.clip(np.mean(Tstar < That), 0.5 / B, 1 - 0.5 / B))
    return {'yuzdelik': float(np.mean(Tstar <= 0)), 'temel': float(np.mean(Tstar >= 2 * That)),
            'bc': float(norm.cdf(norm.ppf(a0) - 2 * z0))}


def cell(ens: np.ndarray, mem: list, deltas: dict, length: int, seed: int, b_in: int | None = None) -> dict:
    b_in = b_in or B_IN
    n, G = ens.shape[1], ens.shape[0]
    outer = P.windows(n, length, b=N_OUT, block=BLOCK, seed=seed)
    recs = {sc: {'p': {m: [] for m in METHODS}, 'That': []} for sc in SCENARIOS}
    for o in range(N_OUT):
        w = outer[o]
        E, M = ens[:, w], [m[:, w] for m in mem]
        inner = P.windows(length, length, b=b_in, block=BLOCK, seed=seed + 1 + o)
        full = np.arange(length)[None, :]
        me, se = _ms(E, inner)                                   # [G, B]
        me0, se0 = _ms(E, full)                                  # [G, 1]
        srm = np.stack([np.mean(np.where(s > 0, mm / s, np.nan), axis=0) for mm, s in (_ms(x, inner) for x in M)]) * SQ
        srm0 = np.array([np.mean(mm / s) for mm, s in (_ms(x, full) for x in M)]) * SQ
        for sc in SCENARIOS:
            d = deltas[sc][:, None]
            Tstar = np.nanmean((me + d) / se * SQ - srm, axis=0)
            That = float(np.mean((me0[:, 0] + deltas[sc]) / se0[:, 0] * SQ - srm0))
            pv = pvalues(Tstar[np.isfinite(Tstar)], That)
            for m in METHODS:
                recs[sc]['p'][m].append(pv[m])
            recs[sc]['That'].append(That)
    return {sc: {'p': {m: np.array(v) for m, v in recs[sc]['p'].items()}, 'That': np.array(recs[sc]['That'])}
            for sc in SCENARIOS}


def setup(name: str):
    fold, arm = POOLS[name]
    ens, mem = P._series(fold, arm, 20.0)
    full = np.arange(ens.shape[1])[None, :]
    Tg = np.array([L.boot_sharpe(ens[i:i + 1], full)[0, 0] - L.boot_sharpe(mem[i], full)[:, 0].mean()
                   for i in range(ens.shape[0])])
    deltas = {'bos': shifts(ens, mem, np.zeros_like(Tg)), 'yari': shifts(ens, mem, Tg / 2), 'gozlenen': np.zeros_like(Tg)}
    return ens, mem, Tg, deltas


def pool(name: str) -> dict:
    ens, mem, Tg, deltas = setup(name)
    res = {'n_days': int(ens.shape[1]), 'observed_T_g': [float(x) for x in Tg], 'observed_T': float(Tg.mean()),
           'daily_shift': {k: [float(x) for x in v] for k, v in deltas.items()}}
    raw = {}
    for i, length in enumerate(LENGTHS):
        raw[str(length)] = cell(ens, mem, deltas, length, SEED + 100_000 * i + 10_000 * list(POOLS).index(name))
    return res, raw


def conservative_threshold(p: np.ndarray, alpha: float = ALPHA) -> float:
    """p <= t oraninin <= alpha kaldigi en buyuk p degeri; yoksa -1 (hic red yok)."""
    v = np.unique(p)
    ok = v[np.array([np.mean(p <= x) <= alpha for x in v])]
    return float(ok[-1]) if ok.size else -1.0


def summarize(res: dict, raw: dict) -> dict:
    """Kalibre esikler, red oranlari (0,05 ve a*_m), yanlilik ve secim (SECIM KURALI)."""
    cells = [(p, str(n)) for p in POOLS for n in LENGTHS]
    q05 = {m: {f'{p}/{n}': conservative_threshold(raw[p][n]['bos']['p'][m]) for p, n in cells} for m in METHODS}
    astar = {m: min(ALPHA, min(q05[m].values())) for m in METHODS}
    for p, n in cells:
        res[p][n] = {sc: {'reject_05': {m: float(np.mean(raw[p][n][sc]['p'][m] <= ALPHA)) for m in METHODS},
                          'reject_calibrated': {m: float(np.mean(raw[p][n][sc]['p'][m] <= astar[m])) for m in METHODS},
                          'contradict_rate': float(np.mean((raw[p][n][sc]['p']['yuzdelik'] > 1 - ALPHA)
                                                           & (raw[p][n][sc]['That'] < 0))),
                          'mean_That': float(np.mean(raw[p][n][sc]['That'])),
                          'sd_That': float(np.std(raw[p][n][sc]['That'], ddof=1))}
                     for sc in SCENARIOS}
    minpow = {m: min(res[p][n]['gozlenen']['reject_calibrated'][m] for p, n in cells) for m in METHODS}
    order = ('yuzdelik', 'bc', 'temel')
    best = max(order, key=lambda m: (round(minpow[m], 6), -order.index(m)))
    return {'method': best, 'threshold': astar[best], 'calibrated_threshold': astar, 'cell_thresholds': q05,
            'min_calibrated_power_observed': minpow,
            'max_size_at_05': {m: max(res[p][n]['bos']['reject_05'][m] for p, n in cells) for m in METHODS}}


def main() -> None:
    t0 = time.time()

    def git(*a):
        return subprocess.run(['git', *a], capture_output=True, text=True, cwd=ROOT).stdout.strip()
    state = {'commit': git('rev-parse', 'HEAD'), 'clean': git('status', '--porcelain') == ''}   # kosu basindaki durum
    with open(os.path.abspath(__file__), 'rb') as fh:
        sha = hashlib.sha256(fh.read()).hexdigest()
    res, raw = {}, {}
    for p in POOLS:
        res[p], raw[p] = pool(p)
    sel = summarize(res, raw)
    out = {'protocol': 'F4 v0.4 (Fable G-F B1): K1 testinin boyutu ve gucu, ic ice benzetim (yalniz 2019/2020)',
           'settings': {'lengths': list(LENGTHS), 'n_outer': N_OUT, 'b_inner': B_IN, 'block': BLOCK, 'seed': SEED,
                        'alpha': ALPHA, 'cost_bps_round_trip': 20},
           'selection_rule': ('her yordam alti hucrede boyut <= 0,05 olacak tutucu esikle kalibre edilir (a*_m = min(0,05; '
                              'alti hucrenin tutucu esiklerinin en kucugu); hucrenin tutucu esigi: bos senaryoda p <= t '
                              'orani <= 0,05 olan en buyuk p degeri t, yoksa -1 = red yok); gozlenen senaryodaki en kucuk '
                              'duzeltilmis gucu en yuksek yordam secilir; esitlikte yuzdelik, bc, temel'),
           'pools': res, 'selection': sel, 'script_sha256': sha, **state, 'test_read': False,
           'seconds': round(time.time() - t0, 1)}
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, 'w', encoding='utf-8') as fh:
        json.dump(out, fh, indent=1)
    for p in POOLS:
        for n in LENGTHS:
            c = res[p][str(n)]
            print(f"{p} L{n}: bos@0,05 " + ' '.join(f"{m} {c['bos']['reject_05'][m]:.3f}" for m in METHODS)
                  + f" (T^ ort {c['bos']['mean_That']:+.3f}) | kalibre guc yari "
                  + ' '.join(f"{c['yari']['reject_calibrated'][m]:.2f}" for m in METHODS)
                  + ' gozlenen ' + ' '.join(f"{c['gozlenen']['reject_calibrated'][m]:.2f}" for m in METHODS))
    print('secim', sel)
    print('yazildi', OUT, out['seconds'], 'sn')


def _validate_cell(job: tuple) -> tuple:
    name, i = job
    ens, mem, Tg, deltas = setup(name)
    seed = VALIDATE['seed'] + 100_000 * i + 10_000 * list(POOLS).index(name)
    raw = cell(ens, mem, deltas, LENGTHS[i], seed, b_in=VALIDATE['b_inner'])
    thr, out = VALIDATE['threshold'], {}
    for sc in SCENARIOS:
        p, T = raw[sc]['p'][VALIDATE['method']], raw[sc]['That']
        out[sc] = {'reject_threshold': float(np.mean(p <= thr)), 'reject_05': float(np.mean(p <= ALPHA)),
                   'contradict_rate': float(np.mean((p > 1 - ALPHA) & (T < 0))),
                   'mean_That': float(np.mean(T)), 'sd_That': float(np.std(T, ddof=1))}
    return name, str(LENGTHS[i]), {'observed_T': float(Tg.mean()), 'seed': seed, **out}


def validate() -> None:
    t0 = time.time()

    def git(*a):
        return subprocess.run(['git', *a], capture_output=True, text=True, cwd=ROOT).stdout.strip()
    state = {'commit': git('rev-parse', 'HEAD'), 'clean': git('status', '--porcelain') == ''}   # kosu basindaki durum
    with open(os.path.abspath(__file__), 'rb') as fh:
        sha = hashlib.sha256(fh.read()).hexdigest()
    with open(OUT, encoding='utf-8') as fh:
        sel = json.load(fh)['selection']
    if sel['method'] != VALIDATE['method'] or abs(sel['threshold'] - VALIDATE['threshold']) > 1e-12:
        raise SystemExit(f"size_m9.json secimi ({sel['method']}, {sel['threshold']}) dogrulama sabitleriyle ayni degil")
    jobs = [(p, i) for p in POOLS for i in range(len(LENGTHS))]
    with ProcessPoolExecutor(max_workers=len(jobs)) as ex:
        got = list(ex.map(_validate_cell, jobs))
    cells = {}
    for name, n, rec in got:
        cells.setdefault(name, {})[n] = rec
    size_max = max(cells[p][n]['bos']['reject_threshold'] for p in cells for n in cells[p])
    verdict = 'gecti' if size_max <= VALIDATE['size_limit'] else 'G-F_e_geri'
    out = {'protocol': 'F4 v0.4 dogrulama kosusu (Fable G-F ikinci okuma A1): sabit yordam ve esikle boyut ve guc, yeni tohum',
           'settings': {'lengths': list(LENGTHS), 'n_outer': N_OUT, 'b_inner': VALIDATE['b_inner'], 'block': BLOCK,
                        'seed': VALIDATE['seed'], 'method': VALIDATE['method'], 'threshold': VALIDATE['threshold'],
                        'size_limit': VALIDATE['size_limit'], 'cost_bps_round_trip': 20},
           'rule': ('esik bu kosuya gore degismez; bos senaryoda herhangi bir hucrede red orani > 0,064 ise G-F e geri; '
                    'degilse on kayit §0, §6 ve K-F4-1 boyut ve guc sayilari bu kosudan'),
           'cells': cells, 'size_max': size_max, 'verdict': verdict, 'script_sha256': sha, **state, 'test_read': False,
           'seconds': round(time.time() - t0, 1)}
    with open(VALIDATE['out'], 'w', encoding='utf-8') as fh:
        json.dump(out, fh, indent=1)
    for p in POOLS:
        for n in LENGTHS:
            c = cells[p][str(n)]
            print(f"{p} L{n}: boyut {c['bos']['reject_threshold']:.3f} | guc yari {c['yari']['reject_threshold']:.3f} "
                  f"gozlenen {c['gozlenen']['reject_threshold']:.3f} | celisir bos {c['bos']['contradict_rate']:.3f} "
                  f"gozlenen {c['gozlenen']['contradict_rate']:.3f}")
    print('en buyuk boyut', round(size_max, 3), '->', verdict)
    print('yazildi', VALIDATE['out'], out['seconds'], 'sn')


if __name__ == '__main__':
    validate() if '--validate' in sys.argv else main()
