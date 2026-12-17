"""
Faz 12 F3 — M9 aday elemesi (F2 belgesi phase-12-f2-candidates.md §3, v0.4.1 §3.1). Ana venv; BenchMARL YOK.

Kontroller:
  1. Egitim duzenleyicisi (scripts/marl/run_f3_train.py): komut M8 (run_m8) ve boyut olcumu (run_noise_m8) komutlariyla
     birebir ayni, yalniz egitim sonu ve maliyet degisir; is sayilari; bekci baska kat/maliyet/grup reddeder; ic kat esligi
     karari (esit -> gecer, tek kontrol noktasi ya da son politika farki -> gecmez).
  2. Pencere bekcisi (f3_lib; panel gerekir): kat satirlari; 'test' adi, kat siniri otesi satir, bilinmeyen kat, baska
     katin politikasi, yanlis maliyet, bilinmeyen is grubu reddedilir; kesilmis panelde defter sinir otesine adim atamaz.
  3. Cikarim sarmalayicilari (panel + M8 kosusu gerekir): kimlik sarmalayicilari (eta 1, tek uyeli ortalama) ve ayni
     politikanin iki kopyasinin ortalamasi PolicyStrategy ile bit-es; AD5 hedefi = 0,75 w~ + 0,25 u, w~ step_fractional'in
     kaymis agirligiyla ayni; AD5 devri AD1'den dusuk.
  4. Bootstrap ve Holm (sentetik): kimlik indisinde yeniden ornekli Sharpe = excess_sharpe (20 ve 0 bps), degistirilebilir
     bos durumda red orani nominali asmaz (iki duzeyli yontem temkinli; senaryo olcumu scripts/marl/f3_boot_null.py),
     ekilmis etki yakalanir (tohum ve grup birimi), Holm el hesabi, NaN sayimi.
  5. Okuma tablosu (sentetik): O1, O2, O3 etiketi, O4 birlesimi + dislayan ciftler + tercih sirasi (esitlikte FAMILY
     sirasi), kapi iki kosul, mekanizma etiketleri, birlesim karari (m = 1) + mekanizma + O2/O3; deneme kaydi ortusmesi
     (gercek prior.json: onceki kaynakta ayni yapilandirma x pencere, bu turda tekrar, yeni ayri deneme sayisi).
  6. Okuyucu uctan uca (sentetik degerlendirme agaci; panel gerekir): iki ekilmis aday kapidan gecer -> O4; birlesim ilk
     okumada degerlendirilmedi, --combo serileriyle ayni kapi (m = 1), O2, mekanizma; 42 deneme satiri (17 yeni ayri),
     --register bir kez; tek duzeyli p'ler betimsel; saglik bekcisi kirli agactan seriyi, manifestodan farkli dosyayi, ana ve
     birlesim commit'i arasinda kod farkini ve ilk okumadan sonra degisen okuyucuyu reddeder.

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

# 2-6: f3_lib, degerlendirme ve okuyucu
import numpy as np  # noqa: E402

import f3_lib as L  # noqa: E402
import run_f3_eval as E  # noqa: E402

PANEL = os.path.join(ROOT, 'data', 'marl', 'panel_m8.npz')
HAVE_PANEL = os.path.exists(PANEL)
M8_DIR = os.path.join(ROOT, 'results', 'marl_m8', '2021', 'M-none', 's201')
HAVE_M8 = os.path.exists(os.path.join(M8_DIR, 'policy.pt'))


def refused(fn, exc=L.WindowGuardError) -> bool:
    try:
        fn()
    except exc:
        return True
    return False


if HAVE_PANEL:
    from marl import panel as PN
    from marl import sim_ledger as SL
    arrays = PN.load_npz(PANEL)
    dates = arrays['dates']
    rows = {f: L.fold_rows(dates, f) for f in L.FOLDS}
    exp = {'inner': {'train': (59, 1401), 'val': (1401, 1650), 'limit': 1650},
           '2021': {'train': (59, 1650), 'val': (1650, 1901), 'limit': 1901}}
    got = {f: {k: (tuple(v) if isinstance(v, tuple) else v) for k, v in r.items()} for f, r in rows.items()}
    ok_dates = (str(dates[1401]), str(dates[1650]), str(dates[1901])) == ('2018-12-31', '2019-12-31', '2020-12-31')
    meta2021 = {'task_cfg': {'start_row': 59, 'end_row': 1650, 'cost_bps_roundtrip': 20.0}}
    cut = L.truncate_panel(arrays, rows['inner']['limit'])
    mk_cut = SL.Market(cut)
    neg = [refused(lambda: L.window(rows['inner'], 'inner', 'test')),
           refused(lambda: L.check_rows('inner', rows['inner']['limit'], 1640, 1700)),     # 2020 satiri ic katta
           refused(lambda: L.check_rows('2021', rows['2021']['limit'], 1890, 1950)),       # test satiri 2021 katinda
           refused(lambda: L.fold_rows(dates, '2022')),
           refused(lambda: L.check_run_meta(meta2021, rows['inner'], 20)),                # 2021 politikasi 2019'da
           refused(lambda: L.check_run_meta(meta2021, rows['2021'], 40), ValueError),     # maliyet
           refused(lambda: E.job_list(['test'])),
           refused(lambda: SL.run(mk_cut, SL.RuleStrategy('ew'), SL.LedgerState.start(1640, mk_cut.N), 1660), ValueError)]
    check("2 pencere bekcisi: kat satirlari; test adi / sinir otesi / bilinmeyen kat / baska katin politikasi / maliyet / "
          "is grubu reddedilir; kesilmis panelde sinir otesi adim yok", got == exp and ok_dates and all(neg)
          and len(cut['dates']) == 1651, (got, neg))
else:
    print("[ATLANDI] 2 pencere bekcisi: panel yok")

if HAVE_PANEL and HAVE_M8:
    from marl import accounting as A
    mk = SL.Market(L.truncate_panel(arrays, rows['2021']['limit']))
    se = (1650, 1680)
    ref = L.run_window(mk, SL.PolicyStrategy(M8_DIR, 'policy.pt'), se)
    wrapped = L.run_window(mk, L.build_strategy(L.CONFIGS['AD1'], [M8_DIR], force_wrappers=True), se)
    twin = L.run_window(mk, L.EnsembleStrategy([SL.PolicyStrategy(M8_DIR, 'policy.pt'),
                                                SL.PolicyStrategy(M8_DIR, 'ckpt/ckpt_0100.pt')]), se)
    same = all(np.array_equal(ref[k], x[k]) for x in (wrapped, twin) for k in ('R', 'X', 'turnover', 'w_mean'))
    # AD5: tek adim elle
    pol = SL.PolicyStrategy(M8_DIR, 'policy.pt')
    st = SL.LedgerState.start(1650, mk.N)
    for _ in range(5):
        SL.step(mk, pol, st)
    t = st.t
    g_on, g_day, tradable = A.step_growth(mk.px, t)
    rf = float(mk.rf[t + 1])
    u_pol = pol.target(mk, st, t, g_on, rf)
    from marl import weights as W
    res = A.step_fractional(st.w, u_pol, g_on, g_day, tradable, rf, mk.cost, W.Constraints(), None, mk.px['no_sell'][t + 1])
    u_s = L.SmoothStrategy(pol, 0.25).target(mk, st, t, g_on, rf)
    smooth_ok = np.array_equal(u_s, 0.75 * res.w_drift + 0.25 * u_pol)
    ad5 = L.run_window(mk, L.build_strategy(L.CONFIGS['AD5'], [M8_DIR]), se)
    check("3 sarmalayicilar: kimlik (eta 1 + tek uyeli ortalama) ve iki ayni politikanin ortalamasi bit-es; AD5 hedefi "
          "0,75 w~ + 0,25 u (w~ = step_fractional w_drift); AD5 devri AD1'den dusuk",
          same and smooth_ok and ad5['turnover'][1:].mean() < ref['turnover'][1:].mean(),
          (same, smooth_ok, ad5['turnover'][1:].mean(), ref['turnover'][1:].mean()))
else:
    print("[ATLANDI] 3 sarmalayicilar: panel ya da M8 kosusu yok")

# 4. Bootstrap ve Holm (sentetik)
from marl.selection import excess_sharpe  # noqa: E402

rng = np.random.default_rng(7)
R = rng.normal(5e-4, 0.01, size=(3, 250))
rf = np.full(250, 3e-4)
X = R - rf
tau = rng.uniform(0.1, 0.4, size=(3, 250))
S_id = L.boot_sharpe(np.stack([L.excess(R[i], X[i], tau[i]) for i in range(3)]), np.arange(250)[None, :])[:, 0]
S_ex = np.array([excess_sharpe(R[i], rf=rf) for i in range(3)])
S0_id = L.boot_sharpe(np.stack([L.excess(R[i], X[i], tau[i], 0.0) for i in range(3)]), np.arange(250)[None, :])[:, 0]
S0_ex = np.array([excess_sharpe((1 + R[i]) / (1 - L.C1 * tau[i]) - 1, rf=rf) for i in range(3)])
ex_ok = np.abs(S_id - S_ex).max() < 1e-12 and np.abs(S0_id - S0_ex).max() < 1e-12
ex_ok &= all(L.sharpe_exact(R[i], X[i], tau[i]) == S_ex[i] for i in range(3))


def synth(n_units, n, effect, rng):
    """Degistirilebilir bos durum (aday ve taban ayni dagilimdan; ortak piyasa yolu ve tohum bileseni) + ekilmis etki."""
    mkt = rng.normal(0, 0.01, size=n)
    unit = rng.normal(4e-4, 0.004, size=(n_units, n))
    base = mkt + unit + rng.normal(0, 0.002, size=(n_units, n))
    cand = mkt + unit + rng.normal(0, 0.002, size=(n_units, n)) + effect
    return cand, base


rej, B, reps = 0, 400, 200
idx = L.day_indices(250, B, 10)
draws = L.unit_draws(12, B)
for r in range(reps):
    c, b = synth(12, 250, 0.0, np.random.default_rng(1000 + r))
    rej += L.p_one_sided(L.paired_boot(L.boot_sharpe(c, idx), L.boot_sharpe(b, idx), draws))['p'] <= 0.10
c, b = synth(12, 250, 1e-3, np.random.default_rng(5))
p_eff = L.p_one_sided(L.paired_boot(L.boot_sharpe(c, idx), L.boot_sharpe(b, idx), draws))['p']
c3, b12 = synth(3, 250, 1e-3, np.random.default_rng(6))[0], synth(12, 250, 0.0, np.random.default_rng(6))[1]
Sb = L.boot_sharpe(b12, idx)
Sg = np.stack([Sb[4 * g:4 * g + 4].mean(axis=0) for g in range(3)])
p_grp = L.p_one_sided(L.paired_boot(L.boot_sharpe(c3, idx), Sg, None))['p']
holm_ok = np.allclose(L.holm([0.01, 0.04, 0.03, 0.005, 0.2, 0.5]), [0.05, 0.12, 0.12, 0.03, 0.4, 0.5])
nan_ok = L.p_one_sided(np.array([np.nan, -1.0, 1.0, 2.0])) == {'p': 1 / 3, 'n_nan': 1, 'n': 4}
same_idx = np.array_equal(L.day_indices(250, 50, 10), L.day_indices(250, 50, 10))
check("4 bootstrap: kimlik indisinde Sharpe = excess_sharpe (20 ve 0 bps); bos durumda red orani nominali asmaz (iki duzey "
      "temkinli: F2 §3 v0.4.1, f3_boot_null.py); ekilmis etki yakalanir (tohum ve grup birimi); Holm el hesabi; NaN; indis tekrari",
      ex_ok and rej / reps <= 0.14 and p_eff < 0.01 and p_grp < 0.05 and holm_ok and nan_ok and same_idx,
      (ex_ok, rej / reps, p_eff, p_grp, holm_ok, nan_ok, same_idx))

# 5. Okuma tablosu (sentetik)


def res_of(passing: dict) -> dict:
    """passing: aday -> (p_holm, O2 mi)."""
    out = {}
    for c in L.FAMILY:
        p, o2 = passing.get(c, (0.5, True))
        out[c] = {'gate': c in passing, 'p_holm': p, 'sr': {f: 1.0 for f in L.FOLDS},
                  'static': {f: (0.5 if o2 else 1.5) for f in L.FOLDS}}
    return out


r1 = L.reading(res_of({}))
r2 = L.reading(res_of({'AD5': (0.01, True)}))
r3 = L.reading(res_of({'AD4': (0.01, False)}))
r4 = L.reading(res_of({'AD3': (0.02, True), 'AD5': (0.001, False), 'AD6a': (0.03, True), 'AD6b': (0.01, True)}))
r5 = L.reading(res_of({'AD2': (0.001, False), 'AD3': (0.05, True)}))
r6 = L.reading(res_of({'AD6a': (0.02, True), 'AD6b': (0.01, True)}))
ok5 = (r1['state'] == 'O1' and r1['m9'] == 'AD1' and r1['failed']['AD3'] == 'bu yolla sinanamadi'
       and r1['failed']['AD2'] == 'saptanmadi'
       and r2['state'] == 'O2' and r2['m9'] == 'AD5'
       and r3['state'] == 'O3' and r3['label_o3'] == 'gunluk karar katkisi saptanmadi'
       and r4['state'] == 'O4' and r4['preference_order'] == ['AD6b', 'AD3', 'AD6a', 'AD5']
       and r4['combination'] == ['AD6b', 'AD3', 'AD5'] and r4['combination_config'] == L.Config(60, 'avg5', 1, 0.25).to_dict()
       and r4['fallback'] == 'AD6b'
       and r5['state'] == 'O4' and r5['combination'] is None and r5['m9'] == 'AD3'
       and r6['combination'] is None and r6['m9'] == 'AD6b')
gate_ok = (L.gate(0.05, 0.1) and not L.gate(0.11, 0.1) and not L.gate(0.05, -0.01) and not L.gate(None, 0.1))
mech_ok = (L.mechanism('AD3', 0.05) == 'ortalama/cesitlenme bileseni' and L.mechanism('AD5', 0.05) == 'getiri bileseni'
           and L.mechanism('AD6a', 0.2) == 'maliyet/yurutme bileseni'
           and L.mechanism(['AD5', 'AD4'], 0.01) == 'ortalama/cesitlenme bileseni')
one = {f: 1.0 for f in L.FOLDS}
cv1 = L.combination_verdict(0.09, 0.1, 'AD5', names=['AD5', 'AD6a'], p0_gate=0.05, sr=one,
                            static={f: 0.5 for f in L.FOLDS})
cv2 = L.combination_verdict(0.2, 0.1, 'AD5', names=['AD3', 'AD5'], p0_gate=0.5, sr=one,
                            static={L.GATE_FOLD: 0.5, L.CHECK_FOLD: 1.5})
cv = (cv1 == {'gate': True, 'm9': 'birlesim', 'mechanism': 'getiri bileseni', 'o_class': 'O2'}
      and cv2 == {'gate': False, 'm9': 'AD5', 'mechanism': 'maliyet/yurutme bileseni', 'o_class': 'O3',
                  'label_o3': 'gunluk karar katkisi saptanmadi'})
tie_ok = L.reading(res_of({'AD6a': (0.0, True), 'AD4': (0.0, True)}))['preference_order'] == ['AD4', 'AD6a']
with open(os.path.join(ROOT, 'docs', 'development', 'measurements', 'phase12-f3', 'prior.json'), encoding='utf-8') as fh:
    prior = json.load(fh)
rws = [L.trial_row(n, cdef, f, [], [], [], 'x', None, None, True) for n, cdef, f in (
    ('AD1', L.DEFAULT.to_dict(), 'inner'), ('AD1', L.DEFAULT.to_dict(), '2021'), ('AD3', L.CONFIGS['AD3'].to_dict(), 'inner'),
    ('i100', {'ckpt': 'i100'}, 'inner'), ('U', {'ckpt': 'init'}, 'inner'), ('U', {'ckpt': 'init'}, '2021'),
    ('sabit-AD1', {'static_of': 'AD1'}, 'inner'), ('AD6a', L.CONFIGS['AD6a'].to_dict(), '2021'))]
cnt = L.mark_overlap(rws, prior)
ov_ok = ([r['overlap'] for r in rws] == [['M8b'], ['F0', 'F1'], [], ['M8b'], [], ['F0', 'F1'], [], []]
         and [r['same_as'] for r in rws] == [None, None, None, 'AD1', None, None, None, None]
         and cnt['new_distinct'] == 4 and cnt['n_lower_bound'] == prior['n_distinct'] + 4)
check("5 okuma tablosu: O1 / O2 / O3 etiketi / O4 birlesimi (dislayan cift tercih sirasiyla, esitlikte FAMILY sirasi) / "
      "yalniz dislayan cift; kapi iki kosul; mekanizma etiketleri; birlesim karari m = 1 + mekanizma + O2/O3; deneme "
      "kaydi ortusmesi (prior.json)", ok5 and gate_ok and mech_ok and cv and tie_ok and ov_ok,
      (r1['state'], r2['state'], r3['state'], r4.get('preference_order'), r4.get('combination'), r5.get('m9'),
       r6.get('m9'), gate_ok, mech_ok, cv, tie_ok, [r['overlap'] for r in rws], cnt))

# 6. Okuyucu uctan uca (sentetik degerlendirme agaci): iki aday kapidan gecer -> O4 -> birlesim yolu; saglik bekcisi
if HAVE_PANEL:
    import read_f3 as RD

    with tempfile.TemporaryDirectory() as tmp:
        saved = {(E, 'OUT'): E.OUT, (RD, '_FILES'): RD._FILES, (RD, '_code_diff'): RD._code_diff}
        saved.update({(RD, k): getattr(RD, k) for k in ('OUT', 'SERIES', 'ARCHIVE', 'TRAIN_MANIFEST', 'EVAL_MANIFEST',
                                                       'PARITY')})
        E.OUT = os.path.join(tmp, 'eval')
        RD.OUT, RD.SERIES, RD.ARCHIVE = tmp, os.path.join(tmp, 'series'), os.path.join(tmp, 'arsiv')
        RD.TRAIN_MANIFEST, RD.EVAL_MANIFEST = os.path.join(tmp, 'train_manifest.json'), os.path.join(tmp, 'eval_manifest.json')
        RD.PARITY = os.path.join(tmp, 'parity.json')
        try:
            g = np.random.default_rng(11)
            mkt = {f: {w: g.normal(0, 0.01, size=rows[f][w][1] - rows[f][w][0]) for w in L.WINDOWS} for f in L.FOLDS}
            code = E.code_shas()
            files = []

            def fake(job):
                f, d = job['fold'], {}
                for w in job['windows'] + (['static_val'] if job['static'] else []):
                    ww = 'val' if w == 'static_val' else w
                    s_, e_ = rows[f][ww]
                    n = e_ - s_
                    rfw = np.asarray(arrays['rf'][s_ + 1:e_ + 1], dtype=float)
                    eff = 2e-3 if (job['name'] in ('AD6a', 'AD5', 'COMBO') and w == 'val') else 0.0
                    R_ = rfw + mkt[f][ww] + g.normal(3e-4, 0.004, size=n) + eff
                    tau_ = g.uniform(0.1, 0.4, size=n)
                    tau_[0] = 1.0
                    d.update({f'{w}_R': R_, f'{w}_X': R_ - rfw, f'{w}_turnover': tau_})
                    if w != 'static_val':
                        d.update({f'{w}_rf': rfw, f'{w}_cash_weight': np.full(n, 0.02), f'{w}_n_sell_blocked': np.zeros(n),
                                  f'{w}_w_mean': np.full(31, 1 / 31), f'{w}_eff_n': np.float64(25.0),
                                  f'{w}_dist_1n': np.float64(0.1), f'{w}_cash': np.float64(0.02),
                                  f'{w}_rows': np.asarray([s_, e_])})
                p = E.out_path(job)
                os.makedirs(os.path.dirname(p), exist_ok=True)
                np.savez(p, **d)
                return {'file': p.replace('\\', '/'), 'sha256': E._sha(p), 'clean': True, 'commit': 'x',
                        'code_sha256': code, 'job': job}

            def write_manifest(entries):
                with open(RD.EVAL_MANIFEST, 'w', encoding='utf-8') as fh:
                    json.dump({'files': entries, 'limits': {}, 'fold_rows': {}}, fh)

            files = [fake(job) for job in E.job_list(list(E.GROUPS))]
            with open(RD.PARITY, 'w', encoding='utf-8') as fh:
                json.dump({'ok': True, 'summary': {}, 'clean': True, 'commit': 'x', 'code_sha256': code}, fh)
            with open(RD.TRAIN_MANIFEST, 'w', encoding='utf-8') as fh:
                json.dump({'runs': [{'fold': 'inner', 'status': 'tamam', 'clean': True, 'commit': 'x'}],
                           'parity': {'ok': True}}, fh)
            write_manifest(files)
            out1 = RD.read(n_boot=300)
            s1 = out1['summary']
            passed_c = [c for c in L.FAMILY if s1['gate'][c]['gate']]
            rd1 = s1['reading']
            # birlesim isleri ilk okumadan sonra (run_f3_eval.py --combo), ayri commit olabilir; ilk okuma once arsivlenir
            RD.write_outputs(s1, archive=True)
            combo_files = [dict(fake(j), commit='y') for j in E.combo_jobs(os.path.join(RD.OUT, 'f3_reading.json'))]
            write_manifest(files + combo_files)
            RD._code_diff = lambda a, b: []              # x..y arasinda marl/ ve scripts/marl/ degismemis
            out = RD.read(n_boot=300)
            s = out['summary']
            c = s['combination'] or {}
            by = {(r['config'], r['window']): r for r in out['rows']}
            first = RD.register(out['rows'])
            second = RD.register(out['rows'])
            ok6 = (passed_c == ['AD5', 'AD6a'] and rd1['state'] == 'O4' and rd1['preference_order'] == ['AD5', 'AD6a']
                   and rd1['combination'] == ['AD5', 'AD6a'] and rd1['fallback'] == 'AD5'
                   and str(s1['combination'].get('status', '')).startswith('degerlendirilmedi')
                   and c.get('gate') is True and s['reading']['m9'] == 'birlesim' and c.get('o_class') == 'O2'
                   and c.get('mechanism') == 'getiri bileseni' and c.get('p0_unadj_gate') is not None
                   and s['gate']['AD6a']['mechanism'] == 'getiri bileseni'
                   and len(out['rows']) == 42 and first == '42 satir eklendi' and second.startswith('kayit zaten var')
                   and s['trial_count']['new_distinct'] == 17
                   and by[('i100', '2019')]['same_as'] == 'AD1' and by[('i50', '2020')]['same_as'] == 'AD2'
                   and by[('AD1', '2020')]['overlap'] == ['F0', 'F1'] and by[('i10', '2019')]['overlap'] == ['M8b']
                   and by[('U', '2019')]['overlap'] == [] and by[('COMBO', '2019')]['overlap'] == []
                   and s['health']['window_guard']['test_read'] is False
                   and all(s['health']['window_guard']['max_row_read'][f] <= s['health']['window_guard']['limit_row'][f]
                           for f in L.FOLDS)
                   and s['descriptive']['single_level_p']['AD5'][L.GATE_FOLD]['unit_only'] is not None
                   and s['descriptive']['single_level_p']['AD4'][L.GATE_FOLD]['unit_only'] is None
                   and s['descriptive']['null_replication']['AD2']['est_20bps']['n'] == 12
                   and set(s['descriptive']['selection_vs_ad1']) == set(L.FOLDS))
            # saglik bekcisi: kirli agactan bir seri ya da manifestodan farkli dosya -> okuma yok
            bad1 = [dict(e) for e in files + combo_files]
            bad1[0]['clean'] = False
            write_manifest(bad1)
            h1 = refused(lambda: RD.read(n_boot=50), RD.HealthError)
            write_manifest(files + combo_files)
            p0 = E.out_path({'fold': 'inner', 'arm': 'M-none', 'name': 'AD1', 'unit': [201]})
            with np.load(p0) as z:
                dz = {k: z[k] for k in z.files}
            dz['val_R'] = dz['val_R'] + 1e-12
            np.savez(p0, **dz)
            h2 = refused(lambda: RD.read(n_boot=50), RD.HealthError)
            # birlesim kosullari: ana ve birlesim commit'i arasinda kod degismis ya da ilk okumadan sonra okuyucu degismis
            RD._code_diff = lambda a, b: ['marl/sim_ledger.py']
            h3 = refused(lambda: RD.health(), RD.HealthError)
            RD._code_diff = lambda a, b: []
            first_path = os.path.join(RD.ARCHIVE, 'f3_reading.json')
            with open(first_path, encoding='utf-8') as fh:
                fr = json.load(fh)
            fr['script_sha256'] = '0' * 64
            with open(first_path, 'w', encoding='utf-8') as fh:
                json.dump(fr, fh)
            h4 = refused(lambda: RD.health(), RD.HealthError)
            check("6 okuyucu uctan uca: iki ekilmis aday (AD5, AD6a) gecer -> O4, esitlikte FAMILY sirasi, birlesim once "
                  "degerlendirilmedi, --combo serileriyle kapi (m = 1) + O2 + mekanizma; 42 deneme satiri, ortusme/tekrar "
                  "isareti (17 yeni), --register bir kez; tek duzeyli p betimsel; saglik: kirli seri, SHA farki, ana ve "
                  "birlesim commit'i arasinda kod farki ve ilk okumadan sonra degisen okuyucu reddedilir",
                  ok6 and h1 and h2 and h3 and h4,
                  (passed_c, rd1.get('preference_order'), c.get('gate'), c.get('o_class'), c.get('mechanism'),
                   len(out['rows']), s['trial_count'], first, second, h1, h2, h3, h4))
        finally:
            for (mod, k), v in saved.items():
                setattr(mod, k, v)
else:
    print("[ATLANDI] 6 okuyucu: panel yok")


print(f"\n{passed} gecti, {failed} kaldi")
sys.exit(1 if failed else 0)
