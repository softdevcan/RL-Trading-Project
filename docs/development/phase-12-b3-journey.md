# Faz 12 B3 — Hedef yolculuk ve bilgi mimarisi

**Durum:** v1.0 ONAYLANDI (2026-12-18) · Fable kapısı G-B: **GEÇTİ** (ikinci okuma; §11) · kullanıcı onayı (B4):
**verildi**, sekiz kararın hepsi önerildiği gibi (§9; plan §9.2.16, K-F12-11…13) ·
plan [phase-12-plan.md](phase-12-plan.md) §4 B3
**Girdiler:** canlı denetim [phase-12-ux-audit.md](phase-12-ux-audit.md) v0.4 (U1–U39), benzer ürünler
[phase-12-b1-benchmarks.md](phase-12-b1-benchmarks.md) (15 kalıp), plan §1 (K-F12-1…10), §2, §4 B–E.
**Ölçümler:** [measurements/phase12-b3/](measurements/phase12-b3/)
- `inventory.json`: A0 envanter betiği (`scripts/audit/inventory_ui_api.py`) bugünkü ağaçta (commit dc0dd98). 90 uç,
  13 sayfa, iki bileşen (üst çubuk, menü) ve `app.py`.
- `route_classes.json`: her ucu kullanan sayfalar ve B3 kararı (`scripts/audit/b3_route_classes.py`).
  Belgedeki uç sayıları bu dosyadan; elle sayılmadı.

**Kural:** Rol değişikliği (§2), kaldırma listesi (§6) ve karar noktaları (§9), Fable kapısı G-B ve kullanıcı onayı
(B4) olmadan uygulanmazdı; ikisi de 2026-12-18'de tamamlandı. Uygulama §8 sırasıyla yapılır, her adım kendi PR'ında.

## 0. Özet

Hedef: yeni bir kullanıcı ilk girişte nereden başlayacağını ve simülasyona hangi adımlarla ulaşacağını görsün.
Araştırmacı da kendi işini ayrı bir bölümde bulsun.

- **Standart kullanıcı dört menü maddesi görür:** Başla, Stratejiler, Portföylerim, Rehber; altta Hesabım. Araştırma
  ekranlarını görmez. Adresi elle yazsa da sayfa açılmaz, API de vermez.
- **Simülasyona giden yol:** hesap (araştırmacı açar) → ilk girişte parola → Başla listesi → Stratejiler'den birini seç
  → "Bu stratejiyle portföy başlat" (strateji, sermaye, başlangıç) → Portföylerim'de her akşam izle.
- **Araştırmacı** ayrıca iki bölüm görür: "Araştırma" (İleri testler, Nesiller, Deneyler, Veri, İşler) ve "Yönetim"
  (Kullanıcılar).
- **Kalkanlar:**
  - K-F12-5'in dört sayfası (Eğitim, HPO, Modeller, Günlük karar).
  - Öneri olarak iki sayfa daha: Akademik (yalnız SB3 sonuç dosyasını okuyor) ve Tahmin (MARL hattı kullanmıyor; §5.2).
  - Sonuç: 13 sayfadan 6'sı kalkar. Bugünkü kullanıma göre 90 uçtan 54'ü kalkar, 36'sı kalır; yeni tasarımın
    değişikliğiyle 55 kalkar, 35 kalır (§6.2).
- **Yetki sadeleşir:** arşivden sonra `RequireWriter`'ın tek kullanıcısı veri güncellemesi kalıyor; o da araştırmacıya
  geçer. Standart kullanıcının tek yazma işi kendi portföyüdür (§2).
- **Önce gelmesi gereken (B2a):** bugün her girişli hesap M9'un iki ucundan tek eğitimlerin günlük serisini alabiliyor;
  K-F12-10'un gizlemesi yalnız tablo sütununda (§2 madde 4). M9 ileri verisi 2027-01-04'te birikmeye başlıyor. Bu iki
  ucun ve M9 sayfasının araştırmacıya alınması o günden önce önerilir (karar 8).
- **Karar bekleyen sekiz nokta** §9'da, her biri öneriyle.

## 1. Kapsam defteri

**Yapıldı:**
- girdilerin okunması;
- envanterin bugünkü ağaçta yeniden üretilmesi ve uçların sınıflanması;
- MARL hattının tahmin ve veri bağımlılığının koddan denetlenmesi (§5.2);
- metin tel çerçeveler (§3, §4).

**Yapılmadı:**
- Tarayıcıyla gezinti: bu makinede tarayıcı aracı yok. A'nın tarayıcı isteyen kalan işleri (dört durum matrisi,
  akışlar, A3 yeniden ölçüm) iş bilgisayarında.
- Kullanıcı testi.
- Önceki turun kimliklerinin (C1–C3, C7, P1–P9, T1, D4–D6) satır satır eşlemesi. Ayrıntı iş bilgisayarındaki
  yerel denetim belgesinde; burada plan §4 C'deki alan eşlemesi kullanıldı (§7).
- D1'in veri modeli ve API'si: D1 tasarımı ayrı bir belge olacak.
- Playwright kurulumu (E).

**Sınır:** statik envanter, tarayıcının, formların ya da Docker'ın doğrudan çağırdığı uçları "sayfasız" sayar (giriş,
çıkış, sağlık, tema tercihi). Kaldırma listesinde bunlar tek tek ayıklandı (`b3_route_classes.py` içindeki kurallar).

## 2. Roller ve yetki (B2'nin uygulanışı)

| Saklanan rol | Yeni etiket | Görür | Yazabilir |
|---|---|---|---|
| `admin` | Araştırmacı | her şey | veri güncelleme, ileri işi elle çalıştırma, kullanıcı yönetimi, kendi portföyleri |
| `user` | Kullanıcı | Başla, Stratejiler, Portföylerim, Rehber, Hesabım | yalnız kendi hesabı ve portföyleri |
| `viewer` | (kalkar) | `user`'a taşınır | — |

1. **Şema aynı kalır** (K-F12-6). Göç: `viewer` hesapları `user` olur. Rol erişim belirtecinde taşındığı için bu
   hesapların oturumları kapatılır.
2. **Sayfa düzeyinde koruma:** bugün yalnız `/users` korunuyor ([app.py:197](../../dashboard/app.py#L197)). Yeni
   düzende her rota tek bir **rota tablosunda** durur: yol, etiket, bölüm, rol.
   - `display_page` sayfa korumasını bu tablodan uygular.
   - Menü, arama paleti, kırıntı ve "sıradaki adım" da aynı tablodan üretilir. Bugün bunlar üç ayrı listede
     (`sidebar.NAV_GROUPS`, `topbar.ROUTE_INDEX`, `topbar.NEXT_STEP`) ve rol bilgisi taşımıyor (U5).
3. **API düzeyinde koruma:** menüden gizlemek erişim denetimi değildir.
   - Araştırma sayfalarının okuduğu ve yazdığı her uç araştırmacı bağımlılığı taşır.
   - Arşivden sonra `RequireWriter`'ın kalan tek kullanıcısı `POST /api/trading/data/update`
     (`route_classes.json` → `require_writer_kept`). Bu uç araştırmacıya geçer, `RequireWriter` emekliye ayrılır.
   - Standart kullanıcının tek yazma işi D1 portföyleridir. Onlar için dar, yeni bir bağımlılık eklenir: oturum
     sahibi = portföy sahibi.
   - Veri okuma uçları (`data/catalog`, `data/list`, `data/earliest`, `data/status`) bugün yalnız genel giriş
     kapısından geçiyor; rol bağımlılığı yok (`route_classes.json` `deps: []`, `app/auth/middleware.py`). Araştırmacı
     bağımlılığı alırlar.
4. **İleri test uçları araştırmacıya geçer** (G-B bulgu 1):
   - Bugün beş uç yalnız `CurrentUser` taşıyor, yani her girişli hesaba açık: `forward/view`, `forward/product`,
     `forward/m9/view`, `forward/m9/product`, `forward/status` ([marl.py](../../app/api/routes/marl.py)).
   - Görünüm uçları bütün görünür stratejilerin günlük serisini (getiri, değer, devir) veriyor
     ([forward_views.py:389](../../marl/forward_views.py#L389)). Ürün uçları `sid`'i yalnız "bilinen strateji mi" diye
     denetliyor ([forward_views.py:259](../../marl/forward_views.py#L259), 454).
   - Sonuç: M9 tek eğitim üyelerinin (`policy/m9/...`) serisi, dolayısıyla Sharpe'ı, her girişli hesaptan
     hesaplanabiliyor. K-F12-10'un gizlemesi yalnız tablo sütununda (`sharpe_hidden`); "API de vermez" sözü seri için
     tutmuyor.
   - Beş uç da araştırmacıya geçer. Standart kullanıcı için dar bir katalog ucu yazılır: yalnız §3.1'deki stratejileri
     ve kullanıcının kendi portföylerini verir; yükte üye, tohum ya da kol anahtarı yoktur.
   - D1'in portföy ucu `sid`'i istemciden almaz; sunucuda katalog beyaz listesinden doğrular.
   - K-F12-10'un gizlemesi araştırmacı görünümünde aynen sürer.
   - **Zamanlama (B2a, karar 8):** M9'un iki ucu ve `/dash/simulation-m9` sayfası 2027-01-04'ten önce araştırmacıya
     alınır (uçlara `RequireAdmin`, sayfaya koruma, menüde gizleme). M8'in uçları ara dönemde açık kalabilir: M9
     defterine erişim vermiyorlar ve standart kullanıcının bugünkü M8 sayfası yeni vitrin gelene kadar çalışır.
   - Ara dönemde açık kalan `forward/status`, M9 işinin durumunu da taşıyor (`generations.m9`). Alanları: available,
     forward_start, generation, label, product_sid, read_sessions ve son çalışma kaydı; getiri ya da Sharpe türü alan
     yok (`marl/forward_m9.py` `status()`, bugünkü ağaç). B2a PR'ı bunu bir testle sabitler; böyle bir alan eklenirse
     `generations` standart role verilmez.
   - `/api/marl/forward/status` bugün her oturuma iş ayrıntısını, uyarıları ve 300 karaktere kadar hata metnini
     veriyor ([marl_forward.py](../../app/services/marl_forward.py) `info()`). Bu uç da araştırmacıya geçer.
     Standart kullanıcının güncellik çipi, katalog ucundaki tek bir alandan beslenir: son başarılı güncellemenin
     günü ve rengi.
   - `/api/trading/health` yalnız `{"status": "healthy", "timestamp"}` döndürüyor ve yeni tasarımda kullanılmıyor.
     E'de kalkar; sağlık için kökteki `/health` yeter.
5. **Kendi kendine kayıt yok:** hesabı araştırmacı açar (U31 korunur).
6. **Güvenlik önkoşulu:** S1 ve P8, B2'den önce ya da onunla birlikte düzeltilir. Ayrıntılar yerel belgede.

## 3. Standart kullanıcı yolculuğu

| # | Adım | Sayfa | Kullanıcı ne görür | Boş / hata durumunda | Sonraki |
|---|---|---|---|---|---|
| 1 | Hesap | Yönetim › Kullanıcılar (araştırmacı) | — (geçici parola bir kez gösterilir) | — | giriş |
| 2 | İlk giriş | `/login` → `/change-password` | Türkçe karakterli formlar (U1) | yanlış parola: nedeni | Başla |
| 3 | Başla | `/dash/` | dört adımlı liste, canlı durumlu (B1 kalıp 15); varsa portföy kartları; güncellik çipi | çip sarı/kırmızı: "son başarılı güncelleme N gün önce" (iş ayrıntısı yok) | Stratejiler |
| 4 | Stratejiler | `/dash/strategies` | nesil başına bir blok: özet grafik ve sabit sıralı tablo (§3.1) | "henüz ileri veri seansı yok", "veri alınamadı" ve "süzgeçle boş" ayrı yazılır | sihirbaz |
| 5 | Portföy başlat | `/dash/portfolios/new` (Stratejiler'den strateji seçili açılır) | üç alan ve onay özeti (§3.2) | geçersiz alan: hangi alan, neden | portföy |
| 6 | Portföy | `/dash/portfolios/<id>` | değer, kıyas çizgileri, eldeki hisseler, gün özeti (§3.3) | başlamadıysa: "ilk işlem günü 4 Oca; o akşam görünür" | — |
| 7 | İzleme | Başla ve Portföylerim | her akşam günlük işten sonra güncellenir | güncellik çipi | — |
| — | Öğrenme | `/dash/guide` | ne yapar, ne değildir, simülasyon nasıl okunur, sözlük, SSS | — | — |

Başla listesinin durumu veriden okunur, ziyaret izlenmez:
- 1. ve 2. adım, en az bir portföy varsa tamamdır.
- 3. adım, portföyün ilk seansı deftere girince tamamdır.
- 4. adım her zaman bağlantıdır.

### 3.1 Stratejiler (vitrin) ve katalog

- **Nesiller ayrı bloklarda gösterilir:** M8'in ileri testi 2026-11-23'te başladı, M9'unki 2027-01-04'te başlıyor.
  İkisi aynı tabloda ya da grafikte karşılaştırılmaz.
  - Gerekçe: pencereleri farklı; karşılaştırma yalnız aynı pencere ve maliyette yapılır (`forward_views` kuralı,
    [marl/CLAUDE.md](../../marl/CLAUDE.md)).
  - Plan §4 D2: "Arayüzde nesil karşılaştırması M9 var olana kadar yapılmaz." Bir nesil karşılaştırma görünümü
    gerekirse araştırma tarafında ayrıca tasarlanır; vitrine girmez.
- **Her blokta tek bir öğrenen strateji ve dört kural portföyü vardır**, sabit sırada:
  - M9: ürün portföyü `ensemble/m9/g201`. Ön kaydın K-F4-2'si; dört tohumun hedef ortalaması.
  - M8: `M-none` kolu, tohum 201 (karar 4).
    - Kol K-F11-1'in varsayılanı: 2026-11-22'de, ilk ileri günden (2026-11-23) önce belirlendi.
    - Tohum kuralı (kolun ilk tohumu) mekanik ve başarıdan bağımsız. Ama koda ilk ileri günden iki gün sonra girdi
      (`git log -S"s[0]" -- dashboard/pages/simulation.py` → 41ee9b9, 2026-11-25). Ürün kuralı olarak da 19 ileri seans
      göründükten sonra, bu belgeyle yazıya geçiyor. Bu, vitrinde ve okumada beyan edilir.
    - Sayfanın kendi notu, tek tohumla kolların kol ortalamasının tersi bir sıra verebildiğini kaydediyor
      ([simulation.py:198-199](../../dashboard/pages/simulation.py#L198-L199)). Bu yüzden M8 bloğunda işlem görmeyen
      bir başvuru çizgisi de durur: "12 eğitimin ortalaması" (K-F11-1'in varsayılan görünümü; bugün herkese açık).
      M8 ileri defterinde topluluk yok.
  - Kurallar: 1/N, al-tut, min-varyans, HRP.
  - Sıralama ve "en iyi" yoktur. Kural satırları her zaman görünür (B1 kalıp 5).
- **Sütunlar:** maliyet sonrası toplam getiri, Sharpe (20 seanstan önce "—"), azami düşüş, devir, ileri seans sayısı.
  Tabloda bütün satırlar aynı biçimdedir; öğrenen strateji renkle öne çıkarılmaz.
- **Özet grafik:** başlığı "İleri test başından beri 100.000 TL'nin seyri". Bu neslin ileri penceresidir, kullanıcının
  portföyü değildir. Kullanıcının seçtiği satır renkli, diğerleri gri. 1/N kıyas çizgisi hep çizilir ve gizlenemez (B1
  kalıp 4); ileri testin başladığı gün dikey çizgiyle işaretlenir (kalıp 7).
- **Tablonun altında, açılır panelin dışında**, plan D1'in cümlesi: "M8'in kat değerlendirmesinde, 20 bps'de 6 kat
  ortalamasında hiçbir öğrenen kol kural portföylerini geçmedi" (Faz 11 planı §0 madde 3; M8 §7.3 b). Sayılar elle
  yazılmaz; `snapshot.json` `m8_ozet`'ten gelir (`scripts/build_guide.py`).
- **Standart kullanıcı tohum, kol, topluluk üyesi ya da "tek eğitim" satırı görmez.** Bu iki şey sağlar:
  - K-F12-10 bu sayfada sağlanır, çünkü M9'un birincil test istatistiği üye satırları olmadan hesaplanamaz. API
    tarafı §2 madde 4 ile sağlanır.
  - Denetimde görülen "tohum (12 eğitimden hangisi)" sorusu standart kullanıcıya hiç sorulmaz.
- **"Bu benzetim nasıl çalışır" paneli** (B1 kalıp 14):
  - 20 bps gidiş-dönüş işlem maliyeti (`sim_ledger.COST_BPS_ROUNDTRIP`);
  - karar t kapanışında alınır, t+1 açılışında yürütülür (M2 tasarımı §2.2, K12);
  - tam sayı lot, %10 fiyat marjı, temettünün işlenişi, sanal para;
  - geçmiş başarı güvence değildir; M8 ve M9 portföylerinin farkı ön kayıtlı bir karşılaştırma değildir.

```
┌ Stratejiler ─────────────────────────────────────── Günlük güncelleme: 17 Ara 19:07 ✓ ┐
│ [ M8 · ileri test 23 Kas 2026'dan · 19 seans ]  [ M9 · ileri test 4 Oca 2027'den ]     │
│ İleri test başından beri 100.000 TL: seçili satır (renkli) · diğerleri (gri) · ▏başladı  │
│ ┌──────────────────────────┬────────┬────────┬────────┬───────┬────────────────────┐ │
│ │ Strateji (sabit sıra)    │ Getiri │ Sharpe │ Düşüş  │ Devir │                    │ │
│ │ Öğrenen · M8 (1 eğitim)  │ +x,x%  │   —    │ −y,y%  │  z,z  │ [Portföy başlat]   │ │
│ │ 1/N · eşit ağırlık       │  ...   │   —    │  ...   │  ...  │ [Portföy başlat]   │ │
│ │ Al-tut                   │  ...   │   —    │  ...   │  ...  │ [Portföy başlat]   │ │
│ │ Min-varyans              │  ...   │   —    │  ...   │  ...  │ [Portföy başlat]   │ │
│ │ HRP                      │  ...   │   —    │  ...   │  ...  │ [Portföy başlat]   │ │
│ └──────────────────────────┴────────┴────────┴────────┴───────┴────────────────────┘ │
│ Sıralama değildir. Sharpe 20 seanstan önce gösterilmez.                                │
│ M8'in kat değerlendirmesinde hiçbir öğrenen kol kuralları geçmedi (sayılar m8_ozet'ten). │
│ ┄ 12 eğitimin ortalaması (işlem görmez)                   ▸ Bu benzetim nasıl çalışır? │
└────────────────────────────────────────────────────────────────────────────────────────┘
```

### 3.2 Portföy başlat (sihirbaz; B1 kalıp 2, 3)

- **Üç alan:**
  - strateji (katalogdan);
  - sermaye (varsayılan 100.000 TL);
  - başlangıç: varsayılan ve öneri, bir sonraki işlem günü. M9 için en erken 2027-01-04.
- **Başlangıç ve sermaye sonradan değiştirilemez.** "Kapat ve yeniden başlat" yeni bir portföy açar. Kapanan portföy
  listede varsayılan olarak görünür kalır, gizlenmez: düşüşten sonra sıfırlamak geçmişi silmez.
- **Geçmiş bir başlangıç günü** karar 5'e bağlı (§9). Öneri: v1'de izin verilmez.
- **Onay özeti:** neyin benzetildiği ve neyin benzetilmediği (B1 kalıp 14); "M8 ve M9 portföylerinin farkı ön kayıtlı
  bir karşılaştırma değildir" cümlesi. Kalıcı "Sanal para" etiketi.

### 3.3 Portföy sayfası

```
┌ M9 ürün portföyü · Sanal para · başlangıç 4 Oca 2027 ──────── fiyatlar 17 Oca itibarıyla ┐
│ Değer 101.234 TL │ Toplam +1,2% │ 1/N'e göre −0,3 puan │ Azami düşüş −2,1% │ 10 seans      │
│ Grafik: portföy (düz) · 1/N ve al-tut (gri, gizlenemez) · ▏başlangıç                     │
│ Eldeki hisseler: sembol · lot · ort. maliyet · son fiyat · gün K/Z · toplam K/Z           │
│ Gün özeti (gün seçici): emirler · hisse katkısı · faiz · komisyon                         │
│ [Kapat ve yeniden başlat]                                                                │
└──────────────────────────────────────────────────────────────────────────────────────────┘
```

- Gün özeti ve eldeki hisseler bugünkü `forward_views.daily_book`'tan gelir: lot, ortalama maliyet, gerçekleşen K/Z ve
  katkı özdeşliği (`test_marl_sim_book`).
- Portföy, ortak ileri defterin üstünde tam sayı lotla kurulan türetilmiş bir görünümdür. Çalışma alanında yalnız
  (strateji, sermaye, başlangıç) saklanır; araştırma deposuna asla yazılmaz (plan D1).
- "1/N'e göre" farkı yalnız portföyün kendi neslinin 1/N'iyle hesaplanır.
- **D1'e devredilen eksik:** bugünkü ürün uçları (`/forward/product`, `/forward/m9/product`) yalnız neslin ileri
  penceresinin başından hesaplıyor; başlangıç günü parametresi yok. D1'in ucu bunları çağırmaz; `sid`'i katalog beyaz
  listesinden alır (§2 madde 4).

### 3.4 Başla (standart kullanıcı)

```
┌ Başla ─────────────────────────────────────────── Günlük güncelleme: 17 Ara 19:07 ✓ ┐
│ Sanal parayla simülasyona dört adımda başlayın                                        │
│  ✓ 1  Stratejilere bakın                                → Stratejiler                │
│  ✓ 2  Birini seçip portföy başlatın                     → Portföy başlat             │
│  ○ 3  İlk işlem gününü bekleyin (4 Oca; o akşam görünür)                             │
│  ·  4  Her akşam sonucu izleyin                         → Portföylerim               │
│ Portföylerim (nesle göre; nesiller arası fark gösterilmez)                            │
│  M9 · [ ürün · 100.000 TL · başlamadı (4 Oca) ]                                       │
│  M8 · [ 1/N · 50.000 TL · 3 seans · +0,4% ]                                           │
│ Bu sistem ne yapar? (üç cümle, Rehber'e bağlantı)                                     │
└───────────────────────────────────────────────────────────────────────────────────────┘
```

- **Portföylerim nesle göre gruplanır** (G-B bulgu 2). Nesiller arası fark göstergesi üretilmez; her kart yalnız
  kendi neslinin 1/N'ine göre fark gösterir.
- Bu bir sınırlamadır, tam önlem değildir: aynı gün başlatılan bir M8 ve bir M9 portföyü yine yan yana görünür. Bu,
  M9 ön kaydının K2 karşılaştırmasının yakın bir vekilidir. K2'de M9 topluluğu M8'in son kontrol noktalarının
  topluluğuyla karşılaştırılır; ön kayıt §4'e göre bu tablolar M8'in ileri okumasından önce üretilmez. Burada
  seçilmiş kontrol noktasından tek bir M8 tohumu var. Ön kayıttaki "pano ara görünümü" maddesi kapsamında kalır:
  ara okuma sayılmaz, hiçbir karar ona göre değişmez, okumada beyan edilir.

## 4. Araştırmacı yolculuğu

| # | Adım | Nerede | Not |
|---|---|---|---|
| 1 | Günün durumu | Başla (araştırmacı görünümü, §4.1) | Faz 11 §3.20 gereği uyarılar gizlenmez; yalnız burada ve İşler'de |
| 2 | Veri | Araştırma › Veri | katalog (4 grup), "MARL paneli için hazır mı?" denetimi (B1 kalıp 11: her hisse 2013-06'dan, son seans, boşluk), Güncelle |
| 3 | Eğitim | ev makinesinde betikle | pano eğitim başlatmaz (K-F12-3, K-F12-5); önce tek komutluk kurulum denetimi (U2) |
| 4 | Değerlendirme | betikle; sonuçlar Araştırma › Deneyler'de | deney kartları (`snapshot.json`), kullanılan deneme sayısı (DSR'ı besler; B1 kalıp 9), PBO |
| 5 | Ön kayıt ve yayımlama | belge ve betik protokolü; pano Nesiller'de durumu gösterir | aşağıdaki nota bakın |
| 6 | İleri test izleme | Araştırma › İleri test · M8 / M9 | bugünkü iki simülasyon sayfasının araştırma ayrıntısı: kollar, tohumlar, üyeler, dağılım, eşli fark; K-F12-10 sürer |
| 7 | Vitrine giriş | Stratejiler | yeni nesil yalnız ön kayıtlı ürün portföyüyle ve dondurma etiketinden sonraki ilk seanstan girer |
| 8 | İşler | Araştırma › İşler | tek iş merkezi (B1 kalıp 13): M8 ve M9 günlük iş geçmişi, veri güncellemeleri, "Şimdi çalıştır" |
| 9 | Hesaplar | Yönetim › Kullanıcılar | hesap aç, rol, parola sıfırla, denetim kaydı |

**Yayımlama neden düğme değil:** yayımlama bir araştırma protokolüdür:
1. ön kayıt etiketi;
2. dondurma ve arşiv;
3. sunucuda eşlik denetimi;
4. dağıtım (F4–F6; [ci-cd.md](../deployment/ci-cd.md) §4).

Bir düğme bu sırayı atlatabilir; denetim de "yayımla" sözünü bu yüzden protokole bağladı. Pano yalnız protokolün
durumunu gösterir (§4.2) ve protokol belgesine bağlantı verir.

### 4.1 Başla (araştırmacı görünümü)

```
┌ Başla · araştırmacı ───────────────────────────────────────────────────────────────────┐
│ Günün durumu                                                                            │
│  ✓ Veri: panel son günü 17 Ara                                          → Veri          │
│  ✓ M8 günlük iş: 17 Ara 19:07 · 19/126 seans                            → İşler         │
│  ✓ M9 günlük iş: başlamadı · ilk gün 4 Oca · arşiv doğrulandı           → İşler         │
│  ! Marj denetimi ufku 14 Oca · denetim 8–14 Oca arası                   → İşler         │
│  · Okumalar: M8 ~Mayıs 2027 (126 seans) · M9 ~2027 sonu (252 seans)     → Nesiller      │
│ Uyarılar (hata gizlenmez): ...                                                          │
│ (altında standart kullanıcının portföy bölümü)                                          │
└─────────────────────────────────────────────────────────────────────────────────────────┘
```

### 4.2 Nesiller

```
┌ Nesiller ──────────────────────────────────────────────────────────────────────────────────────┐
│ Nesil │ Ön kayıt     │ Arşiv (politika)              │ İleri başlangıç │ Seans  │ Okuma     │ Eşlik │
│ M8    │ m8-prereg-v1 │ m8-2026 (72)                  │ 23 Kas 2026     │ 19/126 │ ~Mayıs 27 │ S2 ✓  │
│ M9    │ m9-prereg-v1 │ m9 (36) + m8-2026-final (12)  │ 4 Oca 2027      │  0/252 │ ~2027 sonu│ S2 ✓  │
│ Yayımlama: ön kayıt → dondurma etiketi → arşiv → sunucu eşliği → dağıtım (belgeye bağlantı)      │
└──────────────────────────────────────────────────────────────────────────────────────────────────┘
```

Kaynaklar:
- `marl/generations.py`: ad, ilk ileri gün, okuma seansı, arşivler, ön kayıt.
- `/api/marl/forward/status`: seans sayısı ve günlük iş durumu.
- Eşlik sonucu bugün imajın okuyabileceği bir yerde yok. İmaja `docs/` girmiyor; `.dockerignore` yalnız dört ölçüm
  dosyasını istisna tutuyor: M8 okuması, M8 ileri okuması, M9 arşiv listesi ve F6 eşlik referansı (`vds_ref.json`).
  Sunucu eşliğinin sonucu bunlardan biri değil.
- Seçim: Nesiller sayfası eşlik durumunu `snapshot.json`'dan okur; E'de `scripts/build_guide.py` ekler. Rehber'in
  sayıları da aynı kanaldan geliyor; sayfa ölçüm dosyası açmaz.

## 5. Bilgi mimarisi

### 5.1 Menü ve rotalar

| Bölüm | Madde | Rota | Rol | Bugün nereden |
|---|---|---|---|---|
| — | Başla | `/dash/` | herkes (role göre iki görünüm) | `home.py` yeniden |
| — | Stratejiler | `/dash/strategies` | herkes | yeni; iki simülasyon sayfasının sade üst kısmından (saf çizim fonksiyonları yeniden kullanılır) |
| — | Portföylerim | `/dash/portfolios` (+ `/new`, `/<id>`) | herkes | yeni (D1) |
| — | Rehber | `/dash/guide` | herkes | `guide.py`; araştırma kısımları Deneyler'e (K-F12-4) |
| Araştırma | İleri test · M8 | `/dash/simulation` | araştırmacı | `simulation.py` (adres korunur) |
| Araştırma | İleri test · M9 | `/dash/simulation-m9` | araştırmacı | `simulation_m9.py` (adres korunur) |
| Araştırma | Nesiller | `/dash/research/generations` | araştırmacı | yeni |
| Araştırma | Deneyler | `/dash/research/experiments` | araştırmacı | Rehber'in deney kartları, akış ve aşama çizelgesi |
| Araştırma | Veri | `/dash/data` | araştırmacı | `data.py` (adres korunur) |
| Araştırma | İşler | `/dash/research/jobs` | araştırmacı | yeni; ana sayfadaki iş ve marj kartları, `forward/status`, "Şimdi çalıştır" |
| Yönetim | Kullanıcılar | `/dash/users` | araştırmacı | `users.py` |
| (alt) | Hesabım | `/dash/account` | herkes | `account.py` |

- **Araştırma bölümü** menüde varsayılan olarak kapalı bir gruptur (K-F12-4).
- **Var olan adresler korunur:** testler (`test_marl_forward_api` vb.) ve yer imleri kırılmasın.
- **Arşivlenen sayfaların adresleri** 404 değil, kısa bir "Bu sayfa arşivlendi" notu gösterir ve Başla'ya bağlantı
  verir.
- **Yanlış rolle açılan adres** "Yetkisiz erişim" verir (bugünkü `/users` davranışı).

### 5.2 Veri ve Tahmin sayfalarının yeri (K-F12-5'in B3'e bıraktığı)

**Koddan kanıt:**
- **MARL hattı tahmin hattını kullanmıyor:** `marl/` altında hiçbir dosya tahmin ya da PIT tablosu modüllerini içe
  aktarmıyor (grep, bugünkü ağaç). Tahminin gözleme girmesini sınayan PIT kapısını iki tablo da geçmedi: 0/30 bilgili
  (Faz 10 planı, 2026-11-17 P5 kaydı).
- **MARL paneli Veri sayfasının dosyasından kuruluyor:** M2/M8 panelini kuran
  [prepare_panel_m2.py:61](../../scripts/marl/prepare_panel_m2.py#L61), `DataFetcher().load_data(
  'stock_data_with_indicators.csv')` ile `data/bist`'i okuyor. Bu, Veri sayfasının güncellediği dosya. Bir sonraki
  MARL neslinin paneli de buradan kurulur.
- **İleri panel bu dosyaya bağlı değil, ama aynı kodu paylaşıyor:** ileri panel dondurulmuş kaynaktan ve İş
  Yatırım'dan geliyor. Yine de `DataFetcher.load_data`, `prepare_rl_panel` ve `with_adx`'i kullanıyor
  ([forward_panel.py:103](../../marl/forward_panel.py#L103), 178–179).

**Öneri:**
- **Veri kalır** (Araştırma › Veri).
  - U19 (= D4, artımlı güncellemede tek başlangıç tarihi), U15 ("En Eski" düğmesi) ve U14 (bir testin ortak paneli
    ezmesi) SB3'e özgü değil; MARL panelinin okuduğu dosyayı da etkiliyor. K-F12-5 bunları SB3'e özgü sayıp
    "düzeltilmez" listesine koymuştu. C'de düzeltilmeleri önerilir: karar 1a. D5 ve D6'nın ayrıntısı bu makinede
    yok; iş bilgisayarındaki eşlemeden sonra ayrıca karara bağlanır: karar 1b.
  - Bekçi (C2'nin kabulü):
    1. Bu düzeltmeler `load_data`, `prepare_rl_panel` ve `with_adx`'in çıktısını değiştirmez. Bunu
       `tests/test_marl_forward_panel.py`'nin 1. kontrolü sabitliyor: dondurulmuş kaynaktan sıfır ileri satırla kurulan
       panel `panel_m8` ile bit-eş. C2 PR'ı bu testi ve plan §2 eşlik kapısını (`handover_parity`, iki makine) koşar.
       Test, dondurulmuş kaynak yoksa 1. kontrolü atlayıp geçiyor (`[ATLANDI]`); C2'nin kabulünde atlanmadan koşmuş
       olmalı ve çıktı satırı PR'a eklenir (plan §2'nin "veri yok, atla" dersi).
    2. C2'nin `data/` değişiklikleri 2027-01-04'ten önce birleşir. Birleşmezse değişikliğin tarihi ve eşlik sonucu M9
       okumasında beyan edilir.
  - Son savunma: ileri panel her çalışmada öncekiyle bit-eş denetleniyor, kaçan bir değişiklik defteri durdurur
    (`panel_hatasi`). Yanlış sayı üretmez, ama bedeli durmadır; 2027-01-04'ten sonra bir durma okumayı uyarılı
    yapabilir. Bekçinin 1. ve 2. maddesi bu yüzden var.
- **Tahmin arşive önerilir** (karar 2).
  - Tüketicisi kalmadı: SB3 arşivde, MARL kullanmıyor; standart kullanıcının işine yaramıyor.
  - Sayfada 7 açık bulgu (U26, U27, U28, U29, U34, U35, U37) ve T1 var; sayfa 1.204 satır.
  - Kod, modeller ve golden test (`test_prediction_regression`, yeşil) diskte kalır; arşiv kod silmez.
  - Seçenek: Araştırma'da kalırsa bu sekiz bulgu C'de düzeltilir.
- **Akademik arşive önerilir** (karar 3).
  - Uçları SB3 değerlendirme dosyasını okuyor (`results/data/detailed_results.json`,
    [trading.py:2664](../../app/api/routes/trading.py#L2664)); rapor üretme ucu bilinen bozuk (G5).
  - MARL sonuçları zaten deney kartlarında; Deneyler sayfasına taşınıyor.

### 5.3 Ortak bileşenler (E'de)

- **Rota tablosu** (§2 madde 2): menü, arama, kırıntı, sıradaki adım ve sayfa koruması tek kaynaktan gelir.
- **İletim katmanında tipli sonuç ve üç ayrı boş durum** (U25; denetim §3):
  - "henüz veri yok", "iş başarısız" ve "süzgeçle elendi" ayrı yazılır (B1 kaçınılacak kalıplar);
  - 401 tek yerde ele alınır: girişe yönlendirme.
- **`layout()` API çağırmaz** (U10). Durum, ilk geri çağırmayla ve bir göstergeyle gelir.
- **Güncellik çipi** (B1 kalıp 12): standart kullanıcıda yalnız tarih ve renk görünür; araştırmacıda İşler'e
  bağlanır.
- **Bildirimler:**
  - Zilin bugünkü kaynakları (SB3 ve tahmin eğitim durumları) arşivle kalkıyor. Araştırmacıda yeni kaynak: günlük iş
    ve veri güncellemesi.
  - Standart kullanıcıda zil kalkar (karar 6). Zilin 60 sn yoklaması oturumu da canlı tutuyordu; bu kabul edilmiş
    davranış standart kullanıcıda biter.
- **Rehber bölünür** (U11: tek açılışta 802 KB):
  - kullanıcı kısmı herkese açık;
  - deney kartları, veri akışı ve aşama çizelgesi Araştırma › Deneyler'e gider.
- **Türkçe karakter ve biçim** kalan sayfalarda düzeltilir (U1, U30); U6'nın çoğu arşivle kalkar.

## 6. Kaldırma ve arşiv listesi (B4 onayı olmadan uygulanmaz)

### 6.1 Sayfalar

| Sayfa | Rota | Gerekçe | Durum |
|---|---|---|---|
| Eğitim | `/training` | SB3 eğitimi | K-F12-5 (onaylı) |
| Hiperparametre | `/hyperopt` | SB3 HPO | K-F12-5 (onaylı) |
| Modeller | `/models` | SB3 modelleri | K-F12-5 (onaylı) |
| Günlük karar (eski kâğıt portföy dahil) | `/daily-trading` | SB3 kararları | K-F12-5 (onaylı) |
| Akademik | `/academic` | yalnız SB3 sonuçlarını okuyor (§5.2) | öneri (karar 3) |
| Tahmin | `/prediction` | tüketicisi yok (§5.2) | öneri (karar 2) |

### 6.2 API uçları (`route_classes.json`)

| Sınıf | Sayı | Karar |
|---|---|---|
| Yalnız arşivlenen sayfalarca kullanılan | 32 | kalkar |
| Arşivlenen sayfalarla ana sayfanın ortak kullandığı (`/api/trading/models`, `/api/prediction/models`) | 2 | kalkar; ana sayfa bu iki listeyi artık göstermez |
| Sayfasız: SB3, HPO ve tahminin kalanları (ör. çalışma silme, portföy sıfırlama, çapraz doğrulama) | 14 | kalkar |
| Sayfasız: FastAPI şablon ucu `/items` (U36) | 5 | kalkar |
| Sayfasız: veri `data/info` (hiçbir yerden çağrılmıyor) | 1 | kalkar |
| Sayfasız: veri `data/status` (işlevini katalog içeriden çağırıyor, `trading.py:828`; `tests/test_smoke.py:70` HTTP'den kullanıyor) | 1 | kalır, araştırmacı bağımlılığıyla |
| Sayfasız ama doğrudan kullanılan: giriş, çıkış, oturum yenileme, parola, tema, sağlık, kök | 11 | kalır |
| Sayfasız: `account/profile`, `admin/users/{id}/revoke-sessions` (rol değişiminde oturum kapatma) | 2 | kalır |
| Kalan sayfalarca kullanılan | 22 | kalır |

Toplam: 54 kalkar, 36 kalır (90). Sınıflama bugünkü sayfalara göre. Yeni tasarım bir ucu daha kaldırır:
`trading/health` (§2 madde 4). Onunla birlikte 55 kalkar, 35 kalır. Kalan veri uçları ve beş ileri test ucu
araştırmacı bağımlılığı alır (§2 madde 3, 4).

**"Kalkar" ne demek:** uç uygulamaya kaydedilmez; kod diskte kalır (K-F12-5).
- `trading.py` hem SB3 hem veri uçlarını taşıyor. Veri uçları (`data/*`) ayrı bir yönlendiriciye taşınır,
  SB3 kısmı kaydedilmez.

### 6.3 Arka plan işleri

**Kalkar:**
- SB3 eğitim iş parçacıkları (`trading._training_states`);
- HPO çalışanları;
- tahmin eğitimi (`prediction_service._training_state`; U28'in `BackgroundTasks` tuzağı da onunla gider);
- `/analysis/generate-report` (G5).

**Kalır:**
- günlük ileri iş (`marl-forward-daily`);
- veri güncelleme.

### 6.4 Çalışma alanları (K-F12-7)

- **Ne taşınır:** `workspaces/<id>/` altındaki `models`, `prediction_models`, `results`, `predictions`, `live_trading`
  (eski kâğıt portföy ve günlük kararlar), `logs`, `hyperopt` ve `training_runs`
  ([workspace.py](../../app/auth/workspace.py) çözümleyicileri). Hepsi `workspaces/<id>/_arsiv_faz12/` altına
  taşınır; silinmez, arayüzde görünmez.
- **Göç betiği:** tek komut, kuru koşu (`--dry-run`), geri alma (`--undo`) ve özet raporu. Sunucuda gerçek hesaplar
  olduğu için dağıtımla birlikte koşulur.
- **D1 portföyleri** yeni bir alt dizinde durur (`portfolios/`). Eski `live_trading` ile karışmaz (B1 kalıp 1).

### 6.5 Testler

- Arşivlenen uçlara istek atan testler `tests/archive/` altına taşınır. Saf işlev testleri, kod diskte kaldığı sürece
  yerinde kalabilir; `tests/CLAUDE.md` güncellenir.
- `tests/test_smoke.py` arşivlenen uçlara da istek atıyor (modeller, portföy geçmişi, analiz, tahmin, HPO); E'de
  daraltılır.
- Hangi testin hangi gruba düştüğü E'de envanterle belirlenir. Bu belgede tek tek sayılmadı.

## 7. Denetim bulgularının yolculuğa eşlenmesi

| Bulgu | B3 sonrası nerede |
|---|---|
| U25 (kök), U7 (kalan sayfalarda: Hesabım, ana sayfa rozeti), U33 (= P7), U39, U8, U38 | C: iletim katmanı (tipli sonuç, ortak hata durumu, zaman aşımı, mandal testi) |
| U24 | C: iletim katmanı; 401 tek yerde ele alınır ve girişe yönlendirir (standart kullanıcının açık bıraktığı sekme sessizce bayatlamaz) |
| U23 | B2: `viewer` kalkar; yazma düğmeleri rota tablosundaki role göre |
| U32 | iki örneği (`analysis/best-models`, `analysis/model-comparison`) Akademik'le kalkar; kalan uçlarda "boş anlamında 404" envanteri C'de çıkarılır |
| U10 | E: Başla, Stratejiler ve araştırma sayfalarında `layout()` API çağırmaz |
| U3, U5 | bu belge; E |
| U15, U19 (= D4), U14 | C: veri yolu (karar 1a); U14 = önceki tur Q8, testin ortak paneli ezmesi |
| U2 | C: tek komutluk kurulum denetimi. Bu oturumda: `venv`'de 4 eksik paket, 3 sürüm farkı; `venv-marl` tam |
| U20 | E: İşler'de veri güncellemesinin ilerlemesi |
| U1, U30 | E: Türkçe |
| U11 | E: Rehber bölünür, veri listesi özetlenir |
| U36 | E: `/items` kalkar |
| U13, U16, U17, U18 (olumlu) | arşivle kalkar (Eğitim) |
| U26, U27, U28, U29, U34, U35, U37, U6 (çoğu) | arşivle kalkar (Tahmin; karar 2'de tutulursa C) |
| U9, U12, A5, U22, U31 | korunur (olumlu) |
| bilgi: simülasyon sayfası 5.167 px, tohum sorusu | Stratejiler (sade) ve İleri test (araştırma) ayrımı |

**Önceki turun kimlikleri (plan §4 C'deki alanlarına göre):**
- E1–E3, G5: arşivle kalkar.
- D4 (= U19): veri alanı, karar 1a.
- D5, D6: veri alanı. K-F12-5 "SB3'e özgü" sayıp düzeltilmez listesine koymuştu. Ayrıntıları yerel belgede; iş
  bilgisayarında eşlenir, karar 1b.
- T1: karar 2.
- C1–C3, C7, P1, P2: kâğıt portföy kısmı arşivle kalkar; değerlendirme kısmı yerel belgeyle iş bilgisayarında
  eşlenir.
- P4–P7: C, iletim katmanı.
- S1, P8: B2'nin önkoşulu.
- G1–G4, GY1, GY2: güvenlik paketi; ayrıntı yerel, önce GY2.
- Q6: plan §2 eşlik kapısı.

## 8. Sıra ve kabul ölçütleri

**Sıra** (plan §5 takvimiyle uyumlu: C → D1 → E → G):
0. **B2a, 2027-01-04'ten önce** (karar 8): M9'un iki ileri test ucu (`forward/m9/view`, `forward/m9/product`)
   `RequireAdmin` alır; `/dash/simulation-m9` sayfa korumasıyla ve menüde araştırmacıya alınır. Yalnız rota
   bağımlılığı ve sayfa koruması değişir, defter çekirdeğine dokunulmaz; yine de plan §2 eşlik kapısı koşulur.
   Dağıtım kullanıcının adımıdır.
1. **C0:**
   - S1 ve P8;
   - tek komutluk kurulum denetimi (U2).
2. **B2:**
   - rol etiketleri ve `viewer` göçü;
   - rota tablosu ve sayfa koruması;
   - veri güncellemesinin araştırmacıya geçmesi; `RequireWriter`'ın emekliye ayrılması;
   - dar katalog ucu (§2 madde 4).
3. **C1, iletim katmanı:**
   - tipli sonuç ve ortak hata durumları;
   - kalan uçlarda U32 düzeltmesi;
   - `none_handling` mandal testi ("geçerli durum gibi görünen" sayısı yalnız azalabilir).
4. **C2, veri yolu** (karar 1a): U19, U15, U14 ve "MARL paneli için hazır mı?" denetimi. Kabulü §5.2'deki bekçi:
   `test_marl_forward_panel` 1. kontrol + plan §2 eşlik kapısı; 2027-01-04'ten önce birleşir ya da beyan edilir.
5. **D1, sanal portföy.** Tasarımı ayrı belgede yazılır ve Fable'a okutulur. Kapsamı:
   - katalog, sihirbaz ve portföy sayfası;
   - başlangıç günü parametreli türetilmiş görünüm; bugünkü ürün uçlarını çağırmaz (§3.3), ayrıntısı D1 belgesinde;
   - göç betiği (§6.4).
6. **E, sadeleştirme:**
   - arşivleme (sayfalar, uçlar, işler, testler);
   - menü, Başla, Stratejiler, Nesiller, Deneyler, İşler;
   - Rehber bölünmesi, Türkçe, performans (U10, U11);
   - iki rolün Playwright testi.
7. **Kalan güvenlik paketi:** G1–G4, GY1. GY2 öne alındı ve bitti (K-F12-15, plan §9.2.26).
8. **G:** kapanış kapısı G-K.

**Kabul ölçütleri** (E sonunda; Playwright ve birim testleriyle):
- **Yeni standart hesap:** giriş → zorunlu parola → Başla → Stratejiler → portföy başlat → Portföylerim'de portföy
  görünür; bir sonraki seanstan sonra değer güncellenir. Araştırma rotalarının hiçbiri açılmaz: sayfa "Yetkisiz",
  API 403. Standart rolle beş ileri test ucu 403 döner; katalog ve portföy uçlarına `sid=policy/m9/...` gibi
  katalog dışı bir strateji verilirse 403 ya da 422 döner. İstemcinin gönderdiği `sid` portföyün yanıtını
  değiştirmez: portföyün stratejisi sunucuda kayıtlı olandır.
- **Nesiller:** Portföylerim nesle göre gruplu; nesiller arası fark göstergesi yok; onay özetinde ve Rehber'de beyan
  cümlesi var.
- **Araştırmacı:** Başla'daki durum listesi gerçek durumla aynı (günlük iş, marj ufku, seans sayıları). Araştırma
  sayfaları açılır. Veri güncellenir. İşler'de M8 ve M9 günlük iş geçmişi görünür.
- **Sözleşme testi** (A1) kalan sayfalarda yeşil kalır; mandal testinin sayısı yalnız azalır.
- **İleri defterlere dokunulmaz:** M8 ve M9 ileri defter dosyalarının hiçbiri değişmez (plan §2 eşlik kapısı). Altı
  defter çekirdeği dosyası (`sim_ledger`, `accounting`, `weights`, `obs_spec`, `frozen_policy`, `rule_baselines`)
  2027-01-04'ten M9 okumasına kadar hiç değişmez (plan §9.2.13 N3). D1 bunları değiştirmeden, var olan işlevlerle
  türetilmiş görünüm olarak kurulur.

## 9. Karar noktaları (B4)

**B4 sonucu (2026-12-18):** kullanıcı sekiz kararın hepsini önerildiği gibi kabul etti. Plana yazıldı (§9.2.16):
karar 5 → K-F12-11, karar 1a → K-F12-12, karar 4 → K-F12-13. Aşağıdaki tablo onaydan önceki hâliyle duruyor.

| # | Soru | Öneri | Neden |
|---|---|---|---|
| 1a | U14, U15, U19 (= D4) C'de düzeltilsin mi? K-F12-5 bunları SB3'e özgü sayıp "düzeltilmez" listesine koymuştu | **Evet**, şimdi (kanıt §5.2; bekçi §5.2) | Bir sonraki MARL neslinin paneli bu dosyadan kurulur |
| 1b | D5 ve D6 | **Sonra:** iş bilgisayarındaki eşlemeden sonra; yalnız MARL veri yolunu etkileyenler C'ye girer | Ayrıntıları bu makinede yok; görülmeden karar verilmez |
| 2 | Tahmin sayfası | **Arşiv** (seçenek: Araştırma'da kalır, 8 bulgu C'de düzeltilir) | Tüketicisi yok; kod ve golden test kalır |
| 3 | Akademik sayfası | **Arşiv** | Yalnız SB3 sonuçlarını okuyor; MARL sonuçları Deneyler'de |
| 4 | Standart kullanıcıya sunulan M8 stratejisi | **`M-none`, tohum 201**; yanında işlem görmeyen "12 eğitimin ortalaması" çizgisi | Kol 2026-11-22'de, ileri testten önce belirlendi. Tohum kuralı mekanik ama ileri test başladıktan sonra yazıldı: 2026-11-25'te kodda, 2026-12-18'de bu belgede. Plan D1 "kural önceden yazılır" diyor; bu sapma beyan edilir (§3.1). Kol ortalaması işlem görebilen bir portföy değil |
| 5 | Geçmiş başlangıç günü | **v1'de yok**; en erken bir sonraki işlem günü | Plan D1 etiketle izin veriyordu, ama B1 bunu kaçınılacak kalıp sayıyor (QuantConnect ve Alpaca da izin vermiyor). Geçmişe dönük başlangıç, başlangıç gününü sonuçlara bakarak seçmeye açık kapı bırakır. Kabul edilirse plana yeni tarihli alt bölüm ve karar kimliği girer; D1 satırı silinmez, yeni karar onu günceller |
| 6 | Standart kullanıcıda bildirim zili | **Kaldır** | Arşivden sonra gösterecek işi yok |
| 7 | Araştırma sayfalarının adresleri | **Korunur** (`/dash/simulation`, `/dash/simulation-m9`, `/dash/data`) | Testler ve yer imleri kırılmaz; yalnız menüdeki yer ve rol değişir |
| 8 | B2a: M9'un iki ileri test ucu ve M9 sayfası 2027-01-04'ten önce araştırmacıya alınsın mı? | **Evet**, ayrı küçük bir PR ve dağıtımla | Bugün her girişli hesap M9 tek eğitimlerinin serisini alabiliyor (§2 madde 4); seri 2027-01-04'te birikmeye başlıyor. Ocak marj sürümüne (2027-01-08..14) bırakılırsa ilk seanslar açık kalır |

## 10. Riskler

| Risk | Önlem |
|---|---|
| Rol değişimi yetki açığı açar (menüden gizli, API açık) | rota tablosu tek kaynak; her araştırma ucu araştırmacı bağımlılığı taşır; Playwright testinde standart rolle bütün araştırma rotaları ve uçları 403 |
| Arşivleme ileri işi bozar | `marl/` ve günlük iş arşivlenen modülleri içe aktarmıyor; E'de içe aktarma grafiği denetlenir ve plan §2 eşlik kapısı koşulur |
| D1 ya da C2 defter çekirdeğine dokunur | §8 son kabul ölçütü; C2'nin bekçisi §5.2 (`test_marl_forward_panel` 1. kontrol + eşlik kapısı + tarih koşulu) |
| İleri test uçları K-F12-10'u deler (bugün de deliyor) | beş uç araştırmacıya (§2 madde 4); M9'un iki ucu 2027-01-04'ten önce (B2a); katalog ve portföy uçları `sid`'i sunucuda beyaz listeden doğrular; standart rolle `sid=policy/m9/...` kabul testi (§8) |
| Nesil karşılaştırması D1 üzerinden görünür | **sınırlandı ve beyan edildi**, önlenmedi: Stratejiler'de nesiller ayrı bloklarda; Portföylerim nesle göre gruplu, nesiller arası fark göstergesi yok; onay özetinde ve Rehber'de beyan cümlesi; M9 okumasında beyan edilir (§3.4) |
| Kaldırma geri dönüşsüz olur | kod ve dosyalar diskte; uç kaydı ve menü maddesi geri eklenebilir; göç betiğinde `--undo` |
| Sunucuda D1 hesabı yavaşlar | portföy başına günlük hesap küçük (ileri geçiş + tam sayı adım); sonuç önbelleği D1 tasarımında |

## 11. G-B kapısı (Fable, 2026-12-18)

v0.1'i Fable okudu (`hakem-2`, model fable). Karar: **KOŞULLU GEÇTİ**. Ön kayıtları ya da plan §2 değişmezlerini delen
bir tasarım kararı bulmadı; kaldırma listesini ölçüme bağlı buldu. Dört koşul ve altı küçük bulgu v0.2'de işlendi.
Bulgular ana oturumca kaynaklarında yeniden doğrulandı (dosya:satır ve `git log` sütunda).

| # | Ağırlık | Bulgu | v0.2'de |
|---|---|---|---|
| 1 | BÜYÜK (koşul) | Ürün uçları yetki modelinde unutulmuş: `forward/m9/product` her girişli hesaba açık ve `sid` olarak M9 üyelerini kabul ediyor; görünüm uçları da bütün görünür stratejilerin serisini veriyor (`forward_views.py:259, 389, 454`). K-F12-10 API'de yalnız sütun düzeyinde | §2 madde 4: beş ileri test ucu araştırmacıya; dar katalog ucu; D1 `sid`'i beyaz listeden; kabul testi (§8); B2a ve karar 8: M9'un iki ucu 2027-01-04'ten önce |
| 2 | BÜYÜK (koşul) | Aynı gün başlatılan M8 ve M9 portföyleri, K2'nin yakın vekili olarak yan yana görünür; "sızmaz" iddiası yanlış | §3.4: nesle göre gruplama, nesiller arası fark göstergesi yok, beyan cümlesi; §10: "sınırlandı ve beyan edildi" |
| 3 | BÜYÜK (koşul) | "Tohum başarıma bakılmadan belirlendi" kanıtsız: kural koda 2026-11-25'te girdi (41ee9b9), ilk ileri gün 2026-11-23 | §3.1 ve karar 4 tarihleriyle yeniden yazıldı; sapma beyan edilir |
| 4 | KÜÇÜK (koşul) | Plan D1'in zorunlu cümlesi yumuşatılmış; öğrenen satır renkle öne çıkıyor | §3.1: cümle tablonun altında, sayılar `m8_ozet`'ten; satırlar aynı biçimde |
| 5 | KÜÇÜK | Veri yolu bekçisi testle bağlı değil | §5.2: `test_marl_forward_panel` 1. kontrol + eşlik kapısı + 2027-01-04 tarih koşulu |
| 6 | KÜÇÜK | Karar 1, görülmemiş D5 ve D6'yı da kapsıyor | §9: 1a (şimdi) ve 1b (iş bilgisayarındaki eşlemeden sonra) |
| 7 | KÜÇÜK | Veri okuma uçlarında rol bağımlılığı yok; "incele" iki ucun rolü yazılmamış | §2 madde 3; §6.2: `data/info` kalkar, `data/status` araştırmacıyla kalır (`test_smoke.py:70`, `trading.py:828`) |
| 8 | KÜÇÜK | "İmajda `docs/` yok" eksik: `.dockerignore` dört ölçüm dosyasını istisna tutuyor | §4.2 düzeltildi; eşlik durumu `snapshot.json` kanalından |
| 9 | öneri | Geriye dönük başlangıç yok önerisine katılıyor; plan güncellemesinin biçimi ve kapatılan portföyün görünürlüğü yazılmalı | §3.2 ve karar 5 |
| 10 | öneri | M8 bloğuna işlem görmeyen "12 eğitimin ortalaması" çizgisi | §3.1 ve tel çerçeve |

Fable'ın bakmadığını yazdığı iddialar (paket 7, 11, 14, 15 ve P5'teki 0/30) ana oturumca kaynaklarından okundu (§5.2,
§3.1).

**İkinci okuma (v0.2, yalnız değişen satırlar): GEÇTİ.** Dört koşul kapandı; yeni BÜYÜK sorun yok. B2a ayrımını
(önce M9'un iki ucu, M8 uçları ara dönemde açık) K-F12-10 açısından doğru buldu: T'nin iki tarafı da yalnız M9
defterinde; M8 ürün ucu `sid`'i M8 arşivinin listesinden, M8 görünüm ucu yalnız M8 kollarından ve kurallardan kabul
ediyor (`marl/forward_job.py:63-65`, `app/api/routes/marl.py:50`). Dört küçük not v0.3'te işlendi:

| # | Not | v0.3'te |
|---|---|---|
| 1 | Ara dönemde açık kalan `forward/status` M9 durumunu da taşıyor | §2 madde 4: alanlar sayıldı (getiri ya da Sharpe yok); B2a PR'ı testle sabitler |
| 2 | Bekçi test kaynak yoksa atlayıp geçiyor | §5.2: C2 kabulünde atlanmadan koşmuş olmalı, çıktı satırı PR'da |
| 3 | §8 madde 5 ile §3.3 tutarsız ("ürün görünümüne parametre") | §8 madde 5 düzeltildi |
| 4 | Kabul testi istemcinin gönderdiği `sid`'in yok sayıldığını da kapsamalı | §8 kabul ölçütü |

Fable'a göre kullanıcıya açıkça sunulması gerekenler: karar 4'teki beyan edilen sapma, karar 5'in plan güncellemesi
ve karar 8'in 2027-01-04 son tarihi.

## Versiyon geçmişi

- v1.0 (2026-12-18): B4 kullanıcı onayı; sekiz kararın hepsi öneriyle kabul (plan §9.2.16,
  K-F12-11…13).
- v0.3 (2026-12-18): G-B ikinci okuması GEÇTİ; dört küçük not işlendi (§11).
- v0.2 (2026-12-18): G-B bulguları işlendi (§11); `data/info` ve `data/status` kararları; uç sayıları 54/36
  (yeni tasarımla 55/35).
- v0.1 (2026-12-17): ilk taslak; envanter bugünkü ağaçta yeniden üretildi, uç sınıflaması ve kararlar.
