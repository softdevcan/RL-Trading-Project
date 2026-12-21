"""
Dash application factory for RL Trading Dashboard.

Mounted under /dash/ via Starlette WSGIMiddleware.

WSGI path note
--------------
Starlette's Mount("/dash", ...) strips the "/dash" prefix from PATH_INFO
before forwarding to Flask.  PrefixMiddleware restores it so that Dash's
routes (registered at /dash/*) match correctly.
"""

import os
from dash import Dash, html, dcc
import dash_bootstrap_components as dbc

# §3.16: dcc.Dropdown ic metinleri Turkce; sayfalar ve ust cubuk Dropdown kurmadan ONCE
from dashboard.components import dropdown_tr
dropdown_tr.install()

from dashboard.theme import BG, BLUE, CONTENT_STYLE, RED, TEXT_MUTED
from dashboard import routes
from dashboard.components.page_header import create_page_header
from dashboard.components.sidebar import create_sidebar
from dashboard.components import sidebar, topbar
from dashboard.components.topbar import create_topbar


def _index_template() -> str:
    """Dash'in HTML iskeleti + FOUC engelleyici (Faz 8, B.5).

    <head> icindeki script SENKRON calisir: <body> boyanmadan once tema
    damgasini koyar. Olmazsa sayfa once aydinlik acilip koyuya atliyor.

    Ayni script `rlt_theme_r` cerezini de tazeler — "system" seciliyken
    sunucunun Plotly figurunu dogru palette uretmesi buna bagli.
    """
    from app.core.config import get_settings

    s = get_settings()
    script = """
    <script>
    (function () {
      try {
        var read = function (n) {
          var m = document.cookie.match(new RegExp("(?:^|; )" + n + "=([^;]*)"));
          return m ? decodeURIComponent(m[1]) : "";
        };
        var pref = read("__THEME__");
        if (["light", "dark", "system"].indexOf(pref) === -1) pref = "system";
        if (pref === "system") {
          document.documentElement.removeAttribute("data-theme");
        } else {
          document.documentElement.setAttribute("data-theme", pref);
        }
        var resolved = pref !== "system" ? pref
          : (window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches
             ? "dark" : "light");
        document.cookie = "__RESOLVED__=" + resolved + ";path=/;max-age=31536000;samesite=lax";
      } catch (e) { /* tema cozulemedi: tokens.css tabani (aydinlik) gecerli */ }
    })();
    </script>
"""
    script = script.replace("__THEME__", s.THEME_COOKIE_NAME)
    script = script.replace("__RESOLVED__", s.THEME_RESOLVED_COOKIE_NAME)

    return """<!DOCTYPE html>
<html lang="tr">
    <head>
        {%metas%}
        <title>{%title%}</title>
        {%favicon%}
""" + script + """        {%css%}
    </head>
    <body>
        {%app_entry%}
        <footer>
            {%config%}
            {%scripts%}
            {%renderer%}
        </footer>
    </body>
</html>"""


class PrefixMiddleware:
    """
    Restore the mount prefix that Starlette strips from PATH_INFO.

    Example: Starlette receives GET /dash/data
             Strips /dash  →  PATH_INFO = /data
             PrefixMiddleware prepends /dash  →  PATH_INFO = /dash/data
             Dash (routes_pathname_prefix=/dash/) matches /dash/data ✓
    """

    def __init__(self, wsgi_app, prefix: str):
        self.wsgi_app = wsgi_app
        self.prefix = prefix.rstrip("/")  # e.g. "/dash"

    def __call__(self, environ, start_response):
        environ["PATH_INFO"] = self.prefix + environ.get("PATH_INFO", "/")
        environ["SCRIPT_NAME"] = ""
        return self.wsgi_app(environ, start_response)


def create_dash_app(prefix: str = "/dash/") -> Dash:
    """
    Instantiate and configure the Dash application.

    Parameters
    ----------
    prefix : URL prefix used by both the browser and Dash's router,
             e.g. "/dash/"
    """
    # Lazy-import pages to avoid circular imports at module load time
    from importlib import import_module

    page_modules = {p.module: import_module(f"dashboard.pages.{p.module}") for p in routes.PAGES}
    from dashboard.auth_context import is_admin

    dash_app = Dash(
        __name__,
        # Tells the JS client where to send API calls (includes the mount prefix)
        requests_pathname_prefix=prefix,
        # Flask registers its own routes at the same prefix; PrefixMiddleware
        # restores the path so they match after Starlette strips it.
        routes_pathname_prefix=prefix,
        # Notr taban: renk kararini tamamen static/tokens.css veriyor.
        # Faz 8 oncesi DARKLY (derlenmis koyu) vardi ve aydinlik temayi
        # imkansiz kiliyordu.
        external_stylesheets=[
            dbc.themes.BOOTSTRAP,
            dbc.icons.BOOTSTRAP,
        ],
        suppress_callback_exceptions=True,
        assets_folder=os.path.join(os.path.dirname(__file__), "assets"),
        title="RL Trading",
        update_title=None,
    )

    # FOUC engeli: <body> boyanmadan once temayi damgala (Faz 8, B.5)
    dash_app.index_string = _index_template()

    # ── Main layout ──────────────────────────────────────────────────────
    # Callable layout: her sayfa yuklemesinde yeniden uretilir; boylece
    # kenar cubugu aktif kullaniciyi ve rolune gore menuyu gosterebilir.
    def serve_layout():
        return html.Div(
            [
                dcc.Location(id="url", refresh=False),
                create_sidebar(),
                create_topbar(),
                # Yavas acilan sayfada (>=250 ms) eski icerik soluklasir ve gosterge doner (U10). Yalniz sayfa
                # degisiminde: sayfa icindeki geri cagrilar bu gostergeyi calistirmaz (target_components).
                dcc.Loading(html.Div(id="page-content", style=CONTENT_STYLE), type="circle", color=BLUE,
                            target_components={"page-content": "children"}, delay_show=250, show_initially=False,
                            overlay_style={"visibility": "visible", "opacity": 0.45}),
            ],
            style={"backgroundColor": BG, "minHeight": "100vh"},
        )

    dash_app.layout = serve_layout

    # ── Page routing callback ─────────────────────────────────────────────
    from dash import Input, Output

    @dash_app.callback(Output("page-content", "children"), Input("url", "pathname"))
    def display_page(pathname: str):
        """Route URL pathname to the correct page layout."""
        # Sayfa, yetki ve menu tek tablodan: dashboard/routes.py. URL'i elle yazan kullanici icin de kapali;
        # sayfanin okudugu API uclari ayrica rol ister.
        page, args = routes.match(pathname)
        if page is not None:
            if not routes.allowed(page, is_admin()):
                return html.Div(
                    [
                        html.H3("Yetkisiz erişim", style={"color": RED}),
                        html.P("Bu sayfa yalnızca araştırmacılar içindir.", style={"color": TEXT_MUTED}),
                    ],
                    style={"padding": "40px"},
                )
            return page_modules[page.module].layout(**args)
        old = routes.archived(pathname)
        if old:
            return html.Div([
                create_page_header("Bu sayfa arşivlendi", f"{old} · eski tek ajanlı modellerin sayfası"),
                html.P("Bu sayfa artık kullanılmıyor. İzlenen modeller Stratejiler sayfasında"
                       + (", araştırma sonuçları Araştırma bölümünde" if is_admin() else "")
                       + ". Eski dosyalarınız silinmedi."),
                dbc.Button("Başla sayfasına git", href=routes.PREFIX + "/", color="primary", size="sm"),
            ])
        return html.Div(
            [
                html.H3("404 – Sayfa bulunamadı", style={"color": RED}),
                html.P(f"Yol: {pathname}", style={"color": TEXT_MUTED}),
            ],
            style={"padding": "40px"},
        )

    # ── Register page-specific callbacks ─────────────────────────────────
    for module in page_modules.values():
        module.register_callbacks(dash_app)
    topbar.register_callbacks(dash_app)
    sidebar.register_callbacks(dash_app)

    return dash_app
