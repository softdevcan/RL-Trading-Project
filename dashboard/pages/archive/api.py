"""Arsivlenen sayfalarin API yardimcilari (Faz 12 E, K-F12-5). Canli pano kullanmaz.

Hatada None ya da bos deger donerler; canli sayfalar tipli sonuc kullanir (`dashboard/api_client.py` `Result`).
Cagirdiklari uclar uygulamaya kayitli degil: sayfa geri alinacaksa once yonlendirici kaydedilir (`app/main.py`).
"""

from typing import Any, Dict, List, Optional

from dashboard.api_client import _fetch


def _get(path: str, params: Optional[Dict] = None) -> Any:
    r = _fetch("GET", path, params=params, timeout=None)
    return r.data if r.ok else None


def _post(path: str, json: Optional[Dict] = None, params: Optional[Dict] = None) -> Any:
    r = _fetch("POST", path, json=json, params=params, timeout=None)
    return r.data if r.ok else None


def _raw(method: str, path: str, json: Optional[Dict] = None) -> Dict:
    """Hata govdesini de dondurur: {"ok", "status", "body"}."""
    r = _fetch(method, path, json=json, timeout=None)
    return {"ok": r.ok, "status": r.status, "body": r.body if isinstance(r.body, dict) else {"detail": r.reason}}


def delete_model(model_name: str) -> Dict:
    """Egitilmis modeli sil.

    Ortak (kullanici oncesi) dizindeki modeller salt-okunur: uc 403 doner ve
    govdedeki mesaj kullaniciya gosterilir, o yuzden ham yanit dondurulur.
    """
    return _raw("DELETE", f"/trading/models/{model_name}")


def get_models() -> List[Dict]:
    data = _get("/trading/models")
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        return data.get("models", [])
    return []


def get_model_metrics(model_name: str) -> Dict:
    return _get(f"/trading/models/{model_name}/metrics") or {}


def model_return(metrics: Optional[Dict]) -> Optional[float]:
    """Modelin toplam getirisi — alan adi kaynaga gore degisir.

    RL ortami metrigi `cumulative_return` adiyla yazar (env/trading_env.py),
    akademik analiz raporu ise `total_return` adiyla
    (app/services/model_analysis.py). Panolar tek ad okuyunca eksik alan
    `.get(key, 0)` varsayilanina dusup sessizce %0.0 gosteriyordu.

    None doner: metrik yok ya da iki ad da bulunamadi (cagiran taraf "—"
    basabilsin diye; 0 dondurup gercek sifir getiriyle karistirmiyoruz).
    """
    if not metrics:
        return None
    for key in ("cumulative_return", "total_return"):
        value = metrics.get(key)
        if value is not None:
            return value
    return None


def start_training(payload: Dict) -> Dict:
    return _post("/trading/train", json=payload) or {}


def get_training_status() -> Dict:
    return _get("/trading/train/status") or {}


def get_training_estimate(algorithm: str, phase: int, total_timesteps: int) -> Dict:
    """Egitim baslamadan once tahmini sure (bkz. app/services/training_eta.py)."""
    return _get("/trading/train/estimate", params={
        "algorithm": algorithm,
        "phase": phase,
        "total_timesteps": total_timesteps,
    }) or {}


def get_daily_decision(payload: Dict) -> Dict:
    return _post("/trading/daily-decision", json=payload) or {}


def apply_decision(date: str) -> Dict:
    """Backend bekler: POST /trading/apply-decision?date=YYYY-MM-DD (query param)."""
    return _post("/trading/apply-decision", params={"date": date}) or {}


def apply_decision_raw(date: str, execution: str = "next_open") -> Dict:
    """Faz 11 S7: hata govdesiyle (409 = ertesi acilis henuz yok). {'ok', 'status', 'body'}."""
    return _raw("POST", f"/trading/apply-decision?date={date}&execution={execution}")


def get_latest_portfolio() -> Dict:
    return _get("/trading/latest-portfolio") or {}


def get_portfolio(date: str = None) -> Dict:
    """Kagit portfoy, guncel fiyatlarla degerlenmis (mark-to-market)."""
    return _get("/trading/portfolio", params={"date": date} if date else None) or {}


def reset_portfolio(initial_capital: float = 100_000.0) -> Dict:
    return _post("/trading/portfolio/reset",
                 params={"initial_capital": initial_capital}) or {}


def get_portfolio_history() -> Dict:
    return _get("/trading/portfolio-history") or {}


def get_decisions_history() -> Dict:
    """All saved daily decisions, newest first."""
    return _get("/trading/decisions-history") or {"dates": [], "decisions": {}}


def generate_report() -> Dict:
    return _post("/trading/analysis/generate-report", json={}) or {}


def get_model_comparison() -> Dict:
    return _get("/trading/analysis/model-comparison") or {}


def get_best_models() -> Dict:
    return _get("/trading/analysis/best-models") or {}


# ── Config ─────────────────────────────────────────────────────────────────

def get_config_algorithms() -> List[Dict]:
    data = _get("/config/algorithms") or {}
    return data.get("algorithms", [])


def get_config_phases() -> List[Dict]:
    data = _get("/config/phases") or {}
    return data.get("phases", [])


def get_config_reward_types() -> List[Dict]:
    data = _get("/config/reward-types") or {}
    return data.get("reward_types", [])


def get_config_feature_groups() -> Dict:
    return _get("/config/feature-groups") or {}


# ── Hyperopt ───────────────────────────────────────────────────────────────

def start_hyperopt(payload: Dict) -> Dict:
    return _post("/hyperopt/start", json=payload) or {}


def delete_hyperopt_study(study_id: str) -> Dict:
    """Optimizasyon kaydini kalici olarak sil (calisan study 409 verir)."""
    return _raw("DELETE", f"/hyperopt/studies/{study_id}")


def cancel_hyperopt_study(study_id: str) -> Dict:
    return _raw("POST", f"/hyperopt/studies/{study_id}/cancel", json=None)


def get_hyperopt_studies() -> List[Dict]:
    data = _get("/hyperopt/studies")
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        return data.get("studies", [])
    return []


def get_hyperopt_study(study_id: str) -> Dict:
    return _get(f"/hyperopt/studies/{study_id}") or {}


def get_hyperopt_progress(study_id: str) -> Dict:
    return _get(f"/hyperopt/studies/{study_id}/progress") or {}


def get_search_spaces(algorithm: str) -> Dict:
    return _get(f"/hyperopt/search-spaces/{algorithm}") or {}


def get_hyperopt_data_range() -> Dict:
    """Returns {available, min_date, max_date, symbols, total_rows} from cached CSV."""
    return _get("/hyperopt/data-range") or {"available": False, "symbols": []}


# ── Prediction ─────────────────────────────────────────────────────────────

def get_prediction_models() -> List[Dict]:
    data = _get("/prediction/models")
    if isinstance(data, dict):
        return data.get("models", [])
    return []


def get_prediction_symbols() -> List[Dict]:
    """Egitilebilir sembolleri ve her sembolun desteklenen kaynaklarini dondur.

    Returns: List[{symbol, name, category, sources}]
    """
    data = _get("/prediction/symbols")
    if isinstance(data, dict):
        return data.get("symbols", [])
    if isinstance(data, list):
        return data
    return []


def train_prediction(payload: Dict) -> Dict:
    """Arka plan egitimi tetikle; 202 Accepted hemen doner."""
    return _post("/prediction/train", json=payload) or {}


def get_prediction_active_trainings() -> Dict:
    """Kullanicinin tum tahmin egitimi kayitlari (sayfa acilisinda gerekli)."""
    return _get("/prediction/train/active") or {"runs": [], "running": 0}


def get_prediction_train_status(
    symbol: str, horizon: str = "daily", source: Optional[str] = None,
) -> Dict:
    params: Dict[str, Any] = {"symbol": symbol, "horizon": horizon}
    if source:
        params["source"] = source
    return _get("/prediction/train/status", params=params) or {}


def make_prediction(payload: Dict) -> Dict:
    return _post("/prediction/predict", json=payload) or {}


def evaluate_prediction(payload: Dict) -> Dict:
    return _post("/prediction/evaluate", json=payload) or {}


def get_prediction_performance(symbol: str) -> Dict:
    return _get(f"/prediction/performance/{symbol}") or {}


def get_prediction_history(symbol: str) -> Dict:
    return _get(f"/prediction/predictions/{symbol}") or {}


def get_prediction_chart_data(symbol: str) -> Dict:
    return _get(f"/prediction/chart-data/{symbol}") or {}


def get_price_history(symbol: str, source: Optional[str] = None, days: int = 90) -> Dict:
    """Sembol icin tarihsel fiyat verisi (OHLCV + MA + BB)."""
    params: Dict = {"symbol": symbol, "days": days}
    if source:
        params["source"] = source
    return _get("/prediction/price-history", params=params) or {}


def train_ensemble(payload: Dict) -> Dict:
    return _post("/prediction/train-ensemble", json=payload) or {}


def cross_validate(payload: Dict) -> Dict:
    return _post("/prediction/cross-validate", json=payload) or {}


def optimize_prediction(payload: Dict) -> Dict:
    return _post("/prediction/optimize", json=payload) or {}


def get_gold_prices() -> Dict:
    return _get("/prediction/gold/prices") or {}


def get_gold_history() -> Dict:
    return _get("/prediction/gold/history") or {}
