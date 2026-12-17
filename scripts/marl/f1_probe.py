"""Faz 12 F1b (3): gozlem sinyali sondasi. ANA venv (numpy + sklearn; marl saf cekirdegi). Egitim YOK, TEST OKUNMAZ.

Soru (plan §4 F1b): politikanin gordugu hisse ozellikleri (marl-obs-v1, 11 ozellik, egitim norm_stats'iyla z) ertesi
yurutme gununun getirisini denetimli bir modelle tahmin ettirebiliyor mu? Hicbir sey bulunamazsa hicbir egitim sureci
yardim etmez; bu da bir bulgudur.

Zamanlama ortamla ayni (`marl.accounting.step_growth`): karar t kapanisinda, islem t+1 acilisinda; kararin etkiledigi getiri
Of[t+2] / Of[t+1] (acilistan acilisa). Iki hedef:
  kesitsel : hissenin log getirisi - o gunun kesitsel ortalamasi (hangi hisse? agirlik dagilimi)
  zamanlama: kesitsel ortalama getiri - rf (piyasa ne zaman? nakit agirligi); girdi ozelliklerin kesitsel ortalamasi
Modeller (ONCEDEN SABIT, tasarim §4): ridge (alpha 1) ve HistGradientBoosting (varsayilan, max_iter 200, tohum 0).
Bolme (yalniz 2021 kati, bekci f1_lib.fold_rows): uydurma = egitim penceresi..2018-12-31, ic sinama = 2019 (egitim
penceresinin son yili), dogrulama = 2020. Birincil olcut: ic sinamada gunluk Spearman IC ortalamasi, t = ort / sd * sqrt(n).

  venv/Scripts/python scripts/marl/f1_probe.py --out results/phase12_f1/probe.json
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT)
sys.path.insert(0, HERE)

import numpy as np  # noqa: E402

import f1_lib as L1  # noqa: E402

PANEL = os.path.join('data', 'marl', 'panel_m8.npz')
INNER_START = '2019-01-01'


def rank_ic(pred: np.ndarray, y: np.ndarray, m: np.ndarray) -> np.ndarray:
    """Gun basina kesitsel Spearman (gecerli hucre >= 5)."""
    out = []
    for t in range(pred.shape[0]):
        k = m[t]
        if k.sum() >= 5:
            v = L1.spearman(pred[t, k], y[t, k])
            if v is not None:
                out.append(v)
    return np.asarray(out)


def summarize_ic(ic: np.ndarray) -> dict:
    if ic.size < 3:
        return {'mean': None, 't': None, 'n_days': int(ic.size)}
    return {'mean': float(ic.mean()), 't': float(ic.mean() / ic.std(ddof=1) * np.sqrt(ic.size)), 'n_days': int(ic.size),
            'frac_pos': float((ic > 0).mean())}


def quintile_spread(pred, y_raw, m, cost_one_way: float = L1.C1) -> dict:
    """Ust - alt besli esit agirlikli gunluk getiri (brut) ve devirle maliyet sonrasi; yillik Sharpe."""
    gross, turn, prev = [], [], None
    for t in range(pred.shape[0]):
        k = np.flatnonzero(m[t])
        if k.size < 10:
            continue
        q = max(1, k.size // 5)
        order = k[np.argsort(pred[t, k])]
        lo, hi = order[:q], order[-q:]
        w = np.zeros(pred.shape[1])
        w[hi], w[lo] = 1.0 / q, -1.0 / q
        gross.append(float(np.expm1(y_raw[t, hi]).mean() - np.expm1(y_raw[t, lo]).mean()))
        turn.append(0.0 if prev is None else float(np.abs(w - prev).sum()))
        prev = w
    g, tau = np.asarray(gross), np.asarray(turn)
    net = g - cost_one_way * tau

    def sr(x):
        return None if x.size < 3 or x.std(ddof=1) == 0 else float(x.mean() / x.std(ddof=1) * np.sqrt(252))
    return {'gross_sr': sr(g), 'net_sr': sr(net), 'gross_daily_bps': float(g.mean() * 1e4) if g.size else None,
            'turnover': float(tau[1:].mean()) if tau.size > 1 else None, 'n_days': int(g.size)}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', required=True)
    a = ap.parse_args()
    os.chdir(ROOT)
    from sklearn.ensemble import HistGradientBoostingRegressor
    from sklearn.linear_model import Ridge

    from marl import obs_spec as OS
    from marl import panel as PN
    from marl.accounting import fill_prices

    t0 = time.time()
    arr = PN.load_npz(PANEL)
    dates = np.asarray(arr['dates'])
    rows = L1.fold_rows(dates, OS.WARMUP_ROWS)                  # bekci: test (2021) reddedilir
    tr0, tr1 = rows['train']
    v0, v1 = rows['val']
    inner0 = int(np.flatnonzero(dates < INNER_START)[-1])     # 2018'in son karar satiri
    feat, ok = OS.compute_raw_features(arr)
    fit_mask = np.zeros(len(dates), bool)
    fit_mask[tr0:inner0 + 1] = True                            # norm yalniz uydurma satirlarindan
    stats = OS.fit_norm_stats(feat, ok, fit_mask)
    z = OS.normalize(feat, ok, stats)                         # [T, N, F], gecersiz = 0
    px = fill_prices(arr['open'], arr['close'])
    of, valid = px['open'], px['valid']
    T, N = valid.shape
    y = np.full((T, N), np.nan)
    with np.errstate(invalid='ignore', divide='ignore'):
        y[:-2] = np.log(of[2:] / of[1:-1])                     # karar t -> Of[t+2]/Of[t+1]
    yok = np.zeros((T, N), bool)
    yok[:-2] = valid[1:-1] & valid[2:]
    m = ok & yok & np.isfinite(y)
    xs_mean = np.where(m, y, 0).sum(1) / np.maximum(m.sum(1), 1)
    y_cs = y - xs_mean[:, None]
    rf = np.asarray(arr['rf'], float)
    rf_next = np.full(T, np.nan)
    rf_next[:-1] = rf[1:]

    def span(s, e):
        """Karar satirlari [s, e-1): hedef Of[t+2] en fazla satir e'yi (bolumun son kapanis satiri) okur."""
        idx = np.zeros(T, bool)
        idx[s:e - 1] = True
        return idx
    splits = {'fit': span(tr0, inner0), 'inner_2019': span(inner0, tr1), 'val_2020': span(v0, v1)}
    bounds = {'fit': inner0, 'inner_2019': tr1, 'val_2020': v1}
    # bekci: hedefin okudugu en son satir (t+2) bolumun son satirini gecmez -> 2019 hedefi 2020'ye, 2020 hedefi test
    # yilina (2021) dokunmaz.
    for s, v in splits.items():
        assert np.flatnonzero(v)[-1] + 2 <= bounds[s] < rows['test_refused'][0] + 1, s

    res = {'cross_section': {}, 'timing': {}}
    X = z.reshape(T * N, -1)
    for name, model in (('ridge', Ridge(alpha=1.0)),
                        ('hgb', HistGradientBoostingRegressor(max_iter=200, random_state=0))):
        fm = (m & splits['fit'][:, None]).reshape(-1)
        model.fit(X[fm], y_cs.reshape(-1)[fm])
        pred = model.predict(X).reshape(T, N)
        out = {}
        for s in ('fit', 'inner_2019', 'val_2020'):
            ms = m & splits[s][:, None]
            out[s] = {'ic': summarize_ic(rank_ic(pred, y_cs, ms)), 'quintile': quintile_spread(pred, y, ms)}
        res['cross_section'][name] = out
    # zamanlama: kesitsel ortalama ozellik -> ertesi gun esit agirlikli getiri - rf
    zt = np.where(ok[..., None], z, np.nan)
    import warnings
    with np.errstate(invalid='ignore'), warnings.catch_warnings():
        warnings.simplefilter('ignore', RuntimeWarning)       # tum hucreleri gecersiz gunler -> NaN, mt disinda
        Xt = np.nanmean(zt, axis=1)
    yt = xs_mean - rf_next
    mt = np.isfinite(Xt).all(1) & np.isfinite(yt) & (m.sum(1) >= 5)
    for name, model in (('ridge', Ridge(alpha=1.0)),
                        ('hgb', HistGradientBoostingRegressor(max_iter=200, random_state=0))):
        fm = mt & splits['fit']
        model.fit(Xt[fm], yt[fm])
        out = {}
        for s in ('fit', 'inner_2019', 'val_2020'):
            k = mt & splits[s]
            p = model.predict(Xt[k])
            ss_res = float(((yt[k] - p) ** 2).sum())
            ss_tot = float(((yt[k] - yt[fm].mean()) ** 2).sum())      # oos R2: uydurma ortalamasina gore
            pos = np.where(p > 0, 1.0, 0.0)                            # pozitif tahminde piyasada, degilse nakit
            strat = pos * yt[k]
            out[s] = {'r2_oos': 1 - ss_res / ss_tot if ss_tot > 0 else None, 'n_days': int(k.sum()),
                      'sign_acc': float((np.sign(p) == np.sign(yt[k])).mean()),
                      'timed_minus_always_in_daily_bps': float((strat - yt[k]).mean() * 1e4)}
        res['timing'][name] = out
    with open(os.path.abspath(__file__), 'rb') as fh:
        sha = hashlib.sha256(fh.read()).hexdigest()
    rec = {'fold': L1.FOLD, 'panel_sha256': arr['sha256'], 'test_read': False,
           'splits_dates': {s: [str(dates[np.flatnonzero(v)[0]]), str(dates[np.flatnonzero(v)[-1]])]
                            for s, v in splits.items()},
           'results': res, 'script_sha256': sha, 'seconds': round(time.time() - t0, 1),
           'note': 'Tek hedef/model ailesi onceden sabit (tasarim §4). Birincil: kesitsel ridge IC, ic sinama 2019.'}
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    with open(a.out, 'w', encoding='utf-8') as fh:
        json.dump(rec, fh, indent=1)
    for kind in ('cross_section',):
        for name, o in res[kind].items():
            print(kind, name, {s: (round(o[s]['ic']['mean'] or 0, 4), round(o[s]['ic']['t'] or 0, 2),
                                   o[s]['quintile']['net_sr']) for s in o})
    for name, o in res['timing'].items():
        print('timing', name, {s: (o[s]['r2_oos'], o[s]['timed_minus_always_in_daily_bps']) for s in o})


if __name__ == '__main__':
    main()
