"""Faz 12 F6: M9 ileri veri okumasi (ANA venv). Kural `docs/development/phase-12-m9-prereg.md` v1.0 (etiket
`m9-prereg-v1`); on kayit koda ustundur (§7).

Tek okuma: defterde en az L = 252 yurutme seansi birikince YALNIZ ilk 252 seans okunur. Cikti SABIT yola yazilir
(FINAL_OUT; ara bakis INTERIM_OUT); dosya varsa ya da baska bir --out verilirse DURUR (Fable uygunluk denetimi 3).
Ara bakis (`--interim`, 126. seans; §4): YALNIZ T, T0, Tm, uyelerin ortalama Sharpe'i ve devir; guven araligi, p ve
etiket YOK. Ara bakis ve K1-M8 / K2 tablolari M8'in ileri okumasindan once uretilmez (§4, Fable G-F K3): bekci M8
okuma dosyasini ister.

Denetim sirasi (§7; Fable uygunluk denetimi 1): once BUTUNLUK denetimleri (`INTEGRITY`: arsivler, panel zinciri, defter
strateji kumesi, pencere butunlugu, ilk yurutme gunu, yapilandirma, deponun dondurmadan sonra kurulmasi, gunluk seans
sayaci, defteri ureten kod; F3 serileri olan makinede topluluk yolu esligi). Biri bozuksa okuma Sharpe hesaplamadan ve
dosya yazmadan DURUR: once duzeltilebilir bir veri olayi mi diye bakilir (§7; M8 ileri okuma eki §5). Duzeltilemiyorsa
`--accept-integrity <bozuk denetimlerin adlari> --event-ref <inceleme kaydi>` ile okuma UYARILI yapilir (nedenler uc
etiket satirinda); bozuk kume adlarla verilen listeden farkliysa yine durur (Fable ikinci okuma ek 1). Girdi kaymasi
okumayi durdurmaz, UYARILI yapar. `--preflight`: yalniz butunluk denetimleri (Sharpe yok, dosya yok); D2 defteri kurulunca bir kez ve okumadan once.

K1 (birincil, §5): T = (1/G) Σ_g [SR(topluluk_g) - ort SR(uyeler_g)], 20 bps, G = 3 sabit grup.
  T0 ayni hesap maliyetsiz (f3_lib.priced, 0 bps), Tm = T - T0; uyelerin ortalama Sharpe'i (20 bps).
  Belirsizlik: gun bloklu dairesel bootstrap, F3 AD4 yontemi (f3_lib.day_indices blok 10, B 10.000, tohum 0;
  f3_lib.boot_sharpe; gruplar sabit). p = T* <= 0 payi (yuzdelik). Esik 0,001 (kalibre, §6).
  Etiket: 'uyelerine gore destekler' (p <= 0,001) / 'uyelerine gore celisir' (T < 0 ve T*'in tek yonlu %95 ust
  siniri < 0) / 'belirsiz' ('belirsiz (nokta tahmini negatif)' T < 0 iken). Etiketle ayni satirda kosullu bos durum
  beyani. Yaninda: T_g ve isaret sayisi, grup t-testi (sd = G - 1, tek yonlu), blok 5 ve 20 p, devir. Uyelerin
  ortalamasi <= 0 -> 'rejim kosullu'. Tanimsiz Sharpe -> 0 ve 'tanimsiz_uyarisi'. Eksik uyeli grup K1'e girmez.
K1-R (bos kol gruplari) ve K1-M8 (M8-son-nokta toplulugu): ayni alanlar, betimsel; etiket satirlari kendi onekiyle
  ('K1-R (betimsel ...', 'K1-M8 (betimsel ...'; birincil K1 ile karismasin, Fable uygunluk 4).
Betimsel (§5): K2 (M9 - M8-son-nokta toplulugu), K3 (M9 - sabit portfoy), K4 (M9 - egitimsiz topluluk), egitimsiz T,
  AD5 (eta 0,25; M9 ve M8-son-nokta uyeleri), kurallar (ew, bh, minvar, hrp): Δ ve gun bloklu %95 GA (ayni indisler);
  devir, nakit, etkin hisse, satis engeli; 0/10/25/50 bps ex post; girdi destegi (|z| > 5, esik 0,0082; §7);
  DSR (N >= 180). Betimsel karsitliklarda 'ustun' ya da 'daha iyi' denmez.
SR = marl.selection.excess_sharpe(R, rf = R - X) (M8 ve F3 okumalariyla ayni islev). Tanimsiz Sharpe -> 0, nokta
tahmininde ve yeniden orneklerde (§5; M8 ileri okuma eki sr_matrix ile ayni). F3 2020 serilerinde tanimsiz yok: yontem
orada F3 ile ayni sonucu verir (oz-test 12). Duyarlilik alani `p_nan_path`: tanimsiz yeniden ornekler atilarak (F3/F4
yolu) p; etiket degismez (Fable uygunluk 6).
Devir (betimsel): gunluk devrin ortalamasi, pencerenin ilk gunu (tam nakitten ilk alim) HARIC; F3 `read_f3.desc_metrics`
tanimi (Fable uygunluk notu 8). Beyanlar (`declarations`, §4, §5, §9) ve okuma sonrasi adim (`after_reading`) ciktida.

Defter sozlesmesi (D2 isi; `forward_job` deposu bicimi): `data/marl/forward/m9/ledger/{state.json, rows.csv}`; satir
sutunlari M8 ile ayni + `eff_n` (etkin hisse, `f0_lib.weight_metrics` tanimi, yurutulen agirlik); strateji kimlikleri
`strategy_ids()` (91); depo meta alanlari `STORE_META_KEYS` (`created_at` saat dilimli); gunluk
`data/marl/forward/m9/log.jsonl`: kayit turu 'ledger' (`ledger.n_sessions`, `ledger.new_dates`, `code_sha256` = defteri
ureten cekirdek dosyalarin satir sonu LF'e cevrilmis SHA'si; Windows calisma kopyasi CRLF, VDS LF) ve 'start_slip'. Urun portfoyu (tam sayi lot) bu depoya YAZILMAZ (Fable uygunluk
notu 10). Sozlesme degisirse okumadan ONCE burada da degisir (commit gerekceli).

    python scripts/marl/analyze_forward_m9.py --self-test [--out docs/development/measurements/phase12-f5/reader_selftest.json]
    python scripts/marl/analyze_forward_m9.py --preflight
    python scripts/marl/analyze_forward_m9.py --interim       # -> FINAL_OUT yaninda m9_interim.json
    python scripts/marl/analyze_forward_m9.py                 # -> docs/development/measurements/phase12-forward/m9_reading.json
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
import tempfile
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, 'scripts', 'marl'))
os.chdir(ROOT)

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import f3_lib as L  # noqa: E402
from marl.selection import excess_sharpe  # noqa: E402

PREREG = 'docs/development/phase-12-m9-prereg.md'
PREREG_TAG = 'm9-prereg-v1'
FORWARD_START = '2027-01-04'                 # §4, K-F4-4
L_SESSIONS, INTERIM_SESSIONS = 252, 126      # §4, K-F4-1
MAX_SLIP = 20                                # §4: kayma > 20 seans -> on kaydin yeni surumu
THRESHOLD = 0.001                            # §5, §6
BLOCK, BLOCKS_SENS, N_BOOT, SEED = 10, (5, 20), 10_000, 0
COST_BPS, COST_GRID = 20.0, (0, 10, 25, 50)
ETA = 0.25
INPUT_DRIFT_MAX = 0.0082                     # §7
DSR_N = 180                                  # §5: 169 + 11
STORE_DIR = os.path.join('data', 'marl', 'forward', 'm9')
STORE = os.path.join(STORE_DIR, 'ledger')
STORE_LOG = os.path.join(STORE_DIR, 'log.jsonl')
STORE_META_KEYS = ('generation', 'forward_start', 'read_sessions', 'cost_bps', 'eta', 'strategy_ids',
                   'archive_manifest_sha256', 'created_at')
M8_READING = os.path.join('docs', 'development', 'measurements', 'phase11-forward', 'forward_reading.json')
FINAL_OUT = os.path.join('docs', 'development', 'measurements', 'phase12-forward', 'm9_reading.json')
INTERIM_OUT = os.path.join('docs', 'development', 'measurements', 'phase12-forward', 'm9_interim.json')
PARITY_JSON = os.path.join('docs', 'development', 'measurements', 'phase12-f5', 'ledger_parity.json')
ARCHIVES_JSON = os.path.join('docs', 'development', 'measurements', 'phase12-f5', 'archives.json')
PARITY_SCRIPT = os.path.join('scripts', 'marl', 'm9_ledger_parity.py')
F3_EVAL = os.path.join('results', 'phase12_f3', 'eval', '2021')
F3_SUMMARY = os.path.join('docs', 'development', 'measurements', 'phase12-f3', 'f3_summary.json')

GROUPS = {'m9': ((201, 202, 203, 204), (205, 206, 207, 208), (209, 210, 211, 212)),
          'm9null': ((213, 214, 215, 216), (217, 218, 219, 220), (221, 222, 223, 224)),
          'm8final': ((201, 202, 203, 204), (205, 206, 207, 208), (209, 210, 211, 212)),
          'untrained': ((201, 202, 203, 204), (205, 206, 207, 208), (209, 210, 211, 212))}
SMOOTH_ARMS = ('m9', 'm8final')
RULES = ('ew', 'bh', 'minvar', 'hrp')
K1_ARMS = (('k1', 'm9', 'birincil'), ('k1_r', 'm9null', 'betimsel'), ('k1_m8', 'm8final', 'betimsel'))

LABEL_PREFIX = 'K1 yürütme katmanı testi (topluluk, üyelerine göre): '
LABEL_PREFIXES = {'k1': LABEL_PREFIX,
                  'k1_r': 'K1-R (betimsel, boş kol grupları; birincil sonuç değil): ',
                  'k1_m8': 'K1-M8 (betimsel, M8-son-nokta topluluğu; birincil sonuç değil): '}
INTEGRITY = ('archive_m9', 'archive_m8-2026-final', 'panel_chain', 'ledger', 'window', 'start', 'config',
             'store_after_freeze', 'log', 'code', 'ledger_parity')     # bozuksa okuma durur (§7; Fable uygunluk 1)
TURNOVER_DEF = ('gunluk devrin ortalamasi; pencerenin ilk gunu (tam nakitten ilk alim) haric '
                '(F3 read_f3.desc_metrics tanimi)')
DECLARATIONS = [
    "Pano ara görünümü (§9): M9 defteri ileri pencere boyunca panoda günlük görünürdü (ikinci simülasyon) ve araştırmacı "
    "bu görünümü gördü. Pencere, kollar, ölçüt, eşik ve veri kuralı ona göre değişmedi.",
    "Ortak piyasa yolu (§4): M8 ve M9 ileri okumaları aynı günleri paylaşır; bağımsız örneklem değildir, ortak kanıt gibi "
    "birleştirilmez.",
    "Yama farkı (§4): M9'un eğitim verisi m8-v1 kuralıyla, ileri verisi nedensel kuralla kuruldu; farkın K1'e etkisi "
    "ölçülmedi.",
    "DSR (§5, beyan 8): N = 180 alt sınırdır; V aynı piyasa yolundaki 11 ilişkili yapılandırmadan ölçülür, büyük "
    "olasılıkla küçüktür; DSR iyimser yöndedir.",
    "AD5 karşıtlığının güven aralığı 12 sabit tohuma koşulludur (yalnız gün belirsizliği).",
]
AFTER_READING = ["İleri pencerede ölçülen 11 yapılandırma deneme kaydına eklenir (§5; DSR N ≥ 180)."]
LABELS = {'destekler': 'üyelerine göre destekler', 'celisir': 'üyelerine göre çelişir', 'belirsiz': 'belirsiz',
          'belirsiz_neg': 'belirsiz (nokta tahmini negatif)', 'EKSIK': 'EKSIK (tam grup yok)'}
CONDITIONAL_NULL = ("koşullu boş durum: eşik 'bu üç grupta etki sıfır' durumunda kalibre edildi; soru dağıtılan, "
                    "sabitlenmiş bu üç topluluk hakkındadır; başka tohumlarla kurulacak topluluklara genelleme iddiası "
                    "kurulmaz")
SENT = {
    'S1': "Topluluğun maliyet sonrası avantajı yeni veride üyelerine göre sürdü. Kaynağı devir düşüşü (T_m) ve "
          "ortalama alma (T₀).",
    'S2': "Avantaj, üyelerin zarar ettiği bir pencerede sürdü. Ortalama alma bu rejimde T'yi düşürür; kalan avantaj "
          "devir düşüşünden.",
    'S3': "Devir düşüşü sürdü. Ortalama alma, üyelerin negatif getirisiyle T'yi aşağı çekti. K1 bu pencerede ayırt "
          "edilemedi.",
    'S4': "K1 bu pencerede ayırt edilemedi (güç §6).",
    'S5': "Bu pencerede topluluk, üyelerinin ortalamasından düşük maliyet sonrası Sharpe verdi.",
    'S5a': "Devir avantajı kayboldu.",
    'S5b': "Ortalama almanın negatif katkısı (T₀) devir avantajını aştı.",
    'K3a': "Topluluk üyelerinin işlem maliyetini düşürüyor; ama günlük kararlar sabit ortalama ağırlığa göre değer "
           "katmıyor (F3'teki O3 tablosu sürüyor).",
    'K3b': "Bu pencerede topluluğun nokta tahmini sabit portföyün üstünde. K3 betimseldir: tek pencere, karar kuralı "
           "yok.",
    'U1': "Kazanç eğitimden değil, yürütme katmanından geliyor.",
    'K4a': "Bu pencerede eğitim, aynı katmandaki eğitimsiz politikalara göre değer katmadı.",
    'K4b': "Bu pencerede M9 topluluğunun nokta tahmini eğitimsiz topluluğun üstünde. K4 betimseldir: tek pencere, "
           "karar kuralı yok.",
}
K1_FIELDS = ('T', 'T0', 'Tm', 'T_g', 'member_mean_sr', 'p', 'threshold', 'verdict', 'regime_conditional', 'sentence',
             'p_block5', 'p_block20', 'p_ttest', 'undefined', 'missing')
DESC_FIELDS = ('k2', 'k3', 'k4', 'untrained_T', 'ad5', 'rules', 'input_support', 'cost_ex_post')
SERIES_COLS = ('R', 'X', 'turnover', 'cash_weight', 'n_sell_blocked', 'eff_n')


# --- strateji kimlikleri (defter sozlesmesi) ---------------------------------------------------------------------------
def mem_sid(arm: str, seed: int) -> str:
    return f'policy/{arm}/s{seed}'


def ens_sid(arm: str, g: tuple) -> str:
    return f'ensemble/{arm}/g{g[0]}'


def static_sid(g: tuple) -> str:
    return f'static/m9/g{g[0]}'


def smooth_sid(arm: str, seed: int) -> str:
    return f'smooth/{arm}/s{seed}'


def rule_sid(k: str) -> str:
    return f'rule/{k}'


def strategy_ids() -> list:
    out = []
    for arm, groups in GROUPS.items():
        out += [mem_sid(arm, s) for g in groups for s in g]
        out += [ens_sid(arm, g) for g in groups]
    out += [static_sid(g) for g in GROUPS['m9']]
    out += [smooth_sid(arm, s) for arm in SMOOTH_ARMS for g in GROUPS[arm] for s in g]
    out += [rule_sid(k) for k in RULES]
    return out


# --- metrik ----------------------------------------------------------------------------------------------------------
def sr_point(s: dict, bps: float = COST_BPS) -> tuple[float, bool]:
    """Nokta Sharpe'i (f3_lib.sharpe_exact = excess_sharpe(R_bps, rf = R - X)); tanimsiz -> (0, True) (§5)."""
    v = L.sharpe_exact(s['R'], s['X'], s['turnover'], bps)
    return (0.0, True) if v is None else (float(v), False)


def xe(s: dict, bps: float = COST_BPS) -> np.ndarray:
    return L.excess(s['R'], s['X'], s['turnover'], bps)


class Boot:
    """Ortak gun indisleri (her blok icin bir kez; butun stratejiler ve karsitliklar AYNI indisleri kullanir) ve
    strateji basina bootstrap Sharpe onbellegi [B] (20 bps). Tanimsiz yeniden ornek (sd 0) -> 0 (§5), sayisi tutulur."""

    def __init__(self, ser: dict, n: int, n_boot: int = N_BOOT, blocks: tuple = (BLOCK,) + BLOCKS_SENS):
        self.ser = ser
        self.idx = {b: L.day_indices(n, n_boot, b, SEED) for b in blocks}
        self._c, self._raw, self.n_undef = {}, {}, {}

    def S(self, sid: str, block: int = BLOCK) -> np.ndarray:
        k = (sid, block)
        if k not in self._c:
            s = L.boot_sharpe(xe(self.ser[sid])[None, :], self.idx[block])[0]
            bad = ~np.isfinite(s)
            self.n_undef[k] = int(bad.sum())
            self._raw[k] = s
            self._c[k] = np.where(bad, 0.0, s)
        return self._c[k]

    def S_raw(self, sid: str, block: int = BLOCK) -> np.ndarray:
        """Tanimsiz yeniden ornek NaN kalir (F3/F4 yolu); yalniz duyarlilik alani `p_nan_path` icin."""
        self.S(sid, block)
        return self._raw[(sid, block)]


def _ttest_one_sided(x) -> float | None:
    x = np.asarray(x, dtype=float)
    if x.size < 2 or x.std(ddof=1) == 0:
        return None
    from scipy.stats import t
    tt = x.mean() / (x.std(ddof=1) / np.sqrt(x.size))
    return float(t.sf(tt, x.size - 1))


def verdict_of(T: float, p: float | None, upper95: float) -> str:
    if p is not None and p <= THRESHOLD:
        return 'destekler'
    if T < 0 and upper95 < 0:
        return 'celisir'
    return 'belirsiz'


def k1_sentence(verdict: str, T0: float, Tm: float, regime: bool) -> str | None:
    """§5 onceden yazilan okuma cumleleri (K1)."""
    if verdict == 'destekler':
        return SENT['S2'] if regime else SENT['S1']
    if verdict == 'celisir':
        return SENT['S5'] + ' ' + (SENT['S5a'] if Tm <= 0 else SENT['S5b'])
    if verdict == 'belirsiz':
        return SENT['S3'] if (Tm > 0 and T0 < 0 and regime) else SENT['S4']
    return None


def k1_point(ser: dict, arm: str, groups: list, bps: float) -> tuple[float, list, list]:
    tg, und = [], []
    for g in groups:
        e, ue = sr_point(ser[ens_sid(arm, g)], bps)
        ms = [sr_point(ser[mem_sid(arm, s)], bps) for s in g]
        tg.append(e - float(np.mean([m for m, _ in ms])))
        und += ([ens_sid(arm, g)] if ue else []) + [mem_sid(arm, s) for s, (_, u) in zip(g, ms) if u]
    return float(np.mean(tg)), tg, und


def k1_tstar(boot: Boot, arm: str, groups: list, block: int, raw: bool = False) -> np.ndarray:
    """read_f3.boot_p grup yolu: Sc [G, B] - Sbase [G, B] (uyelerin bootstrap Sharpe ortalamasi), gruplar sabit.
    raw: tanimsiz yeniden ornekler NaN (duyarlilik); varsayilan 0 (§5)."""
    f = boot.S_raw if raw else boot.S
    Sc = np.stack([f(ens_sid(arm, g), block) for g in groups])
    Sb = np.stack([np.stack([f(mem_sid(arm, s), block) for s in g]).mean(axis=0) for g in groups])
    return L.paired_boot(Sc, Sb, None)


def present_groups(ser: dict, arm: str) -> tuple[list, list]:
    ok, missing = [], []
    for g in GROUPS[arm]:
        need = [ens_sid(arm, g)] + [mem_sid(arm, s) for s in g]
        absent = [x for x in need if x not in ser]
        (missing.append({'group': f'g{g[0]}', 'absent': absent}) if absent else ok.append(g))
    return ok, missing


def k1_stats(ser: dict, boot: Boot | None, arm: str, role: str, key: str = 'k1') -> dict:
    """K1 alanlari (§7 sema). boot None -> yalniz nokta tahminleri (ara bakis). key: etiket oneki (k1 | k1_r | k1_m8)."""
    groups, missing = present_groups(ser, arm)
    out = {k: None for k in K1_FIELDS}
    out.update({'arm': arm, 'role': role, 'threshold': THRESHOLD,
                'missing': {'n_groups_excluded': len(missing), 'groups': missing}})
    if not groups:
        out.update({'verdict': 'EKSIK', 'label': LABELS['EKSIK'], 'flags': ['EKSIK']})
        return out
    T, Tg, und = k1_point(ser, arm, groups, COST_BPS)
    T0, _, und0 = k1_point(ser, arm, groups, 0.0)
    msr = float(np.mean([sr_point(ser[mem_sid(arm, s)])[0] for g in groups for s in g]))
    regime = msr <= 0
    ens_sids = [ens_sid(arm, g) for g in groups]
    mem_sids = [mem_sid(arm, s) for g in groups for s in g]
    out.update({'T': T, 'T0': T0, 'Tm': T - T0, 'T_g': {f'g{g[0]}': v for g, v in zip(groups, Tg)},
                'n_pos': int(sum(v > 0 for v in Tg)), 'n_groups': len(groups), 'member_mean_sr': msr,
                'regime_conditional': regime,
                'undefined': {'n': len(set(und) | set(und0)), 'sids_20bps': sorted(set(und)),
                              'sids_0bps': sorted(set(und0))},
                'turnover': {'ensemble': float(np.mean([ser[s]['turnover'][1:].mean() for s in ens_sids])),
                             'members': float(np.mean([ser[s]['turnover'][1:].mean() for s in mem_sids])),
                             'definition': TURNOVER_DEF}})
    if boot is None:
        return out
    ts = {b: k1_tstar(boot, arm, groups, b) for b in boot.idx}
    pr = L.p_one_sided(ts[BLOCK])
    upper = float(np.nanpercentile(ts[BLOCK], 95))
    v = verdict_of(T, pr['p'], upper)
    flags = (['tanimsiz_uyarisi'] if out['undefined']['n'] else []) + (['EKSIK_GRUP'] if missing else [])
    label = LABELS['belirsiz_neg'] if (v == 'belirsiz' and T < 0) else LABELS[v]
    notes = (['rejim koşullu'] if regime else []) + flags
    n_bu = sum(boot.n_undef.get((x, BLOCK), 0) for x in ens_sids + mem_sids)
    pn = L.p_one_sided(k1_tstar(boot, arm, groups, BLOCK, raw=True))
    out.update({'p': pr['p'], 'n_boot_undefined_sr': n_bu, 'upper95_one_sided': upper,
                'p_nan_path': {'p': pn['p'], 'n_nan': pn['n_nan'],
                               'note': 'duyarlilik: tanimsiz yeniden ornekler atilir (F3/F4 yolu); etiket p ile'},
                'ci90': [float(np.nanpercentile(ts[BLOCK], 5)), upper],
                'p_block5': L.p_one_sided(ts[5])['p'] if 5 in ts else None,
                'p_block20': L.p_one_sided(ts[20])['p'] if 20 in ts else None,
                'p_ttest': _ttest_one_sided(Tg), 'verdict': v, 'label': label, 'flags': flags,
                'sentence': k1_sentence(v, T0, T - T0, regime),
                'label_line': LABEL_PREFIXES[key] + label + ''.join(f'; {n}' for n in notes) + ' — ' + CONDITIONAL_NULL})
    return out


def diff_ci(ser: dict, boot: Boot, units: list) -> dict:
    """Betimsel Δ: birim (a, [b...]) icin SR(a) - ort SR(b); Δ = birimlerin ortalamasi; gun bloklu %95 GA (ayni
    indisler, blok 10). Eksik stratejili birim atilir ve sayilir."""
    use = [(a, b) for a, b in units if a in ser and all(x in ser for x in b)]
    if not use:
        return {'delta': None, 'ci95': None, 'n_units': 0, 'n_missing_units': len(units)}
    d = [sr_point(ser[a])[0] - float(np.mean([sr_point(ser[x])[0] for x in b])) for a, b in use]
    D = np.mean([boot.S(a) - np.stack([boot.S(x) for x in b]).mean(axis=0) for a, b in use], axis=0)
    return {'delta': float(np.mean(d)), 'per_unit': {a: v for (a, _), v in zip(use, d)},
            'ci95': [float(np.nanpercentile(D, 2.5)), float(np.nanpercentile(D, 97.5))],
            'n_units': len(use), 'n_missing_units': len(units) - len(use)}


def descriptive(ser: dict, boot: Boot, k1: dict) -> dict:
    g9 = GROUPS['m9']
    out = {
        'k2': diff_ci(ser, boot, [(ens_sid('m9', g), [ens_sid('m8final', g)]) for g in g9]),
        'k3': diff_ci(ser, boot, [(ens_sid('m9', g), [static_sid(g)]) for g in g9]),
        'k4': diff_ci(ser, boot, [(ens_sid('m9', g), [ens_sid('untrained', g)]) for g in g9]),
        'ad5': {arm: diff_ci(ser, boot, [(smooth_sid(arm, s), [mem_sid(arm, s)]) for g in GROUPS[arm] for s in g])
                for arm in SMOOTH_ARMS},
        'rules': {k: {'sr': sr_point(ser[rule_sid(k)])[0] if rule_sid(k) in ser else None,
                      'm9_minus_rule': diff_ci(ser, boot, [(ens_sid('m9', g), [rule_sid(k)]) for g in g9])}
                  for k in RULES},
    }
    ug, _ = present_groups(ser, 'untrained')
    ut = diff_ci(ser, boot, [(ens_sid('untrained', g), [mem_sid('untrained', s) for s in g]) for g in ug])
    if ug:
        T0u, _, _ = k1_point(ser, 'untrained', ug, 0.0)
        ut.update({'T': ut['delta'], 'T0': T0u, 'Tm': ut['delta'] - T0u})
    out['untrained_T'] = ut
    out['sentences'] = sentences_desc(k1, out)
    return out


def sentences_desc(k1: dict, d: dict) -> list:
    """§5 K3, egitimsiz kol ve K4 cumleleri (onceden yazildi; etiketi degistirmez)."""
    out = []
    k3 = d['k3']['delta']
    if k1.get('verdict') == 'destekler' and k3 is not None:
        if k3 < 0:
            out.append(SENT['K3a'])
        elif k3 > 0:
            out.append(SENT['K3b'])
    T, Tu = k1.get('T'), d['untrained_T'].get('delta')
    if T is not None and T > 0 and Tu is not None and Tu > T / 2:          # Fable G-F ikinci okuma A3
        out.append(SENT['U1'])
    k4 = d['k4']['delta']
    if k4 is not None:
        if k4 < 0:
            out.append(SENT['K4a'])
        elif k4 > 0:
            out.append(SENT['K4b'])
    return out


def arm_key(sid: str) -> str:
    kind, arm, _ = sid.split('/') if sid.count('/') == 2 else (sid.split('/') + [''])[:3]
    return f'{kind}/{arm}' if kind != 'rule' else sid


def arm_table(ser: dict) -> dict:
    """Devir, nakit, etkin hisse, satis engeli ve 0/10/25/50 bps ex post Sharpe (strateji ve kol ortalamasi)."""
    per = {}
    for sid, s in ser.items():
        per[sid] = {'sr_20bps': sr_point(s)[0], 'turnover': float(np.mean(s['turnover'][1:])),
                    'cash': float(np.mean(s['cash_weight'])), 'eff_n': float(np.mean(s['eff_n'])),
                    'sell_blocked': int(np.sum(s['n_sell_blocked'])),
                    'cost_ex_post': {str(b): sr_point(s, float(b))[0] for b in COST_GRID}}
    arms = {}
    for sid, r in per.items():
        arms.setdefault(arm_key(sid), []).append(r)
    summ = {}
    for k, rs in sorted(arms.items()):
        v = np.array([r['sr_20bps'] for r in rs])
        summ[k] = {'n': len(rs), 'sr_mean': float(v.mean()), 'sr_std': float(v.std(ddof=1)) if len(v) > 1 else None,
                   **{m: float(np.mean([r[m] for r in rs])) for m in ('turnover', 'cash', 'eff_n')},
                   'sell_blocked': int(sum(r['sell_blocked'] for r in rs)),
                   'cost_ex_post': {str(b): float(np.mean([r['cost_ex_post'][str(b)] for r in rs])) for b in COST_GRID}}
    return {'per_strategy': per, 'per_arm': summ, 'turnover_definition': TURNOVER_DEF}


DSR_CONFIGS = {'M9-topluluk': ('ensemble', 'm9'), 'M9-uye': ('policy', 'm9'), 'M9-bos toplulugu': ('ensemble', 'm9null'),
               'M9-bos uye': ('policy', 'm9null'), 'M8-son-nokta toplulugu': ('ensemble', 'm8final'),
               'M8-son-nokta uyeleri': ('policy', 'm8final'), 'egitimsiz uye': ('policy', 'untrained'),
               'egitimsiz topluluk': ('ensemble', 'untrained'), 'AD5 (M9)': ('smooth', 'm9'),
               'AD5 (M8-son-nokta)': ('smooth', 'm8final'), 'sabit portfoy': ('static', 'm9')}


def dsr_block(ser: dict) -> dict:
    """§5 DSR (betimsel): yapilandirma serisi = birimlerin gunluk fazla getiri ortalamasi (20 bps); V = 11 yapilandirmanin
    donem basina Sharpe varyansi; N = 180 (alt sinir). analyze_m8.dsr_block ile ayni kurulum."""
    from evaluation.sharpe import deflated_sharpe_ratio
    conf = {}
    for name, (kind, arm) in DSR_CONFIGS.items():
        xs = [xe(s) for sid, s in ser.items() if sid.startswith(f'{kind}/{arm}/')]
        if xs:
            conf[name] = np.mean(xs, axis=0)
    srs = {k: float(v.mean() / v.std(ddof=1)) for k, v in conf.items() if v.std(ddof=1) > 0}
    if len(srs) < 2:
        return {'note': 'yetersiz yapilandirma'}
    V = float(np.var(list(srs.values()), ddof=1))
    return {'n_trials': DSR_N, 'n_is_lower_bound': True, 'n_configs_forward': len(srs), 'var_trials_per_period': V,
            'per_config': {k: deflated_sharpe_ratio(n_trials=DSR_N, var_trials=V, returns=conf[k])['dsr'] for k in srs},
            'note': 'betimsel; M8 ileri okumasi ile ayni piyasa yolu (bagimsiz degil)'}


# --- pencere ---------------------------------------------------------------------------------------------------------
def window(rows: pd.DataFrame, n: int) -> tuple[list, dict]:
    """Ilk n yurutme seansi (butun stratejilerde ayni tarihler); eksikse okuma yapilmaz. Donus: tarihler, seriler."""
    ser, dates = {}, None
    for sid, g in rows.groupby('sid'):
        g = g.sort_values('row')
        d = list(g['date'])[:n]
        if len(d) < n:
            raise SystemExit(f"{sid}: {len(d)} seans < {n}; okuma yapilmaz")
        if dates is None:
            dates = d
        elif d != dates:
            raise SystemExit(f"{sid}: tarihler diger stratejilerden farkli")
        h = g.iloc[:n]
        if (np.diff(h['row'].to_numpy(np.int64)) != 1).any():
            raise SystemExit(f"{sid}: ilk {n} seansta atlanmis satir var (row ardisik degil); okuma yapilmaz")
        ser[sid] = {c: h[c].to_numpy(float) for c in SERIES_COLS}
    return dates, ser


def analyze(rows: pd.DataFrame, n_sessions: int = L_SESSIONS, n_boot: int = N_BOOT) -> dict:
    dates, ser = window(rows, n_sessions)
    boot = Boot(ser, len(dates), n_boot)
    out = {'window': {'first': dates[0], 'last': dates[-1], 'n_sessions': len(dates)}}
    for key, arm, role in K1_ARMS:
        out[key] = k1_stats(ser, boot, arm, role, key)
    out['descriptive'] = descriptive(ser, boot, out['k1'])
    out['descriptive']['arms'] = arm_table(ser)
    out['descriptive']['cost_ex_post'] = {k: v['cost_ex_post'] for k, v in out['descriptive']['arms']['per_arm'].items()}
    out['descriptive']['dsr'] = dsr_block(ser)
    if n_sessions == L_SESSIONS:
        out['interim'] = interim(rows)
    return out


def interim(rows: pd.DataFrame) -> dict:
    """§4 ara bakis (126. seans): T, T0, Tm, uyelerin ortalama Sharpe'i, devir. GA, p, etiket YOK."""
    dates, ser = window(rows, INTERIM_SESSIONS)
    k = k1_stats(ser, None, 'm9', 'ara bakis')
    return {'window': {'first': dates[0], 'last': dates[-1], 'n_sessions': len(dates)},
            **{f: k[f] for f in ('T', 'T0', 'Tm', 'member_mean_sr', 'turnover')},
            'note': 'betimsel ara bakis; guven araligi, p ve etiket verilmez; durdurma yok (§4, §9)'}


# --- denetimler (§7 okumadan once) -----------------------------------------------------------------------------------
def git(*a) -> str:
    return subprocess.run(['git', *a], capture_output=True, text=True).stdout.strip()


def _expected_archives() -> dict:
    with open(ARCHIVES_JSON, encoding='utf-8') as fh:
        a = json.load(fh)
    out = {}
    for name in ('m9', 'm8-2026-final'):
        fwd = {}
        for key, p in a[name]['policies'].items():
            arm, seed = key.split('/')
            fwd.setdefault(arm, {})[seed] = {'ckpt': p['ckpt'], 'params_sha': p['params_sha']}
        out[name] = {'forward': fwd, 'manifest_sha256': a[name]['manifest_sha256']}
    return out


def input_support(dates: list) -> dict:
    """§7: karar satirlarinda (yurutme gunu - 1), M9 normalizasyonuyla |z| > 5 orani, ozellik ortalamasi; M9 uyelerinin
    (12) ortalamasi (analyze_forward_m8.input_support ve f4_input_support ile ayni hesap). Esik 0,0082."""
    from marl import forward_panel as FP
    from marl import frozen as FZ
    from marl import obs_spec as OS
    from marl import panel as PN
    a = PN.load_npz(os.path.join(FP.FWD_ROOT, FP.PANEL_FWD))
    feat, ok = OS.compute_raw_features(a)
    d = np.asarray(a['dates'])
    dec = np.flatnonzero(np.isin(d, dates)) - 1
    acc = {}
    for s in (x for g in GROUPS['m9'] for x in g):
        with open(os.path.join(FZ.FROZEN_ROOT, 'm9', 'm9', f's{s}', 'norm_stats.json'), encoding='utf-8') as fh:
            ns = json.load(fh)
        z = OS.normalize(feat, ok, ns, clip=np.inf)
        f0, f1 = ns['fit_rows']
        for j, name in enumerate(OS.FEATURES_V1):
            zf, of = np.abs(z[dec, :, j]), ok[dec]
            zt, ot = np.abs(z[f0:f1 + 1, :, j]), ok[f0:f1 + 1]
            r = acc.setdefault(name, {'fwd_gt5': [], 'fwd_gt3': [], 'train_gt5': [], 'train_gt3': []})
            r['fwd_gt5'].append(float((zf[of] > 5).mean()))
            r['fwd_gt3'].append(float((zf[of] > 3).mean()))
            r['train_gt5'].append(float((zt[ot] > 5).mean()))
            r['train_gt3'].append(float((zt[ot] > 3).mean()))
    per = {k: {q: float(np.mean(v)) for q, v in r.items()} for k, r in acc.items()}
    m = float(np.mean([r['fwd_gt5'] for r in per.values()]))
    return {'per_feature': per, 'mean_fwd_gt5': m, 'threshold': INPUT_DRIFT_MAX, 'exceeds': m > INPUT_DRIFT_MAX}


def _log_entries() -> list:
    if not os.path.exists(STORE_LOG):
        return []
    with open(STORE_LOG, encoding='utf-8') as fh:
        return [json.loads(x) for x in fh if x.strip()]


def _ts(s: str) -> datetime:
    """ISO damga; saat dilimsiz damga UTC sayilir (VDS konteyneri UTC; D2 deposu saat dilimli yazar)."""
    d = datetime.fromisoformat(str(s))
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)


def window_integrity(rows: pd.DataFrame, pdates: list, n: int | None) -> tuple[dict, list]:
    """Pencere butunlugu (§4, §7; Fable uygunluk 2): her stratejide ilk n satir (n None: hepsi) ardisik `row`, her satirin
    tarihi panelin o satirindaki tarih, tarihler stratejiler arasi ayni. Donus: (denetim, pencere tarihleri)."""
    pdates = [str(d) for d in pdates]
    bad, ref = [], None
    for sid, g in rows.groupby('sid'):
        g = g.sort_values('row')
        h = g if n is None else g.iloc[:n]
        r, d = h['row'].to_numpy(np.int64), [str(x) for x in h['date']]
        if n is not None and len(d) < n:
            bad.append(f'{sid}: {len(d)} < {n} seans')
            continue
        if r.size and (np.diff(r) != 1).any():
            bad.append(f'{sid}: row ardisik degil')
        if r.size and (r.min() < 0 or r.max() >= len(pdates) or [pdates[i] for i in r] != d):
            bad.append(f'{sid}: row/tarih paneldeki satirla ayni degil')
        if ref is None:
            ref = d
        elif d != ref:
            bad.append(f'{sid}: tarihler diger stratejilerden farkli')
    ref = ref or []
    return ({'ok': not bad and bool(ref), 'n_sessions': len(ref), 'first': ref[0] if ref else None,
             'last': ref[-1] if ref else None, 'n_problems': len(bad), 'problems': bad[:10]}, ref)


def start_check(first: str | None, pdates: list, slips: list) -> dict:
    """§4 ilk yurutme gunu: planlanan = panelde FORWARD_START ve sonrasindaki ilk seans. Kayma yalniz ileri (one
    alinmaz), 'start_slip' gunluk kaydiyla ve en fazla MAX_SLIP seans (Fable uygunluk 2)."""
    pdates = [str(d) for d in pdates]
    planned = next((d for d in pdates if d >= FORWARD_START), None)
    out = {'planned': FORWARD_START, 'planned_first_session': planned, 'first': first, 'slip_events': slips}
    if first is None or planned is None:
        return {**out, 'ok': None, 'note': 'defter ya da ileri gun yok'}
    if first == planned:
        return {**out, 'ok': True, 'n_slip_sessions': 0}
    n_slip = sum(1 for d in pdates if planned <= d < first)
    return {**out, 'ok': first > planned and bool(slips) and n_slip <= MAX_SLIP, 'n_slip_sessions': n_slip}


def config_check(meta: dict) -> dict:
    exp = _expected_archives()
    cfg = {'generation': 'm9', 'forward_start': FORWARD_START, 'read_sessions': L_SESSIONS, 'cost_bps': COST_BPS,
           'eta': ETA, 'strategy_ids': strategy_ids(),
           'archive_manifest_sha256': {k: v['manifest_sha256'] for k, v in exp.items()}}
    diff = sorted(k for k in cfg if meta.get(k) != cfg[k])
    missing = sorted(set(STORE_META_KEYS) - set(meta))
    return {'ok': not diff and not missing, 'diff': diff, 'missing_keys': missing}


def freeze_check(meta: dict, tag_time: str) -> dict:
    """Depo on kayit etiketinin commit zamanindan SONRA kuruldu (§4); damgalar saat dilimiyle karsilastirilir."""
    created = meta.get('created_at') or ''
    if not tag_time:
        return {'ok': False, 'error': f'etiket yerelde yok: git fetch origin tag {PREREG_TAG}', 'store_created': created}
    try:
        ok = _ts(created) > _ts(tag_time)
    except (TypeError, ValueError):
        ok = False
    return {'ok': ok, 'prereg_tag_time': tag_time, 'store_created': created}


def log_check(entries: list, n_rows: int) -> dict:
    last_n = None
    for e in entries:
        if e.get('kind') == 'ledger' and (e.get('ledger') or {}).get('n_sessions') is not None:
            last_n = e['ledger']['n_sessions']
    return {'ok': last_n is not None and last_n == n_rows, 'last_logged_sessions': last_n, 'ledger_rows': n_rows}


def code_ref() -> str | None:
    """Topluluk yolu esliginin kodu: ledger_parity.json commit'indeki `marl/sim_ledger.py` git nesnesinin SHA'si (satir
    sonu LF). Kayittaki `ledger_sha256` Windows calisma kopyasinin ham (CRLF) SHA'sidir; VDS'te (Linux, LF) ayni kod
    farkli SHA verir. Karsilastirma bu yuzden LF'te (D2 gunlugu da LF'e cevirerek yazar). git ya da commit yoksa None."""
    with open(PARITY_JSON, encoding='utf-8') as fh:
        commit = json.load(fh)['commit']
    r = subprocess.run(['git', 'show', f'{commit}:marl/sim_ledger.py'], capture_output=True)
    return hashlib.sha256(r.stdout).hexdigest() if r.returncode == 0 and r.stdout else None


def code_check(entries: list, ref_sha: str | None, wdates: list) -> dict:
    """Defteri ureten kod (§4 kod dondurulur; Fable uygunluk 7): penceredeki gunleri yazan her gunluk kaydinin
    `code_sha256`'si ayni ve icindeki `marl/sim_ledger.py`, topluluk yolu esliginin kodu (`code_ref`, LF)."""
    w = set(wdates)
    runs = [e for e in entries if e.get('kind') == 'ledger' and set((e.get('ledger') or {}).get('new_dates') or []) & w]
    shas = [e.get('code_sha256') for e in runs]
    distinct = {json.dumps(x, sort_keys=True) for x in shas}
    seen = sorted({(x or {}).get('marl/sim_ledger.py') or '-' for x in shas})
    ok = bool(runs) and None not in shas and len(distinct) == 1 and seen == [ref_sha]
    return {'ok': ok, 'n_writing_runs': len(runs), 'n_distinct_code': len(distinct), 'sim_ledger_ref': ref_sha,
            'sim_ledger_seen': seen}


def archive_checks() -> dict:
    from marl import frozen as FZ
    c, exp = {}, _expected_archives()
    for name in ('m9', 'm8-2026-final'):
        dest = os.path.join(FZ.FROZEN_ROOT, name)
        try:
            v = FZ.verify_archive(dest, forward=exp[name]['forward'])
            same = FZ.file_sha256(os.path.join(dest, 'manifest.json')) == exp[name]['manifest_sha256']
            c[f'archive_{name}'] = {'ok': same, 'n': v.get('n_policies'), 'manifest_same': same}
        except Exception as e:   # noqa: BLE001
            c[f'archive_{name}'] = {'ok': False, 'error': str(e)}
    return c


def panel_chain_check() -> tuple[dict, dict | None]:
    from marl import forward_panel as FP
    from marl import panel as PN
    try:
        FP.verify_source()
        a = PN.load_npz(os.path.join(FP.FWD_ROOT, FP.PANEL_FWD))
        p = FP.check_prefix(a, PN.load_npz(FP.PANEL_M8))
        return {'ok': True, 'rows': p['prefix_rows'], 'last': str(a['dates'][-1])}, a
    except Exception as e:   # noqa: BLE001
        return {'ok': False, 'error': str(e)}, None


def parity_check() -> dict:
    """Topluluk yolu esligi yeniden (F3 serileri olan makinede). Dosya yoksa ATLANIR (bozuk sayilmaz); defteri ureten
    kodun esitligi `code` denetimiyle ayrica baglanir (Fable uygunluk 1: 'dosya yok' ile 'eslik bozuk' ayri)."""
    if not os.path.isdir(os.path.join(F3_EVAL, 'M-none', 'AD4')):
        return {'ok': None, 'skipped': 'F3 serileri bu makinede yok; kayit ledger_parity.json'}
    r = subprocess.run([sys.executable, PARITY_SCRIPT], capture_output=True, text=True)
    return {'ok': r.returncode == 0, 'tail': (r.stdout or '').strip().splitlines()[-2:]}


def integrity(rows: pd.DataFrame, meta: dict, n: int | None) -> tuple[dict, list, list]:
    """Butunluk denetimleri (§7; INTEGRITY). n: pencere (okuma L, ara bakis 126; on denetim None = defterdeki her sey).
    Sharpe hesaplamaz. Donus: (denetimler, bozuk denetimler, pencere tarihleri)."""
    ref_sha = code_ref()
    c = archive_checks()
    c['panel_chain'], a = panel_chain_check()
    pdates = [str(d) for d in a['dates']] if a is not None else []
    entries = _log_entries()
    want, sids = set(strategy_ids()), set(rows['sid']) if len(rows) else set()
    empty = {'ok': None, 'note': 'defter henuz kurulmadi'}
    if not len(rows):
        for k in ('ledger', 'window', 'start', 'config', 'store_after_freeze', 'log', 'code'):
            c[k] = dict(empty)
        wdates = []
    else:
        c['ledger'] = {'ok': sids == want, 'n_strategies': len(sids), 'missing': sorted(want - sids),
                       'extra': sorted(sids - want)}
        c['window'], wdates = window_integrity(rows, pdates, n)
        c['start'] = start_check(wdates[0] if wdates else None, pdates,
                                 [e for e in entries if e.get('kind') == 'start_slip'])
        c['config'] = config_check(meta)
        c['store_after_freeze'] = freeze_check(meta, git('log', '-1', '--format=%cI', PREREG_TAG))
        c['log'] = log_check(entries, int(rows.groupby('sid').size().min()))
        c['code'] = code_check(entries, ref_sha, wdates)
    c['ledger_parity'] = parity_check()
    failed = [k for k in INTEGRITY if (c.get(k) or {}).get('ok') is False]
    return c, failed, wdates


def drift_check(support: dict) -> dict:
    """Girdi kaymasi (§7): esik asilirsa okuma UYARILI (durmaz)."""
    return {'ok': not support['exceeds'], 'mean_fwd_gt5': support['mean_fwd_gt5'], 'threshold': INPUT_DRIFT_MAX}


def apply_status(out: dict, reasons: list) -> dict:
    """UYARILI nedenleri uc etiket satirina da yazilir (K1, K1-R, K1-M8; Fable uygunluk 4)."""
    out['status'] = 'UYARILI' if reasons else 'TAMAM'
    if reasons:
        for key, _, _ in K1_ARMS:
            if (out.get(key) or {}).get('label_line'):
                out[key]['label_line'] += f" — UYARILI: {', '.join(reasons)}"
    return out


def accepted_integrity(failed: list, accepted: str | None) -> bool:
    """--accept-integrity yalniz ADIYLA verilen bozuk denetimleri kabul eder: bozuk kume listeyle AYNI olmali; yeni ortaya
    cikan bir bozukluk 'once dur' adimini atlamasin (Fable ikinci okuma ek 1)."""
    acc = {x.strip() for x in (accepted or '').split(',') if x.strip()}
    return bool(failed) and set(failed) == acc


def output_path(mode: str, out: str | None = None, fixed: dict | None = None) -> str:
    """Tek okuma bekcisi (Fable uygunluk 3): cikti SABIT yolda; baska --out reddedilir, dosya varsa durur."""
    fixed = fixed or {'final': FINAL_OUT, 'interim': INTERIM_OUT}
    p = fixed[mode]
    if out is not None and os.path.normcase(os.path.abspath(out)) != os.path.normcase(os.path.abspath(p)):
        raise SystemExit(f"cikti yolu sabit: {p} (baska yol ikinci okuma acar; reddedildi)")
    if os.path.exists(p):
        raise SystemExit(f"okuma zaten yapildi: {p} (ikinci okuma yok)")
    return p


def provenance() -> dict:
    def sha(p):
        with open(p, 'rb') as fh:
            return hashlib.sha256(fh.read()).hexdigest()
    return {'commit': git('rev-parse', 'HEAD'), 'git_dirty': bool(git('status', '--porcelain')),
            'script_sha256': sha(os.path.abspath(__file__)), 'f3_lib_sha256': sha(os.path.join('scripts', 'marl', 'f3_lib.py')),
            'prereg_sha256': sha(PREREG), 'prereg_tag': git('rev-parse', '--verify', '--quiet', f'{PREREG_TAG}^{{commit}}') or None}


def require_m8_first() -> None:
    if not os.path.exists(M8_READING):
        raise SystemExit(f"M8 ileri okumasi yok ({M8_READING}); M9 ara bakisi ve okumasi ondan once uretilmez (§4)")


# --- oz-test ---------------------------------------------------------------------------------------------------------
def _synth(n: int, eff: float = 0.0, seed: int = 3, member_drift: float = 0.0004, undef_sids=(), drop_sids=(),
           n_extra: int = 5, ident: bool = False) -> pd.DataFrame:
    """Sentetik defter (91 strateji). Grup icinde uye serileri = ortak yol + uye gurultusu (ident: gurultusuz);
    topluluk = uyelerin ortalamasi + eff (gunluk fazla getiri kaymasi), devri dusuk."""
    rng = np.random.default_rng(seed)
    T = n + n_extra
    dates = pd.bdate_range(FORWARD_START, periods=T).strftime('%Y-%m-%d').tolist()
    mkt = rng.normal(0.0004, 0.012, T)
    rf = np.full(T, 0.0015)
    R = {}
    for arm, groups in GROUPS.items():
        for g in groups:
            mem = []
            for s in g:
                x = rf + mkt + member_drift + (0 if ident else rng.normal(0, 0.006, T))
                R[mem_sid(arm, s)] = (x, 0.25)
                mem.append(x)
            R[ens_sid(arm, g)] = (np.mean(mem, axis=0) + (eff if arm == 'm9' else 0.0), 0.15)
    for g in GROUPS['m9']:
        R[static_sid(g)] = (rf + mkt + member_drift + rng.normal(0, 0.002, T), 0.02)
    for arm in SMOOTH_ARMS:
        for g in GROUPS[arm]:
            for s in g:
                R[smooth_sid(arm, s)] = (R[mem_sid(arm, s)][0] + rng.normal(0, 0.001, T), 0.08)
    for k in RULES:
        R[rule_sid(k)] = (rf + mkt + rng.normal(0, 0.003, T), 0.05)
    recs = []
    for sid, (x, tau) in R.items():
        if sid in drop_sids:
            continue
        if sid in undef_sids:
            x = rf.copy()
        for i in range(T):
            recs.append({'sid': sid, 'date': dates[i], 'row': 5000 + i, 'R': x[i], 'X': x[i] - rf[i], 'rf': rf[i],
                         'turnover': tau, 'cost_frac': 1e-4, 'cash_weight': 0.03, 'value': 1.0, 'n_sell_blocked': 0,
                         'eff_n': 15.0})
    return pd.DataFrame(recs)


def _f3_series(arm_dir: str, cfg: str, unit: str) -> dict:
    z = np.load(os.path.join(F3_EVAL, arm_dir, cfg, f'{unit}.npz'))
    n = z['val_R'].size
    return {'R': z['val_R'], 'X': z['val_X'], 'turnover': z['val_turnover'], 'cash_weight': z['val_cash_weight'],
            'n_sell_blocked': z['val_n_sell_blocked'], 'eff_n': np.zeros(n)}


def self_test(out_path: str | None = None) -> int:
    ok_all, recs = [], []

    def chk(name, ok):
        ok_all.append(bool(ok))
        recs.append({'name': name, 'ok': bool(ok)})
        print(f"[{'OK' if ok else 'HATA'}] {name}", flush=True)

    # 1 SR ve tanimsiz
    rng = np.random.default_rng(0)
    R = rng.normal(0.001, 0.01, 252)
    s = {'R': R, 'X': R - 0.0015, 'turnover': np.full(252, 0.2)}
    flat = {'R': np.full(252, 0.0015), 'X': np.zeros(252), 'turnover': np.zeros(252)}
    chk("1. nokta SR = excess_sharpe(R, rf = R - X); tanimsiz (tam nakit) -> (0, True)",
        abs(sr_point(s)[0] - excess_sharpe(R, rf=np.full(252, 0.0015))) < 1e-12 and sr_point(flat) == (0.0, True))
    # 2 kimlikler
    ids = strategy_ids()
    chk("2. defter sozlesmesi: 91 benzersiz strateji (48 uye, 12 topluluk, 3 sabit, 24 AD5, 4 kural)",
        len(ids) == 91 == len(set(ids)) and sum(i.startswith('policy/') for i in ids) == 48
        and sum(i.startswith('ensemble/') for i in ids) == 12 and sum(i.startswith('smooth/') for i in ids) == 24)
    # 3 pencere
    rows = _synth(L_SESSIONS, eff=0.0)
    dates, ser = window(rows, L_SESSIONS)
    stop = False
    try:
        window(rows[rows['row'] < 5000 + 200], L_SESSIONS)
    except SystemExit:
        stop = True
    chk("3. pencere tam ilk 252 seans (fazla 5 seans okunmaz); 200 seansta okuma durur",
        len(dates) == 252 and dates[0] == FORWARD_START and all(len(v['R']) == 252 for v in ser.values()) and stop)
    # 4 karar kurallari ve cumleler (saf fonksiyonlar)
    chk("4. etiket: p <= 0,001 destekler; T < 0 ve ust sinir < 0 celisir; digerleri belirsiz",
        verdict_of(0.1, 0.001, 0.3) == 'destekler' and verdict_of(0.1, 0.0011, 0.3) == 'belirsiz'
        and verdict_of(-0.1, 0.99, -0.01) == 'celisir' and verdict_of(-0.1, 0.9, 0.02) == 'belirsiz'
        and verdict_of(0.05, 0.2, 0.2) == 'belirsiz')
    chk("5. okuma cumlesi secimi (§5): destekler +/- rejim, celisir Tm <= 0 / > 0, belirsiz S3 / S4",
        k1_sentence('destekler', 0.1, 0.1, False) == SENT['S1'] and k1_sentence('destekler', -0.1, 0.2, True) == SENT['S2']
        and k1_sentence('celisir', -0.1, 0.0, False).endswith(SENT['S5a'])
        and k1_sentence('celisir', -0.3, 0.1, False).endswith(SENT['S5b'])
        and k1_sentence('belirsiz', -0.1, 0.05, True) == SENT['S3']
        and k1_sentence('belirsiz', -0.1, 0.05, False) == SENT['S4'] and k1_sentence('belirsiz', 0.1, 0.05, True) == SENT['S4']
        and k1_sentence('EKSIK', 0, 0, False) is None)
    # 6 buyuk pozitif etki -> destekler; sema tam
    nb = 2000
    out = analyze(_synth(L_SESSIONS, eff=0.002), n_boot=nb)
    k = out['k1']
    chk("6. buyuk etki: destekler, p <= 0,001; K1 / K1-R / K1-M8 ve betimsel sema (§7) tam; ara bakis yalniz nokta",
        k['verdict'] == 'destekler' and k['p'] <= THRESHOLD and set(K1_FIELDS) <= set(k)
        and all(set(K1_FIELDS) <= set(out[x]) for x in ('k1_r', 'k1_m8')) and set(DESC_FIELDS) - {'input_support'}
        <= set(out['descriptive']) and set(out['interim']) == {'window', 'T', 'T0', 'Tm', 'member_mean_sr', 'turnover', 'note'}
        and out['interim']['window']['n_sessions'] == 126 and k['label_line'].startswith(LABEL_PREFIX)
        and CONDITIONAL_NULL in k['label_line'] and out['k1_r']['role'] == 'betimsel'
        and out['k1_r']['label_line'].startswith(LABEL_PREFIXES['k1_r'])
        and out['k1_m8']['label_line'].startswith(LABEL_PREFIXES['k1_m8'])
        and k['p_nan_path']['p'] == k['p'] and k['p_nan_path']['n_nan'] == 0)
    # 7 etki yok (uyeler ozdes, topluluk = uye): T* her tekrarda 0 -> p = 1, belirsiz
    o0 = analyze(_synth(L_SESSIONS, eff=0.0, ident=True), n_boot=nb)
    chk("7. ortak gun indisleri: topluluk = uyeler (ozdes seri) -> T = 0, T* = 0, p = 1, belirsiz",
        abs(o0['k1']['T']) < 1e-12 and o0['k1']['p'] == 1.0 and o0['k1']['verdict'] == 'belirsiz')
    # 8 buyuk negatif -> celisir; kucuk negatif -> belirsiz (nokta tahmini negatif)
    on = analyze(_synth(L_SESSIONS, eff=-0.002), n_boot=nb)
    ow = analyze(_synth(L_SESSIONS, eff=-0.0001, seed=8), n_boot=nb)
    chk("8. buyuk negatif etki -> celisir (S5 cumlesi); kucuk negatif -> 'belirsiz (nokta tahmini negatif)'",
        on['k1']['verdict'] == 'celisir' and on['k1']['sentence'].startswith(SENT['S5'])
        and ow['k1']['T'] < 0 and ow['k1']['verdict'] == 'belirsiz' and ow['k1']['label'] == LABELS['belirsiz_neg'])
    # 9 rejim kosullu (uyeler zararda)
    orr = analyze(_synth(L_SESSIONS, eff=0.002, member_drift=-0.0015), n_boot=nb)
    chk("9. uyelerin ortalama Sharpe'i <= 0 -> 'rejim koşullu' notu ve S2 cumlesi",
        orr['k1']['member_mean_sr'] <= 0 and orr['k1']['regime_conditional'] and 'rejim koşullu' in orr['k1']['label_line']
        and orr['k1']['sentence'] == SENT['S2'])
    # 10 tanimsiz ve eksik
    ou = analyze(_synth(L_SESSIONS, eff=0.002, undef_sids=[mem_sid('m9', 201)]), n_boot=nb)
    om = analyze(_synth(L_SESSIONS, eff=0.002, drop_sids=[mem_sid('m9', 205)]), n_boot=nb)
    oa = k1_stats({}, None, 'm9', 'birincil')
    chk("10. tanimsiz uye -> SR 0 + tanimsiz_uyarisi (duyarlilik p_nan_path NaN sayar); eksik uyeli grup K1'e girmez "
        "(EKSIK_GRUP, 2 grup); tam grup yoksa EKSIK",
        'tanimsiz_uyarisi' in ou['k1']['flags'] and mem_sid('m9', 201) in ou['k1']['undefined']['sids_20bps']
        and ou['k1']['p'] is not None and ou['k1']['n_boot_undefined_sr'] == nb
        and ou['k1']['p_nan_path']['n_nan'] > 0
        and om['k1']['n_groups'] == 2 and 'EKSIK_GRUP' in om['k1']['flags'] and oa['verdict'] == 'EKSIK')
    # 11 egitimsiz kol kurali (yalniz T > 0) ve K3 / K4 cumleleri
    d = {'k3': {'delta': -0.1}, 'k4': {'delta': -0.2}, 'untrained_T': {'delta': 0.06}}
    s1 = sentences_desc({'verdict': 'destekler', 'T': 0.1}, d)
    s2 = sentences_desc({'verdict': 'belirsiz', 'T': -0.1}, {**d, 'untrained_T': {'delta': 0.5}})
    chk("11. cumleler: destekler + sabit portfoyun altinda K3a; egitimsiz T > T/2 (T > 0) U1; T <= 0 iken U1 yok; K4a",
        s1 == [SENT['K3a'], SENT['U1'], SENT['K4a']] and s2 == [SENT['K4a']])
    # 12 F3 2020 AD4 yeniden uretimi (tasarim penceresi; F3 dosyalari bu makinede varsa)
    if os.path.isdir(os.path.join(F3_EVAL, 'M-none', 'AD4')) and os.path.exists(F3_SUMMARY):
        with open(F3_SUMMARY, encoding='utf-8') as fh:
            f3 = json.load(fh)
        ref = f3['family']['AD4']['2021']
        refp = {b: ref['p'][b]['20']['p'] for b in ('10', '5', '20')}
        nul = f3['descriptive']['null_replication']['AD4']
        ser3 = {}
        for arm, arm_dir, seeds in (('m9', 'M-none', L.UNIT_SEEDS), ('m9null', 'null', L.NULL_SEEDS)):
            for g in GROUPS[arm]:
                ser3[ens_sid(arm, g)] = _f3_series(arm_dir, 'AD4', f'g{g[0]}')
            for s_ in seeds:
                ser3[mem_sid(arm, s_)] = _f3_series(arm_dir, 'AD1', f's{s_}')
        n3 = ser3[mem_sid('m9', 201)]['R'].size
        b3 = Boot(ser3, n3, N_BOOT)
        r3 = k1_stats(ser3, b3, 'm9', 'birincil')
        rn = k1_stats(ser3, Boot(ser3, n3, N_BOOT, (BLOCK,)), 'm9null', 'betimsel')
        gt = list(r3['T_g'].values())
        chk(f"12. F3 2020 AD4: T {r3['T']:+.4f} (kayit {ref['est_20bps']['mean']:+.4f}), T0, T_g ve p (blok 10/5/20: "
            f"{r3['p']}/{r3['p_block5']}/{r3['p_block20']}) F3 kaydiyla ayni; grup t-testi p {r3['p_ttest']:.4f} "
            f"(F2 §6.2: 0,0051); bos kol T ve p ayni",
            abs(r3['T'] - ref['est_20bps']['mean']) < 1e-9 and abs(r3['T0'] - ref['est_0bps']['mean']) < 1e-9
            and all(abs(a - b) < 1e-9 for a, b in zip(gt, ref['est_20bps']['per_unit']))
            and (r3['p'], r3['p_block5'], r3['p_block20']) == (refp['10'], refp['5'], refp['20'])
            and abs(r3['p_ttest'] - 0.0051) < 5e-5            # F2 belgesi §6.2 sonradan denetim: 2020 tek yonlu p 0,0051
            and abs(rn['T'] - nul['est_20bps']['mean']) < 1e-9 and rn['p'] == nul['p_unadj_20bps']['p'])
    else:
        recs.append({'name': '12. F3 2020 AD4 yeniden uretimi', 'ok': None, 'skipped': True})
        print("[ATLANDI] 12. F3 2020 serileri / ozeti yok (yalniz F3'un kostugu makinede)")
    # 13 tek okuma: sabit yol, baska --out reddedilir, dosya varsa durur
    with tempfile.TemporaryDirectory() as tmp:
        p = os.path.join(tmp, 'r.json')
        with open(p, 'w', encoding='utf-8') as fh:
            fh.write('{}')
        r = subprocess.run([sys.executable, os.path.abspath(__file__), '--out', p], capture_output=True, text=True)
        msgs = []
        for mode, out_, fixed in (('final', None, {'final': p}), ('interim', p, {'interim': p}),
                                  ('final', os.path.join(tmp, 'x.json'), {'final': os.path.join(tmp, 'y.json')})):
            try:
                output_path(mode, out_, fixed)
                msgs.append('gecti')
            except SystemExit as e:
                msgs.append(str(e))
        ok13 = (r.returncode != 0 and 'sabit' in (r.stdout + r.stderr) and 'zaten' in msgs[0] and 'zaten' in msgs[1]
                and 'sabit' in msgs[2])
        chk("13. tek okuma: cikti yolu sabit (baska --out reddedilir), dosya varsa okuma durur", ok13)
    # 14 pencere butunlugu (Fable uygunluk 2)
    syn = _synth(10, n_extra=0)
    pd_ = sorted(set(syn['date']))
    pdates = ['2026-12-30', '2026-12-31'] + pd_
    syn = syn.assign(row=syn['row'] - 5000 + 2)
    w_ok, wd = window_integrity(syn, pdates, 10)
    gap = syn[~((syn['sid'] == mem_sid('m9', 201)) & (syn['row'] == 6))]
    w_gap, _ = window_integrity(gap, pdates, None)
    w_shift, _ = window_integrity(syn.assign(row=syn['row'] + 1), pdates + ['2027-01-18'], 10)
    w_short, _ = window_integrity(syn, pdates, 11)
    chk("14. pencere butunlugu: ardisik row + panel tarihiyle ayni + stratejiler arasi ayni; atlanan seans, kayik satir "
        "ve eksik seans bozuk",
        w_ok['ok'] and wd == pd_ and not w_gap['ok'] and not w_shift['ok'] and not w_short['ok'])
    # 15 ilk yurutme gunu (§4): one alinmaz, kayma kayitli ve <= 20 seans
    pdx = pd.bdate_range('2026-12-28', periods=40).strftime('%Y-%m-%d').tolist()
    ev = [{'kind': 'start_slip'}]
    chk("15. ilk yurutme gunu: planlanan seans tamam; erken baslangic bozuk; kayma kayitsiz bozuk, kayitli <= 20 tamam, "
        "> 20 bozuk; defter yoksa denetim yok",
        start_check(FORWARD_START, pdx, [])['ok'] is True and start_check('2026-12-31', pdx, ev)['ok'] is False
        and start_check(pdx[10], pdx, [])['ok'] is False and start_check(pdx[10], pdx, ev)['ok'] is True
        and start_check(pdx[30], pdx, ev)['ok'] is False and start_check(None, pdx, [])['ok'] is None)
    # 16 UYARILI eki uc etiket satirinda; beyanlar; saat dilimli damga
    o16 = apply_status({k_: {'label_line': 'x'} for k_, _, _ in K1_ARMS}, ['girdi kayması'])
    f16 = freeze_check({'created_at': '2027-01-04T19:30:00+00:00'}, '2026-12-17T21:00:00+03:00')
    f16b = freeze_check({'created_at': '2026-12-17T18:30:00+00:00'}, '2026-12-17T21:40:00+03:00')
    chk("16. UYARILI nedeni K1, K1-R ve K1-M8 satirlarinda; beyanlar ve okuma sonrasi adim tanimli; depo damgasi saat "
        "dilimiyle karsilastirilir; kabul bayragi yalniz adiyla verilen bozuk kumeyi kabul eder",
        all(o16[k_]['label_line'].endswith('UYARILI: girdi kayması') for k_, _, _ in K1_ARMS)
        and o16['status'] == 'UYARILI' and len(DECLARATIONS) >= 5 and AFTER_READING
        and f16['ok'] and not f16b['ok'] and not freeze_check({'created_at': 'x'}, '')['ok']
        and accepted_integrity(['log', 'code'], 'code, log') and not accepted_integrity(['log', 'code'], 'log')
        and not accepted_integrity(['log'], 'log,code') and not accepted_integrity([], 'log'))
    # 17 devir tanimi: ilk gun (tam nakitten alim) haric
    ser17 = {mem_sid('m9', 201): {'R': np.full(5, 0.001), 'X': np.full(5, 0.0005), 'turnover': np.array([1.0, .2, .2, .2, .2]),
                                  'cash_weight': np.zeros(5), 'n_sell_blocked': np.zeros(5), 'eff_n': np.full(5, 10.0)}}
    at = arm_table(ser17)
    chk("17. devir: pencerenin ilk gunu haric (F3 tanimi), tanim ciktida",
        abs(at['per_strategy'][mem_sid('m9', 201)]['turnover'] - 0.2) < 1e-15 and at['turnover_definition'] == TURNOVER_DEF)
    # 18 defteri ureten kod: satir yazan kayitlarin kod SHA'si tek ve esligin kodu (LF); pencere disi kayit sayilmaz
    ref = 'a' * 64
    e_ok = [{'kind': 'ledger', 'ledger': {'new_dates': ['d1']}, 'code_sha256': {'marl/sim_ledger.py': ref, 'x': '1'}},
            {'kind': 'ledger', 'ledger': {'new_dates': []}, 'code_sha256': None},
            {'kind': 'ledger', 'ledger': {'new_dates': ['d9']}, 'code_sha256': {'marl/sim_ledger.py': 'b' * 64}}]
    e_two = e_ok[:1] + [{'kind': 'ledger', 'ledger': {'new_dates': ['d2']},
                         'code_sha256': {'marl/sim_ledger.py': ref, 'x': '2'}}]
    cr = code_ref()
    with open(os.path.join('marl', 'sim_ledger.py'), 'rb') as fh:
        lf = hashlib.sha256(fh.read().replace(b'\r\n', b'\n')).hexdigest()
    chk("18. kod denetimi: penceredeki satir yazan kayitlarin kod SHA'si tek ve esligin kodu; pencere disi kayit ve "
        "satir yazmayan kayit sayilmaz; ikinci kod surumu ya da farkli sim_ledger bozuk; referans git nesnesi (LF) = "
        "calisma kopyasi",
        code_check(e_ok, ref, ['d1', 'd2'])['ok'] and not code_check(e_two, ref, ['d1', 'd2'])['ok']
        and not code_check(e_ok, 'c' * 64, ['d1'])['ok'] and not code_check([], ref, ['d1'])['ok']
        and cr is not None and cr == lf)       # calisma kopyasi (LF'e cevrilmis) = esligi gecen kod
    n_ok = sum(ok_all)
    print(f"\n{'=' * 60}\nSonuc: {n_ok} gecti, {len(ok_all) - n_ok} kaldi")
    if out_path:
        os.makedirs(os.path.dirname(out_path), exist_ok=True)
        with open(out_path, 'w', encoding='utf-8') as fh:
            json.dump({'protocol': 'phase-12-m9-prereg.md v1.0 §7 (okuma kodu; ilk yurutme gunu oncesi kosul 4)',
                       'n_ok': n_ok, 'n_fail': len(ok_all) - n_ok, 'checks': recs, 'provenance': provenance()},
                      fh, indent=1, ensure_ascii=False)
    return 0 if all(ok_all) else 1


def preflight() -> int:
    """On denetim (Fable uygunluk 1): yalniz butunluk denetimleri; Sharpe hesaplanmaz, dosya yazilmaz. D2 defteri
    kurulunca bir kez ve okumadan once kosulur. Defter yoksa depodan bagimsiz denetimler kosar. 0 = bozuk denetim yok."""
    from marl import forward_job as FJ
    meta, _, rows = FJ.load_store(STORE)
    c, failed, wdates = integrity(rows, meta, None)
    for k in INTEGRITY:
        v = c.get(k) or {}
        tag = {True: 'OK', False: 'BOZUK', None: '--'}[v.get('ok')]
        extra = {x: v[x] for x in v if x not in ('ok', 'slip_events', 'problems')}
        print(f"[{tag}] {k}: {json.dumps(extra, ensure_ascii=False, default=str)[:200]}")
    print(f"\n{'=' * 60}\non denetim: {len(failed)} bozuk ({', '.join(failed) or '-'}); defterde {len(wdates)} seans")
    return 1 if failed else 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--self-test', action='store_true')
    ap.add_argument('--preflight', action='store_true', help='yalniz butunluk denetimleri (Sharpe yok, dosya yok)')
    ap.add_argument('--interim', action='store_true', help='126. seans ara bakisi (betimsel)')
    ap.add_argument('--accept-integrity', default=None, metavar='AD1,AD2',
                    help='adlari verilen bozuk butunluk denetimleri incelendi ve duzeltilemez: okuma UYARILI (§7)')
    ap.add_argument('--event-ref', default=None, help='--accept-integrity ile zorunlu: veri olayi incelemesinin kaydi')
    ap.add_argument('--out', default=None, help='yalniz --self-test; okumada yol sabittir')
    a = ap.parse_args()
    if a.self_test:
        sys.exit(self_test(a.out))
    if a.preflight:
        sys.exit(preflight())
    path = output_path('interim' if a.interim else 'final', a.out)
    require_m8_first()
    from marl import forward_job as FJ
    meta, _, rows = FJ.load_store(STORE)
    if rows.empty:
        raise SystemExit("defter bos")
    chk, failed, wdates = integrity(rows, meta, INTERIM_SESSIONS if a.interim else L_SESSIONS)
    if failed and not (accepted_integrity(failed, a.accept_integrity) and (a.event_ref or '').strip()):
        raise SystemExit(f"butunluk denetimi bozuk: {', '.join(failed)}. Okuma yapilmadi (Sharpe hesaplanmadi). Once "
                         "duzeltilebilir bir veri olayi mi diye bak (§7, M8 ileri okuma eki §5); duzeltilemiyorsa "
                         f"--accept-integrity {','.join(failed)} --event-ref <inceleme kaydi> ile UYARILI okuma. "
                         "Ayrinti: --preflight")
    chk['m8_reading_first'] = {'ok': True, 'path': M8_READING.replace(os.sep, '/')}
    chk['integrity_override'] = {'accepted': sorted(failed), 'event_ref': a.event_ref} if failed else None
    if a.interim:
        out = {'interim': interim(rows), 'checks': chk, 'declarations': DECLARATIONS}
        reasons = list(failed)
        out['status'] = 'UYARILI' if reasons else 'TAMAM'
    else:
        support = input_support(wdates)
        chk['input_drift'] = drift_check(support)
        out = analyze(rows)
        out['descriptive']['input_support'] = support
        reasons = list(failed) + (['girdi kayması'] if support['exceeds'] else [])
        apply_status(out, reasons)
        out['checks'] = chk
        out['declarations'] = DECLARATIONS
        out['after_reading'] = AFTER_READING
    chk['all_ok'] = not reasons
    chk['reasons'] = reasons
    out['provenance'] = provenance()
    out['prereg'] = PREREG
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as fh:
        json.dump(out, fh, indent=1, ensure_ascii=False, default=str)
    if a.interim:
        print('ara bakis yazildi (betimsel):', path)
    else:
        print(out['k1']['label_line'])
        print('durum:', out['status'])


if __name__ == '__main__':
    try:
        sys.stdout.reconfigure(errors='replace')
    except Exception:   # noqa: BLE001
        pass
    main()
