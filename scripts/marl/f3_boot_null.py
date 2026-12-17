"""Faz 12 F3 kosu oncesi denetim (F2 §3 sira 2, §3.1): iki duzeyli bootstrap'in boyutu ve gucu. ANA venv; SENTETIK veri.

Soru: kapinin yontemi (ortak gun bloklari + birim cekilisi, `f3_lib`) bos durumda nominal duzeyi tutuyor mu, ve Holm'un
en siki esiginde (0,10 / 6) gucu ne? Karsilastirma: yalniz gun bloklari (birimler sabit; AD4'un yontemi) ve yalniz birim
cekilisi (gunler sabit). Adayla taban ayni dagilimdan (degistirilebilir); ortak piyasa yolu ve tohum bileseni paylasilir:
  S1 saf gurultu; S2 tohum basina etki (ortalama 0) gunluk gurultu olceginde; S3 tohum etkisi baskin;
  S4 tohum basina piyasa duyarliligi farki (ortalama 0); S5 karma.
Guc: S1 ve S2'de adaya yillik 0,15 ve 0,25 Sharpe'lik sabit etki eklenir (gunluk fark = etki x oynaklik / sqrt(252)).
Boyutlar F3 ile ayni: 12 birim, 250 gun, blok 10. B = 1000 (F3'te 10.000), 300 tekrar (0,10'da MC SE ~0,017).
Her tekrarda gun indisleri ve birim cekilisleri yeniden cekilir (Fable notu 7). SINIR: gunler bagimsiz ve Gauss;
otokorelasyon ve oynaklik kumelenmesi yok; oranlar bu gurultu duzeyine ozgu.

  python scripts/marl/f3_boot_null.py   ->  docs/development/measurements/phase12-f3/boot_null_sim.json
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)

import numpy as np  # noqa: E402

import f3_lib as L  # noqa: E402
from evaluation.regime_contrast import circular_block_indices  # noqa: E402

U, N, B, REPS = 12, 250, 1000, 300
ALPHAS = {'0,10': 0.10, '0,0167 (Holm en siki)': 0.10 / 6}
OUT = os.path.join('docs', 'development', 'measurements', 'phase12-f3', 'boot_null_sim.json')
MKT_SD, UNIT_SD, NOISE_SD = 0.01, 0.004, 0.002
SCEN = {'S1 saf gurultu': (0.0, NOISE_SD, 0.0), 'S2 tohum etkisi = gurultu': (1.2e-4, NOISE_SD, 0.0),
        'S3 tohum etkisi baskin': (4e-4, NOISE_SD, 0.0), 'S4 piyasa duyarliligi farki': (0.0, NOISE_SD, 0.15),
        'S5 karma': (1.2e-4, NOISE_SD, 0.1)}
POWER = {'S1 saf gurultu': (0.15, 0.25), 'S2 tohum etkisi = gurultu': (0.15, 0.25)}
METHODS = ('iki_duzey', 'yalniz_gun', 'yalniz_birim')


def scenario(rng, sd_seed_eff: float, sd_noise: float, beta_sd: float, effect_sr: float = 0.0):
    m = rng.normal(0, MKT_SD, size=N)
    s = rng.normal(4e-4, UNIT_SD, size=(U, N))
    beta = rng.normal(0, beta_sd, size=(U, 1))
    delta = rng.normal(0, sd_seed_eff, size=(U, 1))
    sd_day = float(np.sqrt(MKT_SD ** 2 + UNIT_SD ** 2 + sd_noise ** 2))
    b = m + s + rng.normal(0, sd_noise, size=(U, N))
    c = m * (1 + beta) + s + delta + rng.normal(0, sd_noise, size=(U, N)) + effect_sr * sd_day / np.sqrt(252)
    return c, b


def p_methods(c, b, rng) -> tuple:
    idx = np.stack([circular_block_indices(N, L.BLOCK, rng) for _ in range(B)])
    draws = rng.integers(0, U, size=(B, U))
    Sc, Sb = L.boot_sharpe(c, idx), L.boot_sharpe(b, idx)
    two = L.p_one_sided(L.paired_boot(Sc, Sb, draws))['p']
    day = L.p_one_sided(L.paired_boot(Sc, Sb, None))['p']
    ident = np.arange(N)[None, :]
    full = (L.boot_sharpe(c, ident) - L.boot_sharpe(b, ident))[:, 0]
    unit = float((full[draws].mean(axis=1) <= 0).mean())
    return two, day, unit


def rates(prm: tuple, effect: float, seed0: int) -> dict:
    P = np.array([p_methods(*scenario(np.random.default_rng(seed0 + r), *prm, effect_sr=effect),
                            np.random.default_rng(10 ** 6 + seed0 + r)) for r in range(REPS)])
    return {m: {a: round(float((P[:, j] <= av).mean()), 3) for a, av in ALPHAS.items()} for j, m in enumerate(METHODS)}


def main() -> None:
    t0 = time.time()
    null = {}
    for name, prm in SCEN.items():
        null[name] = rates(prm, 0.0, 10_000)
        print('bos', name, null[name], f'{time.time() - t0:.0f} sn', flush=True)
    power = {}
    for name, effs in POWER.items():
        power[name] = {}
        for e in effs:
            power[name][str(e)] = rates(SCEN[name], e, 20_000)
            print('guc', name, e, power[name][str(e)], f'{time.time() - t0:.0f} sn', flush=True)

    def sha(p):
        with open(p, 'rb') as fh:
            return hashlib.sha256(fh.read()).hexdigest()
    head = subprocess.run(['git', 'rev-parse', 'HEAD'], capture_output=True, text=True).stdout.strip()
    clean = subprocess.run(['git', 'status', '--porcelain'], capture_output=True, text=True).stdout.strip() == ''
    rec = {'question': 'iki duzeyli bootstrap bos durumda nominali tutuyor mu; Holm esiginde gucu (F2 §3 kosu oncesi denetim)',
           'units': U, 'days': N, 'n_boot': B, 'reps': REPS, 'block': L.BLOCK, 'alphas': ALPHAS,
           'mc_se_at_0_10': float(np.sqrt(0.1 * 0.9 / REPS)),
           'scenarios': {k: list(v) for k, v in SCEN.items()},
           'scenario_params': ['tohum etkisi sd', 'gunluk gurultu sd', 'piyasa duyarliligi sd'],
           'noise': {'market_sd': MKT_SD, 'unit_sd': UNIT_SD, 'noise_sd': NOISE_SD},
           'null_rejection': null, 'power': power,
           'limits': 'gunler bagimsiz ve Gauss (otokorelasyon ve oynaklik kumelenmesi yok); oranlar bu gurultu duzeyine ozgu',
           'script_sha256': sha(os.path.abspath(__file__)),
           'lib_sha256': sha(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'f3_lib.py')),
           'commit': head, 'clean': clean, 'seconds': round(time.time() - t0, 1)}
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, 'w', encoding='utf-8') as fh:
        json.dump(rec, fh, indent=1, ensure_ascii=False)
    print('->', OUT.replace('\\', '/'))


if __name__ == '__main__':
    main()
