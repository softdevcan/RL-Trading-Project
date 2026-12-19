"""Faz 12 F7: cok ufuklu sinyal kapisi (tasarim docs/development/phase-12-f7-signal-gate.md). ANA venv, CPU, RL egitimi YOK.

Soru: 5 ya da 20 islem gunluk ufukta, gunluk fiyat verisinden kurulan ozellikler hangi hissenin digerlerinden iyi gidecegini
(a) sifirdan ayirt edilebilir ve (b) maliyeti karsilayacak kadar ongoruyor mu? Yeni RL nesli egitmenin on kosulu.

Veri 2020-12-31'de KESILIR (2021+ bellege bile alinmaz). Yuruyen pencere: 2016..2020'nin her yili, yalniz onceki yillarla
uydurulan modelle (hedefi sinama yilina tasan satirlar atilir). Zamanlama ortamla ayni: karar t kapanisi, islem t+1 acilisi,
hedef log Of[t+1+h]/Of[t+1] (gunun kesitsel ortalamasindan fark).

  --calibrate : hisse etiketleri karistirilmis hedefle olcek; yanlis alarm, esik ve guc. GERCEK SONUC YAZILMAZ.
  --self-test : nedensellik, bolme, defter ve kahin denetimleri (gercek sinyal yazilmaz).
  --read      : kapi okumasi, BIR KEZ (cikti varsa durur; esik kalibrasyon dosyasindan).

    venv/Scripts/python scripts/marl/f7_signal_gate.py --calibrate --out docs/development/measurements/phase12-f7/calibration.json
    venv/Scripts/python scripts/marl/f7_signal_gate.py --read --calibration <yukaridaki> --out docs/development/measurements/phase12-f7/reading.json
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time

for _v in ('OMP_NUM_THREADS', 'MKL_NUM_THREADS', 'OPENBLAS_NUM_THREADS'):
    os.environ.setdefault(_v, '1')     # kalibrasyon surec basina tek is parcacigi

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT)

import numpy as np  # noqa: E402

from marl import obs_spec as OS  # noqa: E402
from marl import panel as PN  # noqa: E402
from marl import sim_ledger as SL  # noqa: E402
from marl.selection import excess_sharpe  # noqa: E402

PANEL = os.path.join('data', 'marl', 'panel_m8.npz')
CUT = '2020-12-31'                     # bundan sonraki satirlar okunmaz
TEST_YEARS = (2016, 2017, 2018, 2019, 2020)
HORIZONS = (5, 20)                     # karar ufuklari; 1 yalniz betimsel
SLOW = ('mom120', 'mom250', 'vol120', 'beta120')
ALPHA = 1.0                            # ridge, F1b sondasiyla ayni
MIN_NAMES = 10
T_FLOOR = 1.96                         # esik = max(T_FLOOR, karistirilmis etikette %97,5 nokta)
MIN_YEARS_POS = 4
MIN_DSR = 0.20                         # ust besli - 1/N, 20 bps sonrasi Sharpe farki
N_PERM, N_PLANT = 2000, 400             # esik icin karistirma; bunlarin ilk N_PLANT'inde ekili sinyal de olculur
N_CHUNK = 7                            # ufuk basina surec
N_LEDGER = {5: 140, 20: 70}            # kosul iii'nin bos dagilimi: karistirilmis etiketle secim, gercek defter
PLANTED = (0.02, 0.03, 0.04, 0.06)


# ---------- veri ----------
def load_cut() -> dict:
    arr = PN.load_npz(PANEL)
    dates = np.asarray([str(d)[:10] for d in arr['dates']])
    T = int((dates <= CUT).sum())
    out = {k: (np.asarray(v)[:T] if isinstance(v, np.ndarray) and v.shape[:1] == (len(dates),) else v) for k, v in arr.items()}
    assert str(out['dates'][-1])[:10] <= CUT and len(out['dates']) == T == out['close'].shape[0]
    return out


def slow_features(close_f: np.ndarray, valid: np.ndarray) -> np.ndarray:
    """[T, N, 4]; satir t yalniz <= t. mom: son 20 gun haric; beta: esit agirlikli piyasaya gore 120 gun."""
    lc = np.log(close_f)
    r1 = np.full_like(lc, np.nan)
    r1[1:] = lc[1:] - lc[:-1]
    T, N = lc.shape
    f = np.full((T, N, 4), np.nan)
    for j, k in enumerate((120, 250)):
        f[k:, :, j] = lc[k - 20:T - 20] - lc[:T - k]
    ok1 = np.isfinite(r1) & valid
    mkt = np.where(ok1, r1, 0).sum(1) / np.maximum(ok1.sum(1), 1)
    for t in range(120, T):
        x, m = r1[t - 119:t + 1], mkt[t - 119:t + 1]
        f[t, :, 2] = x.std(0)                              # eksik gun NaN yayar
        mc = m - m.mean()
        f[t, :, 3] = (x * mc[:, None]).sum(0) / max(float((mc ** 2).sum()), 1e-12)
    return f


class Data:
    def __init__(self):
        arr = load_cut()
        self.mk = SL.Market(arr)
        self.sha = arr['sha256']
        px = self.mk.px
        self.dates = np.asarray([str(d)[:10] for d in arr['dates']])
        self.year = np.asarray([int(d[:4]) for d in self.dates])
        feat, ok = OS.compute_raw_features(arr)
        slow = slow_features(px['close'], px['valid'])
        self.ok, self.feat = ok, np.concatenate([feat, slow], axis=-1)
        self.T, self.N = ok.shape
        self.logo = np.log(px['open'])
        self.valid = px['valid']
        self.names = tuple(OS.FEATURES_V1) + SLOW

    def target(self, h: int):
        """y[t] = log Of[t+1+h]/Of[t+1]; uclar gercek islem gunu degilse gecersiz."""
        y = np.full((self.T, self.N), np.nan)
        y[:self.T - 1 - h] = self.logo[1 + h:] - self.logo[1:self.T - h]
        v = np.zeros_like(self.ok)
        v[:self.T - 1 - h] = self.valid[1:self.T - h] & self.valid[1 + h:]
        return y, v & np.isfinite(y)


def znorm(feat, ok, rows):
    m = ok & rows[:, None]
    z = np.zeros_like(feat)
    for j in range(feat.shape[-1]):
        x = feat[..., j]
        mm = m & np.isfinite(x)
        sd = x[mm].std()
        z[..., j] = np.where(ok & np.isfinite(x), np.clip((x - x[mm].mean()) / (sd if sd > 0 else 1.0), -OS.CLIP, OS.CLIP), 0.0)
    return z


def demean(y, m):
    mu = np.where(m, y, 0).sum(1) / np.maximum(m.sum(1), 1)
    return np.where(m, y - mu[:, None], 0.0)


def folds(d: Data, h: int):
    """(yil, uydurma satirlari, sinama satirlari). Uydurmanin hedefi (t+1+h) sinama yilinin ilk satirina ulasmaz."""
    for Y in TEST_YEARS:
        first = int(np.flatnonzero(d.year == Y)[0])
        fit = np.zeros(d.T, bool)
        fit[OS.WARMUP_ROWS:first - 1 - h] = True
        te = (d.year == Y) & (np.arange(d.T) + 1 + h < d.T)
        assert np.flatnonzero(fit)[-1] + 1 + h < first
        yield Y, fit, te


def ridge_fit(X, y):
    Xc, yc = X - X.mean(0), y - y.mean()
    return np.linalg.solve(Xc.T @ Xc + ALPHA * np.eye(X.shape[1]), Xc.T @ yc)


def daily_ic(pred, y, m):
    """Gun basina kesitsel Spearman; gecerli hisse < MIN_NAMES ise NaN."""
    ra = np.where(m, pred, np.inf).argsort(1).argsort(1).astype(float)
    rb = np.where(m, y, np.inf).argsort(1).argsort(1).astype(float)
    n = m.sum(1).astype(float)
    with np.errstate(invalid='ignore', divide='ignore'):
        mu = (n - 1) / 2
        cov = (np.where(m, (ra - mu[:, None]) * (rb - mu[:, None]), 0)).sum(1)
        var = n * (n ** 2 - 1) / 12
        ic = cov / var
    return np.where(n >= MIN_NAMES, ic, np.nan)


def hac_t(x, lag):
    x = x[np.isfinite(x)]
    n, e = len(x), x - x.mean()
    s = float(e @ e) / n
    for k in range(1, lag + 1):
        s += 2 * (1 - k / (lag + 1)) * float(e[k:] @ e[:-k]) / n
    return float(x.mean()), float(np.sqrt(max(s, 1e-18) / n))


# ---------- kapinin istatistigi ----------
def fold_designs(d: Data, h: int, cols=None):
    """Her yil icin z'ler bir kez kurulur (etiket karistirmada yeniden kullanilir)."""
    feat = d.feat if cols is None else d.feat[..., cols]
    return [(Y, fit, te, znorm(feat, d.ok, fit)) for Y, fit, te in folds(d, h)]


def oos_predict(d, designs, y_cs, m, model=None):
    pred = np.full((d.T, d.N), np.nan)
    coefs = {}
    for Y, fit, te, z in designs:
        fm = m & fit[:, None]
        if model is None:
            b = ridge_fit(z[fm], y_cs[fm])
            pred[te] = z[te] @ b
            coefs[Y] = b
        else:
            mod = model()
            mod.fit(z[fm], y_cs[fm])
            pred[te] = mod.predict(z[te].reshape(-1, z.shape[-1])).reshape(-1, d.N)
    return pred, coefs


def ic_stats(d, pred, y, m, h):
    te = np.isfinite(pred).all(1)
    ic = np.full(d.T, np.nan)
    ic[te] = daily_ic(pred[te], y[te], m[te])
    mean, se = hac_t(ic, 2 * h)
    by = {int(Y): float(np.nanmean(ic[d.year == Y])) for Y in TEST_YEARS}
    return {'ic_mean': mean, 'se_hac': se, 't_hac': mean / se, 'n_days': int(np.isfinite(ic).sum()), 'by_year': by,
            'years_pos': int(sum(v > 0 for v in by.values()))}


# ---------- ekonomik olcut: ayni defter cekirdegi ----------
class Scheduled:
    """Baslangicta ve h gunde bir hedef; arada islem yok (hedef = kaymis agirlik)."""

    def __init__(self, pick, h, phase):
        self.pick, self.h, self.phase = pick, h, phase
        self.sid = 'f7'

    def target(self, mk, st, t, g_on, rf):
        if t == st.start_row or (t - st.start_row) % self.h == self.phase:
            w = self.pick(t)
            if w is not None:
                return w
        drift = st.w * np.concatenate([[1.0 + rf], g_on])
        return drift / drift.sum()


def picks(d, pred, m_dec):
    def top(t):
        k = np.flatnonzero(m_dec[t] & np.isfinite(pred[t]))
        if k.size < MIN_NAMES:
            return None
        w = np.zeros(d.N + 1)
        q = k.size // 5
        w[1 + k[np.argsort(pred[t, k])[-q:]]] = 1.0 / q
        return w

    def ew(t):
        v = d.valid[t]
        return np.r_[0.0, v / max(v.sum(), 1)]
    return top, ew


def run_phases(d, pick, h, cost):
    s = int(np.flatnonzero(d.year == TEST_YEARS[0])[0])
    e = d.T - 1
    old, R, rf, tau = d.mk.cost, [], None, []
    d.mk.cost = cost
    try:
        for p in range(h):
            _, rows = SL.run(d.mk, Scheduled(pick, h, p), SL.LedgerState.start(s, d.N), e)
            x = SL.series(rows)
            R.append(x['R'])
            rf = x['rf']
            tau.append(float(x['turnover'][1:].mean()))
    finally:
        d.mk.cost = old
    return np.mean(R, axis=0), rf, float(np.mean(tau))


def economics(d, pred, h):
    from evaluation.sharpe_tests import sharpe_diff_hac
    top, ew = picks(d, pred, d.ok)
    out = {}
    for tag, cost in (('net20', d.mk.cost), ('gross', 0.0)):
        a, rf, ta = run_phases(d, top, h, cost)
        b, _, tb = run_phases(d, ew, h, cost)
        sa, sb = excess_sharpe(a, rf), excess_sharpe(b, rf)
        yr = d.year[-len(a):]
        out[tag] = {'sr_top': sa, 'sr_ew': sb, 'dsr': sa - sb, 'turnover_top': ta, 'turnover_ew': tb,
                    'dsr_by_year': {int(Y): excess_sharpe(a[yr == Y], rf[yr == Y]) - excess_sharpe(b[yr == Y], rf[yr == Y])
                                    for Y in TEST_YEARS}}
        if tag == 'net20':
            out[tag]['hac'] = {k: v for k, v in sharpe_diff_hac(a - rf, b - rf).items() if isinstance(v, (int, float, str, bool))}
    return out


def quick_active(d, pred, y, m, h, cost):
    """Kalibrasyon icin hizli yaklasim (defter degil): ust besli - esit agirlik, h gunluk dilimler, yillik net etkin getiri."""
    te = np.flatnonzero(np.isfinite(pred).all(1) & (m.sum(1) >= MIN_NAMES))
    q = np.maximum(m[te].sum(1) // 5, 1)
    rank = np.where(m[te], -pred[te], np.inf).argsort(1).argsort(1)
    w = (rank < q[:, None]) / q[:, None]
    act = (w * np.where(m[te], y[te], 0)).sum(1) - np.where(m[te], y[te], 0).sum(1) / m[te].sum(1)
    turn = np.abs(w[h:] - w[:-h]).sum(1)
    return float(252 / h * (act.mean() - cost * turn.mean()))


# ---------- modlar ----------
def calibrate_chunk(h: int, chunk: int, n_perm: int, n_plant: int, n_ledger: int) -> tuple[list, dict, list]:
    """Etiket karistirma: hisse sutunlari butun donem icin ayni permutasyonla kayar (zaman bagimliligi ve piyasa yolu
    korunur, ozellik-getiri eslesmesi bozulur). Ekili sinyal: rastgele ozellik bilesimi f, y' = y_perm + b sd f."""
    d = Data()
    rng = np.random.default_rng([20261219, h, chunk])
    y, v = d.target(h)
    des = fold_designs(d, h)
    zall = znorm(d.feat, d.ok, np.arange(d.T) >= OS.WARMUP_ROWS)
    te = np.isin(d.year, TEST_YEARS) & (np.arange(d.T) + 1 + h < d.T)
    base, plant, led = [], {b: [] for b in PLANTED}, []
    b_ew, rf, _ = run_phases(d, picks(d, np.zeros((d.T, d.N)), d.ok)[1], h, d.mk.cost)
    for r in range(n_perm):
        p = rng.permutation(d.N)
        while (p == np.arange(d.N)).mean() > 0.1:
            p = rng.permutation(d.N)
        yp, m = y[:, p], d.ok & v[:, p]
        yc = demean(yp, m)
        pr = oos_predict(d, des, yc, m)[0]
        s = ic_stats(d, pr, yp, m, h)
        base.append((s['ic_mean'], s['t_hac'], s['years_pos']))
        if r < n_ledger:
            led.append(excess_sharpe(run_phases(d, picks(d, pr, d.ok)[0], h, d.mk.cost)[0], rf) - excess_sharpe(b_ew, rf))
        if r >= n_plant:
            continue
        n = np.maximum(m.sum(1), 1)
        f = demean(zall @ rng.standard_normal(zall.shape[-1]), m)
        f = f / np.maximum(np.sqrt((f ** 2).sum(1) / n), 1e-12)[:, None]
        sdy = np.sqrt((yc ** 2).sum(1) / n)
        for b in PLANTED:
            yb = np.where(m, yc + b * sdy[:, None] * f, 0.0)
            pr = oos_predict(d, des, demean(yb, m), m)[0]
            s = ic_stats(d, pr, yb, m, h)
            o = ic_stats(d, np.where(te[:, None], f, np.nan), yb, m, h)
            plant[b].append((o['ic_mean'], s['ic_mean'], s['t_hac'], s['years_pos'], quick_active(d, pr, yb, m, h, d.mk.cost)))
    return base, plant, led


def calibrate(n_perm: int, n_plant: int) -> dict:
    from concurrent.futures import ProcessPoolExecutor
    jobs = [(h, c, n_perm // N_CHUNK + 1, n_plant // N_CHUNK + 1, N_LEDGER[h] // N_CHUNK) for h in HORIZONS for c in range(N_CHUNK)]
    with ProcessPoolExecutor(len(jobs)) as ex:
        parts = list(ex.map(calibrate_chunk, *zip(*jobs)))
    out = {}
    for h in HORIZONS:
        mine = [r for j, r in zip(jobs, parts) if j[0] == h]
        B = np.asarray([x for base, _, _ in mine for x in base])
        thr = max(T_FLOOR, float(np.quantile(B[:, 1], 0.975)))
        cell = {'n_perm': len(B), 'null_ic_mean': float(B[:, 0].mean()), 'null_ic_sd': float(B[:, 0].std(ddof=1)),
                'size_at_1_96': float((B[:, 1] >= T_FLOOR).mean()), 't_threshold': thr,
                'size_gate': float(((B[:, 1] >= thr) & (B[:, 2] >= MIN_YEARS_POS)).mean()), 'power': {}}
        L = np.asarray([x for _, _, led in mine for x in led])
        cell['null_net_dsr'] = {'n': len(L), 'mean': float(L.mean()), 'sd': float(L.std(ddof=1)), 'p_ge_threshold': float((L >= MIN_DSR).mean())}
        for b in PLANTED:
            P = np.asarray([x for _, pl, _ in mine for x in pl[b]])
            cell['power'][str(b)] = {'n': len(P), 'oracle_ic': float(P[:, 0].mean()), 'model_ic': float(P[:, 1].mean()),
                                     'model_active_net_pct_per_year': 100 * float(P[:, 4].mean()),
                                     'p_gate': float(((P[:, 2] >= thr) & (P[:, 3] >= MIN_YEARS_POS)).mean())}
        out[h] = cell
    return out


def read(d: Data, calib: dict) -> dict:
    out = {'decision': {}, 'descriptive': {}}
    for h in HORIZONS + (1,):
        y, v = d.target(h)
        m = d.ok & v
        yc = demean(y, m)
        pred, coefs = oos_predict(d, fold_designs(d, h), yc, m)
        s = ic_stats(d, pred, y, m, h)
        s['economics'] = economics(d, pred, h)
        s['coef_by_year'] = {str(Y): dict(zip(d.names, np.round(b, 6).tolist())) for Y, b in coefs.items()}
        k11 = list(range(len(OS.FEATURES_V1)))
        s11 = ic_stats(d, oos_predict(d, fold_designs(d, h, k11), yc, m)[0], y, m, h)
        out['descriptive'].setdefault('ridge_11_features', {})[h] = s11
        if h == 1:
            out['descriptive']['ridge_h1'] = s
            continue
        thr = calib[str(h)]['t_threshold']
        c = {'i_ic': bool(s['t_hac'] >= thr), 'ii_years': bool(s['years_pos'] >= MIN_YEARS_POS),
             'iii_net_dsr': bool(s['economics']['net20']['dsr'] >= MIN_DSR)}
        s.update(t_threshold=thr, conditions=c)
        out['decision'][h] = s
        from sklearn.ensemble import HistGradientBoostingRegressor
        hp, _ = oos_predict(d, fold_designs(d, h), yc, m, lambda: HistGradientBoostingRegressor(max_iter=200, random_state=0))
        out['descriptive'].setdefault('hgb', {})[h] = ic_stats(d, hp, y, m, h)
    cs = [s['conditions'] for s in out['decision'].values()]
    sig = [c['i_ic'] and c['ii_years'] for c in cs]
    out['label'] = ('GECTI' if any(a and c['iii_net_dsr'] for a, c in zip(sig, cs)) else
                    'SINYAL_VAR_EKONOMIK_DEGERI_GOSTERILEMEDI' if any(sig) else 'SINYAL_SAPTANMADI')
    s0 = int(np.flatnonzero(d.year == TEST_YEARS[0])[0])
    out['descriptive']['rules_net20_sr'] = {}
    for k in ('ew', 'bh', 'minvar', 'hrp'):
        x = SL.series(SL.run(d.mk, SL.RuleStrategy(k), SL.LedgerState.start(s0, d.N), d.T - 1)[1])
        out['descriptive']['rules_net20_sr'][k] = excess_sharpe(x['R'], x['rf'])
    return out


def self_test(d: Data) -> None:
    """Gercek sinyal yazilmaz: yalniz kahin (hedefin kendisi) ve yapisal denetimler."""
    # 1 nedensellik: panel t0'da kesilince t0 ozellikleri ayni
    arr = load_cut()
    for t0 in (700, 1500):
        cut = {k: (v[:t0 + 1] if isinstance(v, np.ndarray) and v.shape[:1] == (d.T,) else v) for k, v in arr.items()}
        px = SL.Market(cut).px
        f = np.concatenate([OS.compute_raw_features(cut)[0], slow_features(px['close'], px['valid'])], -1)
        np.testing.assert_allclose(f[t0], d.feat[t0], rtol=1e-9, atol=1e-12, equal_nan=True)
    # 2 bolme: uydurma hedefi sinama yilina ulasmaz, sinama hedefi kesilen panelin disina cikmaz
    for h in HORIZONS + (1,):
        y, v = d.target(h)
        for Y, fit, te in folds(d, h):
            assert d.year[np.flatnonzero(fit)[-1] + 1 + h] < Y and np.flatnonzero(te)[-1] + 1 + h < d.T
        t0 = 1000
        i = int(np.flatnonzero(v[t0])[0])
        assert abs(y[t0, i] - np.log(d.mk.px['open'][t0 + 1 + h, i] / d.mk.px['open'][t0 + 1, i])) < 1e-12
    # 3 defter: h = 1 takvimli 1/N, bugunku gunluk 1/N kuraliyla ayni seri
    _, ew = picks(d, np.zeros((d.T, d.N)), d.ok)
    a, _, _ = run_phases(d, ew, 1, d.mk.cost)
    s0 = int(np.flatnonzero(d.year == TEST_YEARS[0])[0])
    b = SL.series(SL.run(d.mk, SL.RuleStrategy('ew'), SL.LedgerState.start(s0, d.N), d.T - 1)[1])['R']
    np.testing.assert_allclose(a, b, atol=1e-12)
    # 4 kahin: tahmin = hedef -> IC 1, ust besli 1/N'i acik farkla gecer; tersi gecemez; maliyet farki dogru yonde
    for h in HORIZONS:
        y, v = d.target(h)
        m = d.ok & v
        te = np.isin(d.year, TEST_YEARS) & (np.arange(d.T) + 1 + h < d.T)
        pr = np.where(te[:, None], np.where(m, y, -9.0), np.nan)
        assert ic_stats(d, pr, y, m, h)['ic_mean'] > 0.999
        up, dn = economics(d, pr, h), economics(d, -pr, h)
        assert up['net20']['dsr'] > 2 and dn['net20']['dsr'] < -2 and up['gross']['dsr'] > up['net20']['dsr']
        print('  kahin h', h, {k: round(up[k]['dsr'], 2) for k in up}, 'devir', round(up['net20']['turnover_top'], 3))
    # 5 IC ve HAC: scipy / elle karsilastirma
    from scipy.stats import spearmanr
    rng = np.random.default_rng(0)
    x, z, k = rng.normal(size=(3, 30)), rng.normal(size=(3, 30)), rng.random((3, 30)) > 0.2
    for r in range(3):
        assert abs(daily_ic(x, z, k)[r] - spearmanr(x[r, k[r]], z[r, k[r]])[0]) < 1e-12
    q = rng.normal(size=500)
    assert abs(hac_t(q, 0)[1] - q.std() / np.sqrt(500)) < 1e-12
    print('oz-test: 5/5 gecti')


def main() -> None:
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument('--calibrate', action='store_true')
    g.add_argument('--read', action='store_true')
    g.add_argument('--self-test', action='store_true')
    ap.add_argument('--calibration')
    ap.add_argument('--n-perm', type=int, default=N_PERM)
    ap.add_argument('--out')
    a = ap.parse_args()
    if a.self_test:
        os.chdir(ROOT)
        return self_test(Data())
    if not a.out or (a.read and not a.calibration):
        ap.error('--out (ve --read icin --calibration) gerekli')
    if a.read and os.path.exists(a.out):
        raise SystemExit(f"okuma zaten yapilmis: {a.out}")
    os.chdir(ROOT)
    t0, d = time.time(), Data()
    with open(os.path.abspath(__file__), 'rb') as fh:
        sha = hashlib.sha256(fh.read().replace(b'\r\n', b'\n')).hexdigest()
    rec = {'mode': 'read' if a.read else 'calibrate', 'panel_sha256': d.sha, 'script_sha256_lf': sha,
           'last_row_read': str(d.dates[-1]), 'test_years': TEST_YEARS, 'features': d.names}
    if a.read:
        with open(a.calibration, encoding='utf-8') as fh:
            cal = json.load(fh)
        if cal['script_sha256_lf'] != sha:
            raise SystemExit("betik kalibrasyondan sonra degismis; once yeniden kalibre et")
        rec['results'] = read(d, cal['results'])
    else:
        rec['results'] = calibrate(a.n_perm, N_PLANT)
        s0 = int(np.flatnonzero(d.year == TEST_YEARS[0])[0])
        x = SL.series(SL.run(d.mk, SL.RuleStrategy('ew'), SL.LedgerState.start(s0, d.N), d.T - 1)[1])
        rec['ew_vol_pct_per_year'] = 100 * float(np.std(x['R'], ddof=1) * np.sqrt(252))        # etkin getiri -> Sharpe farki olcegi
    rec['seconds'] = round(time.time() - t0, 1)
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    with open(a.out, 'w', encoding='utf-8', newline='\n') as fh:
        json.dump(rec, fh, ensure_ascii=False, indent=1)
    if a.read:
        print(rec['results']['label'])
        for h, s in rec['results']['decision'].items():
            print(h, {k: s[k] for k in ('ic_mean', 't_hac', 't_threshold', 'years_pos', 'by_year', 'conditions')},
                  s['economics']['net20']['dsr'], s['economics']['gross']['dsr'])
    else:
        print(json.dumps(rec['results'], indent=1))
    print('sn', rec['seconds'])


if __name__ == '__main__':
    main()
