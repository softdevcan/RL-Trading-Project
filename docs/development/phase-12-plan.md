# Faz 12 — Uçtan uca kullanılabilir sistem ve yeni MARL nesli: plan

**Durum:** v1.0 · **Faz 12 kapandı (2026-12-22; §9.2.36)** · plan metni v0.2 (2026-12-16; kullanıcı kararları §1, Fable plan kapısı §8), uygulama kaydı §9
**Üst belgeler:** [phase-11-integration-plan.md](phase-11-integration-plan.md) (M8 ileri testi, sürüyor) ·
[phase-10-m8-design.md](phase-10-m8-design.md) (M8 ön kaydı, DEĞİŞTİRİLMEZ) · [system-map.md](system-map.md)

## 0. Özet

Sistem iki ayrı dünyadan oluşuyor ve yeni bir kullanıcı ikisini birleştiren bir yol bulamıyor:
- **Eski tek ajanlı hat** (Veri → Tahmin → Eğitim/HPO → Modeller → Günlük karar): kullanıcıya özel, "eski" notlu ve
  bilinen ürün hataları taşıyor (yerel denetim belgesi E1–E3, C1–C3, P1–P9, T1, D4–D6).
- **MARL M8 hattı** (Simülasyon): dondurulmuş araştırma politikaları ve tek yazarlı ileri defter. Herkes için ortak,
  yeniden eğitilemez.

Faz 12'nin dört hedefi var:
1. Arayüzü, backend'i ve aralarındaki iletişimi **canlı** denetlemek: sayfalar, sayfa geçişleri, performans, raporlama,
   veri çekme ve simülasyon ekranları. Önceki tur (2026-12-12) kodu satır satır okudu ama uygulamayı çalıştırarak gezmedi.
2. Sistemi **iki rol** için uçtan uca anlaşılır hâle getirmek: standart kullanıcı ve araştırmacı. Kullanılmayan ya da
   yanıltan ayrıntılar kaldırılacak.
3. **Çoklu simülasyon:** M8 simülasyonu olduğu gibi sürerken kullanıcılar kendi sanal portföylerini başlatabilmeli
   (D1). Yeni nesil yayımlanınca onun ileri testi de ikinci bir simülasyon olarak başlamalı (D2).
4. **Yeni MARL nesli (M9):** M8 mimarisi daha iyi bir eğitim süreciyle yeniden eğitilir. Önce teşhis yapılır, sonra
   ön kayıtlı deney merdiveni kurulur, en son hafta sonu uzun eğitim koşulur. **M9'u doğrulayan tek kanıt, dondurulduktan
   sonraki kendi ileri penceresidir** (§4 F).

## 1. Kullanıcı kararları (2026-12-16)

| # | Karar |
|---|---|
| K-F12-1 | Geliştirilecek model **MARL** (M8'in gelişmiş hâli), daha iyi bir eğitim süreciyle yeniden eğitilir. M8'in dondurulmuş hâli ve ileri simülasyonu **aynen sürer**. İkinci bir simülasyon başlatılabilmeli; eski hiçbir şey kaybolmaz. |
| K-F12-2 | **İki rol** olacak. **Standart kullanıcı** hazır stratejileri izler ve sanal parayla simülasyon yürütür. **Araştırmacı** (kullanıcının kendisi) daha kapsamlı ve ayrıntılı roldür: veri, eğitim, HPO, araştırma ekranları ve modeli yayımlama. Bugünkü rollerle eşleme §4 B2'de önerilir ve onaya sunulur. |
| K-F12-3 | İş bilgisayarında (GPU yok) **yalnız arayüz akışını sınamak için** küçük CPU eğitimleri koşulabilir (birkaç bin adım). Bunlar bilimsel sonuç sayılmaz, deneme kaydına (DSR sayımı) girmez, ayrı bir çalışma alanında koşulur. Gerçek eğitim ev makinesinde (GPU) yapılır. |
| K-F12-4 | Araştırma ekranları (Akademik, HPO, Rehber'in araştırma kısımları, MARL kol ve tohum ayrıntıları) menüde ayrı bir **"Araştırma"** bölümüne taşınır. Bölüm varsayılan olarak kapalıdır ve yalnız araştırmacıya açıktır. |
| K-F12-5 (2026-12-17, §7.1) | **B0: eski tek ajanlı SB3 hattı arşive alınır.** Eğitim, HPO, Modeller ve Günlük karar sayfaları ile uçları menüden ve API'den kalkar; kod ve modeller diskte kalır. Bu alanlardaki hatalar (E1–E3, U14, U15, U19 ve SB3'e özgü D4–D6) düzeltilmez, alanla birlikte kalkar (§4 C). Veri ve tahmin sayfalarının yeri B3'te belirlenir. |
| K-F12-6 (2026-12-17, §7.2) | **B2 rol eşlemesi kabul:** `admin` → araştırmacı, `user` → standart kullanıcı, `viewer` → `user`. |
| K-F12-7 (2026-12-17, §7.3) | Mevcut `user` çalışma alanlarındaki eski modeller ve kâğıt portföyler **arşive alınır** (silinmez, arayüzde görünmez); D1 sanal portföyü temiz başlar. |
| K-F12-8 (2026-12-17, F2 §2) | **K-F12-1 kapsam notu:** M9 bir **yürütme katmanı** da içerebilir (eğitilmiş politikanın kararlarının uygulanış biçimi: kontrol noktası ortalaması, tohum topluluğu, kısmi uyarlama). İleri sınamada M8 politikaları aynı katmanla da raporlanır; kazancın eğitimden mi katmandan mı geldiği böyle ayrılır. |
| K-F12-9 (2026-12-17, F2 §6.5) | F3 ilk turundan sonra **ikinci tur açılmaz; doğrudan F4.** M9 önerisi AD4 (4 tohumluk topluluk); M9'un eğitim süreci M8 ile aynıdır. K-F12-1'in "daha iyi bir eğitim süreci" hedefi bu turda karşılanmadı; M9, K-F12-8 kapsam notuyla (yürütme katmanı) tanımlanır ve bu, F4 ön kaydında beyan edilir. |
| K-F12-10 (2026-12-17, §9.2.13 K3) | İkinci simülasyon tablosunda **tek eğitim satırlarının (`policy/*`, `smooth/*`) Sharpe'ı M8'in ileri okumasına kadar gösterilmez**; API de vermez. Toplam getiri ve diğer sütunlar ile topluluk, sabit portföy ve kural Sharpe'ları görünür. Neden: topluluk ile üyelerinin Sharpe ortalaması yan yana M9'un birincil testinin (K1) istatistiğini verir; ön kayıt §4 ara bakışın M8 okumasından önce üretilmemesini istiyor (Fable D2 uygunluk okuması, seçenek a). M8 okuma dosyası gelince kendiliğinden açılır. |
| K-F12-11 (2026-12-18, §9.2.16; B3 karar 5) | **Geçmiş başlangıç günü v1'de yok.** Standart kullanıcının sanal portföyü en erken bir sonraki işlem günü başlar. Geçmişe dönük başlangıç, başlangıç gününü sonuçlara bakarak seçmeye açık kapı bırakır (B1 kaçınılacak kalıp). §4 D1'in "geriye dönük diye etiketlenir" satırını günceller; satır silinmez. |
| K-F12-12 (2026-12-18, §9.2.16; B3 karar 1a) | **K-F12-5'in kısmi geri açılışı:** Veri sayfası Araştırma bölümünde kalır; U14, U15 ve U19 (= D4) C'de düzeltilir. Neden: MARL eğitim paneli aynı dosyadan kurulur (`prepare_panel_m2.py:61`). D5 ve D6 iş bilgisayarındaki eşlemeden sonra; yalnız MARL veri yolunu etkileyenler C'ye girer (karar 1b). |
| K-F12-13 (2026-12-18, §9.2.16; B3 karar 4) | **M8 vitrin stratejisi:** `M-none` kolu, tohum 201 (kolun ilk tohumu); yanında işlem görmeyen "12 eğitimin ortalaması" çizgisi. Kol ileri testten önce (2026-11-22) belirlendi; tohum kuralı ileri test başladıktan sonra yazıldı (kodda 2026-11-25, 41ee9b9). §4 D1'in "kural önceden yazılır" koşulundan bu sapma sayfada ve okumada beyan edilir. |
| K-F12-14 (2026-12-19, §9.2.19) | **C2 öne alındı:** C0 → (C2 + P8) → B2 → C1 → D1. Neden: C2'nin `data/` değişiklikleri 2027-01-04'ten önce birleşmeli (B3 belgesi §5.2) ve P8 ile aynı işlevlere dokunuyor; iki ayrı değişiklik yerine tek pakette yapılır. |
| K-F12-15 (2026-12-19, §9.2.26) | **GY2 öne alındı:** C1 → GY2 → D1 tasarımı → E → güvenlik paketi (G1–G4, GY1) → G. Neden: C1'den sonra oturum sessizce yenilenirken ilk tıklama hata mesajı gösteriyordu; standart kullanıcı bunu erişim süresi her dolduğunda görebilirdi. |
| K-F12-16 (2026-12-19, §9.2.29) | **Yeni RL nesli için ön koşul:** eğitimden önce 5 ve 20 günlük ufukta denetimli sinyal kapısı (F7). Geçmezse bu veriyle yeni nesil eğitilmez. Öneri Fable'ın RL incelemesinden; kullanıcı onayladı. |
| K-D1-1…4 (2026-12-19, [D1 tasarımı](phase-12-d1-design.md) §9) | Dördü de önerildiği gibi: başlangıç günü sorulmaz; sermaye 25.000–10.000.000 TL; 5 açık portföy ve silme yok; taşıma betiği şimdi yazılmaz. |

## 2. Değişmezler

- **M8 dokunulmaz:** dondurulmuş politikalar (`data/marl/frozen/`), ileri defter (`data/marl/forward/m8/`), ön kayıt
  (`m8-prereg-v1`), ileri veri eki, M8'in okuma metni ve etiketleri. Faz 12'de hiçbiri değişmez.
- **M8 eşlik kapısı somut:** CI ileri iş testlerini koşmuyor ve `test_marl_sim_ledger`, M8 sonuçları yoksa politika
  karşılaştırmasını atlıyor (denetim Q6). Bu yüzden ortak ileri koda dokunan her PR'ın kapısı:
  (1) yerel aynada `scripts/marl/handover_parity.py` (ileri depo ve dondurulmuş arşiv bu makinede var);
  (2) aynı betiğin dağıtımdan önce ve sonra VDS'te kullanıcı tarafından koşulması;
  2.44.2'den sonra (2) `scripts/marl/ledger_gate.py` ile yapılır: M8 ve M9 birlikte (§9.2.37).
  (3) eşlik testlerindeki "veri yok, atla" dalının bu PR'larda yüksek sesli hataya çevrilmesi.
  Yerel ile VDS defteri arasında zaten bilinen fark var (Faz 11 §3.12). "Bit-eş" makine başına tanımlanır.
  Ortak ileri koda dokunan hiçbir değişiklik 2026-12-21 dağıtımına (v2.31.3) eklenmez.
- **VDS salt okunur** (kullanıcı kuralı). Dağıtımı kullanıcı yapar.
- **Depo herkese açık:** düzeltilmemiş güvenlik bulgularının ayrıntısı gönderilen hiçbir dosyaya yazılmaz. Bu planda
  yalnız kimlikleriyle anılır. Denetim dalı (`audit/system-check-2026-12`) gönderilmez. Oradan bir şey gerekiyorsa
  yalnız o dosya, güvenlik metni olmadan, temiz bir PR'a alınır.
- **İki makine:** iş bilgisayarında kod, arayüz ve CPU işleri; ev makinesinde GPU eğitimi. Ev makinesi kodu yalnız
  birleşmiş PR'dan alır. Orada koşulacak her iş tek komutla başlar, kaldığı yerden sürer ve önce bir duman testinden geçer.
- **Sınırlılık beyanı:** F0'ın katlar boyunca sonucu, işareti ne olursa olsun, sınırlılıklar beyanına girer.
- **Kanıt ve kapsam:** her bulgu bir ölçüm, ekran görüntüsü ya da kod satırıyla gösterilir. Kapsam defteri tutulur:
  neyin gezildiği ve neyin gezilmediği yazılır (kullanıcı geri bildirimi 2026-12-12). Ajan bulguları ana oturumda
  doğrulanır. İş bilgisayarındaki performans sayıları VDS'e genellenmez.
- Paketler planlanan sırayla yapılır. Planda olmayan bir düzeltmeye girişilmez; önce plana eklenir.

## 3. Yöntem ve danışma kapıları

- **Fable** (`model: fable`) bu fazda danışman ve kapı hakemidir. Kapılar: plan (G-P, yapıldı), denetim raporu (G-A),
  hedef yolculuk ve bilgi mimarisi (G-B), M9 teşhis ve deney tasarımı ile ön kaydı (G-F), kapanış (G-K). Aradaki
  tasarım soruları da ona danışılır.
- M9 protokolünde [review-panel.md](review-panel.md) akışı uygulanır: önce `hakem-rl` ve `hakem-finans` paralel
  çalışır, son kapı Fable olur. Uzun ölçümleri ana oturum yapar ve `measurements/phase12-*/` altında arşivler.
- Canlı denetim yerelde, ayrı bir kimlik veritabanı ve çalışma alanıyla yapılır (gerçek hesaplara ve ileri deftere
  dokunmaz; ileri iş kapalı).

## 4. İş paketleri

### A. Canlı denetim (iş bilgisayarı)

Pano, API'yi tarayıcıdan değil süreç içinden çağırıyor (`dashboard/api_client.py`, ASGI aktarımı). Bu yüzden tarayıcı
yalnız `_dash-update-component` isteklerini görür. Ayrıca yardımcı işlevler her hatada `None` döndürüyor. Önceki turun
P4–P7 hataları bu katmanda saklanıyordu. A paketi bu katmanı doğrudan izler.

| Paket | İçerik | Çıktı |
|---|---|---|
| A0 Envanter | Sayfa × geri çağırma × `api_client` işlevi × API ucu matrisi, betikle (**yapıldı:** 88 uç, panonun kullandığı 65; 70 istemci işlevinin 12'si hiçbir sayfadan çağrılmıyor; 9 `dcc.Interval`). | `scripts/audit/inventory_ui_api.py`, `measurements/phase12-a/inventory.json` |
| A0b İzleme | Geçici, yalnız denetim sunucusunda açılan izleme: `api_client` çağrılarının kaydı (yol, süre, durum, yanıt boyutu, hangi geri çağırmadan geldiği) ve sunucu tarafında uç süresi ölçen bir ara katman. Ortam değişkeniyle açılır, varsayılan kapalı. | kod + ölçüm JSON'u |
| A1 Sözleşme | (1) Her çağrı noktasında `None` ve hata dönüşünün nasıl işlendiği statik olarak sayılır. (2) Gerçek, tohumlanmış yanıtlar kaydedilir; sayfanın okuduğu anahtarlar AST ile çıkarılır ve karşılaştırılır. Elle yazılmış beklentiye dayanılmaz. Sonuç kalıcı bir sözleşme testine dönüştürülür. | `tests/test_api_contract.py` (yeni) + bulgular |
| A2 Canlı gezinti | Sıfırdan açılmış hesaplarla, iki rolde (bugünkü karşılıkları `user` ve `admin`; ayrıca `viewer`) her sayfa ve her düğme gezilir. Her sayfada dört durum tohumlanmış verilerle denenir: boş, dolu, iş çalışıyor, hata. Ek akışlar: ilk girişte zorunlu parola değişimi, sayfa açıkken oturum süresinin dolması (30 dk erişim belirteci), yanlış rolle doğrudan URL, iki sekme, geri/ileri ve yenileme. Tema ve dar ekran yalnız örneklem olarak gezilir. Her adımda ekran görüntüsü, konsol hataları ve A0b kaydı tutulur. | sayfa sayfa bulgu tablosu + görüntüler |
| A2b Hata enjeksiyonu | Her `api_client` işlevi için 500, zaman aşımı, `None` ve yanlış biçim zorlanır, sayfanın ne gösterdiği kaydedilir (P6 sınıfı: hata geçerli durum gibi görünüyor mu?). | matris + görüntüler |
| A3 Performans | Sayfa başına: ilk açılışta tetiklenen geri çağırma sayısı, geri çağırma süresi p50/p95, yük boyutu, API çağrı sayısı. Boşta 5 dakika yoklama yükü: her `Interval` dakikada kaç geri çağırma üretiyor, iş bitince duruyor mu? Tek işçili sunucuda eşzamanlılık: bir iş ya da giriş sürerken ikinci kullanıcının gecikmesi. Ölçüm soğuk ve sıcak önbellekle tekrarlanır. | `measurements/phase12-a/perf.json` |
| A4 Uzun işler ve bayat kartlar | Veri çekme, tahmin eğitimi, küçük CPU RL eğitimi (K-F12-3), HPO, ileri iş durumu. Her biri için başlat → ilerleme → iptal → hata → sayfadan çıkıp dönme akışları denenir. Her değiştirici eylemden sonra ilgili kartların tazelenip tazelenmediğine bakılır. Ortak `data/bist` önce yedeklenir (veri güncelleme onu yeniden yazar). | bulgular |
| A5 Raporlama | Simülasyon, tahmin ve portföy ekranlarındaki sayılar örneklem üzerinden API'nin ham değeriyle karşılaştırılır. Zaten bozuk olduğu bilinen eski rapor üretimi (G5) yeniden denetlenmez. | bulgular |
| A6 Rapor | Bulgular U-kimlikleriyle tek belgede toplanır, önceki turun açık bulgularıyla birleştirilir, şiddete göre sıralanır. Fable kapısı **G-A**. Güvenlik ayrıntısı içeren kısım yerel kalır. | `phase-12-ux-audit.md` |

### B. Hedef yolculuk ve bilgi mimarisi

| Paket | İçerik |
|---|---|
| B0 Erken karar | **Eski tek ajanlı hattın (SB3) geleceği:** Araştırma bölümüne mi taşınır, arşive mi alınır? A2'deki gözlemlerle birlikte ilk karar olarak kullanıcıya sunulur. C'deki veri, tahmin ve eğitim düzeltmeleri bu karara bağlıdır. |
| B1 Benzer ürünler | Freqtrade + FreqUI (geriye dönük test → kuru koşu → canlı) ve QuantConnect (araştırma → geriye dönük test → kâğıt işlem). Çıkarılacak kalıplar: ilk kurulum yönlendirmesi, "sıradaki adım", iş merkezi, hazır ayarlar, strateji kartı, kıyas çizgisi, yayımlama akışı. |
| B2 Roller | Saklanan rol değerleri aynı kalır (`admin` = araştırmacı, `user` = standart kullanıcı). Yalnız `viewer` → `user` taşınır ve etiketler değişir. Şema değişmez. Yetki anlamı değişir: bugün `RequireWriter` user ve admin demek (`app/auth/deps.py`). Eğitim, HPO ve ortak veri yazan bütün çağrı noktaları araştırmacıya özel olur. Standart kullanıcının kendi portföyü için dar, yeni bir bağımlılık eklenir. Araştırma sayfalarının her birinde sayfa düzeyinde koruma ve API bağımlılığı olur: menüden gizlemek erişim denetimi değildir (bugün yalnız `/users` korunuyor). Rol erişim belirtecinde taşındığı için rol değişiminde oturumlar kapatılır. S1 ve P8 B2'den önce ya da onunla birlikte düzeltilir. Mevcut `user` çalışma alanlarına (eski modeller, kâğıt portföyler) ne olacağı kararlaştırılır. Kendi kendine kayıt eklenmez: hesabı araştırmacı açar. |
| B3 Yolculuk | **Standart kullanıcı:** hesap (araştırmacı açar, ilk girişte parola değişir) → strateji vitrini (M8 stratejileri ve yanlarında her zaman kural portföyleri) → kendi sanal portföyünü başlat (strateji + sermaye + başlangıç günü) → günlük izleme. **Araştırmacı:** veri durumu ve çekme → tahmin hattı → MARL eğitimi (ev makinesinde betikle; pano sonuçları gösterir) → değerlendirme (kıyaslar, DSR/PBO) → yayımla → yayımlanan model vitrine ve ileri teste girer. Bilgi mimarisi (menü), kaldırılacaklar listesi ve tel çerçeve taslakları hazırlanır. |
| B4 Onay | Fable kapısı **G-B**, ardından kullanıcı onayı. **Kaldırma listesi onaysız uygulanmaz.** |

### C. Ürün hataları (yolculuk sırasıyla; yalnız kalan alanlarda)

Önce **S1 ve P8** (B2'nin ön koşulu). Sonra B0 kararına göre: veri (D4–D6) → tahmin (T1) → eğitim (E1–E3; eski hat
kalıyorsa) → değerlendirme ve kâğıt portföy (C1–C3, C7, P1, P2) → arayüz-API (P4–P7, A1/A2b bulguları) → kalan
güvenlik paketi (G1–G4, GY1, GY2; yerel belgede, ayrıntı düzeltmeyle birlikte yayımlanır). Her düzeltme kendi küçük PR'ıdır ve
hatayı yakalayan bir test içerir. Bugünkü testlerin bu hatalardan neden kaçtığı önceki turda gösterildi: büyük harf
gönderen rota testi, her zaman yön başı olan model, bütün hisselerin aynı gün bitmesi. Kaldırılacak bir alandaki
hata düzeltilmez, alanla birlikte kaldırılır.

### D. Çoklu simülasyon

**D1 Kullanıcı sanal portföyü (M8 üzerinde, M9'dan bağımsız; E'den önce).**
- Standart kullanıcının asıl değeri bu. Kullanıcıya özel; çalışma alanında yalnız `(strateji, sermaye, başlangıç günü)`
  saklanır. Ortak ileri defterin üzerine tam sayı lotla kurulan türetilmiş bir görünümdür (bugünkü
  `/api/marl/forward/product` görünümünün kalıcı ve çoklu hâli). Araştırma deposuna asla yazmaz.
- **"Strateji" tanımı:** bir kol 12 tohumdur ve ortalaması işlem görebilen bir portföy değildir. Sunulacak tohum ya da
  topluluk, ileri penceredeki başarıma bakılarak seçilmez. Kural önceden yazılır. (M8 için beyanlı sapma: K-F12-13.)
- Her öğrenen stratejinin yanında kural portföyleri durur. Vitrinde, 20 bps'de 6 kat ortalamasında hiçbir öğrenen
  kolun kuralları geçmediği yazar (Faz 11 §0.3).
- Bugünden önceki bir başlangıç günü "geriye dönük" diye etiketlenir. **Güncellendi (K-F12-11, 2026-12-18):** v1'de
  geçmiş başlangıç yok; portföy en erken bir sonraki işlem günü başlar.

**D2 Nesil genellemesi (M9 dondurulmaya yaklaşınca).**
- Nesil bugün her yerde modül sabiti: `forward_job.py` (`FORWARD_START`, `ARCHIVE`, `READING`, `LEDGER_DIR`),
  `forward_panel.py`, `forward_views.py` (`ARMS`, `CACHE_DIR`, `PANEL_M8`), `app/api/routes/marl.py`, ayrıca kilit,
  `WRITER` dosyası ve günlük. Açık bir nesil yapılandırma nesnesi geçirilir. M8 örneği bugünkü sabitleri ve yolları
  bayt bayt üretir. Bunu dondurulmuş değerlerle karşılaştıran bir test eklenir.
- **Hata yalıtımı:** önce M8 koşar, her nesil kendi `try` bloğunda koşar, durum ve uyarılar nesil başına raporlanır.
  2. neslin çökmesi M8'in günlük ilerlemesini asla durdurmaz.
- **Ortak panel:** sonraki nesiller M8'in kesinleşmiş ileri panelini salt okur. İkinci bir çekim farklı 19:00 geçici
  değerleri verir (denetim D8) ve kaynağın yükünü ikiye katlar.
- Yeni nesil yalnız dondurma commit'i ve **gönderilmiş** etiketinden sonraki ilk seanstan itibaren simüle edilir
  (R3 dersi).
- Arayüzde nesil karşılaştırması M9 var olana kadar yapılmaz.

### E. Yeni yolculuğun uygulanması ve sadeleştirme

B4'te onaylanan bilgi mimarisi uygulanır: rol bazlı menü ve sayfa korumaları, Araştırma bölümü (K-F12-4), ilk giriş
yönlendirmesi ("sıradaki adım"), tek iş merkezi (bütün uzun işler tek yerde), tutarlı boş ve hata durumları, A3'ün
performans düzeltmeleri ve kaldırma listesi. İki rolün yolculuğu uçtan uca bir Playwright testine bağlanır; ileride
kırılırsa yakalanır. `system-map.md`, Rehber (`build_guide.py`) ve sözlük güncellenir.

### F. Yeni MARL nesli (M9)

Önceki turun R1 bulgusu bu paketi biçimlendiriyor: 2026 katının doğrulama yılında eğitim, eğitimsiz politikaya göre
maliyet sonrası Sharpe'ı iyileştirmedi ve bütçeyi artırmanın yardım ettiğine dair işaret yok. Bu yüzden **uzun eğitim
ilk adım değil.** Önce politikanın öğrenip öğrenmediği ve neyin işe yaradığı ölçülür.

**Pencere kuralları (bu paketin en önemli kuralı).** wf-v1'de her katın doğrulama yılı, bir önceki katın test yılıdır
(`phase-10-m8-design.md` §1). M9'un tasarımını 2021–2025 doğrulama yıllarına bakarak seçmek, altı test yılının
beşine bakarak seçmek demektir. M8 de altı yılın hepsini zaten okudu; R1 ve §9 da M9 tasarımını etkiliyor. Bu yüzden:
- M9'un wf-v1 sayıları **doğrulayıcı değildir** (keşif olarak raporlanır).
- Tasarım seçimi (F1–F3) yalnız **2021 katının eğitim penceresi (2013-06..2019) ve doğrulama yılı (2020)** üzerinden,
  ya da eğitim verisinin iç bölmesiyle yapılır. Bu, M8 boyut ölçümünün kuralıyla aynıdır.
- **M9'u doğrulayan tek kanıt dondurulduktan sonraki kendi ileri penceresidir.** M9 ile M8 yalnız M9'un dondurulmasından
  sonraki seanslarda karşılaştırılır. M9, M8'in ileri penceresindeki verilerle eğitilebilir; o seanslar M9 için
  örneklem içidir.
- Hiçbir F betiği test dosyası, ileri defter ya da kol sıralaması okumaz. Betikler test penceresini reddeden bir bekçi
  taşır.

| Paket | İçerik | Nerede |
|---|---|---|
| F0 Teşhis | `scripts/marl/audit_init_policy.py` denetim dalından **tek başına** temiz bir PR'la alınır. Tek komutluk, kaldığı yerden süren bir sarmalayıcı, duman testi ve test penceresi bekçisi eklenir. Okunan pencereler yalnız **doğrulama yılı ve eğitim penceresi** (M8 §6.8; denetim §9 da yalnız doğrulamayı okudu). Çıktı (kat, kol, tohum) başına, eğitimsiz ve seçilmiş politika için, eğitim ve doğrulama pencerelerinde: maliyetsiz ve 20 bps Sharpe, devir, etkin hisse sayısı, 1/N'e uzaklık. Ayrıca her katta eğitimsiz H1/H2/H3 farkları. | ev, CPU |
| F1 Eğitim dinamiği | Kapsam: 2021 katı (doğrulama 2020), 3–4 tohum, yalnız M-none ve S-esm; kontrol olarak S-agr (2 tohum, yalnız optimizasyon bayrakları; 2026-12-17 danışması, [F1 tasarımı](phase-12-f1-design.md) v0.2). Kayıt: epoch başına açıklanan varyans, yaklaşık KL ve kırpma oranı; politika std'si; `5 + ln N` sınırına göre logit doygunluğu; gradyan normu; ödül ayrışımı (fazla getiri, α terimi, maliyet); yoğun eğitim penceresi ve doğrulama eğrisi (~40 nokta). **Önceden yazılan karar tablosu:** eğitim Sharpe'ı artıyor, doğrulama düz kalıyorsa aşırı uyum ya da durağan olmama; ikisi de kıpırdamıyorsa optimizasyon ya da sinyal sorunu. | ev, GPU |
| F1b Ek teşhisler | (1) **Seçim gürültüsü:** tek yıllık Sharpe'la (SE ~0,1–0,2) 10 kontrol noktasından seçim çoğunlukla gürültü (ilk nokta 72'de 20 kez seçildi). Yarıya bölünmüş doğrulama ya da bootstrap ile seçim güvenilirliği ölçülür. (2) **Optimizasyon:** 6000 karelik bölünmemiş toplu üzerinde 10 epoch, lr 5e-4 (M8 §1: "varsayılan, kanıt değil"); KL ve kırpma oranı. (3) **Gözlem sinyali:** gözlemden ertesi günün fazla getirisini tahmin eden denetimli bir sonda. Hiçbir şey bulmazsa hiçbir eğitim süreci yardım etmez; bu da bir bulgudur. (4) **Öğrenilen tek davranış devir mi?** (S-esm devri 0,23 → 0,75). | ev + iş |
| F2 Aday havuzu | **1. kademe (eğitim süreci; çıkarım yoluna dokunmaz):** mini toplu, lr ve entropi takvimi, KL ile erken durdurma, çok yıllı ya da blok bootstrap seçim ölçütü, kontrol noktası ortalaması, tohum topluluğu. **2. kademe (ortam; yalnız F0/F1 oraya işaret ederse):** eylem biçimi, ödül ölçeği, gözlem normalizasyonu. Bunlar `marl/` çekirdeğine, `frozen_policy.py`'ye ve `sim_ledger`'a dokunur; M8 için bit-eş kalmaları gerekir. Bu yüzden nesil sürümlü kod ve yeni S2/S3 eşliği ister. | iş + Fable + hakem-rl |
| F3 Tarama | Seçilen adaylarla kısa, az tohumlu tarama, yalnız §F pencere kurallarıyla. Keşif olarak beyan edilir. Atılanlar dahil **her yapılandırma M9'un DSR'ı için deneme sayılır**; kayıt K-F12-3 duman koşularından ayrı tutulur. | ev, GPU |
| F4 Ön kayıt | M9 v1.0: kollar, bütçe, tohumlar, seçim kuralı, hipotezler. Ön kayıtlı kollar arasında **eğitimsiz referans** ve **M8'in birebir yapılandırmasının yeniden koşusu** (kontrol) bulunur. Aynı panel düzeltmesi, maliyet, kol başına tohum ve boş kol. Güç beyanı: 126 seansta en küçük saptanabilir etki ~0,25 Sharpe. İleri başlangıç: dondurma commit'i ve gönderilmiş etiket `m9-prereg-v1`'den sonraki ilk seans. Kapılar: hakem-rl + hakem-finans → Fable **G-F**. *(2026-12-17 notu, Fable G-F K6 ve B2: güç beyanı gerçek testle ölçüldü ve ön kayıt §6'dadır (kalibre eşik p ≤ 0,001; etki gözlenen kadar sürerse 126 seansta güç 0,54–0,65). İleri başlangıcın tek tanımı ön kayıt §4'tedir: etiketten önce yazılan ilk yürütme günü ve dört koşul.)* | iş |
| F5 Uzun eğitim | Ön kayda göre nihai koşular: kaldığı yerden süren koşucu, kontrol noktaları, sağlık kaydı. Bütçe ölçüsü: M8 432 koşuyu ~16,5 saatte bitirdi (kat başına 162–166 dk, 3 eş zamanlı koşu). Bir hafta sonu bunun ~2–2,5 katı GPU süresi verir. | ev, GPU |
| F6 Yayımlama | Önce dondurulmuş politikanın VDS'in CPU torch'unda eşliği (S2), sonra yayımlama. Model dondurulur, kendi ileri testi D2 ile yayımlandığı günden başlar. Geçmeyen model de raporlanır. *(2026-12-17 notu, Fable G-F B2: M9'un ileri testi yayımlama gününden değil, ön kayıt §4'teki ilk yürütme gününden başlar. Yayımlama sonra olursa defter geriye doldurma kuralıyla tamamlanır.)* | iş + ev |

### G. Kapanış

`system-map.md`, Rehber, sözlük, `tests/CLAUDE.md` ve sürüm güncellenir; Fable kapanış kapısı **G-K** yapılır; kalan
açıklar ve sınırlılıklar beyan edilir.

## 5. Takvim (öneri)

| Ne zaman | Nerede | Ne |
|---|---|---|
| Çar 16.12 | iş | Plan v0.1 → G-P → v0.2. A0 (yapıldı), A0b izleme, A1 başlar. |
| Per 17.12 | iş | **B0 kararı (eski SB3 hattı) kullanıcıya sunulur.** **F0/F1 betikleri PR'ı** (denetim dalından temiz alım, sarmalayıcı, bekçi, duman testi). A2/A2b gezinti. |
| Cum 18.12 | iş | A3–A5 ölçüm. F betikleri birleşir; ev makinesi için tek sayfalık koşu talimatı yazılır. |
| Cmt–Paz 19–20.12 | ev | **F3 elemesi** (kullanıcı kararı 2026-12-17; F0 ve F1 17.12'de bitti). Nihai uzun eğitim değil; nihai koşu ön kayıttan sonra gelir. |
| ≤ Pzt 21.12 | VDS | v2.31.3 dağıtımı (kullanıcı). |
| Pzt 21.12 → | iş | A6 raporu (A gecikirse buraya kayar) + G-A. B1–B4. C (önce S1, P8). D1. |
| Sonraki oturumlar | iş | E. F0/F1 sonuçlarıyla F2–F4. D2 (M9 dondurulmaya yaklaşınca). |
| Cmt–Paz 26–27.12 (en erken) | ev | M9 ön kaydı hazırsa F5 uzun eğitim. |

## 6. Riskler

| Risk | Önlem |
|---|---|
| Ortak kodu genellerken M8 ileri işinin davranışı değişir | §2 eşlik kapısı (yerel + VDS `handover_parity`, yüksek sesli atlama), nesil yapılandırma testi, hata yalıtımı |
| Uzun eğitim yine kazanç getirmez (R1) | F0/F1/F1b teşhisi önce yapılır; olumsuz sonuç da raporlanır; hedef "daha uzun" değil "daha iyi süreç" |
| M9 seçimi test yıllarını görür | §F pencere kuralları: seçim yalnız 2021 katı eğitim/doğrulamasıyla; wf-v1 sayıları keşif; doğrulama yalnız ileri pencere |
| Kapsam şişer | B0 erken karar, kaldırma listesi ve B4 onayı; planda olmayan iş önce plana eklenir |
| Rol değişimi yetki açığı açar | B2: yazma çağrı noktaları araştırmacıya özel, sayfa düzeyinde koruma, rol değişiminde oturum kapatma, S1/P8 önce |
| Güvenlik ayrıntısı herkese açık depoya sızar | Ayrıntı yerel belgede kalır; denetim dalı gönderilmez; düzeltme PR'ları ayrıntıyı düzeltmeyle birlikte yayımlar |

## 7. Açık sorular (kullanıcı)

**Üçü de 2026-12-17'de yanıtlandı → K-F12-5…7 (§1).**

1. **B0:** eski tek ajanlı hat (SB3; Eğitim, HPO, Modeller, Günlük karar sayfaları) Araştırma bölümüne mi taşınır,
   arşive mi alınır?
2. B2 rol eşlemesi: `admin` → araştırmacı, `user` → standart kullanıcı, `viewer` → `user`. Kabul mü?
3. Mevcut `user` çalışma alanlarındaki eski modeller ve kâğıt portföyler: korunur mu, arşive mi alınır?

## 8. Plan kapısı G-P (Fable, 2026-12-16): Büyük revizyon → v0.2

Dört engelleyici bulgu ve işlenişi:
1. F0 betiği main'de yok, yalnız gönderilmeyecek denetim dalında → F0: tek dosya temiz PR, sarmalayıcı, duman testi (Per).
2. wf-v1'de doğrulama yılı = önceki katın test yılı; "test yılı açılmaz" yazıldığı gibi sağlanamaz → §F pencere kuralları.
3. F0 okunacak pencereleri adlandırmıyordu → yalnız doğrulama ve eğitim penceresi + test bekçisi.
4. Eşlik kapısı bu makinede boş geçiyordu (CI ileri testleri koşmuyor, Q6 atlaması) → §2 somut eşlik kapısı.

Diğer işlenenler: F1 kapsamı, kaydı ve önceden yazılan karar tablosu; F1b teşhisleri; F2'nin iki kademesi; F4 sayım,
adalet ve güç kuralları; F6 CPU eşliği; D'nin D1/D2'ye bölünmesi, nesil yapılandırması, hata yalıtımı, ortak panel,
strateji tanımı; A0b izleme, A2b hata enjeksiyonu, durum matrisi, A3 yoklama ve eşzamanlılık yöntemi, A2'nin eksik
akışları; B2 yetki anlamı ve güvenlik tuzakları (kendi kendine kayıt çıkarıldı); B0 erken karar; B1 iki ürüne indirildi;
takvim yeniden sıralandı.

## 9. Uygulama durumu

### 9.1 Oturum 1 (2026-12-16)

- **A0 bitti:** `scripts/audit/inventory_ui_api.py` → 88 uç, panonun kullandığı 65, 12 kullanılmayan istemci işlevi,
  9 `dcc.Interval` (`measurements/phase12-a/inventory.json`).
- **A0b bitti:** `app/core/trace.py` (yalnız `RLT_TRACE_DIR` ile açılır), `scripts/audit/trace_summary.py`,
  `scripts/audit/fault_server.py`.
- **A1 statik, A2, A2b, A3, A4, A5 büyük ölçüde yapıldı; rapor** [phase-12-ux-audit.md](phase-12-ux-audit.md) **v0.2**
  (33 bulgu; Fable G-A: Küçük revizyon, işlendi). A'nın kalan işleri raporun §4'ünde (A1 sözleşme testi, dört durum
  matrisi, kalan akışlar, A3 yeniden ölçüm).
- **B1 bitti:** [phase-12-b1-benchmarks.md](phase-12-b1-benchmarks.md) (Freqtrade/FreqUI, QuantConnect, Alpaca; 15 kalıp).
- **F0 betikleri yazıldı** (denetim dalındaki betik temiz biçimde yeniden yazıldı, güvenlik metni yok):
  `scripts/marl/f0_lib.py` (saf; bekçi + metrikler), `scripts/marl/f0_untrained_reference.py` (venv-marl; eğitim ve
  doğrulama penceresi, eğitimsiz / seçilen / son ağırlık), `scripts/marl/run_f0.py` (tek komut, kaldığı yerden, paralel,
  kurulum denetimi, birleştirme), `tests/test_f0_lib.py` (18).
- **F0 2026 arşivi denemesi (iş bilgisayarı, CPU):** tek tohumda doğrulama + eğitim penceresi 37 sn, seçilen politikanın kayıtlı
  doğrulama Sharpe'ı ≤ 4,3e-7 farkla yeniden üretildi, test penceresi okunmadı. Tam koşu 18/72'de kaldı: 6 paralel süreç ve
  aynı anda süren CPU tahmin eğitimi belleği tüketti (`MemoryError`), denetim sunucusu da çöktü. Ayrıca SARL kollarında
  `SarlPortfolioEnv` ağırlığı `.inner`'da taşıdığı için hata vardı → düzeltildi, S-esm ile doğrulandı. Varsayılan paralellik 3.
  **Sonuçlar okunmadı** (eksik koşu); tam koşu ev makinesinde ya da bu makinede başka iş yokken.
- **Bekleyen kullanıcı kararları:** §7'deki üç soru (B0 öncelikli).
- **Sıradaki adımlar:** (1) F0 PR'ı ve ev makinesi koşu talimatı; (2) A'nın kalan işleri (rapor §4: A1 sözleşme testi
  önce); (3) F1 eğitim dinamiği betiği (kayıt kancaları: KL, kırpma oranı, açıklanan varyans, std, logit doygunluğu,
  ~40 kontrol noktası); (4) B0 kararından sonra B2–B4 ve C.
- **Yerel yan etkiler (git dışı):** denetim, Veri sayfası akışında `data/bist`'i (2013'ten 30 hisse), altın, makro ve
  temel veri dosyalarını tazeledi; `data/macro/risk_free.csv` oluştu. Eski 5 hisselik `data/bist` yedeği geçici dizinde.

### 9.2 Oturum 2 (2026-12-17, ev makinesi: RTX 4060 8 GB, 31 GB bellek, 16 iş parçacığı)

- **Kararlar:** §7'nin üç sorusu yanıtlandı → K-F12-5 (B0: eski SB3 hattı arşive), K-F12-6 (B2 eşlemesi kabul), K-F12-7
  (eski çalışma alanları arşive).
- **Kurulum denetimi (U2, bu makine):** `venv-marl` ↔ `requirements-marl.txt` tam uyumlu (6/6). `venv` ↔
  `requirements.txt`: 90 uyumlu, 4 eksik (`email-validator`, `nvidia-ml-py`, `black`, `flake8`), 3 sürüm farkı (`torch`
  2.6.0+cu124 ↔ 2.9.0, `sympy` 1.13.1 ↔ 1.14.0, `psutil` 7.1.3 ↔ 6.1.1). **Engelleyici değil:** `app.main` bu
  makinede içe aktarılıyor; `email-validator` ve `nvidia-ml-py` kodda içe aktarılmıyor (`app/`, `dashboard/`, `scripts/`,
  `prediction/`, `env/`, `evaluation/`, `data/`, `marl/` taraması boş); `black`/`flake8` geliştirme aracı; torch'un CUDA
  derlemesi bu makinede bilinçli (sympy sürümü torch'a bağlı). Giriş akışı bu makinede denenmedi. Kurulum kullanıcı
  kararı (proje kuralı: `venv/`'e dokunulmaz).
- **F0 duman testi geçti** (2021 M-none s201, yalnız doğrulama, 7,1 sn, kayıtlı doğrulama Sharpe'ı farksız yeniden
  üretildi). Tam koşu: 6 kat × 6 kol, 3 paralel → sonuç §9.2.1.
- **F1/F1b betikleri yazıldı** (koşulmadı, yalnız duman): `scripts/marl/f1_lib.py`, `f1_dynamics.py`, `run_f1.py`,
  `f1_probe.py`, `tests/test_f1_lib.py` (12). Tasarım ve önceden yazılan karar tablosu
  [phase-12-f1-design.md](phase-12-f1-design.md). `marl/` çekirdeğine ve `m3_runner`'a dokunulmadı: tanı geri çağırması
  kurulmuş deneye eklenir.
- **Açık depo metni:** plan (4) ve denetim raporundaki (2) altı ifade nötrleştirildi (anlam değişmedi).
- **A1 sözleşme testi** (rapor §4, ilk yarısı): [tests/test_api_contract.py](../../tests/test_api_contract.py) (4 kontrol;
  sentetik sayfa mutasyonu dahil) + [scripts/audit/contract_keys.py](../../scripts/audit/contract_keys.py). Kapsam K-F12-5'e
  göre daraltıldı (arşive gidecek dört sayfa taranmadı). 49 çağrı noktası, 224 okunan yol; 14 kalem triyaj edildi:
  U26 doğrulandı, **yeni U34** (altın geçmişi grafiği, API başarılıyken de boş) ve **U35** (tahmin "gerçek vs tahmin" ve
  doğruluk grafikleri hep boş: servis `{chart, trend}` döndürüyor, sayfa üst düzeyde arıyor). İkisi de C'de düzeltilir;
  KNOWN listesindeki gerekçeyle test yeşil, düzelince KNOWN'dan silinmezse test kırılır. Kapsam defteri raporda.
- **Sistem haritası:** Faz 12 aşama diyagramına ve durum tablosuna eklendi; Rehber anlık görüntüsü yeniden üretildi
  (`test_guide` 9/9).

#### 9.2.1 F0 sonucu (eğitimsiz politika referansı; betimsel)

- **Koşu:** 36 iş (6 kat × 6 kol), 432 politika, 3 paralel, ~57 dk; hata yok, okunamayan kayıt 0. Seçilen politikaların
  kayıtlı doğrulama Sharpe'ı birebir yeniden üretildi (en büyük hata 0,0). Test penceresi okunmadı. Okuma
  `python scripts/marl/read_f0.py --in-dir results/phase12_f0`: F1'in koşudan önce yazılan karar tablosu (Tablo 1 ve 5,
  [phase-12-f1-design.md](phase-12-f1-design.md) §3) betimsel uygulandı. Arşiv
  [measurements/phase12-f0/](measurements/phase12-f0/): `f0_summary.json`, `f0_reading.json`, `f0_policies.json` (432
  kayıt; okuyucu arşivden aynı okumayı üretir).
- **Beyan, "ilk" nokta:** F0'ın eğitimsiz politikası M8'in gerçek başlangıç ağırlıkları değil. F0 politikayı CPU'da
  kuruyor; M8 `--train-device cuda` ile eğitildi ve BenchMARL ağırlıkları eğitim aygıtında başlatıyor. Aynı tohumda
  ağırlıklar farklı (2021 M-none s201; `n_envs` etkisiz). "Son − ilk" bu yüzden eğitilmiş politika ile aynı başlatma
  dağılımından bağımsız bir eğitimsiz çekilişin farkıdır. Eğitimsiz politikaların Sharpe'ı tohumlar arasında yayılıyor
  (M-none doğrulamada std ~0,22). F1 iterasyon 0'ı gerçek başlangıçla 8 politikada karşılaştırır (F1 tasarımı §1).
- **Sonuç** (20 bps Sharpe, son − ilk, tohum başına 6 katın ortalaması, n 12; `f0_reading.json` → `pooled_over_folds`):
  eğitim penceresinde (örneklem içi) M-none +0,33 ± 0,04, null +0,41 ± 0,07, M-gat +0,55 ± 0,10, M-self +0,51 ± 0,11,
  S-agr +3,85 ± 0,04, S-esm −0,25 ± 0,05. Doğrulama yılında M-none +0,11 ± 0,08, null −0,05 ± 0,10, M-gat +0,01 ± 0,14,
  M-self −0,07 ± 0,12, S-agr −0,33 ± 0,07, S-esm −0,45 ± 0,09. Kat etiketleri (`decision_counts`): M-gat ve S-agr 6/6 B;
  M-self 5 B + 1 C; M-none 2 B + 1 A + 3 C (2024–2026'da örneklem içi kazanç eşiğin altında); null 2 A + 2 B + 2 C;
  S-esm 4 C + 2 D.
- **Okuma (danışma öncesi):** Ana soruya cevap kola göre değişiyor. MARL kolları ve S-agr örneklem içinde öğreniyor
  (her katta eğitim Sharpe'ı artıyor; S-agr'da ezber düzeyinde), doğrulama yılında genellemiyor. S-esm örneklem içinde
  de öğrenmiyor: maliyetsiz Sharpe yerinde (+0,04 ± 0,04), devir 0,24 → 0,64 ve etkin hisse 24 → 6; Tablo 5'e göre
  doğrulamada öğrenilen yalnız devir. Betimsel ekler: örneklem içi kazanç kat yılıyla düşüyor (M-none 0,51 → 0,14; bütçe
  sabit, pencere uzuyor; neden ayrılmadı); seçilen − son doğrulamada +0,16 (M-none) … +0,33 (S-agr), seçimin yapıldığı
  yılda ölçüldüğü için yukarı yanlı; S-agr'da 72 politikanın 32'sinde ilk kontrol noktası seçilmiş; eğitimsiz S-agr
  eğitimsiz M-none'dan çok işlem yapıyor (devir 0,39 ↔ 0,24), eğitimsiz H2 eğitim penceresinde 6/6 katta pozitif.
- **M9 için kullanılabilen tek kat (2021):** M-none eğitim +0,51 ± 0,06 (11/12), doğrulama +0,15 ± 0,09 (7/12) → B;
  S-esm −0,01 ± 0,17 / −0,44 ± 0,21 → C. Aynı yapılandırmanın ikinci tohum grubu (null) doğrulamada +0,35 ± 0,09 → A:
  eşiğe yakın etiketler tohum grubuna duyarlı.
- **Sınırlılık beyanı** (§2): bu sonuç, işaretiyle birlikte sınırlılıklar beyanına girer. Danışma (hakem-rl + Fable)
  sürüyor; sonuç ve metin aşağıya eklenecek.

#### 9.2.2 F0 okuması, danışma sonrası (geçerli metin; §9.2.1'deki okumanın yerine geçer)

- **Danışma:** hakem-rl **Küçük revizyon** (3 BÜYÜK), Fable **"F1 şu değişikliklerle koşulabilir"**; bulgu ve karar tablosu
  [F1 tasarımı](phase-12-f1-design.md) §7. Okuyucu genişletildi (1/N referansı, aynı yapılandırmanın havuzu, yıllar arası
  yayılım); arşivdeki `f0_reading.json` bu sürümle yeniden üretildi (`reference_ew`, `same_config_2021`, `year_spread`).
  **İkinci okuma** (hakem-rl, yeni ajan; ilk bağlam kaybolmuştu): **Küçük revizyon**, üç BÜYÜK kapandı; KÜÇÜK notlar bu
  metne ve F1 okuma kurallarına işlendi (etiket adları, 2021 hücresinin ayrı okunması, 1/N cümlesinin yalnız beyan oluşu,
  F1 Tablo 6 sınır notu; [F1 tasarımı](phase-12-f1-design.md) §3.1).
- **Etiket adları** (kural aynı; `decision_label`, kod anahtarı `decision_row`): A eğitimde ve doğrulamada artış, B eğitimde
  artış ve doğrulamada eşik düzeyinde artış yok, C eğitimde eşik düzeyinde artış yok, D eğitimde düşüş. "Artış" = önceden
  yazılan kural (ortalama > 0,3 Sharpe, > 2 SE, tohumların ≥ %75'i aynı yönde).
- **Dil:** eğitim penceresindeki artış "öğreniyor" değil, **"eğitim verisine uyuyor"** diye okunur (örneklem içi Sharpe
  yukarı yanlı; amaç Sharpe değil ödül; artış hisse yoğunlaşmasından mekanik gelebilir). Doğrulamada "genellemiyor" yerine,
  **katlar boyunca havuzda** (sınırlılık okuması): ortalama doğrulama kazancı sıfırdan ayırt edilemiyor ve yıla bağlı (M-none
  kat başına −0,18 … +0,92, katlar arası std 0,41; tohum SE'si bunu görmez). Tek bir kat ayrı okunur (aşağıda 2021).
- **1/N ile aynı tabloda, 2021 katı** (`cells.2021`, `reference_ew.2021`): eğitimsiz M-none **brüt** (maliyetsiz) Sharpe'ta
  1/N düzeyinde (eğitim penceresi 0,46 ↔ 0,44; 2020 0,95 ↔ 0,95); net farkı günlük devir açıyor (0,24 ↔ 1/N 0,012).
  Eğitimden sonra örneklem içi brüt Sharpe 1,01 (etkin hisse 23,8 → 14,6). 2020'de brüt 1,14 (1/N'in 0,19 üstü), net 0,87
  (1/N 0,93): günlük devir 0,32 olduğundan brüt üstünlük maliyette kayboluyor. Örneklem içi artışın ne kadarının sabit
  yoğunlaşmadan geldiğini F1 Tablo 6 ayırır. (Devir = Σ|Δw|, alım + satım toplamının portföy değerine oranı;
  `marl/accounting.py::step_fractional`.)
- **M9 tasarım girdisi (yalnız 2021 katı):** aynı yapılandırmanın iki tohum grubu (M-none + null, 24 tohum;
  `same_config_2021`): eğitim +0,57 ± 0,05 (23/24), doğrulama +0,25 ± 0,07 (18/24) → B. Bu hücrede doğrulama farkı pozitif ve
  sıfırdan ayırt ediliyor (işaret çevirme p 0,002) ama önceden yazılan 0,3 eşiğinin altında (eşik ortalamanın ~0,8 SE üstünde;
  SE yalnız tohum gürültüsü, 2020 tek piyasa yolu). İki tohum grubu ayrı (`groups`, `group_difference`; yapılandırma tasarım
  gereği aynı, [M8 tasarımı](phase-10-m8-design.md) §6.2): doğrulama M-none +0,15, null +0,35, fark −0,19 (Welch SE 0,13, permütasyon p 0,15); eğitim
  +0,51 ↔ +0,64 (p 0,21). Tek grupla okunan etiket bu yüzden grup seçimine duyarlı (§9.2.1). S-esm (12 tohum): eğitim −0,01 ± 0,17, doğrulama −0,44 ± 0,21 → C; eğitim penceresinde
  brüt Sharpe +0,29 artarken devir 0,24 → 0,66, net değişim yok. "Optimizasyon sorunu" F1'e kadar hipotezdir (dayanağı
  2 iterasyonluk duman). **Aday hipotez (F2 için, kanıt değil; yalnız 2021 hücresinden):** maliyet ödülün içinde olduğu halde
  günlük devir 0,24–0,90 (1/N'de 0,012–0,016); devir kollar boyunca ortak bir kaldıraç olabilir.
- **Sınırlılık beyanı metni** (bütün katlar; F2 gerekçesine ve M9 kol seçimine girmez; Fable önerisi, 1/N cümlesi
  danışmadan sonra eklendi; rakamlar `f0_reading.json` → `pooled_over_folds`, `cells`, `reference_ew`): "Eğitimsiz politika referansı (6 kat × 6 kol × 12
  tohum) eğitimin doğrulama yılındaki maliyet sonrası Sharpe'ı tutarlı biçimde artırdığını göstermemektedir: katlar boyunca
  son − ilk farkı ana MARL kolunda +0,11 ± 0,08, eş mimarili tek ajanlı kolda −0,45 ± 0,09, düz tek ajanlı kolda
  −0,33 ± 0,07'dir; aynı farklar eğitim penceresinde +0,33, −0,25 ve +3,85'tir. Belirsizlikler yalnız tohum gürültüsünü
  yansıtır; altı doğrulama yılı tek bir piyasa yoludur ve ana kolda yıl başına fark −0,18 ile +0,92 arasında değişir. Eğitilmiş
  ana kolun tohum ortalaması 20 bps'de altı doğrulama yılının beşinde 1/N'in altındadır. Başlangıç noktası, eğitimin gerçek başlangıç
  ağırlıkları değil, aynı dağılımdan bağımsız bir çekiliştir. Doğrulama yılları bir önceki katın test yılı olduğundan bu
  okuma betimseldir ve sonraki neslin tasarım seçiminde kullanılmamıştır."
  1/N cümlesi ve 2022–2026 doğrulama yılları (= M8'in 2021–2025 test yılları) **yalnız beyandır**: bu yılların 1/N düzeyi ve
  kol farkları M9 tasarımına, F2 gerekçesine ve kol seçimine girmez (`f0_reading.json` → `m9_input_note`).
- **F1 tasarımı v0.2'ye geçti** (koşudan önce; değişiklikler tasarım §5'te F0 sonrası olarak beyanlı): Tablo 1 ikincil,
  S-agr kontrolü, çapraz yarı seçim kazancı, Tablo 6 (1/N + sabit yoğunlaşma), sağlık 2 eşiği. F1 koşusu 2026-12-17'de
  başladı (10 iş).

#### 9.2.3 Denetim: A1 ikinci yarısı ve U24 tekrarı (2026-12-17, F1 koşarken)

- **Üç durumlu sınıflama** (statik, elle; [denetim raporu](phase-12-ux-audit.md) §4,
  `measurements/phase12-a/call_point_states.json`): kalan sayfalardaki 49 çağrı noktasından hata yolunda sunucunun gerekçesini
  gösteren 4, genel hata 16, **geçerli durum gibi görünen 24**, başarı gibi görünen 2 (U37), başarısız okumaya göre yazma 1
  (U38), belirsiz 2. Ortak kök: `api_client` yardımcılarının çoğu hatayı `or {}` / `or []` ile boşa çeviriyor. C'deki tipli
  sonuç taşımasının (rapor §3) güvenlik ağı bu tablo.
- **404 envanteri** (U32; `scripts/audit/not_found_inventory.py`): 18 nokta; "boş" anlamında 404 dönen uçlar rapora yazıldı.
- **Yeni bulgular:** U36 (kullanılmayan `/items` şablon ucu → sadeleştirmede kaldırılır), U37, U38, U39 (durum çağrısı
  başarısızken ana sayfa "arşiv yok" diyor, günlük iş uyarıları kayboluyor).
- **U24 tekrarı doğrulandı** (süreç içi, geçici kimlik veritabanı, belirleyici): erişim çerezi dolduktan sonraki ilk geri
  çağırmada iç çağrı 401 alıyor, sayfa geçerli durum gösteriyor. Kök neden ve düzeltme önerisi yerel notta; C'de ele
  alınır.
- **Kapsam defteri:** tarayıcı aracı bu makinede yok. Dört durum matrisi, akışlar ve A3 yeniden ölçüm yapılmadı; çağrı düzeyi
  sınıflama tarayıcıyla doğrulanmadı.

#### 9.2.4 F1 ve F1b sonucu (2021 katı; tam metin [F1 tasarımı](phase-12-f1-design.md) §6)

- **Koşu:** 10 iş (M-none ve S-esm 4'er tohum, S-agr kontrolü 2), 3 paralel, 32 dk, hata yok. Okuma kuralları sonuçlardan
  önce commit edildi. Arşiv [measurements/phase12-f1/](measurements/phase12-f1/); okuyucu arşivden aynı okumayı üretir.
  Test yılı okunmadı.
- **Sağlık:** M8'in 2021 koşuları birebir yeniden üretildi (10/10 koşu, 10/10 kontrol noktası + son politika). Eğriler M8'in
  kendi koşularını anlatır. Sağlık 2 eşiğin altında: F0 okuması başlatma çekilişine duyarsız.
- **Önceden yazılan tablolarla okuma:**
  - **M-none: B** (eğitim +0,73 ± 0,05; 2020 +0,298 ± 0,069, eşiğin 0,002 altı). F0'ın birincil 2021 okumasıyla tutarlı.
  - **S-esm: C.** Kararlı bölgede optimizasyon bayrağı yok. Sondada bu gözlemle anlamlı kesitsel sinyal saptanamadı
    (ridge IC t 1,65 / 1,60); beşli fark maliyeti karşılamıyor; zamanlama sinyali yok → "eğitim süreci iyileştirmesinin üst
    sınırı düşük".
  - **Seçim iki kolda da yararsız:** çapraz yarı seçim son noktayı geçmiyor.
- **Betimsel:**
  - M-none'un 2020'ye taşınan kazancının tamamı ortalama ağırlık eğiliminden geliyor (sabit yoğunlaşma payı, ileriye
    bakmayan sürüm +0,39).
  - Ağırlıkların günlük değişimi 2020'de değer kaybettiriyor: maliyetle −0,44, maliyetsiz −0,21. Yılda ~%8 maliyet
    doğuruyor (portföy düzeyi; ilk sürümde ödül ağırlığıyla karışıp ~%6 yazılmıştı, F1 tasarımı §6.3).
  - Üç kolda da yön aynı.
- **Koşudan sonra görülen, önceden yazılmış tabloda olmayan gözlem:**
  - Ortak eylemli kollarda (S-esm, S-agr) ilk PPO güncellemesi güven bölgesinin çok dışına çıkıyor: S-esm'de KL 293–359,
    kırpma 1,00.
  - S-esm, M-none ile aynı başlangıç ve aynı ilk partiden yola çıkıp kalıcı yüksek devir durumuna geçiyor (devir 0,30 → 0,79).
  - S-agr aynı sıçramaya rağmen eğitim verisine uyuyor. Bu yüzden gözlem S-esm'in uymamasını tek başına açıklamaz.
  - M8'in 2021 koşuları için de geçerli. Sınırlılık beyanına aday not; M8'e dokunulmaz.
- **F2'ye girdi (aday hipotez, sonuç değil):**
  - 1. kademe: son nokta ya da kontrol noktası ortalaması, tohum topluluğu, erken durdurma ve düzenlileştirme. Daha uzun
    eğitim yok.
  - Devir denetimi: kısmi uyarlama, işlem yapmama bandı, seyrek dengeleme.
  - SARL karşılaştırma kolu tutulursa güven bölgesi denetimi.
  - Aday listesi ve eleme protokolü danışmayla ayrı yazılır.

#### 9.2.5 F2 aday havuzu ve F3 eleme protokolü (danışma bitti; F3 koşusundan önce)

- **Belge:** [phase-12-f2-candidates.md](phase-12-f2-candidates.md) v0.4. F0 ve F1 okunduktan sonra, F3 koşusundan önce
  yazıldı. Tasarım kanıtı yalnız 2021 katından (eğitim ..2019, doğrulama 2020) ve iç kattan (eğitim 2013-06..2018, iç
  doğrulama 2019) gelir. Test yılları, ileri defter ve kol sıralaması okunmaz.
- **Aday ailesi** (6 aday, tek Holm düzeltmesi); taban AD1 = son kontrol noktası:
  - eğitim katmanı: AD2 (sabit erken nokta), AD6a/AD6b (eğitimde maliyet 40/60 bps);
  - yürütme katmanı: AD3 (kontrol noktası ortalaması), AD4 (4 tohumluk topluluk), AD5 (kısmi uyarlama, η = 0,25);
  - aile dışı, betimsel: AD7 (S-esm'de KL ile erken durdurma, ön sondalı), AD5'in eğitimsiz politikaya uygulanışı, sabit
    portföy.
- **Kapı (öneri, kanıt değil):** 2019'da Holm düzeltmeli tek yönlü p ≤ 0,10 VE 2020 nokta tahmini > 0. Belirsizlik iki
  düzeyli bootstrap'la ölçülür (10 seanslık gün blokları + birimler, B = 10.000). Okuma tablosu ve tur sınırı koşudan önce
  yazıldı.
- **Danışma:**
  - hakem-rl Büyük rev. → Küçük rev.; hakem-finans Küçük rev. → Kabul;
  - son kapı Fable: "şu değişikliklerle koşulabilir" (5 zorunlu, 3 öneri; hepsi v0.4'te).
  - Fable'ın yakaladığı yanlış beyan: 2019, M8 boyut ölçümünde zaten okunmuştu. Beyan düzeltildi, o ölçüm `prior`'a
    eklendi. Adaylar o okumadan türemediği için kapı ayakta kalıyor.
- **Kullanıcı kararları (2026-12-17):** M9 bir yürütme katmanı içerebilir (K-F12-8, §1); F3 bu hafta sonu, 19–20.12'de
  koşulur (§5).
- **Koşudan önce kalan:**
  - F3 kodu ve koşu öncesi denetimler: bekçinin olumsuz testi, değerlendirici ve iç kat eşliği, AD6 maliyet
    bağımsızlığı, sentetik bootstrap/Holm sınaması. Belge, okuyucu ve `prior` koşudan önce commit'lenir.
- **Bütçe:** ~61 GPU koşusu (~2,3 sa), AD7 teşhisi (ön sondadan geçerse ~1 sa) ve ~1 sa CPU.

#### 9.2.6 F3 ilk tur sonucu (2026-12-17; tam metin [F2 belgesi](phase-12-f2-candidates.md) §6)

- **Koşu:**
  - 60 eğitim koşusu ve eşlik koşusu: commit `02201f1`, temiz ağaç, GPU'da ~1,9 saat;
  - 489 değerlendirme serisi: commit `ae201cb`, temiz ağaç, 65 sn;
  - tek okuma, 23 sn.
  - F3, takvimdeki hafta sonu yerine 17.12'de koştu.
  - Pencere bekçisi: okunan en son satır kat sınırında (2019-12-31 ve 2020-12-31); test penceresi okunmadı.
- **Kapı:** yalnız AD4 (4 tohumluk topluluk) geçti.
  - 2019 farkı +0,143 Sharpe (Holm p < 1e-4); 2020 farkı +0,108.
  - AD5 sınırda kaldı: Holm p 0,103, eşik 0,10.
  - AD2, AD3, AD6a ve AD6b geçmedi.
- **Okuma O3:**
  - AD4 iki pencerede de kendi sabit portföyünün altında; etiket "günlük karar katkısı saptanmadı".
  - Mekanizma "maliyet/yürütme bileşeni": maliyetsiz fark +0,04 ve +0,03, p 0,15.
  - AD4 beyanı okumanın yanında yazıldı: bu adayın kapısı yalnız gün bloklarıyla örneklenir, diğerlerinden gevşektir.
- **Betimsel:**
  - sabit portföy, aday × pencere hücrelerinin 12'sinin 11'inde adayın üstünde (hücreler bağımsız değil, sayım
    belirsizlik taşımaz); 2019'da günlük karar maliyetten önce sabit portföyün üstünde, 2020'de maliyetten önce de
    altında;
  - eğitimde maliyeti yükseltmek devri düşürmedi;
  - AD5'in kazancı eğitimsiz politikada da aynı büyüklükte, yani sarmalayıcıdan geliyor;
  - boş kol replikasyonu ana birimlerle aynı yönde.
- **AD4 ile AD5:** AD5'in nokta tahmini daha büyük; AD4'ün yöntemiyle (yalnız gün blokları) sınansaydı Holm p'si 0,052
  olurdu. Bu tur AD4'ün AD5'ten iyi olduğunu göstermez.
- **AD7:** ön sonda geçmedi. İlk güncellemeden sonra ortak KL 10,08, sınır 1,5. Sonuç "bu yolla sınanamadı"; dört
  tohumluk koşu yapılmadı.
- **Deneme kaydı:** 40 satır, N ≥ 169. N alt sınır olduğu için DSR iyimser yöndedir.
- **M9 önerisi (F4 girdisi):** AD4; sabit portföy betimsel referans kolu olur. Eğitim katmanında öneri çıkmadı. İkinci tur
  varsayılan değil; karar kullanıcıda.
- **K-F12-1 ile ilişki:** M9 = AD4'ün eğitim süreci M8'inkiyle aynı (aynı yapılandırma, son kontrol noktası); fark yeniden
  eğitim penceresi ve 4 tohumluk topluluk. "Daha iyi bir eğitim süreci" hedefi bu turda karşılanmadı; M9 yalnız K-F12-8
  kapsam notuyla (yürütme katmanı) tanımlanıyor.
- **Danışma:** Fable sonuç okuması "şu değişikliklerle kabul". 4 zorunlu madde yorum cümleleriyle ilgiliydi, işlendi
  (F2 §7 #46–#55). Fable'ın önerisi ikinci tur açmadan F4; istenirse tek eğitim katmanı adayı AD8.
- **Kullanıcı kararı (K-F12-9, 2026-12-17):** ikinci tur açılmaz; doğrudan F4. Dal gönderildi, PR #76 güncellendi.
- **Sırada:** F4 ön kaydı (M9 v1.0; hakem-rl + hakem-finans, son kapı Fable G-F). Nihai uzun eğitim (F5) ön kayıt
  dondurulduktan sonra.

#### 9.2.7 F4 M9 ön kaydı taslağı (2026-12-17; tam metin [phase-12-m9-prereg.md](phase-12-m9-prereg.md))

- **v0.1:** M9 = M-none'ın M8 yapılandırmasıyla 2013-06..2026-11-09 penceresinde yeniden eğitimi ve dörder tohumluk üç
  topluluk. Birincil soru K1: topluluk, kendi üyelerinin ortalamasından yüksek maliyet sonrası Sharpe verir mi? K2, K3,
  K1-R ve K1-M8 betimsel.
- **Uzman okuması:** hakem-rl ve hakem-finans paralel okudu; ikisi de küçük revizyon dedi (4 BÜYÜK, 11 KÜÇÜK). Hepsi kabul
  edildi (ön kayıt §12).
  - Güç üç etki senaryosuyla yeniden ölçüldü (`measurements/phase12-f4/power_m9.json`, commit 48429ba). Etki gözlenen kadar
    sürerse 126 seansta 0,43–0,59, 252 seansta 0,68–0,88; yarısı kadarsa 0,18–0,24 ve 0,28–0,41.
  - T iki bileşene ayrıldı. Maliyetsiz bileşenin (ortalama alma) işareti üyelerin getirisine bağlı. Maliyet bileşeni her
    yapay pencerede pozitif. "Rejim koşullu" notu ve okuma cümleleri önceden yazıldı.
  - Girdi kayması eşiği tasarım pencerelerinden ölçüldü (`input_support_design.json`; 2020 düzeyi 0,0082).
  - M9 eğitim koşucusu `scripts/marl/run_m9_train.py` yazıldı: M8 komutuyla aynı, iki tohumlu eşlik, M9 yolu yapı
    denetimi, öz-test 6/6.
  - K-F4-1 önerisi 252 seans oldu; 126. seansta betimsel ara bakış yapılır.
- **İkinci okuma:** iki hakem de Kabul dedi. Küçük notlar v0.3'te işlendi: yarım dizin silinmeden taşınır, `--repro` ile
  yeniden başlatılan koşu ayrı dizinde tekrarlanır (öz-test 7/7), eşik "yaklaşık sınır" beyanı, rejim aralığının sınırı,
  çelişir için okuma cümlesi, ara bakış ayrı satır.
- **Fable G-F (v0.3):** "şu değişikliklerle dondurulabilir" (3 BÜYÜK, 6 KÜÇÜK). Hepsi v0.4'te işlendi:
  - Testin boyutu gerçek testle ölçüldü (`scripts/marl/f4_size.py` → `measurements/phase12-f4/size_m9.json`). Nominal 0,05
    eşiği, gerçek etki sıfırken 2019 günlerinde 0,07, 2020 günlerinde 0,10–0,19 oranında "destekler" diyordu. Eşik, tam
    koşudan önce yazılan kuralla p ≤ 0,001'e kalibre edildi. Bu eşikte etki gözlenen kadar sürerse güç 126 seansta
    0,54–0,65, 252 seansta 0,84–0,86.
  - Eğitimsiz topluluk ölçüldü (`scripts/marl/f4_untrained_ad4.py` → `measurements/phase12-f4/untrained_ad4.json`): T
    2019'da +0,168, 2020'de +0,117, M9 adayınınkiyle aynı büyüklükte. K1 mekanik bir yürütme etkisini sınar. Eğitimin
    katkısı K4'te (eğitimsiz topluluk), günlük kararlarınki K3'te (sabit portföy) betimsel okunur.
  - Tek başlangıç tanımı: etiketten önce yazılan ilk yürütme günü (öneri 2027-01-04) ve dört koşul; geriye doldurma kuralı;
    okuma kodu bölümü. Plan F4 ve F6 satırlarına tarihli not eklendi.
- **Fable G-F ikinci okuma (v0.4):** "dondurulabilir"; 5 küçük not v0.5'te işlendi.
  - Bağımsız doğrulama koşusu (`f4_size.py --validate` → `measurements/phase12-f4/size_m9_validation.json`): eşik sabit,
    gerçek testteki 10.000 tekrar, yeni tohum; kural koşudan önce yazıldı. Geçti: gerçek etki sıfırken en büyük red oranı
    0,036. Etki gözlenen kadar sürerse güç 126 seansta 0,49–0,62, 252 seansta 0,80–0,82.
  - K1 "yürütme katmanı testi" adını aldı; ön kayıtta eğitime ya da günlük kararlara dair doğrulayıcı hipotez yok.
- **Dondurma (2026-12-17):** kullanıcı dört maddede de öneriyi seçti: L = 252 seans (126. seansta betimsel ara bakış),
  ürün portföyü 1. grup {201–204}, eğitim sonu 2026-11-09, ilk yürütme günü 2027-01-04. Ön kayıt v1.0, etiket
  `m9-prereg-v1` (gönderildi).
- **Sırada:** F5 (eşlik, sonra 24 koşu), politika arşivi, topluluk yolu eşliği, okuma betiği; hepsi 2027-01-04'ten önce.

#### 9.2.8 F5: M9 eğitimi ve ilk yürütme günü öncesi koşullar (2026-12-17)

Ön kayıt §4 dört koşul ister; ilk yürütme günü 2027-01-04. Bu bölüm dördünün durumunu ve kanıtını verir. Başarım
okunmadı: hiçbir adım ileri defteri, test pencerelerini ya da kol sıralamasını açmadı.

- **Eşlik (eğitimden önce):** dondurma commit'inden (decc586) `run_m9_train.py --jobs parity`. Tohum 201 ve 202'nin 10
  kontrol noktası, son politika ve panel SHA'ları M8 2026 M-none koşularıyla bit-eş (354 sn).
- **Eğitim:** 24/24 koşu (M9-üye 201–212, M9-boş 213–224), 2.751 sn GPU, 3 eş zamanlı. Tek commit (decc586), temiz ağaç,
  yeniden başlatılan koşu yok. Yapı denetimi 24/24: ayarlar M8 referansıyla aynı, eğitim penceresi 59..3363, 10 kontrol
  noktası. Kayıt `measurements/phase12-f5/train_manifest.json`.
- **Eğitimsiz politikalar (K4):** 12 tohum, F0 kurulumu, M9 normalizasyonu (`scripts/marl/m9_untrained.py`).
  Commit'lenmiş betik ağırlıkları yeniden kurup kayıtla karşılaştırdı: 12/12 aynı. Ağırlıklar yalnız tohuma bağlı;
  F3 katlarındaki aynı tohumlu eğitimsiz ağlarla aynı özet.
- **Koşul 1:** `m9-prereg-v1` etiketi gönderildi (2026-12-17).
- **Koşul 2, arşivler:** `scripts/marl/archive_m9.py` iki arşiv kurdu ve `verify_archive`'dan geçirdi.
  - `data/marl/frozen/m9`: 36 politika (M9-üye, M9-boş, eğitimsiz), 144 dosya.
  - `data/marl/frozen/m8-2026-final`: 12 politika (M8 2026 M-none `ckpt_0100`), 48 dosya.
  - Kopyadan önce kaynak denetimi: M9 son politikası = 100. kontrol noktası; M8 `ckpt_0100` = M8 kaydı = M8 son politikası.
  - Sabit portföy hedefleri (K3) M9 topluluğunun eğitim penceresindeki ortalama ağırlığından (F3 kurulumu), grup başına.
    Manifest'e yazıldı.
  - SHA'lar ve hedefler `measurements/phase12-f5/archives.json`'da. M8'in ileri defter arşivi (`m8-2026`) değişmedi:
    manifest SHA'sı S0 kaydıyla aynı.
- **Koşul 3, topluluk yolu:** `marl/sim_ledger.py`'ye üç sınıf eklendi: topluluk, kısmi uyarlama (AD5) ve sabit portföy.
  - F3'ün 2020 serileriyle bit-eş: topluluk 3/3, sabit portföy 3/3, AD5 12/12 (`scripts/marl/m9_ledger_parity.py` →
    `measurements/phase12-f5/ledger_parity.json`).
  - M8 yolu değişmedi (`test_marl_sim_ledger` 5/5).
- **Koşul 4, okuma kodu:** `scripts/marl/analyze_forward_m9.py`, öz-test 13/13 (`measurements/phase12-f5/reader_selftest.json`).
  - Öz-test F3'ün 2020 topluluk sonucunu birebir yeniden üretir: T +0,108, T₀, grup değerleri, blok 10/5/20 p'leri, grup
    t-testi p 0,0051 ve boş kol sonucu.
  - Defter sözleşmesi 91 strateji: 48 üye, 12 topluluk, 3 sabit portföy, 24 AD5, 4 kural. Satır biçimi M8 ile aynı, ek
    olarak etkin hisse sayısı sütunu.
  - Tanımsız Sharpe yeniden örneklerde de 0 alınır (§5; M8 ileri okuma eki ile aynı). F3 2020 serilerinde tanımsız yok;
    yöntem orada F3 ile aynı sonucu verir.
- **Kod commit'i:** 06173cb. Ölçümler bu commit'ten, temiz ağaçta koşuldu.
- **Sırada:**
  - D2: M9 ileri defteri (günlük iş genellemesi, M8 bayt-eşlik testi, hata yalıtımı) ve ikinci simülasyon görünümü.
    İlk yürütme gününden sonra kurulursa geriye doldurma kuralı geçerli (§4).
  - VDS dağıtımı (kullanıcı).

#### 9.2.9 M9 okuma kodunun ön kayda uygunluk denetimi (Fable, 2026-12-17)

Fable, okuma betiğini, yeni defter sınıflarını, arşiv ve eşlik betiklerini dondurulmuş ön kayda (v1.0) karşı okudu.
Hüküm: **"şu düzeltmelerle uygun"**. Hesap hatası yok; bir büyük (usul) ve altı küçük bulgu, beş not. Benim verdiğim on iki
uygulama kararının (tanımsız Sharpe'ın yeniden örneklerde 0 alınması, çelişir sınırı, betimsel aralıklar, DSR kurulumu
vb.) hepsi uygun bulundu. İleri defter henüz yok; düzeltmeler ön kayıt §7'nin "okumadan önce" iznine girer ve gerekçeleri
commit mesajında (101f5b3).

- **Büyük bulgu, denetim sırası:** denetimler sonuçtan sonra koşuyordu. Bütünlük bozuksa "düzeltilebilir veri olayı mı"
  sorusu (§7) ancak tek okumayı harcayarak öğrenilebiliyordu.
  - Şimdi bütünlük denetimleri Sharpe'tan önce koşar. Biri bozuksa okuma hiçbir şey hesaplamadan ve yazmadan durur.
  - Düzeltilemiyorsa açık bir bayrakla (`--accept-integrity`) okuma UYARILI yapılır. Girdi kayması okumayı durdurmaz,
    UYARILI yapar.
  - Yeni ön denetim kipi (`--preflight`): yalnız bütünlük, başarım yok, dosya yok. D2 defteri kurulunca bir kez ve
    okumadan önce koşulur. Bu makinede: arşivler, panel zinciri ve topluluk yolu eşliği tamam; defter henüz yok.
- **Küçük bulgular:**
  - pencere bütünlüğü: ardışık satır ve panel tarihi denetlenir; başlangıç yalnız ileri kayabilir (öne alınmaz);
  - tek okuma bekçisi: çıktı yolu sabit, başka yol reddedilir;
  - yan testlerin (boş kol, M8-son-nokta) etiket satırları kendi önekiyle; UYARILI eki üçüne de;
  - beyanlar alanı (pano ara görünümü, ortak piyasa yolu, yama farkı, DSR'nin iyimser yönü, AD5 aralığının tohuma
    koşullu olması) ve okuma sonrası adım (deneme kaydı);
  - tanımsız yeniden örnekleri atan p, betimsel duyarlılık olarak; etiket değişmez;
  - defteri üreten kodun SHA'sı günlükten denetlenir (D2 sözleşmesine eklendi).
- **Not:** betimsel devir F3 tanımına çekildi (pencerenin ilk günü, tam nakitten alım, hariç). K1 hesabı değişmedi.
- **Öz-test 17/17** (`measurements/phase12-f5/reader_selftest.json` yenilendi; commit 101f5b3, temiz ağaç). F3'ün 2020
  topluluk sonucu yine birebir üretiliyor. Dördüncü koşul yeni commit'le de ilk yürütme gününden önce sağlanıyor.
- **D2 sözleşmesine eklenenler:** M9 günlük kaydı `code_sha256` taşır; deponun kuruluş damgası saat dilimlidir; ürün
  portföyü (tam sayı lot) araştırma deposuna yazılmaz.
- **Fable ikinci okuma: "uygun"**, on iki bulgunun hepsi kapandı. Ek öneriyle kabul bayrağı yalnız adıyla verilen bozuk
  denetimleri kabul eder ve inceleme kaydı ister (`--accept-integrity log,code --event-ref ...`); bozuk küme listeden
  farklıysa okuma yine durur. Defteri üreten kodun SHA listesi yalnız defter çekirdeğini içerecek (D2; Fable notu).
- **Sırada:** D2.

#### 9.2.10 D2 arka ucu: nesil yapılandırması, M9 ileri defteri, hata yalıtımı (2026-12-17)

- **Nesil yapılandırması** (`marl/generations.py`). Her ileri test bir nesil nesnesidir: ad, ilk yürütme günü, okuma
  seansı, arşivler, ön kayıt, politika listesi, günlük iş modülü. M8 nesnesi bugünkü sabitleri bayt bayt verir;
  `forward_job` sabitleri artık buradan gelir. Test bu değerleri dondurulmuş literal değerlerle karşılaştırır.
- **M9 ileri defteri** (`marl/forward_m9.py`):
  - ön kaydın 91 stratejisi (48 üye, 12 topluluk, 3 sabit portföy, 24 yumuşatılmış, 4 kural), okuma betiğinin
    listesiyle aynı sırada;
  - panel, M8'in kesinleşmiş ileri panelidir; ikinci bir çekim yapılmaz;
  - ürün portföyü (1. grup topluluğu, tam sayı lot) araştırma deposuna yazılmaz;
  - günlük kayıt okuma betiğinin beklediği alanları taşır: seans sayısı, yeni günler ve defter çekirdeğinin SHA'sı
    (satır sonundan bağımsız).
- **Hata yalıtımı.** Günlük iş önce M8'i koşar ve M8 günlüğüne yazar. Ardından aynı kilit ve tek yazar denetimi altında
  sonraki nesiller kendi `try` bloklarında koşar.
  - M9'un çökmesi ya da modülünün yüklenememesi M8'in ilerlemesini ve günlük kaydını değiştirmez.
  - Hata raporda nesil adıyla görünür; pano servisi M9 uyarılarını ortak listeye ekler.
  - M9 arşivi yoksa ilk yürütme gününden önce "başlamadı" ve uyarı, sonra "hata" döner; M8 etkilenmez.
- **M8 bayt eşliği.** D2 öncesi `forward_job` (68dee10, main) ile yenisi, aynı girdide 6 gün boyunca bayt bayt aynı
  defter dosyalarını ve aynı M8 günlük kaydını üretir. Bu, M9 normal koşarken de çökerken de geçerlidir.
- **Okuma sözleşmesi.** Test, sentetik bir M9 deposunda okuma betiğinin bütünlük denetimlerini koşar. Hepsi geçer;
  eksik satır, değiştirilmiş meta ve eksik pencere yakalanır.
- **Bulgu ve düzeltme.** İlk regresyon koşusunda M8 testi günlük işi geçici bir kökte çalıştırırken M9 gerçek yola iki
  "başlamadı" satırı yazdı. Yalnız bu makinedeydi; silindi.
  - Düzeltme: ileri kök yönlendirilmişse günlük iş sonraki nesilleri atlar.
  - Test bunu ve test boyunca gerçek M9 deposunun oluşmadığını denetler.
- **Testler:**

  | Test | Sonuç |
  |---|---|
  | `test_marl_forward_m9` (yeni) | 6/6 |
  | `test_marl_forward_job` | 6/6 |
  | `test_marl_forward_api` | 6/6 |
  | `test_marl_sim_ledger` | 5/5 |
  | `test_marl_sim_book` | 7/7 |
  | `test_marl_frozen` | 4/4 |
  | `test_api_contract` | 4/4 |

- **Okuma betiği öz-test kaydı 18/18** (`measurements/phase12-f5/reader_selftest.json`; commit a83d319, temiz ağaç).
  Kayıt izlenen yola doğrudan yazılırsa köken "kirli" görünür, çünkü öz-test dosyayı kökeni hesaplamadan önce açıyor.
  Kayıt bu yüzden geçici dizine yazılıp kopyalandı. Nihai okuma kökeni dosyayı açmadan önce hesaplar; etkilenmez.
- **VDS için.** İmaj ön kayıtlı arşiv listesini (`archives.json`) içerir (`.dockerignore` beyaz listesi). İlk yürütme
  gününden (2027-01-04) önce iki adım gerekir, ikisi de kullanıcının:
  - M9 arşivleri (`data/marl/frozen/m9`, `data/marl/frozen/m8-2026-final`) VDS'e kopyalanır;
  - yeni imaj dağıtılır.
- **Kalan (D2'nin ikinci yarısı): ikinci simülasyon görünümü.**
  - M9 defteri panoda günlük görünür (ön kayıt §9, pano ara görünümü).
  - M8-son-nokta karşılaştırmaları (K1-M8, K2) M8'in ileri okumasından önce üretilmez (ön kayıt §4, Fable G-F K3).
  - Nesil karşılaştırması yapılmaz.
  - Paket görünümle kapanınca sürüm 2.32.0 olur.

#### 9.2.11 F6 yerel eşlik: dondurulmuş M9 politikaları ↔ eğitim yığını (S2) ve VDS referansı (2026-12-17)

- **Ne ölçüldü.** M9'un 48 üye politikası (m9 arşivi 36, m8-2026-final 12) iki yoldan çalıştırıldı:
  - defterin kullandığı sade ileri geçiş (`FrozenPolicy`, ana ortam);
  - eğitim yığını (BenchMARL `load_policy`, deterministik; venv-marl).
- **Gözlemler** defterin üretim yolundan geldi: her üyenin kendi defter gidişi, tam nakitle başlar.
  - Karar satırları 2026-11-02..11-09. Bu satırlar M9 için eğitim verisidir, hiçbir test penceresinde ve ileri veride
    değildir.
  - Ayrıca 256 tohumlu rastgele gözlem (doygunluk yoklaması).
  - Başarım hesaplanmadı ve yazılmadı.
- **Sonuç: 48/48 geçti, fark tam 0.** Loc ve eylem, gidiş ve rastgele gözlemlerde bit-eş
  (`measurements/phase12-f6/s2_local.json`; betikler commit 6f0398a, temiz ağaç, ilk koşuyla birebir aynı). Ölçüt
  S2: ≤ 1e-6 (Faz 11 §3 S2).
- **VDS referansı** (`measurements/phase12-f6/vds_ref.json`, 150 KB): bu makinedeki sade ileri geçiş çıktıları
  (float32) ve 91 stratejili defterin pencere serileri. VDS kipi önce arşiv ve panel SHA'larını denetler, sonra aynı
  girdiden aynı gidişi kurup karşılaştırır.

  | Sınama (bu makinede) | S2 | Defter | Çıkış |
  |---|---|---|---|
  | Referansın kendisi | geçti, fark 0, 48/48 bit-eş | 91/91 bit-eş | 0 |
  | Bir loc değerine +2e-6 | kaldı | bit-eş | 1 |
  | Bir R değerine +1e-17 | geçti | fark var (90/91) | 0 |

- **Kullanıcı adımı (VDS, ilk yürütme gününden önce):** arşivlerin kopyası, D2'yi içeren sürümün dağıtımı,
  `m9_f6_parity.py vds` (`docs/deployment/ci-cd.md` §4).
  - Kabul: S2 geçti.
  - Defter bit-eşliği bilgi olarak beyan edilir. M8 devrinde dikkatli iki kolda float32 son basamak farkı vardı
    (Faz 11 §3.10); M9 üyelerinin hepsi iletişimsiz MLP, M8'de bit-eş çıkan mimari.
- İş parçacığı sayısı üretimdeki gibi sabitlenmedi (günlük iş sabitlemiyor); kullanılan değer sonuç dosyasına yazılır.

#### 9.2.12 D2 ikinci simülasyon görünümü; D2 paketi kapandı (2026-12-17, sürüm 2.32.0)

- **Veri katmanı** (`marl/forward_views.py`, M9 bölümü):
  - `m9_view`: 12 strateji anahtarı sabit sırada: topluluk, tek eğitim, yumuşatılmış, sabit portföy, eğitimsiz
    topluluk ve tek politika, kontrol topluluğu ve tek eğitim (M9-boş), 4 kural. Gruplarda üyelerin ortalaması ± std
    (topluluk ve sabit portföy 3 grup, tek eğitimler 12 tohum).
  - `m9_product`: seçilen stratejinin tam sayı lotlu defteri ve kesirli araştırma defterine göre farkı. Ön kayıt
    §2: ürün tablosu "araştırma defterinden farklıdır" notunu taşır. İlk yürütme gününden önce yalnız not döner.
  - **M8-son-nokta (m8final)**, M8 ileri okuması (`measurements/phase11-forward/forward_reading.json`) var olana kadar
    görünümde, üründe, seçeneklerde ve API'de yoktur (ön kayıt §4, Fable G-F K3). İncelenebilir strateji: 64.
    İmaj bu okuma dosyasını da içerir (`.dockerignore` beyaz listesi; dosya okumadan önce yok). Liste olmasaydı imaj
    `docs/`'u dışarıda bıraktığı için bu stratejiler VDS'te okumadan sonra da hiç görünmezdi.
  - **Ortak çekirdek:** M8 görünümü ve ürün portföyü M9 ile aynı fonksiyonlardan kurulur (`_view_from`,
    `_product_book`). Yeniden düzenlemeden önce alınan M8 çıktısı, sonrasıyla bayt bayt aynı. Bu çıktı ileri pencereyi
    (bu makinede 2 seans), 2026 test penceresini (207 seans), görünümleri ve iki ürün portföyünü kapsar.
  - **Plandan sapma, beyan:** D2'nin ilk maddesi ("açık bir nesil yapılandırma nesnesi geçirilir") görünüm
    katmanında ortak çekirdekle karşılandı. M8'in görünüm sabitleri (`ARMS`, `CACHE_DIR`, `PANEL_M8`) nesil nesnesine
    taşınmadı. Gerekçe: iki neslin strateji yapısı farklı (kol × 12 tohum ↔ 91 strateji ve gruplar). M8 görünümünün
    bayt eşliği de taşımadan korunuyor. M9 bölümü kendi değerlerini nesil nesnesinden (`generations.M9`) ve M9
    defterinden okur.
- **API** (oturum gerekir, `CurrentUser`):
  - `GET /api/marl/forward/m9/view?keys=` ve `GET /api/marl/forward/m9/product?sid=&capital=`;
  - arşiv yoksa 409; bilinmeyen ya da gizli strateji 422.
  - Durum ucu `generations.m9`'u zaten veriyordu (§9.2.10).
- **Pano:** `/dash/simulation-m9`, "İkinci Simülasyon (M9)" sayfası (`dashboard/pages/simulation_m9.py`; çizim
  fonksiyonları M8 sayfasınınki).
  - **"M9 nedir?" kartı:** dört sade cümle, sayı yok. F3 sonucu nitel; sabit portföy kıyası "betimsel" diye
    işaretli. Ayrıca strateji listesi ve terimler.
  - **İlerleme şeridi:** n / 252 seans, ilk gün, son çalışma (TRT), "Ara görünüm — sonuç değildir" (ön kayıt §9).
  - **Ürün portföyü:** varsayılanı 1. grup topluluğu (K-F4-2). Lot, gün özeti, kâr/zarar ve ağırlıklar gösterilir;
    araştırma defterine göre fark tablo başlığında.
  - **Karşılaştırma tablosu:** sabit sıra; sıralama ve "en iyi" yok; Sharpe 20 seanstan önce "—".
  - Nesil karşılaştırması yok; M8 sayfasına yalnız bağlantı var.
  - İlk yürütme gününden önce sayfa "Henüz ileri veri seansı yok: ilk yürütme günü 4 Ocak 2027" der.
  - Menüde "İkinci simülasyon" maddesi Simülasyon'un altında. Menü düzeni E paketinde değişecek.
  - Strateji adları ve açıklamalar tek yerde: `components/plain.py` (`M9_STRATEGIES`, `M9_EXPLAIN`).
- **Testler:**

  | Test | Sonuç |
  |---|---|
  | `test_marl_forward_m9` | 7/7. Yeni 7. kontrol sentetik M9 deposunda görünümü, ürünü, API işlevlerini ve sayfa çizimini birlikte sınar; ürünün kesirli eşi araştırma defteriyle bit-eş, m8final reddedilir |
  | `test_marl_forward_api` | 6/6. 5. kontrole M9 eklendi: oturumsuz 401, 200, m8final 422; sayfa ve callback zinciri HTTP üzerinden, gerçek boş M9 deposuyla |
  | `test_api_contract` | 4/4. Yeni sayfa taranıyor; kayıtlı şema yenilendi, yalnız durum yanıtına `generations.m9.*` eklendi. M9 uçlarının şeması M8 karşılığından alınıyor (aynı çekirdek; M9 deposu ilk yürütme gününden önce boş) |
  | `test_marl_sim_book`, `test_topbar`, `test_theme_contrast`, `test_dash_props`, `test_guide`, `test_api_async_guard` | 7/7, 43/43, 97/97, 4/4, 9/9, 1/1 |

  - **Bozma denetimi:** dört bozma, ilgili kontrolü kırdı: sayfa başlığı, ürün seçeneği, oturumsuz 401 ve ürün
    değerinde 1e-15 göreli fark.
  - Testler sırasında gerçek M9 deposu oluşmadı.
- **Yapılmadı:** tarayıcıda görsel denetim (bu makinede tarayıcı aracı yok). Denetim raporu §4'ün tarayıcı
  maddeleriyle birlikte laptopta yapılacak.
- **D2 paketi kapandı; sürüm 2.32.0.** İlk yürütme gününden (2027-01-04) önce kullanıcı adımları (değişmedi):
  - D2'yi içeren sürümün main'e birleşmesi ve VDS'e dağıtımı;
  - M9 arşivlerinin kopyası;
  - `m9_f6_parity.py vds` (§9.2.11, `docs/deployment/ci-cd.md` §4).

#### 9.2.13 D2 ve F6'nın ön kayda uygunluk okuması (Fable, 2026-12-17) ve düzeltmeler

- **Hüküm: "şu düzeltmelerle uygun".** Büyük bulgu yok; defter çekirdeğinde (`forward_m9.CODE_FILES`) düzeltme
  gerektiren bulgu yok. Okunan: 8ca2adc; Fable `test_marl_forward_m9`'u koştu (7/7, ağaç temiz kaldı).
  - Başlangıç, ilk karar satırı, ön-başlangıç ("başlamadı", depo yok) ve boşluk doldurma ön kayıt §4 ile birebir.
  - m8final kilidi sağlam, kapalı yönde hata veriyor. M8 okuyucusu dosyayı yalnız 126 seansta ve bir kez yazıyor.
  - Gerçek VDS deposunda okuyucuyu düşürecek bir şey görülmedi: kod başvurusu, LF tanımı ve saat dilimi tutarlı.
- **K1 — VDS'te S2 kalırsa izlenecek yol.** Bu kural F6 VDS koşusundan ÖNCE yazıldı (bu commit). Sonuç görüldükten sonra
  yazılan kural savunulamaz.
  1. İlk yürütme günü değişmez (ön kayıt §4). Defter VDS'te kendiliğinden yürür; F6 sonucu defteri durdurmaz.
  2. Neden aranır: torch sürümü ve derlemesi, iş parçacığı sayısı. Sonuç dosyası üye başına en büyük loc ve eylem
     farkını verir.
  3. Çekirdek dosyalara dokunmayan bir düzeltme yeterliyse uygulanır (ör. iş parçacığı sabitleme, imaj tabanı).
     - İlk yürütme gününden sonraysa M9 deposu ve günlüğü arşivlenir, silinmez.
     - Defter ilk yürütme gününden geriye doldurma kuralıyla (§4) yeniden kurulur.
     - Olay, tarihli bir günlük kaydına yazılır.
  4. Düzeltme bir çekirdek dosyayı değiştirmeyi gerektirirse okuyucunun kod denetimi UYARILI olur. Okuma yalnız adlı
     kabulle yapılır (`--accept-integrity code --event-ref <olay>`) ve beyan edilir.
  5. Fark float32 son basamak düzeyindeyse ve düzeltme gerekmiyorsa defter olduğu gibi sürer (Faz 11 §3.12 emsali).
     S2'nin kaldığı ve farkın büyüklüğü okumada beyan edilir.
- **K2 — VDS F6 sonucunun kaydı.**
  - Komut `--out` ile koşulur: `docker exec rltrading python scripts/marl/m9_f6_parity.py vds --out data/marl/f6/m9_vds.json`.
    Betik dizini kendisi kurar.
  - JSON yerel depoya `measurements/phase12-f6/vds_result.json` olarak alınır, commit'lenir ve yeni bir alt bölümle
    buraya işlenir.
  - "VDS'te S2 geçti" iddiası yalnız bu dosyaya dayanır.
- **K3 — pano tablosu birincil testin istatistiğini M8 okumasından önce veriyor.** Karar kullanıcıda; 20. seanstan
  (~2027-01-29) önce verilmeli.
  - Tablo, topluluğun (3 grup) ve tek eğitimlerin (12 tohum) Sharpe ortalamasını yan yana gösteriyor. Gruplar eşit
    büyüklükte olduğu için ikisinin farkı K1'in T'sidir. Sharpe sütunu 20 seanstan sonra açılıyor.
  - Ön kayıt §9 günlük görünüme izin veriyor. §4 ise ara bakışın içeriğinin (T, üyelerin ortalama Sharpe'ı, devir) M8
    okumasından önce üretilmemesini istiyor.
  - m8final'i gizlemek K1-M8 ile K2'yi kapatıyor, T'yi kapatmıyor. M8 okuması dondurulmuş olduğu için gerçek zarar
    sınırlı.
  - Seçenekler, Fable'ın tercih sırasıyla:
    - (a) M8 okumasına dek tek eğitim satırlarının (`policy/*`, `smooth/*`) Sharpe'ı "—" gösterilir. Yalnız görünüm
      katmanını etkiler; çekirdek SHA değişmez.
    - (b) Tabloya dokunulmaz; okuyucudaki beyan cümlesi güçlendirilir ("T panodan M8 okumasından önce
      hesaplanabilirdi").
  - **Karar K-F12-10 (kullanıcı, 2026-12-17): (a).** Uygulandı:
    - `forward_views.m9_view` tek eğitim satırlarında satırın ve üyelerin Sharpe'ını vermez (`sharpe_hidden`);
    - sayfa nedeni tablo notunda ve sütun başlığının ipucunda yazar;
    - M8 okuma dosyası gelince kendiliğinden açılır;
    - `test_marl_forward_m9` 7. kontrol gizli ve açık hâli sınar; iki bozma (gizlenecek tür listesini boşaltmak, üye
      Sharpe'ını bırakmak) kontrolü kırdı.
- **N1 (yapıldı):** m8final kilidi artık yalnız tam pencereli (`window.n_sessions` = 126) M8 okumasıyla açılıyor. Yok,
  boş, bozuk ya da taslak dosya kilidi açmaz (`forward_views.m8_read`). `test_marl_forward_m9` 7. kontrol altı durumu
  sınıyor.
- **N2 (dağıtımda bakılacak):** M9 işinin yolları çalışma dizinine göreli. Dağıtımdan sonra VDS'te M9 günlüğünün son
  satırında `status: baslamadi` ve `archive` alanı görülmeli; bu, yolların ve arşivin doğrulandığını gösterir.
  `docs/deployment/ci-cd.md` §4'e adım olarak eklendi.
- **N3 (risk):** okuyucu, altı çekirdek dosyanın 252 seans boyunca tek sürüm olmasını ister.
  - Bunların dördü (`accounting`, `weights`, `obs_spec`, `rule_baselines`) M8 yolunda da ortak.
  - 2027-01-04'ten M9 okumasına kadar bu dosyalarda yapılacak her değişiklik, M8 için yapılsa bile, M9 okumasını UYARILI
    yapar.
  - Değişiklik zorunluysa K1'in 4. adımı uygulanır: adlı kabul ve beyan.
- **N4 (okumada):** günlük kaydı yazılamayan bir çalışma, yazdığı günler için kod denetiminde sayılmaz.
  - Sonraki çalışma toplam seans sayısını doğru yazdığı için günlük sayacı denetimi de geçer. Olasılık düşük.
  - Okuma günü betimsel denetim: her pencere günü bir günlük kaydının `new_dates`'inde var mı (`n_writing_runs` ile
    birlikte).
  - Okuyucuya okumadan önce eklenirse gerekçe commit mesajına yazılır (ön kayıt §7).
- **N5:** koşul 2–4'ün commit'leri henüz uzakta değil. Ön kayıt commit zamanını esas alır, ama commit zamanı bir
  beyandır; ilk yürütme gününden önce gönderim dış kanıt verir. Gönderim kullanıcı onayına bağlı.
- **N6:** hata yalıtımı ve tek yazar: bulgu yok.

#### 9.2.14 M9 ileri testi için sunucu hazırlığı tamam (2026-12-17, sürüm 2.32.0)

- **Birleştirme:** PR #76 merge commit ile birleşti (483b7dc; ebeveynler 2d06cf7 ve 7900b5e). `m9-prereg-v1` ve ön
  kaydın koşul commit'leri main'de aynı kimlikle duruyor; §9.2.13 N5 kapandı (gönderim ve birleştirme ilk yürütme
  gününden önce).
- **`docs/deployment/ci-cd.md` §4 adımları** (hepsi 2026-12-17; arşiv kopyası ve etiket kullanıcının sözüyle):
  1. **Arşivler:** `data/marl/frozen/m9` (36 politika) ve `m8-2026-final` (12) sunucuya kopyalandı.
     - 194 dosya, dosya başına SHA listesiyle bayt-eş; sahibi uid 10001.
     - Var olan `m8-2026` ve `m8-source` klasörlerine dokunulmadı; üstüne yazmayı reddeden açma kullanıldı.
  2. **Dağıtım:** `v2.32.0` etiketi gönderildi, `deploy.yml` dağıttı ("dagitildi: v2.32.0"). Sağlık ucu 2.32.0
     veriyor; önceki sürüm v2.31.3.
  3. **F6 sunucu eşliği (S2): geçti.** Kayıt `measurements/phase12-f6/vds_result.json` (K2; "VDS'te S2 geçti" iddiası
     yalnız bu dosyaya dayanır).
     - 48/48 üye politikada loc ve eylem farkı 0, yani bit-eş. Gözlemler 48/48 aynı. İmaj commit'i 483b7dc, süre 6 sn.
     - K1'in yoluna gerek kalmadı.
     - Bilgi (S2 dışı): 91 stratejili defterin pencere serilerinde 46/91 strateji bit-eş. Kalanlarda fark yalnız son
       basamakta: R ve X için en çok 4,4e-16, değer için 5,8e-11, devir için 2,2e-16.
     - Politika çıktıları ve gözlemler aynı olduğuna göre fark, iki platformun kayan nokta yolundan geliyor:
       sunucuda Linux, Python 3.13, torch 2.9 (CPU); referansta Windows, Python 3.12, torch 2.6; numpy ikisinde 2.2.6.
       M8 devrinde benzeri beyan edilmişti (Faz 11 §3.12).
     - Defterin tek yazarı sunucu ve okuma sunucu defterinden yapılır; bu fark okumayı değiştirmez. Okumada bilgi
       olarak yazılır.
  4. **Yol ve arşiv denetimi (§9.2.13 N2):** açılış işinde (2026-12-17 23:26 TRT) M9 günlüğü `status: baslamadi`.
     - `archive` alanındaki iki manifest SHA'sı yerel doğrulamayla aynı; `start_date` 2027-01-04.
     - Depo kurulmadı, yalnız `log.jsonl` var.
     - M8 aynı çalışmada `degisiklik_yok` döndü: 19 seans, marj kapsamı ufku 2027-01-14.
- **Düzeltme:** v2.31.3, 2026-12-16'da etiket gönderilince otomatik dağıtılmıştı (dağıtım işi "dagitildi: v2.31.3").
  §5 takvimindeki "≤ 21.12 v2.31.3 dağıtımı" maddesi o gün yapılmış oldu.
  - Sürüm etiketi göndermek dağıtımı başlatır; `production` ortamında onay kapısı yok.
- **Sıradaki:** 2027-01-04 ilk yürütme günü; günlük iş kendiliğinden başlar.
  - §9.2.13 N3 geçerli: altı çekirdek dosya bu tarihten M9 okumasına kadar değişmemeli.
  - Ocak marj denetiminin yeni sürümü (2027-01-08..14) çekirdek dosyalara dokunmaz.

#### 9.2.15 B3 yolculuk tasarımı v0.3; Fable G-B geçti (2026-12-18)

- **Belge:** [phase-12-b3-journey.md](phase-12-b3-journey.md) v0.3 (taslak; uygulama B4 onayından sonra).
  - Standart kullanıcı: Başla → Stratejiler (nesil başına bir blok: bir öğrenen strateji ve dört kural, sabit sıra) →
    portföy başlat (strateji, sermaye, başlangıç) → Portföylerim (nesle göre gruplu).
  - Araştırmacı: Araştırma bölümü (İleri test M8 / M9, Nesiller, Deneyler, Veri, İşler) ve Yönetim.
  - Tek rota tablosu: menü, arama, kırıntı, sıradaki adım ve sayfa koruması aynı kaynaktan.
- **Ölçüm:** `measurements/phase12-b3/` (envanter commit dc0dd98; sınıflama `scripts/audit/b3_route_classes.py`).
  - 90 uçtan 54'ü kalkar, 36'sı kalır; yeni tasarımın `trading/health` kararıyla 55 / 35.
  - Arşivden sonra `RequireWriter` taşıyan tek uç veri güncellemesi; araştırmacıya geçer.
- **Bulgu (B2a):** M9'un iki ileri test ucu (`forward/m9/view`, `forward/m9/product`) her girişli hesaba açık ve tek
  eğitim üyelerinin günlük serisini veriyor; K-F12-10'un gizlemesi yalnız tablo sütununda.
  - Seri 2027-01-04'te birikmeye başlıyor.
  - Öneri (belge karar 8): ayrı küçük bir PR ve dağıtımla o günden önce araştırmacıya alınır.
- **K-F12-5 ile ilişki:** MARL eğitim paneli Veri sayfasının dosyasından kuruluyor (`prepare_panel_m2.py:61`); U14,
  U15 ve U19 SB3'e özgü değil.
  - Öneri: Veri sayfası Araştırma'da kalır.
  - Karar 1a: U14, U15, U19 şimdi. Karar 1b: D5, D6 iş bilgisayarındaki eşlemeden sonra.
  - Tahmin ve Akademik sayfaları arşive önerildi (karar 2, 3).
- **G-B (Fable):**
  - v0.1 KOŞULLU GEÇTİ: 3 BÜYÜK ve 1 KÜÇÜK koşul, 4 KÜÇÜK bulgu, 2 öneri; v0.2'de işlendi.
  - İkinci okuma GEÇTİ; dört küçük not v0.3'te işlendi.
  - Ayrıntı belge §11; maliyet `review-panel.md`.
- **Bekleyen (B4, kullanıcı):** belge §9'daki sekiz karar. Kaldırma listesi onaysız uygulanmaz. Fable'a göre açıkça
  sunulacaklar:
  - karar 4'ün beyan edilen sapması (tohum kuralı ileri test başladıktan sonra yazıldı);
  - karar 5'in plan güncellemesi (kabul edilirse yeni tarihli alt bölüm; §4 D1 satırı silinmez);
  - karar 8'in son tarihi: 2027-01-04.
- **Sıradaki:** B4 → B2a (2027-01-04'ten önce) → C0 → B2 → C1 → C2 → D1 tasarımı → E → güvenlik paketi → G.

#### 9.2.16 B4: B3 tasarımı onaylandı (2026-12-18)

- **Karar:** kullanıcı B3 belgesinin §9'undaki sekiz kararın hepsini önerildiği gibi kabul etti. Belge v1.0
  ([phase-12-b3-journey.md](phase-12-b3-journey.md)). Fable'ın açıkça sunulmasını istediği üç karar (4, 5, 8) ayrı
  sorular olarak soruldu.
  - Karar 1a → **K-F12-12:** Veri sayfası Araştırma'da kalır; U14, U15, U19 (= D4) C'de düzeltilir. K-F12-5'i
    yalnız bu üç madde için geri açar: MARL eğitim paneli aynı dosyadan kurulur (`prepare_panel_m2.py:61`).
  - Karar 1b: D5 ve D6 iş bilgisayarındaki eşlemeden sonra; yalnız MARL veri yolunu etkileyenler C'ye girer.
  - Karar 2 ve 3: Tahmin ve Akademik sayfaları arşive; kod ve golden test kalır.
  - Karar 4 → **K-F12-13:** M8 vitrin stratejisi `M-none` tohum 201, yanında işlem görmeyen "12 eğitimin
    ortalaması" çizgisi. Tohum kuralı ileri test başladıktan sonra yazıldı; sapma beyan edilir.
  - Karar 5 → **K-F12-11:** geçmiş başlangıç günü v1'de yok. §4 D1 satırı silinmedi, bu kararla güncellendi.
  - Karar 6: standart kullanıcıda bildirim zili kalkar.
  - Karar 7: araştırma sayfalarının adresleri korunur (`/dash/simulation`, `/dash/simulation-m9`, `/dash/data`).
  - Karar 8: B2a ayrı küçük bir PR ve dağıtımla 2027-01-04'ten önce.
- Kaldırma listesi (belge §6) artık onaylı. Uygulama belge §8 sırasıyla, her adım kendi PR'ında.
- **Sıradaki:** B2a (2027-01-04'ten önce) → C0 → B2 → C1 → C2 → D1 tasarımı → E → güvenlik paketi → G.

#### 9.2.17 B2a: M9 ileri test uçları ve sayfası araştırmacıya (2026-12-18, 2.33.0)

- **Neden:** B3 bulgusu (§9.2.15) ve karar 8 (§9.2.16). M9'un iki ileri test ucu her girişli hesaba tek eğitim
  üyelerinin günlük serisini veriyordu; K-F12-10'un tabloda gizlediği tek eğitim Sharpe'ı bu seriden
  hesaplanabiliyordu. Seri 2027-01-04'te birikmeye başlıyor.
- **Değişiklik** (yalnız yetki; defter çekirdeğine dokunulmadı):
  - `/api/marl/forward/m9/view` ve `/api/marl/forward/m9/product`: `CurrentUser` → `RequireAdmin`.
  - Menü maddesinde `admin_only` işareti. Kenar çubuğu ve arama `sidebar.visible_groups()`, sayfa koruması
    `sidebar.ADMIN_ONLY_ROUTES` üzerinden aynı işaretten okur (B3 tek rota tablosuna ilk adım). `/users` koruması da
    bu kümeye taşındı; davranışı aynı.
  - `/api/marl/forward/status` herkese açık kalır; M9 durumunda getiri ya da Sharpe alanı yok.
- **Kanıt:**
  - `test_marl_forward_api` 6/6. viewer ve user için iki uç ve bir tek eğitim üyesi 403, sayfa "Yetkisiz erişim",
    menüde ve aramada madde yok. admin için 200, menüde madde var, sayfa ve callback zinciri çalışıyor. Durum
    yanıtında M9 alan kümesi birebir sabit.
  - Üç bozma denemesinin her biri testi kırdı (5/6): ucu `CurrentUser`'a geri almak, menü işaretini kaldırmak, M9
    durumuna Sharpe alanı eklemek.
  - Çevre testleri yeşil: `test_topbar` 43, `test_guide` 9, `test_marl_forward_m9` 7, `test_api_contract` 4,
    `test_auth` 29, `test_workspace_isolation` 20, `test_account_profile` 84, `test_dash_props` 4,
    `test_marl_sim_book` 7.
  - §2 eşlik kapısı (1), yerel: `handover_parity.py` `bit_es`, en büyük fark 0 (yerel aynada 2 seans;
    `measurements/phase12-b2a/handover_parity_local.json`). Kapının (3). maddesi uygulanmaz: ortak ileri koda
    dokunulmadı.
- **Kalan (kullanıcı onayıyla, 2027-01-04'ten önce):** #77 → #78 → bu PR birleşir; `v2.33.0` etiketi dağıtımı
  başlatır; §2 eşlik kapısı (2) VDS'te dağıtımdan önce ve sonra.
- **Sıradaki:** C0 → B2 → C1 → C2 → D1 tasarımı → E → güvenlik paketi → G.

#### 9.2.18 B2a dağıtıldı (v2.33.0); §2 eşlik kapısı sunucuda (2026-12-18)

- **Birleştirme ve dağıtım** (kullanıcı onayıyla): #77, #78 ve #79 sırayla main'e birleşti (merge commit 20a5618,
  040fdd6, b3420a8). `v2.33.0` etiketi tek başına gönderildi, dağıtım işi başarılı. Sağlık ucu 2.33.0. Sunucudaki
  kodda iki M9 ucu `RequireAdmin` ve menü işareti var; oturumsuz `m9/view` 401.
- **§2 eşlik kapısı (2), sunucuda dağıtımdan önce ve sonra:**
  - Sunucunun baştan kurduğu M8 defteri iki sürümde (483b7dc → b3420a8) bayt bayt aynı: satır ve durum SHA-256
    özetleri birebir, kol bazında fark tablosu aynı (`scripts/audit/b2a_parity_breakdown.py`;
    `measurements/phase12-b2a/vds_breakdown_before.json`, `vds_breakdown_after.json`). Yeni kod M8 defterini
    değiştirmedi.
  - `handover_parity.py` iki ölçümde de `fark_var`, en büyük fark 1,29e-3 TL, 19 seans
    (`handover_parity_vds_before.json`, `handover_parity_vds_after.json`). Bu, Faz 11 §3.12'deki beyanlı devrin farkı.
- **Farkın dökümü** (diskteki defter ile sunucunun baştan kurduğu defter; 1.444 satır):
  - M-gat ve M-self: her biri 228 satır (12 tohum × 19 seans), 2026-11-23'ten. Değer farkı ≤ 1,29e-3 TL ve
    ≤ 7,7e-4 TL (100.000 TL'de ~1e-8 göreli), `R` ≤ 6,6e-9.
  - 64 bitlik sayının son basamağı düzeyinde: M-none 17 satır (2026-11-25'ten; `R` ≤ 1,1e-16, değer ≤ 1,5e-11 TL),
    S-esm 1 satır (devir ≤ 5,6e-17), `rule/hrp` 19 ve `rule/minvar` 18 satır (değer ≤ 1,2e-10 TL).
- **Farkın kaynağı doğrulandı:** devirde yerelde yazılan son günün (2026-11-24) durumları, sunucunun aynı gün için
  kurduğu durumlardan farklı (`scripts/audit/b2a_state_1124.py`, `measurements/phase12-b2a/state_1124_compare.json`).
  - M-gat ve M-self: ağırlık ~1e-7, değer ≤ 3,9e-4 TL.
  - M-none 12 politikadan 4'ünde ağırlık ≤ 6,9e-18; S-agr, S-esm ve boş kol ≤ 2,8e-17; kurallar ≤ 7,9e-16.
  - Sunucu defteri bu durumdan devam ettiği için farklar sonraki satırlara taşınıyor. Faz 11 §3.12'deki "M-none ...
    bit-eş" devir anındaki satırlar içindi; durum dosyasında son basamak farkı o gün de vardı.
- **M8 ileri okuması için kayıt** (M8 belgeleri değişmez): beyan edilen ortam farkı yalnız dikkatli iki kolda değil;
  M-none ve kural portföylerinde de 64 bit son basamak düzeyinde var (değerde ≤ 1,2e-10 TL).
- **Sıradaki:** C0 → B2 → C1 → C2 → D1 tasarımı → E → güvenlik paketi → G. M9 ilk yürütme günü 2027-01-04.

#### 9.2.19 C0 ve sıra değişikliği (2026-12-19, 2.34.0)

- **Sıra (K-F12-14, kullanıcı onayı):** C0 → C2 + P8 → B2 → C1 → D1 tasarımı → E → güvenlik paketi → G. S1 ve P8'in metni
  iş bilgisayarındaki yerel belgeden alındı ve ikisi de `main`'de kod okumasıyla doğrulandı.
- **S1** ([scripts/create_admin.py](../../scripts/create_admin.py)): parola sıfırlama artık yalnız parolayı değiştirir.
  - Rol yalnız `--role` açıkça yazılırsa değişir ve eski/yeni değerle ayrı denetim kaydı (`user.update`) yazılır. Yeni
    hesapta varsayılan rol aynı (admin).
  - Sıfırlama hesabın açık oturumlarını kapatır (panodaki sıfırlamayla aynı davranış).
  - `--reset-password` kayıtlı olmayan bir e-posta için hesap açmaz, hata verir (S1 metninde yoktu, düzeltirken görüldü).
  - Kanıt: `test_auth` 36/36; aynı test eski betikle 31/36 (beş yeni kontrol kırılıyor).
- **U2** ([scripts/check_install.py](../../scripts/check_install.py)): tek komut, hiçbir şey kurmaz. Bu ortam ↔
  `requirements.txt`, varsa `venv-marl` ↔ `requirements-marl.txt`, ardından kritik modüllerin gerçekten açılması. Eksik
  paket ve açılmayan modül hata (çıkış kodu 1), sürüm farkı uyarı.
  - Bu makinede: `venv` 90/97 uyumlu, 28 kritik modül açılıyor, 0 hata, 7 uyarı; `venv-marl` 6/6.
  - Düzeltme: §9.2'deki "`nvidia-ml-py` kodda içe aktarılmıyor" taraması `hyperparameter_optimization/`'ı kapsamıyordu.
    `monitor_resources.py` (elle koşulan izleme aracı) onu `try` içinde kullanıyor; sonuç değişmiyor, eksikliği engellemiyor.
  - Kanıt: `test_check_install` 7/7 (U2'deki beş eksik paket senaryosu dahil).
- **Sıradaki:** C2 + P8 (2027-01-04'ten önce birleşir).

#### 9.2.20 C2 + P8: ortak piyasa verisinin güncelleme yolu (2026-12-19, 2.35.0)

- **Kök neden:** U14, U15, U19, E6 ve P8 aynı eksikten geliyordu: ortak panel dosyasına yazan hiçbir yol, dosyadaki veriyi
  azaltıp azaltmadığına bakmıyordu. Düzeltirken aynı kökten iki yol daha bulundu:
  - tahmin öncesi tazeleme tek hisseyi güncelleyip dosyanın son gününü ilerletiyordu; sonraki toplu güncelleme diğer 29
    hissede boşluk bırakıyordu;
  - indirilemeyen hisse sessizce düşüyor, eksik sonuç önbelleğe girdiği için yeniden denemede de eksik kalıyordu.
- **Kurallar** ([data/panel_update.py](../../data/panel_update.py), saf işlevler):
  1. `save_data` iki ortak dosyayı daraltan yazmayı reddeder (betikler, testler ve eğitim rotası dahil: U14); yazma atomik.
  2. Artımlı güncelleme hisse bazında (U19). Dosyada olmayan hisse panelin başından çekilir.
     **Fiyat tabanı (D5):** çekim dosyayla birkaç seans örtüşür; örtüşen kapanışlar farklıysa kaynak temettü ya da bölünme
     için geçmişi yeniden ölçeklemiştir ve o hissenin serisi baştan iner. Yeni seri eksikse karışık satır yazılmaz.
  3. Tam indirme istenmeyen, çekilemeyen ya da kısa gelen hissenin eski serisini korur ve nedeniyle raporlar. Başlangıç
     2012-01-01'den ve dosyadakinden geç olamaz (U15, E6); "En eski" düğmesi yalnız altın ve dövizi anlatır.
- **K-F12-12 eşlemesi (D5, D6):** iki bulgunun metni iş bilgisayarından alındı. D5 bu işlevde ve MARL panelini etkiliyor:
  bu pakette düzeltildi. D6 (altın artımlı çekimi) MARL veri yolunda değil, kapsam dışı kalır.
- **Yetki (P8):** `POST /api/trading/data/update` `RequireAdmin` (B3 belgesi §8 C0–B2 sırasındaki "veri güncellemesinin
  araştırmacıya geçmesi"nin öne alınan parçası; rol tablosunun kalanı B2'de). Evren dışı hisse 422. Sayfada düğmeler yalnız
  araştırmacıya etkin. Ret nedeni artık görünüyor (U23 b).
- **"RL/MARL için hazır mı?" denetimi:** 30 hisse tam mı, 2013-06'dan önce başlıyor mu, aynı gün bitiyor mu, uzun boşluk var
  mı, fiyat denetimi geçiyor mu (`prepare_rl_panel`). Veri sayfasında ve `/data/status`'ta. Bugünkü panel hazır; tek uyarı
  PGSUS'un bilinen 36 seansı (2013-06/07).
- **"Güncelleme tamamlandı" yalnız eksiksizse yazılır;** gelmeyen, geride kalan ve eskisi korunan hisseler adıyla listelenir.
- **Kanıt:**
  - `test_panel_update` 31/31. Altı bozma denemesinin (tek başlangıç tarihi, koruma kapalı, eski yetki, eksik sonucu önbelleğe
    alma, birleştirmesiz tam indirme, taban denetimi kapalı) altısı da testi kırdı.
  - D5 gerçek veride (2026-11-09'da biten panelin kopyası ↔ 2026-12-19 çekimi): 30 hissenin 5'inde taban değişmiş (ASELS, BIMAS,
    FROTO, MGROS, TCELL; kayma 0,0013–0,049; diğer 25'inde fark ≤ 5,5e-8, eşik 1e-5). Eski yol TCELL'in ilk yeni gün getirisini
    %6,1 yerine %0,9 yazardı. Yeni yolla 2026-11 sonrası günlük getiriler kaynakla ≤ 4,4e-16 farkla aynı (1.050 hücre).
  - Gerçek kaynak (yfinance, 2026-12-19, geçici dizin): "son 5 yıl" seçiliyken 30/30 hisse 2012-01-01'den indi, 114.140
    satır, en geç başlayan ODAS 2013-05-21, hepsi 2026-12-18'de bitiyor, hazırlık denetimi geçti (denetim raporu §3'teki
    açık soru).
  - **B3 belgesi §5.2 bekçisi:** `test_marl_forward_panel` 7/7, 1. kontrol atlanmadan: "sıfır ileri satır: panel_m8 ile
    bit-eş (3364 satır, 10 dizi, rf dahil)". §2 eşlik kapısı yerel: `handover_parity` `bit_es`, en büyük fark 0
    (`measurements/phase12-c2/handover_parity_local.json`). `load_data`, `prepare_rl_panel` ve `with_adx` değişmedi.
- **Kalan (kullanıcı onayıyla, 2027-01-04'ten önce):** PR'lar birleşir, sürüm etiketi dağıtır, §2 eşlik kapısı (2) VDS'te
  dağıtımdan önce ve sonra.
- **Dağıtımdan sonra bir kez "Yeniden İndir (tam)":** taban denetimi yalnız örtüşen son günlere bakar; sunucudaki dosyada eski
  güncellemelerden kalmış karışık taban varsa onu yalnız tam indirme temizler (M8 ve M9 bu dosyayı okumaz).
- **Gözlem, düzeltilmedi (planda yok):** makro kaynağı "Güncelle"de de seçilen/varsayılan başlangıçtan baştan yazılıyor;
  tüketicisi arşivlenecek tahmin hattı.
- **Sıradaki:** B2 → C1 → D1 tasarımı → E → güvenlik paketi → G.

#### 9.2.21 C0 ve C2 dağıtıldı (v2.35.0); §2 eşlik kapısı sunucuda (2026-12-19)

- **Birleştirme ve dağıtım** (kullanıcı onayıyla): #82 ve #83 sırayla main'e birleşti (merge commit 5363522, f532c4e).
  Birleşmiş ağaç, CI'ın ve yerel testlerin koştuğu ağaçla aynı. `v2.35.0` etiketi dağıttı (2.34.0 ara sürümdür, etiketi
  yok). Sağlık ucu 2.35.0; oturumsuz `POST /api/trading/data/update` 401.
- **§2 eşlik kapısı (2), sunucuda dağıtımdan önce ve sonra:** sunucunun baştan kurduğu M8 defteri iki sürümde
  (b3420a8 → f532c4e) birebir aynı: satır ve durum SHA-256 özetleri ile kol bazında fark tablosu eşit (1.520 satır, 20
  seans, son gün 2026-12-18; `measurements/phase12-c2/vds_breakdown_before.json`, `vds_breakdown_after.json`).
  `handover_parity.py` iki ölçümde de `fark_var`, en büyük fark 1,29e-3 TL: §9.2.18'de dökümü verilen devir farkı,
  büyümedi (`handover_parity_vds_before.json`, `handover_parity_vds_after.json`).
- **§9.2.20'ye düzeltme:** sunucudaki `data/bist` boş; ortak panel orada hiç indirilmemiş. Temizlenecek karışık fiyat tabanı
  yok, "Yeniden İndir (tam)" sunucuda ilk indirmedir ve 2027-01-04'e bağlı değildir. M8 ve M9 bu dosyayı okumaz. Hazırlık
  denetimi bu durumu "hazır değil: dosya yok" diye bildiriyor.
- **2027-01-04 koşulu karşılandı:** C2'nin `data/` değişiklikleri ilk yürütme gününden önce birleşti ve dağıtıldı.
- **Sıradaki:** B2 → C1 → D1 tasarımı → E → güvenlik paketi → G.

#### 9.2.22 B2: iki rol, tek rota tablosu, strateji vitrini ucu (2026-12-19, 2.36.0)

Tasarım: [B3 belgesi](phase-12-b3-journey.md) §2; kararlar K-F12-2, K-F12-6, B3 karar 6.

- **Roller:** saklanan değerler aynı (`admin` = araştırmacı, `user` = standart kullanıcı), şema değişmedi. `viewer` kalktı:
  sunucu açılışında `user` olur, oturumları kapanır, denetim kaydı yazılır. Rol değişimi de hesabın oturumlarını kapatır.
- **API:** araştırma yönlendiricileri (`trading`, `hyperopt`, `prediction`, `config`, `items`) rolü kayıt anında alır; yeni uç
  kapalı başlar, websocket dahil. `RequireWriter` kalktı. `forward/status` araştırmacıya geçti.
  Standart kullanıcıya açık 9 uç var: hesabının 6 ucu, vitrin ve M8'in iki görünüm ucu.
- **Rota tablosu** ([dashboard/routes.py](../../dashboard/routes.py)): yol, etiket, menü grubu, rol, sıradaki adım. Sayfa
  koruması, menü, arama, kırıntı ve sıradaki adım tek yerden (U5). Menünün yeniden düzeni E'de.
- **Standart kullanıcı bugün ne görür:** ana sayfa, M8 simülasyonu, Rehber, Hesabım. Ana sayfada iş ve marj ayrıntısı yerine
  güncellik; eski modeller bölümü ve bildirim zili yok.
- **Strateji vitrini ucu** `GET /api/marl/catalog` ([forward_catalog.py](../../marl/forward_catalog.py); B3 §3.1): nesil başına
  bir öğrenen strateji ve dört kural, sabit sırada. Yükte defter kimliği, tohum, kol ya da üye anahtarı yok. 20 seanstan
  önce Sharpe yok. Güncellik tek alan: uyarısız biten son çalışma; hafta içi bir gün gecikme "gecikti", fazlası "durdu".
- **Kanıt:**
  - `test_roles` 19/19: 80 uç tek tek istenir, açık olanlar listeyle birebir. Altı bozma denemesinin altısı testi kırdı.
    "Yükte defter kimliği" bozması ilk turda kaçtı: dondurulmuş arşivi olmayan kopyada liste boştu. Kontrol artık yapay
    seriyle de koşuyor.
  - Gerçek sunucuda iki rolle altı sayfa açıldı: HTTP hatası ve tarayıcı konsol hatası yok.
  - Defter kodu değişmedi. `test_marl_forward_panel` 7/7, 1. kontrol atlanmadan; `handover_parity` `bit_es`, en büyük fark 0
    (`measurements/phase12-b2/handover_parity_local.json`).
- **D1'e kalan (tasarımdaki gibi):** M8'in `forward/view` ve `forward/product` uçları vitrin sayfası gelene kadar açık;
  portföy sahibi bağımlılığı portföy uçlarıyla gelir (bugün kullananı yok); `user` çalışma alanlarının göçü D1 betiğinde.
- **Etki:** var olan `user` hesapları eğitim, tahmin, HPO, veri, model ve günlük karar sayfalarını artık açamaz. Dosyaları
  diskte durur. Bu işleri yapması gereken hesaba araştırmacı rolü verilir.
- **Kalan (kullanıcı onayıyla):** birleştirme, `v2.36.0` dağıtımı, §2 eşlik kapısı (2) sunucuda önce ve sonra.
- **Sıradaki:** C1 → D1 tasarımı → E → güvenlik paketi → G.

#### 9.2.23 B2 dağıtıldı (v2.36.0); §2 eşlik kapısı sunucuda (2026-12-19)

- Kullanıcı onayıyla #85 birleşti (a705dfe; birleşmiş ağaç test edilen ağaçla aynı), `v2.36.0` etiketi dağıttı. Sağlık ucu
  2.36.0; oturumsuz uçlar 401, `/dash/` girişe yönleniyor, sunucu kaydında hata yok.
- **§2 eşlik kapısı (2):** sunucunun baştan kurduğu M8 defteri dağıtımdan önce ve sonra birebir aynı (1.520 satır, 20 seans,
  son gün 2026-12-18). `handover_parity.py` iki ölçümde de en büyük fark 1,29e-3 TL: §9.2.18'deki bilinen devir farkı
  (`measurements/phase12-b2/handover_parity_vds_*.json`, `vds_breakdown_*.json`).
- `viewer` göçü sunucuda boş çalıştı: öyle bir hesap yoktu.

#### 9.2.24 C1: iletim katmanı, hata ile boş sonuç artık ayrı (2026-12-19, 2.37.0)

Tasarım: [B3 belgesi](phase-12-b3-journey.md) §5.3, §8 adım 3; denetim raporu §3 (U25).

- **Tipli sonuç (U25):** kalan sayfaların 24 API işlevi `Result` döndürür: başarılıysa `data`, değilse ekranda gösterilecek
  `reason` (sunucunun gerekçesi; yoksa hatanın türü). `Result`'ın doğruluk değeri yoktur: `r or {}` ve `if not r` hata verir,
  başarısız sonucun verisi okunamaz. Denetim `__bool__ = ok` önermişti; o biçim eski kalıbı (`or {}`) sessizce çalıştırmaya
  devam ederdi.
- **Zaman aşımı gerçek (U33 = P7):** süre dolunca çağrı bırakılır ve sayfa bunu söyler. Denetimin önerdiği
  `asyncio.wait_for` senkron bir ucu kesemediği için çağrı ayrı iş parçacığında koşar. İş sunucuda sürebilir, mesaj bunu yazar.
- **Sayfalar:**
  - Hesabım artık "kimlik doğrulama kapalı" demez; ana sayfa rozeti Türkçe (U7).
  - Günlük işin durumu okunamayınca "M8 arşivi yok" yerine uyarı çıkar (U39), simülasyon penceresi değişmez (U8), tek
    başarısız okuma yoklamayı kapatmaz.
  - Aktif/pasif düğmesi ekranda görülen durumu değiştirir, ikinci okuma yok (U38).
  - Kullanıcılar ve Veri sayfaları tahmin yerine sunucunun gerekçesini gösterir.
- **Oturum bitince (U24):** açık kalan sekmede ilk istek sayfayı yeniler, sunucu girişe yönlendirir, girişten sonra aynı
  sayfaya dönülür (`dashboard/assets/session-guard.js`). Oturum sessizce yenilenirken ilk isteğin düşebildiği durum sürüyor;
  sayfa artık yanlış bilgi yerine "Sayfayı yenileyip tekrar deneyin" diyor. Kök nedeni güvenlik paketinde.
- **404 envanteri (U32):** kalan uçlarda "boş" anlamında 404 yok; 404 yalnız bulunamayan kullanıcı hesabında dönüyor.
- **Kanıt:**
  - `test_transport` 11/11 (~7 sn): her geri çağırma dört hatayla (500, 403, 401, süre aşımı) iki rolde koşulur, 232 koşum.
    Her seferinde neden ekranda, "kayıt yok" gibi geçerli bir durum yok. Sekiz bozma denemesinin sekizi yakalandı.
  - Gerçek tarayıcı, araştırmacı hesabı, altı sayfa: normal hâlde HTTP ve konsol hatası yok; bütün API çağrıları bozukken
    hiçbir sayfa geçerli bir durum göstermiyor. Oturum çerezleri silinince `/login?next=/dash/simulation` açıldı.
  - Mandal: eski yardımcıları kullanan 47 işlevin listesi yalnız kısalabilir. Kalan sayfalarda tipli olmayan iki çağrı var
    (ana sayfanın eski modeller bölümü); E'de arşive gider.
  - Sözleşme testinin çözümleyicisi `Result`'ı izler ve veri sayfasında daha çok okuma görür; `get_data_catalog` kaydı
    C2'nin hazırlık alanıyla tamamlandı.
- **Kapsam dışı:** arşive gidecek altı sayfa (K-F12-5, B3 kararları 2 ve 3) eski yardımcılarla ve süre sınırı olmadan kalır.
  "Süzgeçle elendi" boş durumunun kalan sayfalarda kullananı yok. P4 ve P5'in metni bu makinede yok; tek tek doğrulanmadı.
- **Sıradaki:** D1 tasarımı → E → güvenlik paketi → G.

#### 9.2.25 C1 dağıtıldı (v2.37.0); §2 eşlik kapısı sunucuda (2026-12-19)

- Kullanıcı onayıyla #86 birleşti (3fe1aa0; birleşmiş ağaç test edilen ağaçla aynı), `v2.37.0` etiketi dağıttı. Sağlık ucu
  2.37.0; oturumsuz uçlar 401, `/dash/` girişe yönleniyor, sunucu kaydında hata yok.
- **§2 eşlik kapısı (2):** sunucunun baştan kurduğu M8 defteri dağıtımdan önce ve sonra birebir aynı (1.520 satır, 20 seans,
  son gün 2026-12-18). `handover_parity.py` iki ölçümde de en büyük fark 1,29e-3 TL: §9.2.18'deki bilinen devir farkı
  (`measurements/phase12-c1/handover_parity_vds_*.json`, `vds_breakdown_*.json`).

#### 9.2.26 GY2: oturum yenilenirken ilk istek artık geçiyor (2026-12-19, 2.38.0)

Karar K-F12-15. U24'ün kök nedeni.

- **Neden:** erişim süresi (30 dk) dolunca oturum kapısı jetonları yeniliyor ama yenisini yalnız yanıta yazıyordu. Aynı isteği
  işleyen uç ve pano hâlâ eski çerezi okuyor, 401 alıyordu. Panonun iç çağrısı oturumu bir kez daha yeniliyor, o çerez
  tarayıcıya ulaşmadığı için listede sahipsiz bir oturum kalıyordu.
- **Düzeltme** (`app/auth/middleware.py`, `dashboard/api_client.py`):
  - Yenilenen jetonlar isteğin kendi çerez başlığına da yazılır; uç ve pano geçerli oturumu görür.
  - Panonun iç çağrısı, dış kapının doğruladığı kullanıcı için taze erişim jetonu taşır ve oturumu hiç yenilemez. Geri
    çağırma sürerken süre dolsa da sonuç aynıdır.
  - Yenilenen çerez her yanıtta tarayıcıya gider (istek 403 alsa da); uç kendi oturum çerezini yazdıysa (çıkış, parola
    değişimi) üstüne yazılmaz. Önceden, süresi dolmuş erişimle `POST /auth/logout` yeni oturumu tarayıcıda bırakıyordu.
    Arayüzün çıkış bağlantısı (`/logout`) bu yoldan geçmez.
- **Kanıt:**
  - `test_auth` 42/42 (altı yeni kontrol). Beşi önce düzeltmesiz kodda koşuldu ve kırıldı. Sonra düzeltmenin dört parçası tek
    tek geri alındı: dördü de yakalandı (altıncı kontrol bunlardan birini yakalayan).
  - Gerçek tarayıcı, standart hesap: erişim çerezi üç kez düşürüldü, üçünde de ilk tıklama kaydetti, hata metni çıkmadı, açık
    oturum sayısı artmadı. Çerez düşükken simülasyon sayfası hatasız açıldı, çıkış oturumu kapattı.
  - Defter koduna dokunulmadı: yerelde `handover_parity` `bit_es`, en büyük fark 0; `test_marl_forward_panel` 7/7.
- **Bilinen sınır:** aynı anda gelen birden çok istek yenilemeye girerse her biri ayrı oturum kaydı açabilir; Hesabım sayfası
  bunları tarayıcı başına tek satırda toplar. Davranış değişmedi.
- **Sıradaki:** D1 tasarımı → E → güvenlik paketi (G1–G4, GY1) → G.

#### 9.2.27 GY2 dağıtıldı (v2.38.0); §2 eşlik kapısı sunucuda (2026-12-19)

- Kullanıcı onayıyla #87 birleşti (4f7539a; birleşmiş ağaç test edilen ağaçla aynı), `v2.38.0` etiketi dağıttı. Sağlık ucu
  2.38.0; oturumsuz uçlar 401, `/dash/` girişe yönleniyor, sunucu kaydında hata yok.
- **§2 eşlik kapısı (2):** M8 defteri dağıtımdan önce ve sonra birebir aynı (1.520 satır, 20 seans, son gün 2026-12-18);
  `handover_parity.py` en büyük fark iki ölçümde de 1,29e-3 TL, bilinen devir farkı (`measurements/phase12-gy2/`).

#### 9.2.28 D1 tasarımı: sanal portföy (2026-12-19; tam metin [phase-12-d1-design.md](phase-12-d1-design.md))

- **Ne:** standart kullanıcı vitrinden bir strateji ve sermaye seçer, portföyü ertesi işlem günü başlar. Saklanan tek şey
  kayıttır; değerler ortak ileri panelden, var olan defter işlevleriyle hesaplanır. M8 ve M9 defterlerine dokunulmaz.
- **Kuralların özü:** geriye dönük başlatma yok; kapatma o günün kapanışıyla (kötü gün atlanamaz); silme yok, yalnız
  başlamamış portföyden vazgeçilebilir; 1/N ve al-tut kıyası hep görünür.
- **Ölçüm** (`scripts/marl/d1_probe.py`, `measurements/phase12-d1/`; M8'in 2026 test penceresi, getiri raporlanmaz):
  - Geç başlayan portföy, öğrenen stratejilerde birkaç seansta, aylık kurallarda ilk ay dönümünde ortak defterin
    ağırlıklarına gelir. Al-tut ayrı kalır.
  - 25.000 TL'nin altında tam lot stratejiyi bozuyor: 10.000 TL'de paranın %11–19'u nakitte kalıyor.
  - Sonuçlar ev makinesinde ve sunucuda aynı. Öğrenen M9'un sunucudaki süresi oynak (seans başına 1,7–18 ms); nedeni
    bulunmadı, canlıda süre kaydedilecek.
- **Fable okuması:** v0.1 koşullu geçti (3 BÜYÜK, 5 KÜÇÜK), v0.2 koşullu geçti (1 BÜYÜK, 3 KÜÇÜK; yalnız değişen yerler).
  Hepsi v0.3'te işlendi (belge §10). Ön kayıt ya da K-F12-10 ihlali görülmedi.
- **Kullanıcı kararı bekleyen:** K-D1-1…4 (belge §9).
- **Sıradaki:** kararlar → D1 PR 1 (kayıt, hesap, API) → D1 PR 2 (sayfalar) → E. Hedef: 2027-01-04'ten önce canlı.

#### 9.2.29 RL'nin Fable incelemesi ve F7 sinyal kapısı (2026-12-19; tam metin [F7 belgesi](phase-12-f7-signal-gate.md))

- **D1:** kullanıcı K-D1-1…4'ü önerildiği gibi onayladı; #88 birleşti (1accceb). Sırada D1 PR 1.
- **Doğruluk incelemesi (Fable):** 2027-01-04'ten önce düzeltilmesi gereken hata bulunmadı. Muhasebe, projeksiyon, risksiz faiz,
  gözlem zamanlaması ve normalizasyon elle kurulan örneklerle sınandı. `forward_job`, `forward_m9` ve okuyucular bu turda
  incelenmedi. Sonraki nesle ait bulgular:
  - Eleştirmen 30 ajana tek değer veriyor (BenchMARL kodunda doğrulandı: `share_param_critic`, çıkış 1). M8 tasarımının §2'deki
    "MAPPO'da ajan başına değer" beyanı bu yüzden yanlıştır; belge donuk olduğu için düzeltme burada. Sonuçlar değişmez.
  - Eğitimdeki keşif gürültüsü devri ~%60 artırıyor (M9 tohum 201 ve 207: günde 0,32 → 0,51 ve 0,24 → 0,39; eğitim penceresinden 250
    seans, 2025-05-29..2026-06-01; iki kez koşuldu, betiği depoda değil).
  - Küçükler: gamma, GAE lambda, entropi ve kırpma katsayıları `train.json`'a yazılmıyor; tek hissenin fiyatı gelmezse pano
    uyarı vermiyor.
- **Tasarım incelemesi (Fable):** öğrenen politika 1/N + geçmişte kazanmış hisselere sabit eğilim + başlangıçtan gelen günlük
  devir gibi davranıyor. Önerisi: yeni nesilden önce çok ufuklu sinyal kapısı (K-F12-16).
- **F7 sonucu: SİNYAL SAPTANMADI.** 2016–2020 yürüyen pencere, ridge, 15 özellik; kural okumadan önce donduruldu (5b564dd).
  - h = 5: IC 0,020 (t 1,42; eşik 2,37), 20 bps sonrası Sharpe farkı +0,12 (eşik 0,20). h = 20: 0,015 (t 0,45), +0,11.
  - Güç: ekonomik eşik büyüklüğündeki sinyal h = 5'te %70–75, h = 20'de ~%35 olasılıkla yakalanırdı. "Sinyal yok" denmez.
  - **Sonuç:** günlük fiyat verisiyle yeni RL nesli eğitilmez. M9 ileri testi planlandığı gibi başlar.
- **F1b okumasına düzeltme (betimsel):** ertesi gün ufkunda beş yılda IC 0,03 (t 4,5; 5/5 yıl) var. Maliyetsiz Sharpe farkı +0,48,
  20 bps sonrası −0,36. §9.2.4'teki "sinyal saptanamadı" tek yıllık pencerenin gücüyle sınırlıydı.
- **Sıradaki:** D1 PR 1 (kayıt, hesap, API).

#### 9.2.30 D1 PR 1: sanal portföyün kaydı, hesabı ve API'si (2026-12-19, 2.39.0)

- **Kod:** `marl/portfolio_book.py` (hesap, salt okuma), `app/services/virtual_portfolios.py` (kayıt ve kurallar),
  `app/api/routes/portfolios.py` (beş uç), çalışma alanı türü `portfolios` (ortak karşılığı yok). Arayüzde görünmez.
- **Kanıt** (tasarım §7, kabul 1–5):
  - `test_portfolios` 7/7. On stratejinin değeri ve gün dökümü bugünkü ürün görünümünün çekirdeğiyle bit-eş; yereldeki gerçek
    ileri panelde M8'in beş stratejisi `forward_views.product` ile de bit-eş.
  - Kodda bilerek yapılan 13 bozma (aynı gün başlatma, erken kesinleşme, sahiplik denetimi, kilit, `sid` sızıntısı, sayfalama vb.)
    tek tek denendi; hepsi yakalandı.
  - `test_roles` 19 (standart kullanıcıya açık uç sayısı 14); izolasyon, oturum, iletim, M8 ve M9 ileri test testleri yeşil.
  - §2 kapısı (yerel): `handover_parity` `bit_es`, en büyük fark 0. Altı çekirdek dosyaya dokunulmadı.
- **Yedek:** kurulum belgesindeki yedek komutuna `workspaces` eklendi; portföy kayıtları oradadır.
- **Bilinen sınır:** hesap süresi sunucu kaydına yazılır; sunucudaki gerçek süre dağıtımdan sonra okunacak (tasarım §3.3).
- **Sıradaki:** D1 PR 2 (sayfalar, M8 görünüm uçlarının standart kullanıcıya kapanması) → E.

#### 9.2.31 2.39.0 dağıtıldı; D1 PR 2: sanal portföyün sayfaları (2026-12-19, 2.40.0)

- **2.39.0 dağıtımı:** §2 kapısı sunucuda önce ve sonra koşuldu. Ortam alanı dışında birebir aynı: en büyük fark 1,29e-3 TL (bilinen
  devir farkı), döküm dosyaları bayt-eş (`measurements/phase12-d1/*_v2390_*.json`).
- **Sunucuda hesap süresi** (`live_timing_vds_v2390.json`): 20 seanslık 5 portföy 0,25–0,28 sn, önbellekten ~0. Süreç açıldıktan
  sonraki ilk liste 2,0 sn; bunun çoğu bir kerelik kurulum. Tasarımdaki 2 sn kuralı kurulum dışında aşılmıyor, hesap olduğu gibi
  kalır. M9 portföyünün süresi 2027-01-04'ten sonra ölçülecek.
- **Sayfalar:** Stratejiler, Portföylerim, Portföy başlat, Portföy ve Başla'nın standart kullanıcı görünümü
  (`dashboard/pages/`, ortak parçalar `components/portfolio_view.py`). Rota tablosu parametreli adres tanıyor.
- **Kapanan:** M8'in iki görünüm ucu ve `/dash/simulation` yalnız araştırmacıya. Standart kullanıcıya açık uç sayısı 14'ten 12'ye indi.
- **Tasarımdan ayrılan tek yer:** "kapat ve yeniden başlat" tek düğme değil. Kullanıcı önce kapatır, sonra kapanmış portföyün
  sayfasındaki "Aynı stratejiyle yeni portföy" ile başlar. Geri alınamaz iki iş tek tıklamada birleşmesin diye.
- **Kanıt** (tasarım §7, kabul 6–8):
  - `test_portfolios` 8: yeni 8. kontrol sayfaları gerçek API ile uçtan uca sürer (19 koşul). `test_roles` 19, `test_transport` 11
    (328 hata koşusu), `test_marl_forward_api` 6, `test_api_contract` 4.
  - `test_marl_forward_m9` 7: M9 sayfasının durum denetimi boştaymış (sahte yanıt hiç çağrılmıyordu); düzeltildi, artık ekrandaki seans
    sayısına bakıyor.
  - Testin yakaladığı, yedi bilerek yapılan bozmayla sınandı; hepsi yakalandı.
  - Gerçek tarayıcı (Chrome), standart kullanıcı ve araştırmacı, açık ve koyu tema: başlat → Portföylerim → portföy → gün seç →
    kapat → yeniden başlat; 820 pikselde yatay taşma yok; konsol ve HTTP hatası yok. Uzun geçmiş görünümü yapay veriyle bakıldı.
  - §2 kapısı (yerel): `handover_parity` `bit_es`. Altı çekirdek dosyaya ve ileri defterlere dokunulmadı.
- **2.40.0 dağıtıldı (2026-12-19):** §2 kapısı sunucuda önce ve sonra aynı (`measurements/phase12-d1/*_v2400_*.json`); sayfalar sunucudaki
  katalogla kuruluyor, kayıtta hata yok.
- **Sıradaki:** E.

#### 9.2.32 E PR 1: yeni menü ve araştırma sayfaları (2026-12-21, 2.41.0)

- **Bölme:** E üç PR'da biter. PR 1 menü ve yeni sayfalar (bu), PR 2 eski hattın arşivi, PR 3 iki rolün tarayıcı testi.
- **Menü** (`dashboard/routes.py`, B3 §5.1): Başla, Stratejiler, Portföylerim, Rehber; altında kapalı gelen "Araştırma" (İleri test M8 ve
  M9, Nesiller, Deneyler, Veri, İşler) ve "Yönetim". Arşivlenecek altı sayfa PR 2'ye kadar en altta, kapalı "Eski hat" grubunda.
- **Yeni sayfalar:**
  - **İşler** (`/dash/research/jobs`, `GET /api/jobs`, `app/services/jobs.py`): M8 ve M9 günlük işinin geçmişi, "Şimdi çalıştır"
    (M8 sayfasından taşındı), veri güncellemesinin kaynak kaynak ilerlemesi (U20) ve geçmişi. Biten güncelleme denetim kaydına
    `data.update` olarak yazılır. Zil aynı kaynaktan okur.
  - **Nesiller** (`/dash/research/generations`): ön kayıt, arşiv, seans, en erken okuma ayı, sunucu eşliği. Sabit bilgiler
    `snapshot.json` `nesiller` alanından, seans API'den. Yayımlama düğmesi yok, nesiller karşılaştırılmaz.
  - **Deneyler** (`/dash/research/experiments`): M8 özeti (ana sayfadan), deney kartları, aşama çizelgesi, veri akışı (Rehber'den).
- **Başla, araştırmacı görünümü** (B3 §4.1): "Günün durumu" listesi ve uyarılar. İş dört günden uzun süredir çalışmamışsa satır, son sonuç iyi
  olsa da "tamam" görünmez. Öne çıkan model, simülasyon kutusu ve eski modeller bölümü kalktı.
- **U11, ölçüldü:** Rehber açılışta 831 KB gönderiyordu (sayfa 459 KB; sözlük süzgeci aynı kartları ikinci kez 372 KB). Şimdi 397 KB;
  Deneyler 83 KB.
- **U10, tasarımdan ayrılan yer:** B3 "`layout()` API çağırmaz" diyordu. Yeni sayfalar öyle; var olan sayfalar tek tek
  değiştirilmedi. Yerine genel çözüm: 250 ms'yi geçen sayfa geçişinde eski içerik solar ve gösterge döner (`app.py`).
- **Kanıt:**
  - Yeni `test_jobs` 5 (günlük geçmişi, gerçek uçtan güncelleme, 409, zil, sayfa durumları); kodda bilerek yapılan sekiz bozmanın
    sekizi yakalandı. `test_transport` 11 (352 hata koşusu; kalan sayfalarda tipli olmayan çağrı kalmadı), `test_roles` 19,
    `test_guide` 9, `test_topbar` 45, `test_marl_forward_api` 6, `test_portfolios` 8.
  - Gerçek tarayıcı (Chrome): araştırmacı iki temada, 1440 ve 780 pikselde; standart kullanıcı açık temada, 1440 pikselde. Konsol hatası ve yatay taşma yok.
  - §2 kapısı (yerel): `handover_parity` `bit_es`. `marl/` altında dosya değişmedi.
- **2.41.0 dağıtıldı (2026-12-21):** §2 kapısı sunucuda önce ve sonra aynı (`measurements/phase12-e/*_v2410_*.json`). İşler, Nesiller,
  Deneyler ve Başla'nın durum satırları sunucudaki verilerle kuruluyor; oturumsuz istekler 401 ya da giriş sayfası alıyor.
- **Sıradaki:** E PR 2 (arşiv: sayfalar, uçlar, testler, çalışma alanı göç betiği; Türkçe düzeltmeleri U1, U30).

#### 9.2.33 E PR 2: eski hattın arşivi (2026-12-21, 2.42.0)

- **Sayfalar** (B3 §6.1): Eğitim, Hiperparametre, Modeller, Günlük karar, Akademik ve Tahmin menüden, aramadan ve kırıntıdan kalktı.
  Kod `dashboard/pages/archive/` altında. Eski adresler 404 yerine "Bu sayfa arşivlendi" notu ve Başla bağlantısı gösterir.
- **Uçlar** (B3 §6.2): `trading`, `hyperopt`, `prediction`, `config` ve `items` yönlendiricileri artık kaydedilmiyor; websocket de kalktı. Kod
  yerinde, betikler ve işlev testleri doğrudan kullanıyor. Veri uçları `app/api/routes/data.py`'ye taşındı, adresleri aynı; hiçbir yerden
  çağrılmayan `data/info` silindi.
- **Arka plan işleri** (B3 §6.3): eğitim, HPO ve tahmin işlerini başlatan uç kalmadı. Zil yalnız günlük işi ve veri güncellemesini gösterir.
- **Çalışma alanları** (K-F12-7, B3 §6.4): `scripts/archive_workspaces.py` (`--dry-run`, `--apply`, `--undo`). `models`, `results`, `data` ve `logs`
  dizinlerini `_arsiv_faz12/` altına taşır; dosya silmez, dolu hedefin üstüne yazmaz, sanal portföylere dokunmaz. Sunucuda
  dağıtımdan sonra kullanıcının onayıyla bir kez koşulur (`docs/deployment/ci-cd.md` §4).
- **Türkçe:** giriş ve parola sayfaları, oturum ve yetki hata metinleri, parola kuralları (U1); denetim kaydı saatleri TRT (U30).
- **Testler** (B3 §6.5): arşivlenen uçlardan geçen üç test ve iki elle betik `tests/archive/` altında; `test_smoke` canlı uçlara daraltıldı.
- **Kanıt:**
  - Günlük iş, defter ve pano süreci arşivlenen hiçbir modülü yüklemiyor (içe aktarma denetimi); `marl/` altında dosya değişmedi. §2
    kapısı (yerel): `handover_parity` `bit_es`.
  - `test_roles` 20 (31 API ucu tek tek), `test_workspace_isolation` 22, `test_transport` 11, `test_topbar` 30, `test_api_contract` 4. Ayrı kopyalarda
    bilerek yapılan altı bozmanın altısı yakalandı.
  - Tarayıcı denetimi (yerel sunucu, iki rol, masaüstü açık tema ve 390 px koyu tema, 19 sayfa açılışı): konsol hatası ve yatay taşma
    yok. Eski adresler, giriş hatası ve parola sayfası denendi.
- **2.42.0 dağıtıldı (2026-12-21):** §2 kapısı sunucuda önce ve sonra aynı (`measurements/phase12-e/*_v2420_*.json`; 21 seans). Sunucu
  sürecinde arşivlenen uç ve modül yok. Çalışma alanı betiği koşuldu: tek alan, taşınacak dosya yoktu, dört boş dizin kaldırıldı.
- **E PR 3'e kalan (U40):** 390 px genişlikte üst çubuktaki tema düğmesi ekranın dışında kalıyor (bu PR'dan önce de vardı).
- **Sıradaki:** E PR 3 (iki rolün tarayıcı testi).

#### 9.2.34 E PR 3: iki rolün tarayıcı testi, E kapandı (2026-12-21, 2.43.0)

- **Test** (`tests/test_e2e_journeys.py`, 8 kontrol, ~50 sn): gerçek uygulama ve gerçek Chrome; tıklama ve yazma gerçek fare ve klavye
  olayıdır. B3 §8'in E sonu kabul ölçütlerini iki rolde baştan sona sürer:
  - Araştırmacı: Başla'nın durum satırları API değerleriyle aynı, menüdeki 11 sayfa açılıyor, veri güncellemesi iki sekmede izleniyor.
  - Yeni standart hesap: geçici parola, zorunlu değişim, vitrin, portföy, sonraki seansta değer, gün seçimi, kapatma. Araştırma
    sayfaları "Yetkisiz", uçları 403, katalog dışı strateji 422.
  - Geri / ileri / yenileme, tema, düşen oturum, 390 px genişlik; konsol hatası yok; ileri defter ve piyasa verisi bayt bayt aynı.
- **Plandan ayrılan yer:** §4 E "Playwright" diyordu. Ortamda kurulu değil; yeni bağımlılık yerine sabitli `websockets` paketiyle küçük bir
  sürücü yazıldı (`tests/_browser.py`, DevTools protokolü, kurulu Chrome). CI'da koşmaz: dondurulmuş panel git dışı.
- **Testin bulduğu ve düzeltilen kusurlar** (telefon genişliği): Portföylerim'de "Portföy başlat" düğmesi ekranın dışındaydı; Rehber ve
  Deneyler yana taşıyordu; zil listesi ikon rayının altında kalıyordu. U40 da kapandı.
- **Eksik kabul ölçütü tamamlandı:** nesiller arası farkın planlı bir karşılaştırma olmadığı Rehber'de de yazıyor (B3 §8).
- **Kanıt:** kodda bilerek yapılan sekiz bozmanın sekizi yakalandı. `marl/` altında dosya değişmedi.
- **Bilinen sınır:** telefonda Stratejiler tablosu kendi içinde yana kayar; satır sonundaki "Portföy başlat" düğmesi kaydırınca görünür.
- **2.43.0 dağıtıldı (2026-12-21):** §2 kapısı sunucuda önce ve sonra aynı (`measurements/phase12-e/*_v2430_*.json`; 21 seans). Günlük iş 2.42.0
  sürümüyle açılıştan sonra hatasız koştu (21:42 TRT, "değişiklik yok"): arşiv günlük işi etkilemedi.
- **E kapandı.** Sıradaki: kalan güvenlik paketi (GY1, G1–G4), sonra G.

#### 9.2.35 Güvenlik paketi: oturum kapatma, giriş sınırı, parola denetimi (2026-12-21, 2.44.0)

- **Kapatılan oturum artık yenilenemez.** Çıkış, parola değişimi ve sıfırlaması, rol değişimi, pasifleştirme ve yönetici
  kapatması oturum kaydını siler. Aynı girişten doğan kayıtlar ortak bir kimlik taşır (`auth_sessions.family`); çıkış yalnız o girişin
  zincirini kapatır, öteki cihazlar açık kalır. Yenileme ile kapatma çakışırsa da oturum kapalı kalır.
  Sınır: önceden verilmiş erişim jetonu süresi dolana kadar (en çok 30 dk, Faz 7 tasarımı) geçerlidir; rol ve hesabın açık olup
  olmadığı her istekte veritabanından okunur.
- **Eski bir yenileme jetonu geç gelirse** bütün oturumların kapanması ve denetim kaydı iki yolda da (açık uç ve sessiz yenileme) kalıcıdır.
- **İstemci adresi tek yerden okunur** (`app/auth/client_ip.py`): vekil zincirinin sonundan; giriş sınırı, denetim kaydı ve oturum satırları
  bunu kullanır. Sunucudaki zincir (Cloudflare → Nginx Proxy Manager → uygulama) salt okunur ölçümle doğrulandı.
- **Parola denetimi ayrı bir iş parçacığında, sırayla koşar:** sürerken sunucu öteki isteklere yanıt verir, eş zamanlı denemeler hesap
  kilidinin sayacını atlayamaz. Kayıtlı ve kayıtsız adreste aynı iş yapılır.
- **Kanıt:** `test_auth` 42 → 50; yeni sekiz kontrolden altısı düzeltmeden önce kırmızıydı, bilerek yapılan dokuz bozmanın dokuzu yakalandı.
  2.43.0 veritabanı yeni sürümle açılır ve geri dönüşte eski sürümle de çalışır (yerel deneme). `marl/` altında dosya değişmedi.
- **Plandan ayrılan yer:** §4 C "her düzeltme kendi küçük PR'ı" diyordu. Dört madde aynı dosyalara dokunduğu ve tek dağıtımla yayına çıkması
  gerektiği için tek PR oldu.
- **Sürüm arayüzde** (kullanıcı isteği, 2026-12-21): kenar çubuğunun dibinde, her rolde (`test_topbar` 31).
- **Tarayıcı testi:** oturum düşme adımı yük altında bir kez kaldı; nedeni Dash'in 401 yanıtını iki kez okuması. Test artık yalnız o istisnayı tanır.
- **2.44.0 dağıtıldı (2026-12-21):** §2 kapısı sunucuda önce ve sonra aynı (`measurements/phase12-sec/*_v2440_*.json`; 21 seans).
  Yeni sütun açılışta eklendi, açık oturumlar korundu (35). Genel adresten üç yanlış giriş denemesi denetim kaydına isteği gönderenin
  gerçek adresini yazdı (vekil adresini değil). Bu üç deneme sunucuya yazan tek işti.
- **Sıradaki:** G (kapanış).

#### 9.2.36 Kapanış (G; 2026-12-22, 2.44.1)

**Hedefler ve sonuç (§0):**

| Hedef | Sonuç | Kanıt |
|---|---|---|
| 1. Canlı denetim | **Tamam, iki kısmi maddeyle.** 40 numaradan 33'ü bulguydu; 31'i düzeltildi ya da eski hatla arşivlendi, U10 ve U11 kısmen kapandı (aşağıda). 5'i olumlu gözlem, 2 numara kullanılmadı | [denetim raporu](phase-12-ux-audit.md) §6 |
| 2. İki rol, sade yolculuk | **Tamam.** B3 §8 kabul ölçütleri gerçek tarayıcıda iki rolle geçiyor | `test_e2e_journeys` 8, `test_roles` 20; §9.2.34 |
| 3. Çoklu simülasyon | **D1 yayında** (sanal portföy). **D2 kurulu, henüz başlamadı:** ilk yürütme günü 2027-01-04 | §9.2.30, §9.2.31, §9.2.14 |
| 4. Yeni nesil, daha iyi eğitim süreci | **Nesil donduruldu; "daha iyi eğitim süreci" karşılanmadı.** M9'un eğitim süreci M8 ile aynı; elemeyi yalnız yürütme katmanı (dört modelin ortalaması) geçti | K-F12-9; [F2](phase-12-f2-candidates.md) §6 |

**Bu pakette:** sistem haritası, Rehber (M9 ve yeni nesil eğitilmemesinin nedeni; F7 deney kartı), sözlük (M9, sinyal kapısı;
arşivlenen iki terim), `tests/CLAUDE.md` (elle ve koşmayan betikler ayrı), kök ve belge README'leri, yol haritası, kök `CLAUDE.md`.
README tahmin golden testini hâlâ "kırmızı" gösteriyordu; düzeltildi. Uygulama kodu değişmedi.

**Test tabanı:** 2.44.0 kodunda (cfdd2b1) 76 test betiği, üç okuma betiğinin öz-testi ve iki eşlik betiği koşuldu: 81'in 78'i geçti.
Kalan üçü (`test_env`, `test_ppo`, `test_all_algorithms`) koşmayan Faz 1 betikleridir; `tests/CLAUDE.md`'de ayrıldı. Yerel
`handover_parity` `bit_es` (2 seanslık yerel kopya). Koşu öncesi ve sonrası piyasa verisi ile ileri defterin 672 dosyası aynı.
Ağ, anahtar ya da çalışan sunucu isteyen 12 elle betik koşulmadı.

**Sınırlılıklar (beyan):**
- **M9, M8'den daha iyi eğitilmiş bir model değildir.** Birincil testi topluluğu kendi üyeleriyle karşılaştırır. M8 ile farkı planlı bir
  karşılaştırma değildir; iki nesil aynı günleri paylaştığı için sonuçları bağımsız iki kanıt gibi birleştirilmez.
- **Eğitimin katkısı:** eğitimsiz politika referansı, eğitimin doğrulama yılında maliyet sonrası Sharpe'ı tutarlı artırdığını
  göstermiyor (§9.2.2'deki beyan metni geçerlidir). M8'de hiçbir öğrenen kol kural portföylerini geçmedi.
- **F7 "sinyal yok" demek değildir.** 5 günlük ufukta ekonomik eşik büyüklüğündeki sinyali yakalama olasılığı %70–75, 20 günlükte ~%35'ti;
  pencerenin önceden görülmüş ve evrenin bugünkü 30 hisse olması "geçti" lehine çalışır, bu sonucu zayıflatmaz.
- **RL incelemesinden kalanlar (§9.2.29):** M8 tasarımı §2'deki "ajan başına değer" beyanı yanlıştır; belge donuk olduğu için düzeltmesi
  §9.2.29'dadır. Keşif gürültüsünün devri ~%60 artırdığı ölçümün betiği depoda yok, sayı yeniden üretilemez. Gamma, lambda, entropi ve
  kırpma katsayıları `train.json`'a yazılmıyor. `forward_job`, `forward_m9` ve okuyucular o doğruluk incelemesinin kapsamında değildi.
- **Vitrindeki M8 stratejisinin tohumu** (201) ileri test başladıktan sonra yazıya geçti (K-F12-13).
- **Sunucudaki M8 defteri yeniden hesapla bit eş değil.** Devirden kalan fark 21 seansta en çok 0,0013 TL (100.000 TL'de); 19. seanstan beri
  büyümedi (§9.2.18; `measurements/phase12-sec/`). Dağıtım kapısı bu yüzden "bit eş" değil, "dağıtımdan önce ve sonra aynı" diye okunur.
- **Kısmen kapanan iki performans bulgusu:** U10, sayfalar tek tek değiştirilmeden genel yükleme göstergesiyle çözüldü (§9.2.32). U11'de Rehber
  küçüldü; Veri sayfasının listesi, simülasyonun büyük yanıtı ve sıkıştırma ele alınmadı.
- **Ölçülmeyen ve denenmeyenler** (denetim §4 madde 2–4): sayfa başına dört durum matrisinin "iş çalışıyor" sütunu (yalnız veri
  güncellemesi denendi); Hesabım'da parola değişimi ve "diğer oturumları kapat" akışlarının tarayıcıda gezilmesi (uçları `test_auth` ve
  `test_account_profile` ile sınanıyor); ana sayfa penceresi, soğuk ve sıcak önbellek, boşta 5 dakikalık yoklama yükü ve bir iş sürerken
  ikinci kullanıcının gecikmesi. Eski turun P4 ve P5 bulgularının metni bu makinede yoktu; tek tek doğrulanmadı (§9.2.24).
- **Tarayıcı ve veri testleri CI'da koşmuyor;** dondurulmuş panel ve arşivler git dışı. Birleştirmeden önce yerelde koşulur.

**Açık maddeler (Faz 12'den sonra):**

| İş | Ne zaman | Not |
|---|---|---|
| M9 günlüğünün son satırını yeniden okumak (`baslamadi`, arşiv alanı) | 2027-01-04'ten önce | 2.44.0'da okundu (2026-12-22, doğru); 2.44.1'in ilk günlük işinden sonra bir kez daha (§9.2.13 N2) |
| Dağıtım kapısını M9 defterine genişletmek | 2027-01-04'ten sonraki ilk dağıtımdan önce | bugünkü iki betik yalnız M8 defterini okuyor; M9 için satır ve durum özeti önce ve sonra karşılaştırılmalı. Çekirdek dosyalara dokunmaz |
| Aylık marj denetimi | 2027-01-08 … 01-14 | yapılmazsa defter ufuk sonunda durur; kayıt imajda olduğu için dağıtım ister |
| M9'un ilk günü: iki nesil de o akşam ilerledi mi? | 2027-01-04 akşamı | İşler sayfası; M9 portföylerinin hesap süresi de o günden sonra ölçülür ([D1](phase-12-d1-design.md) §3.3) |
| M8 ileri okuması | 126 seans dolunca (~2027 Mayıs sonu) | bir kez; önce M9 ara bakışı üretilmez |
| M9 ara bakışı ve okuması | 126. seans (~2027 Temmuz) ve 252. seans | ön kayıt §4; okuma günü her pencere gününün günlükteki `new_dates`'te olduğu denetlenir (§9.2.13 N4) |
| Altı çekirdek dosya değişmez (`sim_ledger`, `accounting`, `weights`, `obs_spec`, `frozen_policy`, `rule_baselines`) | 2027-01-04 … M9 okuması | değişirse okuma "UYARILI" olur (§9.2.13 N3) |
| Sunucu yedeğinin düzenli çekilmesi; veri gerektirmeyen testlerin CI'a eklenmesi | tarihsiz | [ci-cd.md](../deployment/ci-cd.md) §4 |
| Tek hissenin fiyatı gelmezse panoda uyarı (§9.2.29) | tarihsiz | düzeltildiğine dair kayıt yok; kapanışta yeniden sınanmadı |
| Altın artımlı çekimi (D6) | tarihsiz | MARL veri yolunda değil (§9.2.20) |

**Fable kapanış kapısı (G-K, 2026-12-22):** "şu değişikliklerle kapanabilir"; 1 BÜYÜK, 8 KÜÇÜK, hepsi belge düzeyinde ve işlendi. İkinci okuma
yapılmadı.
- **BÜYÜK:** 2027-01-04'ten sonraki dağıtımlar için M9 defterinin kapısı yoktu → açık madde.
- **KÜÇÜK:** hedef 1 ve 4'ün hükmü daraltıldı; denenmeyen denetim işleri, RL incelemesinden kalanlar ve F7 yanlılığının yönü eklendi; Rehber'in
  M9 paragrafı netleştirildi; F7 kartının etiketi ve belge sürümleri düzeltildi.

**2.44.1 dağıtıldı (2026-12-22, 10:56 TRT):** M8 kapısı sunucuda önce ve sonra aynı (`measurements/phase12-g/*_v2441_*.json`; 21 seans, satır ve
durum özetleri birebir). M9 günlüğünün 2.44.0'daki son satırı dağıtımdan önce okundu: `baslamadi`, iki arşiv doğrulanmış, ilk gün 2027-01-04.

#### 9.2.37 Dağıtım kapısı iki nesli de ölçüyor (2026-12-22, 2.44.2)

§9.2.36'daki "dağıtım kapısını M9 defterine genişletmek" maddesi kapandı. `scripts/marl/ledger_gate.py`, dağıtımdan önce ve sonra M8 ve M9 için
şunları özetler: diskteki satırlar, defterin geçici dizinde baştan kurulmuş hâli, ikisinin kol kol farkı, arşivler ve altı çekirdek dosya.
`--compare` iki ölçümü karşılaştırır; çıkış 0 = aynı. Kullanım: [ci-cd.md](../deployment/ci-cd.md) §3.

- **Ölçüt "önce ve sonra aynı":** sunucuda M8 defteri baştan kurulanla zaten birebir değil (devir farkı, §9.2.18); kapı bu farkın değişmediğine bakar.
- **Araya günlük iş girerse:** ikinci ölçüm `--until` ile aynı güne kadar yapılır.
- **Defteri olmayan nesil sessiz geçmez:** ilk günü panele gelmiş ama defteri olmayan nesil kapıyı düşürür. İlk günden önce `baslamadi` yazar ve
  arşivleri yine doğrular.
- **Sınama:** `test_marl_forward_m9` 8. kontrol, 91 stratejili sentetik M9 defterinde. Diskte değiştirilen eski gün, başka sayı üreten kod, değişen
  çekirdek dosya ve eksik defter yakalanıyor; ölçüm depoya yazmıyor.
- **Sunucuda (2.44.1, salt okunur; `measurements/phase12-g/ledger_gate_v2441_vds.json`):** 6 sn. M8'in baştan kurulan satır ve durum özetleri eski
  betiğinkiyle aynı (21 seans). M9 `baslamadi`, iki arşiv doğrulandı. Gerçek M9 defterinde ilk ölçüm ancak 2027-01-04'ten sonra yapılabilir.
- Uygulama kodu ve altı çekirdek dosya değişmedi. Eski iki betik duruyor: `handover_parity.py` makine devri ve yerel denetim için.

#### 9.2.38 Açık maddelerin planı (2026-12-22)

**Kapanan:** M9 günlüğünün son satırı 2.44.1'in ilk günlük işinden sonra okundu (2026-12-22, 11:34 TRT): `baslamadi`, iki arşiv doğrulandı (36 ve 12
politika), ilk gün 2027-01-04. §9.2.36 tablosundaki dağıtım kapısı maddesi de §9.2.37'de kapandı.

| Sıra | İş | Ne zaman | Bitti ölçütü |
|---|---|---|---|
| 1 | **Sunucu yedeği.** Sunucudan çeken tek komutluk betik: ileri defterler ve çekimler, arşivler, kimlik veritabanı (SQLite'ın kendi yedek yoluyla; açık dosya kopyalanmaz), çalışma alanları. Hedef harici disk; depoya girmez. Yalnız değişen dosya iner | 2027-01-04'ten önce | her dosya hedefte SHA ile aynı; yedekten geçici dizine geri yüklenen defter kapı ölçümünde sunucudakiyle aynı. Sonra haftada bir ve her dağıtımdan önce |
| 2 | **M9'un ilk günü:** M8 ve M9 günlükleri, satır sayıları (M9: 91), ilk kapı ölçümü, hesap süresi | 2027-01-04 akşamı, 19.00 işinden sonra | iki günlükte `yazildi` ve aynı tarih |
| 3 | **Eksik fiyat uyarısı.** Bir hissenin yfinance satırı gelmezse (`yf_yok`) gün yine kabul ediliyor ve hücre eksik kalıyor. Eksik hisseler günlük kaydına ve pano uyarısına eklenir. Defter kuralı DEĞİŞMEZ | marj dağıtımıyla | uyarı testi; kapı önce ve sonra aynı |
| 4 | **Gün içi koşunun boş istekleri.** Kesim saatinden (19.00) önce o gün beklenen gün sayılmaz | 3 ile aynı paket | 19.00 öncesi koşuda yeniden istek 0; 19.00 sonrası davranış aynı |
| 5 | **Marj denetimi ve dağıtım** (`/marj-denetimi`; 3 ve 4 ile) | 2027-01-08 … 01-14 | kapı M8 ve M9'da geçti. 3 ve 4 yetişmezse marj kaydı onlarsız çıkar |
| 6 | **Testlerin CI'a eklenmesi.** Önce temiz bir klonda hangi testlerin veri olmadan geçtiği ölçülür; atlayan test geçmiş sayılmaz | 5'ten sonra | PR'da koşan liste; bilerek bozulan bir test CI'ı düşürüyor |
| 7 | **Altın artımlı çekimi (D6)** | en son | dosya birkaç gün geride kalınca eksik günler iner |

- **3'ün dayanağı:** sunucu günlüğünde 2026-11-23'ten bugüne `yf_yok` olan işlem günü yok; açık bugüne kadar deftere yansımadı.
- **4'ün dayanağı:** 19.00'dan önceki koşular 2026-12-16'dan beri 37–42 dk sürüyor; İş Yatırım'dan 30 hissenin her biri 6 kez isteniyor (180 istek), çünkü
  günün kapanışı henüz yayımlanmamış. Defter ve panel etkilenmiyor.
- **Kurulum belgesi:** [docker.md](../deployment/docker.md) §8'deki yedek komutu adlandırılmış Docker birimlerini (kimlik veritabanı dahil) kapsamıyor; 1. işte düzeltilir.
- Altı çekirdek dosyaya hiçbir iş dokunmaz. M8 ve M9 okumalarının takvimi §9.2.36'daki gibi.

## Versiyon geçmişi

- v1.0 (2026-12-22): Faz 12 kapandı (§9.2.36).
- v0.2 (2026-12-16): G-P bulguları işlendi (§8).
- v0.1 (2026-12-16): ilk taslak; kullanıcı kararları K-F12-1…4.
