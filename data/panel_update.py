"""Ortak BIST panelinin guncelleme kurallari (Faz 12 C2 + P8). Saf islevler: ag ve dosya yok; yazan `DataFetcher`.

`data/bist/raw_stock_data.csv` ve `stock_data_with_indicators.csv` herkesin okudugu tek kopyadir (RL, tahmin, gunluk
karar, sonraki MARL neslinin paneli: scripts/marl/prepare_panel_m2.py). Kurallar:
  1. Yazma dosyayi DARALTAMAZ: hisse dusuren, gecmisi kisaltan ya da son gunu geri alan yazma reddedilir
     (`losses` -> `PanelShrinkError`). Bilerek daraltmak isteyen dosyayi elle tasir.
  2. Artimli guncelleme HISSE BAZINDADIR: her hisse kendi son gecerli gununden devam eder; dosyada olmayan hisse
     panelin basindan cekilir (`plan_incremental`). Cekim dosyayla birkac seans ortusur: ortusen kapanislar farkliysa
     kaynak temettu/bolunme icin gecmisi yeniden olceklemistir ve hissenin serisi bastan iner (`same_base`).
  3. Tam indirmede yalniz tam gelen hissenin serisi degisir; istenmeyen, cekilemeyen ya da kisa gelen hissenin eski
     satirlari kalir ve raporlanir (`merge_full`). Bir hissenin serisi hep TEK indirmeden gelir (fiyat olcegi karismaz).
"""

from __future__ import annotations

from datetime import date, timedelta

import pandas as pd

from data.bist30_symbols import BIST30_SYMBOLS
from data.integrity import RL_DATA_START, DataIntegrityError, prepare_rl_panel

PANEL_FILES = ('raw_stock_data.csv', 'stock_data_with_indicators.csv')

# Tam indirmenin en gec baslangici: RL penceresi (RL_DATA_START, 2013-06-01) + oncesindeki 252 seanslik olcek baglami
# (K25 b, integrity.rl_context_before) + gosterge isinmasi.
BIST_FETCH_START = '2012-01-01'

START_TOLERANCE_DAYS = 10   # ilk gunlerdeki gecersiz fiyat satirlari temizlikte dusebilir
# Artimli cekimin dosyayla ortustugu takvim gunu (en az bir seans; bayram haftasi dahil). Olcum 2026-12-19, 30 hisse:
# taban ayniyken en buyuk fark 5,5e-8, degismisken en kucuk kayma 1,3e-3 (ASELS) -> esik ikisinin arasinda.
OVERLAP_DAYS = 20
BASE_TOLERANCE = 1e-5
GAP_WARN = 5                # ardisik eksik seans: uyari
GAP_BLOCK = 60              # ardisik eksik seans: hazir degil. Kabul edilmis panelin en uzunu 36 (PGSUS, 2013-06/07)


class PanelShrinkError(ValueError):
    """Yazma, dosyadaki veriyi azaltirdi; dosya degistirilmedi."""


def _naive(values) -> pd.DatetimeIndex:
    d = pd.DatetimeIndex(pd.to_datetime(values))
    return (d.tz_localize(None) if d.tz is not None else d).normalize()


def coverage(df: pd.DataFrame) -> pd.DataFrame:
    """Hisse basina ilk/son gun ve satir sayisi. `close` varsa yalniz gecerli kapanislar sayilir: taslak satir
    (kapanisi NaN) son gunu ilerletirse o seansin gercek verisi bir daha cekilmez."""
    sym = df.index.get_level_values('symbol') if 'symbol' in df.index.names else df['symbol']
    day = df.index.get_level_values('date') if 'date' in df.index.names else df['date']
    x = pd.DataFrame({'symbol': list(sym), 'date': _naive(day)})
    if 'close' in df.columns:
        close = pd.to_numeric(pd.Series(df['close'].to_numpy()), errors='coerce')
        x = x[(close > 0).to_numpy()]
    return x.groupby('symbol', sort=False)['date'].agg(first='min', last='max', rows='count')


def shorter(old: pd.Series, new: pd.Series) -> str | None:
    """Yeni seri eskisini kapsamiyorsa nedeni."""
    if new['first'] > old['first'] + timedelta(days=START_TOLERANCE_DAYS):
        return f"{new['first'].date()} tarihinden basliyor (dosyada {old['first'].date()})"
    if new['last'] < old['last']:
        return f"{new['last'].date()} tarihinde bitiyor (dosyada {old['last'].date()})"
    return None


def losses(old: pd.DataFrame, new: pd.DataFrame) -> list[str]:
    """`old` kapsamindan `new` kapsamina gecince kaybolanlar (bos liste = daralma yok)."""
    out = []
    for sym, row in old.iterrows():
        reason = 'dosyadan dusuyor' if sym not in new.index else shorter(row, new.loc[sym])
        if reason:
            out.append(f"{sym} {reason}")
    return out


def _weekdays(start: date, end: date) -> int:
    """[start, end) araligindaki hafta ici gun sayisi (cekimde `end` haric)."""
    return sum((start + timedelta(days=i)).weekday() < 5 for i in range(max(0, (end - start).days)))


def plan_incremental(cov: pd.DataFrame, symbols: list[str], today: date) -> tuple[dict[str, list[str]], list[str]]:
    """(cekilecekler {baslangic: hisseler}, zaten guncel olanlar)."""
    head = min(cov['first'].min().date(), date.fromisoformat(BIST_FETCH_START)) if len(cov) else \
        date.fromisoformat(BIST_FETCH_START)
    groups: dict[str, list[str]] = {}
    current = []
    for sym in symbols:
        start = cov.loc[sym, 'last'].date() + timedelta(days=1) if sym in cov.index else head
        if _weekdays(start, today):
            groups.setdefault(start.isoformat(), []).append(sym)
        else:
            current.append(sym)
    return groups, current


def same_base(old: pd.Series, new: pd.Series) -> bool:
    """Ortusen gunlerde iki kapanis serisi ayni fiyat tabaninda mi? Ortak gun yoksa False (dogrulanamadi).

    Ortanca kullanilir: kaynagin tek bir gunu duzeltmesi taban degisikligi sayilmaz.
    """
    ratio = (new / old).dropna()
    return bool(len(ratio)) and abs(float(ratio.median()) - 1.0) <= BASE_TOLERANCE


def merge_full(existing: pd.DataFrame | None, fetched: pd.DataFrame, requested: list[str]
               ) -> tuple[pd.DataFrame, list[str], dict[str, str]]:
    """Tam indirmeyi dosyayla birlestirir: (panel, yenilenen hisseler, eskisi korunanlar {hisse: neden})."""
    new_cov = coverage(fetched)
    old_cov = coverage(existing) if existing is not None and len(existing) else new_cov.iloc[:0]
    kept = {}
    for sym, row in old_cov.iterrows():
        if sym not in requested:
            kept[sym] = 'istenmedi'
        elif sym not in new_cov.index:
            kept[sym] = 'indirilemedi'
        elif shorter(row, new_cov.loc[sym]):
            kept[sym] = 'yeni seri ' + shorter(row, new_cov.loc[sym])
    updated = [s for s in new_cov.index if s not in kept]
    if not kept:
        return fetched, updated, kept
    parts = {s: fetched.xs(s, level='symbol') for s in updated}
    parts.update({s: existing.xs(s, level='symbol') for s in kept})
    # Panel sirasi ortam eyleminin sirasidir: evren sirasi, sonra evren disi hisseler
    rank = {s: i for i, s in enumerate(BIST30_SYMBOLS)}
    order = sorted(parts, key=lambda s: rank.get(s, len(rank)))
    merged = pd.concat([parts[s] for s in order], keys=order, names=['symbol', 'date'])
    return merged[[c for c in fetched.columns]], updated, kept


def lagging(cov: pd.DataFrame) -> dict[str, str]:
    """Panelin son gununden geride kalan hisseler {hisse: son gun}."""
    if not len(cov):
        return {}
    end = cov['last'].max()
    return {s: str(r['last'].date()) for s, r in cov.iterrows() if r['last'] < end}


def readiness(df: pd.DataFrame, universe: list[str] | None = None, start: str = RL_DATA_START) -> dict:
    """"Bu panel RL/MARL egitimine hazir mi?": {'ready', 'problems', 'warnings', ...}. Paneli degistirmez.

    Egitimin gercek kapisi `prepare_rl_panel`'dir (pencerede fiyat artefakti varsa durur); burada ayni tarama kosar ve
    ona kapsam denetimleri eklenir: evren tam mi, herkes pencere basindan once basliyor mu, ayni gunde bitiyor mu,
    ortada uzun bosluk var mi.
    """
    universe = list(universe or BIST30_SYMBOLS)
    cov = coverage(df)
    t0 = pd.Timestamp(start)
    names = lambda xs: ', '.join(str(x).replace('.IS', '') for x in xs)   # noqa: E731
    problems, warnings = [], []

    missing = [s for s in universe if s not in cov.index]
    if missing:
        problems.append(f"{len(missing)} hisse dosyada yok: {names(missing)}")
    have = cov.loc[[s for s in universe if s in cov.index]]
    late = have[have['first'] > t0]
    if len(late):
        problems.append(f"{len(late)} hisse {start} tarihinden sonra başlıyor "
                        f"(en geç {late['first'].max().date()}): {names(late.index)}")
    behind = lagging(have)
    if behind:
        problems.append(f"{len(behind)} hisse panelin son gününden geride "
                        f"(en eski {min(behind.values())}): {names(behind)}")

    sym = df.index.get_level_values('symbol')
    day = _naive(df.index.get_level_values('date'))
    counts = pd.Series(day).groupby(day).size()
    calendar = counts.index[(counts >= max(2, len(have) / 2)) & (counts.index >= t0)]
    long_gaps, short_gaps = {}, {}
    for s, row in have.iterrows():
        sessions = calendar[(calendar >= row['first']) & (calendar <= row['last'])]
        absent = pd.Series(~sessions.isin(day[sym == s]))
        run = int(absent.groupby((~absent).cumsum()).sum().max()) if len(absent) else 0
        if run > GAP_WARN:
            (long_gaps if run > GAP_BLOCK else short_gaps)[s] = run
    text = lambda g: ', '.join(f"{names([s])} ({n} seans)" for s, n in g.items())   # noqa: E731
    if long_gaps:
        problems.append(f"uzun boşluk: {text(long_gaps)}")
    if short_gaps:
        warnings.append(f"kısa boşluk: {text(short_gaps)}")

    try:
        prepare_rl_panel(df, start=start)
    except DataIntegrityError as exc:
        problems.append(f"fiyat denetimi geçmedi: {str(exc)[:300]}")
    return {'ready': not problems, 'problems': problems, 'warnings': warnings, 'window_start': start,
            'symbols': int(len(have)), 'expected_symbols': len(universe)}
