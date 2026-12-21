"""Arsivlenen uclari test uygulamasina kaydeder (Faz 12 E). Canli uygulama (`app/main.py`) bunu yapmaz."""


def legacy_app():
    from app.api.routes import config, hyperopt, prediction, trading
    from app.auth.deps import RESEARCHER_ONLY
    from app.main import app
    if not any(getattr(r, "path", "") == "/api/trading/models" for r in app.routes):
        for m in (trading, hyperopt, prediction, config):
            app.include_router(m.router, prefix="/api", dependencies=[RESEARCHER_ONLY])
    return app
