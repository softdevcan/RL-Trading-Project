"""Faz 11 S5: simulasyon panosunun veri katmani (plan phase-11-integration-plan.md §3 S5; K-F11-1, K-F11-2, K-F11-6).

Iki pencere (karsilastirma YALNIZ ayni pencere ve ayni maliyetteki defterler arasinda; plan S5):
  'forward'  : ileri veri defterleri (`forward_job` deposu, 2026-11-23'ten). Ara gorunum; tez sonucu DEGIL (ek §9).
  'test2026' : ayni defterin 2026 test penceresi yeniden oynatimi (S3; M8'de okunmus, gecmis). Onbellek
               `data/marl/forward/m8/cache/` (arsiv manifest SHA'siyla anahtarli).
Kol ozeti 12 tohumun ortalamasi +- std (N gosterilir). Urun portfoyu (`product`): secilen strateji, kullanicinin
sermayesiyle TAM SAYI lot (orders.step_integer; ortamla ayni fonksiyon) ve kesirli es; fark gosterilir. Urun portfoyu
ileri teste girmez.

Faz 12 D2, ikinci simulasyon (M9; on kayit phase-12-m9-prereg.md): `m9_view` / `m9_product` M9 ileri defterini
(`forward_m9`, ilk yurutme gunu 2027-01-04) ayni cekirdekle gosterir. Yalniz ileri pencere (M9 2026-11-09'a kadar
egitildi; gecmis pencere orneklem icidir, gosterilmez). M8-son-nokta stratejileri (m8final) M8'in ileri okumasindan
once GOSTERILMEZ (on kayit §4, Fable G-F K3); nesil karsilastirmasi yok (plan §4 D2). Pano gorunumu ara gorunumdur
(on kayit §9): okuma sayilmaz, hicbir karar ona gore degismez.
"""
from __future__ import annotations

import hashlib
import json
import os
import threading
from collections import OrderedDict

import numpy as np

from marl import forward_job as FJ
from marl import panel as PN
from marl import sim_ledger as SL
from marl.selection import excess_sharpe

ARMS = ('M-none', 'S-esm', 'S-agr', 'M-gat', 'M-self', 'null')
ARM_LABELS = {'M-none': 'MARL iletişimsiz (MAPPO)', 'S-esm': 'SARL eşmimari', 'S-agr': 'SARL ağırlık',
              'M-gat': 'MARL graf dikkati', 'M-self': 'MARL kendine dikkat (kontrol)', 'null': 'Boş kol (negatif kontrol)',
              'rule/ew': '1/N eşit ağırlık', 'rule/bh': 'Al-tut', 'rule/minvar': 'Min-varyans (aylık)',
              'rule/hrp': 'HRP (aylık)'}             # yalnız görüntü etiketi (pano); hesaba girmez
DEFAULT_VIEW = ('M-none', 'rule/ew', 'rule/minvar')        # K-F11-1
WINDOWS = ('forward', 'test2026')
CACHE_DIR = os.path.join('data', 'marl', 'forward', 'm8', 'cache')
PANEL_M8 = os.path.join('data', 'marl', 'panel_m8.npz')


# ── süreç içi önbellek (Faz 11 §3.19) ─────────────────────────────────────────
# view/product her istekte defteri baştan koşuyordu (2026 ürün portföyü ~390 ms, ileri ~130 ms). Sonuç yalnız girdi
# dosyalarına bağlı: imza (yol, mtime_ns, boyut) değişince anahtar değişir, eski sonuç bir daha dönmez. Dönen sözlük
# PAYLAŞILIR: çağıran değiştirmez (rota `view`'de kopya üzerinde çalışır). Tek uvicorn işçisi (Dockerfile) -> tutarlı.
_MEMO: OrderedDict = OrderedDict()
_MEMO_LOCK = threading.Lock()
_MEMO_MAX = 24


def _stamp(window: str) -> tuple:
    """Pencerenin girdi dosyalarının imzası: defter satırları, ileri panel, marj kaydı, arşiv manifesti, M8 paneli."""
    paths = [os.path.join(FJ.ARCHIVE, 'manifest.json'), PANEL_M8]
    if window == 'forward':
        from marl import forward_panel as FP
        from marl import margin_coverage as MC
        paths += [os.path.join(FJ.LEDGER_DIR, FJ.ROWS), os.path.join(FP.FWD_ROOT, FP.PANEL_FWD), MC.CHECKS_PATH]
    out = []
    for p in paths:
        try:
            st = os.stat(p)
            out.append((p, st.st_mtime_ns, st.st_size))
        except OSError:
            out.append((p, None, None))
    return tuple(out)


def _memo(key: tuple, build):
    with _MEMO_LOCK:
        if key in _MEMO:
            _MEMO.move_to_end(key)
            return _MEMO[key]
    val = build()
    with _MEMO_LOCK:
        _MEMO[key] = val
        while len(_MEMO) > _MEMO_MAX:
            _MEMO.popitem(last=False)
    return val


def memo_clear() -> None:
    with _MEMO_LOCK:
        _MEMO.clear()


def _manifest_sha() -> str:
    with open(os.path.join(FJ.ARCHIVE, 'manifest.json'), 'rb') as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def _test_rows() -> tuple[int, int]:
    p = FJ.manifest()['policies'][0]
    with open(os.path.join(FJ.ARCHIVE, p['arm'], p['seed'], 'fold_eval.json'), encoding='utf-8') as fh:
        return tuple(json.load(fh)['rows']['test'])


def _forward_market():
    from marl import forward_panel as FP
    from marl import margin_coverage as MC
    path = os.path.join(FP.FWD_ROOT, FP.PANEL_FWD)
    arrays = PN.load_npz(path if os.path.exists(path) else FP.PANEL_M8)
    cov = MC.coverage_until(str(arrays['dates'][-1]))
    arrays = FJ.truncate(arrays, cov['until'])
    return arrays, cov['until']


def raw_series(window: str) -> dict:
    """{'dates': [...], 'series': {sid: {'R', 'X', 'value', 'turnover', 'cash_weight'}}} (deger: 100.000 TL'den)."""
    return _memo(('raw', window, _stamp(window)), lambda: _raw_series(window))


def _raw_series(window: str) -> dict:
    if window == 'forward':
        rows = FJ.read_rows()
        if rows.empty:
            return {'dates': [], 'series': {}}
        out = {}
        for sid, g in rows.groupby('sid'):
            g = g.sort_values('row')
            out[sid] = {k: g[k].astype(float).tolist() for k in ('R', 'X', 'value', 'turnover', 'cash_weight')}
            dates = list(g['date'])
        return {'dates': dates, 'series': out}
    if window != 'test2026':
        raise ValueError(f"pencere {WINDOWS}: {window}")
    os.makedirs(CACHE_DIR, exist_ok=True)
    cp = os.path.join(CACHE_DIR, f'test2026_{_manifest_sha()[:12]}.json')
    if os.path.exists(cp):
        with open(cp, encoding='utf-8') as fh:
            return json.load(fh)
    ts, te = _test_rows()
    mk = SL.Market(PN.load_npz(PANEL_M8))
    out, dates = {}, None
    for sid in FJ.strategy_ids():
        _, rows = SL.run(mk, FJ.make_strategy(sid), SL.LedgerState.start(ts, mk.N), te)
        ser = SL.series(rows)
        out[sid] = {k: np.asarray(ser[k], float).tolist() for k in ('R', 'X', 'value', 'turnover', 'cash_weight')}
        dates = ser['date']
    res = {'dates': dates, 'series': out}
    with open(cp + '.tmp', 'w', encoding='utf-8') as fh:
        json.dump(res, fh)
    os.replace(cp + '.tmp', cp)
    return res


def _metrics(s: dict) -> dict:
    R, X, v = (np.asarray(s[k], float) for k in ('R', 'X', 'value'))
    sr = excess_sharpe(R, rf=R - X) if R.size >= 3 else None
    peak = np.maximum.accumulate(np.r_[SL.INITIAL_CAPITAL, v])
    dd = float(np.min(np.r_[SL.INITIAL_CAPITAL, v] / peak - 1)) if v.size else 0.0
    return {'cum_return': float(v[-1] / SL.INITIAL_CAPITAL - 1) if v.size else 0.0,
            'excess_sharpe': sr, 'max_drawdown': dd, 'turnover': float(np.mean(s['turnover'])) if v.size else 0.0,
            'cash': float(np.mean(s['cash_weight'])) if v.size else 1.0}


def view(window: str, keys=DEFAULT_VIEW) -> dict:
    """Secilen kollar (12 tohum ortalamasi +- std) ve kurallar; ozet tablo. Ust duzey kopya: cagiran anahtar ekleyebilir."""
    return dict(_memo(('view', window, tuple(keys), _stamp(window)), lambda: _view(window, keys)))


def _view(window: str, keys) -> dict:
    raw = raw_series(window)
    return _view_from(window, raw['dates'], raw['series'], keys, _m8_members, ARM_LABELS, ARMS)


def _m8_members(key: str, ser: dict) -> list:
    return [s for s in ser if s.startswith(f'policy/{key}/')] if key in ARMS else ([key] if key in ser else [])


def _view_from(window: str, dates: list, ser: dict, keys, members_of, labels: dict, groups) -> dict:
    """Ortak gorunum cekirdegi (M8 `_view` ve M9 `m9_view`): grup = uyelerin ortalamasi +- std, kural tek seri."""
    out = {'window': window, 'dates': dates, 'n_sessions': len(dates), 'lines': {}, 'table': [],
           'cost_bps_roundtrip': SL.COST_BPS_ROUNDTRIP, 'capital': SL.INITIAL_CAPITAL}
    if not dates:
        return out
    for key in keys:
        sids = members_of(key, ser)
        if not sids:
            continue
        V = np.array([ser[s]['value'] for s in sids])
        m = [_metrics(ser[s]) for s in sids]
        line = {'label': labels.get(key, key), 'n': len(sids), 'mean': V.mean(axis=0).tolist(),
                'std': (V.std(axis=0, ddof=1) if len(sids) > 1 else np.zeros(V.shape[1])).tolist()}
        if 'rule/ew' in ser:    # esli fark (ayni gunler): tohum basina deger - 1/N degeri; yalniz goruntu, okumaya girmez
            D = V - np.asarray(ser['rule/ew']['value'], float)[None, :]
            line['diff_ew'] = {'mean': D.mean(axis=0).tolist(),
                               'std': (D.std(axis=0, ddof=1) if len(sids) > 1 else np.zeros(D.shape[1])).tolist()}
        out['lines'][key] = line
        row = {'key': key, 'label': line['label'], 'n': len(sids)}
        for f in ('cum_return', 'excess_sharpe', 'max_drawdown', 'turnover', 'cash'):
            vals = np.array([x[f] if x[f] is not None else np.nan for x in m], float)
            row[f] = float(np.nanmean(vals)) if np.isfinite(vals).any() else None
            row[f + '_std'] = float(np.nanstd(vals, ddof=1)) if len(sids) > 1 and np.isfinite(vals).sum() > 1 else None
        row['n_undefined_sharpe'] = int(sum(x['excess_sharpe'] is None for x in m))
        if key in groups:   # tohum dagilimi (plan §3.13): ortalama +- std'nin arkasindaki tek tek sonuclar
            row['members'] = [{'sid': s, 'seed': s.rsplit('/', 1)[-1], 'cum_return': x['cum_return'],
                               'excess_sharpe': x['excess_sharpe']} for s, x in zip(sids, m)]
        out['table'].append(row)
    return out


def daily_book(rows: list, symbols, capital: float) -> dict:
    """Tam sayi defterinin gun gun dokumu (plan §3.13; pano 'Gun ozeti' ve 'Portfoyumde ne var').

    `rows`: `sim_ledger.run` tam sayi modu satirlari (`holdings`, `cash`, `value`, `rf`, `fills`, `p_close`). Baslangic
    durumu: tum sermaye nakit. Ortalama maliyet komisyon HARIC hareketli ortalama (alista guncellenir, satista degismez,
    adet 0'a inince sifirlanir); gerceklesen K/Z = (satis fiyati - ort. maliyet) x adet, birikimli. Hisse katkisi
    = gun sonu pozisyon degeri - onceki gun sonu pozisyon degeri - pozisyona giren net nakit (komisyon haric).
    Ozdeslik (test): sum(katki) + nakit faizi - komisyon = deger_t - deger_{t-1}. Hesap defteri degistirmez.
    """
    n = len(symbols)
    h_prev, mark_prev = np.zeros(n, dtype=np.int64), np.zeros(n)
    cash_prev = float(capital)
    avg, real = np.zeros(n), np.zeros(n)
    out = {k: [] for k in ('dates', 'value', 'cash', 'lots', 'mark', 'avg_cost', 'realized', 'contrib',
                           'cash_interest', 'commission', 'trades')}
    for r in rows:
        h = np.asarray(r['holdings'], dtype=np.int64)
        mark = np.asarray(r['p_close'], dtype=np.float64)
        flow, comm, trades = np.zeros(n), 0.0, []
        for f in r['fills']:
            i, q, p = f['i'], f['shares'], f['price']
            if f['action'] == 'BUY':
                before = int(h[i]) - q          # h gun sonu adedi; simgede gunde tek karar
                avg[i] = (avg[i] * before + q * p) / (before + q)
                flow[i] += q * p
            else:
                real[i] += (p - avg[i]) * q
                flow[i] -= q * p
                if h[i] == 0:
                    avg[i] = 0.0
            comm += f['commission']
            trades.append({'symbol': symbols[i], 'action': f['action'], 'shares': q, 'price': p,
                           'amount': q * p, 'commission': f['commission']})
        interest = cash_prev * float(r['rf'])
        contrib = h * mark - h_prev * mark_prev - flow
        out['dates'].append(str(r['date']))
        out['value'].append(float(r['value']))
        out['cash'].append(float(r['cash']))
        out['lots'].append([int(x) for x in h])
        out['mark'].append([float(x) for x in mark])
        out['avg_cost'].append([float(x) for x in avg])
        out['realized'].append([float(x) for x in real])
        out['contrib'].append([float(x) for x in contrib])
        out['cash_interest'].append(interest)
        out['commission'].append(comm)
        out['trades'].append(sorted(trades, key=lambda x: -x['amount']))
        h_prev, mark_prev, cash_prev = h, mark, float(r['cash'])
    out['symbols'] = list(symbols)
    out['capital'] = float(capital)
    return out


def product(sid: str, capital: float, window: str = 'forward') -> dict:
    """Urun portfoyu: secilen strateji tam sayi lotla (kullanici sermayesi) ve kesirli es; fark (K-F11-2).
    Sonuc girdi dosyalari degismedikce onbellekten (paylasilan sozluk; cagiran degistirmez)."""
    if capital <= 0:
        raise ValueError('sermaye pozitif olmali')
    if sid not in FJ.strategy_ids():
        raise ValueError(f'bilinmeyen strateji: {sid}')
    return _memo(('product', sid, float(capital), window, _stamp(window)), lambda: _product(sid, capital, window))


def _product(sid: str, capital: float, window: str) -> dict:
    if window == 'forward':
        arrays, until = _forward_market()
        r0 = FJ.start_row(arrays['dates'])
        if r0 is None:
            return {'sid': sid, 'window': window, 'dates': [], 'note': f'ileri veri {FJ.FORWARD_START} itibariyle'}
        mk = SL.Market(arrays, verified_until=until)
        te = len(arrays['dates']) - 1
    else:
        r0, te = _test_rows()
        mk = SL.Market(PN.load_npz(PANEL_M8))
    if te <= r0:
        return {'sid': sid, 'window': window, 'dates': []}
    return _product_book(mk, r0, te, lambda: FJ.make_strategy(sid), sid, ARM_LABELS.get(sid, sid), capital, window)


def _product_book(mk, r0: int, te: int, make, sid: str, label: str, capital: float, window: str) -> dict:
    """Ortak urun portfoyu cekirdegi (M8 `_product`, M9 `m9_product`): tam sayi lot + kesirli es, lot tablosu, defter."""
    _, fr = SL.run(mk, make(), SL.LedgerState.start(r0, mk.N, capital), te)
    _, it = SL.run(mk, make(), SL.LedgerState.start(r0, mk.N, capital, integer=True), te)
    vf, vi = np.array([r['value'] for r in fr]), np.array([r['value'] for r in it])
    dR = np.array([a['R'] - b['R'] for a, b in zip(it, fr)])
    # Lot tablosu: son gun kapanisinda eldeki adet (1 lot = 1 pay), kapanis fiyati, piyasa degeri, agirlik; kesirli
    # defterin ayni gunku agirligi ve son gunku alim/satim (adet farki). Fiyatlar yfinance duzeltilmis kapanis.
    h_last = np.asarray(it[-1]['holdings'], dtype=np.int64)
    h_prev = np.asarray(it[-2]['holdings'], dtype=np.int64) if len(it) > 1 else np.zeros_like(h_last)
    close = np.asarray(mk.px['close'][te], dtype=np.float64)
    w_int, w_frac = np.asarray(it[-1]['w'][1:]), np.asarray(fr[-1]['w'][1:])
    holdings = [{'symbol': s.replace('.IS', ''), 'lots': int(h_last[i]), 'close': float(close[i]),
                 'market_value': float(h_last[i] * close[i]), 'weight': float(w_int[i]), 'weight_frac': float(w_frac[i]),
                 'traded_lots': int(h_last[i] - h_prev[i])}
                for i, s in enumerate(mk.symbols) if h_last[i] != 0 or h_prev[i] != 0 or w_frac[i] > 1e-4]
    holdings.sort(key=lambda x: -x['market_value'])
    return {'sid': sid, 'label': label, 'window': window, 'capital': capital,
            'dates': [r['date'] for r in fr], 'value_fractional': vf.tolist(), 'value_integer': vi.tolist(),
            'final_diff_pct': float(vi[-1] / vf[-1] - 1), 'tracking_error_ann': float(dR.std(ddof=1) * np.sqrt(252))
            if dR.size > 1 else 0.0, 'mean_weight_gap': float(np.mean([r['weight_gap'] for r in it])),
            'n_orders': int(sum(r['n_orders'] for r in it)), 'last_cash_integer': float(it[-1]['cash_weight']),
            'last_weights_integer': {s: float(w) for s, w in zip(mk.symbols, it[-1]['w'][1:]) if w > 1e-9},
            'holdings_date': str(it[-1]['date']), 'holdings': holdings, 'cash_integer_tl': float(it[-1]['cash']),
            'cash_weight_frac': float(fr[-1]['w'][0]),
            'book': daily_book(it, [s.replace('.IS', '') for s in mk.symbols], capital)}


# ── Faz 12 D2: ikinci simulasyon (M9) ─────────────────────────────────────────
M9_LABELS = {'ensemble/m9': 'M9 topluluk (4 eğitimin ortalaması)', 'policy/m9': 'M9 tek eğitim',
             'smooth/m9': 'M9 tek eğitim, yumuşatılmış', 'static/m9': 'Sabit portföy (topluluğun ortalama ağırlığı)',
             'ensemble/untrained': 'Eğitimsiz topluluk (kontrol)', 'policy/untrained': 'Eğitimsiz tek politika (kontrol)',
             # M9-bos: M9-uye ile ayni yapilandirma, yalniz tohum farkli (on kayit §2; gurultu tabani, negatif kontrol degil)
             'ensemble/m9null': 'Kontrol topluluğu (M9-boş: aynı yapılandırma, farklı tohum)',
             'policy/m9null': 'Kontrol tek eğitim (M9-boş)',
             **{k: v for k, v in ARM_LABELS.items() if k.startswith('rule/')}}
# M8-son-nokta stratejileri yalniz M8'in ileri okumasindan sonra (on kayit §4, Fable G-F K3)
M9_LABELS_AFTER_M8 = {'ensemble/m8final': 'M8 son nokta topluluğu', 'policy/m8final': 'M8 son nokta tek eğitim',
                      'smooth/m8final': 'M8 son nokta tek eğitim, yumuşatılmış'}
M9_DEFAULT_VIEW = ('ensemble/m9', 'rule/ew', 'rule/minvar')
M8_FORWARD_READING = os.path.join('docs', 'development', 'measurements', 'phase11-forward', 'forward_reading.json')
_M9_UNIT = {'ensemble': ('g', 'grup'), 'static': ('g', 'grup'), 'policy': ('s', 'tohum'), 'smooth': ('s', 'tohum')}
# Tek egitim satirlarinin Sharpe'i M8 ileri okumasina kadar YOK (plan §9.2.13 K3, kullanici karari K-F12-10; on kayit §4
# ara bakis sirasi): topluluk ile uyelerinin Sharpe ortalamasi yan yana K1'in T'sini verir. Getiri ve diger alanlar kalir.
M9_SHARPE_HIDDEN_KINDS = ('policy', 'smooth')


def m8_read() -> bool:
    """M8'in ileri okumasi yapildi mi: okuma dosyasi var VE tam pencereyle yazilmis (`window.n_sessions` = M8 okuma seansi,
    126). Bos, taslak ya da bozuk dosya kilidi acmaz; kapali yonde hata verir (Fable D2 uygunluk okumasi N1)."""
    from marl import generations as G
    try:
        with open(M8_FORWARD_READING, encoding='utf-8') as fh:
            w = json.load(fh).get('window') or {}
    except (OSError, ValueError, AttributeError):
        return False
    return w.get('n_sessions') == G.M8.read_sessions


def m9_labels() -> dict:
    return {**M9_LABELS, **(M9_LABELS_AFTER_M8 if m8_read() else {})}


def m9_keys() -> list:
    """Gorunum anahtarlari: gruplar (sid oneki) ve kurallar; m8final yalniz M8 okumasindan sonra."""
    return list(m9_labels())


def m9_visible(sid: str) -> bool:
    return m8_read() or '/m8final/' not in sid


def m9_strategy_ids() -> list:
    from marl import forward_m9 as FM9
    return [s for s in FM9.strategy_ids() if m9_visible(s)]


def m9_label(sid: str) -> str:
    """Tek strateji etiketi: grup etiketi + grup / tohum (ör. 'M9 topluluk ... · grup 201–204')."""
    from marl import forward_m9 as FM9
    labels = m9_labels()
    if sid in labels:
        return labels[sid]
    kind, arm, rest = (sid.split('/') + ['', ''])[:3]
    base = labels.get(f'{kind}/{arm}', sid)
    if kind in ('ensemble', 'static'):
        g = next((g for g in FM9.GROUPS.get(arm, ()) if f'g{g[0]}' == rest), None)
        return f"{base} · grup {g[0]}–{g[-1]}" if g else f"{base} · {rest}"
    return f"{base} · tohum {rest[1:]}" if rest.startswith('s') else base


def _m9_stamp() -> tuple:
    from marl import forward_m9 as FM9
    from marl import forward_panel as FP
    from marl import margin_coverage as MC
    paths = [os.path.join(FM9.LEDGER_DIR, FJ.ROWS), os.path.join(FM9.LEDGER_DIR, FJ.STATE),
             os.path.join(FM9.ARCHIVE_M9, 'manifest.json'), os.path.join(FM9.ARCHIVE_M8F, 'manifest.json'),
             os.path.join(FP.FWD_ROOT, FP.PANEL_FWD), MC.CHECKS_PATH, M8_FORWARD_READING]
    out = []
    for p in paths:
        try:
            st = os.stat(p)
            out.append((p, st.st_mtime_ns, st.st_size))
        except OSError:
            out.append((p, None, None))
    return tuple(out)


def m9_raw_series() -> dict:
    """M9 ileri defterinin gorunur stratejileri: {'dates', 'series': {sid: {R, X, value, turnover, cash_weight}}}."""
    return _memo(('m9raw', _m9_stamp()), _m9_raw_series)


def _m9_raw_series() -> dict:
    from marl import forward_m9 as FM9
    rows = FJ.read_rows(FM9.LEDGER_DIR)
    if rows.empty:
        return {'dates': [], 'series': {}}
    out, dates = {}, []
    for sid, g in rows.groupby('sid'):
        if not m9_visible(sid):
            continue
        g = g.sort_values('row')
        out[sid] = {k: g[k].astype(float).tolist() for k in ('R', 'X', 'value', 'turnover', 'cash_weight')}
        dates = list(g['date'])
    return {'dates': dates, 'series': out}


def _m9_members(key: str, ser: dict) -> list:
    if key.startswith('rule/'):
        return [key] if key in ser else []
    return [s for s in ser if s.startswith(f'{key}/')]


def m9_view(keys=M9_DEFAULT_VIEW) -> dict:
    """M9 gruplari (uyelerin ortalamasi +- std; topluluk 3 grup, tek egitim 12 tohum) ve kurallar; ayni pencere,
    ayni maliyet. Ust duzey kopya: cagiran anahtar ekleyebilir."""
    keys = tuple(keys)
    bad = set(keys) - set(m9_keys())
    if bad:
        raise ValueError(f'bilinmeyen strateji: {sorted(bad)}')
    return dict(_memo(('m9view', keys, _m9_stamp()), lambda: _m9_view(keys)))


def _m9_view(keys) -> dict:
    raw = m9_raw_series()
    groups = tuple(k for k in m9_keys() if not k.startswith('rule/'))
    out = _view_from('forward', raw['dates'], raw['series'], keys, _m9_members, m9_labels(), groups)
    for row in out['table']:        # uye etiketi: topluluk ve sabit portfoy grup, digerleri tohum
        for mem in row.get('members') or []:
            kind = mem['sid'].split('/')[0]
            mem['unit'] = _M9_UNIT.get(kind, ('', ''))[1]
    out['generation'] = 'm9'
    out['sharpe_hidden'] = [] if m8_read() else _hide_member_sharpe(out['table'])
    return out


def _hide_member_sharpe(table: list) -> list:
    """Tek egitim satirlarinda (M9_SHARPE_HIDDEN_KINDS) satir ve uye Sharpe'ini siler; gizlenen anahtarlari dondurur."""
    hidden = []
    for row in table:
        if row['key'].split('/')[0] in M9_SHARPE_HIDDEN_KINDS:
            row['excess_sharpe'] = row['excess_sharpe_std'] = None
            for mem in row.get('members') or []:
                mem['excess_sharpe'] = None
            hidden.append(row['key'])
    return hidden


def m9_product(sid: str, capital: float) -> dict:
    """M9 urun portfoyu: secilen gorunur M9 stratejisi tam sayi lotla (kullanici sermayesi) ve kesirli es. Urun
    portfoyu (on kayit K-F4-2: `ensemble/m9/g201`) arastirma deposuna yazilmaz; bu gorunum de kayit tutmaz."""
    if capital <= 0:
        raise ValueError('sermaye pozitif olmali')
    if sid not in m9_strategy_ids():
        raise ValueError(f'bilinmeyen strateji: {sid}')
    return _memo(('m9product', sid, float(capital), _m9_stamp()), lambda: _m9_product(sid, capital))


def _m9_product(sid: str, capital: float) -> dict:
    from marl import forward_m9 as FM9
    arrays, until, _ = FM9.forward_market()
    r0 = FJ.start_row(arrays['dates'], FM9.FORWARD_START)
    base = {'sid': sid, 'label': m9_label(sid), 'window': 'forward', 'generation': 'm9', 'dates': []}
    if r0 is None:
        return {**base, 'note': f'ileri veri {FM9.FORWARD_START} itibariyle'}
    mk = SL.Market(arrays, verified_until=until)
    te = len(arrays['dates']) - 1
    if te <= r0:
        return base
    out = _product_book(mk, r0, te, lambda: FM9.make_strategy(sid), sid, m9_label(sid), capital, 'forward')
    out['generation'] = 'm9'
    return out
