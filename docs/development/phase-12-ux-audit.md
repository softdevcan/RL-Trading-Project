# Faz 12 A — Canlı arayüz ve API denetimi (rapor)

**Durum:** v0.7 (2026-12-22; v0.6 2026-12-21; v0.5 2026-12-21; v0.4 2026-12-17; v0.2 2026-12-16) · Fable kapısı G-A: **Küçük revizyon** → v0.2'de işlendi (§5) · A'nın kalan işleri §4'te ·
plan [phase-12-plan.md](phase-12-plan.md) §4 A
**Ortam:** iş bilgisayarı (GPU yok), yerel sunucu, ayrı kimlik veritabanı ve çalışma alanı, ileri iş kapalı, izleme açık
(`RLT_TRACE_DIR`, [app/core/trace.py](../../app/core/trace.py)). Gerçek hesaplara ve ileri deftere dokunulmadı.
Ortak `data/bist` denetimden önce yedeklendi (A4 onu yeniden yazar).
**Ölçümler:** [measurements/phase12-a/](measurements/phase12-a/) — `inventory.json` (A0), `none_handling.json` (A1,
statik), `perf_pages_user.json` (A3; pencere sınırları içinde), `fault_matrix.json` (A2b), `interactions.json` (A3–A5).
**Önceki tur:** kod satır satır okunmuştu (yerel denetim belgesi, 2026-12-12). Bu tur uygulamayı çalıştırarak gezdi. Önceki
turun kimlikleri (E1, P6, P7, D4, …) aynen kullanılır.

## 0. Özet

Uygulamanın çekirdeği sağlam. Sayfalar yanlış biçimli veride çökmüyor; simülasyon sayıları defterle birebir aynı. Ama
**yeni bir kullanıcı ya da araştırmacı uçtan uca yolu tamamlayamıyor.** Engeller iletişim katmanında:

1. **Hatanın nedeni sarmalayıcıda kayboluyor (U25 kök neden).** `api_client`'taki 70 işlevin 55'i hatayı `or {}` ile boş
   sonuca çeviriyor; sayfalar hatayı hiç görmüyor. API yanıt vermezken Hesabım "kimlik doğrulama kapalı", Eğitim
   "başlatılmadı", HPO "önce veri çekin" diyor (U7). Eğitim başlatma reddedildiğinde (bayat veri 400, yetki 403) kullanıcı
   nedeni görmüyor (U13, U23a). Zaman aşımı da hiç uygulanmıyor (U33 = P7).
2. **Araştırmacı panodan eğitilebilir veri üretemiyor** (eski tek ajanlı hat kalırsa geçerli; B0'a bağlı). "En Eski" BIST'i
   altın kaynağının en eski tarihinden (2016-12) indiriyor, RL ise 2013-06 istiyor (U15). Artımlı güncelleme eksik hisseleri
   yalnız dosyanın son tarihinden çekip "tamamlandı" diyor (U19 = D4, gerçek yolda doğrulandı).
3. **Tahmin eğitimini başlatan geri çağırma eğitim boyunca askıda kalıyor (U28).** Rota FastAPI `BackgroundTasks`
   kullanıyor, pano API'yi süreç içinden çağırıyor; "202 hemen döner" sözü panoda bozuk. Başlatma onayı ve ilerleme hiç
   görünmüyor. Kod tabanı bu tuzağı iki yerde düzeltmiş, ikisinde unutmuş.
4. **Sözleşme uyuşmazlığı var:** tahmin sayfasındaki altın kartları API'nin döndürdüğü biçimi tanımıyor, hep "—" (U26).
5. **Yolculuk yok.** Ana sayfa bir araştırma vitrini; standart kullanıcıya "buradan başla" yok, araştırmacı ekranları herkese
   görünüyor (U3, U5). Bu B paketinin işi.
6. **Bu makinede sistem kurulmadan çalışmıyor:** yerel `venv` `requirements.txt`'ten kaymış, giriş 500 veriyor (U2). Ev
   makinesi hafta sonu aynı dosyalardan kurulacağı için F0'dan önce kurulum denetimi gerekiyor.

## 1. Kapsam defteri

| | Standart (`user`) | Araştırmacı (`admin`) | İzleyici (`viewer`) |
|---|---|---|---|
| Giriş, zorunlu parola değişimi | ✓ | ✓ | ✓ |
| 12 sayfa, menüden geçiş + yapı çıkarımı | ✓ (11 + `/users` yetkisiz) | ✓ (hata enjeksiyonuyla 11) | menü + 2 yazma eylemi |
| Hata enjeksiyonu: `None`, `{}`, 6 sn gecikme | — | ✓ (11 sayfa; gecikme 3 sayfa) | — |
| Simülasyon etkileşimleri (sermaye, gün, dönem, pencere) | ✓ | — | — |
| Veri: artımlı + tam indirme (2 tarih) | — | ✓ | ✓ (403 yolu) |
| RL eğitimi (CPU, 3k ve 20k adım), ETA, eşzamanlılık | — | ✓ | 403 |
| Tahmin eğitimi (GC=F, CPU) | — | ✓ (≥16 dk, bitmedi) | — |
| Günlük karar (yeni modelle) | — | ✓ | — |
| Kullanıcı oluşturma, ileri işi "Şimdi çalıştır" | — | ✓ | — |
| Oturum: erişim çerezi silme, iki çerez silme | — | — | ✓ (birer deneme) |
| Yanlış rolle doğrudan URL (`/users`) | ✓ | — | — |
| Boşta yoklama (45 sn × 6 sayfa) | — | ✓ | — |

**Gezilmeyenler ve kalan işler §4'te.** **Bu makineye özgü:** yerel `venv` kayması (U2); performans sayıları VDS'e
genellenmez.

## 2. Bulgular

Şiddet: BÜYÜK = yolculuğu kırar ya da yanıltır · ORTA = belirgin sorun, geçici yolu var · KÜÇÜK = kozmetik/dil.
Kanıt: dosya:satır, ölçüm JSON'u ya da yerel ekran görüntüsü (`.playwright-mcp/audit/`, git dışı).

### 2.1 Arayüz–API iletişimi

| # | Şiddet | Bulgu | Kanıt |
|---|---|---|---|
| U25 | BÜYÜK (kök) | **Düzeltildi, kalan sayfalar (C1, 2.37.0; plan §9.2.24).** Hatanın nedeni **sarmalayıcıda** siliniyor: `api_client`'ın 70 genel işlevinden 55'i sonucu `or {}`/`or []`/varsayılanla döndürüyor, 9'u ham `{ok, status, body}` döndürüyor. Sayfalar çoğunlukla `None` değil boş değer görüyor; sayfa düzeyindeki statik tarama (82 çağrı: `or {}` 27, `if not x` 18, satır içi 17, kontrolsüz 10, `ok` alanı 10) bu yüzden alt sınırdır. Fable'ın 12 noktalık örneklemi: 6'sında hata geçerli durum gibi görünüyor, 6'sında genel bir hata mesajı var (ör. `data.py:685-692` "Sunucu yanıt vermedi"). Kesin sayı, görünen sonuca göre yeniden sınıflandırmayla çıkacak (§4) | `none_handling.json`; [api_client.py](../../dashboard/api_client.py) `_get`/`_post`/`_request` ve 55 sarmalayıcı |
| U7 | BÜYÜK | **Düzeltildi, kalan sayfalar (C1).** API yanıt vermezken: Hesabım "Kimlik doğrulama kapalı (AUTH_ENABLED=False)… oturum kaydı tutulmaz" (`account.py:483`); Eğitim "Eğitim başlatılmadı" (`training.py:52`, çalışan eğitimi gizleyebilir); Modeller ve Akademik "henüz model yok"; HPO "RL paneli yok — önce veri çekin", "kayıtlı çalışma yok"; Günlük karar "portföy geçmişi yok"; Tahmin "altın verisi yok"; ana sayfa rozeti İngilizce "UNKNOWN". Doğru davrananlar: Veri, Simülasyon kartları, Günlük karar portföy kartı | `fault_matrix.json` |
| U13 | BÜYÜK | "Eğitimi Başlat" 400 ("BIST verisi bayat: son tarih 2026-05-12") döndüğünde açıklama gösterilmiyor; kart "Eğitim başlatılmadı" | [training.py:385-396](../../dashboard/pages/training.py#L385-L396); izleme |
| U28 | BÜYÜK | Tahmin eğitimini başlatan geri çağırma eğitim boyunca askıda: `/api/prediction/train` `BackgroundTasks` kullanıyor. Starlette arka plan görevini yanıt gövdesinden sonra aynı ASGI çağrısında bekliyor; `httpx.ASGITransport` (0.28.1) uygulama çağrısı bitene kadar dönmüyor. Başlatma onayı ve ilerleme görünmüyor (`pred-train-poll` hiç açılmıyor); bir iş parçacığı kilitli. Süre ≥16 dk (alt sınır: izleme kaydı yanıt bitince yazılır). Diğer sayfaların donup donmadığı ölçülmedi. Aynı tuzak [hyperopt.py:350](../../app/api/routes/hyperopt.py#L350) ve [trading.py:316](../../app/api/routes/trading.py#L316)'da bilinip düzeltilmiş; `app/` içinde kalan iki `add_task`: [prediction.py:161](../../app/api/routes/prediction.py#L161) ve [trading.py:2755](../../app/api/routes/trading.py#L2755) (rapor, bilinen bozuk G5) | izleme: ilk `POST` kaydı yok, ikincisi 202 "zaten sürüyor" |
| U26 | BÜYÜK (sözleşme) | Tahmin sayfasında altın kartları hep "—": API `{"prices": [{symbol, close, change_pct, …}], "fetched_at"}` döndürüyor, sayfa düz `try_per_gram`/`usd_per_oz`/`change_pct` anahtarları arıyor | [prediction.py:822-842](../../dashboard/pages/prediction.py#L822-L842); `GET /api/prediction/gold/prices` yanıtı |
| U34 | ORTA (sözleşme; A1) | Tahmin sayfasında altın geçmişi grafiği, API başarılıyken de "Altın geçmişi yok" gösterir: yanıt `GoldHistoryResponse` `{symbol, dates, open, high, low, close, volume}` (sütun dizileri), sayfa `history`/`data` altında `date`/`price` kayıt listesi arıyor | [prediction.py:945-963](../../dashboard/pages/prediction.py#L945-L963); `app/schemas/prediction.py` `GoldHistoryResponse`; `tests/test_api_contract.py` |
| U35 | ORTA (sözleşme; A1) | Tahmin sayfasında "tahmin vs gerçek" ve doğruluk grafikleri her zaman boş: servis `{'chart': {actual, dates, predicted, …}, 'trend': {dates, direction_accuracy, mape}}` döndürüyor, sayfa `actual`/`predicted`/`accuracy` anahtarlarını üst düzeyde arıyor | [prediction.py:1099-1125](../../dashboard/pages/prediction.py#L1099-L1125); `app/services/prediction_service.py` `get_chart_data`; `tests/test_api_contract.py` |
| U36 | DÜŞÜK (sadeleştirme) | **Kapandı (E, 2.42.0: uç kaydedilmiyor).** Kullanılmayan FastAPI şablon ucu `/items` (bellek içi örnek CRUD) uygulamaya bağlı; hiçbir sayfa çağırmıyor | `app/main.py:90`, `app/api/routes/items.py` |
| U37 | ORTA (A1 ikinci yarı) | **Kapandı (E, 2.42.0: sayfa arşivde).** Tahmin "Değerlendir": API hatasında **yeşil "Değerlendirme tamamlandı"** gösteriliyor (yardımcı `or {}`, mesaj varsayılanı başarı) | `dashboard/pages/prediction.py:724-727`, `api_client.evaluate_prediction` |
| U38 | ORTA (A1 ikinci yarı) | **Düzeltildi (C1).** Kullanıcılar sayfasında aktif/pasif düğmesi mevcut durumu ayrı bir okumadan alıyor; okuma başarısızsa durum "aktif" varsayılıyor ve istek her zaman "pasif yap" olarak gidiyor, mesaj "Hesap pasif yapıldı" | `dashboard/pages/users.py:288-294` |
| U39 | ORTA (A1 ikinci yarı) | **Düzeltildi (C1).** İleri iş durum çağrısı başarısız olunca ana sayfa **"Dondurulmuş M8 arşivi bu sunucuda yok"** diyor ve günlük iş uyarıları (Faz 11 §3.20, "hata gizlenmez") kayboluyor; simülasyon sayfası n = 0 sanıp "2026 test" penceresine düşüyor | `api_client.get_marl_forward_status` (`or {}`), `home.py:178-181`, `simulation.py:747-750` |
| U40 | KÜÇÜK (E, 2026-12-21) | **Düzeltildi (2.43.0).** Telefon genişliğinde (390 px) üst çubuktaki tema düğmesi ekranın dışında kalıyor; tema Hesabım sayfasından değişiyor | `dashboard/components/topbar.py` |
| U33 | ORTA (= P7) | **Düzeltildi, kalan sayfalar (C1).** Zaman aşımı uygulanmıyor: `ASGITransport` zaman aşımı kullanmıyor, `api_client`'taki `timeout=30/60/90/120` ölü. Sonuç: "zaman aşımı" diye bir hata sınıfı yok, yavaş bir uç geri çağırmayı süresiz bekletir. VDS'te vekilin istek sınırı uzun eşzamanlı çağrıları (veri güncelleme 30–36 sn) kesebilir; vekil sınırı doğrulanmadı | `api_client.py:84, 99`; httpx `_transports/asgi.py` |
| U23 | ORTA | İzleyici bütün menüyü görüyor; yazma düğmeleri etkin (yetki modeli B2'de yeniden kurulur; bkz. P8). (a) "Eğitimi Başlat": API 403, arayüz susuyor. (b) Veri "Güncelle": API 403, arayüz **yanlış gerekçe** gösteriyor ("Güncelleme başarısız: Sunucu yanıt vermedi") | izleme `POST /api/trading/train 403`; veri sayfası uyarısı |
| U24 | BÜYÜK (standart kullanıcı) | **Düzeltildi (C1: biten oturum girişe yönlenir; GY2, plan §9.2.26: oturum yenilenirken ilk istek geçer).** Oturum tamamen dolunca (iki çerez yok) geri çağırmalar 401; sayfa olduğu gibi kalıyor, girişe yönlendirme ya da uyarı yok. Açık bırakılan sekme sessizce bayatlar. Erişim çerezi tek başına silinince sessiz yenileme çalıştı ve izleme kaydında iç 401 görülmedi (tek deneme). **2026-12-17 tekrarı:** erişim çerezinin süresi DOLUNCA (silinmeden) ilk geri çağırmanın iç çağrısı 401 alıyor, sayfa geçerli durum gösteriyor; belirleyici (§4) | oturum denemesi; izleme; süreç içi deney |
| U32 | ORTA | **Envanter yapıldı (C1): kalan uçlarda boş anlamında 404 yok.** Bazı uçlar 404'ü "boş" anlamında kullanıyor: yeni hesapta `analysis/best-models` ve `analysis/model-comparison` 404 dönüyor, Akademik doğru boş durumu gösteriyor. Her 4xx'i "hata" sayan bir düzeltme bu ekranları kırar | `perf_pages_user.json` `/academic` |
| U10 | ORTA | Beş sayfanın `layout()`'u API'yi eşzamanlı çağırıyor (Ana sayfa, Simülasyon, Eğitim, HPO, Tahmin). API yavaşken sayfa iskeleti gelmiyor, içerik alanı boş, gösterge yok: Simülasyon 6,6 sn, Tahmin 12,2 sn (6 sn gecikmeyle). Günlük karar `layout()`'u API çağırmıyor: 0,19 sn + 6 gösterge | `fault_matrix.json` `slow_6s_all_api` |
| U16 | ORTA | Yeni eğitim başladıktan sonraki ilk saniyelerde kart önceki koşunun hatasını gösteriyor | izleme + kart |
| U29 | KÜÇÜK | Tahmin "Modeli Eğit", sembol listesi zinciri bitmeden tıklanırsa sessizce bir şey yapmıyor | [prediction.py:541-543](../../dashboard/pages/prediction.py#L541-L543) |
| U8 | KÜÇÜK | **Düzeltildi (C1).** Durum alınamayınca canlı pencere seçiliyken "2026 test" bandı | `fault_matrix.json` |

### 2.2 Veri ve eğitim yolu (araştırmacı; U15, U19, U14 eski tek ajanlı hat kalırsa geçerli, B0)

| # | Şiddet | Bulgu | Kanıt |
|---|---|---|---|
| U15 | BÜYÜK (B0'a bağlı) | "En Eski" düğmesi altın kaynağının (borsapy) en eski tarihini tarih kutusuna yazıyor (`data.py:349`); tam indirme bu tek tarihi BIST'e de veriyor (`data.py:573` → `trading.py:861-869`): 30/30 hisse 2016-12-19'dan. RL 2013-06 ister (wf-v1); bu panel eğitilemez. Uyarı yalnız `earliest < bist_min` iken çıkıyor; 2013-06 kuralı hiçbir yerde söylenmiyor. Tarih kutusunun varsayılanı 5 yıl önce, yer tutucusu İngilizce ("Start Date"). Elle 2013-01-02 yazılınca tam indirme 106.714 satır üretti ve eğitim kabul etti | [data.py:355-422](../../dashboard/pages/data.py#L355-L422) |
| U19 | BÜYÜK (B0'a bağlı) | D4 gerçek yolda: `data_fetcher.py:437`'deki `min_last_date` aslında bütün dosyanın en son tarihi ve tek `fetch_from` her hisseye uygulanıyor. 5 hisselik eski dosyaya 30 hisseyle "Güncelle (sadece eksik)" → 25 hisse yalnız 2026-05-13'ten (149 gün). Dönüşte hisse başına kapsam yok; arayüz "Güncelleme tamamlandı: +4.470 yeni satır" dedi. Sonraki eğitim kapıda başka bir nedenle ("panel 2016-06-22'de başlıyor") reddedildi; asıl sorun söylenmedi | `data_fetcher.py:437-446`; dosya gruplaması |
| U14 | ORTA | Yerel ortak panel 5 hisseye inmiş ve 2026-05-12'de kalmıştı (önceki tur Q8: bir test ortak paneli ezebiliyor). Eğitim tahmini "5 sembol" dedi | yedek: 12.690 satır |
| U2 | BÜYÜK (operasyon) | Yerel `venv` `requirements.txt`'ten kaymış: `python-multipart`, `arch`, `statsmodels`, `rliable`, `pyarrow` yok. Bu makinede giriş imkânsız (`/auth/login` 500, yolculuğun sıfırıncı adımı). Kurulumu doğrulayan bir adım yok; ev makinesi hafta sonu aynı dosyalardan kurulacak | sunucu günlüğü |
| U20 | KÜÇÜK | Veri güncellemesi 30–36 sn; bu sürede yalnız dönen gösterge, kaynak bazında ilerleme yok | `interactions.json` |

### 2.3 Yolculuk ve içerik

| # | Şiddet | Bulgu | Kanıt |
|---|---|---|---|
| U3 | ORTA | Ana sayfa araştırma vitrini; yeni kullanıcıya "buradan başla" ya da sıradaki adım yok. Operasyonel uyarı ("Günlük iş 11 Ara'dan beri çalışmadı") ve marj kartı standart kullanıcıya da gösteriliyor | ana sayfa |
| U5 | ORTA | Standart kullanıcı araştırmacı eylemlerini görüyor. **Düzeltildi (B2, 2.36.0; plan §9.2.22)** | yapı çıkarımı |
| U17 | ORTA | Eğitim sonuç kartı: 5 uzun uyarı (Türkçe karaktersiz, iç atıflı: "Faz 9 §9.9", "K26", "deneme kaydında açık: obs_health"); metrik etiketleri İngilizce ("Cumulative Return", "Sharpe Ratio"); değerler biçimsiz (0.0468; 104680.7390) | eğitim kartı |
| U27 | ORTA | Tahmin model listesinde "MAPE" sütunu log-getiri hedefinde anlamsız (%175, %190, %334); "Yön" %47–51. Başarım ölçüsü gibi sunuluyor | tahmin sayfası |
| — | bilgi | Simülasyon sayfası 5.167 px, 17 kart, 6 grafik; standart kullanıcıya "tohum (12 eğitimden hangisi)" soruluyor. Rehber 6.591 kelime tek sayfa. B3'te ele alınır | yapı çıkarımı |

### 2.4 Dil ve biçim

| # | Şiddet | Bulgu |
|---|---|---|
| U1 | KÜÇÜK | **Düzeltildi (E, 2.42.0).** Giriş ve parola değiştirme sayfaları Türkçe karaktersiz ("Giris", "icin", "basvurun", "Parola degistir", "once") |
| U6 | KÜÇÜK | Tahmin ve eğitim formları: "Getiri ozellikleri", "Turk makro", "Capraz varlik", "ICEEMDAN gurultu filtresi", "Log getiri (onerilen)…saglar", "Faz 1 (56 ozellik, temel RL)", "Altin Ons"; eğitim tahmini "varsayilan katsayi (bu makinede henuz kosum yok)" |
| U30 | KÜÇÜK | **Düzeltildi (E, 2.42.0; günlük karar sayfası arşivde).** Bildirimler Türkçe karaktersiz; günlük karar gerekçeleri İngilizce ("Weak signal … below threshold"); uyarılarda iç kodlar ("K13 açık iş"); denetim kaydı saatleri UTC, "Son giriş" TRT (P9) |

### 2.5 Performans (yerel, tek geçiş, sıcak önbellek; VDS'e genellenmez)

| # | Şiddet | Bulgu | Kanıt |
|---|---|---|---|
| U11 | ORTA | Rehber tek açılışta 802 KB (tek yanıt 441 KB). Veri sayfası açılışta 209 KB'lık liste. Tahmin açılışta canlı altın çekimi 2,0 sn. Simülasyonda "2026 sınav" geçişi tarayıcıya 334 KB (iç yanıt 1 MB). Uygulama yanıtları sıkıştırmıyor; VDS önünde Cloudflare + Nginx Proxy Manager var, sıkıştırma orada olabilir (doğrulanmadı) | `perf_pages_user.json`, `interactions.json` |
| — | bilgi | Menüden geçiş (standart rol, n = 1, ana sayfa hariç; o pencere boş kaldı): 10 sayfa 0,08–0,74 sn, Tahmin 2,6 sn (altın çekimi). Tek geçişte 3–10 geri çağırma olduğu için "p95" aslında en büyük değer | `perf_pages_user.json` `method` |
| — | bilgi | 20 bin adımlık eğitim sürerken Simülasyon açılışı ilk ölçümde 2,5 sn, sonra 1,0–1,3 sn (boşta ~1,0); ana sayfa 0,4–0,6 sn; durum ucu 7 ms. Eğitim sürerken ikinci kullanıcının girişi ölçülmedi | `interactions.json` |

### 2.6 Olumlu bulgular (korunacak)

| # | Bulgu |
|---|---|
| U9 | Bütün yanıtlar `{}` iken 11 sayfada 0 geri çağırma istisnası: sayfalar savunmalı yazılmış |
| U12 | Simülasyon etkileşimleri 0,03–1,1 sn; kartlar, gün özeti ve tablo tutarlı; konsol hatası yok |
| A5 | Simülasyon kartları defterle birebir (değer, günlük ve toplam K/Z, maliyet) |
| U18 | Eğitim ETA'sı tek koşuda tuttu (~18 sn tahmin, 0,3 dk gerçek); genelleme için daha çok koşu gerekir |
| U22 | İş yokken sayfa yoklaması yok (6 sayfa, 45 sn, 0 geri çağırma). Üst çubuğun 60 sn'lik zili bu pencereye girmedi |
| U31 | Kullanıcı oluşturma: geçici parola bir kez, varsayılan rol `user`, denetim kaydı |
| — | Yanlış rolle `/users` "Yetkisiz erişim" |

## 3. Sonraki paketlere etkisi (öneri; B4 onayından sonra uygulanır)

| Bulgu | Önerilen düzeltme | Paket |
|---|---|---|
| U25, U7, U13, U23, U24, U33 | **İletim katmanında tipli sonuç, ekleyerek.** Tek `_call(method, path, …)` → `ApiResult(ok, status, data, detail)`, `__bool__ = ok`; `_post_raw`'ın `{ok, status, body}` biçimi yeniden kullanılır. Mevcut `_get`/`_post`/`_request` ince şim olarak kalır (`r.data if r.ok else None`): 82 çağrı noktası ve `fault_server.py` çalışmaya devam eder. Son hata `flask.g`'ye yazılır; ortak `api_error_alert()` sunucunun gerekçesini ve durum kodunu gösterir. Önce yazma eylemleri taşınır (`start_training`, `update_data`, `train_prediction`, `start_hyperopt`, `run_marl_forward`), sonra yoklamayı yöneten durum okumaları. 401 tek yerde ele alınır (girişe yönlendirme). Zaman aşımı `asyncio.wait_for` ile uygulanır. `none_handling.json` bir mandal testine bağlanır: "geçerli durum gibi görünen" nokta sayısı yalnız azalabilir | C (arayüz–API) |
| U32 | Boş anlamında 404 dönen uçların envanteri; ya 200 + boş gövdeye çevrilir ya da açıkça beyaz listeye alınır | C |
| U28 | `prediction /train` ortak `background_jobs`'a taşınır. Rotalarda `.add_task(` çağrısını ve `BackgroundTasks` parametresini AST ile yasaklayan bekçi testi (boş izin listesi; yorumlarda geçtiği için grep değil AST); kullanılmayan `BackgroundTasks` parametreleri (`trading.py:240`, `hyperopt.py:316`) kaldırılır. `/analysis/generate-report` taşınmaz: bilinen bozuk (G5), kaldırma listesiyle birlikte kaldırılır ya da 410 döner | C |
| U26 | Sayfa API biçimine uyarlanır; sözleşme testi bu sınıfı yakalar (§4) | C |
| U15, U19, U14 **(düzeltildi 2.35.0, plan §9.2.20)** | (B0 eski hattı tutarsa) Veri sayfasında "RL için hazır mı?" denetimi (her hisse 2013-06'dan, son seans, kapsam); varsayılan başlangıç `RL_DATA_START`; "En Eski" yalnız altın/makroya; artımlı güncellemede hisse başına başlangıç (D4) ve hisse başına kapsam dönüşü. 2013-06'dan tam indirmenin 30/30 hisseyi gerçekten 2013-06'dan döndürdüğü ayrıca doğrulanır | C (veri) |
| U2 **(yapıldı 2.34.0, plan §9.2.19)** | Tek komutluk kurulum denetimi (`requirements*.txt` ↔ kurulu sürümler, kritik içe aktarmalar); ev makinesinde F0'dan önce koşulur | C (operasyon), F0'dan önce |
| U10 | `layout()` API çağırmaz; durum ilk geri çağırmayla ve göstergeyle gelir | E |
| U3, U5, U17, U27 | Rol bazlı menü, ilk giriş yönlendirmesi, araştırmacı ekranlarının Araştırma bölümüne taşınması, kullanıcı dilinde sonuç kartları | B3/E |
| U1, U6, U30 | Türkçe karakter ve biçim geçişi (`fmt.py`); İngilizce etiketlerin çevrilmesi | E |
| U11 | Rehber bölümlere ayrılır ya da tembel yüklenir; veri listesi özetlenir; uygulama düzeyinde GZip (düşük öncelik) | E |

## 4. A'nın kalan işleri (B ve C'den önce)

**Yapıldı (2026-12-17, ev makinesi): A1 sözleşme testi** [tests/test_api_contract.py](../../tests/test_api_contract.py)
(4 kontrol) + statik çözümleyici [scripts/audit/contract_keys.py](../../scripts/audit/contract_keys.py). Kapsam K-F12-5'e
göre daraltıldı: arşive gidecek dört sayfa (Eğitim, HPO, Modeller, Günlük karar) taranmadı. Şema kaynağı: `response_model`'li
11 uçta OpenAPI (statik), diğerlerinde tohumlanmış süreç içi uygulamadan kayıt (geçici kimlik veritabanı ve çalışma alanı,
gerçek oturum çerezi, yalnız okuma; kayıt dosyası yalnız anahtar yollarını tutar). Sonuç: 49 çağrı noktası, 224 okunan
yol; 14 kalem triyaj edildi: U26 (3 anahtar grubu), **yeni U34 ve U35**, U25 sınıfından `make_prediction` `detail`'i ve
bir isteğe bağlı anahtar. **Kapsam defteri, doğrulanamayanlar:** yazma uçları kayda alınmadı (yan etki; C'deki tipli
sonuç taşımasında her biri kendi testini alır); ağa çıkan `get_earliest_date` ve şemasız `get_price_history`
kaydedilmedi; `get_notifications` boş durumda kaydedildi (iş yok); 13 çağrı noktasının sonucu `dcc.Store`'a ya da
seçenek listesine gittiği için statik izlenemedi. Üç durumlu sınıflama ve 404 envanteri (maddenin ikinci yarısı) bu
adımda yapılmadı; aynı gün aşağıdaki paragrafta yapıldı.

**Yapıldı (2026-12-17, ev makinesi): A1 ikinci yarısı, statik.** (1) **Üç durumlu sınıflama**
([call_point_states.json](measurements/phase12-a/call_point_states.json)): kalan sayfalardaki 49 çağrı noktası, hata
yolunda ekranda ne göründüğüne göre elle sınıflandı (girdi `none_handling.json` + `api_client` yardımcılarının hata yedekleri;
sayfa düzeyinde `fault_matrix.json` ile tutarlı). Sunucunun gerekçesini gösteren **4** (hepsi ham yardımcılı hesap/kullanıcı
eylemleri), genel hata **16** (beşi "Sunucu yanıt vermedi" diyor, oysa 4xx'te sunucu yanıt verdi; üçü tahmini gerekçe
yazıyor), **geçerli durum gibi görünen 24**, başarı gibi görünen 2 (U37), hata ile boşu ayırmayan 2, başarısız okumaya göre
yazma isteği gönderen 1 (U38). Kök neden ortak: yardımcıların çoğu hatayı `or {}` / `or []` ile boşa çeviriyor (sayfa ayırt
edemez). Yeni bulgular U36–U39 (§2.1). (2) **404 envanteri** (U32;
[not_found_inventory.json](measurements/phase12-a/not_found_inventory.json),
[scripts/audit/not_found_inventory.py](../../scripts/audit/not_found_inventory.py)): rota işleyicilerinde 18 nokta. "Boş"
anlamında 404: `analysis/best-models` ve `analysis/model-comparison` (rapor üretilmemiş), `apply-decision` (karar yok; arşive
gidiyor), tahmin `price-history` ve `explain/{symbol}` (veri ya da model yok), tahmin `POST /train` (veri dosyası yok:
`FileNotFoundError` → 404). Kalanlar gerçek "kaynak yok" (kimlikle istenen kayıt: kullanıcı, çalışma, model; altısı arşive
giden hatta). C'de bu uçlar ya 200 + boş gövdeye çevrilir ya da beyaz listeye alınır. **Kapsam defteri:** sınıflama çağrı
düzeyinde tarayıcıyla doğrulanmadı (bu makinede tarayıcı aracı yok); `simulation.py:966` ve `users.py:193` belirsiz kaldı;
arşive gidecek dört sayfa sınıflanmadı. Madde 2–4 (dört durum matrisi, akışlar, A3 yeniden ölçüm) tarayıcı gerektirdiği
için yapılmadı. **Madde 5 (U24 tekrarı) süreç içi yapıldı, doğrulandı:** geçici kimlik veritabanında erişim çerezinin süresi
geçirilip Dash geri çağırması tetiklendi; iç API çağrısı her denemede 401 aldı, sayfa geçerli bir durum gösterdi (Hesabım:
"Aktif oturum bilgisi yok"); sonraki istek düzeldi. Belirleyici (zamanlamaya bağlı değil). Kök neden ve düzeltme önerisi
yerel notta; düzeltme C'de yapılır.

**Zorunlu:**
1. **A1 sözleşme testi** (`tests/test_api_contract.py`; iki yarısı da yukarıda yapıldı, ikincisi statik): tohumlanmış gerçek yanıtlar kaydedilir, sayfanın okuduğu anahtarlar
   AST ile çıkarılır, karşılaştırılır (U26 sınıfı). Çağrı noktaları görünen sonuca göre üç sınıfa ayrılır: sunucunun gerekçesi
   gösteriliyor / genel hata gösteriliyor / geçerli durum gibi görünüyor (`fault_matrix.json` ile birleştirilir). 404'ü boş
   anlamında kullanan uçlar envantere girer (U32). C'deki arayüz–API taşımasının güvenlik ağı budur.
2. **Dört durum matrisi** sayfa başına: boş, dolu, iş çalışıyor, hata; "iş çalışıyor" sütunu eksik.
3. **Akışlar:** HPO başlatma ve iptal (`_post_raw`); tahmin "Tahmin Yap" sekmesi; model silme; Hesabım parola değişimi ve
   "diğer oturumları kapat"; iki sekme aynı anda; geri/ileri/yenileme.
4. **A3 yeniden ölçüm:** ana sayfa penceresi; soğuk ve sıcak önbellek; boşta 5 dakika (üst çubuk zili dahil); eğitim
   sürerken ikinci kullanıcının girişi.
5. **U24 tekrarı:** erişim çerezi düştükten sonraki ilk geri çağırmada iç 401 olup olmadığı, birden çok denemeyle.

**Örneklemle yetinilebilir:** koyu tema ve dar ekran (testleri var), Rehber iç bağlantıları, araştırmacı rolünde sayfa başına
performans.

## 5. Fable kapısı G-A (2026-12-16): Küçük revizyon → v0.2

İşlenenler: U25 sarmalayıcı katmanına taşındı (70'te 55 dönüştürme, 9 ham; sayfa düzeyi sayım alt sınır); 404'ün "boş"
anlamı (U32); zaman aşımının uygulanmaması ayrı bulgu (U33 = P7); U23 ikiye bölündü ve veri yarısı yeniden gözlendi (yanlış
gerekçe); U2 BÜYÜK'e çıkarıldı; U15/U19 B0'a bağlandı; U24 standart kullanıcı için BÜYÜK; U26'nın kök nedeni bulundu
(sözleşme uyuşmazlığı); U28 ifadesi daraltıldı ("pano kilitleniyor" değil, "geri çağırma askıda"); performans etiketleri
(n = 1, sıcak, p95 = en büyük, ana sayfa penceresi boş) düzeltildi ve pencere sınırları ölçüm dosyasına yazıldı; U22, U18 ve
eşzamanlılıktaki ilk 2,5 sn'lik ölçüm notlandı; U5/U23 "bkz. P8"e kısaltıldı; tipli sonuç tasarımı ve bekçi testi önerisi
§3'e işlendi; `/analysis/generate-report` taşınmayacak. A'nın kalan işleri §4'te.

## 6. E sonrası durum (2026-12-21, 2.43.0; kapanışta gözden geçirildi 2026-12-22)

- **Arşivle kapandı** (Eğitim ve Tahmin sayfaları): U6, U13, U16, U17, U26, U27, U28, U29, U34, U35, U37.
- **E'de kapandı:** U1, U3, U20, U30, U36, U40.
- **Kısmen kapandı:** U10 (genel yükleme göstergesi; plan §9.2.32) ve U11 (Rehber küçüldü; Veri listesi, simülasyon yanıtı ve sıkıştırma kaldı).
- **Daha önce kapandı:** U2 (C0); U14, U15 ve U19 (C2); U5 ve U23 (B2); U7, U8, U25, U32, U33, U38 ve U39 (C1); U24 (C1 ve GY2).
- **Olumlu gözlemler** (düzeltme istemez): U9, U12, U18, U22, U31. U4 ve U21 numaraları kullanılmadı.
- Tarayıcı isteyen akışlar (zorunlu parola, iki sekme, geri / ileri / yenileme, düşen oturum) artık `tests/test_e2e_journeys.py`'de.

## Versiyon geçmişi

- v0.7 (2026-12-22): kapanış gözden geçirmesi; her numaranın durumu §6'da, U10 ve U11 kısmen.
- v0.6 (2026-12-21): E sonrası durum (§6); U40 kapandı.
- v0.5 (2026-12-21): E PR 2 ile U1, U30, U36, U37 kapandı; yeni U40 (§2.1).
- v0.3 (2026-12-17): A1 sözleşme testi (§4); yeni U34, U35 (§2.1).
- v0.4 (2026-12-17): A1 ikinci yarısı statik (üç durumlu sınıflama, 404 envanteri; §4); yeni U36–U39 (§2.1).
- v0.2 (2026-12-16): G-A bulguları işlendi (§5); U32, U33 eklendi; U26 kök neden; §4 kalan işler.
- v0.1 (2026-12-16): ilk taslak; canlı gezinti, hata enjeksiyonu, A1 statik taraması, A3/A5 ölçümleri.
