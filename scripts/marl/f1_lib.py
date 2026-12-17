"""Faz 12 F1/F1b (egitim dinamigi): saf hesaplar. numpy + marl.selection + f0_lib; torch/BenchMARL YOK.

Ana venv'de test edilir (`tests/test_f1_lib.py`); olcum betigi `scripts/marl/f1_dynamics.py` (venv-marl) ve orkestrator
`scripts/marl/run_f1.py` bunu cagirir. Tasarim ve ONCEDEN YAZILAN karar tablosu: `docs/development/phase-12-f1-design.md`.

PENCERE KURALI (plan §4 F): yalniz 2021 kati; egitim 2013-06..2019-12-31, dogrulama 2020. Test (2021) satirlari
`f0_lib.window_rows` bekcisiyle reddedilir; baska kat istenirse `WindowGuardError`.
"""
from __future__ import annotations

import numpy as np

from f0_lib import C1, WindowGuardError, window_rows  # noqa: F401  (yeniden ihrac)

FOLD = '2021'
FOLD_DATES = {'train_end': '2019-12-31', 'val_start': '2020-01-01', 'test_start': '2021-01-01', 'test_end': '2022-01-01'}
ARMS = {'M-none': [], 'S-esm': ['--sarl', 'esmimari'], 'S-agr': ['--sarl', 'agirlik']}   # run_m8.ARMS ile ayni bayraklar
SARL = {'S-esm': 'esmimari', 'S-agr': 'agirlik'}
CONTROL_ARMS = ('S-agr',)   # tasarim v0.2 (F0 sonrasi): yalniz Tablo 2 kontrolu; Tablo 1 ve 3'e girmez


def decision_rows(dates, start: str, end: str) -> tuple[int, int]:
    """`eval_fold_m8.decision_rows` ile ayni kural: [start, end) yurutme gunlerinin karar satirlari."""
    dates = np.asarray(dates)
    before_s, before_e = np.flatnonzero(dates < start), np.flatnonzero(dates < end)
    if before_s.size == 0 or before_e.size == 0 or before_e[-1] <= before_s[-1]:
        raise ValueError(f"pencere panelde yok: {start}..{end}")
    return int(before_s[-1]), int(before_e[-1])


def fold_rows(dates, warmup_row: int, fold: str = FOLD) -> dict:
    """2021 katinin egitim / dogrulama satirlari, bekciden gecmis. Test satirlari yalniz reddetmek icin hesaplanir."""
    if str(fold) != FOLD:
        raise WindowGuardError(f"F1 yalniz {FOLD} katinda (plan §4 F pencere kurallari): {fold}")
    dates = np.asarray(dates)
    end_row = int(np.flatnonzero(dates <= FOLD_DATES['train_end'])[-1])
    val = decision_rows(dates, FOLD_DATES['val_start'], FOLD_DATES['test_start'])
    test = decision_rows(dates, FOLD_DATES['test_start'], FOLD_DATES['test_end'])
    train = (int(warmup_row), end_row)
    return {'train': window_rows('train', train, val, test), 'val': window_rows('val', train, val, test),
            'test_refused': test}


def sharpe(R, rf) -> float | None:
    from marl.selection import excess_sharpe
    return excess_sharpe(np.asarray(R, float), rf=np.asarray(rf, float))


def reward_decomposition(reward_mean, X, R, rf, turnover, alpha: float, scale: float) -> dict:
    """Gunluk ajan-ortalama odulunu bilesenlerine ayirir (marl.accounting.agent_rewards):
    r/scale = (1-a) X + a k_ort ; X = X0 - maliyet, X0 maliyetsiz fazla getiri (f0_lib.score_series donusumu).
    Donus: gunluk ortalamalar (getiri birimi) ve kimlik artigi (|r/scale - (1-a)X - a k| = 0 tanim geregi; a k artiktan)."""
    r = np.asarray(reward_mean, float) / float(scale)
    X, R, rf, tau = (np.asarray(v, float) for v in (X, R, rf, turnover))
    R0 = (1 + R) / (1 - C1 * tau) - 1
    X0 = R0 - rf
    alpha_term = r - (1 - alpha) * X
    return {'reward': float(r.mean()), 'excess_gross': float((1 - alpha) * X0.mean()),
            'cost': float(-(1 - alpha) * (X0 - X).mean()), 'alpha_term': float(alpha_term.mean()),
            'n_days': int(r.size)}


def spearman(x, y) -> float | None:
    x, y = np.asarray(x, float), np.asarray(y, float)
    ok = np.isfinite(x) & np.isfinite(y)
    if ok.sum() < 3:
        return None
    rx = np.argsort(np.argsort(x[ok])).astype(float)
    ry = np.argsort(np.argsort(y[ok])).astype(float)
    if rx.std() == 0 or ry.std() == 0:
        return None
    return float(np.corrcoef(rx, ry)[0, 1])


def split_half(Rmat, rfmat) -> dict:
    """F1b (1) secim gurultusu: dogrulama yilini iki yariya bol; kontrol noktalarinin Sharpe sirasi yarilar arasinda
    ne kadar tutarli? Rmat, rfmat: [K kontrol noktasi, T gun]. Donus: Spearman(SR_H1, SR_H2), argmax ayni mi."""
    Rmat, rfmat = np.asarray(Rmat, float), np.asarray(rfmat, float)
    h = Rmat.shape[1] // 2
    s1 = [sharpe(Rmat[k, :h], rfmat[k, :h]) for k in range(Rmat.shape[0])]
    s2 = [sharpe(Rmat[k, h:], rfmat[k, h:]) for k in range(Rmat.shape[0])]
    a1 = np.array([np.nan if v is None else v for v in s1])
    a2 = np.array([np.nan if v is None else v for v in s2])
    same = bool(np.isfinite(a1).any() and np.isfinite(a2).any() and np.nanargmax(a1) == np.nanargmax(a2))
    K = Rmat.shape[0]

    def cross(sel, score):
        """Bir yarida sec (argmax, esitlikte en erken), obur yarida puanla. Son nokta = izgaranin son satiri."""
        if not (np.isfinite(sel).any() and np.isfinite(score[[int(np.nanargmax(sel)), K - 1]]).all()):
            return None
        k = int(np.nanargmax(sel))
        return {'k': k, 'vs_final': float(score[k] - score[K - 1]), 'vs_mean': float(score[k] - np.nanmean(score)),
                'regret': float(np.nanmax(score) - score[k])}
    c = {'h1_to_h2': cross(a1, a2), 'h2_to_h1': cross(a2, a1)}
    both = [v for v in c.values() if v]
    for key in ('vs_final', 'vs_mean', 'regret'):         # iki yonun ortalamasi (tasarim v0.2 Tablo 3 birincil olcut)
        c[key] = float(np.mean([v[key] for v in both])) if len(both) == 2 else None
    return {'spearman_h1_h2': spearman(a1, a2), 'spearman_last_half': spearman(a1[K // 2:], a2[K // 2:]),
            'argmax_same': same, 'cross': c, 'n_ckpt': int(K), 'half_days': h}


def block_bootstrap_selection(Rmat, rfmat, n_boot: int = 2000, block: int = 10, seed: int = 0) -> dict:
    """F1b (1): hareketli blok bootstrap ile dogrulama gunleri yeniden orneklenir, her ornekte en yuksek Sharpe'li
    kontrol noktasi secilir. Donus: secim frekanslari, gozlenen argmax'in secilme olasiligi, secim entropisi (bit) ve
    secilenin 'en iyi tek' yerine 'K nokta' esdegeri (2^entropi)."""
    Rmat, rfmat = np.asarray(Rmat, float), np.asarray(rfmat, float)
    K, T = Rmat.shape
    Xmat = Rmat - rfmat
    rng = np.random.default_rng(seed)
    nb = -(-T // block)
    counts = np.zeros(K, dtype=int)
    for _ in range(n_boot):
        starts = rng.integers(0, T - block + 1, size=nb)
        idx = (starts[:, None] + np.arange(block)[None, :]).reshape(-1)[:T]
        Xb = Xmat[:, idx]
        sd = Xb.std(axis=1, ddof=1)
        sr = np.where(sd > 0, Xb.mean(axis=1) / np.where(sd > 0, sd, 1.0), -np.inf)
        counts[int(np.argmax(sr))] += 1          # esitlikte en erken (select_checkpoint ile ayni yon)
    full = Xmat.mean(axis=1) / np.where(Xmat.std(axis=1, ddof=1) > 0, Xmat.std(axis=1, ddof=1), np.inf)
    obs = int(np.argmax(full))
    p = counts / counts.sum()
    nz = p[p > 0]
    ent = float(-(nz * np.log2(nz)).sum())
    return {'freq': [float(v) for v in p], 'observed_argmax': obs, 'p_observed_argmax': float(p[obs]),
            'entropy_bits': ent, 'effective_choices': float(2 ** ent), 'n_boot': n_boot, 'block': block}


def selection_reading(per_seed: list, min_share: float = 0.75) -> dict:
    """Tablo 3 (tasarim v0.2), kol duzeyi: tohum basina M8 10 noktali izgarada capraz yari secim kazanci (`split_half`
    ['cross']['vs_final']). 'secim_yararsiz': tohumlarin >= %75'inde kazanc <= 0; 'secim_yararli': >= %75'inde > 0;
    aksi 'belirsiz'. Gurultu olcutleri (Spearman < 0,3, bootstrap p < 0,3, etkin secenek > K/2) betimsel sayilir."""
    g = [s.get('split_half', {}).get('cross', {}).get('vs_final') for s in per_seed]
    g = [v for v in g if v is not None and np.isfinite(v)]
    n = len(g)
    if n < 2:
        return {'label': 'belirsiz', 'n': n, 'n_pos': sum(v > 0 for v in g), 'mean_vs_final': None}
    npos = sum(v > 0 for v in g)
    label = ('secim_yararli' if npos >= min_share * n else
             'secim_yararsiz' if (n - npos) >= min_share * n else 'belirsiz')
    noise = []
    for s in per_seed:
        sh, bs = s.get('split_half', {}), s.get('bootstrap', {})
        k = sh.get('n_ckpt') or 0
        noise.append({'spearman_lt_0_3': None if sh.get('spearman_h1_h2') is None else sh['spearman_h1_h2'] < 0.3,
                      'p_argmax_lt_0_3': None if bs.get('p_observed_argmax') is None else bs['p_observed_argmax'] < 0.3,
                      'eff_gt_half': None if bs.get('effective_choices') is None else bs['effective_choices'] > k / 2})
    return {'label': label, 'n': n, 'n_pos': int(npos), 'mean_vs_final': float(np.mean(g)), 'noise_flags': noise}


def static_series(arrays: dict, start_row: int, end_row: int, u_fixed, cost_bps_roundtrip: float = 20.0) -> dict:
    """Sabit hedefli portfoy (her gun ayni hedefe dengelenir) ORTAMIN muhasebesiyle: `rule_baselines.rule_series`
    dongusunun aynisi, hedef sabit. u_fixed [N+1] (0 = nakit). O gun gecerli olmayan hissenin hedef payi nakde gecer.
    Tasarim v0.2 Tablo 6 (sabit yogunlasma ayrisimi; betimsel)."""
    from marl import accounting as A
    from marl import weights as W

    ldg = A.limit_down_gaps(arrays['dates'])
    px = A.fill_prices(arrays['open'], arrays['close'], A.LISTING_LOCKOUT, ldg)
    cost = A.one_way_cost(cost_bps_roundtrip)
    N = arrays['open'].shape[1]
    u0 = np.asarray(u_fixed, dtype=float)
    if u0.shape != (N + 1,) or not np.isclose(u0.sum(), 1.0) or (u0 < -1e-12).any():
        raise ValueError('u_fixed [N+1], negatif olmayan, toplam 1 olmali')
    w = np.r_[1.0, np.zeros(N)]
    out = {k: [] for k in ('R', 'X', 'turnover')}
    for t in range(start_row, end_row):
        g_on, g_day, tradable = A.step_growth(px, t)
        rf = float(arrays['rf'][t + 1])
        u = u0.copy()
        u[1:][~px['valid'][t]] = 0.0
        u[0] = 1.0 - u[1:].sum()
        res = A.step_fractional(w, u, g_on, g_day, tradable, rf, cost, W.Constraints(), None, px['no_sell'][t + 1])
        w = res.w_next
        for k, val in (('R', res.R), ('X', res.X), ('turnover', res.turnover)):
            out[k].append(val)
    return {k: np.asarray(v, dtype=float) for k, v in out.items()}


def change_state(d: dict, thr: float = 0.3) -> str:
    """`f0_lib.paired` ozeti -> 'artis' (ortalama > thr VE > 2 SE VE tohumlarin >= %75'i pozitif), 'dusus' (simetrik),
    'duz' ya da 'belirsiz' (tek tohum / SE yok)."""
    m, se, n, npos = d.get('mean'), d.get('se_seed'), d.get('n', 0), d.get('n_pos', 0)
    if m is None or n < 2 or se is None:
        return 'belirsiz'
    if m > thr and m > 2 * se and npos >= 0.75 * n:
        return 'artis'
    if m < -thr and -m > 2 * se and (n - npos) >= 0.75 * n:
        return 'dusus'
    return 'duz'


def turnover_reading(d_sr: dict, d_sr0: dict, thr: float = 0.3) -> str:
    """Tasarim §3 Tablo 5: 20 bps Sharpe degisirken maliyetsiz Sharpe duz kaliyorsa ogrenilen yalniz devir duzeyidir."""
    s, s0 = change_state(d_sr, thr), change_state(d_sr0, thr)
    if 'belirsiz' in (s, s0):
        return 'belirsiz'
    if s != 'duz' and s0 == 'duz':
        return 'yalniz_devir'
    if s0 != 'duz':
        return 'brut_getiri_degisiyor'
    return 'degisim_yok'


def classify(d_train: dict, d_val: dict, thr: float = 0.3) -> str:
    """ONCEDEN YAZILAN karar tablosu (phase-12-f1-design.md §3 Tablo 1). Girdi: `f0_lib.paired` ozetleri (son - ilk,
    20 bps Sharpe, tohum basina); siniflar `change_state`. Donus: tablodaki satir anahtari."""
    t, v = change_state(d_train, thr), change_state(d_val, thr)
    if 'belirsiz' in (t, v):
        return 'belirsiz'
    if t == 'artis' and v == 'artis':
        return 'A_ogreniyor_genelliyor'
    if t == 'artis':
        return 'B_ogreniyor_genellemiyor'
    if t == 'duz':
        return 'C_ogrenmiyor'
    return 'D_egitim_sharpe_dusuruyor'


def optimization_flags(rows: list[dict], act_dims: int = 1) -> dict:
    """Egitim dinamigi kayitlarindan (iterasyon basina) onceden yazilan esiklere gore bayraklar (tasarim §3 tablo 2).
    rows: {'kl_last','clip_last','ev','scale_mean','sat_act','grad_pi_mean'} anahtarli dict listesi ('sat_act': toplanan
    olasilikli eylemlerin |a| > 0,95 B orani; parametrizasyon varsayimi yok). Esikler ikinci
    yarinin medyani uzerinden (ilk yari gecis). `act_dims`: olasilik oranini olusturan eylem boyutu (M-none ajan basina 1,
    S-esm/S-agr ortak eylem N); KL esigi eylem boyutu basina uygulanir.
    Tasarim v0.2 (hakem-rl, F0 sonrasi): ortak eylemde (act_dims > 1) kirpma orani N oranin carpimina uygulandigi icin
    yapisal olarak yuksek; bayraklar YALNIZ KL/boyut ile, kirpma raporlanir. Aciklanan varyans yalniz raporlanir (finansal
    odulde gurultu baskin, esik ayirt etmez)."""
    def med(k):
        xs = [r.get(k) for r in rows[len(rows) // 2:] if r.get(k) is not None and np.isfinite(r.get(k))]
        return float(np.median(xs)) if xs else None
    kl, clip, ev, sat = med('kl_last'), med('clip_last'), med('ev'), med('sat_act')
    kl = None if kl is None else kl / max(1, int(act_dims))
    g = [r.get('grad_pi_mean') for r in rows if r.get('grad_pi_mean') is not None]
    spikes = int(sum(1 for x in g if x > 10 * np.median(g))) if g else None
    joint = int(act_dims) > 1
    if kl is None or (clip is None and not joint):
        small = big = None
    elif joint:
        small, big = bool(kl < 1e-3), bool(kl > 0.05)
    else:
        small, big = bool(kl < 1e-3 and clip < 0.02), bool(kl > 0.05 or clip > 0.3)
    return {'kl_med_per_dim': kl, 'act_dims': int(act_dims), 'clip_med': clip, 'clip_in_rule': not joint, 'ev_med': ev,
            'sat_med': sat, 'grad_spikes': spikes, 'adim_kucuk': small, 'adim_buyuk': big,
            'doygun': None if sat is None else bool(sat > 0.5)}
