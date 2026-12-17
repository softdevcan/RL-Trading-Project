"""
Faz 12 F1/F1b — egitim dinamigi teshisinin saf hesaplari (scripts/marl/f1_lib.py). Ana venv; torch/BenchMARL YOK.

Kontroller:
  1. Pencere bekcisi: yalniz 2021 kati; egitim 2019 sonunda biter, dogrulama 2020, test satirlari pencerelere girmez;
     baska kat reddedilir.
  2. Karar tablosu (tasarim §3 Tablo 1): artis/duz/dusus siniflari ve A-D satirlari; tek tohumda 'belirsiz'.
  3. Secim gurultusu: baskin bir kontrol noktasi bootstrap'ta hep secilir, yarilar ayni; ozdes noktalarda secim yayilir.
  4. Odul ayrisimi: r/scale = (1-a) X + a k kimligi; maliyetsiz gunde maliyet payi 0.
  5. Optimizasyon bayraklari: KL eylem boyutuna bolunur (S-esm N=30), esikler.

Calistirma:
    python tests/test_f1_lib.py
"""

import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "scripts", "marl"))

import f1_lib as L  # noqa: E402

passed, failed = 0, 0


def check(name, cond, detail=""):
    global passed, failed
    if cond:
        passed += 1
        print(f"[OK] {name}")
    else:
        failed += 1
        print(f"[FAIL] {name} {detail}")


# 1. Pencere bekcisi (sentetik is gunu takvimi 2013-06..2022-06)
dates = np.array([str(d) for d in np.arange(np.datetime64('2013-06-03'), np.datetime64('2022-06-30'))
                  if np.is_busday(d)])
rows = L.fold_rows(dates, 59)
tr, va, te = rows['train'], rows['val'], rows['test_refused']
check("1a egitim 2019 sonunda biter", dates[tr[1]] <= '2019-12-31' and dates[tr[1] + 1] >= '2020-01-01')
check("1b dogrulama karar satirlari 2020'yi kapsar, teste degmez",
      dates[va[0] + 1] >= '2020-01-01' and dates[va[1]] <= '2020-12-31' and va[1] <= te[0])
try:
    L.fold_rows(dates, 59, fold='2022')
    check("1c baska kat reddedilir", False)
except L.WindowGuardError:
    check("1c baska kat reddedilir", True)

# 2. Karar tablosu
up = {'mean': 0.6, 'se_seed': 0.1, 'n': 4, 'n_pos': 4}
flat = {'mean': 0.1, 'se_seed': 0.2, 'n': 4, 'n_pos': 2}
down = {'mean': -0.6, 'se_seed': 0.1, 'n': 4, 'n_pos': 0}
noisy_up = {'mean': 0.6, 'se_seed': 0.4, 'n': 4, 'n_pos': 3}       # > 0,3 ama 2 SE'yi gecmiyor -> duz
check("2a A/B/C/D satirlari",
      (L.classify(up, up), L.classify(up, flat), L.classify(flat, up), L.classify(down, up), L.classify(noisy_up, up))
      == ('A_ogreniyor_genelliyor', 'B_ogreniyor_genellemiyor', 'C_ogrenmiyor', 'D_egitim_sharpe_dusuruyor',
          'C_ogrenmiyor'))
check("2b tek tohum belirsiz", L.classify({'mean': 1.0, 'se_seed': None, 'n': 1, 'n_pos': 1}, up) == 'belirsiz')
check("2c Tablo 5: 20 bps degisir, maliyetsiz duz -> yalniz devir",
      (L.turnover_reading(down, flat), L.turnover_reading(up, up), L.turnover_reading(flat, flat))
      == ('yalniz_devir', 'brut_getiri_degisiyor', 'degisim_yok'))

# 3. Secim gurultusu
rng = np.random.default_rng(1)
base = rng.normal(0, 0.01, size=(1, 250))
R = np.vstack([base + rng.normal(0, 0.002, size=(1, 250)) for _ in range(5)])
R[3] += 0.004                                                       # baskin nokta
rf = np.zeros_like(R)
bs = L.block_bootstrap_selection(R, rf, n_boot=300)
sh = L.split_half(R, rf)
check("3a baskin nokta bootstrap'ta secilir", bs['observed_argmax'] == 3 and bs['p_observed_argmax'] > 0.9, bs)
check("3b baskin noktada yarilarin argmax'i ayni", sh['argmax_same'], sh)
same = np.vstack([base[0] + rng.normal(0, 0.01, size=250) for _ in range(8)])     # ayni dagilim, fark yok
bs2 = L.block_bootstrap_selection(same, np.zeros_like(same), n_boot=300)
check("3c fark yokken secim yayilir", bs2['effective_choices'] > 3, bs2['effective_choices'])

# 4. Odul ayrisimi
X = np.array([0.01, -0.02, 0.005])
k = np.array([0.002, -0.001, 0.0])
alpha, scale = 0.25, 100.0
reward = scale * ((1 - alpha) * X + alpha * k)
d = L.reward_decomposition(reward, X, R=X, rf=np.zeros(3), turnover=np.zeros(3), alpha=alpha, scale=scale)
check("4a kimlik: odul = brut + maliyet + alfa", abs(d['reward'] - (d['excess_gross'] + d['cost'] + d['alpha_term'])) < 1e-12
      and abs(d['alpha_term'] - alpha * k.mean()) < 1e-12 and abs(d['cost']) < 1e-12, d)

# 5. Optimizasyon bayraklari
diag = [{'kl_last': 3.0, 'clip_last': 0.25, 'ev': 0.5, 'sat_act': 0.0, 'grad_pi_mean': 1.0} for _ in range(10)]
f30, f1 = L.optimization_flags(diag, act_dims=30), L.optimization_flags(diag, act_dims=1)
check("5a KL eylem boyutuna bolunur", abs(f30['kl_med_per_dim'] - 0.1) < 1e-12 and f30['adim_buyuk'] and f1['adim_buyuk'])
small = [{'kl_last': 1e-4, 'clip_last': 0.01, 'ev': 0.05, 'sat_act': 0.8, 'grad_pi_mean': 1.0} for _ in range(10)]
fs = L.optimization_flags(small)
check("5b adim kucuk, elestirmen zayif, doygun", fs['adim_kucuk'] and fs['elestirmen_zayif'] and fs['doygun']
      and not fs['adim_buyuk'], fs)

print(f"\n{passed} gecti, {failed} kaldi")
sys.exit(1 if failed else 0)
