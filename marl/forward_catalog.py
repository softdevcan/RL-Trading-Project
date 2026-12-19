"""Faz 12 B2: standart kullanicinin strateji vitrini (B3 belgesi §2 madde 4, §3.1). Salt okuma; defter hesabi degistirmez.

Nesil basina SABIT sirada bir ogrenen strateji ve dort kural portfoyu. Siralama ya da "en iyi" yoktur. Yukte egitim
uyesi, tohum ya da kol anahtari YOKTUR: disariya yalniz katalog kimligi (`m9/ogrenen`) cikar, defter kimligi (`sid`)
sunucuda kalir (`resolve`). Boylece tek egitim serilerinden hesaplanabilecek Sharpe (K-F12-10) bu yoldan alinamaz.

  M8 ogrenen: K-F11-1'in varsayilan kolu, kolun ilk egitimi (K-F12-13; secim kurali ileri test basladiktan sonra yaziya
              gecti, beyan edilir). Yaninda islem gormeyen basvuru cizgisi: 12 egitimin ortalamasi.
  M9 ogrenen: on kayitli urun portfoyu (K-F4-2), dort egitimin hedef ortalamasi.

Guncellik (`freshness`) gunluk isin ayrintisini vermez: yalniz son basarili guncellemenin gunu ve durumu.
"""
from __future__ import annotations

import json
import os
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

import numpy as np

from marl import forward_job as FJ
from marl import forward_m9 as FM9
from marl import forward_views as V
from marl import generations as G

TRT = ZoneInfo('Europe/Istanbul')
MIN_SHARPE_SESSIONS = 20               # daha kisa pencerede yillik Sharpe gurultudur (B3 §3.1); yukte None
RULES = ('ew', 'bh', 'minvar', 'hrp')  # sabit sira
M8_ARM, M8_SEED = 'M-none', 's201'
_SIDS = {
    'm8': {'ogrenen': f'policy/{M8_ARM}/{M8_SEED}', **{k: f'rule/{k}' for k in RULES}},
    'm9': {'ogrenen': FM9.PRODUCT_SID, **{k: f'rule/{k}' for k in RULES}},
}
TITLES = {'m8': 'M8', 'm9': 'M9'}
LEARNED = {'m8': ('Öğrenen strateji (M8)', 'Her hisseye ayrı bir ajanın karar verdiği yapay zekâ modeli; tek bir eğitim.'),
           'm9': ('Öğrenen strateji (M9)', 'Aynı yapay zekâ modelinin dört ayrı eğitiminin ortak portföyü.')}

OK_STATUS = ('yazildi', 'degisiklik_yok')
RUN_HOUR, DUE_HOUR = 19, 21            # is 19:00 TRT'den sonra calisir; 21:00'e kadar gelmeyen gun gecikmis sayilir


def resolve(catalog_id: str) -> tuple[str, str]:
    """Katalog kimligi -> (nesil, defter kimligi). Beyaz liste disi her sey ValueError (istemciden `sid` kabul edilmez)."""
    gen, _, key = str(catalog_id).partition('/')
    sid = _SIDS.get(gen, {}).get(key)
    if sid is None:
        raise ValueError(f'katalogda boyle bir strateji yok: {catalog_id}')
    return gen, sid


def label(catalog_id: str) -> str:
    """Katalogdaki ad (ör. portfoy basliginda); `sid` icermez."""
    gen, _, key = str(catalog_id).partition('/')
    return LEARNED[gen][0] if key == 'ogrenen' else V.ARM_LABELS[f'rule/{key}']


# --- guncellik ---------------------------------------------------------------------------------------------------------
def _last_weekday(now: datetime, hour: int) -> date:
    """`hour`:00 TRT'si gecmis en son hafta ici gun."""
    now = now.astimezone(TRT)
    d = now.date() if now.time() >= time(hour) else now.date() - timedelta(days=1)
    while d.weekday() >= 5:
        d -= timedelta(days=1)
    return d


def _entry_time(e: dict) -> datetime | None:
    try:
        t = datetime.fromisoformat(e.get('as_of') or e.get('finished'))
    except (TypeError, ValueError):
        return None
    return t.astimezone(TRT)           # saat dilimsiz damga yazanin yerel saatidir (marl_forward.to_trt ile ayni)


def last_success(log_path: str, alerts=lambda e, at: []) -> datetime | None:
    """Gunlukte uyarisiz biten son calisma. `alerts(kayit, an)` bos degilse (ör. marj denetimi doldu) basari sayilmaz."""
    if not os.path.exists(log_path):
        return None
    best = None
    with open(log_path, encoding='utf-8') as fh:
        for line in fh:
            if '"ledger"' not in line:
                continue
            e = json.loads(line)
            at = _entry_time(e) if e.get('kind') == 'ledger' and e.get('status') in OK_STATUS else None
            if at is not None and not alerts(e, at):
                best = at
    return best


def freshness(now: datetime | None = None, logs: dict | None = None) -> dict:
    """{'last_update': 'YYYY-MM-DD', 'state': 'guncel' | 'gecikti' | 'durdu' | 'yok'}; birden fazla nesil varsa en eskisi.
    M9, ilk yurutme gununun aksamina kadar hesaba katilmaz."""
    now = now or datetime.now(TRT)
    due = _last_weekday(now, DUE_HOUR)
    logs = logs or {g.name: g.log_path for g in G.ALL}
    times = [last_success(logs['m8'], FJ.run_alerts)]
    if due >= date.fromisoformat(G.M9.forward_start):
        times.append(last_success(logs['m9'], lambda e, at: FM9.alerts(e)))
    if any(t is None for t in times):
        return {'last_update': None, 'state': 'yok'}
    t = min(times)
    covered, lag = _last_weekday(t, RUN_HOUR), 0
    d = covered
    while d < due:
        d += timedelta(days=1)
        lag += d.weekday() < 5
    return {'last_update': covered.isoformat(), 'state': 'guncel' if lag == 0 else 'gecikti' if lag == 1 else 'durdu'}


# --- katalog -------------------------------------------------------------------------------------------------------------
def _strategy(gen: str, key: str, series: dict | None, n: int) -> dict:
    name, text = label(f'{gen}/{key}'), LEARNED[gen][1] if key == 'ogrenen' else ''
    out = {'id': f'{gen}/{key}', 'label': name, 'description': text, 'kind': 'ogrenen' if key == 'ogrenen' else 'kural',
           'cum_return': None, 'excess_sharpe': None, 'max_drawdown': None, 'turnover': None, 'value': []}
    if series:
        m = V._metrics(series)
        out.update({k: m[k] for k in ('cum_return', 'max_drawdown', 'turnover')}, value=list(series['value']))
        if n >= MIN_SHARPE_SESSIONS:
            out['excess_sharpe'] = m['excess_sharpe']
    return out


def _generation(gen: G.Generation) -> dict:
    """Diskteki defterden yuk; arsiv bu sunucuda yoksa strateji listesi bos."""
    ok = all(os.path.exists(os.path.join(d, 'manifest.json')) for d in gen.archives)
    raw = (V.raw_series('forward') if gen is G.M8 else V.m9_raw_series()) if ok else {'dates': [], 'series': {}}
    return payload(gen, ok, raw)


def payload(gen: G.Generation, ok: bool, raw: dict) -> dict:
    """Saf: ham seriler ({'dates', 'series': {sid: ...}}) -> disariya cikan yuk. `sid` buradan oteye gecmez."""
    dates, ser = raw['dates'], raw['series']
    out = {'id': gen.name, 'label': TITLES[gen.name], 'available': ok, 'forward_start': gen.forward_start,
           'read_sessions': gen.read_sessions, 'n_sessions': len(dates), 'last_date': dates[-1] if dates else None,
           'dates': dates, 'capital': V.SL.INITIAL_CAPITAL, 'cost_bps_roundtrip': V.SL.COST_BPS_ROUNDTRIP,
           'strategies': [_strategy(gen.name, k, ser.get(s), len(dates)) for k, s in _SIDS[gen.name].items()] if ok else [],
           'reference': None}
    if gen is G.M8 and dates:          # islem gormeyen basvuru cizgisi (B3 §3.1)
        runs = [s['value'] for sid, s in ser.items() if sid.startswith(f'policy/{M8_ARM}/')]
        out['reference'] = {'label': f'{len(runs)} eğitimin ortalaması (işlem görmez)',
                            'value': np.mean(runs, axis=0).tolist()}
    return out


def catalog(now: datetime | None = None) -> dict:
    return {'freshness': freshness(now), 'min_sharpe_sessions': MIN_SHARPE_SESSIONS,
            'generations': [_generation(g) for g in G.ALL]}
