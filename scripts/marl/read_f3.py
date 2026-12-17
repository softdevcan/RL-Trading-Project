"""Faz 12 F3 okumasi: M9 aday elemesi (F2 belgesi phase-12-f2-candidates.md §3, v0.4.1 §3.1). ANA venv, numpy.
KOSUDAN ONCE commit'lenir (F2 §3 sira 3); kurallar burada ve f3_lib'de, sonuc gorulmeden sabit.

Saglik (Fable kapisi, zorunlu 4): esitlik gecmis + temiz agac + ayni kod; egitim tam + temiz + tek commit; degerlendirme
butun isler + temiz + tek commit (O4 birlesim isleri ayri commit olabilir) + ureten kod (run_f3_eval.CODE: defter,
politika, F0/F1/F3 kutuphaneleri; SHA) bu okuyucunun kopyasiyla ayni; her seri dosyasinin SHA'si manifestodakiyle ayni. O4 birlesim serileri varsa: ilk okuma
arsivde (`--archive`, birlesim kosusundan ONCE), okuyucu ve f3_lib SHA'si ilk okumadakiyle ayni, birlesim isleri ilk okumanin
kararina esit, ana ve birlesim commit'leri arasinda marl/ ve scripts/marl/ degismemis. Biri bozuksa okuma YAPILMAZ (HealthError).

Girdi: `run_f3_eval.py` serileri (results/phase12_f3/eval/), esitlik kaydi (eval/parity.json), egitim ve degerlendirme
manifestolari. Cikti: results/phase12_f3/f3_summary.json (tam), f3_reading.json (kapi + okuma tablosu). `--archive`
ikisini docs/development/measurements/phase12-f3/ altina kopyalar; `--register` trials.jsonl'a ilk tur satirlarini
BIR KEZ ekler. Seriler `results/phase12_f3/series/` altinda (yapilandirma x pencere; SHA kayitta).

Sira (F2 §3 madde 6): kapi -> okuma tablosu -> betimsel.
  1. Kapi: 2019 (ic kat dogrulamasi), 20 bps esli Sharpe farki, tek yonlu bootstrap p, Holm (6 aday) <= 0,10;
     VE 2020 (2021 kati dogrulamasi) nokta tahmini > 0.
  2. Okuma tablosu O1-O4 (f3_lib.reading); O4 birlesimi ayri deneme, m = 1 (`--combo` serileri varsa).
  3. Betimsel: mekanizma etiketi, pozitif birim payi, devir / nakit / etkin hisse, kendi sabit portfoyune fark, AD6 40 bps,
     AD5-egitimsiz, AD3/AD4 getiri ortalamasi serisi, blok 5 ve 20 p'leri, tek duzeyli p'ler (yalniz gun, yalniz birim;
     kapiya GIRMEZ), bos kol replikasyonu, AD1 <-> M8 secimi (capraz yari), risksiz faiz duzeyi.
  Deneme kaydi: aday, taban, sabit portfoy, AD5U, izgara (i10..i100) ve egitimsiz politika satirlari, iki pencere; onceki
  kaynaklarla ortusme (prior.json) ve bu turdaki tekrar isaretlenir (f3_lib.mark_overlap).

  python scripts/marl/read_f3.py [--archive] [--register]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)

import numpy as np  # noqa: E402

import f1_lib  # noqa: E402
import f3_lib as L  # noqa: E402
import run_f3_eval as E  # noqa: E402

OUT = os.path.join('results', 'phase12_f3')
SERIES = os.path.join(OUT, 'series')
ARCHIVE = os.path.join('docs', 'development', 'measurements', 'phase12-f3')
TRAIN_MANIFEST = os.path.join(OUT, 'train', 'train_manifest.json')
EVAL_MANIFEST = os.path.join(OUT, 'eval', 'eval_manifest.json')
PARITY = os.path.join(OUT, 'eval', 'parity.json')
PRIOR = os.path.join('docs', 'development', 'measurements', 'phase12-f3', 'prior.json')
BASE = 'AD1'
PROTOCOL = 'phase-12-f2-candidates.md v0.4.1 §3, §3.1'
_FILES: dict | None = None   # manifesto: dosya -> kayit (load SHA denetimi; yalniz health doldurur)


class Missing(RuntimeError):
    pass


class HealthError(RuntimeError):
    pass


def _code_diff(a: str, b: str) -> list:
    """Iki commit arasinda defter/politika/okuma kodunda (marl/, scripts/marl/) degisen dosyalar (Fable kapanis kosulu)."""
    r = subprocess.run(['git', 'diff', '--name-only', a, b, '--', 'marl', 'scripts/marl'], capture_output=True, text=True)
    if r.returncode != 0:
        raise HealthError(f"git diff {a[:7]}..{b[:7]} calismadi: {r.stderr.strip()[:200]}")
    return [x for x in r.stdout.splitlines() if x.strip()]


def _shas() -> dict:
    here = os.path.dirname(os.path.abspath(__file__))
    return {'script_sha256': _sha(os.path.join(here, 'read_f3.py')), 'lib_sha256': _sha(os.path.join(here, 'f3_lib.py'))}


def _sha(path: str) -> str:
    with open(path, 'rb') as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def _f(x):
    return None if x is None else float(x)


def load(fold: str, arm: str, name: str, cfg: L.Config | None = None) -> list[dict]:
    """Birimlerin serileri (L.units sirasi). Satir bekcisi: her pencere katin satirlariyla ayni olmali."""
    cfg = cfg or E.config_of(name)
    rows = L.fold_rows(_dates(), fold)
    out = []
    for u in L.units(cfg, arm=arm):
        p = E.out_path({'fold': fold, 'arm': arm, 'name': name, 'unit': list(u)})
        if not os.path.exists(p):
            raise Missing(p)
        if _FILES is None:
            raise HealthError("saglik denetimi (health) calismadan seri okunmaz")
        e = _FILES.get(p.replace('\\', '/'))
        if e is None or e.get('sha256') != _sha(p):
            raise HealthError(f"{p}: manifestoda yok ya da SHA farkli (commit oncesi ya da elle degismis seri)")
        with np.load(p) as z:
            d = {k: z[k] for k in z.files}
        for w in L.WINDOWS:
            if f'{w}_rows' in d and tuple(int(x) for x in d[f'{w}_rows']) != tuple(rows[w]):
                raise L.WindowGuardError(f"{p}: {w} satirlari {d[f'{w}_rows']} != kat {rows[w]}")
        d['unit'] = L.unit_id(u)
        d['members'] = list(u)
        out.append(d)
    return out


_DATES = None


def _dates():
    global _DATES
    if _DATES is None:
        from marl import panel as PN
        _DATES = PN.load_npz(E.PANEL)['dates']
    return _DATES


def sr(d: dict, prefix: str, bps: float = 20.0):
    return L.sharpe_exact(d[f'{prefix}_R'], d[f'{prefix}_X'], d[f'{prefix}_turnover'], bps)


def xe(units: list, prefix: str = 'val', bps: float = 20.0) -> np.ndarray:
    return np.stack([L.excess(d[f'{prefix}_R'], d[f'{prefix}_X'], d[f'{prefix}_turnover'], bps) for d in units])


def point_diff(cand: list, base: list, bps: float, seeds: tuple, prefix_c: str = 'val', prefix_b: str = 'val') -> dict:
    """Birim basina esli fark (grup biriminde taban = uyelerin taban Sharpe ortalamasi)."""
    bsr = {d['members'][0]: sr(d, prefix_b, bps) for d in base}
    diffs = []
    for d in cand:
        c = sr(d, prefix_c, bps)
        b = np.mean([bsr[m] for m in d['members']])
        diffs.append(None if c is None or b is None else float(c - b))
    v = [x for x in diffs if x is not None]
    return {'mean': float(np.mean(v)) if v else None, 'n_pos': int(sum(x > 0 for x in v)), 'n': len(v),
            'per_unit': diffs}


def boot_p(cand: list, base: list, idx: np.ndarray, draws: np.ndarray, seeds: tuple, bps: float,
           prefix: str = 'val', single_level: bool = False) -> dict:
    """Iki duzeyli bootstrap p: ayni gun indisleri butun birimlere; birimler `draws` ile (grup biriminde sabit).
    single_level: BETIMSEL tek duzeyli p'ler de (yalniz gun: birimler sabit; yalniz birim: gunler sabit). Kapiya girmez
    (F2 §3.1; Fable onerisi 6)."""
    Xb, Xc = xe(base, prefix, bps), xe(cand, prefix, bps)
    Sb = L.boot_sharpe(Xb, idx)
    Sc = L.boot_sharpe(Xc, idx)
    group = len(cand[0]['members']) > 1
    if group:
        pos = {s: i for i, s in enumerate(seeds)}
        Sbase = np.stack([Sb[[pos[m] for m in d['members']]].mean(axis=0) for d in cand])
        T = L.paired_boot(Sc, Sbase, None)
    else:
        T = L.paired_boot(Sc, Sb, draws)
    r = L.p_one_sided(T)
    r['ci90'] = [float(np.nanpercentile(T, 5)), float(np.nanpercentile(T, 95))]
    if single_level:
        if group:
            r['single_level'] = {'day_only': r['p'], 'unit_only': None,
                                 'note': 'grup biriminde kapinin yontemi zaten yalniz gun; birim cekilisi yok (3 sabit grup)'}
        else:
            ident = np.arange(Xc.shape[1])[None, :]
            full = (L.boot_sharpe(Xc, ident) - L.boot_sharpe(Xb, ident))[:, 0]
            r['single_level'] = {'day_only': L.p_one_sided(L.paired_boot(Sc, Sb, None))['p'],
                                 'unit_only': L.p_one_sided(full[draws].mean(axis=1))['p']}
    return r


def desc_metrics(units: list, prefix: str = 'val') -> dict:
    return {'turnover': float(np.mean([d[f'{prefix}_turnover'][1:].mean() for d in units])),
            'cash': float(np.mean([d[f'{prefix}_cash_weight'].mean() for d in units])),
            'eff_n': float(np.mean([float(d[f'{prefix}_eff_n']) for d in units])),
            'dist_1n': float(np.mean([float(d[f'{prefix}_dist_1n']) for d in units])),
            'sell_blocked_per_day': float(np.mean([d[f'{prefix}_n_sell_blocked'].mean() for d in units]))}


AD3_POINTS = ('i60', 'i70', 'i80', 'i90', 'i100')     # = f3_lib.ckpt_files('avg5')


def return_average_sr(members: list, rf_source: dict) -> float | None:
    """AD3/AD4 betimsel eki (F2 §3): uyelerin MALIYETSIZ gunluk getirilerinin ortalamasindan kurulan serinin Sharpe'i
    (her uye kendi agirlik yoluyla). rf panelin kendisi (rf_source: R - X)."""
    from marl.selection import excess_sharpe
    r0 = np.mean([(1 + m['val_R']) / (1 - L.C1 * m['val_turnover']) - 1 for m in members], axis=0)
    return excess_sharpe(r0, rf=rf_source['val_R'] - rf_source['val_X'])


def static_mean(units: list) -> float | None:
    v = [L.sharpe_exact(d['static_val_R'], d['static_val_X'], d['static_val_turnover']) for d in units]
    v = [x for x in v if x is not None]
    return float(np.mean(v)) if v else None


def mean_sr(units: list, prefix: str = 'val', bps: float = 20.0) -> float | None:
    v = [sr(d, prefix, bps) for d in units]
    v = [x for x in v if x is not None]
    return float(np.mean(v)) if v else None


def write_series(fold: str, name: str, units: list, prefix: str = 'val', static: bool = False) -> tuple[str, str]:
    os.makedirs(SERIES, exist_ok=True)
    p = os.path.join(SERIES, f'{fold}__{name}.npz')
    k = 'static_val' if static else prefix
    np.savez(p, units=np.asarray([d['unit'] for d in units]), R=np.stack([d[f'{k}_R'] for d in units]),
             X=np.stack([d[f'{k}_X'] for d in units]), turnover=np.stack([d[f'{k}_turnover'] for d in units]))
    return p.replace('\\', '/'), _sha(p)


def selection_compare(grid: dict, base: list) -> dict:
    """AD1 <-> M8 secim kurali (10 nokta, argmax): capraz yari (f1_lib.split_half) + tam pencere secilen Sharpe. Betimsel."""
    per, sel_sr, sel_sr0 = [], [], []
    for i in range(len(base)):
        R = np.stack([grid[g][i]['val_R'] for g in L.GRID])
        X = np.stack([grid[g][i]['val_X'] for g in L.GRID])
        per.append({'unit': base[i]['unit'], 'split_half': f1_lib.split_half(R, R - X)})
        s20 = np.array([np.nan if (v := sr(grid[g][i], 'val')) is None else v for g in L.GRID])
        k = int(np.nanargmax(s20))                         # esitlikte en erken (M8 secim yonu)
        sel_sr.append(float(s20[k]))
        sel_sr0.append(sr(grid[L.GRID[k]][i], 'val', 0.0))
    return {'reading': f1_lib.selection_reading(per), 'per_unit': per, 'selected_sr_20bps': sel_sr,
            'selected_sr_0bps': sel_sr0, 'note': 'secilen noktanin Sharpe\'i ayni pencerede secildigi icin yukari yanlidir'}


def health(strict: bool = True) -> dict:
    """Saglik kaydi (Fable F3 kapisi, zorunlu 4). strict: bir sorun varsa HealthError; okuma yapilmaz."""
    global _FILES
    cur = E.code_shas()
    with open(PARITY, encoding='utf-8') as fh:
        par = json.load(fh)
    h = {'code_sha256': cur,
         'parity': {'ok': bool(par.get('ok')), 'summary': par.get('summary'), 'clean': bool(par.get('clean')),
                    'commit': par.get('commit'), 'code_match': par.get('code_sha256') == cur}}
    with open(TRAIN_MANIFEST, encoding='utf-8') as fh:
        tm = json.load(fh)
    runs = [r for r in tm['runs'] if r['fold'] != 'parity']
    done = [r for r in runs if r['status'] == 'tamam']
    h['train'] = {'n': len(runs), 'n_done': len(done), 'clean': all(r.get('clean') for r in done),
                  'commits': sorted({str(r.get('commit')) for r in done}),
                  'parity_ok': bool(tm.get('parity', {}).get('ok'))}
    with open(EVAL_MANIFEST, encoding='utf-8') as fh:
        em = json.load(fh)
    files = {e['file']: e for e in em['files']}
    expected = {E.out_path(j).replace('\\', '/') for j in E.job_list(list(E.GROUPS))}
    main_ = [files[f] for f in sorted(expected & set(files))]
    extra = [files[f] for f in sorted(set(files) - expected)]          # O4 birlesim isleri
    h['eval'] = {'n_expected': len(expected), 'n_files': len(files), 'n_missing': len(expected - set(files)),
                 'clean': all(e.get('clean') for e in main_ + extra),
                 'commits': sorted({str(e.get('commit')) for e in main_}),
                 'extra_commits': sorted({str(e.get('commit')) for e in extra}),
                 'code_match': all(e.get('code_sha256') == cur for e in main_ + extra),
                 'limits': em.get('limits'), 'fold_rows': em.get('fold_rows')}
    pr = []
    if not h['parity']['ok']:
        pr.append('esitlik gecmedi')
    if not h['parity']['clean'] or not h['parity']['code_match']:
        pr.append('esitlik kaydi kirli agactan ya da baska kod surumuyle')
    t = h['train']
    if t['n'] == 0 or t['n_done'] != t['n']:
        pr.append(f"egitim eksik ({t['n_done']}/{t['n']})")
    if not t['clean'] or len(t['commits']) != 1:
        pr.append(f"egitim kirli agactan ya da karisik commit ({t['commits']})")
    if not t['parity_ok']:
        pr.append('egitim ic kat esligi gecmedi')
    v = h['eval']
    if v['n_missing']:
        pr.append(f"degerlendirme eksik ({v['n_missing']} dosya)")
    if not v['clean'] or len(v['commits']) != 1:
        pr.append(f"degerlendirme kirli agactan ya da karisik commit ({v['commits']})")
    if not v['code_match']:
        pr.append('degerlendirme kodu (run_f3_eval.CODE: defter, politika, F0/F1/F3 kutuphaneleri) bu okuyucunun kopyasindan farkli')
    if extra:
        # O4 birlesim isleri (ilk okumadan sonra): ilk okuma arsivde, ayni okuyucu ve kutuphane, ayni birlesim karari;
        # ana commit ile birlesim commit'i arasinda marl/ ve scripts/marl/ degismemis (Fable kapanis kosullari)
        first = os.path.join(ARCHIVE, 'f3_reading.json')
        if not os.path.exists(first):
            pr.append('birlesim serileri var ama ilk okuma arsivlenmemis (f3_reading.json)')
        else:
            with open(first, encoding='utf-8') as fh:
                fr = json.load(fh)
            cfg = (fr.get('reading') or {}).get('combination_config')
            if any(fr.get(k) != val for k, val in _shas().items()):
                pr.append('okuyucu ya da f3_lib ilk okumadan bu yana degismis')
            if not cfg or any(e.get('job', {}).get('cfg') != cfg for e in extra):
                pr.append('birlesim isleri ilk okumanin birlesim kararindan farkli')
            h['eval']['first_reading'] = {'combination_config': cfg, 'eval_commit': fr.get('eval_commit')}
        if len(v['commits']) == 1:
            for c in v['extra_commits']:
                if c != v['commits'][0]:
                    ch = _code_diff(v['commits'][0], c)
                    if ch:
                        pr.append(f"ana ve birlesim commit'leri arasinda kod degismis: {ch[:5]}")
    h['problems'] = pr
    h['ok'] = not pr
    if strict and pr:
        raise HealthError('; '.join(pr))
    _FILES = files
    return h


def read(n_boot: int = L.N_BOOT, blocks: tuple = (L.BLOCK, *L.BLOCKS_DESC)) -> dict:
    t0 = time.time()
    h = health()
    fam = {}                    # aday -> kat -> sonuclar
    data = {f: {} for f in L.FOLDS}
    for f in L.FOLDS:
        for n in ('AD1', *L.FAMILY, 'U', 'AD5U', *L.GRID):
            data[f][n] = load(f, 'M-none', n)
    rf_level = {L.FOLDS[f]['year']: float(np.mean(data[f][BASE][0]['val_R'] - data[f][BASE][0]['val_X']) * 252)
                for f in L.FOLDS}
    seeds = L.UNIT_SEEDS
    boots = {f: {} for f in L.FOLDS}
    for f in L.FOLDS:
        n = data[f][BASE][0]['val_R'].size
        draws = L.unit_draws(len(seeds), n_boot)
        for b in blocks:
            idx = L.day_indices(n, n_boot, b)
            bb = {}
            for c in L.FAMILY:
                bps_set = ((20.0, 0.0) + ((40.0,) if c in ('AD6a', 'AD6b') else ())) if b == L.BLOCK else (20.0,)
                bb[c] = {str(int(bps)): boot_p(data[f][c], data[f][BASE], idx, draws, seeds, bps,
                                               single_level=(b == L.BLOCK and bps == 20.0)) for bps in bps_set}
            if b == L.BLOCK:                       # betimsel: egitimsiz politikaya AD5 (taban egitimsiz politika)
                bb['AD5U'] = {str(int(bps)): boot_p(data[f]['AD5U'], data[f]['U'], idx, draws, seeds, bps)
                              for bps in (20.0, 0.0)}
            boots[f][str(b)] = bb
        for c in L.FAMILY:
            fam.setdefault(c, {})[f] = {
                'est_20bps': point_diff(data[f][c], data[f][BASE], 20.0, seeds),
                'est_0bps': point_diff(data[f][c], data[f][BASE], 0.0, seeds),
                'est_40bps': point_diff(data[f][c], data[f][BASE], 40.0, seeds) if c in ('AD6a', 'AD6b') else None,
                'sr_20bps': mean_sr(data[f][c]), 'sr_0bps': mean_sr(data[f][c], bps=0.0),
                'static_sr_20bps': static_mean(data[f]['AD1'] if c == 'AD5' else data[f][c]),
                'metrics': desc_metrics(data[f][c]),
                'p': {b: boots[f][b][c] for b in boots[f]}}
    # 1. kapi
    p_gate = [fam[c][L.GATE_FOLD]['p'][str(L.BLOCK)]['20']['p'] for c in L.FAMILY]
    if any(p is None for p in p_gate):
        raise RuntimeError(f"tanimsiz p: {dict(zip(L.FAMILY, p_gate))}")
    p_holm = dict(zip(L.FAMILY, L.holm(p_gate)))
    res = {}
    for c in L.FAMILY:
        est_check = fam[c][L.CHECK_FOLD]['est_20bps']['mean']
        p0 = fam[c][L.GATE_FOLD]['p'][str(L.BLOCK)]['0']['p']
        res[c] = {'gate': L.gate(p_holm[c], est_check), 'p_unadj': fam[c][L.GATE_FOLD]['p'][str(L.BLOCK)]['20']['p'],
                  'p_holm': p_holm[c], 'est_gate_20bps': fam[c][L.GATE_FOLD]['est_20bps']['mean'],
                  'est_check_20bps': est_check, 'layer': L.LAYER[c],
                  'mechanism': L.mechanism(c, p0), 'p0_unadj_gate': p0,
                  'sr': {f: fam[c][f]['sr_20bps'] for f in L.FOLDS},
                  'static': {f: fam[c][f]['static_sr_20bps'] for f in L.FOLDS}}
    # 2. okuma tablosu
    rd = L.reading(res)
    combo = None
    if rd['state'] == 'O4' and rd.get('combination'):
        cfg = L.Config(**rd['combination_config'])
        try:
            cd = {f: load(f, 'M-none', 'COMBO', cfg=cfg) for f in L.FOLDS}
            n = data[L.GATE_FOLD][BASE][0]['val_R'].size
            idx_c, draws_c = L.day_indices(n, n_boot, L.BLOCK), L.unit_draws(len(seeds), n_boot)
            pc = {str(int(bps)): boot_p(cd[L.GATE_FOLD], data[L.GATE_FOLD][BASE], idx_c, draws_c, seeds, bps)
                  for bps in (20.0, 0.0)}
            est = {f: point_diff(cd[f], data[f][BASE], 20.0, seeds) for f in L.FOLDS}
            sr_c = {f: mean_sr(cd[f]) for f in L.FOLDS}
            st_c = {f: static_mean(cd[f]) for f in L.FOLDS}
            # ayni kapi tek deneme (m = 1); adaylar gibi adlandirilir: mekanizma (maliyetsiz p) + O2/O3 (Fable zorunlu 3)
            combo = {'config': cfg.to_dict(), 'components': list(rd['combination']), 'p_m1': pc['20'],
                     'p0_unadj_gate': pc['0']['p'], 'est_20bps': est, 'sr': sr_c, 'static': st_c,
                     'metrics': {f: desc_metrics(cd[f]) for f in L.FOLDS},
                     **L.combination_verdict(pc['20']['p'], est[L.CHECK_FOLD]['mean'], rd['fallback'],
                                             names=rd['combination'], p0_gate=pc['0']['p'], sr=sr_c, static=st_c)}
            rd['m9'] = combo['m9']
        except Missing as e:
            combo = {'config': cfg.to_dict(), 'components': list(rd['combination']),
                     'status': f'degerlendirilmedi (run_f3_eval.py --combo): {e}'}
    # 3. betimsel
    desc = {'rf_annual': rf_level,
            'ad1': {f: {'sr_20bps': mean_sr(data[f][BASE]), 'sr_0bps': mean_sr(data[f][BASE], bps=0.0),
                        'static_sr_20bps': static_mean(data[f][BASE]), 'metrics': desc_metrics(data[f][BASE]),
                        'train_sr_20bps': mean_sr(data[f][BASE], 'train')} for f in L.FOLDS},
            'ad5_untrained': {f: {'est_20bps': point_diff(data[f]['AD5U'], data[f]['U'], 20.0, seeds),
                                  'est_0bps': point_diff(data[f]['AD5U'], data[f]['U'], 0.0, seeds),
                                  'p': boots[f][str(L.BLOCK)]['AD5U'],
                                  'untrained_sr_20bps': mean_sr(data[f]['U'])} for f in L.FOLDS},
            'return_average': {}, 'selection_vs_ad1': {}, 'identity': {},
            'single_level_p': {c: {f: fam[c][f]['p'][str(L.BLOCK)]['20'].get('single_level') for f in L.FOLDS}
                               for c in L.FAMILY},
            'single_level_note': 'kapiya girmez (F2 §3.1); iki tek duzeyli yontem sentetik bos durumda nominali asabilir'}
    for f in L.FOLDS:
        g = data[f]
        pos = {s: i for i, s in enumerate(seeds)}
        avg3 = [return_average_sr([g[k][i] for k in AD3_POINTS], g[BASE][i]) for i in range(len(seeds))]
        avg4 = [return_average_sr([g[BASE][pos[s]] for s in d['members']], g[BASE][pos[d['members'][0]]])
                for d in g['AD4']]
        desc['return_average'][f] = {
            'AD3': {'return_avg_sr_0bps': float(np.mean(avg3)), 'own_sr_0bps': fam['AD3'][f]['sr_0bps'],
                    'ad1_sr_0bps': mean_sr(g[BASE], bps=0.0)},
            'AD4': {'return_avg_sr_0bps': float(np.mean(avg4)), 'own_sr_0bps': fam['AD4'][f]['sr_0bps'],
                    'ad1_sr_0bps': mean_sr(g[BASE], bps=0.0)}}
        desc['selection_vs_ad1'][f] = selection_compare({k: g[k] for k in L.GRID}, g[BASE])
        desc['identity'][f] = {'i100_eq_AD1': all(np.array_equal(a['val_R'], b['val_R']) for a, b in zip(g['i100'], g['AD1'])),
                               'i50_eq_AD2': all(np.array_equal(a['val_R'], b['val_R']) for a, b in zip(g['i50'], g['AD2']))}
    # bos kol replikasyonu (2021, betimsel)
    nf = L.CHECK_FOLD
    nul = {n: load(nf, 'null', n) for n in ('AD1', 'AD2', 'AD3', 'AD4', 'AD5')}
    n = nul['AD1'][0]['val_R'].size
    idx, draws = L.day_indices(n, n_boot, L.BLOCK), L.unit_draws(len(L.NULL_SEEDS), n_boot)
    desc['null_replication'] = {c: {'est_20bps': point_diff(nul[c], nul['AD1'], 20.0, L.NULL_SEEDS),
                                    'est_0bps': point_diff(nul[c], nul['AD1'], 0.0, L.NULL_SEEDS),
                                    'p_unadj_20bps': boot_p(nul[c], nul['AD1'], idx, draws, L.NULL_SEEDS, 20.0)}
                                for c in ('AD2', 'AD3', 'AD4', 'AD5')}
    desc['null_replication']['ad1_sr_20bps'] = mean_sr(nul['AD1'])
    # test penceresi bekcisi (turetilmis; Fable zorunlu 4): okunan her serinin son satiri katin okuma sinirinda
    max_row = {f: max(int(d[f'{w}_rows'][1]) for n_ in data[f] for d in data[f][n_] for w in L.WINDOWS if f'{w}_rows' in d)
               for f in L.FOLDS}
    max_row[nf] = max(max_row[nf], max(int(d['val_rows'][1]) for n_ in nul for d in nul[n_]))
    limit_row = {f: int(L.fold_rows(_dates(), f)['limit']) for f in L.FOLDS}
    over = {f: (max_row[f], limit_row[f]) for f in L.FOLDS if max_row[f] > limit_row[f]}
    if over:
        raise L.WindowGuardError(f"kat okuma sinirinin otesinde satir okundu: {over}")
    h['window_guard'] = {'max_row_read': max_row, 'limit_row': limit_row, 'test_read': bool(over)}
    # deneme kaydi satirlari (yapilandirma x pencere)
    rows = []
    for f in L.FOLDS:
        for c in L.FAMILY:
            fn, sha = write_series(f, c, data[f][c])
            rows.append(L.trial_row(c, L.CONFIGS[c].to_dict(), f, [d['unit'] for d in data[f][c]],
                                    [_f(sr(d, 'val')) for d in data[f][c]], [_f(sr(d, 'val', 0.0)) for d in data[f][c]],
                                    'aday', fn, sha, L.DESCRIPTIVE_SOURCE[c]))
        fn, sha = write_series(f, 'AD1', data[f][BASE])
        sel = desc['selection_vs_ad1'][f]
        rows.append(L.trial_row('AD1', L.DEFAULT.to_dict(), f, [d['unit'] for d in data[f][BASE]],
                                [_f(sr(d, 'val')) for d in data[f][BASE]], [_f(sr(d, 'val', 0.0)) for d in data[f][BASE]],
                                'taban', fn, sha, False,
                                extra={'m8_selection': {'selected_sr_20bps': sel['selected_sr_20bps'],
                                                        'selected_sr_0bps': sel['selected_sr_0bps'],
                                                        'cross_half_label': sel['reading']['label']}}))
        fn, sha = write_series(f, 'sabit-AD1', data[f][BASE], static=True)
        rows.append(L.trial_row('sabit-AD1', {'static_of': 'AD1'}, f, [d['unit'] for d in data[f][BASE]],
                                [_f(L.sharpe_exact(d['static_val_R'], d['static_val_X'], d['static_val_turnover']))
                                 for d in data[f][BASE]],
                                [_f(L.sharpe_exact(d['static_val_R'], d['static_val_X'], d['static_val_turnover'], 0.0))
                                 for d in data[f][BASE]], 'referans', fn, sha, True))
        fn, sha = write_series(f, 'AD5U', data[f]['AD5U'])
        rows.append(L.trial_row('AD5U', {'ckpt': 'init', 'eta': 0.25}, f, [d['unit'] for d in data[f]['AD5U']],
                                [_f(sr(d, 'val')) for d in data[f]['AD5U']],
                                [_f(sr(d, 'val', 0.0)) for d in data[f]['AD5U']], 'betimsel', fn, sha, True))
        # betimsel olarak okunan izgara ve egitimsiz politika da N'e girer (F2 §3; Fable onerisi 5)
        for k, cdef, kind in [*((g_, {'ckpt': g_}, 'izgara') for g_ in L.GRID), ('U', {'ckpt': 'init'}, 'betimsel')]:
            fn, sha = write_series(f, k, data[f][k])
            rows.append(L.trial_row(k, cdef, f, [d['unit'] for d in data[f][k]], [_f(sr(d, 'val')) for d in data[f][k]],
                                    [_f(sr(d, 'val', 0.0)) for d in data[f][k]], kind, fn, sha, True))
    if combo and combo.get('gate') is not None:
        for f in L.FOLDS:
            cd = load(f, 'M-none', 'COMBO', cfg=L.Config(**combo['config']))
            fn, sha = write_series(f, 'COMBO', cd)
            rows.append(L.trial_row('COMBO', combo['config'], f, [d['unit'] for d in cd], [_f(sr(d, 'val')) for d in cd],
                                    [_f(sr(d, 'val', 0.0)) for d in cd], 'birlesim', fn, sha, True))
    with open(PRIOR, encoding='utf-8') as fh:
        count = L.mark_overlap(rows, json.load(fh))
    summary = {'protocol': PROTOCOL, 'health': h, 'n_boot': n_boot, 'blocks': list(blocks),
               'seed': L.SEED, 'family': fam, 'gate': res, 'reading': rd, 'combination': combo, 'descriptive': desc,
               'trial_rows': len(rows), 'trial_count': count, 'seconds': round(time.time() - t0, 1),
               'eval_commit': h['eval']['commits'][0], **_shas()}
    return {'summary': summary, 'rows': rows}


def register(rows: list) -> str:
    os.makedirs(ARCHIVE, exist_ok=True)
    p = os.path.join(ARCHIVE, 'trials.jsonl')
    if os.path.exists(p):
        with open(p, encoding='utf-8') as fh:
            have = [json.loads(x) for x in fh if x.strip()]
        r1 = {(r['config'], r['fold']) for r in have if r.get('round') == 1}
        new = [r for r in rows if (r['config'], r['fold']) not in r1]
        if not new:
            return f'kayit zaten var ({len(have)} satir), eklenmedi'
        rows = new
    with open(p, 'a', encoding='utf-8') as fh:
        for r in rows:
            fh.write(json.dumps(r, ensure_ascii=False) + '\n')
    return f'{len(rows)} satir eklendi'


def write_outputs(s: dict, archive: bool = False) -> None:
    """f3_summary.json (tam) + f3_reading.json (kapi, okuma, birlesim, saglik, okuyucu SHA'lari). archive: ikisi de
    measurements altina; O4'te birlesim kosusundan ONCE gerekir (saglik bekcisi ikinci okumada bunu ister)."""
    os.makedirs(OUT, exist_ok=True)
    reading_doc = {k: s[k] for k in ('protocol', 'gate', 'reading', 'combination', 'health', 'eval_commit',
                                     'script_sha256', 'lib_sha256')}
    for name, obj in (('f3_summary.json', s), ('f3_reading.json', reading_doc)):
        with open(os.path.join(OUT, name), 'w', encoding='utf-8') as fh:
            json.dump(obj, fh, indent=1, ensure_ascii=False)
    if archive:
        os.makedirs(ARCHIVE, exist_ok=True)
        for name in ('f3_summary.json', 'f3_reading.json'):
            shutil.copyfile(os.path.join(OUT, name), os.path.join(ARCHIVE, name))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument('--archive', action='store_true')
    ap.add_argument('--register', action='store_true')
    a = ap.parse_args()
    r = read()
    s = r['summary']
    write_outputs(s, archive=a.archive)
    h = s['health']
    print('saglik: tamam' if h['ok'] else f"saglik: {h['problems']}", '| egitim', f"{h['train']['n_done']}/{h['train']['n']}",
          '| degerlendirme', f"{h['eval']['n_expected'] - h['eval']['n_missing']}/{h['eval']['n_expected']}",
          '| en son okunan satir', h['window_guard']['max_row_read'], 'sinir', h['window_guard']['limit_row'])
    for c, g in s['gate'].items():
        print(f"{c:5s} {g['layer']:8s} p {g['p_unadj']:.4f} Holm {g['p_holm']:.4f} | 2019 {g['est_gate_20bps']:+.3f}"
              f" 2020 {g['est_check_20bps']:+.3f} | kapi {'GECER' if g['gate'] else '-'} | {g['mechanism']}")
    print('okuma:', s['reading']['state'], '| M9:', s['reading']['m9'], '|', s['reading'].get('text', ''))
    if s['combination']:
        c = s['combination']
        print('birlesim:', c.get('components'), c.get('status') or
              f"p (m = 1) {c['p_m1']['p']:.4f} | kapi {'GECER' if c['gate'] else '-'} | {c.get('o_class')} | {c['mechanism']}")
    print('deneme kaydi:', s['trial_count'])
    if a.archive:
        print('arsiv:', ARCHIVE)
    if a.register:
        print('deneme kaydi:', register(r['rows']))


if __name__ == '__main__':
    main()
