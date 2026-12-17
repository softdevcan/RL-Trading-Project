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
    out['turnover_reading'] = {w: L1.turnover_reading(out[w]['sr'], out[w]['sr_0bps']) for w in L0.ALLOWED_WINDOWS}
    out['folds'] = folds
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
            counts.setdefault(arm, {}).setdefault(c['decision_row'], []).append(f)
    full = [f for f in folds if all(arm in cells[f] for arm in arms)]
    out = {
        'question': 'politikalar ogrenmiyor mu, ogrenip genellemiyor mu (son - ilk, egitim vs dogrulama)',
        'rule': 'f1_lib.classify + turnover_reading (phase-12-f1-design.md §3 Tablo 1 ve 5; esik 0,3 Sharpe, >2 SE, '
                'tohumlarin >= %75\'i ayni isaret). F0 icin BETIMSEL: dogrulama yili onceki katin test yilidir (wf-v1).',
        'cells': cells,
        'decision_counts': counts,
        'pooled_over_folds': {arm: pooled(recs, arm, full) for arm in arms},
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
                  f"{c['decision_row']} | devir {c['turnover_reading']}")
    print('\nkatlar boyunca (tohum basina kat ortalamasi):')
    for arm, p in out['pooled_over_folds'].items():
        t, v = p['train']['sr'], p['val']['sr']
        print(f"  {arm:7s} egitim {t['mean']:+.3f}+-{t['se_seed'] or 0:.3f} | dogr. {v['mean']:+.3f}+-"
              f"{v['se_seed'] or 0:.3f} | {p['decision_row']} | devir {p['turnover_reading']}")
    print('\nsayim', json.dumps(counts, ensure_ascii=False))
    print('yazildi:', dst)


if __name__ == '__main__':
    main()
