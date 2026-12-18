"""Faz 12 B2a (plan §9.2.18): devirde yerelde yazilan son gunun (2026-11-24) M8 durumlari ile sunucunun ayni gun icin
yeniden kurdugu durumlar arasindaki fark. Salt okuma.

Iki adim:
    # 1) sunucuda: defteri 2026-11-24'e kadar gecici dizinde kurar, her stratejinin durumunu JSON olarak basar
    docker exec -i rltrading python - < scripts/audit/b2a_state_1124.py > vds_state_1124.json
    # 2) yerelde (ana venv): yerel aynadaki 2026-11-24 durumuyla alan alan karsilastirir, kol bazinda en buyuk fark
    python scripts/audit/b2a_state_1124.py --compare vds_state_1124.json [--out state_1124_compare.json]

Yerel ayna, devirden once yerelde yazilan defterdir (2 seans: 2026-11-23, 2026-11-24; Faz 11 §3.12).
"""
import argparse
import json
import os
import sys
import tempfile

sys.path.insert(0, os.getcwd())
from marl import forward_job as FJ, forward_panel as FP, panel as PN  # noqa: E402

LAST = '2026-11-24'


def build_states() -> dict:
    meta, _, _ = FJ.load_store(FJ.LEDGER_DIR)
    path = os.path.join(FP.FWD_ROOT, FP.PANEL_FWD)
    arrays = FJ.truncate(PN.load_npz(path if os.path.exists(path) else FP.PANEL_M8), LAST)
    sids = FJ.strategy_ids()
    with tempfile.TemporaryDirectory() as tmp:
        FJ.advance(arrays, tmp, sids, verified_until=meta.get('verified_until'), now='probe')
        _, st, rows = FJ.load_store(tmp)
    return {'last_date': str(rows['date'].max()), 'states': {s: st[s].to_json() for s in sids}}


def _parse(x):
    return json.loads(x) if isinstance(x, str) else x


def _walk(x, y, acc, path=''):
    if isinstance(x, dict):
        for k in x:
            _walk(x[k], y.get(k) if isinstance(y, dict) else None, acc, f'{path}.{k}')
    elif isinstance(x, list):
        for i, v in enumerate(x):
            _walk(v, y[i] if isinstance(y, list) and i < len(y) else None, acc, path + '[]')
    elif isinstance(x, (int, float)) and isinstance(y, (int, float)) and not isinstance(x, bool):
        d = abs(float(x) - float(y))
        if d > 0:
            acc[path] = max(acc.get(path, 0.0), d)
    elif x != y:
        acc[path] = f'{str(x)[:30]} != {str(y)[:30]}'


def compare(remote: dict) -> dict:
    _, local, rows = FJ.load_store(FJ.LEDGER_DIR)
    if str(rows['date'].max()) != LAST or remote.get('last_date') != LAST:
        sys.exit(f'son gunler {LAST} olmali: yerel {rows["date"].max()}, uzak {remote.get("last_date")}')
    by_arm = {}
    for sid, js in remote['states'].items():
        acc = {}
        _walk(_parse(local[sid].to_json()), _parse(js), acc)
        if acc:
            arm = sid.split('/')[1] if sid.startswith('policy/') else sid
            e = by_arm.setdefault(arm, {'n': 0, 'alan': {}})
            e['n'] += 1
            for k, v in acc.items():
                e['alan'][k] = max(e['alan'].get(k, 0.0), v) if isinstance(v, float) else v
    return by_arm


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--compare', default=None, help='sunucunun bastigi JSON; verilirse yerel aynayla karsilastirir')
    ap.add_argument('--out', default=None)
    a = ap.parse_args()
    if not a.compare:
        print(json.dumps(build_states(), default=str))
        return
    with open(a.compare, encoding='utf-8') as fh:
        res = compare(json.load(fh))
    for arm, e in sorted(res.items()):
        print(f"{arm:12} {e['n']:2}", {k: (f'{v:.1e}' if isinstance(v, float) else v) for k, v in sorted(e['alan'].items())})
    if a.out:
        with open(a.out, 'w', encoding='utf-8') as fh:
            json.dump(res, fh, indent=1, default=str)


if __name__ == '__main__':
    main()
