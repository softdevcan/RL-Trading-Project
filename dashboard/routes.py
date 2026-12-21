"""Rota tablosu (Faz 12 B2; B3 belgesi §2 madde 2): panodaki her sayfanın TEK kaydı.

Yol, etiket, ikon, menü grubu, kimin açabildiği ve "sıradaki adım" burada durur. Yönlendirici ve sayfa koruması
(`app.py`), kenar çubuğu (`sidebar.py`), üst çubuğun kırıntısı, araması ve sıradaki adımı (`topbar.py`) bu tablodan okur.

Parametreli yol `<ad>` ile yazılır (`/portfolios/<pid>`): değer `match` ile ayrılır ve `layout(pid=...)` olarak verilir.
Böyle bir sayfa menüde ve aramada yer almaz. Sabit yol (`/portfolios/new`) parametreliden önce eşleşir.

`open_to_all` yazılmayan sayfa yalnız araştırmacıya açıktır: yeni sayfa kapalı başlar. Menüden gizlemek erişim denetimi
değildir; sayfanın okuduğu API uçları da rol ister (`app/main.py` `RESEARCHER_ONLY`, `app/api/routes/marl.py`).
"""
from __future__ import annotations

import re
from dataclasses import dataclass

PREFIX = "/dash"


@dataclass(frozen=True)
class Page:
    path: str                       # "/data"; ana sayfa "/"; parametreli "/portfolios/<pid>"
    module: str                     # dashboard/pages/<module>.py -> layout()
    label: str
    icon: str
    group: str                      # menü grubu (MAIN başlıksız); in_menu=False ise yalnız kırıntıda
    open_to_all: bool = False       # standart kullanıcı da açabilir
    in_menu: bool = True
    next: tuple | None = None       # sıradaki adım: (metin, ikon, yol)

    @property
    def href(self) -> str:
        return PREFIX + self.path

    @property
    def has_param(self) -> bool:
        return "<" in self.path


MAIN, RESEARCH, ADMIN, LEGACY = "", "Araştırma", "Yönetim", "Eski hat"
COLLAPSED = (RESEARCH, LEGACY)      # menüde kapalı gelen gruplar; açık sayfanın grubu kendiliğinden açılır (sidebar.py)

# Sıra = menü sırası (B3 §4, K-F12-4). "Eski hat": Faz 10 öncesi araştırma sayfaları, arşive kaldırılana kadar en altta.
PAGES = (
    Page("/", "home", "Başla", "bi bi-house", MAIN, open_to_all=True,
         next=("Stratejiler", "bi bi-collection", "/strategies")),
    Page("/strategies", "strategies", "Stratejiler", "bi bi-collection", MAIN, open_to_all=True,
         next=("Portföylerim", "bi bi-wallet2", "/portfolios")),
    Page("/portfolios", "portfolios", "Portföylerim", "bi bi-wallet2", MAIN, open_to_all=True),
    Page("/portfolios/new", "portfolio_new", "Portföy başlat", "bi bi-plus-circle", MAIN, open_to_all=True,
         in_menu=False),
    Page("/portfolios/<pid>", "portfolio", "Portföy", "bi bi-wallet2", MAIN, open_to_all=True, in_menu=False),
    Page("/guide", "guide", "Rehber", "bi bi-book", MAIN, open_to_all=True),
    # İki ileri test sayfası kolları ve tohumları gösterir: yalnız araştırmacı (Faz 12 D1; B3 karar 8)
    Page("/simulation", "simulation", "İleri test · M8", "bi bi-cash-coin", RESEARCH,
         next=("Nesiller", "bi bi-layers", "/research/generations")),
    Page("/simulation-m9", "simulation_m9", "İleri test · M9", "bi bi-cash-stack", RESEARCH,
         next=("Nesiller", "bi bi-layers", "/research/generations")),
    Page("/research/generations", "generations", "Nesiller", "bi bi-layers", RESEARCH,
         next=("Deneyler", "bi bi-clipboard-data", "/research/experiments")),
    Page("/research/experiments", "experiments", "Deneyler", "bi bi-clipboard-data", RESEARCH),
    Page("/data", "data", "Veri", "bi bi-database", RESEARCH, next=("İşler", "bi bi-list-task", "/research/jobs")),
    Page("/research/jobs", "jobs", "İşler", "bi bi-list-task", RESEARCH),
    Page("/users", "users", "Kullanıcılar", "bi bi-people", ADMIN),
    Page("/training", "training", "Eğitim", "bi bi-cpu", LEGACY,
         next=("Modelleri karşılaştır", "bi bi-diagram-3", "/models")),
    Page("/hyperopt", "hyperopt", "Hiperparametre", "bi bi-sliders", LEGACY,
         next=("Eğitime geç", "bi bi-cpu", "/training")),
    Page("/models", "models", "Modeller", "bi bi-diagram-3", LEGACY,
         next=("Günlük karar", "bi bi-graph-up-arrow", "/daily-trading")),
    Page("/daily-trading", "daily_trading", "Günlük karar", "bi bi-graph-up-arrow", LEGACY,
         next=("Akademik analiz", "bi bi-journal-bookmark", "/academic")),
    Page("/academic", "academic", "Akademik", "bi bi-journal-bookmark", LEGACY),
    Page("/prediction", "prediction", "Tahmin", "bi bi-lightning-charge", LEGACY,
         next=("Hiperparametre", "bi bi-sliders", "/hyperopt")),
    Page("/account", "account", "Hesabım", "bi bi-person", MAIN, open_to_all=True, in_menu=False),
)
BY_PATH = {p.path: p for p in PAGES}


def match(pathname: str | None) -> tuple[Page | None, dict]:
    """Tarayıcı yolu ("/dash/portfolios/ab12") -> (sayfa, {"pid": "ab12"}); bilinmeyen yol (None, {})."""
    path = pathname or ""
    path = (path[len(PREFIX):] if path.startswith(PREFIX) else path) or "/"
    if path in BY_PATH:
        return BY_PATH[path], {}
    for p in PAGES:
        m = re.fullmatch(re.sub(r"<(\w+)>", r"(?P<\1>[^/]+)", p.path), path) if p.has_param else None
        if m:
            return p, m.groupdict()
    return None, {}


def find(pathname: str | None) -> Page | None:
    return match(pathname)[0]


def allowed(page: Page, researcher: bool) -> bool:
    return researcher or page.open_to_all


def menu(researcher: bool) -> list:
    """[(grup, [Page, ...]), ...]: bu rolün menüde gördükleri, tablo sırasıyla."""
    groups: dict = {}
    for p in PAGES:
        if p.in_menu and allowed(p, researcher):
            groups.setdefault(p.group, []).append(p)
    return list(groups.items())


def next_step(page: Page | None, researcher: bool) -> tuple | None:
    """(metin, ikon, adres); hedef sayfa bu role kapalıysa None."""
    if page is None or page.next is None:
        return None
    text, icon, path = page.next
    return (text, icon, BY_PATH[path].href) if allowed(BY_PATH[path], researcher) else None
