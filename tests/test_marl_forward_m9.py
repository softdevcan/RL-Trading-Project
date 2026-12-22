"""
Faz 12 D2: M9 ileri defteri (`marl/forward_m9.py`), nesil yapilandirmasi (`marl/generations.py`) ve gunluk iste hata
yalitimi (`forward_job.run_daily` -> `run_later`); plan phase-12-plan.md §4 D2, on kayit phase-12-m9-prereg.md §4.
ANA venv, torch, ag yok. Gercek depolara (data/marl/forward/*) YAZMAZ: butun yollar gecici dizine cevrilir.

Kontroller:
  1. M8 dondurulmus degerler: generations.M8 ve forward_job sabitleri bugunku literal degerlerle ayni (ilk gun, pencere,
     arsiv, on kayitli liste, depo, satir sutunlari, kilit, tek yazar).
  2. M8 kod esligi: D2 oncesi forward_job (git REF_COMMIT) ile yenisi ayni girdide (gercek kaynak + 6 sentetik ileri gun)
     gun gun bayt bayt ayni state.json + rows.csv yazar; run_daily'nin M8 gunluk kaydi ayni (zaman damgasi haric).
  3. M9 sozlesmesi: 91 strateji okuma betigiyle ayni (sira dahil); gruplar, eta, ilk gun, pencere, maliyet ayni; meta
     anahtarlari STORE_META_KEYS; her strateji dogru arsiv ve kontrol noktasiyla kurulur; sabit portfoy hedefleri
     archives.json ile ayni; eff_n = f0_lib.weight_metrics.
  4. M9 defteri (91 strateji, sentetik ileri gunler): ilk gun panelde yokken depo kurulmaz; her gun = bosluk sonrasi =
     tek seferde (bit-es); dogrudan sim_ledger kosusuyla ayni; idempotent; gunluk kaydi n_sessions, new_dates ve
     code_sha256 (LF) tasir; satirlarda eff_n.
  5. Okumanin butunluk denetimleri (analyze_forward_m9.integrity) bu depoda gecer; eksik satir ve degistirilmis meta
     yakalanir (D2 <-> okuma sozlesmesi; Fable uygunluk notu 10).
  7. Ikinci simulasyon gorunumu (`forward_views.m9_*`, `/api/marl/forward/m9/*`, `dashboard/pages/simulation_m9.py`):
     sabit sira, M8-son-nokta (m8final) yok (on kayit §4), urun portfoyunun kesirli esi arastirma defteriyle bit-es,
     sayfa kurulur. (Numara 6'dan sonra degil 5'ten sonra kosar: ayni sentetik depoyu kullanir.)
  8. Dagitim kapisi (`scripts/marl/ledger_gate.py`) iki nesilde: ayni kod ayni ozet, araya gunluk is girse de `--until` ile
     ayni gunler olculur; diskte degisen eski gun, sayilari degistiren kod, degisen cekirdek dosya ve ilk gunu gelmis ama
     defteri olmayan nesil yakalanir; depoya yazmaz. (7'den sonra, ayni sentetik depoda.)
  6. Hata yalitimi: M9 cokerse ya da modulu yuklenemezse M8 ayni ilerler, M8 gunluk kaydi degismez, rapor M9 hatasini
     'generations' altinda tasir; ileri kok yonlendirilmisse (test, gecici kurulum) M9 atlanir ve gercek M9 deposu
     olusmaz; servis durumu M9 uyarisini ortak listeye ekler; M9 arsivi yoksa ilk gunden once 'baslamadi' + uyari,
     sonra 'hata'.

~35 sn. Dondurulmus kaynak / arsivler yoksa 2-5, 7 ve 8 ATLANIR.
    python tests/test_marl_forward_m9.py
"""

import copy
import dataclasses
import hashlib
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
from contextlib import ExitStack
from datetime import datetime
from unittest import mock

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, 'scripts', 'marl'))
os.chdir(ROOT)

from marl import forward_job as FJ  # noqa: E402
from marl import forward_m9 as FM9  # noqa: E402
from marl import forward_panel as FP  # noqa: E402
from marl import frozen as FZ  # noqa: E402
from marl import generations as G  # noqa: E402
from marl import panel as PN  # noqa: E402
from marl import sim_ledger as SL  # noqa: E402

REF_COMMIT = '68dee10'          # forward_job.py'nin D2 oncesi son hali (main'de, 2.31.3; dal birlesince de var)
AS_OF = datetime.fromisoformat('2026-12-11T19:01+03:00')
passed = failed = 0


def check(name, ok):
    global passed, failed
    print(f"[{'OK' if ok else 'HATA'}] {name}", flush=True)
    passed, failed = passed + bool(ok), failed + (not ok)


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def store_bytes(d):
    return {f: open(os.path.join(d, f), 'rb').read() for f in sorted(os.listdir(d))} if os.path.isdir(d) else None


tmp = tempfile.mkdtemp()
REAL_M9_BEFORE = os.path.exists(G.M9.root)

# 1 ---------------------------------------------------------------------------------------------------------------
lit = {'FORWARD_START': '2026-11-23', 'READ_SESSIONS': 126, 'ARCHIVE': os.path.join('data', 'marl', 'frozen', 'm8-2026'),
       'READING': os.path.join('docs', 'development', 'measurements', 'phase10-m8', 'm8_reading.json'),
       'LEDGER_DIR': os.path.join('data', 'marl', 'forward', 'm8', 'ledger'), 'STATE': 'state.json', 'ROWS': 'rows.csv',
       'LOCK': '.job.lock', 'LOCK_STALE_SEC': 7200, 'RULES': ('ew', 'bh', 'minvar', 'hrp'), 'WRITER': 'WRITER',
       'WRITER_ENV': 'MARL_FORWARD_WRITER_ID'}
ok1 = all(getattr(FJ, k) == v and type(getattr(FJ, k)) is type(v) for k, v in lit.items())
ok1 &= FJ.ROW_COLS == ('sid', 'date', 'row', 'R', 'X', 'rf', 'turnover', 'cost_frac', 'cash_weight', 'value',
                       'n_sell_blocked', 'written_at')
ok1 &= (G.M8.forward_start, G.M8.read_sessions, G.M8.archives, G.M8.policy_list) == \
    (FJ.FORWARD_START, FJ.READ_SESSIONS, (FJ.ARCHIVE,), FJ.READING)
ok1 &= G.M8.root == FP.FWD_ROOT == os.path.join('data', 'marl', 'forward', 'm8') and G.M8.ledger_dir == FJ.LEDGER_DIR
ok1 &= G.M8.log_path == os.path.join(FP.FWD_ROOT, FP.LOG) and G.LATER == (G.M9,)
ok1 &= FM9.LEDGER_DIR == os.path.join('data', 'marl', 'forward', 'm9', 'ledger') and FM9.FORWARD_START == '2027-01-04'
ok1 &= FM9.READ_SESSIONS == 252 and FM9.LOG == os.path.join('data', 'marl', 'forward', 'm9', 'log.jsonl')
check("1. M8 dondurulmus degerler: generations.M8 ve forward_job sabitleri bugunku degerler (ilk gun, pencere, arsiv, "
      "liste, depo, sutunlar, kilit, tek yazar); M9 ayri depo", ok1)

# kurulum: gercek kaynak + 6 sentetik ileri gun (test_marl_forward_job ile ayni) -----------------------------------
have = os.path.exists(os.path.join(FP.SOURCE, 'manifest.json')) and os.path.exists(FP.PANEL_M8) and \
    os.path.exists(os.path.join(FJ.ARCHIVE, 'manifest.json')) and FM9.available()
R = load(os.path.join('scripts', 'marl', 'analyze_forward_m9.py'), 'analyze_forward_m9_t')
if have:
    REF = PN.load_npz(FP.PANEL_M8)
    SRC = FP.load_source()[0]
    anc = FP.anchors(REF)
    DAYS = ['2026-11-10', '2026-11-11', '2026-11-12', '2026-11-13', '2026-11-16', '2026-11-17']
    rng = np.random.default_rng(11)
    fwd = []
    for d in DAYS:
        for s, (_, c) in anc.items():
            r = float(rng.normal(0, 0.012))
            o = c * (1 + float(rng.normal(0, 0.004)))
            cl = c * (1 + r)
            fwd.append({'date': d, 'symbol': s, 'open': o, 'high': max(o, cl) * 1.004, 'low': min(o, cl) * 0.996,
                        'close': cl, 'volume': 1e6 * (1 + rng.random())})
            anc[s] = (d, cl)
    rfc = os.path.join(tmp, 'rf.csv')
    base = pd.read_csv(os.path.join('data', 'macro', 'risk_free.csv'), index_col=0)
    ext = pd.DataFrame({c: [base[c].iloc[-1]] * 6 for c in base.columns},
                       index=['2026-11-09', '2026-11-10', '2026-11-11', '2026-11-12', '2026-11-13', '2026-11-16'])
    pd.concat([base, ext]).to_csv(rfc)
    FULL = FP.build_arrays(SRC, pd.DataFrame(fwd), rf_csv=rfc)
    START = '2026-11-11'                     # ilk yurutme gunu (testte); ilk karar satiri 2026-11-10
    VU = '2026-11-30'

# 2 ---------------------------------------------------------------------------------------------------------------
from marl import margin_coverage as MC  # noqa: E402


def fake_daily(mod, m9_run, **kw):
    """run_daily: arsiv/panel/defter sahte, gunluk gercek (gecici kok). Donus (rapor, M8 gunluk satirlari, kok icerigi).
    kw: yeni modulde `later` (yonlendirilmis kokte sonraki nesiller varsayilan olarak atlanir)."""
    with tempfile.TemporaryDirectory() as root, ExitStack() as cm:
        for obj, name, val in ((FP, 'FWD_ROOT', root),
                               (mod, '_update_panel', lambda a: {'new_dates': ['2026-12-11'], 'n_patched': 0, 'stopped': []}),
                               (FZ, 'verify_archive', lambda *a, **k: {'n_policies': 72}),
                               (PN, 'load_npz', lambda p: {'dates': np.array(['2026-12-10', '2026-12-11'])}),
                               (mod, 'strategy_ids', lambda *a, **k: []),
                               (mod, 'advance', lambda *a, **k: {'status': 'yazildi', 'last_date': '2026-12-11'}),
                               (FM9, 'run', m9_run)):
            cm.enter_context(mock.patch.object(obj, name, val))
        rep = mod.run_daily(AS_OF, **kw)
        with open(os.path.join(root, FP.LOG), encoding='utf-8') as fh:
            lines = [json.loads(x) for x in fh if x.strip()]
        return rep, lines, sorted(os.listdir(root))


def no_time(d):
    return {k: v for k, v in d.items() if k not in ('started', 'finished')}


def m9_ok(as_of):
    return {'status': 'baslamadi', 'ledger': {'status': 'baslamadi'}}


def m9_boom(as_of):
    raise RuntimeError('M9 coktu (test)')


src = subprocess.run(['git', 'show', f'{REF_COMMIT}:marl/forward_job.py'], capture_output=True)
OLD = None
if src.returncode == 0:
    p_old = os.path.join(tmp, 'forward_job_pre_d2.py')
    with open(p_old, 'wb') as fh:
        fh.write(src.stdout)
    OLD = load(p_old, 'forward_job_pre_d2')
    rep_o, lines_o, root_o = fake_daily(OLD, m9_ok)
    rep_n, lines_n, root_n = fake_daily(FJ, m9_ok, later=True)
    rep_b, lines_b, root_b = fake_daily(FJ, m9_boom, later=True)
    rep_d, lines_d, root_d = fake_daily(FJ, m9_boom)                     # kok yonlendirilmis: M9 atlanir
    ok2l = [no_time(x) for x in lines_o] == [no_time(x) for x in lines_n] == [no_time(x) for x in lines_b]
    ok2l &= len(lines_o) == 1 and root_o == root_n == root_b == root_d and 'generations' not in lines_n[0]
    ok2l &= [no_time(x) for x in lines_d] == [no_time(x) for x in lines_o]
if OLD is None:
    print(f"[ATLANDI] 2: git ya da {REF_COMMIT} yok")
elif not have:
    print("[ATLANDI] 2 (defter kismi): dondurulmus kaynak/arsiv yok")
    check("2. run_daily M8 gunluk kaydi D2 oncesiyle ayni (M9 normal ya da cokmus)", ok2l)
else:
    SIDS8 = ['policy/M-none/s201', 'policy/S-agr/s201', 'policy/null/s213', 'rule/ew', 'rule/bh', 'rule/minvar', 'rule/hrp']
    A8, B8 = os.path.join(tmp, 'old8'), os.path.join(tmp, 'new8')
    ok2 = ok2l
    for d in DAYS:
        ra = OLD.advance(FJ.truncate(FULL, d), A8, SIDS8, start_date=START, verified_until=VU, now='T')
        rb = FJ.advance(FJ.truncate(FULL, d), B8, SIDS8, start_date=START, verified_until=VU, now='T')
        ok2 &= ra == rb and store_bytes(A8) == store_bytes(B8)
    ok2 &= store_bytes(B8) is not None and len(FJ.load_store(B8)[2]) == 5 * len(SIDS8)
    check(f"2. M8 kod esligi: D2 oncesi forward_job ({REF_COMMIT}) ile yenisi 6 gun boyunca bayt bayt ayni state.json + "
          "rows.csv; run_daily M8 gunluk kaydi ayni (M9 normal ya da cokmus)", ok2)

if not have:
    print("[ATLANDI] 3-5, 7, 8: dondurulmus kaynak / arsivler yok")
else:
    # 3 -------------------------------------------------------------------------------------------------------------
    from f0_lib import weight_metrics  # noqa: E402
    ids = FM9.strategy_ids()
    ok3 = ids == R.strategy_ids() and len(ids) == len(set(ids)) == 91
    ok3 &= FM9.GROUPS == R.GROUPS and FM9.SMOOTH_ARMS == R.SMOOTH_ARMS and FM9.RULES == R.RULES
    ok3 &= (FM9.ETA, FM9.FORWARD_START, FM9.READ_SESSIONS, float(SL.COST_BPS_ROUNDTRIP)) == \
        (R.ETA, R.FORWARD_START, R.L_SESSIONS, R.COST_BPS)
    ok3 &= set(R.STORE_META_KEYS) == set(FM9.meta_extra()) | {'created_at'}
    ok3 &= FM9.meta_extra()['archive_manifest_sha256'] == {k: v['manifest_sha256'] for k, v in R._expected_archives().items()}
    S = {sid: FM9.make_strategy(sid) for sid in ids}
    kinds = {'policy': SL.PolicyStrategy, 'ensemble': SL.EnsembleStrategy, 'static': SL.StaticStrategy,
             'smooth': SL.SmoothStrategy, 'rule': SL.RuleStrategy}
    ok3 &= all(isinstance(S[s], kinds[s.split('/')[0]]) and getattr(S[s], 'sid', s) == s for s in ids if not s.startswith('rule/'))
    ok3 &= all(len(S[s].members) == 4 for s in ids if s.startswith('ensemble/'))
    ok3 &= all(S[s].eta == 0.25 for s in ids if s.startswith('smooth/'))
    m9fit = S['policy/m9/s201'].norm_stats['fit_rows']
    ok3 &= S['policy/m9/s201'].policy.ckpt == 'policy.pt' and list(m9fit) == [59, 3363]
    ok3 &= S['policy/m9null/s213'].policy.ckpt == 'policy.pt'
    ok3 &= S['policy/m8final/s201'].policy.ckpt == 'ckpt_0100.pt' and list(S['policy/m8final/s201'].norm_stats['fit_rows']) != [59, 3363]
    ok3 &= S['policy/untrained/s201'].policy.ckpt.startswith('ckpt_0000') and list(S['policy/untrained/s201'].norm_stats['fit_rows']) == [59, 3363]
    with open(FM9.POLICY_LIST, encoding='utf-8') as fh:
        arch = json.load(fh)
    ok3 &= all(np.array_equal(FM9.static_targets()['u'][g], np.asarray(arch['m9']['static_u']['u'][g])) for g in ('g201', 'g205', 'g209'))
    Wt = np.abs(np.random.default_rng(1).normal(size=(6, 31)))
    Wt[2, 1:] = 0.0
    Wt = Wt / Wt.sum(axis=1, keepdims=True)
    ok3 &= all(abs(FM9.eff_n(w) - weight_metrics(w[None, :])['eff_n']) < 1e-12 for w in Wt) and FM9.eff_n(Wt[2]) == 0.0
    check("3. M9 sozlesmesi: 91 strateji okumayla ayni (sira dahil), gruplar / eta / ilk gun / pencere / maliyet ayni, meta "
          "anahtarlari STORE_META_KEYS; dogru arsiv ve kontrol noktasi (m9 policy.pt, m8final ckpt_0100, egitimsiz "
          "ckpt_0000); sabit portfoy = archives.json; eff_n = weight_metrics", ok3)

    # 4 -------------------------------------------------------------------------------------------------------------
    real_verify, cache = FM9.verify, {}

    def verify_once():
        if 'v' not in cache:
            cache['v'] = real_verify()
        return cache['v']

    patches = ExitStack()
    patches.enter_context(mock.patch.object(FM9, 'FORWARD_START', START))
    patches.enter_context(mock.patch.object(FM9, 'verify', verify_once))
    patches.enter_context(mock.patch.object(FM9, 'LEDGER_DIR', os.path.join(tmp, 'm9-yanlis-yol')))
    patches.enter_context(mock.patch.object(FM9, 'LOG', os.path.join(tmp, 'm9-yanlis-yol.jsonl')))

    def run9(name, day):
        d = os.path.join(tmp, name)
        return FM9.run(AS_OF, store_dir=os.path.join(d, 'ledger'), log_path=os.path.join(d, 'log.jsonl'),
                       market=(FJ.truncate(FULL, day), VU, '2026-11-20'))

    def snap(name):
        meta, st, rows = FJ.load_store(os.path.join(tmp, name, 'ledger'))
        return {s: (v.start_row, v.t, v.w.tolist(), v.value, v.n_steps) for s, v in st.items()}, \
            rows.drop(columns=['written_at']).sort_values(['sid', 'row']).reset_index(drop=True)

    pre = run9('daily', DAYS[0])
    ok4 = pre['status'] == 'baslamadi' and not os.path.exists(os.path.join(tmp, 'daily', 'ledger'))
    for d in DAYS[1:]:
        r4 = run9('daily', d)
        ok4 &= r4['status'] == 'yazildi'
    run9('gap', DAYS[1])
    g4 = run9('gap', DAYS[-1])
    o4 = run9('once', DAYS[-1])
    A_, B_, C_ = snap('daily'), snap('gap'), snap('once')
    ok4 &= A_[0] == B_[0] == C_[0] and A_[1].equals(B_[1]) and A_[1].equals(C_[1])
    ok4 &= g4['ledger']['new_dates'] == DAYS[2:] and o4['ledger']['n_sessions'] == 5 and len(A_[0]) == 91
    mk = SL.Market(FULL, verified_until=VU)
    r0 = FJ.start_row(FULL['dates'], START)
    direct = SL.run(mk, FM9.make_strategy(FM9.PRODUCT_SID), SL.LedgerState.start(r0, mk.N), len(FULL['dates']) - 1)[1]
    mine = A_[1][A_[1]['sid'] == FM9.PRODUCT_SID]
    ok4 &= np.array_equal(mine['R'].to_numpy(), [x['R'] for x in direct]) and list(mine['date']) == DAYS[1:]
    ok4 &= np.array_equal(mine['eff_n'].to_numpy(), [FM9.eff_n(x['w']) for x in direct])
    h0 = store_bytes(os.path.join(tmp, 'daily', 'ledger'))
    again = run9('daily', DAYS[-1])
    ok4 &= again['status'] == 'degisiklik_yok' and store_bytes(os.path.join(tmp, 'daily', 'ledger')) == h0
    with open(os.path.join(tmp, 'daily', 'log.jsonl'), encoding='utf-8') as fh:
        log4 = [json.loads(x) for x in fh if x.strip()]
    wr = [e for e in log4 if (e.get('ledger') or {}).get('new_dates')]
    ok4 &= len(log4) == 7 and log4[-1]['ledger']['n_sessions'] == 5 and len(wr) == 5
    ok4 &= all(e['code_sha256'] == {p: FM9.text_sha256(p) for p in FM9.CODE_FILES} for e in wr)
    with open(os.path.join('marl', 'sim_ledger.py'), 'rb') as fh:
        ok4 &= wr[0]['code_sha256']['marl/sim_ledger.py'] == hashlib.sha256(fh.read().replace(b'\r\n', b'\n')).hexdigest()
    meta4 = FJ.load_store(os.path.join(tmp, 'daily', 'ledger'))[0]
    ok4 &= datetime.fromisoformat(meta4['created_at']).tzinfo is not None and meta4['generation'] == 'm9'
    ok4 &= not os.path.exists(os.path.join(tmp, 'm9-yanlis-yol')) and not os.path.exists(FM9.GEN.root)
    check("4. M9 defteri (91 strateji): ilk gun yokken depo yok; her gun = bosluk sonrasi = tek seferde bit-es; urun "
          "toplulugu dogrudan sim_ledger ile ayni (R, eff_n); idempotent; gunlukte n_sessions, new_dates, code_sha256 "
          "(LF); kurulus damgasi saat dilimli; gercek M9 yoluna yazilmadi", ok4)

    # 5 -------------------------------------------------------------------------------------------------------------
    meta5, _, rows5 = FJ.load_store(os.path.join(tmp, 'daily', 'ledger'))
    with ExitStack() as cm:
        for name, val in (('FORWARD_START', START), ('STORE', os.path.join(tmp, 'daily', 'ledger')),
                          ('STORE_LOG', os.path.join(tmp, 'daily', 'log.jsonl')),
                          ('panel_chain_check', lambda: ({'ok': True, 'note': 'test paneli'}, FJ.truncate(FULL, DAYS[-1]))),
                          ('parity_check', lambda: {'ok': None, 'skipped': 'test'})):
            cm.enter_context(mock.patch.object(R, name, val))
        c5, f5, w5 = R.integrity(rows5, meta5, None)
        arch5 = {k: c5[k] for k in ('archive_m9', 'archive_m8-2026-final')}
        cm.enter_context(mock.patch.object(R, 'archive_checks', lambda: arch5))
        bad_rows = rows5[~((rows5['sid'] == 'rule/ew') & (rows5['date'] == DAYS[3]))]
        _, f5r, _ = R.integrity(bad_rows, meta5, None)
        _, f5m, _ = R.integrity(rows5, {**meta5, 'eta': 0.5}, None)
        _, f5n, _ = R.integrity(rows5, meta5, 6)
    must = ('archive_m9', 'archive_m8-2026-final', 'ledger', 'window', 'start', 'config', 'store_after_freeze', 'log', 'code')
    ok5 = f5 == [] and all(c5[k]['ok'] is True for k in must) and w5 == DAYS[1:]
    ok5 &= 'window' in f5r and f5m == ['config'] and 'window' in f5n
    check("5. okuma butunluk denetimleri bu M9 deposunda gecer (arsivler, strateji kumesi, pencere, ilk gun, yapilandirma, "
          "dondurmadan sonra kurulus, gunluk sayaci, kod); atlanan satir, degismis meta ve eksik pencere yakalanir", ok5)

    # 7 -------------------------------------------------------------------------------------------------------------
    from fastapi import HTTPException  # noqa: E402

    from app.api.routes import marl as MR  # noqa: E402
    from dashboard.pages import simulation_m9 as P9  # noqa: E402
    from marl import forward_views as V  # noqa: E402
    with ExitStack() as cm:
        cm.enter_context(mock.patch.object(FM9, 'LEDGER_DIR', os.path.join(tmp, 'daily', 'ledger')))
        cm.enter_context(mock.patch.object(FM9, 'forward_market', lambda: (FJ.truncate(FULL, DAYS[-1]), VU, '2026-11-20')))
        cm.enter_context(mock.patch.object(V, 'm8_read', lambda: False))
        va = V.m9_view(V.m9_keys())
        pr = V.m9_product(FM9.PRODUCT_SID, 100_000.0)
        api_v = MR.forward_m9_view(user=None, keys='')
        api_p = MR.forward_m9_product(user=None, sid='', capital=100_000.0)
        rej = []
        for call in (lambda: V.m9_product('policy/m8final/s201', 1e5), lambda: V.m9_view(('ensemble/m8final',))):
            try:
                call()
                rej.append(False)
            except ValueError:
                rej.append(True)
        try:
            MR.forward_m9_product(user=None, sid='ensemble/m8final/g201', capital=1e5)
            rej.append(False)
        except HTTPException as e:
            rej.append(e.status_code == 422)
        st7 = FM9.status(os.path.join(tmp, 'daily', 'ledger'), os.path.join(tmp, 'daily', 'log.jsonl'))
        cm.enter_context(mock.patch.object(P9.api, 'get_marl_forward_status',
                                            lambda: P9.api.Result(200, {'generations': {'m9': st7}, 'alerts': []})))
        lay = P9.layout()
    ok7 = va['dates'] == DAYS[1:] and va['n_sessions'] == 5 and all(rej)
    ok7 &= [r['key'] for r in va['table']] == V.m9_keys() == P9.ALL_KEYS and 'm8final' not in json.dumps(va)
    n_by = {r['key']: r['n'] for r in va['table']}
    by_sr = {r['key']: r['excess_sharpe'] for r in va['table']}
    ok7 &= n_by['ensemble/m9'] == n_by['static/m9'] == n_by['ensemble/m9null'] == 3 and n_by['policy/m9'] == 12
    ok7 &= {m['unit'] for r in va['table'] if r['key'] == 'ensemble/m9' for m in r['members']} == {'grup'}
    research = A_[1][A_[1]['sid'] == FM9.PRODUCT_SID]
    ok7 &= pr['dates'] == DAYS[1:] and np.array_equal(pr['value_fractional'], research['value'].to_numpy())
    ok7 &= pr['generation'] == 'm9' and pr['book']['capital'] == 100_000.0 and len(pr['book']['lots']) == 5
    ok7 &= set(api_v['lines']) == set(V.M9_DEFAULT_VIEW) and 'm8final' not in json.dumps(api_v['labels'])
    ok7 &= api_p['sid'] == FM9.PRODUCT_SID and api_p['value_integer'] == pr['value_integer']
    opts = P9.focus_options(P9.relabel(va))
    ok7 &= opts[0]['value'] == FM9.PRODUCT_SID and len(opts) == len({o['value'] for o in opts}) == len(V.m9_strategy_ids()) == 64
    book, sub = P9.book_from(pr), P9.select_view(P9.relabel(va), P9.DEFAULT_KEYS)
    panels = P9.render_panels(book, sub, None, FM9.PRODUCT_SID, P9.focus_label(FM9.PRODUCT_SID, opts))
    fig = P9.main_figure(book, sub, 4, 'all', 'urun')
    tab = P9.compare_table(P9.relabel(va), P9.DEFAULT_KEYS, unit_note=P9.UNIT_NOTE)
    ban = json.dumps(P9.banner({'generations': {'m9': st7}}).__repr__())
    ok7 &= len(panels) == 9 and panels[-1] is True and len(fig.data) >= 4 and '5 / 252' in ban and tab is not None
    ok7 &= sub['lines']['ensemble/m9']['label'] == P9.plain.m9_name('ensemble/m9') and '5 / 252' in str(lay)
    ok7 &= not os.path.exists(G.M9.root) or REAL_M9_BEFORE
    # m8final kilidi (on kayit §4; Fable N1): yalniz tam pencereli M8 okumasi acar; yok / bos / taslak / bozuk = kapali
    gate = {}
    for name, body in (('yok', None), ('bos', ''), ('bozuk', '{x'), ('liste', '[]'), ('taslak', '{"window": {"n_sessions": 125}}'),
                       ('tam', json.dumps({'window': {'n_sessions': G.M8.read_sessions}}))):
        p7 = os.path.join(tmp, f'm8_reading_{name}.json')
        if body is not None:
            with open(p7, 'w', encoding='utf-8') as fh:
                fh.write(body)
        with mock.patch.object(V, 'M8_FORWARD_READING', p7):
            gate[name] = (V.m8_read(), 'ensemble/m8final' in V.m9_keys(), V.m9_visible('policy/m8final/s201'))
    ok7 &= all(v == (False, False, False) for k, v in gate.items() if k != 'tam') and gate['tam'] == (True, True, True)
    # K-F12-10 (plan §9.2.13 K3): M8 okumasina kadar tek egitim satirlarinda (satir + uye) Sharpe yok, topluluk/kural var;
    # tam okuma dosyasiyla acilir. Gorunumun onbellek damgasi okuma dosyasini da izler.
    hid = {r['key'] for r in va['table'] if r['key'].split('/')[0] in V.M9_SHARPE_HIDDEN_KINDS}
    ok7 &= set(va['sharpe_hidden']) == hid == {'policy/m9', 'smooth/m9', 'policy/untrained', 'policy/m9null'}
    ok7 &= all(r['excess_sharpe'] is None and r['excess_sharpe_std'] is None
               and all(m['excess_sharpe'] is None for m in r.get('members') or []) for r in va['table'] if r['key'] in hid)
    ok7 &= by_sr['ensemble/m9'] is not None and by_sr['rule/ew'] is not None
    with ExitStack() as cm:
        cm.enter_context(mock.patch.object(FM9, 'LEDGER_DIR', os.path.join(tmp, 'daily', 'ledger')))
        cm.enter_context(mock.patch.object(FM9, 'forward_market', lambda: (FJ.truncate(FULL, DAYS[-1]), VU, '2026-11-20')))
        cm.enter_context(mock.patch.object(V, 'M8_FORWARD_READING', os.path.join(tmp, 'm8_reading_tam.json')))
        vo = V.m9_view(('ensemble/m9', 'policy/m9', 'ensemble/m8final'))
    ok7 &= vo['sharpe_hidden'] == [] and next(r for r in vo['table'] if r['key'] == 'policy/m9')['excess_sharpe'] is not None
    check("7. ikinci simulasyon gorunumu (D2): gorunum sabit sirada, m8final yok (veri, etiket, API 422), gruplar 3 / tohumlar "
          "12; urun portfoyunun kesirli esi arastirma defteriyle bit-es; API uclari gorunumle ayni; sayfa (secenekler 64, "
          "paneller, grafik, tablo, serit 5/252, yerlesim) kurulur; m8final kilidi yalniz tam pencereli M8 okumasiyla acilir "
          "(yok / bos / bozuk / taslak kapali)", ok7)
    # 8 -------------------------------------------------------------------------------------------------------------
    LG = load(os.path.join('scripts', 'marl', 'ledger_gate.py'), 'ledger_gate_t')
    root8 = os.path.join(tmp, 'kapi')
    m8d, m9d = os.path.join(root8, 'm8'), os.path.join(tmp, 'gap', 'ledger')
    few8 = ['policy/M-none/s201', 'policy/M-gat/s201', 'rule/ew', 'rule/hrp']           # M8: hiz icin dort strateji
    os.makedirs(root8)

    def m8_to(day):
        FJ.advance(FJ.truncate(FULL, day), m8d, few8, start_date=START, verified_until=VU)

    with ExitStack() as cm:
        for obj, name, val in ((FP, 'FWD_ROOT', root8), (FP, 'PANEL_M8', 'yok.npz'), (PN, 'load_npz', lambda p: FULL),
                               (FJ, 'LEDGER_DIR', m8d), (FJ, 'FORWARD_START', START), (FJ, 'strategy_ids', lambda *a, **k: few8),
                               (FM9, 'LEDGER_DIR', m9d)):
            cm.enter_context(mock.patch.object(obj, name, val))
        m8_to(DAYS[3])
        b8 = LG.measure()                                     # once: DAYS[3]'e kadar
        m8_to(DAYS[-1])                                       # araya gunluk is girdi
        disk8 = store_bytes(m8d), store_bytes(m9d)
        a8 = LG.measure(b8['until'])
        ok8 = b8['until'] == DAYS[3] and LG.compare(b8, a8) == [] and (store_bytes(m8d), store_bytes(m9d)) == disk8
        ok8 &= all(b8['generations'][g]['status'] == 'olculdu' and b8['generations'][g]['disk_equals_rebuilt'] for g in ('m8', 'm9'))
        ok8 &= (b8['generations']['m9']['n_strategies'], b8['generations']['m9']['n_sessions']) == (91, 3)
        full8 = LG.measure()
        ok8 &= full8['until'] == DAYS[-1] and any('ölçüm günleri farklı' in x for x in LG.compare(b8, full8))
        # diskteki eski bir M9 gunu degisti
        rp = os.path.join(m9d, FJ.ROWS)
        keep = open(rp, 'rb').read()
        t8 = pd.read_csv(rp, dtype={'sid': str, 'date': str}, float_precision='round_trip')
        i8 = t8.index[(t8['sid'] == FM9.PRODUCT_SID) & (t8['date'] == DAYS[2])][0]
        t8.loc[i8, 'value'] += 1e-6
        t8.to_csv(rp, index=False, float_format='%.17g')
        d8 = LG.measure(b8['until'])
        ok8 &= set(LG.compare(b8, d8)) == {'m9: disk_equals_rebuilt farklı', 'm9: disk_rows_sha256 farklı', 'm9: row_diff_by_arm farklı'}
        ok8 &= list(d8['generations']['m9']['row_diff_by_arm']) == ['ensemble/m9']
        with open(rp, 'wb') as fh:
            fh.write(keep)
        # yeni kod baska sayi uretiyor (yalniz M9'un yolu: kismi uyarlama katsayisi)
        with mock.patch.object(FM9, 'ETA', 0.26):
            c8 = LG.compare(b8, LG.measure(b8['until']))
        ok8 &= 'm9: rebuilt_rows_sha256 farklı' in c8 and 'm9: rebuilt_states_sha256 farklı' in c8 and not any(x.startswith('m8') for x in c8)
        core8 = copy.deepcopy(b8)
        core8['core_files_sha256']['marl/weights.py'] = 'x'
        ok8 &= [x for x in LG.compare(b8, core8) if 'marl/weights.py' in x] == LG.compare(b8, core8) != []
        with mock.patch.object(FM9, 'LEDGER_DIR', os.path.join(root8, 'm9-yok')):
            n8 = LG.measure()
        ok8 &= n8['generations']['m9']['status'] == 'defter_yok' and 'm9: ilk günü geldi ama defteri yok' in LG.compare(n8, n8)
        with mock.patch.object(FM9, 'FORWARD_START', '2027-01-04'):
            w8 = LG.measure()
        ok8 &= w8['generations']['m9']['status'] == 'baslamadi' and LG.compare(w8, w8) == []
        ok8 &= not any(k in json.dumps(full8).lower() for k in ('sharpe', 'return'))
    check("8. dagitim kapisi iki nesilde: ayni kod ayni ozet, araya gunluk is girse de --until ile ayni; diskte degisen eski gun, "
          "baska sayi ureten kod, degisen cekirdek dosya ve defteri olmayan nesil yakalanir; depoya yazmaz", ok8)
    patches.close()

# 6 ---------------------------------------------------------------------------------------------------------------
ok6 = True
if OLD is not None:
    ok6 &= rep_b['generations']['m9']['status'] == 'hata' and 'M9 coktu' in rep_b['generations']['m9']['error']
    ok6 &= rep_n['generations']['m9']['status'] == 'baslamadi' and rep_b['status'] == rep_n['status'] == rep_o['status']
    ok6 &= rep_b['ledger'] == rep_o['ledger'] and 'generations' not in rep_o
    ok6 &= rep_d['generations']['m9']['status'] == 'atlandi'             # yonlendirilmis kok: gercek M9'a yazilmaz
fake_gen = dataclasses.replace(G.M9, name='yok', job='marl.forward_yok_modul')
with mock.patch.object(G, 'LATER', (fake_gen,)):
    lat = FJ.run_later(AS_OF)
ok6 &= lat['yok']['status'] == 'hata' and 'ModuleNotFoundError' in lat['yok']['error']
d6 = os.path.join(tmp, 'noarch')
if have:
    with mock.patch.object(FM9, 'available', lambda: False), mock.patch.object(FM9, 'FORWARD_START', START):
        r_pre = FM9.run(AS_OF, store_dir=os.path.join(d6, 'ledger'), log_path=os.path.join(d6, 'log.jsonl'),
                        market=(FJ.truncate(FULL, DAYS[0]), VU, None))
        r_post = FM9.run(AS_OF, store_dir=os.path.join(d6, 'ledger'), log_path=os.path.join(d6, 'log.jsonl'),
                         market=(FJ.truncate(FULL, DAYS[-1]), VU, None))
    ok6 &= r_pre['status'] == 'baslamadi' and r_pre.get('archive_missing') is True
    ok6 &= r_post['status'] == 'hata' and 'arsivi' in r_post['error'] and not os.path.exists(os.path.join(d6, 'ledger'))
    ok6 &= [a['code'] for a in FM9.alerts(r_pre)] == ['m9_arsiv_yok'] and [a['code'] for a in FM9.alerts(r_post)] == ['m9_hata']
    ok6 &= FM9.status(os.path.join(d6, 'ledger'), os.path.join(d6, 'log.jsonl'))['alerts'][0]['code'] == 'm9_hata'
from app.services import marl_forward as MF  # noqa: E402

st9 = {'alerts': [{'code': 'm9_hata', 'text': 'x'}], 'last_run': {'finished': '2026-12-11T19:30:00+00:00'}}
with mock.patch.object(MF, 'available', lambda: True), mock.patch.object(FJ, 'status', lambda: {'alerts': [{'code': 'hata', 'text': 'y'}]}), \
        mock.patch.object(FM9, 'status', lambda: dict(st9)):
    inf = MF.info()
ok6 &= [a['code'] for a in inf['alerts']] == ['hata', 'm9_hata'] and inf['generations']['m9']['last_run']['finished_trt'].startswith('2026-12-11T22:30')
with mock.patch.object(MF, 'available', lambda: True), mock.patch.object(FJ, 'status', lambda: {'alerts': []}), \
        mock.patch.object(FM9, 'status', mock.Mock(side_effect=OSError('okunamadi'))):
    inf2 = MF.info()
ok6 &= inf2['alerts'] == [] and 'okunamadi' in inf2['generations']['m9']['error']
ok6 &= not os.path.exists(G.M9.root) or REAL_M9_BEFORE           # test boyunca gercek M9 deposu olusmadi
check("6. hata yalitimi: M9 cokerse ya da modulu yuklenemezse M8 ayni (durum, defter raporu, gunluk), M9 hatasi "
      "'generations' altinda; kok yonlendirilmisse M9 atlanir (gercek depoya yazmaz); servis M9 uyarisini ortak listeye ekler, M9 durumu okunamasa M8 durumu doner; M9 arsivi "
      "yoksa once 'baslamadi' + uyari, sonra 'hata' (depo kurulmaz)", ok6)

shutil.rmtree(tmp, ignore_errors=True)
print(f"\n{'=' * 60}\nSonuc: {passed} gecti, {failed} kaldi")
sys.exit(1 if failed else 0)
