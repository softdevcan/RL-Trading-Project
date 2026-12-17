"""Faz 12 D2: M9 ileri defteri, ikinci simulasyon (on kayit `docs/development/phase-12-m9-prereg.md` v1.0 §2, §4; plan
`phase-12-plan.md` §4 D2). ANA venv.

Gunluk is (`forward_job.run_daily`) M8'i bitirip M8 gunlugune yazdiktan SONRA `run()`'i cagirir: ayni kilit, ayni tek
yazar bekcisi. Buradaki her hata burada yakalanir ve M9 gunlugune yazilir; M8'in deposu, gunlugu ve durumu degismez
(hata yalitimi). `run()` kendi kilidini almaz: yalniz `run_daily` (kilit altinda) ve testler cagirir.

Sira: M8 ileri paneli (SALT okuma; ikinci cekim yok, ayni marj kapsami) -> ilk yurutme gunu (2027-01-04) panelde yoksa
'baslamadi' (depo kurulmaz) -> iki arsiv on kayitli listeye karsi dogrulanir (`archives.json`: politika listesi ve
manifest SHA'lari; `verify_archive` dosya ve parametre ozetleri) -> 91 strateji `forward_job.advance` ile (bosluk
doldurma, idempotent, cokme kurtarma M8 ile AYNI kod) -> gunluk kaydi.

Defter sozlesmesi (okuma `scripts/marl/analyze_forward_m9.py`; test o betigin butunluk denetimleriyle sinar):
  ledger/{state.json, rows.csv}: M8 satir sutunlari + `eff_n` (yurutulen agirligin etkin hisse sayisi,
    `f0_lib.weight_metrics` tanimi); meta: generation, forward_start, read_sessions, cost_bps, eta, strategy_ids,
    archive_manifest_sha256, created_at (saat dilimli damga).
  log.jsonl: kind 'ledger' (`ledger` = advance raporu: n_sessions, new_dates; `code_sha256` = defter cekirdeginin
    dosya SHA'lari, satir sonu LF'e cevrilmis: Windows calisma kopyasi CRLF, VDS LF). Baslangic kaymasi (§4) olursa
    elle 'start_slip' kaydi eklenir.
Urun portfoyu (tam sayi lot, standart kullanicinin gordugu) bu depoya YAZILMAZ; pano onu gorunum katmaninda kurar.
"""
from __future__ import annotations

import hashlib
import json
import os
from datetime import datetime

import numpy as np

from marl import forward_job as FJ
from marl import forward_panel as FP
from marl import frozen as FZ
from marl import generations as G
from marl import margin_coverage as MC
from marl import panel as PN
from marl import sim_ledger as SL

GEN = G.M9
FORWARD_START = GEN.forward_start            # §4, K-F4-4
READ_SESSIONS = GEN.read_sessions            # §4, K-F4-1
LEDGER_DIR = GEN.ledger_dir
LOG = GEN.log_path
ARCHIVE_M9, ARCHIVE_M8F = GEN.archives
POLICY_LIST = GEN.policy_list                # measurements/phase12-f5/archives.json
ETA = 0.25                                   # §2 AD5
EXTRA_COLS = ('eff_n',)
GROUPS = {'m9': ((201, 202, 203, 204), (205, 206, 207, 208), (209, 210, 211, 212)),
          'm9null': ((213, 214, 215, 216), (217, 218, 219, 220), (221, 222, 223, 224)),
          'm8final': ((201, 202, 203, 204), (205, 206, 207, 208), (209, 210, 211, 212)),
          'untrained': ((201, 202, 203, 204), (205, 206, 207, 208), (209, 210, 211, 212))}
SMOOTH_ARMS = ('m9', 'm8final')
RULES = FJ.RULES
SOURCE = {'m9': ('m9', 'm9'), 'm9null': ('m9', 'm9null'), 'untrained': ('m9', 'untrained'),
          'm8final': ('m8-2026-final', 'M-none')}              # kol -> (arsiv adi, arsivdeki kol dizini)
PRODUCT_SID = 'ensemble/m9/g201'                               # K-F4-2: urun portfoyu 1. grup
# Defter cekirdegi (Fable uygunluk notu 2: yalniz sayilari ureten kod; dagitim/gunluk kodu degil)
CODE_FILES = ('marl/sim_ledger.py', 'marl/accounting.py', 'marl/weights.py', 'marl/obs_spec.py',
              'marl/frozen_policy.py', 'marl/rule_baselines.py')


# --- strateji kimlikleri (okuma betigiyle ayni sozlesme; test esitligi sinar) -------------------------------------------
def mem_sid(arm: str, seed: int) -> str:
    return f'policy/{arm}/s{seed}'


def ens_sid(arm: str, g: tuple) -> str:
    return f'ensemble/{arm}/g{g[0]}'


def strategy_ids() -> list:
    out = []
    for arm, groups in GROUPS.items():
        out += [mem_sid(arm, s) for g in groups for s in g]
        out += [ens_sid(arm, g) for g in groups]
    out += [f'static/m9/g{g[0]}' for g in GROUPS['m9']]
    out += [f'smooth/{arm}/s{s}' for arm in SMOOTH_ARMS for g in GROUPS[arm] for s in g]
    out += [f'rule/{k}' for k in RULES]
    return out


# --- arsivler --------------------------------------------------------------------------------------------------------
def _archive_dir(name: str) -> str:
    return os.path.join(FZ.FROZEN_ROOT, name)


def _manifest(name: str) -> dict:
    with open(os.path.join(_archive_dir(name), 'manifest.json'), encoding='utf-8') as fh:
        return json.load(fh)


def expected_archives() -> dict:
    """On kayitli liste (archives.json): {arsiv: {'forward': {kol: {tohum: {ckpt, params_sha}}}, 'manifest_sha256'}}."""
    with open(POLICY_LIST, encoding='utf-8') as fh:
        a = json.load(fh)
    out = {}
    for name in ('m9', 'm8-2026-final'):
        fwd = {}
        for key, p in a[name]['policies'].items():
            arm, seed = key.split('/')
            fwd.setdefault(arm, {})[seed] = {'ckpt': p['ckpt'], 'params_sha': p['params_sha']}
        out[name] = {'forward': fwd, 'manifest_sha256': a[name]['manifest_sha256']}
    return out


def available() -> bool:
    return all(os.path.exists(os.path.join(d, 'manifest.json')) for d in GEN.archives)


def verify() -> dict:
    """Iki arsiv: manifest SHA'si on kayitli kayitla ayni ve `verify_archive` (dosya SHA + params_sha + liste)."""
    out = {}
    for name, exp in expected_archives().items():
        v = FZ.verify_archive(_archive_dir(name), forward=exp['forward'])
        sha = FZ.file_sha256(os.path.join(_archive_dir(name), 'manifest.json'))
        if sha != exp['manifest_sha256']:
            raise ValueError(f"{name}: manifest SHA on kayitli kayittan farkli ({sha[:12]})")
        out[name] = {'n_policies': v['n_policies'], 'manifest_sha256': sha}
    return out


# --- stratejiler -----------------------------------------------------------------------------------------------------
def _policy(arm: str, seed: int, sid: str | None = None):
    name, sub = SOURCE[arm]
    p = {(q['arm'], q['seed']): q for q in _manifest(name)['policies']}[(sub, f's{seed}')]
    return SL.PolicyStrategy(os.path.join(_archive_dir(name), sub, f's{seed}'), p['ckpt'], sid=sid or mem_sid(arm, seed))


def static_targets() -> dict:
    """Sabit portfoy hedefleri (K3): M9 arsiv manifestindeki `static_u` (F3 kurulumu; archives.json'da da kayitli)."""
    su = _manifest('m9')['static_u']
    return {'symbols': list(su['symbols']), 'u': {g: np.asarray(v, dtype=np.float64) for g, v in su['u'].items()}}


def make_strategy(sid: str):
    kind, arm, rest = (sid.split('/') + [''])[:3]
    if kind == 'rule':
        return SL.RuleStrategy(arm)
    if kind == 'policy':
        return _policy(arm, int(rest[1:]), sid)
    if kind == 'ensemble':
        g = next(g for g in GROUPS[arm] if g[0] == int(rest[1:]))
        return SL.EnsembleStrategy([_policy(arm, s) for s in g], sid=sid)
    if kind == 'static':
        return SL.StaticStrategy(static_targets()['u'][rest], sid=sid)
    if kind == 'smooth':
        return SL.SmoothStrategy(_policy(arm, int(rest[1:])), ETA, sid=sid)
    raise ValueError(f'bilinmeyen strateji: {sid}')


# --- satir ve meta ---------------------------------------------------------------------------------------------------
def eff_n(w) -> float:
    """Etkin hisse sayisi (f0_lib.weight_metrics tanimi): (sum w_i)^2 / sum w_i^2, yalniz hisseler; hisse yoksa 0."""
    s = np.asarray(w, dtype=np.float64)[1:]
    sq = float((s ** 2).sum())
    return float(s.sum() ** 2 / sq) if sq > 0 else 0.0


def row_extra(r: dict) -> dict:
    return {'eff_n': eff_n(r['w'])}


def meta_extra() -> dict:
    return {'generation': GEN.name, 'forward_start': FORWARD_START, 'read_sessions': READ_SESSIONS,
            'cost_bps': float(SL.COST_BPS_ROUNDTRIP), 'eta': ETA, 'strategy_ids': strategy_ids(),
            'archive_manifest_sha256': {k: v['manifest_sha256'] for k, v in expected_archives().items()}}


def text_sha256(path: str) -> str:
    """Dosya SHA'si, satir sonu LF'e cevrilmis (git nesnesiyle ayni; Windows CRLF ile Linux LF ayni ozeti verir)."""
    with open(path, 'rb') as fh:
        return hashlib.sha256(fh.read().replace(b'\r\n', b'\n')).hexdigest()


def code_sha256() -> dict:
    return {p: text_sha256(p) for p in CODE_FILES}


def _now() -> str:
    return datetime.now().astimezone().isoformat(timespec='seconds')     # saat dilimli (okuma: deponun kurulus damgasi)


# --- panel -----------------------------------------------------------------------------------------------------------
def forward_market() -> tuple[dict, str, str | None]:
    """M8 ileri paneli, M8 gunluk isiyle AYNI kapsam (marj denetimi) ve kesme. Salt okuma."""
    path = os.path.join(FP.FWD_ROOT, FP.PANEL_FWD)
    arrays = PN.load_npz(path if os.path.exists(path) else FP.PANEL_M8)
    cov = MC.coverage_until(str(arrays['dates'][-1]))
    return FJ.truncate(arrays, cov['until']), cov['until'], cov.get('last_check')


# --- gunluk calisma --------------------------------------------------------------------------------------------------
def _log(entry: dict, log_path: str) -> None:
    os.makedirs(os.path.dirname(log_path), exist_ok=True)
    with open(log_path, 'a', encoding='utf-8') as fh:
        fh.write(json.dumps({'kind': 'ledger', **entry}, ensure_ascii=False, default=str) + '\n')


def run(as_of: datetime | None = None, store_dir: str | None = None, log_path: str | None = None,
        market: tuple | None = None) -> dict:
    """M9 defteri bir calisma. `market` = (arrays, until, last_check) verilirse panel diskten okunmaz (test). Yollar
    cagri aninda modul sabitlerinden (LEDGER_DIR, LOG) cozulur."""
    store_dir, log_path = store_dir or LEDGER_DIR, log_path or LOG
    rep = {'generation': GEN.name, 'as_of': as_of.isoformat(timespec='minutes') if as_of else None, 'started': _now()}
    try:
        arrays, until, last_check = market or forward_market()
        started = FJ.start_row(arrays['dates'], FORWARD_START) is not None
        wait = {'status': 'baslamadi', 'start_date': FORWARD_START, 'panel_last': str(arrays['dates'][-1])}
        if not available():
            if started:
                raise FileNotFoundError(f"M9 arsivi bu sunucuda yok ({', '.join(GEN.archives)})")
            rep.update({'status': 'baslamadi', 'archive_missing': True, 'ledger': wait})   # erken uyari (pano)
        elif not started:
            rep['archive'] = verify()        # baslamadan once de: bozuk arsiv ilk yurutme gununden once gorulsun
            rep.update({'status': 'baslamadi', 'ledger': wait})
        else:
            rep['archive'] = verify()
            su = static_targets()['symbols']
            if su != [str(x) for x in arrays['symbols']]:
                raise ValueError('sabit portfoy hisse sirasi paneldekiyle ayni degil')
            rep['code_sha256'] = code_sha256()
            rep['ledger'] = FJ.advance(arrays, store_dir, strategy_ids(), start_date=FORWARD_START, verified_until=until,
                                       archive=ARCHIVE_M9, now=_now(),
                                       meta_extra={**meta_extra(), 'margin_last_check': last_check},
                                       make=make_strategy, row_extra=row_extra, extra_cols=EXTRA_COLS,
                                       read_sessions=READ_SESSIONS)
            rep['status'] = rep['ledger']['status']
    except Exception as e:   # noqa: BLE001 — M9 hatasi M8'e tasinmaz; gunluge yazilir, panoya uyari olur
        rep['status'] = 'hata'
        rep['error'] = FJ._err(e)
    rep['finished'] = _now()
    try:
        _log(rep, log_path)
    except OSError as e:     # gunluk yazilamasa da M8 etkilenmez; rapor cagirana doner
        rep['log_error'] = FJ._err(e)
    return rep


# --- durum (pano, API; salt okuma) -------------------------------------------------------------------------------------
def last_run(log_path: str | None = None) -> dict | None:
    log_path, last = log_path or LOG, None
    if os.path.exists(log_path):
        with open(log_path, encoding='utf-8') as fh:
            for line in fh:
                if line.strip():
                    d = json.loads(line)
                    if d.get('kind') == 'ledger':
                        last = d
    return last


def alerts(last: dict | None) -> list:
    """M9 gunluk isinin uyarilari (§3.20 hata gizlenmez); panel ve marj uyarilari M8'inkilerdir (ortak panel)."""
    if not last:
        return []
    if last.get('status') == 'hata':
        return [{'code': 'm9_hata', 'text': f"İkinci simülasyon (M9) günlük işi tamamlanamadı, M9 defteri ilerlemedi: "
                                            f"{last.get('error')}"}]
    if last.get('archive_missing'):
        return [{'code': 'm9_arsiv_yok', 'text': f"İkinci simülasyonun (M9) dondurulmuş arşivi bu sunucuda yok; "
                                                 f"{FORWARD_START} öncesinde kopyalanmalı"}]
    return []


def status(store_dir: str | None = None, log_path: str | None = None) -> dict:
    store_dir = store_dir or LEDGER_DIR
    out = {'generation': GEN.name, 'label': GEN.label, 'forward_start': FORWARD_START, 'read_sessions': READ_SESSIONS,
           'available': available(), 'product_sid': PRODUCT_SID}
    meta, states, rows = FJ.load_store(store_dir)
    out['n_sessions'] = FJ._sessions(states) if states else 0
    out['last_date'] = str(rows['date'].max()) if not rows.empty else None
    out['n_strategies'] = len(states)
    last = last_run(log_path)
    out['last_run'] = None if last is None else {k: last.get(k) for k in ('as_of', 'status', 'error', 'finished')}
    out['alerts'] = alerts(last)
    return out
