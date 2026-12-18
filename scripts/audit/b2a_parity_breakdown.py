"""Faz 12 B2a (plan §9.2.18): M8 defter eşliğinin strateji kolu bazında dökümü ve yeniden kurulan defterin özeti.

Salt okuma: defteri geçici dizinde baştan kurar (handover_parity ile aynı yol), diskteki defterle kol kol karşılaştırır ve
yeniden kurulan satırların / durumların SHA-256 özetini basar. Dağıtımdan önce ve sonra aynı özet = yeni kod defteri
değiştirmedi. Sunucuda: docker exec -i rltrading python - < scripts/audit/b2a_parity_breakdown.py
"""
import hashlib, json, os, sys, tempfile
sys.path.insert(0, os.getcwd())
import numpy as np
from marl import forward_job as FJ, forward_panel as FP, panel as PN

meta, states, rows = FJ.load_store(FJ.LEDGER_DIR)
path = os.path.join(FP.FWD_ROOT, FP.PANEL_FWD)
arrays = FJ.truncate(PN.load_npz(path if os.path.exists(path) else FP.PANEL_M8), str(rows['date'].max()))
sids = FJ.strategy_ids()
with tempfile.TemporaryDirectory() as tmp:
    FJ.advance(arrays, tmp, sids, verified_until=meta.get('verified_until'), now='parity')
    _, st2, rows2 = FJ.load_store(tmp)
cols = [c for c in rows.columns if c != 'written_at']
a = rows[cols].sort_values(['sid', 'date']).reset_index(drop=True)
b = rows2[cols].sort_values(['sid', 'date']).reset_index(drop=True)
num = [c for c in cols if c not in ('sid', 'date') and np.issubdtype(a[c].dtype, np.number)]
diff = np.abs(a[num].to_numpy(float) - b[num].to_numpy(float))
bad = np.nan_to_num(diff) > 0
per = {}
for i in np.where(bad.any(axis=1))[0]:
    sid = a.at[i, 'sid']
    arm = sid.split('/')[1] if sid.startswith('policy/') else sid
    e = per.setdefault(arm, {'rows': 0, 'first_date': a.at[i, 'date'], 'max': {}})
    e['rows'] += 1
    e['first_date'] = min(e['first_date'], a.at[i, 'date'])
    for j in np.where(bad[i])[0]:
        e['max'][num[j]] = max(e['max'].get(num[j], 0.0), float(diff[i, j]))
st_diff = sorted({(s.split('/')[1] if s.startswith('policy/') else s)
                  for s in sids if states[s].to_json() != st2[s].to_json()})
rebuilt = hashlib.sha256(b.to_csv(index=False).encode()).hexdigest()
st_dig = hashlib.sha256(json.dumps({s: st2[s].to_json() for s in sids}, sort_keys=True, default=str).encode()).hexdigest()
print(json.dumps({'n_rows': len(a), 'n_sessions': FJ._sessions(states), 'last_date': str(rows['date'].max()),
                  'arms_with_row_diff': per, 'arms_with_state_diff': st_diff,
                  'rebuilt_rows_sha256': rebuilt, 'rebuilt_states_sha256': st_dig}, indent=1, default=str))
