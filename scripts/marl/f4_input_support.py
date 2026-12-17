"""Faz 12 F4: girdi destegi esiginin kalibrasyonu (ANA venv; M9 on kaydi §7, hakem-rl #4).

Yalniz tasarim pencerelerinin GOZLEM ozelliklerini okur: 2019 (ic kat, egitim ..2018) ve 2020 (2021 kati, egitim ..2019);
her biri kendi katinin egitim norm_stats'iyla. Getiri, politika, sonuc, test yili ve ileri defter okunmaz.
Hesap M8 ileri okumasinin `input_support` isleviyle aynidir (scripts/marl/analyze_forward_m8.py, ek §6.4): ozellik basina
|z| > 5 (kirpilan) ve |z| > 3 orani; karar satirlari = yurutme gunlerinden onceki satirlar.

  python scripts/marl/f4_input_support.py
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
os.chdir(ROOT)

import numpy as np  # noqa: E402

from marl import obs_spec as OS  # noqa: E402
from marl import panel as PN  # noqa: E402

PANEL = os.path.join('data', 'marl', 'panel_m8.npz')
OUT = os.path.join('docs', 'development', 'measurements', 'phase12-f4', 'input_support_design.json')
# tasarim pencereleri: (yil, egitim norm_stats'i, beklenen fit_rows)
WINDOWS = {'2019': (os.path.join('results', 'phase12_f3', 'train', 'inner', 'c20', 's201', 'norm_stats.json'), [59, 1401]),
           '2020': (os.path.join('results', 'marl_m8', '2021', 'M-none', 's201', 'norm_stats.json'), [59, 1650])}


def support(feat, ok, dates, ns: dict, year: str) -> dict:
    f0, f1 = ns['fit_rows']
    exec_rows = np.flatnonzero(np.array([str(x)[:4] == year for x in dates]))
    if exec_rows.size == 0 or f1 >= exec_rows[0]:
        raise ValueError(f'{year}: egitim satiri {f1} degerlendirme satirina ({exec_rows[:1]}) tasiyor')
    dec = exec_rows - 1
    z = OS.normalize(feat, ok, ns, clip=np.inf)
    per = {}
    for j, name in enumerate(OS.FEATURES_V1):
        zf, of = np.abs(z[dec, :, j]), ok[dec]
        zt, ot = np.abs(z[f0:f1 + 1, :, j]), ok[f0:f1 + 1]
        per[name] = {'gt5': float((zf[of] > 5).mean()), 'gt3': float((zf[of] > 3).mean()),
                     'train_gt5': float((zt[ot] > 5).mean()), 'train_gt3': float((zt[ot] > 3).mean())}
    v = {k: np.array([r[k] for r in per.values()]) for k in ('gt5', 'gt3', 'train_gt5', 'train_gt3')}
    return {'n_exec_days': int(exec_rows.size), 'fit_rows': [int(f0), int(f1)], 'per_feature': per,
            'mean_gt5': float(v['gt5'].mean()), 'max_gt5': float(v['gt5'].max()),
            'argmax_gt5': list(per)[int(v['gt5'].argmax())],
            'mean_gt3': float(v['gt3'].mean()), 'mean_train_gt5': float(v['train_gt5'].mean()),
            'mean_train_gt3': float(v['train_gt3'].mean())}


def main() -> None:
    t0 = time.time()
    a = PN.load_npz(PANEL)
    feat, ok = OS.compute_raw_features(a)
    dates = list(a['dates'])
    res = {}
    for year, (p, rows) in WINDOWS.items():
        with open(p, encoding='utf-8') as fh:
            ns = json.load(fh)
        if ns['fit_rows'] != rows:
            raise SystemExit(f'{p}: fit_rows {ns["fit_rows"]} != {rows}')
        res[year] = support(feat, ok, dates, ns, year)
        res[year]['norm_stats'] = p.replace(os.sep, '/')

    def git(*x):
        return subprocess.run(['git', *x], capture_output=True, text=True, cwd=ROOT).stdout.strip()
    with open(os.path.abspath(__file__), 'rb') as fh:
        sha = hashlib.sha256(fh.read()).hexdigest()
    out = {'protocol': 'F4: girdi destegi esigi kalibrasyonu (yalniz 2019/2020 gozlem ozellikleri)',
           'method': 'analyze_forward_m8.input_support ile ayni: |z| > 5 / > 3, karar satirlari = yurutme gunu - 1',
           'windows': res, 'script_sha256': sha, 'commit': git('rev-parse', 'HEAD'),
           'clean': git('status', '--porcelain') == '', 'test_read': False, 'seconds': round(time.time() - t0, 1)}
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, 'w', encoding='utf-8') as fh:
        json.dump(out, fh, indent=1, ensure_ascii=False)
    for y, r in res.items():
        print(f"{y}: {r['n_exec_days']} gun, |z|>5 ort {r['mean_gt5']:.4f} (egitim {r['mean_train_gt5']:.4f}), en buyuk "
              f"{r['max_gt5']:.4f} ({r['argmax_gt5']}); |z|>3 ort {r['mean_gt3']:.4f} (egitim {r['mean_train_gt3']:.4f})")
    print('yazildi', OUT, out['seconds'], 'sn')


if __name__ == '__main__':
    main()
