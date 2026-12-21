# CLAUDE.md — dashboard/ (Dash pano, tema, UI)

Kok `CLAUDE.md`'den tasindi; dashboard/ altinda calisirken yuklenir.

UI degisikliginden sonra `python tests/test_theme_contrast.py` ve `python tests/test_dash_props.py` calistir.

### Tema (Faz 8)
- **Renk degeri yalnizca `static/tokens.css`'te.** Sayfa/bilesen kodunda hex yasak;
  `tests/test_theme_contrast.py` kacaklari yakalar (`dashboard/pages/account.py` muaf —
  iki temanin onizlemesini ayni anda gostermek zorunda).
- Uc durum: `light` / `dark` / `system`. `system` = DOM'da damga YOK, karari
  `@media (prefers-color-scheme)` verir. Bu yuzden koyu blok tokens.css'te **iki kez**
  yazilir; ikisi ayrisirsa test kalir.
- **Tokenlar `--rlt-` onekli.** Dash DataTable kendi bundle'inda `--muted`,
  `--border`, `--accent` tanimliyor ve oneksiz adlari tablo icinde golgeliyor
  (tablo basligi 1.35:1 cikiyordu). Yeni token eklerken oneki koru.
- **Yeni bir `dcc.*` bileseni eklerken sinif ailesini custom.css'e bagla.**
  Dash surumleri DOM'u degistiriyor (`dcc.Dropdown` artik `button.dash-dropdown`,
  react-select degil); baglanmayan aile Dash'in kendi renginde kalir.
  `test_theme_contrast.py` bunu denetliyor.
- Tercih **hesaba** bagli (`users.theme`), cerez yalnizca okuma onbellegi.
  `rlt_theme` = tercih, `rlt_theme_r` = istemcinin cozdugu sonuc (Plotly icin sart).
- **DOM sabiti Plotly'ye verilmez**: `TEXT`, `BLUE` vb. artik `var(--token)` dizesi.
  Grafiklerde `plot_palette()` / `plot_rgba()` / `apply_theme_template()` kullan.
- Detay: `docs/development/phase-8-ui-theming.md`

### Ust cubuk ve bildirimler (Faz 8/G)
- Bilesen: `dashboard/components/topbar.py`. Kenar cubugu tam boy kalir, ust
  cubuk YALNIZCA icerik alanini kaplar (`theme.py::TOPBAR_STYLE`,
  `left: SIDEBAR_WIDTH`); `CONTENT_STYLE` ust boslugu `calc(54px + 24px)`.
- **Gorunum anahtari ust cubukta**, kenar cubugunda degil ve TEK KOPYA.
  `theme-toggle.js` `getElementById` kullaniyor; iki kopya olursa birine
  tiklaninca digerinin etiketi guncellenmez. Test DOM'da tam bir tane
  oldugunu denetliyor.
- **Sayfa eklemek = `dashboard/routes.py` tablosuna bir satir** (Faz 12 B2): yonlendirici, sayfa korumasi, menu, arama,
  kirinti ve siradaki adim oradan okur. `open_to_all` yazilmayan sayfa yalniz arastirmaciya acik; okudugu uclar da rol
  ister. `app.py`'ye tek tek koruma ya da `elif` yazma.
  Menu gruplari (Faz 12 E): `MAIN` basliksiz, `COLLAPSED` olanlar `<details>` ile kapali gelir, acik sayfanin grubunu istemci acar
  (`sidebar.OPEN_GROUP_JS`).
- **Arsivlenen alti sayfa** (Faz 12 E): kod `pages/archive/`, API yardimcilari `pages/archive/api.py`; pano yuklemez. Eski adres
  `routes.ARCHIVED` tablosundan "Bu sayfa arşivlendi" notu gosterir. Canli sayfa arsivden ice aktarmaz (`test_transport` 6b).
  Parametreli yol `<ad>` ile yazilir (`/portfolios/<pid>` -> `layout(pid=...)`); menude ve aramada cikmaz.
- Standart kullaniciya acik sayfada arastirma ucu cagirma ve arastirmaci sayfasina baglanti verme. Iki gorunumu olan tek sayfa
  ana sayfa: `home.layout` role gore `start_layout` / `research_layout`. Bekci `test_roles` 6.
- Bildirim zili yalniz arastirmacida (B3 karar 6).
- **API cagrisi `Result` doner** (Faz 12 C1, `api_client._fetch`): once `if not r.ok: return error_block(r, "X alınamadı")`
  (eylemde `error_alert`), sonra `r.data`. `r or {}` ve `if not r` TypeError verir: hata "kayit yok" gibi gorunmesin.
  `api_client`'taki her genel islev `Result` doner (`test_transport` 6a). Yeni geri
  cagirmayi `test_transport.scenarios()`'a ekle. Uzun surebilen uca `timeout=` ver: sure dolunca cagri birakilir.
- Geri cagirma 401 alirsa `assets/session-guard.js` sayfayi yeniler, sunucu girise yonlendirir; sayfada ayrica ele alma.
- **Bildirimler OLAY GUNLUGU DEGIL, DURUM OZETI**: `GET /api/account/notifications`
  yalniz is merkezinden (`app/services/jobs.py`: gunluk isin uyarilari, veri guncellemesi) uretir — kalici tablo, "okundu" isareti yok.
  Is bitince satir kendiliginden kaybolur.
- Veri tazeligi bilincli olarak KAPSAM DISI: `/trading/data/status` paneli
  CSV'den okuyor, 60 sn'de bir yoklanamaz.
- "Bitti" satirlari 12 saatlik pencereyle sinirli (`NOTIFY_RECENT_SECONDS`);
  zaman damgasi olmayan bitis HIC gosterilmez.
- **Bilinen ve KABUL EDILMIS davranis:** zil 60 sn'de bir yokladigi icin acik
  bir sekme sessiz yenilemeyi tetikler ve oturumu canli tutar. Ust sinir
  refresh token'in azami omru (`REFRESH_TOKEN_EXPIRE_DAYS`). Degistirmek
  gerekirse: cadansi dusur ya da zili yalnizca acilinca yoklat (rozet sayaci
  gider).

### Dar ekran (Faz 8/H)
- Telefon (390 px; Faz 12 E): `<=560px`'te tema dugmesi ikona iner, arama kalan yeri alir, zil listesi icerik genisligine yayilir. Yeni izgarada
  `minmax(min(100%, 300px), 1fr)` yaz; duz `minmax(300px, ...)` tasar. `tests/test_e2e_journeys.py` 7 her sayfayi olcer; genis tablo
  `.pf-scroll` icinde kayar.
- <=820px'de kenar cubugu 64px **ikon rayina** iner; masaustu degismez.
  Olculdu: 1280/1024/820/640'ta tasma veya yatay kaydirma YOK — sorun bozulma
  degil darlikti (640px'de menu ekranin %34'u).
- Menu etiketleri `nav-label` span'inde ki CSS yalnizca yaziyi gizleyebilsin;
  ipucu icin her madde `title` tasiyan bir Div'e sarili (**dbc.NavLink `title`
  kabul etmiyor** — verilince tum Dash agaci render edilemez, `/dash/` 500).
- **Medya sorgusu inline stili `!important` olmadan ezemez.** Konum/genislik
  `theme.py`'den inline geldigi icin ray kurallari `!important` kullanir;
  menu bosluklari bu yuzden inline'dan `#sidebar .nav-link` kuralina tasindi.
- Telefon boyu (<=480px) HEDEF DEGIL ve oyle iddia edilmiyor.

### UI icin Do NOT
- Sayfa/bileşen koduna hex renk yazma — `static/tokens.css`'e token ekle, kontrastı ölç
- Yeni bir `dbc` bileşeni eklerken **hesaplanmış stile bak**: dbc kendi renk
  varyant sınıfını basıyor (`DropdownMenu` → `btn-primary`, `Badge` → `bg-secondary`)
  ve aynı özgüllükteki kendi kuralımızı kaskadda yenebiliyor. Test seçicinin
  *var olduğunu* doğruluyor, *kazandığını* değil
- **`className` her `dbc` bileşeninde yok.** Dash tanımadığı kwarg'ı yok saymaz,
  `TypeError` fırlatır — hata da çalışma anında, callback gövdesinde patlar.
  `dbc.Spinner` → `spinner_class_name`, `dbc.NavLink` → `title` kabul etmiyor.
  `tests/test_dash_props.py` tüm çağrıları gerçek prop listesiyle karşılaştırır
- Plotly'ye `TEXT`/`BLUE` gibi DOM sabitlerini verme (bunlar `var()` dizesi, grafik siyah çizer)

### Arastirma sayfalari (Faz 12 E, B3 §4)
- **Basla** arastirmacida "Gunun durumu" listesidir (`home.day_rows`, saf): her satir isin yapildigi sayfaya baglanir, uyari
  gizlenmez, okunamayan durum gecerli satir uretmez. Buraya sonuc ya da grafik ekleme: M8 sonucu Deneyler'de.
- **Isler** (`pages/jobs.py`) tek is merkezi; gunluk is yalniz buradan elle baslatilir. Yeni uzun is eklenirse durumu ve gecmisi
  `app/services/jobs.py` uzerinden buraya ve zile gelir; sayfasina ayri yoklama yazma.
- **Nesiller** (`pages/generations.py`) durum gosterir, basarim gostermez: nesil karsilastirmasi ve yayimlama dugmesi YOK. Sabit
  bilgiler `snapshot.json` `nesiller`'den (build_guide: `marl/generations.py`, arsiv listeleri, eslik olcumleri).
- Gunluk isle ilgili ortak parcalar (durum metni, uyarilar, marj durumu, en erken okuma) `components/forward_view.py`.
- Sayfa gecis gostergesi `app.py`'de tek yerde (`dcc.Loading`, `target_components` yalniz `page-content`). Yeni sayfa durumu
  ilk geri cagirmayla okusun, `layout()` API cagirmasin (U10).

### Rehber sayfasi ve sozluk (K28)
- Icerik TEK KAYNAK `dashboard/content/guide.yaml` + `glossary.yaml` (imaja girer; `docs/` girmez). `pages/guide.py`
  kullanici kismini (herkes), `pages/experiments.py` arastirma kismini (akis, asamalar, deney kartlari) cizer. `docs/sozluk.md` URETILIR: YAML degisince `python scripts/build_guide.py`
  kos; `tests/test_guide.py` bayatligi yakalar. Elle yazilan icerikte deney sonucu sayisi YOK: kart sayilari
  `snapshot.json`'dan (uretilir; kaynak JSON + alan). Sayfa olcum dosyasi acmaz (imajda `docs/` yok).
- Terim capasi `#terim-<id>` (Rehber), deney capasi `#deney-<id>` (Deneyler); sinif ailesi `guide-` (custom.css, tema testinde taranir).

### M8 özeti (Faz 11 §3.14; Faz 12 E'den beri Deneyler sayfasında, `components/m8_results.py`)
- "En yüksek ortalama" bir SIRALAMA DEĞİL: M8 en iyi kolu seçmez. Öğrenen kolların en yükseği (boş kol hariç, negatif
  kontrol) aynı maliyetteki kural portföylerinin YANINDA gösterilir. İleri veri (126 seans dolmadan) "en iyi" seçiminde
  kullanılmaz.
- Sayılar `snapshot.json` `m8_ozet`'ten (build_guide üretir); sayfa ölçüm dosyası açmaz. M8 okuması değişirse
  `python scripts/build_guide.py`.
- Günlük işin saat damgaları saat dilimsiz; panoda `finished_trt` kullan (VDS UTC).

### Sade dil katmani (Faz 11 §3.18)
- Deneyler ve ileri test sayfasinin USTU alan disindan biri icin (hoca, yatirimci): sade cumle + sayi; ayrinti asagi
  dogru artar ("Ayrintilar" basligindan sonrasi akademik okur icin). Yeni bir sonuc eklerken once ustteki sade ozete
  bak, sonra ayrintiya koy.
- Strateji adlari ve tek cumlelik aciklamalar TEK YER `components/plain.py` (sade ad + teknik kod parantezde). Terim
  tanimi elle yazilmaz: `glossary.yaml` `sade` alanindan (`plain.how_to_read`).
- M8 sorulari (`m8_results.plain_answers`) sayiyi ve yaniti `snapshot.json` `m8_ozet`'ten hesaplar; H1/H2 "daha iyi
  portfoy seciyor" diye yazilmaz (M8 §7.3a). Kurallar > yapay zeka betimseldir, test edilmedi (§7.3b): notta kalir.
- Ileri veri: tablo/ozet SABIT sira, siralama ve "en iyi" yok; Sharpe 20 seanstan once "—"; esli fark betimsel.
- Aciklama isareti `plain.info(uid, term=|text=)`: uid sayfada TEKIL olmali (`sim-i-*`, `exp-i-*`); metin sozlukten
  ya da `plain.NOTES` (nasil okunur, sonuc sayisi YOK). Bilesen alamayan yerde (DataTable basligi) `plain.note_text`.
- Ozet grafik kareleri (Oynat) istemcide; noktalarin customdata[2] = strateji anahtari (tiklama `sim-focus`a yazar).

### Sanal portfoy sayfalari (Faz 12 D1)
- `pages/strategies.py`, `portfolios.py`, `portfolio_new.py`, `portfolio.py`; ortak parcalar (guncellik cipi, tablo, grafik, "Bu
  benzetim nasil calisir") `components/portfolio_view.py`, siniflar `pf-`. Kaynak yalniz `/api/marl/catalog` ve `/api/portfolios`.
- Kurallari API uygular; sayfa `can_cancel`, `close_date`, `limits`'e gore dugme cizer, kurali yeniden yazmaz.
- Nesiller karsilastirilmaz, siralama ve "en iyi" yok; 1/N ve al-tut cizgisi gizlenemez; 1/N portfoyunde fark karti yok; portfoy
  sayfasinda Sharpe yok (tasarim §2.5). `HOW` metnindeki maliyet koddaki sabitle ayni olmali (bekci `test_portfolios` 8).
- Islem sonrasi gecis `dcc.Location(refresh="callback-nav")`; adresteki `?strategy=` `url.search`'ten okunur.
- Sermaye metin alanidir (`parse_capital`): sayi alaninda "100.000" yuz lira okunurdu.

### Ikinci simulasyon (Faz 12 D2)
- Sayfa `pages/simulation_m9.py` (`/dash/simulation-m9`, kimlikler `sim9-`); cizim fonksiyonlari M8 sayfasinin saf
  fonksiyonlari (`simulation.py`), kopya yazma. Veri `forward_views.m9_*` -> `/api/marl/forward/m9/*`.
- M8 ile M9 ayni grafikte/tabloda KARSILASTIRILMAZ (nesil karsilastirmasi yok); M8 sayfasina yalniz baglanti.
  M8-son-nokta (m8final) M8 ileri okumasindan once hicbir yerde gorunmez (on kayit §4; veri katmani da vermez).
- Strateji adlari `plain.M9_STRATEGIES`, aciklama `plain.M9_EXPLAIN` (sayi YOK); urun notu `plain.NOTES['m9_product']`
  (on kayit §2: urun tablosu arastirma defterinden farklidir). Sayfa ARA GORUNUM (on kayit §9): okuma sayilmaz.
- Tek egitim satirlarinin (`policy/*`, `smooth/*`) Sharpe'i M8 ileri okumasina kadar YOK (K-F12-10; veri katmani
  `forward_views.M9_SHARPE_HIDDEN_KINDS`, `sharpe_hidden`). Sayfada degerden Sharpe yeniden hesaplama yazma.
- Menude Arastirma altinda "İleri test · M9". Faz 12 B2a'dan beri yalniz arastirmaciya
  (rota tablosunda `open_to_all` yok, uclar `RequireAdmin`; B3 karar 8).

### Performans (Faz 11 §3.19)
- `dcc.Store` icerigi tarayicida durur ve onu Input/State alan HER callback'te sunucuya GERI YUKLENIR (gövde
  sikistirilmaz). Buyuk veri (defter, gorunum) `components/srv_store.put(deger, **parametreler)` ile sunucuda; Store'a
  yalniz referans. Okurken `srv_store.get(ref, yeniden_kur)`: jeton duserse parametrelerden yeniden kurulur.
- Periyodik yenileme bir secim kutusunun `options`/`value`'suna giden Store'u yeniden yazmasin (tahmin sayfasi dersi:
  kullanicinin secimi her dakika sifirlaniyordu). Liste yalniz acilista; degisince olaya bagli tazele.
- Cok kareli Plotly animasyonunda kare KISMI olsun (yalniz degisen alanlar); tam izli kare 5x buyuk.

### Turkce metin ve bicim (Faz 11 §3.15)
- Ekranda gorunen metin Turkce karakterle yazilir; kimlik, className, value, API anahtari ASCII kalir.
- Para / yuzde / saat / is durumu `dashboard/components/fmt.py`'den (`money`, `signed_pct`, `dt_trt`, `status`).
  Sayfada `f"₺{x:,.2f}"` yazma. Kimlik kayitlari naive UTC: `dt_trt` TRT'ye cevirip "TRT" etiketiyle yazar.
- `<html lang="tr">` (app.py): CSS `text-transform: uppercase` i -> İ icin sart.
- `dcc.Dropdown` ic metinleri `components/dropdown_tr.py` varsayilanindan (sayi yer tutucusu `{num_selected}`);
  takvim ay/gun adlari `assets/datepicker-tr.js` (ceviri hedefi kaynak anahtarla CAKISMAMALI: "Sa" dersi).
- Dash 4 acilir liste/takvim DOM'u: `.dash-dropdown-*`, `.dash-options-list-*`, `td.dash-datepicker-calendar-date-*`.
  Yeni kural yazinca koyu temada hesaplanmis stile bak (beyaz arama kapsayicisi boyle bulundu).

### Veri sayfasi (Faz 11 §3.17)
- Veri haritasi `app/services/data_catalog.py` + `GET /api/trading/data/catalog` (ayni yanit `status`'u da tasir: tek istek).
  Yeni bir veri seti eklenirse katalogda grubuna ekle; "Bu sayfa: Guncelle" YALNIZ `/data/update`'in yazdiklari icin
  (test bunu denetler). M8 / ileri veri bu sayfadan guncellenmez.

### Uzun suren isler ve sayfa gezinmesi (ONEMLI)
- `display_page` yalnizca `page-content`'i degistirir; sayfa her gezinmede
  **yeniden uretilir**. `dcc.Interval(disabled=True)` + "yalnizca Baslat
  dugmesi acar" kalibi bu yuzden bozuk: baska sayfaya gidip donen kullanici
  surmekte olan isin ilerlemesini bir daha goremez.
- Kural: uzun suren bir isin sayfasi **acilista durumu sormali** ve yoklamayi
  ona gore acmali. Canli ornek `pages/jobs.py`: ilk geri cagirma `/api/jobs`'u okur, is surerken siklasir.
- Ayrica calisan isin kimligini yalnizca `dcc.Store`'da tutma — store da
  sifirlanir; kimlik backend'den geri bulunabilmeli.
- Yoklamayi is bitince KAPAT (`disabled=True`), yoksa sayfa acik kaldigi
  surece bos yere sorgu atar.
