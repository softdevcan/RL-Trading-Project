"""
Faz 12 F3 — M9 aday elemesi (F2 belgesi phase-12-f2-candidates.md §3, v0.4). Ana venv; BenchMARL YOK.

Kontroller:
  1. Egitim duzenleyicisi (scripts/marl/run_f3_train.py): komut M8 (run_m8) ve boyut olcumu (run_noise_m8) komutlariyla
     birebir ayni, yalniz egitim sonu ve maliyet degisir; is sayilari; bekci baska kat/maliyet/grup reddeder; ic kat esligi
     karari (esit -> gecer, tek kontrol noktasi ya da son politika farki -> gecmez).

Calistirma:
    python tests/test_f3_lib.py
"""

import json
import os
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "scripts", "marl"))

import run_f3_train as T  # noqa: E402

passed, failed = 0, 0


def check(name, cond, detail=""):
    global passed, failed
    if cond:
        passed += 1
        print(f"[OK] {name}")
    else:
        failed += 1
        print(f"[FAIL] {name} {detail}")


# 1. Egitim duzenleyicisi
import run_m8  # noqa: E402
import run_noise_m8  # noqa: E402

ok_cmd = True
for s in T.UNIT_SEEDS:
    a = T.train_cmd('inner', 20, s, 'd', 'cuda', py='P')
    b = run_noise_m8.train_cmd(s, 'd', 'cuda', T.FRAMES)
    b[0] = 'P'
    c = T.train_cmd('2021', 60, s, 'd', 'cuda', py='P')
    c[c.index('--cost-bps') + 1] = '20'
    e = run_m8.train_cmd('2021', 'M-none', s, 'd', 'cuda')
    e[0] = 'P'
    ok_cmd &= (a == b) and (c == e)
check("1a komut = M8 / boyut olcumu komutu (yalniz egitim sonu ve maliyet farkli)", ok_cmd)

n = {g: len(T.jobs([g])) for g in ('parity', 'inner', 'f2021')}
check("1b is sayilari: esitlik 1, ic kat 36 (12 x 20/40/60), 2021 24 (12 x 40/60)", n == {'parity': 1, 'inner': 36, 'f2021': 24}, n)

refused = 0
for bad in (lambda: T.train_cmd('2022', 20, 201, 'd', 'cuda'), lambda: T.train_cmd('inner', 30, 201, 'd', 'cuda'),
            lambda: T.jobs(['test'])):
    try:
        bad()
    except T.TrainGuardError:
        refused += 1
te = {f: T.train_cmd(f, 20, 201, 'd', 'cuda')[5] for f in T.TRAIN_END}
check("1c bekci baska kat / maliyet / grubu reddeder; egitim sonu <= 2019-12-31", refused == 3
      and te == {'inner': '2018-12-31', '2021': '2019-12-31'}, (refused, te))

with tempfile.TemporaryDirectory() as tmp:
    ref = {'checkpoints': [{'params_sha': f'p{i}'} for i in range(10)], 'policy_sha256': 'F', 'panel_sha256': 'S', 'commit': 'c'}
    rp = os.path.join(tmp, 'ref.json')
    with open(rp, 'w', encoding='utf-8') as fh:
        json.dump(ref, fh)
    good = {'params_sha': [f'p{i}' for i in range(10)], 'policy_sha256': 'F', 'panel_sha256': 'S'}
    one_off = dict(good, params_sha=[f'p{i}' for i in range(9)] + ['x'])
    final_off = dict(good, policy_sha256='G')
    r = [T.parity_check(x, rp)['ok'] for x in (good, one_off, final_off)]
check("1d ic kat esligi: esit gecer; tek nokta ya da son politika farki gecmez", r == [True, False, False], r)

print(f"\n{passed} gecti, {failed} kaldi")
sys.exit(1 if failed else 0)
