"""
Faz 12 F0 — egitimsiz politika referansinin saf hesaplari (scripts/marl/f0_lib.py). Ana venv; torch/BenchMARL YOK.

Kontroller:
  1. Pencere bekcisi: 'train' ve 'val' gecer; 'test' adi, test satirlariyla kesisen pencere, dogrulamaya tasan egitim
     penceresi, bos pencere ve test satirlari bilinmeyen durum REDDEDILIR (mutasyon: kesisen pencere yakalanir).
  2. Agirlik metrikleri: tam 1/N -> etkin hisse N, uzaklik 0; tek hisse -> etkin 1; tamamen nakit -> etkin 0, nakit 1.
  3. Maliyetsiz donusum: devir 0 iken maliyetsiz Sharpe = maliyet sonrasi Sharpe; devir > 0 iken buyuk.
  4. Esli ozet: isaret cevirme p'si sabit tohumla deterministik; tek gozlemde SE yok.
  5. Birlestirme: kat x kol ozeti, final - init farki ve egitimsiz H1 farki el hesabiyla ayni.

Calistirma:
    python tests/test_f0_lib.py
"""

import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "scripts", "marl"))

import f0_lib as L  # noqa: E402

passed, failed = 0, 0


def check(name, cond, detail=""):
    global passed, failed
    if cond:
        passed += 1
        print(f"[OK] {name}")
    else:
        failed += 1
        print(f"[FAIL] {name} {detail}")


def raises(fn, *a):
    try:
        fn(*a)
    except L.WindowGuardError:
        return True
    return False


# 1. Pencere bekcisi (M8 2026 katinin gercek satirlari)
train, val, test = (59, 2899), (2899, 3150), (3150, 3357)
check("bekci: train gecer", L.window_rows("train", train, val, test) == train)
check("bekci: val gecer", L.window_rows("val", train, val, test) == val)
check("bekci: 'test' adi reddedilir", raises(L.window_rows, "test", train, val, test))
check("bekci: teste tasan dogrulama reddedilir (mutasyon)", raises(L.window_rows, "val", train, (2899, 3200), test))
check("bekci: dogrulamaya tasan egitim reddedilir", raises(L.window_rows, "train", (59, 2950), val, test))
check("bekci: bos pencere reddedilir", raises(L.window_rows, "val", train, (3000, 3000), test))
check("bekci: test satirlari bilinmiyorsa okuma yok", raises(L.window_rows, "val", train, val, None))

# 2. Agirlik metrikleri
N = 30
W_eq = np.tile(np.r_[0.0, np.full(N, 1.0 / N)], (5, 1))
m = L.weight_metrics(W_eq)
check("agirlik: 1/N etkin hisse = N", abs(m["eff_n"] - N) < 1e-9, m)
check("agirlik: 1/N uzaklik = 0", abs(m["dist_1n"]) < 1e-12, m)
W_one = np.zeros((4, N + 1)); W_one[:, 1] = 1.0
m1 = L.weight_metrics(W_one)
check("agirlik: tek hisse etkin = 1", abs(m1["eff_n"] - 1.0) < 1e-12, m1)
W_cash = np.zeros((3, N + 1)); W_cash[:, 0] = 1.0
mc = L.weight_metrics(W_cash)
check("agirlik: tamamen nakit etkin = 0, nakit = 1, uzaklik = 1", mc["eff_n"] == 0.0 and mc["cash"] == 1.0
      and abs(mc["dist_1n"] - 1.0) < 1e-12, mc)

# 3. Maliyetsiz donusum
rng = np.random.default_rng(1)
R = rng.normal(0.0005, 0.01, 300)
X = R - 0.0001
s0 = L.score_series(R, X, np.zeros(300))
check("skor: devir 0 -> maliyetsiz = maliyet sonrasi", abs(s0["sr"] - s0["sr_0bps"]) < 1e-12, s0)
s1 = L.score_series(R, X, np.full(300, 0.5))
check("skor: devir > 0 -> maliyetsiz daha buyuk", s1["sr_0bps"] > s1["sr"], s1)

# 4. Esli ozet
p1 = L.paired([0.1, 0.2, -0.05, 0.15])
p2 = L.paired([0.1, 0.2, -0.05, 0.15])
check("esli: deterministik", p1 == p2 and p1["n_pos"] == 3 and p1["n"] == 4, p1)
check("esli: tek gozlemde SE yok", L.paired([0.3])["se_seed"] is None)

# 5. Birlestirme
def rec(arm, seed, init_tr, fin_tr, init_v):
    pt = lambda sr: {"sr": sr, "sr_0bps": sr, "turnover": 0.2, "eff_n": 10.0, "dist_1n": 0.3, "cash": 0.0}  # noqa: E731
    return {"fold": 2026, "arm": arm, "seed": seed,
            "points": {"init": {"train": pt(init_tr), "val": pt(init_v)}, "final": {"train": pt(fin_tr), "val": pt(init_v)}}}


recs = [rec("M-none", "s201", 0.5, 0.7, -0.5), rec("M-none", "s202", 0.4, 0.5, -0.6),
        rec("S-esm", "s201", 0.5, 0.6, -0.7), rec("S-esm", "s202", 0.4, 0.3, -0.8)]
agg = L.aggregate(recs)
fo = agg["folds"]["2026"]
d = fo["arms"]["M-none"]["train.final_minus_init.sr"]
check("birlestirme: M-none egitim final-init = 0,15", abs(d["mean"] - 0.15) < 1e-12, d)
h1 = fo["untrained_contrasts"]["H1.val"]
check("birlestirme: egitimsiz H1 (val) = +0,2", abs(h1["mean"] - 0.2) < 1e-12, h1)
check("birlestirme: kol ortalamasi train.init.sr", abs(fo["arms"]["S-esm"]["train.init.sr"] - 0.45) < 1e-12)

print(f"\n{passed} gecti, {failed} kaldi")
sys.exit(1 if failed else 0)
