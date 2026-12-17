"""Faz 12/F0 okumasi: egitimsiz politika referansina F1'in ONCEDEN YAZILAN karar tablosunu betimsel uygular.

Ana soru: politikalar ogrenmiyor mu, ogrenip genellemiyor mu? Girdi `run_f0.py` cikti dizinindeki politika kayitlari
(<kat>/<kol>/s<tohum>.json). Her (kat, kol) icin tohum basina esli farklar:
  * egitim etkisi: son - ilk (secilen = 10 noktanin en iyisi, dogrulamada yukari yanli; ayrica raporlanir),
  * 20 bps ve maliyetsiz Sharpe, devir; egitim ve dogrulama pencereleri.
Siniflama `f1_lib.classify` (phase-12-f1-design.md §3 Tablo 1, F0 sonuclari okunmadan yazildi) ve Tablo 5
(`turnover_reading`). Kollar boyunca: tohum basina 6 katin ortalamasi (tohumlar katlar arasinda ayni numara).

Test penceresi OKUNMAZ: girdi kayitlari yalniz egitim ve dogrulama metriklerini tasir; okuyucu baska pencere anahtari
gorurse durur. Ana venv (numpy).

    python scripts/marl/read_f0.py --in-dir results/phase12_f0 --out results/phase12_f0/f0_reading.json
"""
from __future__ import annotations

import argparse
import glob
import hashlib
import json
import os
import subprocess
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import f0_lib as L0  # noqa: E402
import f1_lib as L1  # noqa: E402

METRICS = ('sr', 'sr_0bps', 'turnover', 'eff_n', 'cash')

# Notr etiket adlari (hakem-rl ikinci okuma 2026-12-17; tasarim v0.2 "uyum x genelleme"). Kod anahtarlari (f1_lib.classify)
# F1 kosusu sirasinda degistirilmedi; okuyucular bu eslemeyle yazar.
LABELS = {   # 'artis' = change_state kurali (ort. > 0,3, > 2 SE, tohumlarin >= %75'i); 'esik artis yok' = duz ya da dusus
    'A_ogreniyor_genelliyor': 'A_egitimde_ve_dogrulamada_artis',
    'B_ogreniyor_genellemiyor': 'B_egitimde_artis_dogrulamada_esik_artis_yok',
    'C_ogrenmiyor': 'C_egitimde_esik_artis_yok',
    'D_egitim_sharpe_dusuruyor': 'D_egitimde_dusus',
    'belirsiz': 'belirsiz',
}


def label(key: str) -> str:
    return LABELS.get(key, key)


def two_group(x, y, n_perm: int = 20000) -> dict:
    """Iki bagimsiz tohum grubunun ortalama farki (x - y) ve permutasyon p'si (iki yonlu; betimsel)."""
    x = np.asarray([v for v in x if v is not None], dtype=float)
    y = np.asarray([v for v in y if v is not None], dtype=float)
    if x.size < 2 or y.size < 2:
        return {'diff': None, 'p_perm': None, 'n': [int(x.size), int(y.size)]}
    d = float(x.mean() - y.mean())
    z = np.r_[x, y]
    rng = np.random.default_rng(0)
    null = np.empty(n_perm)
    for i in range(n_perm):
        q = rng.permutation(z)
        null[i] = q[:x.size].mean() - q[x.size:].mean()
    se = float(np.sqrt(x.var(ddof=1) / x.size + y.var(ddof=1) / y.size))
    return {'diff': d, 'se_welch': se, 'p_perm': float((1 + (np.abs(null) >= abs(d) - 1e-15).sum()) / (n_perm + 1)),
            'n': [int(x.size), int(y.size)]}


def _sha(path: str) -> str:
    with open(path, 'rb') as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def load(src: str) -> list[dict]:
    """`src` = run_f0 cikti dizini (<kat>/<kol>/s<tohum>.json) ya da arsivdeki birlesik liste (f0_policies.json)."""
    if os.path.isfile(src):
        with open(src, encoding='utf-8') as fh:
            pairs = [(f"{src}[{i}]", r) for i, r in enumerate(json.load(fh))]
    else:
        pairs = []
        for p in sorted(glob.glob(os.path.join(src, '*', '*', 's*.json'))):
            with open(p, encoding='utf-8') as fh:
                pairs.append((p, json.load(fh)))
    for p, r in pairs:
        for pt in r['points'].values():
            extra = set(pt) - set(L0.ALLOWED_WINDOWS)
            if extra:
                raise L0.WindowGuardError(f"{p}: izin verilmeyen pencere {sorted(extra)}")
    return [r for _, r in pairs]


def bundle(in_dir: str, dst: str) -> int:
    """Arsiv icin politika kayitlarini tek listeye yazar (icerik degismez; sira kat, kol, tohum)."""
    recs = load(in_dir)
    recs.sort(key=lambda r: (str(r['fold']), r['arm'], str(r['seed'])))
    with open(dst, 'w', encoding='utf-8') as fh:
        json.dump(recs, fh, separators=(',', ':'))
    return len(recs)


def diffs(ar: list[dict], later: str, w: str, m: str) -> dict:
    """Tohum -> (later - init) farki; eksik nokta atlanir."""
    out = {}
    for r in ar:
        a = (r['points'].get(later, {}).get(w) or {}).get(m)
        b = (r['points'].get('init', {}).get(w) or {}).get(m)
        if a is not None and b is not None and np.isfinite(a) and np.isfinite(b):
            out[r['seed']] = a - b
    return out


def level(ar: list[dict], pt: str, w: str, m: str) -> float | None:
    xs = [(r['points'].get(pt, {}).get(w) or {}).get(m) for r in ar]
    xs = [x for x in xs if x is not None and np.isfinite(x)]
    return float(np.mean(xs)) if xs else None


def read_cell(ar: list[dict]) -> dict:
    cell: dict = {'n_seeds': len(ar), 'levels': {}, 'final_minus_init': {}, 'selected_minus_init': {},
                  'selected_minus_final': {}}
    for w in L0.ALLOWED_WINDOWS:
        cell['levels'][w] = {pt: {m: level(ar, pt, w, m) for m in METRICS} for pt in ('init', 'selected', 'final')}
        for later in ('final', 'selected'):
            cell[f'{later}_minus_init'][w] = {m: L0.paired(list(diffs(ar, later, w, m).values()))
                                              for m in ('sr', 'sr_0bps', 'turnover')}
        sel, fin = diffs(ar, 'selected', w, 'sr'), diffs(ar, 'final', w, 'sr')
        cell['selected_minus_final'][w] = L0.paired([sel[s] - fin[s] for s in sorted(set(sel) & set(fin))])
    fmi = cell['final_minus_init']
    cell['state'] = {w: L1.change_state(fmi[w]['sr']) for w in L0.ALLOWED_WINDOWS}
    cell['decision_row'] = L1.classify(fmi['train']['sr'], fmi['val']['sr'])
    cell['decision_label'] = label(cell['decision_row'])
    cell['turnover_reading'] = {w: L1.turnover_reading(fmi[w]['sr'], fmi[w]['sr_0bps']) for w in L0.ALLOWED_WINDOWS}
    return cell


def pooled(recs: list[dict], arm: str, folds: list[str]) -> dict:
    """Tohum basina katlar ortalamasi (yalniz butun katlarda bulunan tohumlar)."""
    out: dict = {}
    for w in L0.ALLOWED_WINDOWS:
        per_fold = {}
        for f in folds:
            ar = [r for r in recs if str(r['fold']) == f and r['arm'] == arm]
            per_fold[f] = {m: diffs(ar, 'final', w, m) for m in ('sr', 'sr_0bps')}
        out[w] = {}
        for m in ('sr', 'sr_0bps'):
            seeds = set.intersection(*(set(per_fold[f][m]) for f in folds)) if folds else set()
            out[w][m] = L0.paired([float(np.mean([per_fold[f][m][s] for f in folds])) for s in sorted(seeds)])
    out['decision_row'] = L1.classify(out['train']['sr'], out['val']['sr'])
    out['decision_label'] = label(out['decision_row'])
    out['turnover_reading'] = {w: L1.turnover_reading(out[w]['sr'], out[w]['sr_0bps']) for w in L0.ALLOWED_WINDOWS}
    out['folds'] = folds
    return out


def same_config(recs: list[dict], fold: str, arms=('M-none', 'null')) -> dict:
    """Ayni yapilandirmanin tohum gruplari havuzu (M-none 201-212 + null 213-224 = 24 tohum; danisma 2026-12-17)."""
    ar = [r for r in recs if str(r['fold']) == fold and r['arm'] in arms]
    out: dict = {'arms': list(arms), 'n_seeds': len(ar)}
    for w in L0.ALLOWED_WINDOWS:
        out[w] = {m: L0.paired(list(diffs(ar, 'final', w, m).values())) for m in ('sr', 'sr_0bps')}
        out[w]['levels'] = {pt: level(ar, pt, w, 'sr') for pt in ('init', 'selected', 'final')}
    out['decision_row'] = L1.classify(out['train']['sr'], out['val']['sr'])
    out['decision_label'] = label(out['decision_row'])
    out['turnover_reading'] = {w: L1.turnover_reading(out[w]['sr'], out[w]['sr_0bps']) for w in L0.ALLOWED_WINDOWS}
    # Gruplar ayri ve farklari (hakem-rl ikinci okuma: "ayni yapilandirma" gerekcesi tasarimla, burada betimsel denetim)
    out['groups'] = {}
    for arm in arms:
        g = [r for r in ar if r['arm'] == arm]
        out['groups'][arm] = {w: L0.paired(list(diffs(g, 'final', w, 'sr').values())) for w in L0.ALLOWED_WINDOWS}
    if len(arms) == 2:
        g0 = [r for r in ar if r['arm'] == arms[0]]
        g1 = [r for r in ar if r['arm'] == arms[1]]
        out['group_difference'] = {w: two_group(list(diffs(g0, 'final', w, 'sr').values()),
                                                list(diffs(g1, 'final', w, 'sr').values()))
                                   for w in L0.ALLOWED_WINDOWS}
    return out


def ew_reference(recs: list[dict], panel: str) -> dict:
    """Her kat penceresinde 1/N (M8'in rule_series('ew')'si, 20 bps): hakem-rl BUYUK 1 (ayni tabloda 1/N)."""
    if not os.path.exists(panel):
        return {'status': f'panel yok: {panel}'}
    sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
    from marl import panel as PN
    from marl.rule_baselines import rule_series

    arr = PN.load_npz(panel)
    out: dict = {}
    for f in sorted({str(r['fold']) for r in recs}):
        rows = next(r['rows'] for r in recs if str(r['fold']) == f)
        out[f] = {}
        for w in L0.ALLOWED_WINDOWS:
            s, e = (int(x) for x in rows[w])
            ser = rule_series(arr, s, e, 'ew', cost_bps_roundtrip=20.0)
            out[f][w] = L0.score_series(ser['R'], ser['X'], ser['turnover'])
    out['panel_sha256'] = arr.get('sha256')
    return out


def year_spread(cells: dict, arm: str) -> dict:
    """Katlar arasi yayilim (betimsel; Fable): kat basina (son - ilk) ortalamalarinin listesi, ortalama ve std."""
    out = {}
    for w in L0.ALLOWED_WINDOWS:
        xs = [cells[f][arm]['final_minus_init'][w]['sr']['mean'] for f in sorted(cells) if arm in cells[f]]
        xs = [x for x in xs if x is not None]
        out[w] = {'per_fold': xs, 'mean': float(np.mean(xs)) if xs else None,
                  'sd_across_folds': float(np.std(xs, ddof=1)) if len(xs) > 1 else None}
    return out


def git_head() -> str:
    try:
        return subprocess.run(['git', 'rev-parse', 'HEAD'], capture_output=True, text=True, cwd=HERE,
                              check=True).stdout.strip()
    except Exception:  # noqa: BLE001
        return 'bilinmiyor'


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--in-dir', default='results/phase12_f0', help='run_f0 cikti dizini ya da f0_policies.json')
    ap.add_argument('--out', default=None)
    ap.add_argument('--bundle', default=None, help='politika kayitlarini bu dosyaya tek liste olarak yaz (arsiv)')
    ap.add_argument('--panel', default=os.path.join('data', 'marl', 'panel_m8.npz'), help='1/N referansi icin M8 paneli')
    a = ap.parse_args()
    if a.bundle:
        print('birlestirildi:', bundle(a.in_dir, a.bundle), '->', a.bundle)
    recs = load(a.in_dir)
    folds = sorted({str(r['fold']) for r in recs})
    arms = sorted({r['arm'] for r in recs})
    cells = {f: {arm: read_cell([r for r in recs if str(r['fold']) == f and r['arm'] == arm])
                 for arm in arms if any(str(r['fold']) == f and r['arm'] == arm for r in recs)} for f in folds}
    counts: dict = {}
    for f in folds:
        for arm, c in cells[f].items():
            counts.setdefault(arm, {}).setdefault(c['decision_label'], []).append(f)
    full = [f for f in folds if all(arm in cells[f] for arm in arms)]
    out = {
        'question': 'politikalar ogrenmiyor mu, ogrenip genellemiyor mu (son - ilk, egitim vs dogrulama)',
        'rule': 'f1_lib.classify + turnover_reading (phase-12-f1-design.md §3 Tablo 1 ve 5; esik 0,3 Sharpe, >2 SE, '
                'tohumlarin >= %75\'i ayni isaret). F0 icin BETIMSEL: dogrulama yili onceki katin test yilidir (wf-v1). '
                'Etiket adlari notr (decision_label; LABELS); decision_row kod anahtaridir.',
        'labels': LABELS,
        'cells': cells,
        'decision_counts': counts,
        'pooled_over_folds': {arm: pooled(recs, arm, full) for arm in arms},
        'same_config_2021': same_config(recs, '2021') if '2021' in folds else None,
        'reference_ew': ew_reference(recs, a.panel),
        'year_spread': {arm: year_spread(cells, arm) for arm in arms},
        'm9_input_note': ('M9 tasarimina YALNIZ 2021 kati girer (dogrulama 2020). Diger katlarin dogrulama yillari M8\'in '
                          '2021-2025 test yillaridir: yalniz sinirlilik beyani; F2 gerekcesine ve kol secimine giremez.'),
        'health': {'n_policies': len(recs), 'folds': folds, 'arms': arms,
                   'per_fold_arm': {f: {arm: c['n_seeds'] for arm, c in cells[f].items()} for f in folds},
                   'max_reproduction_error_val_sr': max((r.get('reproduction_error_val_sr') or 0.0) for r in recs),
                   'test_read': False},
        'provenance': {'git_head': git_head(), 'created': time.strftime('%Y-%m-%d %H:%M:%S'),
                       'script_sha256': {fn: _sha(os.path.join(HERE, fn))
                                         for fn in ('read_f0.py', 'f0_lib.py', 'f1_lib.py')}},
    }
    out['input'] = {'policies_sha256': hashlib.sha256(json.dumps(
        sorted(recs, key=lambda r: (str(r['fold']), r['arm'], str(r['seed']))), separators=(',', ':')).encode()).hexdigest()}
    dst = a.out or os.path.join(a.in_dir if os.path.isdir(a.in_dir) else os.path.dirname(a.in_dir), 'f0_reading.json')
    with open(dst, 'w', encoding='utf-8') as fh:
        json.dump(out, fh, indent=1)
    for f in folds:
        print(f"\n== kat {f}")
        for arm, c in cells[f].items():
            t, v = c['final_minus_init']['train']['sr'], c['final_minus_init']['val']['sr']
            print(f"  {arm:7s} egitim(son-ilk) {t['mean']:+.3f}+-{t['se_seed'] or 0:.3f} ({t['n_pos']}/{t['n']}) | "
                  f"dogr.(son-ilk) {v['mean']:+.3f}+-{v['se_seed'] or 0:.3f} ({v['n_pos']}/{v['n']}) | "
                  f"{c['decision_label']} | devir {c['turnover_reading']}")
    print('\nkatlar boyunca (tohum basina kat ortalamasi):')
    for arm, p in out['pooled_over_folds'].items():
        t, v = p['train']['sr'], p['val']['sr']
        print(f"  {arm:7s} egitim {t['mean']:+.3f}+-{t['se_seed'] or 0:.3f} | dogr. {v['mean']:+.3f}+-"
              f"{v['se_seed'] or 0:.3f} | {p['decision_label']} | devir {p['turnover_reading']}")
    sc = out['same_config_2021']
    if sc:
        t, v = sc['train']['sr'], sc['val']['sr']
        print(f"\n2021 ayni yapilandirma (M-none + null, n {sc['n_seeds']}): egitim {t['mean']:+.3f}+-{t['se_seed']:.3f} "
              f"({t['n_pos']}/{t['n']}) | dogr. {v['mean']:+.3f}+-{v['se_seed']:.3f} ({v['n_pos']}/{v['n']}) | "
              f"{sc['decision_label']} | duzey dogr. ilk {sc['val']['levels']['init']:+.3f} son {sc['val']['levels']['final']:+.3f}")
        for w in L0.ALLOWED_WINDOWS:
            gd = sc.get('group_difference', {}).get(w)
            if gd and gd['diff'] is not None:
                gs = {arm: round(sc['groups'][arm][w]['mean'], 3) for arm in sc['groups']}
                print(f"  {w}: gruplar {gs} | fark {gd['diff']:+.3f} (Welch SE {gd['se_welch']:.3f}, perm. p {gd['p_perm']:.3f})")
    ew = out['reference_ew']
    if 'status' not in ew:
        print('1/N (20 bps):', {f: {w: round(ew[f][w]['sr'], 3) for w in L0.ALLOWED_WINDOWS} for f in folds})
    print('yillar arasi std (dogr. son-ilk):', {arm: round(out['year_spread'][arm]['val']['sd_across_folds'], 3)
                                               for arm in arms})
    print('\nsayim', json.dumps(counts, ensure_ascii=False))
    print('yazildi:', dst)


if __name__ == '__main__':
    main()
