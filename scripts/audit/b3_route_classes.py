"""Faz 12 B3: API uclarini hangi sayfalarin kullandigina gore siniflar (kaldirma listesinin kaniti).

Girdi: `scripts/audit/inventory_ui_api.py` ciktisi (statik AST envanteri). Cikti: her uc icin sinif ve onu kullanan
sayfalar. Siniflar:
  yalniz_arsiv   : yalniz arsive gidecek sayfalarca kullaniliyor (K-F12-5 + B3 onerisi)
  karisik        : hem arsive gidecek hem kalan sayfalarca kullaniliyor
  kalan          : yalniz kalan sayfalarca kullaniliyor
  sayfasiz       : hicbir sayfa islevinden cagrilmiyor (tarayicinin, Docker'in ya da betiklerin dogrudan
                   kullandigi uclar da burada: yanlis pozitif olabilir; tek tek bakilir)
Arsiv kumesi `--archive` ile verilir (varsayilan: K-F12-5'in dort sayfasi + B3'un iki onerisi).

    python scripts/audit/b3_route_classes.py \
        --inventory docs/development/measurements/phase12-b3/inventory.json \
        --out docs/development/measurements/phase12-b3/route_classes.json
"""
from __future__ import annotations

import argparse
import collections
import json
from pathlib import Path

K_F12_5 = ['training.py', 'hyperopt.py', 'models.py', 'daily_trading.py']
B3_PROPOSED = ['academic.py', 'prediction.py']

# Sayfasiz uclarin B3 karari (tek tek bakildi; belge §6.2). Sira onemli: ilk eslesen kural kazanir.
KEEP_DIRECT = ('/health', '/api', '/login', '/logout', '/change-password')               # tarayici, form, Docker
KEEP_PAGELESS = ('/api/account/profile', '/api/admin/users/{user_id}/revoke-sessions',  # hesap ve rol degisimi
                 '/api/trading/data/status')  # islevi katalog icerden cagirir (trading.py:828); test_smoke.py:70 HTTP'den
DROP_PREFIX = ('/items', '/api/hyperopt', '/api/config', '/api/prediction', '/api/trading/')


def decide(row: dict) -> str:
    """kalir | kalkar | incele. Sayfali uclar sinifindan, sayfasizlar yol kuralindan."""
    if row['class'] in ('yalniz_arsiv', 'karisik'):
        return 'kalkar'
    if row['class'] == 'kalan':
        return 'kalir'
    p = row['path']
    if p in KEEP_DIRECT or p in KEEP_PAGELESS or p.startswith('/auth/'):
        return 'kalir'
    if any(p == d or p.startswith(d) for d in DROP_PREFIX):
        return 'kalkar'
    return 'incele'


def classify(inv: dict, archive: set[str]) -> dict:
    func_pages = {f['func']: {p.split('/')[-1] for p in (f.get('pages') or [])} for f in inv['api_client']}
    rows = []
    for r in inv['routes']:
        pages = set()
        for fn in r.get('dashboard_funcs') or []:
            pages |= func_pages.get(fn, set())
        if not pages:
            cls = 'sayfasiz'
        elif pages <= archive:
            cls = 'yalniz_arsiv'
        elif pages & archive:
            cls = 'karisik'
        else:
            cls = 'kalan'
        rows.append({'method': r['method'], 'path': r['path'], 'file': r['file'], 'deps': r.get('deps') or [],
                     'pages': sorted(pages), 'class': cls})
    for x in rows:
        x['decision'] = decide(x)
    rows.sort(key=lambda x: (x['class'], x['file'], x['path'], x['method']))
    counts = collections.Counter(x['class'] for x in rows)
    write = [x for x in rows if x['method'] in ('POST', 'PUT', 'PATCH', 'DELETE')]
    kept_writer = [f"{x['method']} {x['path']}" for x in rows
                   if x['decision'] != 'kalkar' and 'RequireWriter' in x['deps']]
    return {'inventory_commit': inv.get('commit'), 'archive_pages': sorted(archive),
            'counts': dict(sorted(counts.items())), 'n_routes': len(rows),
            'decisions': dict(sorted(collections.Counter(x['decision'] for x in rows).items())),
            'decisions_by_class': {c: dict(sorted(collections.Counter(
                x['decision'] for x in rows if x['class'] == c).items())) for c in sorted(counts)},
            'write_routes_by_dep': dict(sorted(collections.Counter(
                ','.join(x['deps']) or '(yok)' for x in write).items())),
            'require_writer_kept': kept_writer,
            'routes': rows}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument('--inventory', default='docs/development/measurements/phase12-b3/inventory.json')
    ap.add_argument('--out', default='docs/development/measurements/phase12-b3/route_classes.json')
    ap.add_argument('--archive', nargs='*', default=K_F12_5 + B3_PROPOSED)
    a = ap.parse_args()
    inv = json.loads(Path(a.inventory).read_text(encoding='utf-8'))
    out = classify(inv, set(a.archive))
    Path(a.out).write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
    print(json.dumps({k: out[k] for k in ('inventory_commit', 'archive_pages', 'counts', 'n_routes', 'decisions',
                                          'decisions_by_class', 'write_routes_by_dep', 'require_writer_kept')},
                     ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
