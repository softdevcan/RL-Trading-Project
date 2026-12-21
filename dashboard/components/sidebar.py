"""Sol kenar cubugu (Faz 8, C.8).

Maddeler ve kimin gordugu `dashboard/routes.py` tablosundan (Faz 12 B2). Altta
hesap satiri, cikis ve calisan surum.

Gorunum anahtari Faz 8/G'de ust cubuga tasindi (bkz. `topbar.py`).
"""

from dash import Input, Output, dcc, html
import dash_bootstrap_components as dbc

from app import __version__
from app.auth.models import Role
from dashboard import routes
from dashboard.auth_context import current_user, display_name, is_admin
from dashboard.theme import BLUE, BORDER, TEXT, TEXT_MUTED, SIDEBAR_STYLE

def _nav_link(page: routes.Page) -> html.Div:
    """Menu maddesi.

    Etiket ayri bir span'de (`nav-label`): dar ekranda kenar cubugu ikon
    rayina inerken CSS'in yalnizca yaziyi gizleyebilmesi icin. Sarmalayici
    Div `title` tasiyor — rayda yalnizca ikon gorundugunde ipucu tek
    kalan ayirt edici. (dbc.NavLink `title` propunu kabul etmiyor; verilince
    tum Dash agaci render edilemiyor.)

    Bosluk/kenar bosluklari inline degil `#sidebar .nav-link` kuralinda:
    medya sorgusunun `!important` olmadan ezebilmesi icin.
    """
    return html.Div(
        dbc.NavLink(
            [
                html.I(className=page.icon),
                html.Span(page.label, className="nav-label"),
            ],
            href=page.href,
            active="exact",
            className="sidebar-link",
        ),
        title=page.label,
    )


def _group(title: str, pages: list, n: int) -> list:
    """Menu grubu. `routes.COLLAPSED` gruplari kapali gelir; acik sayfanin grubunu `OPEN_GROUP_JS` acar."""
    links = [_nav_link(p) for p in pages]
    if title not in routes.COLLAPSED:
        return ([html.Div(title, className="sidebar-group")] if title else []) + links
    return [html.Details([
        html.Summary([html.Span(title, className="nav-label"), html.I(className="bi bi-chevron-down")],
                     className="sidebar-group sidebar-group-toggle", title=title),
        *links,
    ], id=f"nav-group-{n}", className="sidebar-details")]


# Acik sayfayi iceren kapali grubu acar; kullanicinin actigi baska gruba dokunmaz.
OPEN_GROUP_JS = """function(path) {
  document.querySelectorAll('#sidebar details').forEach(function(d) {
    if (Array.prototype.some.call(d.querySelectorAll('a'), function(a) { return a.getAttribute('href') === path; })) {
      d.open = true;
    }
  });
  return window.dash_clientside.no_update;
}"""


def _initials(name: str) -> str:
    """Avatar icin en fazla iki harf. E-posta gelirse ilk harfi kullanilir."""
    parts = [p for p in (name or "").replace(".", " ").split() if p]
    if not parts:
        return "?"
    if len(parts) == 1:
        return parts[0][:2].upper()
    return (parts[0][0] + parts[-1][0]).upper()


def _account_link(user: dict) -> html.Div:
    """Hesabim'a giden acikca tiklanabilir satir.

    Onceki hali dusuk gorunurluktendi: yalnizca ad, `textDecoration: none`
    ile duz metin gibi duruyordu — link oldugu ancak uzerine gelinince
    anlasiliyordu. Simdi avatar + ad + rol + chevron, hover zemini ve
    `active="exact"` ile aktif sayfa vurgusu var (dbc aktif durumu
    dcc.Location'dan cozer, sunucu turu gerekmez).

    Auth KAPALIYKEN de cizilir ("Misafir"): o modda hesap yok ama Hesabim
    sayfasindaki gorunum tercihi calisiyor ve oraya baska giris yolu
    kalmiyordu. Yan fayda: `sidebar-account-name`/`-avatar` kimlikleri her
    zaman DOM'da, boylece ad guncelleme callback'i var olmayan bir bilesene
    yazmaya calismiyor.

    `title` sarmalayan Div'de: dbc.NavLink yalnizca sayili prop kabul ediyor
    (active/href/target/...), `title` verilince tum Dash agaci render
    edilemiyor — /dash/ 500 donuyordu. Sarmalayici ayni alani kapladigi icin
    ipucu davranisi degismiyor.
    """
    name = display_name()
    role = user.get("role")
    subtitle = Role.LABELS.get(role, role) if role else "Kimlik doğrulama kapalı"
    email = user.get("email", "")
    return html.Div(
        dbc.NavLink(
            [
                html.Span(_initials(name), id="sidebar-account-avatar",
                          className="account-avatar"),
                html.Span(
                    [
                        html.Span(name, id="sidebar-account-name",
                                  className="account-name"),
                        html.Span(subtitle, className="account-role"),
                    ],
                    className="account-text",
                ),
                html.I(className="bi bi-chevron-right account-chevron"),
            ],
            href="/dash/account",
            active="exact",
            className="sidebar-account",
        ),
        title=(f"{email} - Hesabım, görünüm ve güvenlik" if email
               else "Hesabım - görünüm ayarları"),
    )


def _user_footer():
    """Hesap satiri + cikis + calisan surum (her rolde).

    Gorunum anahtari Faz 8/G'de ust cubuga tasindi: menunun dibi, sik
    kullanilan bir kontrol icin yanlis yerdi. Tek kopya var, cogaltilmadi.

    Hesap satiri her durumda cizilir; auth kapaliyken "Misafir" olur
    (gerekce `_account_link` docstring'inde).
    """
    user = current_user()

    controls = [html.Span(f"v{__version__}", className="sidebar-version", title="Çalışan sürüm")]
    if user:
        controls.insert(0, html.A(
            [html.I(className="bi bi-box-arrow-right"), html.Span("Çıkış", className="nav-label ms-1")],
            href="/logout", className="sidebar-logout",
        ))

    return html.Div([_account_link(user or {}), html.Div(controls, className="sidebar-controls")],
                    className="sidebar-footer")


def create_sidebar():
    """Kenar cubugunu dondur.

    Not: Kullanici rozeti ve menu role gore degistiginden layout,
    `app.py` icinde her sayfa yuklemesinde yeniden uretilir (callable layout).
    """
    nav_children = []
    for n, (title, pages) in enumerate(routes.menu(is_admin())):
        nav_children.extend(_group(title, pages, n))

    return html.Div(
        [
            # Marka
            html.Div(
                [
                    html.Div(
                        [
                            html.I(className="bi bi-robot me-2",
                                   style={"color": BLUE, "fontSize": "19px"}),
                            html.Span("RL Trading", className="brand-text",
                                      style={"color": TEXT, "fontWeight": "700",
                                             "fontSize": "16px"}),
                        ],
                        style={"display": "flex", "alignItems": "center"},
                    ),
                    html.Small("by softdevcan", className="brand-text",
                               style={"color": TEXT_MUTED, "fontSize": "11px"}),
                ],
                style={
                    "padding": "20px 20px 16px",
                    "borderBottom": f"1px solid {BORDER}",
                    "marginBottom": "4px",
                },
            ),
            dbc.Nav(nav_children, vertical=True, pills=True),
            dcc.Store(id="sidebar-opened"),
            _user_footer(),
        ],
        style={**SIDEBAR_STYLE, "paddingBottom": "120px"},
        id="sidebar",
    )


def register_callbacks(app):
    app.clientside_callback(OPEN_GROUP_JS, Output("sidebar-opened", "data"), Input("url", "pathname"))
