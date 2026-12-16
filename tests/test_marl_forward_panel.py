"""
Faz 11 S1: M8 ileri paneli `marl/forward_panel.py` (plan phase-11-integration-plan.md §3 S1, §3.3). ANA venv, ag yok.

Kontroller:
  1. Dondurulmus kaynaktan sifir ileri satirla kurulan panel panel_m8.npz ile bit-es (rf dahil; kaynak varsa).
  2. Zincir kurali (sentetik): temettu gununde zincirli getiri = toplam getiri; kesik cubuk (%4) Is Yatirim'la yamanir,
     yuksek/dusuk kapsar; %0,5 fark yamanmaz; yfinance satiri yoksa hucre eksik.
  3. Gun kapisi: tatil atlanir; Is Yatirim eksik / rf bayat / marj bandi disi / kesim saati oncesi -> yazilmaz, sebep;
     cok seanslik boslukta marj uygulanmaz; temiz gun kabul.
  4. Gercek kaynak + 3 sentetik ileri gun: onceki satirlar bit-es, 3 yeni satir; 2 gunluk panel 3 gunlugun basi (B0:
     sonraki gun eklemek oncekileri degistirmez); mutasyon: ileri satir dondurulmus gune duserse ve onceki panelin bir
     degeri degisirse hata. Fiyat marji dogrulanmis kapsam disindaki ileri gun hata verir (sessiz gecmez).
  5. Is Yatirim cekimi (sahte yanit): eski yanit ve hata yeniden istenir, en yeni yanit saklanir; hep eski / hep hata
     -> gun kapisi isy_bekleniyor; beklenen gun yoksa tek istek.
  6. Yarida kesilme (denetim D3, plan §3.20; gercek kaynak, sahte cekim): rows.csv ile panel arasinda kesilen guncelleme
     sonraki calismada kurtarilir ve sonuc kesintisiz calismayla bit-es (satirlar + panel); dosyalar yazilmadan kesilirse
     eski depo aynen kalir; cokme olmayan uyusmazlik (degisen satir, eksik dosya) hata.

~60 sn.
    python tests/test_marl_forward_panel.py
"""

import os
import sys
import tempfile
from datetime import datetime

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.chdir(ROOT)

from marl import accounting as A  # noqa: E402
from marl import forward_panel as FP  # noqa: E402
from marl import panel as PN  # noqa: E402

passed = failed = 0


def check(name, ok):
    global passed, failed
    print(f"[{'OK' if ok else 'HATA'}] {name}")
    passed, failed = passed + bool(ok), failed + (not ok)


def raises(fn):
    try:
        fn()
    except ValueError:
        return True
    return False


have_src = os.path.exists(os.path.join(FP.SOURCE, 'manifest.json')) and os.path.exists(FP.PANEL_M8)
REF = PN.load_npz(FP.PANEL_M8) if have_src else None
SRC = FP.load_source()[0] if have_src else None

# 1 ---------------------------------------------------------------------------------------------------------------
if have_src:
    a = FP.build_arrays(SRC, None, rf_csv=os.path.join('data', 'macro', 'risk_free.csv'))
    r = FP.check_prefix(a, REF)
    check(f"1. sifir ileri satir: panel_m8 ile bit-es ({r['prefix_rows']} satir, {len(r['keys'])} dizi, rf dahil)",
          r['new_rows'] == 0 and 'rf' in r['keys'])
else:
    print("[ATLANDI] 1. dondurulmus kaynak yok (scripts/marl/forward_panel_m8.py --freeze-source)")


# 2 ---------------------------------------------------------------------------------------------------------------
def yfdf(rows):
    return pd.DataFrame(rows, columns=['date', 'open', 'high', 'low', 'close', 'volume']).set_index('date')


def isydf(rows):
    return pd.DataFrame(rows, columns=['date', 'HGDG_KAPANIS', 'HG_KAPANIS', 'HG_MIN', 'HG_MAX']).set_index('date')


A0, D = '2030-01-02', '2030-01-03'
anchor = {'X': (A0, 100.0), 'Y': (A0, 50.0), 'Z': (A0, 20.0), 'W': (A0, 10.0)}
yf = {  # X: %2 temettu (taze cekimde capa 100 -> 98 duzeltildi), ham d kapanisi 99
    'X': yfdf([(A0, 98, 99, 97, 98, 1000), (D, 98.5, 99.5, 98.0, 99.0, 1200)]),
    'Y': yfdf([(A0, 50, 50, 50, 50, 10), (D, 50, 50.2, 47.5, 48.0, 10)]),          # kesik cubuk: gercek 50
    'Z': yfdf([(A0, 20, 20, 20, 20, 10), (D, 20, 20.3, 19.9, 20.1, 10)]),          # IsY 20,0 -> %0,5 fark
}
isy = {'X': isydf([(A0, 98, 100, 97, 100), (D, 99, 99, 98, 99.5)]),
       'Y': isydf([(A0, 50, 50, 49, 50), (D, 50, 50, 49.0, 50.6)]),
       'Z': isydf([(A0, 20, 20, 20, 20), (D, 20, 20, 19.9, 20.1)]),
       'W': isydf([(A0, 10, 10, 10, 10), (D, 10, 10, 10, 10)])}
rows, rep = FP.chain_day(D, anchor, yf, isy)
R = {r['symbol']: r for r in rows}
ok2 = abs(R['X']['close'] - 100 * 99 / 98) < 1e-12 and not R['X']['patched']             # toplam getiri +%1,02
ok2 &= abs(R['X']['volume'] - 1200 / (100 / 98)) < 1e-9
ok2 &= R['Y']['patched'] and abs(R['Y']['close'] - 50.0) < 1e-12 and R['Y']['high'] >= 50.6 - 1e-12
ok2 &= R['Y']['low'] <= R['Y']['close'] <= R['Y']['high'] and R['Y']['low'] <= 47.5
ok2 &= not R['Z']['patched'] and abs(R['Z']['close'] - 20.1) < 1e-12
ok2 &= 'W' not in R and rep['W']['status'] == 'yf_yok'
check("2. zincir: temettu gunu toplam getiri, kesik cubuk Is Yatirim'la yamanir (yuksek/dusuk kapsar), %0,5 yamanmaz, "
      "yfinance yoksa hucre eksik", ok2)

# 3 ---------------------------------------------------------------------------------------------------------------
rate = pd.Series([40.0, 40.0], index=pd.to_datetime(['2029-12-30', A0]))
late = datetime(2030, 1, 3, 20, 0)
g_ok = FP.day_gate(D, A0, rows, rep, 4, rate, late)
g_skip = FP.day_gate(D, A0, [], {s: {'status': 'yf_yok'} for s in 'XYZW'}, 4, rate, late)
rep_isy = {**rep, 'Z': {'status': 'isy_yok'}}
g_isy = FP.day_gate(D, A0, rows, rep_isy, 4, rate, late)
g_rf = FP.day_gate(D, A0, rows, rep, 4, pd.Series([40.0], index=pd.to_datetime(['2029-12-20'])), late)
g_cut = FP.day_gate(D, A0, rows, rep, 4, rate, datetime(2030, 1, 3, 17, 0))
jump = [dict(r) for r in rows]
jump[0]['close'] = jump[0]['close_anchor'] * 1.12
g_band = FP.day_gate(D, A0, jump, rep, 4, rate, late)
gap = [dict(r, anchor_date='2029-12-27') for r in jump]                     # cok seanslik bosluk
g_gap = FP.day_gate(D, A0, gap, rep, 4, rate, late)
ok3 = g_ok['accept'] and g_ok['n_patched'] == 1
ok3 &= g_skip['skip'] and g_skip['reason'] == 'seans_degil'
ok3 &= (g_isy['reason'], g_rf['reason'], g_cut['reason'], g_band['reason']) == (
    'isy_bekleniyor', 'rf_bayat', 'kesim_saati_oncesi', 'marj_bandi_disi')
ok3 &= not any(g['accept'] for g in (g_isy, g_rf, g_cut, g_band)) and g_gap['accept']
check("3. gun kapisi: tatil atlanir; Is Yatirim eksik / rf bayat / marj bandi / kesim saati yazilmaz; cok seanslik "
      "boslukta marj uygulanmaz; temiz gun kabul", ok3)

# 4 ---------------------------------------------------------------------------------------------------------------
if have_src:
    anc = FP.anchors(REF)
    days = ['2026-11-10', '2026-11-11', '2026-11-12']
    rng = np.random.default_rng(7)
    fwd = []
    for d in days:
        for s, (_, c) in anc.items():
            r = float(rng.normal(0, 0.01))
            o = c * (1 + float(rng.normal(0, 0.003)))
            cl = c * (1 + r)
            fwd.append({'date': d, 'symbol': s, 'open': o, 'high': max(o, cl) * 1.004, 'low': min(o, cl) * 0.996,
                        'close': cl, 'volume': 1e6 * (1 + rng.random())})
            anc[s] = (d, cl)
    fwd = pd.DataFrame(fwd)
    with tempfile.TemporaryDirectory() as tmp:
        rfc = os.path.join(tmp, 'rf.csv')
        base = pd.read_csv(os.path.join('data', 'macro', 'risk_free.csv'), index_col=0)
        ext = pd.DataFrame({c: [base[c].iloc[-1]] * 3 for c in base.columns}, index=['2026-11-09', '2026-11-10',
                                                                                      '2026-11-11'])
        pd.concat([base, ext]).to_csv(rfc)
        a3 = FP.build_arrays(SRC, fwd, rf_csv=rfc)
        a2 = FP.build_arrays(SRC, fwd[fwd['date'] < days[-1]], rf_csv=rfc)
        # Gunluk is onceki gunleri rows.csv'den geri okur: yaz -> oku -> yeniden kur, bellekteki kurulumla bit-es olmali
        # (2026-11-23 bulgusu: varsayilan read_csv 1 ULP saptirdi, check_prefix ilk gercek gunu reddetti).
        rpath = os.path.join(tmp, 'rows.csv')
        fwd[fwd['date'] < days[-1]].to_csv(rpath, index=False)
        a2_csv = FP.build_arrays(SRC, FP.read_rows(rpath), rf_csv=rfc)
        a2_lossy = FP.build_arrays(SRC, pd.read_csv(rpath, dtype={'date': str}), rf_csv=rfc)
    p3 = FP.check_prefix(a3, REF)
    p23 = FP.check_prefix(a3, a2)
    rt_ok = FP.check_prefix(a3, a2_csv)['new_rows'] == 1
    rt_ok &= raises(lambda: FP.check_prefix(a3, a2_lossy))   # bekci varsayilan ayristiricinin kaybini yakaliyor
    check("4a. rows.csv yaz/oku (round_trip) sonrasi yeniden kurulum bit-es; varsayilan read_csv'nin 1 ULP kaybi "
          "check_prefix'te yakalaniyor", rt_ok)
    last = fwd[fwd['date'] == days[-1]].set_index('symbol')['close'].reindex(a3['symbols']).to_numpy()
    ok4 = p3['new_rows'] == 3 and p23['new_rows'] == 1 and np.array_equal(a3['close'][-1], last)
    ok4 &= np.isfinite(a3['rsi'][-3:]).all() and np.isfinite(a3['adx'][-3:]).all() and np.isfinite(a3['rf'][-3:]).all()
    bad = fwd.copy()
    bad.loc[0, 'date'] = '2026-11-09'
    ok4 &= raises(lambda: FP.build_arrays(SRC, bad))
    mut = {k: (v.copy() if isinstance(v, np.ndarray) else v) for k, v in REF.items()}
    mut['close'][-5, 3] *= 1.0000001
    ok4 &= raises(lambda: FP.check_prefix(a3, mut))
    ok4 &= raises(lambda: A.limit_down_gaps(list(a3['dates'])))
    check("4. gercek kaynak + 3 ileri gun: onceki 3364 satir bit-es, 2 gunluk panel 3 gunlugun basi (B0); ileri satir "
          "dondurulmus gune duserse ve onceki deger degisirse hata; marj kapsami disindaki gun hata", ok4)
else:
    print("[ATLANDI] 4. dondurulmus kaynak yok")

# 5 ---------------------------------------------------------------------------------------------------------------
# Is Yatirim cekimi (plan §3.11): ayni URL bazen bir onceki gunde biten eski yanit veriyor, bazen zaman asimina dusuyor.
import importlib.util  # noqa: E402
import json  # noqa: E402

_spec = importlib.util.spec_from_file_location('forward_panel_m8', os.path.join('scripts', 'marl', 'forward_panel_m8.py'))
FPM = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(FPM)


def isy_body(days):
    return json.dumps({'ok': True, 'value': [{'HGDG_TARIH': f'{d[8:]}-{d[5:7]}-{d[:4]}', 'HGDG_KAPANIS': 1.0,
                                              'HG_KAPANIS': 1.0, 'HG_MIN': 1.0, 'HG_MAX': 1.0} for d in days]}).encode()


OLD, NEW = isy_body(['2030-01-02']), isy_body(['2030-01-02', '2030-01-03'])
script = {'A': [OLD, OLD, NEW], 'B': [TimeoutError('askida'), NEW], 'C': [OLD] * 9, 'E': [TimeoutError('x')] * 9}
calls = {k: [] for k in script}


def fake_get(url):
    code = url.split('hisse=')[1].split('&')[0]
    calls[code].append(url)
    r = script[code][len(calls[code]) - 1]
    if isinstance(r, Exception):
        raise r
    return r


with tempfile.TemporaryDirectory() as tmp:
    data, shas, rep = FPM.fetch_isy([f'{c}.IS' for c in script], '2030-01-01', '2030-01-03', tmp, want=D,
                                    get=fake_get, wait=0)
    with open(os.path.join(tmp, 'A.json'), 'rb') as fh:
        saved_a = fh.read()
ok5 = rep['A.IS']['tries'] == 3 and D in data['A.IS'].index and saved_a == NEW
ok5 &= '&_=' not in calls['A'][0] and all('&_=' in u for u in calls['A'][1:])     # ilk istek eski URL'yle ayni
ok5 &= rep['B.IS']['tries'] == 2 and len(rep['B.IS']['errors']) == 1 and D in data['B.IS'].index
ok5 &= rep['C.IS']['tries'] == FPM.ISY_TRIES and D not in data['C.IS'].index    # hep eski: kapi isy_bekleniyor der
ok5 &= 'E.IS' not in data and 'E.IS' not in shas and len(rep['E.IS']['errors']) == FPM.ISY_TRIES
rows5, rep5 = FP.chain_day(D, {s: (A0, 1.0) for s in data},
                           {s: yfdf([(A0, 1, 1, 1, 1, 1), (D, 1, 1, 1, 1, 1)]) for s in data}, data)
ok5 &= FP.day_gate(D, A0, rows5, rep5, len(data), rate, late)['reason'] == 'isy_bekleniyor'
data_p, _, rep_p = FPM.fetch_isy(['A.IS'], '2030-01-01', '2030-01-03', tempfile.mkdtemp(), want=None,
                                 get=lambda u: NEW, wait=0)
ok5 &= rep_p['A.IS']['tries'] == 1
check("5. Is Yatirim cekimi: eski yanit / hata yeniden istenir (yeniden denemede zaman damgasi), en yeni yanit saklanir; "
      "hep eski ya da hep hata -> gun kapisi isy_bekleniyor; want yoksa tek istek", ok5)

# 6 ---------------------------------------------------------------------------------------------------------------
if have_src:
    from unittest import mock

    fw = fwd.set_index(['symbol', 'date'])
    a_day = str(REF['dates'][-1])
    ya, ia = {}, {}
    for s, (d0, c0) in FP.anchors(REF).items():       # zincir capasi = kendi kapanisi -> olcek 1
        r6 = [(d0, c0, c0, c0, c0, 1e6)] + [(d, *fw.loc[(s, d), ['open', 'high', 'low', 'close', 'volume']]) for d in days]
        ya[s] = yfdf(r6)
        ia[s] = isydf([(x[0], x[4], x[4], x[3], x[2]) for x in r6])

    def fake_rf(path):
        pd.concat([base, ext]).to_csv(path)
        return 'sha'

    def upd(root, day):
        cut = {s: y[y.index <= day] for s, y in ya.items()}
        with mock.patch.object(FP, 'FWD_ROOT', root), mock.patch.object(FPM, 'fetch_yf', lambda *a: (cut, {})), \
                mock.patch.object(FPM, 'fetch_isy', lambda *a, **k: (ia, {}, {})), mock.patch.object(FPM, 'fetch_rf', fake_rf):
            return FPM.update(datetime.fromisoformat(f'{day}T20:00+03:00'))

    def store(root):
        return os.path.join(root, FP.ROWS), os.path.join(root, FP.PANEL_FWD)

    def read(p):
        with open(p, 'rb') as fh:
            return fh.read()

    def crash(root, day, obj, name, side):
        try:
            with mock.patch.object(obj, name, side):
                upd(root, day)
        except OSError:
            return True
        return False

    real_replace = os.replace

    def replace_rows_only(src, dst):
        if str(dst).endswith('.npz'):
            raise OSError('elektrik kesildi')
        return real_replace(src, dst)

    def no_disk(*a, **k):
        raise OSError('disk dolu')

    with tempfile.TemporaryDirectory() as tmp:
        ok_dir, cr_dir = os.path.join(tmp, 'kesintisiz'), os.path.join(tmp, 'kesik')
        for r in (ok_dir, cr_dir):
            upd(r, days[0])
        before = [read(p) for p in store(cr_dir)]
        ok6 = crash(cr_dir, days[1], PN, 'save_npz', no_disk) and [read(p) for p in store(cr_dir)] == before
        ok6 &= crash(cr_dir, days[1], os, 'replace', replace_rows_only)
        ok6 &= read(store(cr_dir)[0]) != before[0] and read(store(cr_dir)[1]) == before[1]     # rows panelden ileride
        rec = upd(cr_dir, days[1])
        ok6 &= rec.get('rows_recovered') == [days[1]] and rec['new_dates'] == [days[1]]
        ok6 &= 'rows_recovered' not in upd(ok_dir, days[1])
        for r in (ok_dir, cr_dir):
            ok6 &= upd(r, days[2])['new_dates'] == [days[2]]
        ok6 &= read(store(ok_dir)[0]) == read(store(cr_dir)[0])
        pa, pb = (PN.load_npz(store(r)[1]) for r in (ok_dir, cr_dir))
        ok6 &= FP.check_prefix(pa, pb)['new_rows'] == 0 and len(pa['dates']) == len(REF['dates']) + 3
        ok6 &= pa['meta']['rows_sha256'] == FP._sha(store(ok_dir)[0])
        bad = FP.read_rows(store(cr_dir)[0])
        bad.loc[0, 'close'] *= 1.0000001                                     # bozulma: cokme kurtarmasi sayilmaz
        bad.to_csv(store(cr_dir)[0], index=False)
        ok6 &= raises(lambda: FP.load_committed(*store(cr_dir)))
        extra = pd.concat([bad, bad.tail(1).assign(date='2026-11-13')])      # bozuk gecmis + fazla gun
        extra.to_csv(store(cr_dir)[0], index=False)
        ok6 &= raises(lambda: FP.load_committed(*store(cr_dir)))
        os.remove(store(cr_dir)[1])
        ok6 &= raises(lambda: FP.load_committed(*store(cr_dir)))
        ok6 &= FP.load_committed(*store(os.path.join(tmp, 'bos'))) == (None, [])
        kept_before = [read(p) for p in store(ok_dir)]
        saved, ya = ya, {}                                                   # yfinance kesintide bos tablo dondurur
        try:
            upd(ok_dir, days[2])
            ok6 = False
        except RuntimeError as e:
            ok6 &= 'bos yanit' in str(e) and [read(p) for p in store(ok_dir)] == kept_before
        ya = saved
    check("6. yarida kesilme: rows.csv yazilip panel yazilmadan kesilen gun sonraki calismada kurtarilir, sonuc kesintisiz "
          "calismayla bit-es; yazimdan once kesilirse depo aynen; degisen satir / eksik panel ve bos yfinance yaniti hata", ok6)
else:
    print("[ATLANDI] 6. dondurulmus kaynak yok")

print(f"\n{'=' * 60}\nSonuc: {passed} gecti, {failed} kaldi")
sys.exit(1 if failed else 0)
