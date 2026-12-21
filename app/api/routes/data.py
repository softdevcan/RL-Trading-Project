"""Piyasa verisi uçları (`/api/trading/data/*`): durum, katalog, güncelleme. Yalnız araştırmacı.

Faz 12 E'de eski tek ajan hattının modülünden (`trading.py`) ayrıldı; adresler aynı kaldı. Günlük ileri iş bu uçları
kullanmaz (kendi paneli var: `marl/forward_panel.py`).
"""

from fastapi import APIRouter, HTTPException
from typing import Any, Dict, List, Optional
from pydantic import BaseModel
import glob
import logging
import os
import threading
import time
from datetime import datetime, timedelta

import pandas as pd

from app.auth.deps import RESEARCHER_ONLY, RequireAdmin
from app.core.config import get_settings
from evaluation.rl_folds import RL_PANEL_FILE

_settings = get_settings()
logger = logging.getLogger(__name__)

router = APIRouter(prefix="/trading/data", tags=["Data"], dependencies=[RESEARCHER_ONLY])


# ── dosya özetleri (Faz 11 §3.19): CSV yalnız değişince yeniden okunur; app/services/file_summary.py ──
def _summary_cache_clear() -> None:
    from app.services import file_summary
    file_summary.clear()


def _panel_readiness() -> dict:
    """"RL/MARL eğitimine hazır mı?" denetimi, eğitimin okuduğu göstergeli panelde (data/panel_update.readiness)."""
    from app.services import file_summary
    from data.data_fetcher import DataFetcher
    from data.panel_update import readiness

    path = os.path.join(_settings.BIST_DIR, RL_PANEL_FILE)

    def build():
        fetcher = DataFetcher()
        fetcher.data_dir = os.path.dirname(path) or fetcher.data_dir
        return readiness(fetcher.load_data(RL_PANEL_FILE), start=_settings.RL_DATA_START)
    try:
        return file_summary.get(path, f"readiness:{_settings.RL_DATA_START}", build)
    except Exception as exc:
        return {'ready': False, 'problems': [f"panel okunamadı: {exc}"], 'warnings': []}


def _panel_summary(path: str) -> dict:
    """BIST paneli özeti: satır, semboller (panel sırası), ilk/son tarih. DataFetcher.load_data ile aynı okuma."""
    from app.services import file_summary

    def build():
        from data.data_fetcher import DataFetcher
        fetcher = DataFetcher()
        fetcher.data_dir = os.path.dirname(path) or fetcher.data_dir
        df = fetcher.load_data(os.path.basename(path))
        dates = pd.to_datetime(df.index.get_level_values('date'))
        if dates.tz is not None:
            dates = dates.tz_localize(None)
        return {"rows": int(len(df)), "symbols": df.index.get_level_values('symbol').unique().tolist(),
                "start": dates.min().strftime('%Y-%m-%d') if len(df) else None,
                "end": dates.max().strftime('%Y-%m-%d') if len(df) else None}
    return file_summary.get(path, "panel", build)


def _gold_summary(path: str) -> dict:
    from app.services import file_summary

    def build():
        from data.gold_fetcher import GoldFetcher
        df = GoldFetcher.load_data(path)
        if df is None or df.empty:
            return {"rows": 0}
        dates = pd.to_datetime(df.index.get_level_values('date'))
        return {"rows": int(len(df)), "end": dates.max().strftime('%Y-%m-%d'),
                "symbols": df.index.get_level_values('symbol').unique().tolist()}
    return file_summary.get(path, "gold", build)


def _macro_summary(path: str) -> dict:
    from app.services import file_summary

    def build():
        df = pd.read_csv(path)
        date_col = 'date' if 'date' in df.columns else df.columns[0]
        return {"end": pd.to_datetime(df[date_col]).max().strftime('%Y-%m-%d'),
                "symbols": [c for c in df.columns if c != date_col]}
    return file_summary.get(path, "macro", build)


def _fundamental_summary(path: str) -> dict:
    from app.services import file_summary
    return file_summary.get(path, "fundamental",
                            lambda: {"symbols": pd.read_csv(path, index_col='symbol').index.tolist()})


@router.get("/list")
def list_all_datasets():
    """List all available datasets in data folder"""
    try:
        data_dir = "data"
        if not os.path.exists(data_dir):
            return {"datasets": []}

        # Scan all CSV files in subdirectories
        csv_files = glob.glob(os.path.join(data_dir, "**", "*.csv"), recursive=True)

        datasets = []
        for csv_path in csv_files:
            try:
                file_stat = os.stat(csv_path)
                rel_path = os.path.relpath(csv_path, data_dir)
                subdir = os.path.basename(os.path.dirname(csv_path))

                entry = {
                    "filepath": csv_path,
                    "filename": os.path.basename(csv_path),
                    "subdir": subdir,
                    "size_mb": round(file_stat.st_size / (1024 * 1024), 2),
                    "created_at": datetime.fromtimestamp(file_stat.st_ctime).isoformat(),
                    "modified_at": datetime.fromtimestamp(file_stat.st_mtime).isoformat(),
                }

                # Try to get row/date info from BIST files
                if subdir == "bist":
                    sm = _panel_summary(csv_path)
                    if sm["rows"] > 0:
                        entry.update({
                            "total_rows": sm["rows"],
                            "symbols": sm["symbols"],
                            "date_range": {"start": sm["start"], "end": sm["end"]},
                        })

                datasets.append(entry)
            except Exception as e:
                try:
                    file_stat = os.stat(csv_path)
                    datasets.append({
                        "filepath": csv_path,
                        "filename": os.path.basename(csv_path),
                        "subdir": os.path.basename(os.path.dirname(csv_path)),
                        "size_mb": round(file_stat.st_size / (1024 * 1024), 2),
                        "error": str(e),
                    })
                except Exception:
                    pass

        return {
            "status": "success",
            "count": len(datasets),
            "datasets": datasets
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


class DataUpdateRequest(BaseModel):
    sources: List[str]
    mode: str = "incremental"
    start_date: Optional[str] = None
    symbols: Optional[List[str]] = None        # BIST hisse listesi; None → varsayılan faz sembolleri
    gold_source: str = "borsapy"               # "borsapy" veya "yfinance"
    gold_metrics: Optional[List[str]] = None   # None → GoldFetcher.DEFAULT_METRICS


def _count_missing_trading_days(last_date_str: str) -> int:
    """Verilen tarihten bugüne kadar iş günü sayısını döndür."""
    today = datetime.now().date()
    last = datetime.strptime(last_date_str, '%Y-%m-%d').date()
    return sum(
        1 for i in range(1, (today - last).days + 1)
        if (last + timedelta(days=i)).weekday() < 5
    )


@router.get("/status")
def get_data_status():
    """Tüm veri kaynaklarının mevcut durumunu döndür (son tarih, eksik gün)."""
    logger.info("GET /data/status çağrıldı")
    try:
        status = {}

        # BIST hisseleri
        bist_file = os.path.join(_settings.BIST_DIR, 'raw_stock_data.csv')
        if os.path.exists(bist_file):
            try:
                sm = _panel_summary(bist_file)
                last_date = sm["end"]
                status['bist_stocks'] = {
                    'exists': True,
                    'file': bist_file,
                    'last_date': last_date,
                    'missing_days': _count_missing_trading_days(last_date),
                    'symbols': sm["symbols"],
                    'label': 'BIST-30 Hisseleri',
                    'readiness': _panel_readiness(),
                }
            except Exception as exc:
                status['bist_stocks'] = {
                    'exists': True, 'file': bist_file,
                    'error': str(exc), 'label': 'BIST-30 Hisseleri',
                }
        else:
            status['bist_stocks'] = {
                'exists': False, 'file': bist_file,
                'last_date': None, 'missing_days': None,
                'symbols': [], 'label': 'BIST-30 Hisseleri',
            }

        # Altın & döviz — her kaynak için ayrı dosya taranır
        from data.gold_fetcher import GoldFetcher, GOLD_DIR
        gold_files = glob.glob(os.path.join(GOLD_DIR, 'gold_*.csv'))
        if gold_files:
            gold_status_list = []
            for gf in sorted(gold_files):
                try:
                    sm = _gold_summary(gf)
                    if sm["rows"] > 0:
                        last_date = sm["end"]
                        gold_status_list.append({
                            'exists': True,
                            'file': gf,
                            'last_date': last_date,
                            'missing_days': _count_missing_trading_days(last_date),
                            'symbols': sm["symbols"],
                        })
                except Exception as exc:
                    gold_status_list.append({'exists': True, 'file': gf, 'error': str(exc)})
            status['gold'] = {
                'exists': True,
                'files': gold_status_list,
                'label': 'Altın & Döviz',
            }
        else:
            status['gold'] = {
                'exists': False, 'files': [],
                'last_date': None, 'missing_days': None,
                'symbols': [], 'label': 'Altın & Döviz',
            }

        # Makro veri / EVDS (Faiz, CPI, PPI) + yfinance (EUR/TRY, BIST-100)
        macro_file = os.path.join(_settings.MACRO_DIR, 'macro_data.csv')
        if os.path.exists(macro_file):
            try:
                sm = _macro_summary(macro_file)
                last_date = sm["end"]
                status['macro'] = {
                    'exists': True,
                    'file': macro_file,
                    'last_date': last_date,
                    'missing_days': _count_missing_trading_days(last_date),
                    'symbols': sm["symbols"],
                    'label': 'EVDS + Makro (Faiz · CPI · PPI · EUR/TRY · BIST-100)',
                }
            except Exception as exc:
                status['macro'] = {
                    'exists': True, 'file': macro_file,
                    'error': str(exc), 'label': 'EVDS + Makro',
                }
        else:
            status['macro'] = {
                'exists': False, 'file': macro_file,
                'last_date': None, 'missing_days': None,
                'symbols': [], 'label': 'EVDS + Makro (Faiz · CPI · PPI · EUR/TRY · BIST-100)',
            }

        # Fundamental veri (yfinance — ROE, ROA, P/E, P/B vb.)
        fund_file = os.path.join(_settings.FUNDAMENTAL_DIR, 'fundamental_data.csv')
        if os.path.exists(fund_file):
            try:
                status['fundamental'] = {
                    'exists': True,
                    'file': fund_file,
                    'last_date': None,   # fundamental veri tarihsiz (snapshot)
                    'missing_days': None,
                    'symbols': _fundamental_summary(fund_file)["symbols"],
                    'label': 'Fundamental (ROE · ROA · P/E · P/B · D/E)',
                }
            except Exception as exc:
                status['fundamental'] = {
                    'exists': True, 'file': fund_file,
                    'error': str(exc), 'label': 'Fundamental',
                }
        else:
            status['fundamental'] = {
                'exists': False, 'file': fund_file,
                'last_date': None, 'missing_days': None,
                'symbols': [], 'label': 'Fundamental (ROE · ROA · P/E · P/B · D/E)',
            }

        return {'status': status, 'as_of': datetime.now().strftime('%Y-%m-%d')}

    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@router.get("/catalog")
def get_data_catalog():
    """Faz 11 §3.17: diskteki veri setleri gruplu — ham piyasa (bu sayfadan güncellenir), referans serileri (betik),
    M8 ve ileri veri (dondurulmuş / sunucu işi), evren. Salt okuma, ağ yok."""
    from app.services import data_catalog, marl_forward
    status = get_data_status().get("status", {})
    try:
        forward = marl_forward.info()
    except Exception as exc:  # pragma: no cover - katalog ileri veri olmadan da kurulur
        logger.warning(f"Katalog: ileri veri durumu okunamadi: {exc}")
        forward = {"available": False}
    out = data_catalog.build_catalog(status, _count_missing_trading_days, forward)
    out["status"] = status          # pano tek istekle hem haritayi hem guncelleme kartinin durumunu alir
    return out


_DATA_UPDATE_LOCK = threading.Lock()


@router.post("/update")
def update_data(request: DataUpdateRequest, user: RequireAdmin):
    """Seçili veri kaynaklarını güncelle (incremental veya tam). Yalnız araştırmacı (admin): piyasa verisi ortaktır.

    Senkron uç: FastAPI iş parçacığı havuzunda koşar, ağdan veri çekerken olay döngüsünü kilitlemez. Aynı anda tek
    güncelleme (aynı CSV'lere iki yazar olmasın): ikinci istek 409. İlerleme ve geçmiş: app/services/jobs.py (İşler)."""
    from app.services import jobs

    if not _DATA_UPDATE_LOCK.acquire(blocking=False):
        raise HTTPException(status_code=409, detail="Bir veri güncellemesi zaten çalışıyor; bitince yeniden deneyin.")
    jobs.update_started(request.sources, request.mode)
    try:
        out = _update_data_locked(request)
        jobs.update_finished(user, results=out['results'])
        return out
    except Exception as exc:
        jobs.update_finished(user, error=str(getattr(exc, 'detail', None) or exc))
        raise
    finally:
        _DATA_UPDATE_LOCK.release()
        _summary_cache_clear()


def _update_data_locked(request: DataUpdateRequest):
    from app.services.jobs import update_step

    try:
        results = {}
        mode = request.mode
        start_date = request.start_date or '2018-01-01'

        if 'bist_stocks' in request.sources:
            update_step('bist_stocks')
            from data.data_fetcher import DataFetcher
            from data.bist30_symbols import BIST30_SYMBOLS
            from data.panel_update import BIST_FETCH_START
            from data.technical_indicators import add_indicators_to_multi_symbol_df

            symbols = request.symbols if request.symbols else list(BIST30_SYMBOLS)
            unknown = sorted(set(symbols) - set(BIST30_SYMBOLS))
            if unknown:
                raise HTTPException(status_code=422, detail=f"Evrende olmayan hisse: {', '.join(unknown)}")
            # Kurallar data/panel_update.py: istenmeyen ya da çekilemeyen hissenin satırları kalır, geçmiş kısalmaz
            fetcher = DataFetcher(start_date=request.start_date or BIST_FETCH_START)
            if mode == 'full':
                df, result = fetcher.fetch_full(symbols, 'raw_stock_data.csv')
            else:
                result = fetcher.fetch_incremental(symbols, 'raw_stock_data.csv')
                df = fetcher.load_data('raw_stock_data.csv')
            try:
                df = add_indicators_to_multi_symbol_df(fetcher.clean_data(df))
                fetcher.save_data(df, RL_PANEL_FILE)
            except Exception as exc:
                logger.error(f"Göstergeli panel yazılamadı: {exc}", exc_info=True)
                result['indicator_error'] = str(exc)
            results['bist_stocks'] = result

        if 'gold' in request.sources:
            update_step('gold')
            from data.gold_fetcher import GoldFetcher

            fetcher = GoldFetcher(
                source=request.gold_source,
                metrics=request.gold_metrics or None,
                start_date=start_date,
            )

            if mode == 'full':
                df = fetcher.fetch_all(save=False)
                fetcher.save_data(df)  # saves to data/gold/gold_{source}.csv
                results['gold'] = {'mode': 'full', 'new_rows': len(df), 'total_rows': len(df)}
            else:
                result = fetcher.fetch_incremental()  # uses default_filepath()
                results['gold'] = result

        if 'macro' in request.sources:
            update_step('macro')
            from data.macro_fetcher import MacroDataFetcher
            macro_api_key = _settings.EVDS_API_KEY or os.environ.get('EVDS_API_KEY', '')
            macro_fetcher = MacroDataFetcher(api_key=macro_api_key, start_date=start_date)
            try:
                df = macro_fetcher.fetch_macro_data(save=True)
                results['macro'] = {
                    'mode': 'full',
                    'rows': len(df) if df is not None else 0,
                    # Faz 9 B2: yedek deger kullanildiysa panoda gorunsun
                    'data_quality': (df.attrs.get('data_quality') if df is not None else None) or {},
                }
            except Exception as exc:
                results['macro'] = {'error': str(exc)}
            # Faz 9 A8: tek kaynak risksiz faiz (data/macro/risk_free.csv). Yedegi
            # yok — cekilemezse hata raporlanir, makro sonucu etkilenmez.
            try:
                rf = macro_fetcher.fetch_risk_free(save=True)
                results['risk_free'] = {'rows': len(rf), 'last_date': str(rf.index.max().date())}
            except Exception as exc:
                results['risk_free'] = {'error': str(exc)}

        if 'fundamental' in request.sources:
            update_step('fundamental')
            from data.fundamental_fetcher import FundamentalDataFetcher
            from data.bist30_symbols import get_symbols
            symbols = request.symbols if request.symbols else get_symbols(phase=2)
            fund_fetcher = FundamentalDataFetcher()
            try:
                df = fund_fetcher.fetch_fundamental_data(symbols, save=True)
                results['fundamental'] = {
                    'mode': 'full',
                    'rows': len(df),
                    'symbols': df.index.tolist(),
                }
            except Exception as exc:
                results['fundamental'] = {'error': str(exc)}

        return {'status': 'success', 'results': results}

    except HTTPException:
        raise
    except Exception as exc:
        logger.error(f"Veri güncelleme hatası: {exc}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(exc))


# /data/earliest icin in-memory TTL cache (kaynak basina, 24h)
_EARLIEST_CACHE: Dict[str, Dict[str, Any]] = {}
_EARLIEST_TTL_SEC = 24 * 60 * 60


@router.get("/earliest")
def get_earliest_date(source: str = "borsapy"):
    """
    Belirtilen kaynak için her metrikte mevcut en eski veri tarihini döndür.

    source: "borsapy" | "yfinance"

    Yanıt:
      {
        "source": "borsapy",
        "earliest": "2010-01-04",          # tüm metrikler arasındaki en erken tarih
        "per_metric": {
          "gram_altin_try": "2010-01-04",
          "usd_try":        "2010-01-04",
          ...
        }
      }
    """
    # Cache hit: TTL icinde olan kayitlari direkt dondur
    cached = _EARLIEST_CACHE.get(source)
    if cached and (time.time() - cached["ts"]) < _EARLIEST_TTL_SEC:
        return cached["payload"]

    per_metric: Dict[str, str] = {}

    try:
        if source == "borsapy":
            from borsapy import FX
            checks = {
                "gram_altin_try": "gram-altin",
                "ons_altin_try":  "ons-altin",
                "usd_try":        "USD",
                "eur_try":        "EUR",
            }
            for metric, symbol in checks.items():
                try:
                    df = FX(symbol).history(period="max")
                    if df is not None and not df.empty:
                        idx = pd.to_datetime(df.index)
                        if idx.tz is not None:
                            idx = idx.tz_localize(None)
                        per_metric[metric] = str(idx.min().date())
                except Exception as exc:
                    per_metric[metric] = f"hata: {str(exc)[:60]}"

        elif source == "yfinance":
            import yfinance as yf
            checks = {
                "ons_altin_usd":  "GC=F",
                "gram_altin_usd": "GC=F",   # aynı kaynak, GC=F / 31.1
                "usd_try":        "TRY=X",
                "eur_try":        "EURTRY=X",
                "bist_stocks":    "THYAO.IS",
            }
            seen: Dict[str, str] = {}
            for metric, symbol in checks.items():
                if symbol in seen:
                    per_metric[metric] = seen[symbol]
                    continue
                try:
                    df = yf.Ticker(symbol).history(period="max")
                    if df is not None and not df.empty:
                        idx = pd.to_datetime(df.index)
                        if idx.tz is not None:
                            idx = idx.tz_localize(None)
                        date_str = str(idx.min().date())
                        per_metric[metric] = date_str
                        seen[symbol] = date_str
                except Exception as exc:
                    per_metric[metric] = f"hata: {str(exc)[:60]}"
        else:
            raise HTTPException(status_code=400, detail=f"Geçersiz kaynak: {source!r}")

        # Hata içermeyen tarihlerden en eskiyi bul
        valid_dates = [v for v in per_metric.values() if not v.startswith("hata")]
        earliest = min(valid_dates) if valid_dates else None

        # BIST tabani: bu tarihten eski istekler cekme aninda buraya cekilir
        # (2005 oncesi yfinance verisi TL/YTL denominasyonu yuzunden bozuk).
        # Panonun kullaniciya bildirebilmesi icin yanitta tasiniyor.
        from data.data_fetcher import BIST_MIN_START_DATE

        payload = {
            "source":     source,
            "earliest":   earliest,
            "per_metric": per_metric,
            "bist_min_start": BIST_MIN_START_DATE,
        }
        # Cache'e yaz (sadece basarili sonuclar — hata-only durumda da yazariz, TTL sonrasi yeniden dener)
        _EARLIEST_CACHE[source] = {"ts": time.time(), "payload": payload}
        return payload

    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))
