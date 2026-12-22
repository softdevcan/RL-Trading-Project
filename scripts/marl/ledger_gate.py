"""Dağıtım kapısı: yeni sürüm ileri defterleri (M8 ve M9) değiştirdi mi? (Faz 12 planı §2 ve §9.2.36; ANA venv; ağ yok.)

Her nesil için, dağıtımdan önce ve sonra, aynı güne kadar:
  - diskteki defterin satırları (yeni sürüm yazılmış günleri değiştirmemeli),
  - defterin geçici dizinde baştan kurulmuş hâli (yeni kod aynı sayıları üretmeli),
  - ikisinin farkı, kol kol,
  - arşiv ve altı çekirdek dosyanın özeti (M9 okuması bu dosyaların 252 seans boyunca aynı kalmasını ister, §9.2.13 N3).
Gerçek depoya, günlüğe ve kilide yazmaz. Getiri ya da Sharpe basmaz (M9 ön kaydı §4: ara bakış yok).

Sunucuda (betik imajda olmasa da çalışır):
  docker exec -i rltrading python - < scripts/marl/ledger_gate.py > once.json
  ... dağıtım ...
  docker exec -i rltrading python - --until <once.json'daki "until"> < scripts/marl/ledger_gate.py > sonra.json
Sonra yerelde:
  python scripts/marl/ledger_gate.py --compare once.json sonra.json      # çıkış 0 = aynı
`--until`: araya günlük iş girse de iki ölçüm aynı günlere bakar. Panelde ilk günü gelmiş ama defteri olmayan nesil
'defter_yok' yazılır ve çıkış 1 olur.

M8'in `rebuilt_*` özetleri `scripts/audit/b2a_parity_breakdown.py` ile aynı biçimdedir (eski ölçümlerle karşılaştırılır).
"""
import argparse
import hashlib
import json
import os
import platform
import sys
import tempfile

# stdin'den kosunca __file__ '<stdin>' olur (dosya degil): kok, calisma dizinidir (imajda /app)
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))) if os.path.isfile(__file__) else os.getcwd()


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def _arm(sid: str) -> str:
    """'policy/M-none/s201' -> 'policy/M-none'; kural ve tek parçalı adlar olduğu gibi."""
    p = sid.split('/')
    return '/'.join(p[:2])


def specs() -> dict:
    """Nesil -> ölçüm girdileri. Yollar çağrı anında modül sabitlerinden okunur."""
    from marl import forward_job as FJ, forward_m9 as FM9, frozen as FZ

    def verify_m8():
        with open(FJ.READING, encoding='utf-8') as fh:
            v = FZ.verify_archive(FJ.ARCHIVE, forward=json.load(fh)['forward_policies_2026'])
        return {'n_policies': v['n_policies'], 'manifest_sha256': FZ.file_sha256(os.path.join(FJ.ARCHIVE, 'manifest.json'))}

    return {'m8': {'store': FJ.LEDGER_DIR, 'start': FJ.FORWARD_START, 'sids': FJ.strategy_ids, 'verify': verify_m8, 'advance': {}},
            'm9': {'store': FM9.LEDGER_DIR, 'start': FM9.FORWARD_START, 'sids': FM9.strategy_ids, 'verify': lambda: FM9.verify(),
                   'advance': {'archive': FM9.ARCHIVE_M9, 'make': FM9.make_strategy, 'row_extra': FM9.row_extra,
                               'extra_cols': FM9.EXTRA_COLS, 'read_sessions': FM9.READ_SESSIONS}}}


def _table(rows):
    cols = [c for c in rows.columns if c != 'written_at']
    return rows[cols].sort_values(['sid', 'date']).reset_index(drop=True)


def diff_by_arm(disk, rebuilt) -> dict:
    """Diskteki ve baştan kurulan satırların kol başına farkı: satır sayısı, ilk gün, sütun başına en büyük mutlak fark."""
    import numpy as np
    num = [c for c in disk.columns if c not in ('sid', 'date') and np.issubdtype(disk[c].dtype, np.number)]
    x, y = disk[num].to_numpy(float), rebuilt[num].to_numpy(float)
    bad = ~((x == y) | (np.isnan(x) & np.isnan(y)))
    out = {}
    for i in np.where(bad.any(axis=1))[0]:
        e = out.setdefault(_arm(disk.at[i, 'sid']), {'rows': 0, 'first_date': disk.at[i, 'date'], 'max': {}})
        e['rows'] += 1
        e['first_date'] = min(e['first_date'], disk.at[i, 'date'])
        for j in np.where(bad[i])[0]:
            d = abs(x[i, j] - y[i, j])
            e['max'][num[j]] = max(e['max'].get(num[j], 0.0), float(d) if d == d else float('inf'))
    return out


def measure_one(spec: dict, arrays: dict, until: str) -> dict:
    from marl import forward_job as FJ
    out = {'archive': spec['verify']()}
    if FJ.start_row(arrays['dates'], spec['start']) is None:
        return {'status': 'baslamadi', 'start_date': spec['start'], **out}
    meta, states, rows = FJ.load_store(spec['store'])
    rows = rows[rows['date'] <= until]
    if not states or rows.empty:
        return {'status': 'defter_yok', 'start_date': spec['start'], **out}
    last = str(rows['date'].max())
    sids = spec['sids']()
    with tempfile.TemporaryDirectory() as tmp:
        FJ.advance(FJ.truncate(arrays, last), tmp, sids, start_date=spec['start'], verified_until=meta.get('verified_until'),
                   now='kapi', **spec['advance'])
        _, st2, rows2 = FJ.load_store(tmp)
    a, b = _table(rows), _table(rows2)
    same_keys = list(a.columns) == list(b.columns) and a[['sid', 'date']].equals(b[['sid', 'date']])
    raw = rows.sort_values(['sid', 'date']).reset_index(drop=True)
    return {'status': 'olculdu', 'last_date': last, 'n_rows': len(a), 'n_strategies': len(sids), 'n_sessions': int(a['date'].nunique()),
            'disk_rows_sha256': _sha(raw.to_csv(index=False, lineterminator='\n')),
            'rebuilt_rows_sha256': _sha(b.to_csv(index=False, lineterminator='\n')),
            'rebuilt_states_sha256': _sha(json.dumps({s: st2[s].to_json() for s in sids}, sort_keys=True, default=str)),
            'disk_equals_rebuilt': bool(same_keys and a.equals(b)),
            'row_diff_by_arm': diff_by_arm(a, b) if same_keys else 'satir anahtarlari farkli', **out}


def measure(until: str | None = None) -> dict:
    from marl import forward_job as FJ, forward_m9 as FM9, forward_panel as FP, panel as PN
    path = os.path.join(FP.FWD_ROOT, FP.PANEL_FWD)
    arrays = PN.load_npz(path if os.path.exists(path) else FP.PANEL_M8)
    # Panel defterden ileride olabilir (marj kapsamı); ölçüm M8 defterinin son gününe kadar yapılır
    m8_rows = FJ.load_store(FJ.LEDGER_DIR)[2]
    last = str(m8_rows['date'].max()) if len(m8_rows) else str(arrays['dates'][-1])
    if until and until > last:
        raise SystemExit(f'--until {until} defterin son gününden ({last}) sonra')
    until = until or last
    arrays = FJ.truncate(arrays, until)
    return {'until': until, 'generations': {g: measure_one(s, arrays, until) for g, s in specs().items()},
            'core_files_sha256': FM9.code_sha256(),
            'env': {'python': platform.python_version(), 'git_commit': os.environ.get('GIT_COMMIT') or None}}


def compare(before: dict, after: dict) -> list:
    """Farkların listesi (boş = kapı geçti). `env` bilerek dışarıda: commit zaten değişir."""
    if before['until'] != after['until']:
        return [f"ölçüm günleri farklı: {before['until']} / {after['until']} (ikinci ölçümü --until {before['until']} ile al)"]
    out = [f"çekirdek dosya değişti: {p} (M9 okuması UYARILI olur, plan §9.2.13 N3)"
           for p in sorted(before['core_files_sha256'].keys() | after['core_files_sha256'].keys())
           if before['core_files_sha256'].get(p) != after['core_files_sha256'].get(p)]
    b, a = before['generations'], after['generations']
    for g in sorted(b.keys() | a.keys()):
        x, y = b.get(g, {}), a.get(g, {})
        out += [f'{g}: {k} farklı' for k in sorted(x.keys() | y.keys()) if x.get(k) != y.get(k)]
        if 'defter_yok' in (x.get('status'), y.get('status')):
            out.append(f'{g}: ilk günü geldi ama defteri yok')
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('--until', default=None, help='bu güne kadar ölç (ilk ölçümün "until" değeri)')
    ap.add_argument('--compare', nargs=2, metavar=('ONCE', 'SONRA'), default=None)
    a = ap.parse_args()
    if a.compare:
        docs = []
        for p in a.compare:
            with open(p, encoding='utf-8') as fh:
                docs.append(json.load(fh))
        diffs = compare(*docs)
        for g, r in docs[1]['generations'].items():
            print(f"{g}: {r['status']}" + (f", {r['n_sessions']} seans, diskle baştan kurulan "
                                           f"{'aynı' if r['disk_equals_rebuilt'] else 'farklı'}" if r['status'] == 'olculdu' else ''))
        print('\n'.join(diffs) if diffs else f"KAPI GEÇTİ: iki sürümde aynı ({docs[0]['until']} gününe kadar)")
        return 1 if diffs else 0
    res = measure(a.until)
    print(json.dumps(res, indent=1, ensure_ascii=False, default=str))
    return 1 if any(r['status'] == 'defter_yok' for r in res['generations'].values()) else 0


if __name__ == '__main__':
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')
    sys.path.insert(0, ROOT)
    os.chdir(ROOT)
    sys.exit(main())
