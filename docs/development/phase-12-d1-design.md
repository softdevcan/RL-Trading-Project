# Faz 12 D1 — Sanal portföy: tasarım

**Durum:** v0.3 (2026-12-19) · Fable iki okumada koşullu geçti, koşullar işlendi (§10) · **kullanıcı kararları K-D1-1…4 alındı (2026-12-19, önerildiği gibi; §9)** · PR 1 (kayıt, hesap, API) yazıldı
(2.39.0, plan §9.2.30) · PR 2 (sayfalar) yazıldı (2.40.0, plan §9.2.31)
**Üst belgeler:** [plan](phase-12-plan.md) §4 D1 · [B3 yolculuğu](phase-12-b3-journey.md) §3 (onaylı) ·
[M9 ön kaydı](phase-12-m9-prereg.md) · [M8 ileri veri eki](phase-11-m8-forward-annex.md)

## 0. Özet

Kullanıcı vitrinden bir strateji seçer, sanal sermayesini yazar ve "başlat" der. Portföy bir sonraki işlem günü başlar.
Her akşam günlük işten sonra değeri, 1/N'e göre farkı ve elindeki hisseler güncellenir.

- **Saklanan:** portföy başına birkaç yüz baytlık tek bir kayıt (strateji, sermaye, ilk gün). Değerler saklanmaz; ortak
  fiyat panelinden her seferinde aynı sonuçla yeniden hesaplanır (§3).
- **Dokunulmayan:** M8 ve M9 ileri defterleri, günlük iş, defter çekirdeğinin altı dosyası. D1 bunları yalnız okur ya da
  çağırır.
- **Kapanan:** vitrin gelince M8'in iki ayrıntı ucu ve simülasyon sayfası standart kullanıcıya kapanır (B3 §2 madde 4).
- **İki PR:** önce kayıt, hesap ve API; sonra sayfalar.

## 1. Kapsam

**D1'de:**
- portföy kaydı, hesabı ve dört API ucu;
- Stratejiler, Portföylerim, Portföy başlat ve Portföy sayfaları;
- Başla'nın standart kullanıcı görünümü (B3 §3.4). B3 bunu E'ye koymuştu; bugünkü ana sayfa M8'in kapanacak ucunu
  okuduğu için D1'de değişmek zorunda. Araştırmacının ana sayfası E'ye kadar aynı kalır.

**D1'de değil:**
- menünün yeniden düzeni, Nesiller, Deneyler, İşler ve arşivleme (E);
- portföye ad verme, düzenleme, silme, paylaşma, dışa aktarma;
- geçmiş başlangıç günü (K-F12-11);
- nesiller arası karşılaştırma (plan §4 D2; B3 §3.4).

## 2. Davranış kuralları

### 2.1 Portföy kendi başlangıcından koşar

Portföy, başladığı gün yalnız nakitten oluşur ve strateji o günden itibaren bu portföy için karar verir. Ortak defterin
günlük yüzdesi kopyalanmaz.

- **Neden:** kullanıcı "ben başlattım" der. Eldeki lot, maliyet ve al-tut'un anlamı kendi başlangıcına bağlıdır.
- **Ölçüm** ([probe.json](measurements/phase12-d1/probe.json); M8'in 2026 test penceresi, 14 farklı başlangıç günü). Sayılar,
  pencere başından koşan aynı stratejiyle ağırlık farkının yarısıdır; 14 başlangıcın en büyüğü:

| Strateji | Kesirli: 1. seans | 5. seans | 23. seans | 60. seans | Tam lot (100.000 TL): 60. seans |
|---|---|---|---|---|---|
| Öğrenen M8 | %4,6 | 0 | 0 | 0 | %1,1 |
| Öğrenen M9 | %2,1 | 0 | 0 | 0 | %1,2 |
| 1/N | 0 | 0 | 0 | 0 | %1,3 |
| Min-varyans (aylık) | %22,0 | %11,6 | 0 | 0 | %1,2 |
| HRP (aylık) | %9,6 | %6,7 | 0 | 0 | %1,5 |
| Al-tut | %10,9 | %10,9 | %11,4 | %11,3 | %11,4 |

  Öğrenen stratejilerin hedefi birkaç gün içinde, aylık kurallarınki ilk ay dönümünde ortak defterle birleşir. Tam lotta
  %1–2'lik bir yuvarlama farkı kalır. Al-tut tanımı gereği ayrı kalır: başladığı günün eşit ağırlığını tutar.
- Vitrindeki getiri ile portföyün getirisi yine de aynı çıkmaz: vitrin ileri testin başından ve kesirli hesaplanır.
  Portföy sayfası bunu tek cümleyle söyler.

### 2.2 İlk işlem günü

- **Kural:** portföy, oluşturulduğu takvim gününden (İstanbul saati) **sonraki** ilk işlem günü başlar. M9 için en erken
  2027-01-04.
- Karar bir önceki seansın kapanışıyla verilir, alım o günün açılış fiyatından yapılır (ortak defterle aynı düzen).
- Sabah açılıştan önce oluşturulan portföy de ertesi gün başlar. Böylece hiçbir portföy, oluşturulduğu anda bilinen bir
  günle başlayamaz ve kural saat hesabı gerektirmez.
- **Tatil takvimi tutulmaz.** Kayda `start_date = max(oluşturma günü + 1, neslin ileri başlangıcı)` yazılır; M9 alt sınırı
  böylece kaydın kendisindedir. Gerçek ilk gün, panelde bu tarihe eşit ya da sonra gelen ilk seanstır
  (`forward_job.start_row`, bugünkü kural). Panel geç yazılsa da ilk gün değişmez. Sayfa hafta sonunu atlayarak "en erken
  22 Aralık Salı; tatilse sonraki işlem günü" yazar.

### 2.3 Kapatma

- **Kural:** portföy, kapatıldığı takvim gününün (İstanbul saati) **kapanışıyla** kapanır: son seansı, `close_date`'e eşit ya
  da ondan önceki son seanstır.
- **Kesinleşme:** panelin son günü `close_date`'e ulaştığında ya da onu geçtiğinde. O ana kadar durum "kapanıyor"dur. Hafta
  sonu kapatılan portföy pazartesi akşamı, günlük iş durmuşken kapatılan ise eksik günler gelince kesinleşir.
- **Neden:** gün içindeki düşüşü görüp dünkü değerle çıkmak mümkün olmasın. Yeni portföy en erken ertesi gün başladığı için
  "kapat ve yeniden başlat" da hiçbir günü atlatmaz. Kural, günlük iş durduğunda da aynıdır: eksik günler sonradan gelince
  kapanan portföye de işlenir.
- Satış yapılmış sayılmaz ve satış maliyeti düşülmez; sayfa bunu yazar.
- Kapanan portföy listede kalır, silinemez ve yeniden açılamaz (B3 §3.2). "Kapat ve yeniden başlat", kapatıp sihirbazı aynı
  stratejiyle açar. (Uygulama, 2026-12-19: iki ayrı adım; kapanmış portföyün sayfasında "Aynı stratejiyle yeni portföy".)
- **Başlamadan vazgeçme:** bugün `start_date`'ten önceyse portföy iptal edilebilir ve kaydı silinir. Hiç seans görmediği için
  gizlenen bir sonuç yoktur. İlk gün geldikten sonra yalnız kapatılabilir. İki iş ayrı uçtadır (§5): gece yarısı gelen bir
  "vazgeç" isteği kapatmaya dönüşmez.
- İlk gün tatile denk gelir ve portföy o gün kapatılırsa hiç seans görmeden kapanır: değeri sermayesidir, sayfa bunu yazar.

### 2.4 Sınırlar

Tam sayı lot küçük sermayede stratejiyi bozar; para nakitte kalır (aynı ölçüm, altı strateji, 60 seans):

| Sermaye (TL) | Nakitte kalan ortalama pay | Kesirli deftere göre günlük sapma (std) |
|---|---|---|
| 1.000 | %63–82 | 102–127 bps |
| 5.000 | %25–40 | 41–62 bps |
| 10.000 | %11–19 | 18–30 bps |
| **25.000** | **%4–8** | **7–12 bps** |
| 50.000 | %2–5 | 4–6 bps |
| 100.000 | %1–3 | 2–3 bps |

- **Sermaye:** en az 25.000, varsayılan 100.000, en çok 10.000.000 TL. Üst sınır, emirlerin fiyatı etkilemediği varsayımını
  büyük tutarlara taşımamak içindir; ölçüme dayanmaz.
- **Adet:** kullanıcı başına en çok 5 açık portföy; kapananlar için sınır yok. Gerekçe §3.3.

### 2.5 Kıyas ve dil

- Her portföyün 1/N ve al-tut çizgisi **aynı ilk gün, aynı sermaye, aynı tam lot kuralıyla** hesaplanır ve gizlenemez.
  "1/N'e göre" farkı yüzde puandır. Portföy 1/N ise fark satırı gösterilmez.
- Portföy sayfasında Sharpe yoktur.
- Liste nesle göre gruplanır. Nesiller arası fark, sıralama ya da "en iyi" yoktur.
- Onay özetinde ve portföy sayfasındaki "Bu benzetim nasıl çalışır" panelinde yazılacaklar:
  - sanal para; gerçek emir verilmez, yatırım tavsiyesi değildir;
  - 20 bps gidiş-dönüş maliyet; karar kapanışta, işlem ertesi açılışta; tam lot;
  - her emir açılış fiyatından dolmuş sayılır; hisse tabandan açıldıysa o gün satılamaz;
  - nakitte kalan para gecelik faiz kazanır;
  - fiyatlar temettü ve bölünme için düzeltilmiştir. Temettü ayrıca nakit olarak yatmaz, getiriye yansır. Bu yüzden ekrandaki
    fiyat zamanla borsadaki fiyattan ayrılabilir;
  - birkaç haftalık sonuç büyük ölçüde şanstır; geçmiş getiri güvence değildir;
  - M8 öğrenen stratejisi tek bir eğitimdir; hangi eğitimin gösterileceği kuralı ileri test başladıktan sonra yazıldı
    (K-F12-13);
  - M8 ve M9 portföylerinin farkı ön kayıtlı bir karşılaştırma değildir.

## 3. Hesap

### 3.1 Yeni modül: `marl/portfolio_book.py` (salt okuma)

`compute(gen, sid, capital, start_date, close_date=None)`:
1. Ortak ileri panel ve marj kapsamı: `forward_views._forward_market` (M8 ve M9 aynı paneli okur).
2. İlk karar satırı: `forward_job.start_row(dates, start_date)`. Yoksa "bekliyor".
3. `sim_ledger.run`, tam lot (`LedgerState.start(..., integer=True)`), panelin son satırına ya da `close_date`'e kadar.
4. Aynı satırlar ve sermayeyle `rule/ew` ve `rule/bh`.
5. Gün özeti ve eldeki hisseler: `forward_views.daily_book`.

Beş adımın hepsi bugün var olan işlevlerdir; yeni muhasebe yazılmaz. Defter çekirdeğinin altı dosyası (`sim_ledger`,
`accounting`, `weights`, `obs_spec`, `frozen_policy`, `rule_baselines`) değişmez (plan §9.2.13 N3).

### 3.2 Aynı girdi, aynı sonuç

Panel yalnız sona eklenir ve eski satırların bit-eş kaldığı her güncellemede denetlenir (`forward_panel.check_prefix`).
Bu yüzden geçmiş değerler yeni gün gelince değişmez ve ara sonuç saklamak gerekmez.

Değişebileceği tek durum kodun, kütüphanenin ya da makinenin değişmesidir. Tam lotta son basamaktaki bir fark bir lotun
yuvarlanmasını çevirebilir ve geçmiş değer birkaç lira oynar. Çekirdek M9 okumasına kadar donuk; `test_portfolios` sabit bir
portföyün lotlarını literal değerlerle karşılaştırır ve böyle bir değişikliği yakalar. Test dondurulmuş arşivi ister: CI'da
değil, ev makinesinde koşar ve veri yoksa atlamaz, hata verir. Temel imaj ya da kütüphane yenilenirken plan §2 eşlik
kapısıyla birlikte koşulur.

### 3.3 Süre

| ms | ev makinesi | sunucu (üç koşu) |
|---|---|---|
| Panelden ortak girdilerin kurulması (günde bir) | 113 | 191–196 |
| Seans başına: öğrenen M8 | 0,5 | 0,8–1,1 |
| Seans başına: öğrenen M9 | 1,0 | 5,6 / 10,5 / 18,0; ayrı kısa süreçlerde 1,7–2,1 |
| Seans başına: 1/N, al-tut, HRP | 0,1–0,2 | 0,3–2,3 |
| Seans başına: min-varyans | 1,2 | 3,2 |
| Seans başına: gün dökümü | ≤ 0,05 | ≤ 2,0 |
| Tek seanslık portföyün tamamı (ortanca): min-varyans | 22 | 59 |
| Tek seanslık portföyün tamamı (ortanca): ötekiler | 0,7–2,9 | 1,6–6,5 |

([ev](measurements/phase12-d1/probe.json), [sunucu](measurements/phase12-d1/probe_vds_timing.json);
`scripts/marl/d1_probe.py`. Serileştirme dahil değil.)

- **M9'un sunucudaki süresi oynak ve nedeni bulunmadı.** Min-varyansın matris hesabıyla iş parçacığı çekişmesi sınandı,
  doğrulanmadı. Bu yüzden tasarım tek bir süreye dayanmaz; aşağıdaki iki sınır iş miktarını sınırlar, süre canlıda ölçülür.
- **Seans sınırı:** herhangi bir seansta en çok 5 portföy açıktır ve kapananın yerine açılan ertesi gün başlar. Kapananlar
  dahil toplam seans, 5 × geçen seansı aşamaz.
- **Adet sınırı:** kapanan portföy sayısı sınırsızdır ve tek seanslık portföy de bedava değildir (min-varyans her başlangıçta
  bir optimizasyon çözer). Bu yüzden liste açık portföyleri ve kapananların **en yeni 20'sini** hesaplar; gerisi "daha eski"
  ile 20'şer gelir. Sayfalama kayıttan yapılır, hesap gerektirmez.
- **Önbellek:** D1'in kendi süreç içi önbelleği; liste özeti 256 kayıt, gün dökümü 16 kayıt. Anahtar: strateji, sermaye, ilk
  gün, kapanış günü ve girdi dosyalarının imzası. Kesinleşmiş portföyün anahtarında imza yoktur: yeni seans onu yeniden
  hesaplatmaz. Aynı anahtarı isteyen eşzamanlı istekler tek hesabı bekler.
- **Beklenen süre:** 5 açık M9 portföyünde günün ilk listesi, sakin sunucuda (portföy ve seans başına ~3 ms) 126 seansta ~2 sn;
  ölçülen en kötü hızda (~23 ms) 20 seansta ~2 sn, 126 seansta ~14 sn.
- **Kural:** hesap süresi sunucu kaydına yazılır. Canlıda 2 sn'yi geçen ilk listede kaldığı yerden sürdürme eklenir: önbellek
  son defter durumunu da tutar, yeni seans yalnız bir adım koşar. Sürdürülen tam lot koşusu altı stratejide ve iki makinede
  tam koşuyla bit-eş çıktı. v1'de yazılmaz; ilk 20 seans dolmadan gerekmez.
- **Canlı ölçüm (2.39.0, 2026-12-19, M8; [dosya](measurements/phase12-d1/live_timing_vds_v2390.json)):** 20 seanslık 5 portföy
  0,25–0,28 sn. Yeni açılan süreçte ilk liste 2,0 sn, çoğu bir kerelik kurulum. Sürdürme gerekmiyor; M9 için ölçüm 2027-01-04'ten
  sonra yinelenir.

## 4. Kayıt

`workspaces/<kullanıcı>/portfolios/<id>.json`, portföy başına bir dosya (`workspace.py`'ye yeni tür `portfolios`):

```json
{"schema": 1, "id": "<32 hex>", "strategy": "m9/ogrenen", "sid": "ensemble/m9/g201", "capital": 100000.0,
 "start_date": "2027-01-04", "created_at": "2026-12-21T14:05:00+03:00", "close_date": null, "owner": "<kullanıcı kimliği>"}
```

- **`sid` oluşturma anında kataloğdan yazılır** ve sonra değişmez. Katalog ileride başka bir eğitime geçse de var olan
  portföyün stratejisi değişmez. `sid` hiçbir yanıta ve hata metnine girmez.
- Yazma atomiktir (geçici dosya + `os.replace`). Oluşturma ve kapatma, kullanıcı başına kilit altında sınır denetimiyle
  birlikte yapılır; aynı anda gelen iki istek sınırı aşamaz.
- `owner` okurken oturum sahibiyle karşılaştırılır; uymayan kayıt yok sayılmaz, 404 döner ve sunucu kaydına yazılır. Dosya
  yalnız kullanıcının kendi dizininde aranır; ortak dizine de bakan `read_dirs` / `find_file` kullanılmaz. Kullanıcı alanı
  çözülemiyorsa (kimlik doğrulama ya da yalıtım kapalı) uçlar 409 döner, ortak dizine yazılmaz.
- Veritabanı yerine dosya: plan D1 ve B3 §6.4 çalışma alanını seçti, yalıtım testleri onu kapsıyor, sunucuda kalıcı diske
  bağlı.
- Bozuk ya da okunamayan kayıt listede "okunamadı" diye görünür; sessizce atlanmaz, ötekileri düşürmez.

## 5. API

| Uç | İş | Yanıt / hata |
|---|---|---|
| `GET /api/portfolios?before=` | açıklar ve kapananların 20'şerlik sayfası, sınırlar, nesil başına ilk olası gün, güncellik | özet satırları |
| `POST /api/portfolios` | `{strategy, capital}` | 201; katalog dışı ya da sınır dışı 422; adet dolu 409 |
| `GET /api/portfolios/{id}?day=` | seri, kıyaslar, seçilen günün özeti ve eldeki hisseler (varsayılan son gün) | 404 |
| `POST /api/portfolios/{id}/close` | kapatma | başlamadıysa ya da zaten kapalıysa 409 |
| `DELETE /api/portfolios/{id}` | başlamadan vazgeçme | ilk gün geldiyse 409 |

- **Sahiplik** tek bağımlılıktadır (`OwnPortfolio`): `id` biçimi denetlenir, dosya yalnız oturum sahibinin dizininde aranır.
  Başkasının portföyü 404'tür; var olduğu söylenmez. Araştırmacı da yalnız kendininkileri görür.
- Gövdedeki `sid` ya da başka alanlar yok sayılır.
- Günlük döküm tek gün döner. Bir yıllık döküm 30 hisseyle yüz binlerce sayı olurdu.
- Oluşturma, kapatma ve vazgeçme denetim kaydına yazılır.
- Dondurulmuş arşiv ya da panel yoksa 409, nedeniyle.

**Aynı pakette kapanır:** `GET /api/marl/forward/view` ve `/forward/product` araştırmacıya geçer. Standart kullanıcıya açık
uçların listesi (`test_roles` `OPEN`) iki eksilir, beş artar.

## 6. Sayfalar

| Sayfa | Rota | Kaynak |
|---|---|---|
| Stratejiler | `/dash/strategies` | `GET /api/marl/catalog` (hazır); B3 §3.1 tel çerçevesi |
| Portföylerim | `/dash/portfolios` | `GET /api/portfolios` |
| Portföy başlat | `/dash/portfolios/new?strategy=m9/ogrenen` | katalog + sınırlar; B3 §3.2 |
| Portföy | `/dash/portfolios/<id>` | `GET /api/portfolios/{id}`; B3 §3.3 |
| Başla (standart) | `/dash/` | ikisi; B3 §3.4 |

- Rota tablosuna (`dashboard/routes.py`) parametreli yol desteği eklenir; yetki denetimi aynı yerden geçer.
- `/dash/simulation` standart kullanıcıya kapanır; adres araştırmacı için aynı kalır.
- Bütün çağrılar `Result` ile yapılır (C1). Ayrı durumlar:

| Durum | Sayfa ne der |
|---|---|
| Portföy yok | "Henüz portföyünüz yok" + Stratejiler'e düğme |
| Başlamadı | "İlk işlem günü en erken 22 Aralık Salı. Sonucu o akşam, genellikle 19.00–21.00 arasında görünür." + Vazgeç |
| 5 açık portföy var | "En çok 5 açık portföyünüz olabilir. Yeni bir tane için birini kapatın." |
| Güncelleme gecikti ya da durdu | değerler + güncellik çipi (sarı, kırmızı) |
| Veri alınamadı | neyin, neden alınamadığı |
| Kapanıyor | "19 Aralık kapanışıyla kapanıyor; son değer o günün verisi gelince kesinleşir." |
| Kapandı | son değer, kapanış günü, "satış yapılmış sayılmaz" |

## 7. Uygulama sırası ve kabul

**PR 1 (kayıt, hesap, API):** `marl/portfolio_book.py`, `app/services/virtual_portfolios.py`, `app/api/routes/portfolios.py`,
çalışma alanı türü, `tests/test_portfolios.py`. Arayüzde görünmez.

**PR 2 (sayfalar):** dört sayfa, Başla'nın standart görünümü, rota tablosu, iki M8 ucunun kapanması, Rehber metni,
`test_roles`, `test_transport` senaryoları, sözleşme testi.

Her PR ayrı dağıtılır; plan §2 eşlik kapısı (yerelde ve sunucuda önce / sonra) ikisinde de koşulur. Hedef ikisinin de
2027-01-04'ten önce canlı olmasıdır; yetişmezse M9 portföyleri sonraki bir gün başlar, hiçbir ön kayıt koşulu etkilenmez.

**Kabul ölçütleri:**
1. İlk günü neslin ileri başlangıcı, sermayesi 100.000 TL olan portföy, bugünkü ürün görünümünün tam lot dizisiyle
   (`forward_views.product`, `m9_product`) bit-eş: iki nesil, beşer strateji. M9 için yapay ileri seanslarla.
2. Başlangıç: hafta içi sabah ve akşam, gece 00.00–03.00 (sunucu saati farklı olsa da İstanbul günü), cuma, hafta sonu ve
   tatilde oluşturmalarda ilk seans her zaman oluşturma gününden sonra; M9 portföyünün ilk seansı ≥ 2027-01-04.
3. Kapatma: seans içinde, akşam, hafta sonu, günlük iş durmuşken ve marj kapsamı paneli kesmişken kapatılan portföyün son
   seansı, kapatma gününe eşit ya da ondan önceki son seanstır; eksik gün sonradan gelince işlenir ve o zamana kadar durum
   "kapanıyor" kalır. Kapat + yeniden başlat hiçbir seansı atlamaz. Kesinleşen portföy hiç değişmez; yeni seans eski günleri
   bit-eş bırakır. Hiç seans görmeden kapanan portföy hata vermez.
4. Başkasının portföyü ve `owner`'ı uymayan kayıt 404; katalog dışı strateji 422; gövdedeki `sid` yok sayılır; yanıtların
   hiçbirinde `sid`, tohum, kol ya da üye anahtarı yok; kullanıcı alanı yoksa 409.
5. Eşzamanlı oluşturma 5 sınırını aşmaz; yarıda kesilen yazma eski kaydı bozmaz; vazgeçme ilk gün geldikten sonra, kapatma
   ilk gün gelmeden 409 döner. 1.000 kapalı kayıtla liste en çok 25 portföy hesaplar; yeni seans kesinleşmişleri yeniden
   hesaplatmaz.
6. Standart rol: M8'in iki ucu 403, `/dash/simulation` "Yetkisiz".
7. Gerçek tarayıcıda iki rolle: Stratejiler → başlat → Portföylerim → portföy → kapat; HTTP ve konsol hatası yok.
8. İleri defter dosyaları ve altı çekirdek dosya değişmez.

## 8. Riskler

| Risk | Önlem |
|---|---|
| Aynı gün başlayan M8 ve M9 portföyleri, M9 ön kaydının K2 karşılaştırmasının yakın vekili olur | B3 §3.4'teki karar sürer: önlenmez, sınırlanır ve beyan edilir; nesle göre gruplama, fark göstergesi yok |
| Kullanıcı düşüşten sonra kapatıp yeniden başlar, yalnız iyi olanı anlatır | kapanış o günün kapanışıyla (§2.3), kötü gün atlanamaz; kapananlar listede kalır |
| Kısa dönem sonucu beceri sanılır | 1/N ve al-tut her zaman yanında; seans sayısı başlıkta; vitrinde M8 kat değerlendirmesi cümlesi |
| Çalışma alanı kaybolursa kayıtlar geri gelmez (değerler yeniden hesaplanır, ilk günler hesaplanamaz) | dosyalar kalıcı diskte; [docker.md](../deployment/docker.md) yedek komutu `workspaces/`'i içermiyor, PR 1'de eklenir. Düzenli yedek kullanıcının işi |
| Günlük iş durursa bütün portföyler aynı günde kalır | güncellik çipi; araştırmacı uyarıları bugünkü gibi |
| Bir nesil emekliye ayrılınca portföyleri ne olur | v1'de kural yok: arşiv ve panel sürdükçe portföy sürer. Bir sonraki neslin paketinde karara bağlanır |

## 9. Kullanıcı kararları

| # | Soru | Öneri | Neden |
|---|---|---|---|
| K-D1-1 | Sihirbazda başlangıç günü alanı olsun mu? (B3 §3.2 üç alan yazıyordu) | **Hayır.** İki alan kalır; ilk gün bilgi olarak gösterilir | Geçmiş gün zaten yok. İleri bir gün seçmenin kullanıcıya faydası yok, yeni hata durumu getirir |
| K-D1-2 | Sermaye sınırları | **25.000 – 10.000.000 TL**, varsayılan 100.000 | 10.000 TL'de paranın %11–19'u nakitte kalıyor; kullanıcı stratejiyi değil lot yuvarlamasını izler |
| K-D1-3 | Portföy adedi ve silme | **5 açık; kapananlara sınır yok; silme yok.** Yalnız henüz başlamamış portföyden vazgeçilebilir | Silme, kötü giden portföyü gizlemeye yarar (B1 kaçınılacak kalıp); açık adedi sunucu süresini sınırlar |
| K-D1-4 | Eski çalışma alanlarını taşıyan göç betiği (B3 §6.4) D1'de yazılsın mı? | **Hayır; standart hesaplar için gerek kalmadı.** Araştırmacının eski dosyaları E'de, sayfalar arşivlenirken ele alınır | Sunucuda ve ev makinesinde standart hesap yok (2026-12-19'da bakıldı); taşınacak bir şey yok. Araştırmacının Modeller ve Günlük karar sayfaları E'ye kadar o dosyaları okuyor |

## 10. Fable okuması

**v0.1 (2026-12-19): KOŞULLU GEÇTİ.** Ön kayıt ya da K-F12-10 ihlali görmedi: portföy uçlarından tek eğitim serisi ya da M9'un
birincil test istatistiği türetilemiyor. Tablolardaki sayıları ölçüm dosyalarıyla karşılaştırdı, uyuştu.

| # | Ağırlık | Bulgu | v0.2'de |
|---|---|---|---|
| B1 | BÜYÜK | Kapatma panelin son gününde donuyordu: gün içindeki düşüş görülüp dünkü değerle çıkılabiliyordu | §2.3: kapatma gününün kapanışıyla; kabul 3 |
| B2 | BÜYÜK | M9'un 2027-01-04 alt sınırı kayda ve kabul ölçütüne bağlı değildi | §2.2: kayıttaki `start_date`'in içinde; kabul 2 |
| B3 | BÜYÜK | Süre hesabı kapanan portföyleri saymıyordu; önbellek sığası yazılmamıştı | §3.3: toplam işin üst sınırı, sığa ve tek hesap; toplam 50 sınırı kalktı |
| K1 | KÜÇÜK | Sahiplik yalnız dizine dayanıyordu | §4: `owner`; kullanıcı alanı yoksa 409 |
| K2 | KÜÇÜK | Sabit lot testi CI'da sessizce atlanabilirdi | §3.2: ev makinesinde, veri yoksa hata |
| K3 | KÜÇÜK | Süre tahmininin takvimi yanlıştı, gün dökümü ölçülmemişti | §3.3: yeniden ölçüldü, seansla yazıldı |
| K4 | KÜÇÜK | Kullanıcı metninde faiz, taban, dolum, saat aralığı ve sınır mesajı eksikti | §2.5, §6 |
| K5 | KÜÇÜK | Yol ölçümü yalnız kesirli defterde ve üç başlangıçla yapılmıştı | §2.1: 14 başlangıç, tam lot da |

**v0.2, yalnız değişen yerler (2026-12-19): KOŞULLU GEÇTİ.** B1 ve B2 kapandı; başlamadan vazgeçme geriye bakışa kapalı; §2.1
tablosunun bütün hücreleri ölçümle uyuştu.

| # | Ağırlık | Bulgu | v0.3'te |
|---|---|---|---|
| B3' | BÜYÜK | Toplam seans sınırlı ama kapanan portföy sayısı değil; önbelleği taşırıp her istekte yeniden hesaplatabilir | §3.3: 20'şerlik sayfa, kesinleşmişin anahtarında imza yok; tek seanslık maliyet ölçüldü |
| K6 | KÜÇÜK | Süre tahmini kendi ölçümüyle tutmuyordu, iki koşudan birinin dosyası yoktu | §3.3: üç koşu dosyada. Yeni koşular M9 süresinin oynak olduğunu gösterdi; tahmin aralıkla yazıldı |
| K7 | KÜÇÜK | "Kesinleşme" ölçütü yazılmamıştı | §2.3; kabul 3 |
| K8 | KÜÇÜK | Tek uç hem kapatıyor hem vazgeçiyordu | §5: ayrı uç; kabul 5 |

v0.3 üçüncü kez okutulmadı; değişiklikler bulguların düzeltmesidir.

## Versiyon geçmişi

- v0.3 (2026-12-19): ikinci okumanın bulguları (§10); tek seanslık maliyet ve sunucuda iki koşu daha.
- v0.2 (2026-12-19): Fable bulguları (§10); ölçüm genişletildi.
- v0.1 (2026-12-19): ilk taslak.
