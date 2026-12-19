"""Rota tablosu (Faz 12 B2; B3 belgesi §2 madde 2): panodaki her sayfanın TEK kaydı.

Yol, etiket, ikon, menü grubu, kimin açabildiği ve "sıradaki adım" burada durur. Yönlendirici ve sayfa koruması
(`app.py`), kenar çubuğu (`sidebar.py`), üst çubuğun kırıntısı, araması ve sıradaki adımı (`topbar.py`) bu tablodan okur.

`open_to_all` yazılmayan sayfa yalnız araştırmacıya açıktır: yeni sayfa kapalı başlar. Menüden gizlemek erişim denetimi
değildir; sayfanın okuduğu API uçları da rol ister (`app/main.py` `RESEARCHER_ONLY`, `app/api/routes/marl.py`).
"""
from __future__ import annotations

from dataclasses import dataclass

PREFIX = "/dash"


@dataclass(frozen=True)
class Page:
    path: str                       # "/data"; ana sayfa "/"
    module: str                     # dashboard/pages/<module>.py -> layout()
    label: str
    icon: str
    group: str                      # menü grubu; in_menu=False ise yalnız kırıntıda
    open_to_all: bool = False       # standart kullanıcı da açabilir
    in_menu: bool = True
    next: tuple | None = None       # sıradaki adım: (metin, ikon, yol)

    @property
    def href(self) -> str:
        return PREFIX + self.path


# Sıra = menü sırası. Menünün yeniden düzeni E paketinde (K-F12-4).
PAGES = (
    Page("/", "home", "Dashboard", "bi bi-speedometer2", "Analiz", open_to_all=True,
         next=("Simülasyon", "bi bi-cash-coin", "/simulation")),
    # Vitrin sayfası gelene kadar (D1) standart kullanıcıya açık; M9 sayfası değil (B2a, B3 karar 8)
    Page("/simulation", "simulation", "Simülasyon", "bi bi-cash-coin", "Analiz", open_to_all=True,
         next=("M8 sonuçları (Rehber)", "bi bi-book", "/guide")),
    Page("/simulation-m9", "simulation_m9", "İkinci simülasyon", "bi bi-cash-stack", "Analiz"),
    Page("/guide", "guide", "Rehber", "bi bi-book", "Analiz", open_to_all=True),
    Page("/models", "models", "Modeller", "bi bi-diagram-3", "Analiz",
         next=("Günlük karar", "bi bi-graph-up-arrow", "/daily-trading")),
    Page("/academic", "academic", "Akademik", "bi bi-journal-bookmark", "Analiz"),
    Page("/daily-trading", "daily_trading", "Günlük karar", "bi bi-graph-up-arrow", "İşlem",
         next=("Akademik analiz", "bi bi-journal-bookmark", "/academic")),
    Page("/prediction", "prediction", "Tahmin", "bi bi-lightning-charge", "İşlem",
         next=("Hiperparametre", "bi bi-sliders", "/hyperopt")),
    Page("/training", "training", "Eğitim", "bi bi-cpu", "Sistem",
         next=("Modelleri karşılaştır", "bi bi-diagram-3", "/models")),
    Page("/data", "data", "Veri", "bi bi-database", "Sistem", next=("Eğitime geç", "bi bi-cpu", "/training")),
    Page("/hyperopt", "hyperopt", "Hiperparametre", "bi bi-sliders", "Sistem",
         next=("Eğitime geç", "bi bi-cpu", "/training")),
    Page("/users", "users", "Kullanıcılar", "bi bi-people", "Yönetim"),
    Page("/account", "account", "Hesabım", "bi bi-person", "Hesap", open_to_all=True, in_menu=False),
)
BY_PATH = {p.path: p for p in PAGES}


def find(pathname: str | None) -> Page | None:
    """Tarayıcı yolu ("/dash/data") -> sayfa; bilinmeyen yol None."""
    path = pathname or ""
    path = path[len(PREFIX):] if path.startswith(PREFIX) else path
    return BY_PATH.get(path or "/")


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
