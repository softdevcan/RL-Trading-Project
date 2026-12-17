"""Faz 12 F3 (M9 aday elemesi): pencere bekcisi, aday yapilandirmalari, cikarim sarmalayicilari, ortak indisli iki
duzeyli blok bootstrap, Holm kapisi, mekanizma etiketi, okuma tablosu (O1-O4), deneme kaydi satiri. ANA venv: numpy;
politika yolu torch'u `marl.frozen_policy` uzerinden tembel ithal eder (BenchMARL/TorchRL YOK).

Protokol kosudan once sabit: docs/development/phase-12-f2-candidates.md §2-§3 (v0.4). Egitim duzenleyicisi
`run_f3_train.py`, degerlendirme `run_f3_eval.py`, okuma `read_f3.py`; testler `tests/test_f3_lib.py`.

PENCERE KURALI (plan §4 F; F2 §0). Iki kat, ikisinde de yalniz 'train' ve 'val':
- 'inner': egitim 2013-06..2018-12-31, dogrulama 2019 (kapi); 2019-12-31 sonrasi hicbir satir okunmaz.
- '2021' : egitim 2013-06..2019-12-31, dogrulama 2020 (tutarlilik); 2020-12-31 sonrasi (M8 test yillari) okunmaz.
Bekci uc katmanlidir: (1) pencere adi, (2) satir siniri, (3) panel sinirda KESILIR (`truncate_panel`; sonraki satirlar
bellekte de yoktur). Ayrica kosu dizininin egitim penceresi ve maliyeti istenen katla ayni olmali (`check_run_meta`):
2021 katinin politikasi 2019'da okunmaz, orada egitim verisidir.
"""
from __future__ import annotations

import os
from dataclasses import asdict, dataclass

import numpy as np

from f0_lib import C1, WindowGuardError, weight_metrics  # noqa: F401  (yeniden ihrac)

FOLDS = {
    'inner': {'train_end': '2018-12-31', 'val': ('2019-01-01', '2020-01-01'), 'limit': '2019-12-31', 'year': '2019'},
    '2021': {'train_end': '2019-12-31', 'val': ('2020-01-01', '2021-01-01'), 'limit': '2020-12-31', 'year': '2020'},
}
WINDOWS = ('train', 'val')
GATE_FOLD, CHECK_FOLD = 'inner', '2021'          # kapi 2019 (ic dogrulama), tutarlilik 2020
ALPHA = 0.10
N_BOOT, BLOCK, BLOCKS_DESC, SEED = 10_000, 10, (5, 20), 0
PERIODS = 252
UNIT_SEEDS = tuple(range(201, 213))
NULL_SEEDS = tuple(range(213, 225))
GROUPS = {'M-none': ((201, 202, 203, 204), (205, 206, 207, 208), (209, 210, 211, 212)),
          'null': ((213, 214, 215, 216), (217, 218, 219, 220), (221, 222, 223, 224))}
WARMUP_ROW = 59                                  # gosterge isinmasi (F1 tasarimi §0): ilk etkin egitim gunu 2013-08-27

FAMILY = ('AD2', 'AD3', 'AD4', 'AD5', 'AD6a', 'AD6b')
EXCLUSIVE = (('AD2', 'AD3'), ('AD6a', 'AD6b'))   # ayni boyut: kontrol noktasi secimi / egitim maliyeti
LAYER = {'AD2': 'egitim', 'AD6a': 'egitim', 'AD6b': 'egitim', 'AD3': 'yurutme', 'AD4': 'yurutme', 'AD5': 'yurutme'}
OOD = ('AD3', 'AD4', 'AD5')                      # dagilim disi girdi: olumsuz sonuc "bu yolla sinanamadi"
AVERAGING = ('AD3', 'AD4')                       # maliyetsiz kazanc "ortalama/cesitlenme bileseni"
DESCRIPTIVE_SOURCE = {c: True for c in FAMILY}   # F2 §1: hepsinin dayanaginda betimsel bulgu (5-7) var


@dataclass(frozen=True)
class Config:
    """Aday = kaynak kosu maliyeti x kontrol noktasi secimi x topluluk buyuklugu x yumusatma. Varsayilan = AD1."""
    cost: int = 20             # egitim maliyeti (bps gidis-donus); degerlendirme her zaman 20 bps
    ckpt: str = 'final'        # 'final' | 'i50' | 'avg5' | 'init' | 'i10'..'i100'
    ens: int = 1               # 1 = tohum birimi, 4 = grup birimi (GROUPS)
    eta: float = 1.0           # 1 = yumusatma yok

    def to_dict(self) -> dict:
        return asdict(self)


DEFAULT = Config()
CONFIGS = {'AD1': DEFAULT, 'AD2': Config(ckpt='i50'), 'AD3': Config(ckpt='avg5'), 'AD4': Config(ens=4),
           'AD5': Config(eta=0.25), 'AD6a': Config(cost=40), 'AD6b': Config(cost=60)}
GRID = tuple(f'i{k}' for k in range(10, 101, 10))     # M8 10 noktali izgara (secim kurali karsilastirmasi)


def ckpt_files(ckpt: str) -> tuple:
    if ckpt == 'final':
        return ('policy.pt',)
    if ckpt == 'avg5':
        return tuple(f'ckpt/ckpt_{k:04d}.pt' for k in (60, 70, 80, 90, 100))
    if ckpt == 'init':
        return ('ckpt/ckpt_0000.pt',)
    if ckpt.startswith('i') and ckpt[1:].isdigit() and int(ckpt[1:]) in range(10, 101, 10):
        return (f'ckpt/ckpt_{int(ckpt[1:]):04d}.pt',)
    raise ValueError(f"bilinmeyen kontrol noktasi secimi: {ckpt}")


def combine(names) -> Config:
    """Gecen adaylarin birlesimi: her aday kendi boyutunda varsayilandan sapar. Ayni boyutta iki farkli deger
    (EXCLUSIVE ciftleri) birlesemez -> ValueError (tercih sirasi `reading` icinde uygulanir)."""
    out = DEFAULT.to_dict()
    for n in names:
        cfg = CONFIGS[n].to_dict()
        for k, v in cfg.items():
            if v != DEFAULT.to_dict()[k]:
                if out[k] != DEFAULT.to_dict()[k] and out[k] != v:
                    raise ValueError(f"birbirini dislayan adaylar birlesemez: {names}")
                out[k] = v
    return Config(**out)


# --------------------------------------------------------------------------------------------------- pencere bekcisi

def decision_rows(dates, start: str, end: str) -> tuple[int, int]:
    """`eval_fold_m8.decision_rows` ile ayni kural: [start, end) yurutme gunlerinin karar satirlari."""
    dates = np.asarray(dates)
    before_s, before_e = np.flatnonzero(dates < start), np.flatnonzero(dates < end)
    if before_s.size == 0 or before_e.size == 0 or before_e[-1] <= before_s[-1]:
        raise ValueError(f"pencere panelde yok: {start}..{end}")
    return int(before_s[-1]), int(before_e[-1])


def fold_rows(dates, fold: str, warmup_row: int = WARMUP_ROW) -> dict:
    """Katin egitim / dogrulama satirlari ve okuma siniri (limit = son okunabilir yurutme satiri). Pencere [s, e]:
    kararlar s..e-1, yurutmeler s+1..e."""
    if fold not in FOLDS:
        raise WindowGuardError(f"kat '{fold}' yasak; yalniz {tuple(FOLDS)} (plan §4 F)")
    f, dates = FOLDS[fold], np.asarray(dates)
    limit = int(np.flatnonzero(dates <= f['limit'])[-1])
    rows = {'train': (int(warmup_row), int(np.flatnonzero(dates <= f['train_end'])[-1])),
            'val': decision_rows(dates, *f['val'])}
    for name, (s, e) in rows.items():
        check_rows(fold, limit, s, e)
    if rows['train'][1] > rows['val'][0]:
        raise WindowGuardError(f"egitim penceresi dogrulamaya tasiyor: {rows}")
    rows['limit'] = limit
    return rows


def check_rows(fold: str, limit: int, s: int, e: int) -> tuple[int, int]:
    if not (0 <= s < e):
        raise WindowGuardError(f"bos ya da ters pencere: {s}..{e}")
    if e > limit:
        raise WindowGuardError(f"{fold} katinda {e}. satir okunamaz (sinir {limit} = {FOLDS[fold]['limit']})")
    return s, e


def window(rows: dict, fold: str, name: str) -> tuple[int, int]:
    if name not in WINDOWS:
        raise WindowGuardError(f"pencere '{name}' yasak; yalniz {WINDOWS}")
    return check_rows(fold, rows['limit'], *rows[name])


def truncate_panel(arrays: dict, limit: int) -> dict:
    """Zaman eksenli dizileri [0, limit] satirlarina keser (sinir sonrasi bellekte de yok). Zaman ekseni = 'dates' boyu."""
    T = len(arrays['dates'])
    if not 0 < limit < T:
        raise WindowGuardError(f"kesim satiri gecersiz: {limit} (T {T})")
    out = {}
    for k, v in arrays.items():
        out[k] = v[:limit + 1] if isinstance(v, np.ndarray) and v.ndim >= 1 and v.shape[0] == T and k != 'symbols' else v
    return out


def check_run_meta(meta: dict, rows: dict, cost: int) -> None:
    """Kosu dizininin egitim penceresi katin egitim penceresiyle ve egitim maliyeti istenen maliyetle ayni olmali."""
    tc = meta['task_cfg']
    got = (int(tc['start_row']), int(tc['end_row']))
    if got != tuple(rows['train']):
        raise WindowGuardError(f"kosunun egitim penceresi {got}, kat {tuple(rows['train'])}: politika bu katta okunamaz")
    if float(tc['cost_bps_roundtrip']) != float(cost):
        raise ValueError(f"kosunun egitim maliyeti {tc['cost_bps_roundtrip']} bps, istenen {cost}")


def run_dir(fold: str, cost: int, seed: int, arm: str = 'M-none', root: str = 'results') -> str:
    """Birim kosu dizini. 2021 katinda 20 bps M8 kosulari (M-none ve bos kol); gerisi F3 egitimi; eğitimsiz agirliklar
    `run_f3_eval.py --untrained` ciktisi (venv-marl `f3_untrained.py`)."""
    if fold not in FOLDS:
        raise WindowGuardError(f"kat '{fold}' yasak")
    if arm == 'untrained':
        return os.path.join(root, 'phase12_f3', 'untrained', fold, f's{seed}')
    if fold == '2021' and cost == 20 and arm in ('M-none', 'null'):
        return os.path.join(root, 'marl_m8', '2021', arm, f's{seed}')
    if arm != 'M-none':
        raise ValueError(f"{arm} kolu yalniz 2021 katinda 20 bps (M8 kosulari)")
    return os.path.join(root, 'phase12_f3', 'train', fold, f'c{cost}', f's{seed}')


def units(cfg: Config, arm: str = 'M-none') -> list[tuple]:
    """Birimler: tohum (1'li demet) ya da 4 tohumluk ayrik grup."""
    seeds = NULL_SEEDS if arm == 'null' else UNIT_SEEDS
    return list(GROUPS[arm]) if cfg.ens == 4 else [(s,) for s in seeds]


def unit_id(u: tuple) -> str:
    return f's{u[0]}' if len(u) == 1 else f'g{u[0]}'


# ----------------------------------------------------------------------------------------- cikarim sarmalayicilari

class EnsembleStrategy:
    """AD3 / AD4: uyelerin hedef agirliklarinin (`weights.target_weights`) gunluk ortalamasi; projeksiyon `sim_ledger.step`
    icinde (`step_fractional`) BIR KEZ. Her uye kendi gozlemini kendi norm_stats'iyla ve gercekte yurutulen agirlikla
    kurar (dagilim disi girdi, F2 §2.2). Tek uyede ortalama = uyenin hedefi (bit-es)."""

    def __init__(self, members: list):
        if not members:
            raise ValueError("uye yok")
        self.members = list(members)

    def target(self, mk, st, t: int, g_on: np.ndarray, rf: float) -> np.ndarray:
        return np.mean(np.stack([m.target(mk, st, t, g_on, rf) for m in self.members]), axis=0)


class SmoothStrategy:
    """AD5: yurutulen hedef = (1 - eta) w~ + eta u_politika. w~ acilistaki kaymis agirlik, `accounting.step_fractional`
    ile AYNI ifade (drift = w * [1 + rf, g_on]; w~ = drift / toplam). Ardindan tek `weights.project` (sim_ledger.step).
    eta = 1 -> 0 * w~ + 1 * u = u (bit-es)."""

    def __init__(self, inner, eta: float):
        if not 0.0 < float(eta) <= 1.0:
            raise ValueError(f"eta (0, 1] olmali: {eta}")
        self.inner, self.eta = inner, float(eta)

    def target(self, mk, st, t: int, g_on: np.ndarray, rf: float) -> np.ndarray:
        u = self.inner.target(mk, st, t, g_on, rf)
        drift = np.asarray(st.w, dtype=np.float64) * np.concatenate([[1.0 + rf], g_on])
        w_tilde = drift / float(drift.sum())
        return (1.0 - self.eta) * w_tilde + self.eta * u


def build_strategy(cfg: Config, dirs: list, force_wrappers: bool = False):
    """dirs: birimin kosu dizinleri (1 ya da 4). force_wrappers: esitlik denetimi icin kimlik sarmalayicilari zorla."""
    from marl.sim_ledger import PolicyStrategy

    members = [PolicyStrategy(d, f) for d in dirs for f in ckpt_files(cfg.ckpt)]
    s = members[0] if len(members) == 1 and not force_wrappers else EnsembleStrategy(members)
    if cfg.eta != 1.0 or force_wrappers:
        s = SmoothStrategy(s, cfg.eta)
    return s


def run_window(mk, strategy, se: tuple[int, int]) -> dict:
    """Defter `sim_ledger.run` ile [s, e] penceresinde; gunluk seriler + agirlik ozetleri (W ortalamasi sabit portfoy icin)."""
    from marl import sim_ledger as SL

    s, e = se
    _, rows = SL.run(mk, strategy, SL.LedgerState.start(s, mk.N), e)
    W = np.vstack([r['w'] for r in rows])
    out = {k: np.asarray([r[k] for r in rows], dtype=float)
           for k in ('R', 'X', 'rf', 'turnover', 'cash_weight', 'n_sell_blocked')}
    out['w_mean'] = W.mean(axis=0)
    out.update({k: np.float64(v) for k, v in weight_metrics(W).items()})
    out['rows'] = np.asarray([s, e])
    return out


def static_u(w_mean) -> np.ndarray:
    """Sabit portfoy hedefi: egitim penceresi yurutulen agirlik ortalamasi (nakit dahil), toplam 1 (F1 Tablo 6)."""
    w = np.asarray(w_mean, dtype=float)
    if w.ndim != 1 or (w < -1e-12).any() or w.sum() <= 0:
        raise ValueError("w_mean [N+1], negatif olmayan")
    w = np.clip(w, 0.0, None)
    return w / w.sum()


# ---------------------------------------------------------------------------------------------- olcu ve bootstrap

def priced(R, X, tau, bps: float = 20.0) -> tuple[np.ndarray, np.ndarray]:
    """(getiri, rf), `f0_lib.score_series` ile ayni kurulum (rf = R - X). bps 20: defterin kendisi; 0: maliyetsiz (F0
    donusumu); baska: D4 yeniden fiyatlama (agirlik yolu maliyetten bagimsiz; eylemler ayni)."""
    R, X, tau = (np.asarray(v, dtype=float) for v in (R, X, tau))
    rf = R - X
    if bps == 20.0:
        return R, rf
    if bps == 0.0:
        return (1 + R) / (1 - C1 * tau) - 1, rf
    return (1 + R) * (1 - bps / 2 / 1e4 * tau) / (1 - C1 * tau) - 1, rf


def excess(R, X, tau, bps: float = 20.0) -> np.ndarray:
    """Gunluk fazla getiri; `excess_sharpe` icindeki cikarmayla ayni islem."""
    Rb, rf = priced(R, X, tau, bps)
    return Rb - rf


def sharpe_exact(R, X, tau, bps: float = 20.0) -> float | None:
    """Nokta tahmini: `marl.selection.excess_sharpe` (F0/M8 kayitlarindaki islevin kendisi)."""
    from marl.selection import excess_sharpe

    Rb, rf = priced(R, X, tau, bps)
    return excess_sharpe(Rb, rf=rf)


def day_indices(n: int, n_boot: int = N_BOOT, block: int = BLOCK, seed: int = SEED) -> np.ndarray:
    """[B, n] dairesel blok indisleri (`evaluation.regime_contrast.circular_block_indices`). Butun birimler ve adaylar
    AYNI indisleri kullanir. Akis: SeedSequence(seed).spawn(2)[0]."""
    from evaluation.regime_contrast import circular_block_indices

    rng = np.random.default_rng(np.random.SeedSequence(seed).spawn(2)[0])
    return np.stack([circular_block_indices(n, block, rng) for _ in range(n_boot)])


def unit_draws(n_units: int, n_boot: int = N_BOOT, seed: int = SEED) -> np.ndarray:
    """[B, U] birim cekilisleri (yerine koyarak); butun adaylarda ayni. Akis: SeedSequence(seed).spawn(2)[1]."""
    rng = np.random.default_rng(np.random.SeedSequence(seed).spawn(2)[1])
    return rng.integers(0, n_units, size=(n_boot, n_units))


def boot_sharpe(Xe, idx: np.ndarray, chunk: int = 500) -> np.ndarray:
    """Xe [U, n] fazla getiri; idx [B, n]. Donus [U, B]: her yeniden ornekte Sharpe yeniden hesaplanir (ddof 1, 252)."""
    Xe = np.atleast_2d(np.asarray(Xe, dtype=float))
    U, B = Xe.shape[0], idx.shape[0]
    out = np.empty((U, B))
    for i in range(0, B, chunk):
        Xs = Xe[:, idx[i:i + chunk]]                      # [U, c, n]
        m, sd = Xs.mean(axis=2), Xs.std(axis=2, ddof=1)
        with np.errstate(divide='ignore', invalid='ignore'):
            out[:, i:i + chunk] = np.where(sd > 0, m / sd * np.sqrt(PERIODS), np.nan)
    return out


def paired_boot(Sc: np.ndarray, Sb: np.ndarray, draws: np.ndarray | None) -> np.ndarray:
    """Ornek basina ortalama esli fark. Sc, Sb [U, B]; draws [B, U] (None = birimler sabit, AD4)."""
    D = np.asarray(Sc) - np.asarray(Sb)
    if draws is None:
        return D.mean(axis=0)
    return np.take_along_axis(D, np.asarray(draws).T, axis=0).mean(axis=0)


def p_one_sided(T: np.ndarray) -> dict:
    """Tek yonlu p = istatistiklerin <= 0 payi (yuzdelik; merkezleme yok). Tanimsiz ornek sayisi ayrica."""
    T = np.asarray(T, dtype=float)
    ok = np.isfinite(T)
    return {'p': float((T[ok] <= 0).mean()) if ok.any() else None, 'n_nan': int((~ok).sum()), 'n': int(T.size)}


def holm(pvals) -> list:
    from m8_stats import holm as _holm
    return _holm(pvals)


# -------------------------------------------------------------------------------------- kapi, etiket, okuma tablosu

def gate(p_holm_gate: float | None, est_check: float | None, alpha: float = ALPHA) -> bool:
    """Oneri kapisi: 2019 tek yonlu p (Holm, 6 aday) <= 0,10 VE 2020 nokta tahmini > 0."""
    return p_holm_gate is not None and est_check is not None and p_holm_gate <= alpha and est_check > 0


def mechanism(names, p0_gate_unadj: float | None, alpha: float = ALPHA) -> str:
    """Betimsel etiket: maliyetsiz Sharpe'ta 2019 duzeltmesiz p <= 0,10 -> getiri (ortalama adaylarinda
    ortalama/cesitlenme) bileseni; degilse maliyet/yurutme bileseni."""
    names = [names] if isinstance(names, str) else list(names)
    if p0_gate_unadj is not None and p0_gate_unadj <= alpha:
        return 'ortalama/cesitlenme bileseni' if any(n in AVERAGING for n in names) else 'getiri bileseni'
    return 'maliyet/yurutme bileseni'


def o_class(sr: dict, static: dict) -> str:
    """O2: 20 bps Sharpe iki pencerede de kendi sabit portfoyunun ustunde (nokta tahmini); degilse O3."""
    above = all(sr.get(f) is not None and static.get(f) is not None and sr[f] > static[f] for f in FOLDS)
    return 'O2' if above else 'O3'


def negative_phrase(name: str) -> str:
    return 'bu yolla sinanamadi' if name in OOD else 'saptanmadi'


def reading(res: dict) -> dict:
    """Okuma tablosu (F2 §3; kosudan once). res[c] (c in FAMILY): {'gate': bool, 'p_holm': float, 'sr': {kat: ort},
    'static': {kat: ort}}. Donus: durum O1-O4, aday basina O2/O3, birlesim (O4) ve tercih sirasi."""
    passing = [c for c in FAMILY if res[c]['gate']]
    per = {c: o_class(res[c]['sr'], res[c]['static']) for c in passing}
    failed = {c: negative_phrase(c) for c in FAMILY if c not in passing}
    if not passing:
        return {'state': 'O1', 'passing': [], 'per_candidate': {}, 'failed': failed, 'm9': 'AD1',
                'text': 'Bu turda oneri saptanmadi; M9 = AD1 (M8 yapilandirmasi, son nokta)'}
    # tercih: O2 > O3, esitlikte Holm p'si kucuk olan, o da esitse FAMILY sirasi (netlestirme 10, §3.1)
    order = sorted(passing, key=lambda c: (per[c] != 'O2', res[c]['p_holm'], FAMILY.index(c)))
    chosen = []
    for c in order:
        if any(c in pair and any(o in chosen for o in pair if o != c) for pair in EXCLUSIVE):
            continue
        chosen.append(c)
    if len(passing) == 1:
        c = passing[0]
        return {'state': per[c], 'passing': passing, 'per_candidate': per, 'failed': failed, 'm9': c,
                'label_o3': 'gunluk karar katkisi saptanmadi' if per[c] == 'O3' else None}
    combo = combine(chosen) if len(chosen) > 1 else None
    return {'state': 'O4', 'passing': passing, 'per_candidate': per, 'failed': failed, 'preference_order': order,
            'combination': chosen if combo else None, 'combination_config': combo.to_dict() if combo else None,
            'm9': None if combo else chosen[0],
            'fallback': order[0],
            'text': ('Birlesim ayri deneme olarak ayni kapiyla (m = 1) bir kez elenir; gecmezse tercih sirasinin ilki'
                     if combo else 'Birbirini dislayan cift: tercih sirasiyla biri alindi')}


def combination_verdict(p_gate: float | None, est_check: float | None, fallback: str, names=(),
                        p0_gate: float | None = None, sr: dict | None = None, static: dict | None = None,
                        alpha: float = ALPHA) -> dict:
    """O4 birlesimi: ayni kapi, tek deneme (m = 1, Holm yok; "ayni kapi"nin en gevsek okumasi, §3.1 netlestirme 1).
    Gecmezse tercih sirasinin ilki. Birlesim de adaylar gibi adlandirilir: mekanizma etiketi (maliyetsiz p, duzeltmesiz)
    ve O2/O3 (kendi sabit portfoyune karsi)."""
    ok = gate(p_gate, est_check, alpha)
    out = {'gate': ok, 'm9': 'birlesim' if ok else fallback, 'mechanism': mechanism(list(names), p0_gate, alpha)}
    if sr is not None and static is not None:
        out['o_class'] = o_class(sr, static)
        if out['o_class'] == 'O3':
            out['label_o3'] = 'gunluk karar katkisi saptanmadi'
    return out


# ---------------------------------------------------------------------------------------------------- deneme kaydi

def _iteration(ckpt: str) -> int | None:
    if ckpt == 'final':
        return 100
    if ckpt == 'init':
        return 0
    if ckpt.startswith('i') and ckpt[1:].isdigit():
        return int(ckpt[1:])
    if ckpt.startswith('iter') and ckpt[4:].isdigit():
        return int(ckpt[4:])
    return None


def overlap_key(cfg: dict | None, window: str, arm: str = 'M-none') -> tuple | None:
    """Ortusme anahtari (kol, iterasyon, pencere): yalniz tek kontrol noktali, 20 bps egitimli, tek uyeli ve yumusatmasiz
    yapilandirmalar onceki kaynaklarda (F0, F1, M8b) da vardir; digerleri (avg5, topluluk, yumusatma, 40/60 bps) yenidir."""
    if not cfg or set(cfg) - {'cost', 'ckpt', 'ens', 'eta'}:
        return None
    c = Config(**{**DEFAULT.to_dict(), **cfg})
    if c.cost != 20 or c.ens != 1 or c.eta != 1.0:
        return None
    it = _iteration(c.ckpt)
    return None if it is None else (arm, it, str(window))


def prior_keys(prior: dict) -> dict:
    """prior.json kaynaklarinin deneme listelerinden anahtar -> kaynak kimlikleri ('M-none/final', 'M-none/iter50',
    'M-none/i50' bicimleri). Yalniz sayisi olan kaynak (M8) listelenemez; ortusmesi dusulmez (N alt sinir)."""
    out: dict = {}
    for src in prior.get('sources', []):
        for t in src.get('trials') or []:
            arm, _, point = str(t.get('config', '')).partition('/')
            it = _iteration(point)
            if it is not None:
                out.setdefault((arm, it, str(t.get('window'))), set()).add(src['id'])
    return out


def mark_overlap(rows: list, prior: dict) -> dict:
    """Satirlara 'overlap' (ayni yapilandirma x pencere onceki kaynakta: kaynak kimlikleri) ve 'same_as' (ayni anahtar bu
    turda daha once: o satirin yapilandirmasi) ekler. Donus: sayim (yeni ayri deneme = ikisi de bos)."""
    pk = prior_keys(prior)
    seen: dict = {}
    for r in rows:
        k = overlap_key(r.get('config_def'), r['window'])
        r['overlap'] = sorted(pk.get(k, ())) if k else []
        r['same_as'] = seen.get(k) if k else None
        if k and k not in seen:
            seen[k] = r['config']
    new = sum(1 for r in rows if not r['overlap'] and not r['same_as'])
    return {'rows': len(rows), 'new_distinct': new, 'prior_distinct': prior.get('n_distinct'),
            'n_lower_bound': (prior.get('n_distinct') or 0) + new,
            'note': 'N alt sinirdir (prior.json lower_bound); M8 kaynagi yalniz sayi oldugu icin ortusmesi dusulmez'}


def trial_row(config: str, cfg: dict | None, fold: str, unit_ids: list, sr20: list, sr0: list, kind: str,
              series_file: str | None, series_sha: str | None, descriptive_source: bool, round_: int = 1,
              extra: dict | None = None) -> dict:
    """trials.jsonl satiri = yapilandirma x pencere (F2 §3 deneme kaydi)."""
    v20 = [x for x in sr20 if x is not None]
    v0 = [x for x in sr0 if x is not None]
    return {'round': round_, 'config': config, 'config_def': cfg, 'kind': kind, 'fold': fold,
            'window': FOLDS[fold]['year'], 'units': list(unit_ids), 'sr_20bps': list(sr20), 'sr_0bps': list(sr0),
            'mean_sr_20bps': float(np.mean(v20)) if v20 else None, 'mean_sr_0bps': float(np.mean(v0)) if v0 else None,
            'descriptive_source': bool(descriptive_source), 'series_file': series_file, 'series_sha256': series_sha,
            **(extra or {})}
