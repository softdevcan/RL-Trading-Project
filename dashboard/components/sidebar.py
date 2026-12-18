"""Sol kenar cubugu (Faz 8, C.8).

Menu uc gruba ayrildi; duz bir 8 maddelik liste yerine ne aradigini bilen
kullanicinin dogrudan bulabilecegi bir yapi. Altta hesap satiri ve cikis.

Gorunum anahtari Faz 8/G'de ust cubuga tasindi (bkz. `topbar.py`).
"""

from dash import html
import dash_bootstrap_components as dbc

from dashboard.auth_context import current_user, display_name, is_admin
from dashboard.theme import BLUE, BORDER, TEXT, TEXT_MUTED, SIDEBAR_STYLE

# Gruplar sirayla cizilir; admin grubu yalnizca admin icin eklenir. `admin_only` isaretli madde de yalniz admine
# gorunur: kenar cubugu ve arama `visible_groups()`, sayfa korumasi (`app.py`) `ADMIN_ONLY_ROUTES` uzerinden ayni
# isaretten okur (Faz 12 B2a; B3 tasariminin tek rota tablosuna ilk adim).
NAV_GROUPS = [
    # Faz 11 §3.14: Simulasyon (M8 ileri veri testi) ana sayfanin hemen altinda; etiketler Turkce karakterle.
    ("Analiz", [
        {"label": "Dashboard", "icon": "bi bi-speedometer2", "href": "/dash/"},
        {"label": "Simülasyon", "icon": "bi bi-cash-coin", "href": "/dash/simulation"},
        # Faz 12 D2: ikinci simülasyon (M9); menünün yeniden düzeni E paketinde (K-F12-4). B2a (B3 karar 8): yalnız
        # araştırmacı; sayfa tek eğitim üyelerini gösterir, API uçları da RequireAdmin.
        {"label": "İkinci simülasyon", "icon": "bi bi-cash-stack", "href": "/dash/simulation-m9",
         "admin_only": True},
        {"label": "Rehber", "icon": "bi bi-book", "href": "/dash/guide"},
        {"label": "Modeller", "icon": "bi bi-diagram-3", "href": "/dash/models"},
        {"label": "Akademik", "icon": "bi bi-journal-bookmark", "href": "/dash/academic"},
    ]),
    ("İşlem", [
        {"label": "Günlük karar", "icon": "bi bi-graph-up-arrow", "href": "/dash/daily-trading"},
        {"label": "Tahmin", "icon": "bi bi-lightning-charge", "href": "/dash/prediction"},
    ]),
    ("Sistem", [
        {"label": "Eğitim", "icon": "bi bi-cpu", "href": "/dash/training"},
        {"label": "Veri", "icon": "bi bi-database", "href": "/dash/data"},
        {"label": "Hiperparametre", "icon": "bi bi-sliders", "href": "/dash/hyperopt"},
    ]),
]

ADMIN_GROUP = ("Yönetim", [
    {"label": "Kullanıcılar", "icon": "bi bi-people", "href": "/dash/users"},
])

ROLE_LABELS = {"admin": "Yönetici", "user": "Kullanıcı", "viewer": "İzleyici"}

# Yalniz admine acik sayfalar: Yonetim grubunun hepsi ve `admin_only` isaretli maddeler. Router bu kumeye bakar.
ADMIN_ONLY_ROUTES = frozenset(
    [item["href"] for _group, items in NAV_GROUPS for item in items if item.get("admin_only")]
    + [item["href"] for item in ADMIN_GROUP[1]]
)


def visible_groups(admin: bool | None = None) -> list:
    """Kullanicinin gordugu menu gruplari: `admin_only` maddeler ve Yonetim grubu yalniz admine.

    Kenar cubugu ve ust cubuk aramasi ayni listeyi kullanir ki yetkisi olmayan sayfa ikisinde de onerilmesin.
    """
    admin = is_admin() if admin is None else admin
    groups = [(title, [item for item in items if admin or not item.get("admin_only")])
              for title, items in NAV_GROUPS]
    return [(title, items) for title, items in groups if items] + ([ADMIN_GROUP] if admin else [])


def _nav_link(item: dict) -> html.Div:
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
                html.I(className=item["icon"]),
                html.Span(item["label"], className="nav-label"),
            ],
            href=item["href"],
            active="exact",
            className="sidebar-link",
        ),
        title=item["label"],
    )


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
    subtitle = ROLE_LABELS.get(role, role) if role else "Kimlik doğrulama kapalı"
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
    """Hesap satiri + cikis.

    Gorunum anahtari Faz 8/G'de ust cubuga tasindi: menunun dibi, sik
    kullanilan bir kontrol icin yanlis yerdi. Tek kopya var, cogaltilmadi.

    Hesap satiri her durumda cizilir; auth kapaliyken "Misafir" olur
    (gerekce `_account_link` docstring'inde).
    """
    user = current_user()

    rows = [_account_link(user or {})]

    if user:
        rows.append(
            html.Div(
                html.A(
                    [html.I(className="bi bi-box-arrow-right"),
                     html.Span("Çıkış", className="nav-label ms-1")],
                    href="/logout",
                    className="sidebar-logout",
                ),
                className="sidebar-controls",
            )
        )

    return html.Div(rows, className="sidebar-footer")


def create_sidebar():
    """Kenar cubugunu dondur.

    Not: Kullanici rozeti ve admin grubu role gore degistiginden layout,
    `app.py` icinde her sayfa yuklemesinde yeniden uretilir (callable layout).
    """
    groups = visible_groups()

    nav_children = []
    for title, items in groups:
        nav_children.append(html.Div(title, className="sidebar-group"))
        nav_children.extend(_nav_link(item) for item in items)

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
            _user_footer(),
        ],
        style={**SIDEBAR_STYLE, "paddingBottom": "120px"},
        id="sidebar",
    )
