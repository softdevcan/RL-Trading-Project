# Faz 12 F2 — M9 aday havuzu ve F3 eleme protokolü

**Durum:** v0.4.1 (2026-12-17) · F0 ve F1 okunduktan sonra, F3 koşusundan ÖNCE yazıldı · v0.1 → v0.2: hakem-rl
(Büyük revizyon) ve hakem-finans (Küçük revizyon) bulguları işlendi · v0.2 → v0.3: ikinci okumalar (hakem-rl Küçük
revizyon, hakem-finans Kabul), KÜÇÜK notlar işlendi · v0.3 → v0.4: son kapı Fable **"şu değişikliklerle koşulabilir"**;
5 zorunlu ve 3 önerilen değişiklik ile ek onaydaki 4 küçük değişiklik işlendi (§7) · kullanıcı kararları alındı (kapsam
notu K-F12-8; F3 19–20.12) · v0.4 → v0.4.1 (koşudan önce): kod yazımında netleştirmeler ve koşu öncesi denetim
sonuçları; koşu öncesi kapı Fable **"şu değişikliklerle koşulabilir"**, kapı kuralı ve bootstrap yöntemi değişmedi,
4 zorunlu ve 2 önerilen değişiklik işlendi; kapanış okuması **"koşulabilir"** (§3.1, §7 #34–#45) · **sonuç (2026-12-17):** F3 ilk tur koşuldu ve bir kez okundu; okuma O3, M9 önerisi
AD4 (§6) · üst belge [phase-12-plan.md](phase-12-plan.md) §4
F2, F3 · kanıt [F1 tasarımı](phase-12-f1-design.md) §6, plan §9.2.2 ve §9.2.4

## 0. Soru ve pencere kuralı

M9, M8'in MARL kolunun daha iyi bir eğitim süreciyle yeniden eğitilmiş hâlidir (K-F12-1). Bu belge, F3'te hangi
adayların hangi kuralla eleneceğini koşudan önce sabitler. **F3'ün çıktısı kanıt değil, öneridir.** M9'u doğrulayan tek
kanıt, dondurulduktan sonraki kendi ileri penceresidir (plan §4 F).

Pencere kuralı (plan §4 F) şöyle uygulanır:
- **Tasarım kanıtı** yalnız iki pencereden gelir:
  - **2021 katı:** eğitim 2013-06..2019, doğrulama 2020;
  - **iç kat** (eğitim verisinin iç bölmesi): eğitim 2013-06..2018, iç doğrulama 2019.

  Gösterge ısınması yüzünden etkin ilk eğitim günü ikisinde de 2013-08-27'dir (F1 tasarımı §0).
- Test yılları, ileri defter ve kol sıralaması okunmaz. İç kat için ayrı bir pencere bekçisi yazılır: iç kat koşusu 2019
  sonrasını, 2021 katı koşusu test satırlarını reddeder.

**İki pencere bağımsız tekrar değildir.**
- Aynı tohumları ve eğitim verisinin ~%85'ini paylaşırlar.
- Bağımsız olan yalnız piyasa yılıdır. 2020, F0 ve F1'de okundu; adayların bir kısmı oradaki betimsel gözlemlerden
  türedi.
- **2019 da görülmüş bir yıldır** (v0.3'teki "hiçbir RL politikasıyla okunmadı" beyanı yanlıştı; Fable kapısı, §7):
  - M8 boyut ölçümü aynı iç katı aynı yapılandırmayla koştu ve 2019'u doğrulama yılı olarak okudu (tohum 101–106,
    [M8 tasarımı](phase-10-m8-design.md) §3.1–3.2);
  - 2019 ve 2020, M2–M7'nin geliştirme penceresiydi (aynı yer);
  - F1b sondası 2019'u gözlem sinyali için okudu (bulgu 3).
- Adaylar bu 2019 okumalarından türemedi. Bu yüzden 2019 kapıdır, 2020 tutarlılık denetimidir (§3). Kapı, adayların
  türediği gözlemlerden bağımsız bir yıldır; okunmamış bir yıl değildir.
- Her pencerede tek bir piyasa yolu vardır. Tohum yayılımı bu yolun şansını ölçmez. Belirsizlik bu yüzden günleri ve
  tohumları birlikte yeniden örnekleyerek ölçülür (§3).

## 1. Kanıt tabanı (yalnız 2021 katı)

| # | Bulgu | Kaynak | Tür |
|---|---|---|---|
| 1 | M-none B: eğitim verisine uyuyor; 2020 kazancı eşik altında (+0,25 ± 0,07, 24 tohum) | F0 birincil, F1 ikincil | önceden yazılan kural |
| 2 | Tek yıllık argmax seçimi son noktadan iyi değil (`secim_yararsiz`, iki kol) | F1 Tablo 3 | önceden yazılan kural |
| 3 | Gözlemde anlamlı kesitsel sinyal saptanmadı (t 1,65 / 1,60); beşli fark maliyeti karşılamıyor; zamanlama yok | F1 Tablo 4 | önceden yazılan kural (eşik sonradan, §5 beyanı) |
| 4 | S-esm C; kararlı bölgede optimizasyon bayrağı yok | F1 Tablo 1–2 | önceden yazılan kural |
| 5 | 2020'ye taşınan kazanç sabit ağırlık eğiliminden (+0,39, ileriye bakmayan); günlük değişim −0,44 (maliyetsiz −0,21); maliyet yılda ~%8 (portföy düzeyi) | F1 Tablo 6, ödül ayrışımı | betimsel |
| 6 | Ortak eylemli kollarda ilk PPO güncellemesi güven bölgesinin çok dışında; M-none'da değil (KL 0,02–0,06) | F1 §6.4 | betimsel, koşudan sonra görüldü |
| 7 | Keşif std'si 0,02–0,04'e iniyor; eğitim eğrisi 100. iterasyonda hâlâ yükseliyor, 2020 ~60'tan sonra yatay | F1 §6.3 | betimsel |

Betimsel bulgudan (5–7) türeyen adaylar ve parametreleri deneme kaydında **"betimsel kaynaklı"** diye işaretlenir.

## 2. Aday havuzu

Kod etkisi sınıfları:
- **yapılandırma:** mevcut eğitici seçeneği; kod değişmez.
- **çıkarım sarmalayıcısı:** M9 nesline ait yeni kod; M8'in `frozen_policy`/`sim_ledger` yolu bit-eş kalır.
- **eğitim kancası:** `m3_runner`'a varsayılanı kapalı seçenek; M8 koşusu bit-eş kalmalı (`test_marl_m3`).
- **ortam:** `marl/` çekirdeği. Nesil sürümlü kod, S2/S3 eşliği ve `phase-10-m2-design.md` güncellemesi ister (plan §4
  F2, 2. kademe).

**Katmanlar** (Fable kapısı, §7). Aile bölünmez: 6 aday, tek Holm düzeltmesi (§3). Adlandırma iki katmanlıdır:
- **Eğitim katmanı:** AD2, AD6a, AD6b. Politikanın kendisini değiştirir.
- **Yürütme katmanı:** AD3, AD4, AD5. Çıkarım sarmalayıcısıdır; M8'in dondurulmuş politikalarına da aynen uygulanabilir.

**Kapsam notu (K-F12-1).** K-F12-1 "daha iyi bir eğitim süreci" der. M9'un bir yürütme katmanı içerip içeremeyeceğini
kullanıcı belirler. **Karar (2026-12-17, kullanıcı; plan K-F12-8): içerebilir.** İleri sınamada M8 politikaları aynı
sarmalayıcıyla da raporlanır. Aile 6 aday olarak kalır. ("İçeremez" kararında AD3–AD5 aileden çıkacak ve Holm ailesi
3 aday olacaktı.)

### 2.1 Taban

**AD1, son nokta** (iterasyon 100; doğrulamada seçim yapılmaz) elemeye girmez, ortak tabandır. Dayanağı F1 Tablo 3'ün
önceden yazılan sonucudur: `secim_yararsiz` ise tek yıllık argmax yerine son nokta. F3, M8 seçim kuralıyla
karşılaştırmayı 12 tohum ve iki pencereyle tekrarlar. Bu karşılaştırma betimseldir ve çapraz yarı ölçüsüyle yapılır.

### 2.2 Eğitimsiz adaylar (F3a; mevcut politikalarla, yeniden eğitim yok)

| Aday | Ne | Dayanak | Kod etkisi |
|---|---|---|---|
| AD2 | **Sabit erken nokta:** iterasyon 50 (bütçenin yarısı), seçimsiz | 1 (B satırı: erken durdurma), 7 | seçim kuralı |
| AD3 | **Kontrol noktası ortalaması:** son 5 noktanın (60–100) hedef ağırlıklarının günlük ortalaması | 1 (B satırı), 2, 5 | çıkarım sarmalayıcısı |
| AD4 | **Tohum topluluğu:** 4 tohumun son nokta politikalarının hedef ağırlıklarının günlük ortalaması; ayrık gruplar koşudan önce sabit: {201–204}, {205–208}, {209–212} | 1 (B satırı: topluluk), 5 | çıkarım sarmalayıcısı |
| AD5 | **Uygulama yumuşatması:** yürütülen hedef = w̃ + η (politika hedefi − w̃), η = 0,25; son nokta politikasına sonradan | 3, 5 | çıkarım sarmalayıcısı (M9 nesli; ortam değişmez) |

Notlar:
- **Betimsel kaynak.** AD2'nin "50"si ve AD3'ün "son 5"i 2020 eğrisi (bulgu 7) görüldükten sonra seçildi. Bu yüzden
  ikisinin 2019 sonucu daha değerlidir.
- **Dağılım dışı girdi.** AD3–AD5'te gözlem, gerçekte yürütülen ağırlığı taşır. Politika bu durumları eğitimde görmedi.
  Bu yüzden okuma asimetriktir:
  - olumlu sonuç bilgi verir;
  - olumsuz sonuç "bu yolla sınanamadı" diye yazılır, "atıldı" diye değil (§3).
- **AD4 birimi, tabanı ve maliyeti.** Çıkarım birimi tek tohum değil, gruptur. Grubun tabanı, dört üyesinin AD1
  Sharpe'larının ortalamasıdır; eşli fark = topluluk Sharpe'ı − bu ortalama. Topluluğun portföyü ortamda kendi devriyle
  yürütülür; maliyet üyelerin maliyet ortalamasından değil, topluluğun kendi devrinden hesaplanır.
- **AD3 ve AD4'te ortalama etkisi.** Hedef ağırlıkların ortalamasının maliyetsiz getirisi, üyelerin maliyetsiz
  getirilerinin ortalamasına yaklaşık eşittir. Ortalama getiri aynı kalıp oynaklık düşerse maliyetsiz Sharpe da mekanik
  olarak yükselir (akıl yürütme, ölçülmedi). Bu, konuşlandırılan portföyün gerçek bir faydasıdır ama "daha iyi öğrenme"
  değildir. Maliyetsiz test bunu ayırmaz; bu iki aday ayrı bir etiket alır (§3, "ortalama/çeşitlenme bileşeni").
- **AD5 sırası.**
  1. Kaymış ağırlık w̃ açılışta bilinir (`marl/accounting.py`). η-karışımı tam orada yapılır.
  2. Karışıma tek bir `weights.project` uygulanır: bant, taban açılışta satış engeli, sınırlar.

  Bu sıra ortamın kendi yürütme noktasıyla aynıdır; ileriye bakma yolu yoktur. Bantla ve satış engeliyle etkileşim
  ölçülür: engelli hücre sayısı ve bant içi kalan işlem payı betimsel raporlanır.
- **η'nın gerekçesi** (koşudan önce). Politika hedefleri günden güne ilişkisizse, η = 0,25 günlük devri M8'in ~0,30'undan
  ~0,07'ye indirir. Bu, 1/N'in ~0,012'sine logaritmik ölçekte yaklaşık yarı yoldur. Tek değer, tek denemedir.
- **Hedef ağırlıklar.** `weights.target_weights` ile kurulur, ortalaması alınır, `weights.project` bir kez uygulanır.
  Muhasebe `accounting.step_fractional`'dır.

### 2.3 Eğitimli adaylar (F3b)

| Aday | Ne | Dayanak | Kod etkisi |
|---|---|---|---|
| AD6a / AD6b | **Eğitimde maliyet şişirme:** eğitim `--cost-bps 40` / `60`; değerlendirme 20 bps (birincil) ve 40 bps (duyarlılık, betimsel) | 3, 5 | yapılandırma |
| AD7 | **KL ile erken durdurma:** bir iterasyonun epoch döngüsü ortak KL hedefi aşılınca kesilir | 6 | eğitim kancası |
| AD8 | **Ortamda yumuşatmayla eğitim** (AD5'in eğitilmiş hâli) | 5 | ortam |

- **AD6 gerekçesi** (koşudan önce).
  - 60 bps'de M8 politikasının bugünkü devriyle (~0,30) günlük maliyeti ~9e-4 olur. Bu, eğitim penceresindeki brüt fazla
    getirisinin (~1,05e-3, portföy düzeyi) %85'idir; 20 bps'de %29. Böylece devir azaltmak ödülde birinci dereceden önem
    kazanır.
  - 40 bps ara değerdir. İkisi iki ayrı denemedir.
- **AD6'nın nakit köşesi riski.** Ödül fazla getiridir, nakdin fazla getirisi 0'dır. Maliyet baskınsa politika nakde ya da
  hareketsizliğe kayabilir. Nakit ağırlığı ve devir her iki pencerede raporlanır.
- **AD7 M9 ana kolu için gerekli değil.** M-none'un ilk güncellemesi güven bölgesi içinde (bulgu 6). AD7, F3'te bir kez
  aile dışı **betimsel teşhis** olarak koşulur (Fable kapısı, §7). Amacı F1 §6.4'teki M8 sınırlılık notunu kapatmaktır:
  - 2021 katı, S-esm, F1'in S-esm tohumları (s201–204), F1 dinamik kaydıyla. Kontrol, F1'in aynı tohumlu kayıtlarıdır.
  - Okuma F1 Tablo 1 etiketiyle (eğitim verisine uyum, 2020) ve ilk iterasyonun KL'siyle yapılır.
  - S-esm'i belirgin değiştirirse (etiket C'den başka) M9'a yalnız betimsel kol olarak girer; doğrulayıcı kol olmaz.
  - **Kural** (ortak KL, 30 boyutlu ortak eylem üzerinden): hedef 0,10. Bir gradyan adımından sonra yaklaşık ortak KL
    0,15'i aşarsa o iterasyonun kalan adımları atlanır. İterasyon başına atlanan adım payı kaydedilir.
  - **Eşiğin gerekçesi.** F1 Tablo 2, S-esm'in kararlı bölgesinde iterasyon sonu KL'sini boyut başına 0,0012–0,0021 verir
    (`f1_lib.optimization_flags`: `kl_last` / eylem boyutu, iterasyon 51–100 medyanı). Bu, ortak KL olarak 0,036–0,063
    eder. 0,15 bunun 2,4–4 katıdır ve sıçramanın (30–300) çok altındadır. Böylece teşhis kararlı bölgeyi kısmadan yalnız
    sıçramayı ayırır. Tek değer, tek deneme. (v0.4 ilk yazımında hedef 0,03 / durdurma 0,045'ti: kararlı bölgede de sürekli
    bağlardı. Gerekçesi de M-none'un ajan başına tek boyutlu KL'sini S-esm'in ortak KL'siyle kıyaslıyordu; Fable onayında
    düzeltildi, §7.)
  - **Ön sonda.** F1 kaydında S-esm'in ilk iterasyon KL'si adım adım büyür (ilk 0, ortalama 133, son 293; 10 tam parti
    adımı). Tek adımın KL'si kayıtlı değil. Önce tek iterasyonluk bir sonda, erken durdurma olmadan, adım başına KL'yi
    ölçer. Sonda s201 tohumuyla koşulur, yalnız KL okur, başarım okumaz; bu yüzden deneme sayılmaz.
    - İlk güncellemeden sonraki KL durdurma eşiğinin 10 katını (1,5) aşarsa epoch düzeyinde durdurma sıçramayı
      önleyemez. Bu durumda AD7 "bu yolla sınanamadı" yazılır ve dört tohumluk koşu yapılmaz.
    - Aşmazsa dört tohumluk teşhis koşulur.
- **AD8 koşulu.** AD8 ikinci tur adayıdır (ortam değişikliği, ayrı danışma; tur sınırı §3). AD5 öneri çıkarsa ikinci
  turda ilk sıradadır. AD5 "sınanamadı" çıkarsa AD8 kanıtsız sayılmaz, ikinci tur listesinde kalır.

### 2.4 Referanslar

- **F3'te ikincil taban: politikadan türetilmiş sabit portföy.** Her tohum için, kendi katının eğitim penceresi ağırlık
  ortalaması her gün aynı hedefe dengelenir. Aynı maliyet ve pencerede kurulur, ileriye bakmaz, betimseldir.
  - Bütün adaylar (AD2–AD6) kendi sabit portföylerine karşı da raporlanır (okuma tablosu O2/O3, §3).
  - Bir aday sabit portföyü geçemiyorsa, politikanın günlük kararı ortalama eğilimin üstüne bir şey eklemiyor demektir.
- **F4 için zorunlu** (plan F4): M8 yapılandırmasının yeniden koşusu (kontrol), eğitimsiz referans, boş kol.
- **Kural portföyleri** (1/N, minvar, HRP): M8'deki gibi.
- **Sabit portföy F4'te betimsel referans kolu olur** (Fable kapısı, §7; v0.3'te açık soruydu). Yürütme katmanı adayları
  ona yakınsadığı için M9'un en dürüst kıyası odur. Koşulları:
  - (a) 2019'da da aynı yönde olmalı;
  - (b) tohum ya da grup başına kendi eğitim penceresinden kurulmalı ve dondurma tarihinde sabitlenmeli;
  - (c) aynı maliyet ve pencerede ölçülmeli;
  - (d) betimsel kalmalı.

  **Beyan:** evren geriye dönük sabit bir listedir (M2 bilinen sınırlılığı). Örneklem içi kazanan hisselere eğilim, bu
  evrende hayatta kalma yanlılığıyla şişebilir.
- **SARL karşılaştırma kolu M9'da doğrulayıcı kol olmaz** (Fable kapısı; v0.3'te açık soruydu). 126 seansta ~0,25
  Sharpe'lık güç bir kol farkını daha taşımaz; MARL ↔ SARL sorusu M8'e aittir. AD7 teşhisi (§2.3) S-esm'i belirgin
  değiştirirse M9'a betimsel kol olarak girer.

### 2.5 Aday olmayanlar (ilk tur)

- **Daha uzun eğitim, daha çok epoch, mini parti** (daha çok optimizasyon): B satırına göre daha uzun eğitim yok. F1
  eğitim eğrisi yükselirken 2020 yatay kalıyor.
- **lr, `init_std`, entropi ya da std tabanı:**
  - Bulgu 6'nın göstergesi yalnız ortak eylemli kollarda; M-none'da yok.
  - Bulgu 7 betimsel ve keşfin daralması 2020 kazancını sınırlıyor diye bir işaret yok.
  - "Daha az uyum" yönünü AD2 eğitimsiz sınıyor; daha küçük lr büyük ölçüde onunla örtüşür.
  - İkinci tur adayıdır (hakem-rl önerisi AD9; §7).
- **Ödül ölçeği ve α:** ödül ayrışımında α terimi ihmal edilebilir (< 1e-5 günlük).
- **Ağırlık azaltma, gözlem gürültüsü:** B satırının "düzenlileştirme" adayı. İkisi de kod ister ve F1'de doğrudan bir
  gösterge yok. İkinci tur adayı.
- **İşlem yapmama bandı ve seyrek dengeleme** (F1 §6.5'in saydığı üç devir denetiminden ikisi): AD5 ile aynı mekanizmanın
  (devir denetimi) başka parametrizasyonlarıdır. Bant genişliği ya da dengeleme aralığı için kanıta dayalı bir değer yok
  ve her değer ayrı bir deneme olur; AD5'in η'sı ise devir hedefinden önceden türetildi (§2.2). Bant `weights.Constraints`
  içinde zaten var (varsayılanı kapalı). AD5 "maliyet/yürütme" etiketiyle geçerse ikisi ikinci tur alternatifidir.
- **Yeni gözlem öznitelikleri:** sonda sinyal bulmadı. Yeni gözlem "daha iyi eğitim süreci" değil, başka bir araştırma
  sorusudur (K-F12-1 kapsamı dışında).

## 3. Eleme protokolü (F3; koşudan önce)

**Birimler ve politikalar**
- **Birincil birim:** M-none tohumları s201–212, iki pencerede de 12 tohum.
  - 2021 katında M8 koşuları kullanılır (10 kontrol noktası diskte).
  - İç katta M8 yapılandırması `--train-end 2018-12-31` ile eğitilir (12 koşu). Norm istatistikleri koşunun kendi eğitim
    penceresinden kurulur (`marl/env.py:74–79`, B9).
- **Replikasyon (betimsel):** 2021 katında boş kol (s213–224). Yapılandırması M-none ile aynıdır (M8 tasarımı K-M8-3),
  ayrı raporlanır, kapıya girmez.
- **AD4 birimi:** 4 tohumluk ayrık gruplar, her pencerede 3 grup. Üç birimle birim örneklemesi dejenere olur (az sayıda
  ayrık sonuç, kaba p). Bu yüzden AD4'ün bootstrap'ı yalnız gün bloklarını örnekler, gruplar sabit kalır; tohum yayılımı
  bu adayın p'sine girmez (beyan).
- **Eğitimli adaylar:** AD6a ve AD6b iki pencerede s201–212 ile eğitilir. Kontrolü, aynı tohumla 20 bps'de eğitilmiş
  koşunun son noktasıdır: 2021 katında M8 koşusu, iç katta iç kat kontrolü.

**Ölçü.** Pencere başına, birimler üzerinden ortalama eşli Sharpe farkı (aday − taban). Taban AD1'dir; AD6'da aynı
tohumun 20 bps kontrolüdür. Fazla getiri Sharpe'ı:
- birincil 20 bps;
- maliyetsiz, mekanizma etiketi için.

**Belirsizlik: iki düzeyli bootstrap.**
- Pencerenin günleri 10 seanslık bloklar hâlinde yerine koyarak örneklenir; aynı bloklar bütün birimlere ve iki
  stratejiye uygulanır, eşleme korunur.
- Birimler yerine koyarak örneklenir (AD4 hariç; yukarıda).
- Her yeniden örneklemde her birimin iki stratejisinin Sharpe'ı örneklenen günlerden **yeniden hesaplanır**. İstatistik,
  örneklenen birimler üzerinden ortalama eşli farktır.
- **Bütün adaylar aynı örnekleme indekslerini kullanır** (aynı gün blokları, aynı birim çekilişleri). p'ler bu yüzden
  ilişkilidir; Holm bağımlılık altında da geçerlidir.
- B = 10.000, tohum 0. Holm'un en sıkı eşiği 0,10 / 6 ≈ 0,0167; p çözünürlüğü 1e-4.
- Blok uzunluğu 10 seanstır. 5 ve 20 seanslık bloklarla p ayrıca hesaplanır ve betimsel raporlanır; kapı 10 seansla
  kalır.
- Tek yönlü p = bootstrap istatistiklerinin ≤ 0 payı (yüzdelik yöntemi; merkezleme yok).

Bu, piyasa yolunun yıl içi şansını ve tohum yayılımını birlikte taşır. Yıllar arası şansı taşımaz: her pencerede tek yıl
vardır.

**Kapı (öneri, kanıt değil)**
- Aile: AD2, AD3, AD4, AD5, AD6a, AD6b (6 aday).
- Bir aday M9 ön kaydına **öneri** olarak taşınır, ancak:
  1. **2019'da**, 20 bps farkının tek yönlü p'si Holm düzeltmesiyle (6 aday) ≤ 0,10;
  2. **VE 2020'de** nokta tahmini > 0.
- **Mekanizma etiketi:**
  - etiket betimseldir, kapı değildir;
  - aynı test maliyetsiz Sharpe'ta 2019'da düzeltmesiz p ≤ 0,10 ise AD2, AD5, AD6a ve AD6b için **"getiri bileşeni"**;
    AD3 ve AD4 için **"ortalama/çeşitlenme bileşeni"** (§2.2: ortalama almak maliyetsiz Sharpe'ı mekanik olarak
    yükseltebilir, bu iki adayda "getiri bileşeni" "daha iyi öğrenme" diye okunamaz);
  - değilse **"maliyet/yürütme bileşeni"**;
  - AD3 ve AD4 için betimsel ek: üyelerin maliyetsiz günlük getirilerinin ortalamasından kurulan serinin Sharpe'ı. Salt
    ortalama etkisinin kazancın ne kadarını açıkladığını gösterir.

  Taşınan şey ne olduğuyla adlandırılır.
- **Betimsel raporlananlar:**
  - pozitif birim payı;
  - devir, nakit, etkin hisse;
  - kendi sabit portföyüne karşı fark (bütün adaylar);
  - AD5'in eğitimsiz politikaya (F0'ın eğitimsiz referansı) uygulanmış hâli: kazanç aynıysa fayda eğitimden değil,
    sarmalayıcıdan gelir (CPU; deneme kaydında betimsel satır);
  - AD6'da 40 bps değerlendirmesi;
  - 2019 ve 2020'nin risksiz faiz düzeyi. Panel `rf`'ine göre 2019 yıllık ~%19, 2020 ~%10; yüksek faizli yılda fazla
    getiri Sharpe'ları küçüktür.
- **Beklenen yanlış öneri:** bütün adayların etkisi sıfırsa, 2019 kapısının aile hata oranı ≤ 0,10'dur. 2020 koşulu
  ek korumadır, ama sayısal sınır verilmez: iki pencere tohumları ve eğitim verisinin ~%85'ini paylaşır, AD2/AD3'ün
  parametreleri 2020 eğrisinden seçildi ve adaylar aynı politikalardan türer. İşaretler ilişkilidir.
- **Güç beyanı** (iki tür fark):
  - **getiri kaynaklı** farklarda belirsizlik çoğunlukla piyasa yolundan gelir; her pencerede tek piyasa yılı var. ~0,3
    Sharpe'tan küçük etkilerin geçmesi beklenmez;
  - **maliyet kaynaklı** farklarda (devir düşüşü) eşli belirsizlik çok daha dardır, çünkü maliyet tasarrufu günden güne
    neredeyse sabittir. AD5'in mekanik olarak geçmesi beklenir (beklenti, ölçüm değil). Bu yüzden AD5'te asıl bilgi
    veren ölçüler maliyetsiz fark ve sabit portföye farktır;
  - geçmeyen aday için "saptanmadı" yazılır, "yok" değil;
  - (v0.4.1) Holm eşiğinde ölçülen güç §3.1'de: iki düzeyli yöntem en sıkı eşikte bu beklentiden belirgin biçimde
    güçsüzdür. Bu paragraftaki aile hatası cümlesi de §3.1'de daraltıldı.
- **Dağılım dışı adaylar** (AD3–AD5) için olumsuz sonuç "bu yolla sınanamadı" diye yazılır.
- **Birleşik yapılandırma.** Birden çok aday öneri çıkarsa, birleşimleri aynı kapıyla bir kez daha elenir ve bu ayrı bir
  deneme sayılır. Etkilerin toplanabilir olduğu varsayılmaz.
- **M8 seçim kuralı ↔ AD1:** çapraz yarı ölçüsüyle, iki pencerede, betimsel. Kapıya girmez.

**Okuma tablosu (koşudan önce; Fable kapısı).** "Geçer" = 2019 Holm kapısı ve 2020 işareti. "Kendi sabit portföyü":
adayın politikasından (AD3'te noktaların, AD4'te grubun ortalanmış hedefleriyle) eğitim penceresinde kurulan sabit
portföy (§2.4, F1 Tablo 6 ile aynı kurulum); AD5'te politika değişmediği için AD1'inkidir.

| # | Durum | Okuma | M9 ön kaydına |
|---|---|---|---|
| O1 | Hiçbir aday geçmez | "Bu turda öneri saptanmadı"; dağılım dışı adaylarda "bu yolla sınanamadı" | M9 = AD1 (M8 yapılandırması, son nokta). İkinci tur varsayılan değildir (tur sınırı) |
| O2 | Aday geçer; 20 bps Sharpe'ı iki pencerede de kendi sabit portföyünün üstünde | Etiket mekanizma kuralından | Öneri olarak taşınır |
| O3 | Aday geçer ama en az bir pencerede kendi sabit portföyünün altında | Etiket **"günlük karar katkısı saptanmadı"**: günlük karar ortalama eğilimin üstüne bir şey eklemiyor. Katman adı §2'den gelir (eğitim ya da yürütme) | Öneri olarak taşınır; sabit portföy F4'te betimsel referans kolu olur (§2.4) |
| O4 | Birden çok aday geçer | Birleşim aynı kapıyla bir kez elenir ve ayrı deneme sayılır. Bileşenler aynı pencerede seçildiği için birleşimin kapısı bağımsız değildir (beyan) | Birleşim geçerse birleşim; geçmezse tercih sırasıyla tek aday (aşağıda) |

- **O2/O3 ayrımı nokta tahminine dayanır**, belirsizlik taşımaz (beyan). Temkinli yöndedir ve kapı değildir.
- **Tercih sırası** (O4): önce O2'deki aday O3'tekine tercih edilir; eşitlikte Holm p'si en küçük olan. Yalnız p'ye
  bakmak öngörülebilir biçimde AD5'i seçerdi, çünkü maliyet kaynaklı farkın p'si mekanik olarak dardır (güç beyanı).
- **Birleşim tanımı:** AD2 ile AD3 (ikisi de kontrol noktası seçimi) ve AD6a ile AD6b (iki eğitim maliyeti) birlikte
  uygulanamaz. Birbirini dışlayan bir çiftin ikisi de geçerse, aynı tercih sırasıyla biri alınır. Birleşim tek bir
  yapılandırmadır.

**Tur sınırı.** İlk tur okunduktan sonra 2019 ve 2020 görülmüş pencerelerdir; ikinci turun kapısı ilk turla aynı güçte
sayılamaz.
- İkinci tur varsayılan değildir. Açılırsa en çok bir kez açılır ve yalnız bu belgede ilk turdan önce adı yazılmış
  adaylarla sınırlıdır: AD8, AD9 (`init_std`/lr), ağırlık azaltma, gözlem gürültüsü, işlem yapmama bandı, seyrek
  dengeleme (§2.3, §2.5).
- Aday başına tek değer; ikinci tur en çok 6 yapılandırmadır. "Bir tur" parametre ızgarasıyla şişirilmez.
- Ayrı bir belge sürümü ve danışmayla açılır. Kapı kuralı aynıdır ama sonuç **"görülmüş pencerede öneri"** diye
  etiketlenir.
- DSR'ın N'i iki turu birlikte sayar. Üçüncü tur yoktur; ikinci turdan sonra M9 dondurulur.

**Deneme kaydı (M9 DSR'ı için)** `measurements/phase12-f3/trials.jsonl` (yalnız eklenir):
- **Satır = yapılandırma × pencere.** Alanlar:
  - yapılandırma;
  - pencere;
  - birimler;
  - birim başına 20 bps ve maliyetsiz Sharpe;
  - ortalama;
  - "betimsel kaynaklı" işareti;
  - günlük getiri serisinin dosyası ve SHA'sı.

  Seriler `results/` altında tutulur, özetleri arşivlenir. DSR'ın V'si (denemeler arası Sharpe varyansı) bu satırlardan
  hesaplanır.
- **Önceki denemeler** ayrı alanda sayılır (`prior`), değerleriyle (`f0_reading.json`, `f1_summary.json`, `probe.json`):
  - F0'ın 2021 katında 2020'yi okuyan kolları: 6 kol, eğitilmiş ve eğitimsiz;
  - F1'in seçim ızgaraları (10 ve 41 nokta, çapraz yarı);
  - F1b sondasının beşli fark stratejileri (ridge, HGB; 2019 ve 2020).
  - M8'in kendi denemeleri: ön kayıtlı yapılandırmalar × seçim kuralı (M8 tasarımı §6, DSR N tanımı). Aynı veri
    üzerindedir; M9'un DSR'ında sayılır.
  - M8 boyut ölçümü: tohum 101–106 × 10 kontrol noktası; 2019 doğrulama Sharpe'ları ve seçilen noktanın 2020 Sharpe'ı
    (`measurements/phase10-m8/noise_size.json` ve koşuların `eval/fold_eval.json`'u). Aynı iç kat, aynı yapılandırma.
- **DSR'ın N'i** önceki denemeleri ve F3 satırlarını birlikte sayar. **N bir alt sınırdır** (M8 tasarımı §6.5'teki
  ilkeyle): M2–M7 geliştirmesi 2019 ve 2020'yi okudu, ama bu denemeler tek bir kayıtlı kaynakta sayılı değil. `prior`'a
  giremezler; beyan edilir. Sonuç metnine (§6) şu cümle girer: "N alt sınır olduğu için DSR iyimser yöndedir."
- K-F12-3 duman koşuları ayrı tutulur.
- İlk tur F3: 6 aday × 2 pencere, + AD1 ↔ M8 seçimi × 2, + sabit portföy × 2 = 16 satır. Betimsel ek satırlar:
  AD5-eğitimsiz × 2 ve AD7 teşhisi × 1 (ön sondada durursa yazılmaz). Betimsel satırlar da N'e girer.

**Veri notları (beyan)**
- `m8-v1` panel yamasının kesik çubuk adımı yıl sınırı koymaz (M2 tasarımı §6.1, KARAR madde 3). Yama yerel ölçeği
  merkezi medyanla kurar ve birkaç gün ileriye bakar. Bu bütün adaylarda ve tabanlarda ortaktır; aday − taban farkına
  etkisi ölçülmedi. Mutlak Sharpe düzeyleri ve sabit portföy de bundan etkilenebilir.
- 2018'in kur şoku, iç katın eğitim penceresinin sonundadır. 2019 tek rejimdir.

**Bütçe**
- İç kat kontrolü 12 koşu + AD6 2 değer × 2 pencere × 12 tohum = 48 koşu. Toplam 60 koşu, M8 hızında ~2,3 saat GPU.
- İç kat eşlik koşusu (tohum 101) 1 koşu. AD7 ön sondası tek iterasyon; sondadan geçerse AD7 teşhisi 4 koşu, ~1 saat.
- Eğitimsiz eleme CPU'da, ~1 saat (B = 10.000 bootstrap dahil).

**Sıra**
1. Kod: pencere bekçisi, eleme kodu, bootstrap ve Holm, deneme kaydı, okuyucu betik.
2. Koşu öncesi denetimler (Fable kapısı; hepsi geçmeden koşu yok):
   - **bekçinin olumsuz testi:** iç katta 2020 satırı, 2021 katında test satırı istenince hata;
   - **değerlendirici eşliği:** kimlik sarmalayıcılarla (η = 1, tek üyeli topluluk, tek noktalı ortalama) AD1'in 2021
     katındaki Sharpe'ları F0 arşivindekilerle bit-eş (20 bps ve maliyetsiz, iki pencere);
   - **iç kat eşliği:** eğitim sarmalayıcısı tohum 101 ile M8 boyut ölçümünün koşusunu yeniden üretir (kontrol noktaları
     bit-eş);
   - **AD6:** değerlendirme maliyeti eğitim maliyetinden bağımsız; `--cost-bps 20` ile M8 yapılandırması bit-eş;
   - **bootstrap ve Holm:** sentetik veride boş durumda reddetme oranı nominal düzeye yakın, ekilmiş etki yakalanır
     (v0.4.1: ilk ölçüt yazıldığı hâliyle tutmadı, oran nominalin altında; sapma kararı §3.1);
   - duman yalnız eğitim penceresinde ya da sentetik veride.
3. Bu belge, okuyucu betik ve doldurulmuş `prior` commit'lenir; koşular temiz ağaçtan yapılır, commit SHA'sı kaydedilir.
4. GPU: iç kat kontrolü ve AD6; AD7 ön sondası, geçerse AD7 teşhisi.
5. CPU: eğitimsiz eleme iki pencerede; AD5-eğitimsiz.
6. Okuma: önce kapı, sonra okuma tablosu, sonra betimsel.
7. İkinci tur yalnız tur sınırıyla.

### 3.1 Koşu öncesi denetimler ve kod yazımında netleştirmeler (v0.4.1, koşudan önce)

Kod:
- `scripts/marl/f3_lib.py`: bekçi, sarmalayıcılar, bootstrap, kapı, okuma tablosu.
- `run_f3_train.py`: eğitim.
- `f3_untrained.py`: eğitimsiz ağırlıklar, venv-marl, F0 kurulumuyla.
- `run_f3_eval.py`: günlük seriler; Sharpe yazdırmaz.
- `read_f3.py`: okuma.
- `f3_prior.py`: `prior` (`measurements/phase12-f3/prior.json`).
- `f3_boot_null.py`: bootstrap denetimi (boyut ve Holm eşiğinde güç).
- `f3_ad7.py`: AD7 teşhisi (venv-marl; F1 betiğine dokunmadan eğitim kurulumuna kanca takar).

Test `tests/test_f3_lib.py`, 9 kontrol.

**Denetim sonuçları** (§3 Sıra 2):

| Denetim | Sonuç | Kaynak |
|---|---|---|
| Bekçinin olumsuz testi | Şunlar reddedilir: 'test' adı, kat sınırı ötesi satır (iç katta 2020, 2021 katında test satırı), bilinmeyen kat, başka katın politikası, yanlış maliyet. Kesilmiş panelde defter sınır ötesine adım atamaz | `test_f3_lib` 2 |
| Değerlendirici eşliği | Kimlik sarmalayıcılarıyla AD1, 2021 katında F0 arşiviyle 24/24 bit-eş: 20 bps ve maliyetsiz Sharpe, gün sayısı, iki pencere. Eğitimsiz ağırlıklar F0'ın "init" değerleriyle 24/24 bit-eş. Temiz ağaçtan yeniden koşuldu (commit a9cb0ff; kod SHA kümesi genişletildikten sonra) | `measurements/phase12-f3/parity.json` |
| İç kat eşliği | Eğitim sarmalayıcısı tohum 101'de M8 boyut ölçümünün 10 kontrol noktasını bit-eş üretti (`params_sha` 10/10, son politika, panel). Değerlendirici iç kat penceresinde boyut ölçümünün kayıtlı 2019 Sharpe'larını 20/20 bit-eş üretti (iki dizin × 10 nokta) | `train_manifest.json`, `parity.json` |
| AD6 | Eğitim komutu M8 komutuyla birebir aynı, yalnız `--cost-bps` farklı. Değerlendirme maliyeti eğitimden bağımsız: defter 20 bps'de kurulur, 40 bps D4 yeniden fiyatlamasıyla | `test_f3_lib` 1a |
| Bootstrap ve Holm | Ekilmiş etki yakalanır, Holm el hesabı tutar. **Boş durumda yöntem temkinli, Holm eşiğinde gücü düşük** (aşağıda) | `test_f3_lib` 4, `boot_null_sim.json` |

**Bootstrap bulgusu** (`measurements/phase12-f3/boot_null_sim.json`; temiz ağaç, commit 88a36fe).
Kurulum: aday ve taban aynı dağılımdan; 12 birim, 250 gün, blok 10, B = 1000, 300 tekrar (0,10'da MC SE ~0,017). Her
tekrarda gün indisleri ve birim çekilişleri yeniden çekilir. İki eşik: nominal 0,10 ve Holm'un en sıkı eşiği
0,10 / 6 ≈ 0,0167.
- Neden (akıl yürütme): birimler arası yayılımın bir kısmı aynı günlük gürültüden gelir. Gün ve birim yeniden örneklemesi
  bu bileşeni iki kez sayar. Temkinlilik iddiası yalnız bu ölçüme dayanır.
- Literatür: satır ve sütunu ayrı yeniden örnekleyen bootstrap, çapraz ve dengesiz rastgele etkili veri için Owen (2007)'de
  incelenir (*Ann. Appl. Stat.* 1(2):386–411, DOI 10.1214/07-AOAS122). Özete göre bu yöntem ortalama tutarlılık
  özelliği taşır. Özet temkinlilikten ya da varyansın fazla tahmin edilmesinden söz etmez. Tam metin okunmadı.
- Alternatifler nominali aşıyor. Yalnız gün blokları (birimler sabit) AD4'ün yöntemidir: tohum etkisi varken nominali
  aşar. Yalnız birim çekilişi sınanan bütün senaryolarda nominalin üstündedir.

Boş durumda red oranı (eşik 0,10 / 0,0167):

| Boş senaryo | İki düzeyli | Yalnız gün | Yalnız birim |
|---|---|---|---|
| S1 saf gürültü | 0,017 / 0,000 | 0,093 / 0,010 | 0,140 / 0,043 |
| S2 tohum etkisi = gürültü | 0,040 / 0,000 | 0,137 / 0,043 | 0,120 / 0,037 |
| S3 tohum etkisi baskın | 0,077 / 0,003 | 0,273 / 0,170 | 0,107 / 0,013 |
| S4 piyasa duyarlılığı farkı | 0,030 / 0,000 | 0,127 / 0,030 | 0,143 / 0,047 |
| S5 karma | 0,043 / 0,003 | 0,160 / 0,053 | 0,130 / 0,043 |

Güç: adaya yıllık Sharpe cinsinden sabit etki eklenir, oranlar 0,10 / 0,0167 eşiklerinde:

| Senaryo, etki | İki düzeyli | Yalnız gün | Yalnız birim |
|---|---|---|---|
| S1 saf gürültü, 0,15 | 0,443 / 0,060 | 0,750 / 0,447 | 0,777 / 0,490 |
| S1 saf gürültü, 0,25 | 0,870 / 0,403 | 0,980 / 0,883 | 0,987 / 0,880 |
| S2 tohum etkisi = gürültü, 0,15 | 0,407 / 0,073 | 0,697 / 0,440 | 0,627 / 0,390 |
| S2 tohum etkisi = gürültü, 0,25 | 0,783 / 0,337 | 0,957 / 0,823 | 0,920 / 0,760 |

- Sınır: günler bağımsız ve Gauss; otokorelasyon ve oynaklık kümelenmesi yok. Oranlar bu gürültü düzeyine özgüdür.
- S4'te aday ve taban tam değiştirilebilir değil: adayın oynaklığı ~%1 yüksek. Etkisi ihmal edilebilir.

**Karar (Fable kapısı, §7 #34–#45).** İki düzeyli yöntem korunur; temkinliliği ve güç kaybı beyan edilir.
- Gerekçe:
  - yöntem v0.4'te sabitlendi; sapma temkinli yönde ve hiçbir aday verisi görülmedi;
  - iki tek düzeyli alternatif sınanan senaryolarda nominali aşıyor;
  - koşudan önce yeni bir yöntemi kalibre etmek yeni bir serbestlik derecesi açar.
- Bedeli güçtür. Boş durumda iki düzeyli yöntem 0,10'da 0,017–0,077 reddeder, en sıkı Holm eşiğinde en çok
  0,003. Saf gürültüde (S1) en sıkı eşikte 0,25 Sharpe'lık etkiyi 0,403, 0,15'lik etkiyi 0,060 oranında
  yakalar; S2'de 0,25 için 0,337. §3'teki güç beyanı ("~0,3 Sharpe'tan küçük etkilerin geçmesi beklenmez") bu
  ölçüme göre iyimserdir.
- §3 Sıra 2'deki ölçüt ("boş durumda reddetme oranı nominal düzeye yakın") yazıldığı hâliyle tutmadı. Bu bir sapma
  kararıdır; v0.5 gerektirmez, çünkü kapı kuralı değişmedi. `test_f3_lib` 4'ün eşiği bu karara bağlıdır: boş durumda red
  oranı ≤ 0,14 (nominal + MC payı) ve ekilmiş etki yakalanır.
- **Aile hatası iddiası daraltılır** (§3 "Beklenen yanlış öneri"):
  - beş aday (tohum birimi, iki düzeyli yöntem) için sınanan senaryolarda temkinlidir;
  - AD4 (grup birimi, yalnız gün blokları) için yalnız "bu üç grupta etki sıfır" koşullu boş durumunda nominaldir.
    Tohum etkisi varken nominali aşabilir (S2–S3, yalnız gün sütunu);
  - "nominali aşmaz" ifadesi yalnız benzetimin senaryolarıyla sınırlıdır.
- **AD4 beyanı** (AD5 beyanının eşi): AD4'ün kapısı diğer beşinden mekanik olarak gevşektir. O4 tercih sırasındaki "en
  küçük Holm p" AD4'ü kayırabilir. AD4 geçerse okumada bu beyan yanında yazılır.
- **Betimsel tek düzeyli p'ler:** her aday için yalnız gün ve yalnız birim p'si raporlanır (blok 10, 20 bps, iki
  pencere). Kapıya girmezler. O1 çıkarsa "saptanmadı; kapı temkinli" okumasının dayanağı bunlardır.

**Netleştirmeler** (kural değişmedi; kodda karşılığı olan tanımlar):
1. **Birleşim kapısı (O4):**
   - birleşim tek denemedir, m = 1, Holm yok;
   - kapı: 2019 tek yönlü p ≤ 0,10 ve 2020 nokta tahmini > 0;
   - taban AD1; birleşim AD4 içeriyorsa birim gruptur;
   - m = 1, "aynı kapı"nın olası okumalarının en gevşeğidir (alternatif m = 7: altı aday ve birleşim). Bileşenler aynı
     pencerede seçildiği için birleşim neredeyse mekanik geçer. Sonuçtan önce seçildiği için kalır; en gevşek okuma
     olarak beyan edilir;
   - birleşim de adaylar gibi adlandırılır: mekanizma etiketi (2019 maliyetsiz, düzeltmesiz p) ve O2/O3 (kendi sabit
     portföyüne karşı; birleşimin eğitim penceresi ortalama ağırlığından).
2. **Deneme kaydının satırları** (yapılandırma × pencere):
   - 6 aday × 2 pencere;
   - AD1 × 2. AD1 satırı M8 seçim kuralı karşılaştırmasını taşır: çapraz yarı etiketi ve seçilen noktanın tam pencere
     Sharpe'ı (aynı pencerede seçildiği için yukarı yanlı);
   - AD1'in sabit portföyü × 2;
   - betimsel: AD5-eğitimsiz × 2, M8 ızgarası i10–i100 × 2 (20 satır), eğitimsiz politika × 2, AD7 × 1;
   - O4'te birleşim × 2.

   Betimsel satırlar da N'e girer (Fable önerisi 5). Örtüşme işaretlenir:
   - aynı yapılandırma × pencere önceki bir kaynakta varsa (F0, F1, M8b) `overlap`;
   - bu turda tekrarsa (i100 = AD1, i50 = AD2) `same_as`.

   Tohum deneme kimliğinin parçası sayılmaz: M8b'nin tohumları (101–106) bu turunkilerle (201–212) farklıdır, ama aynı
   yapılandırma × pencere aynı denemedir. Bu eşleşme N'i küçültür. N'e yalnız `overlap` ve `same_as` ikisi de boş olan
   satırlar eklenir.

   Sayımlar ayrı:
   - okuyucu ilk turda 40 satır yazar, 15'i yeni ayrı denemedir;
   - O4'te birleşim 2 satır ve 2 yeni deneme ekler (42 ve 17);
   - AD7 (`f3_ad7.py --register`) ayrıca 1 satır ve 1 yeni deneme ekler.

   M8 kaynağı yalnız sayı olduğu için örtüşmesi düşülmez. Bu, N'i büyütür; N yine alt sınırdır. Boş kol replikasyonu
   ve AD6'nın 40 bps değerlendirmesi aynı yapılandırmaların ölçüleridir, satır eklemez.
3. **Bekçinin üçüncü katmanı:** panel kat sınırında kesilir (iç kat 2019-12-31, 2021 katı 2020-12-31). Koşu dizininin
   eğitim penceresi ve maliyeti katla aynı olmalıdır: 2021 katının politikası 2019'da okunmaz, orada eğitim verisidir.
   Okuyucu her serinin satırlarını yeniden denetler ve okunan en son satırın katın okuma sınırında olduğunu kaydeder
   (`window_guard`). "Test okunmadı" bilgisi sabit yazılmaz, bu kayıttan türetilir.
4. **Rastgele sayı akışları:**
   - `SeedSequence(0).spawn(2)`: birincisi gün blokları, ikincisi birim çekilişleri;
   - bütün adaylar ve maliyet tanımları aynı indisleri kullanır;
   - birim çekilişleri iki pencerede aynıdır.
5. **Boş kol replikasyonu** (2021, betimsel):
   - AD2–AD5, taban AD1, birimler s213–224;
   - AD4 grupları {213–216}, {217–220}, {221–224};
   - nokta tahmini ve düzeltmesiz p; sabit portföy kurulmaz.
6. **AD6'nın 40 bps değerlendirmesi:** aday ve taban aynı D4 yeniden fiyatlamasıyla.
7. **AD3/AD4 getiri ortalaması serisi:**
   - üyeler: AD3'te 60–100. noktalar, AD4'te grubun AD1'leri;
   - üyelerin kendi ağırlık yollarıyla maliyetsiz günlük getirilerinin ortalaması alınır;
   - rf panelin kendisidir.
8. **AD5 ve bant:** `weights.Constraints` varsayılanında bant 0'dır; "bant içi kalan işlem payı" uygulanamaz. Yalnız
   satış engeli sayısı raporlanır.
9. **Sıra sapması (beyan).** GPU eğitimi (iç kat kontrolü ve AD6, 60 koşu) okuyucu ve `prior` commit'lenmeden önce
   başladı: eşlik geçtikten hemen sonra, temiz ağaçtan, commit `02201f1`. Eğitim yalnız eğitim penceresini okur,
   değerlendirme okumaz. Değerlendirme bu sürümün commit'inden sonra temiz ağaçtan koşulur. Eğitim commit'i (02201f1)
   ile değerlendirme commit'i ayrıdır; sağlık kaydı ikisini ayrı tutar.
10. **Tercih sırasının üçüncü anahtarı:** aynı O sınıfında ve aynı Holm p'sinde aile sırası geçerlidir (AD2, AD3, AD4,
    AD5, AD6a, AD6b). B = 10.000'de p = 0 olabilir ve Holm'un tekdüzeleştirmesi eşitliği olası kılar.
11. **Sağlık bekçisi.** Okuyucu şu durumlarda okumaz, hata verir:
    - eşlik geçmemiş, kirli ağaçtan ya da okuyucunun kopyasından farklı kodla üretilmiş;
    - eğitim eksik, kirli ağaçtan ya da karışık commit'li;
    - bir değerlendirme işi eksik ya da kirli ağaçtan; ana işler birden çok commit'ten; üreten kodun SHA'sı
      okuyucununkinden farklı. Kod kümesi değerlendirmenin içe aktardığı bütün proje modülleridir
      (`run_f3_eval.CODE`): F0/F1/F3 kütüphaneleri ile `marl/` altındaki defter, politika, gözlem, emir ve panel
      modülleri;
    - bir seri dosyasının SHA'sı manifestodakinden farklı.

    O4 birleşim işleri ilk okumadan sonra koşulduğu için ayrı commit'ten olabilir. Bunun için dört koşul gerekir
    (Fable kapanışı); okuyucu hepsini denetler:
    - ilk okuma birleşim koşusundan önce arşivlenmiştir (`read_f3.py --archive`);
    - okuyucunun ve `f3_lib`'in SHA'sı ilk okumadakiyle aynıdır;
    - birleşim işleri ilk okumanın birleşim kararına eşittir;
    - ana ve birleşim commit'leri arasında `marl/` ve `scripts/marl/` altında değişiklik yoktur. Defter ve politika kodu
      SHA denetiminin dışında kaldığı için bu koşul gerekir.
12. **Eşlik yeniden** (Fable zorunlu 4): temiz ağaçtan; 24/24, 24/24 ve 20/20 bit-eş
    (`measurements/phase12-f3/parity.json`). İlk yenileme commit 88a36fe'den; kod SHA kümesi genişletilince (netleştirme
    11) commit a9cb0ff'den bir kez daha, aynı sonuçla. Değerlendirme bu kod kümesiyle koşulur.

## 4. F4'e notlar (bilgi)

- **AD4 öneri çıkarsa** M9'un çıkarım birimi topluluk olur. İleri sınamada M8 ile karşılaştırma, M8'in aynı tohumlarından
  kurulmuş aynı büyüklükte toplulukla yapılmalıdır; tohum ortalamasıyla değil. İleri defter için tek bir lot portföyü
  kurulur. Bu ayrı bir defterdir; M8 defteri ve ileri okuma eki değişmez.
- **AD5 öneri çıkarsa**, ileri sürümde karar kapanışta `no_sell=None` ile verilir. Karışım ve projeksiyon defterin
  açılıştaki yürütme adımında yapılır (M9 nesli `sim_ledger`).
- **Güç:** topluluk birimi tohum sayısını gruplara böler. F4 güç beyanı, 126 seansta ~0,25 Sharpe'lık en küçük
  saptanabilir etkiyi bu birimle yeniden hesaplar.
- **M9 bir yürütme katmanı içerirse** (§2 kapsam notu), ileri sınamada M8 politikaları da aynı sarmalayıcıyla betimsel
  raporlanır. Kazancın eğitimden mi sarmalayıcıdan mı geldiği böyle ayrılır. Yalnız AD4 öneri çıkarsa M9, "M8'in aynı
  büyüklükte topluluğu" kontrolünden yalnız yeniden eğitimle ayrılır; bu beyan edilir.

## 5. Bu belge yazılmadan önce görülenler (beyan)

- F0'ın bütün katları ve F1'in bütün çıktıları okundu (plan §9.2.2, §9.2.4). Aday seçimi yalnız 2021 katı bulgularına
  dayanır. 2022–2026 katlarına (M8 test yılları) dayanan hiçbir gözlem gerekçe olarak kullanılmadı.
- 2019 iç doğrulama yılı daha önce okundu: M8 boyut ölçümü (tohum 101–106, aynı iç kat ve yapılandırma) onu doğrulama
  yılı olarak, M2–M7 geliştirmesi geliştirme penceresi olarak, F1b sondası gözlem sinyali için okudu. v0.1–v0.3 bunu
  yanlışlıkla "okunmadı" diye beyan etti; Fable kapısı yakaladı (§7). Aday seçimi bu okumalardan türemedi.
- v0.2'de eklenen iki veri gerçeği (2018–2020 panel `rf` ortalaması, yamanın yıl kapsamı) başarım okumadan, panelden ve
  M2 tasarımından alındı.

## 6. Sonuçlar

**F3 ilk tur, 2026-12-17; tek okuma.** Komut `python scripts/marl/read_f3.py --archive --register`. Kaynaklar
`measurements/phase12-f3/` altında:
- `f3_reading.json`: kapı ve okuma;
- `f3_summary.json`: aday ayrıntıları, betimsel ölçüler, sağlık;
- `trials.jsonl`: deneme kaydı;
- `train_manifest.json`, `eval_manifest_digest.json`, `ad7_probe.json`.

Bu bölümdeki rakamlar bu dosyalardan alındı.

### 6.1 Koşu ve sağlık

- **Eğitim:** 60 koşu (iç kat kontrolü 12, AD6 48) ve iç kat eşlik koşusu.
  - Hepsi tek commit'ten (`02201f1`), temiz ağaçtan koştu.
  - Eşlik koşusu (tohum 101) 10 kontrol noktasında M8 boyut ölçümüyle bit-eş.
- **Değerlendirme:** 489/489 seri, tek commit (`ae201cb`), temiz ağaç.
  - Değerlendirme kodunun 13 dosyasının SHA'sı, `a9cb0ff` eşliğindekiyle aynı. O eşlik 24/24, 24/24 ve 20/20 bit-eşti.
- **Pencere bekçisi:**
  - okunan en son satır iç katta 1650 (2019-12-31), 2021 katında 1901 (2020-12-31);
  - test penceresi, ileri defter ve kol sıralaması okunmadı.
- **Birleşim yolu:** açılmadı; yalnız bir aday geçti.

### 6.2 Kapı ve okuma

Tablodaki ölçüler:
- **Fark:** aday − AD1, birimler üzerinden ortalama eşli fazla getiri Sharpe'ı (yıllık, 20 bps). AD4'te taban, grubun
  dört üyesinin AD1 ortalamasıdır.
- **p:** tek yönlü, iki düzeyli bootstrap (AD4'te yalnız gün blokları), blok 10 seans, B = 10.000. p = 0 çözünürlükte
  "< 1e-4" demektir.

| Aday | Katman | 2019 fark | p | Holm p | 2020 fark | Kapı | Okuma |
|---|---|---|---|---|---|---|---|
| AD2 sabit erken nokta (i50) | eğitim | −0,012 | 0,548 | 1 | −0,013 | geçmedi | saptanmadı |
| AD3 nokta ortalaması (60–100) | yürütme | −0,018 | 0,697 | 1 | +0,014 | geçmedi | bu yolla sınanamadı |
| AD4 4 tohumluk topluluk | yürütme | +0,143 | < 1e-4 | < 1e-4 | +0,108 | **geçti** | **O3** |
| AD5 kısmi uyarlama, η = 0,25 | yürütme | +0,229 | 0,021 | 0,103 | +0,193 | geçmedi | bu yolla sınanamadı |
| AD6a eğitimde 40 bps | eğitim | −0,091 | 0,725 | 1 | −0,032 | geçmedi | saptanmadı |
| AD6b eğitimde 60 bps | eğitim | −0,152 | 0,808 | 1 | −0,080 | geçmedi | saptanmadı |

**Okuma tablosu: O3.** Kapıyı yalnız AD4 geçti.
- AD4'ün 20 bps Sharpe'ı iki pencerede de kendi sabit portföyünün altında:

  | Pencere | AD4 | AD4'ün sabit portföyü |
  |---|---|---|
  | 2019 | 0,525 | 0,614 |
  | 2020 | 0,983 | 1,263 |

- Etiket **"günlük karar katkısı saptanmadı"**; katman yürütme.
- Mekanizma etiketi **"maliyet/yürütme bileşeni"**: maliyetsiz fark +0,041 (2019) ve +0,030 (2020), 2019 p'si 0,148
  (> 0,10).

**AD4 beyanı** (§3.1'de koşudan önce yazıldı).
- AD4'ün kapısı diğer beş adayınkinden mekanik olarak gevşektir. Bootstrap'ı yalnız gün bloklarını örnekler, üç grup
  sabit kalır.
- p'si yalnız "bu üç grupta etki sıfır" koşullu boş durumunda nominaldir. Tohum etkisi varken nominali aşabilir: §3.1
  benzetiminde yalnız gün yöntemi, en sıkı Holm eşiğinde S2'de 0,043, S3'te 0,170 oranında reddetti.
- Kapı, bu aday için diğerlerinden daha zayıf bir kanıttır.

Betimsel tutarlılık (kapı değil):
- üç grubun üçü de iki pencerede pozitif: 2019'da +0,116, +0,158, +0,156; 2020'de +0,119, +0,086, +0,119;
- boş kolun bağımsız üç grubu (s213–224, 2020) aynı yönde: +0,057, +0,122, +0,121;
- mekanizma yapısal: dört tohumun hedeflerini ortalamak, günlük değişimlerin bir kısmını birbirine götürür. Devir 2019'da
  0,278'den 0,181'e, 2020'de 0,320'den 0,216'ya iniyor;
- sonradan denetim (ön kayıtlı değil; Fable okuması önerisi, §7 #50): üç grubun 2019 farkları üzerinde tek örneklem
  t-testi (serbestlik 2) tek yönlü p 0,0046 verir, Holm × 6 ile 0,028; 2020'de p 0,0051. Grup yayılımı sayılsa da AD4
  eşiği geçerdi. Bu test gün belirsizliğini taşımaz ve üç gözlemle normallik varsayımına dayanır; kapı değildir.

**AD4 ile AD5 arasındaki yöntem farkı** (Fable okuması, §7 #46).
- AD5'in nokta tahmini AD4'ünkinden büyük: 2019'da +0,229 (12/12 birim pozitif), 2020'de +0,193. AD4'te +0,143 ve
  +0,108.
- AD5'in kapısı iki düzeyli bootstrap'la, AD4'ünki yalnız gün bloklarıyla hesaplandı. AD5'in yalnız gün p'si 2019'da
  0,0104. AD4'ün yöntemiyle Holm'da 0,0104 × 5 = 0,052 olurdu ve AD5 de geçerdi (arşivdeki p'lerden hesap, betimsel).
- "AD4 geçti, AD5 geçmedi" ayrımı kanıt gücünü değil, örnekleme yöntemini yansıtıyor olabilir. **Bu tur AD4'ün AD5'ten
  iyi olduğunu göstermez.**

**AD5** (dağılım dışı aday): Holm p 0,103, eşik 0,10; geçmedi, okuma "bu yolla sınanamadı".
- §3'teki güç beyanı, AD5'in maliyet kaynaklı farkının mekanik olarak geçmesini **beklenti** diye yazmıştı.
- §3.1'deki ölçüm, iki düzeyli yöntemin en sıkı Holm eşiklerinde güçsüz olduğunu göstermişti.
- Sonuç koşudan önce yazılan kurala göre okunur; sonradan yorumla değiştirilmez.
- AD8 (AD5'in eğitilmiş hâli) ikinci tur listesinde kalır (§2.3).

**Deneme kaydı ve DSR.** Kayda 40 satır eklendi: 15 yeni ayrık deneme, önceki ayrık denemeler 154, N ≥ 169.
**N alt sınır olduğu için DSR iyimser yöndedir.**

### 6.3 Betimsel ölçüler (kapıya girmez)

1. **Sabit portföy neredeyse her hücrede üstte.**
   - AD1'in 20 bps Sharpe'ı 2019'da 0,382, 2020'de 0,874; kendi sabit portföyününki 0,601 ve 1,261.
   - Maliyetsiz: AD1 0,707 ve 1,137; sabit portföy 0,621 ve 1,278 (`trials.jsonl`, `sabit-AD1` satırları).
   - Pencereye göre okuma (Fable okuması, §7 #48):
     - 2019'da günlük karar maliyetten önce sabit portföyün üstünde, maliyetten sonra altında. F1'in betimsel bulgusu
       burada tutuyor: kazanç ortalama ağırlık eğiliminden geliyor, günlük değişim maliyet doğuruyor.
     - 2020'de sabit portföy maliyetsiz de üstte: günlük karar maliyetten önce de geride.
   - Aday × pencere hücrelerinin 12'sinin 11'inde sabit portföy adayın üstünde. Tek istisna AD5'in 2019'u: 0,611'e
     karşı 0,601. Bu 12 hücre bağımsız gözlem değildir (aynı tohumlar, aynı politikalardan türeyen adaylar, iki pencere);
     sayım belirsizlik taşımaz.
   - Veri notu (§3): `m8-v1` yaması mutlak düzeyleri ve sabit portföyü etkileyebilir; aday − taban farkına etkisi
     ölçülmedi.

2. **Devir ve portföy biçimi.** Devir günlük ortalamadır.

   | | Devir 2019 | Devir 2020 | Etkin hisse 2019 | Etkin hisse 2020 | Nakit 2019 | Nakit 2020 |
   |---|---|---|---|---|---|---|
   | AD1 | 0,278 | 0,320 | 13,7 | 14,2 | 0,027 | 0,024 |
   | AD4 | 0,181 | 0,216 | 18,4 | 17,2 | 0,028 | 0,024 |
   | AD5 | 0,075 | 0,085 | 14,9 | 15,7 | 0,039 | 0,036 |
   | AD6a | 0,259 | 0,293 | 15,3 | 15,4 | 0,030 | 0,034 |
   | AD6b | 0,289 | 0,289 | 13,0 | 12,6 | 0,031 | 0,027 |

   - **AD6 (eğitimde maliyeti iki-üç katına çıkarmak):**
     - devri belirgin düşürmedi; değişim −%10 ile +%4 arası;
     - nakit köşesine kayma görülmedi;
     - AD6b'de etkin hisse sayısı düştü, 1/N uzaklığı 0,36'dan 0,41'e çıktı;
     - 40 bps değerlendirmesinde de fark negatif: AD6a −0,068 / −0,017, AD6b −0,152 / −0,056.
   - **AD5:** η gerekçesindeki devir öngörüsü (~0,07) tuttu.

3. **AD3 ve AD4'ün maliyetsiz farkı ortalama etkisi.** Üyelerin maliyetsiz günlük getirilerinin ortalamasından kurulan
   serinin Sharpe'ı:

   | | Ortalama serisi | Aday | AD1 |
   |---|---|---|---|
   | AD4, 2019 | 0,734 | 0,748 | 0,707 |
   | AD4, 2020 | 1,169 | 1,166 | 1,137 |
   | AD3, 2019 | 0,696 | 0,697 | 0,707 |
   | AD3, 2020 | 1,154 | 1,153 | 1,137 |

   Nokta tahmininde, AD4'ün maliyetsiz kazancının 2019'da yaklaşık üçte ikisi (0,041'in 0,027'si), 2020'de tamamı
   (0,030'a karşı 0,032) salt ortalama etkisiyle açıklanıyor. Maliyetsiz farkın kendisi saptanmadı (p 0,148 ve 0,169);
   bu ayrıştırma belirsizlik taşımaz (§7 #47). 20 bps kazancını devir düşüşü taşıyor.

4. **AD5 eğitimsiz politikada.**
   - Sarmalayıcı eğitimsiz politikaya uygulandığında fark 2019'da +0,285 (12/12 birim pozitif), 2020'de +0,172 (11/12).
     Eğitimli politikada +0,229 ve +0,193.
   - Kazanç aynı büyüklükte: AD5'in faydası eğitimden değil, sarmalayıcıdan geliyor.
   - Eğitimsiz politikanın 20 bps Sharpe'ı 2019'da 0,450, 2020'de 0,722 (maliyetsiz 0,751 ve 0,952); AD1'inki 0,382 ve
     0,874 (maliyetsiz 0,707 ve 1,137).
   - Nokta tahmininde bu, F0 bulgusuyla tutarlı: eğitim, doğrulama yılında maliyet sonrası Sharpe'ı tutarlı biçimde
     artırmıyor (§7 #51).

5. **Blok uzunluğu duyarlılığı** (20 bps, 2019, düzeltmesiz p; blok 5 / 10 / 20 seans):
   - AD4: < 1e-4 / < 1e-4 / 0,0001;
   - AD5: 0,039 / 0,021 / 0,009;
   - diğer adaylar her blokta ≥ 0,37.

   Kapı 10 seansla kalır.

6. **Tek düzeyli p'ler** (§3.1; sentetik boş durumda nominali aşabilir).
   - AD5'te yalnız gün p'si 2019'da 0,010, 2020'de 0,023; yalnız birim p'si iki pencerede de < 1e-4.
   - Kapıya girmezler; AD5'in okuması değişmez.

7. **Boş kol replikasyonu** (2021 katı, s213–224, 2020; M-none ile aynı yapılandırma).
   - AD2 −0,024 (6/12), AD3 −0,010 (3/12), AD4 +0,100 (3/3 grup), AD5 +0,192 (11/12).
   - Ana birimlerin 2020 tahminleriyle (−0,013, +0,014, +0,108, +0,193) aynı yönde ve benzer büyüklükte.
   - Boş kolun AD1'i 0,888.

8. **M8 seçim kuralı ↔ AD1** (çapraz yarı):
   - iç kat "belirsiz": son noktaya göre ortalama −0,061, 12 birimin 4'ü pozitif;
   - 2021 katı "seçim yararsız": −0,080, 12 birimin 3'ü pozitif.

   F1 ile tutarlı.

9. **Kimlik denetimi:** iki katta da i100 = AD1 ve i50 = AD2, bit-eş.

10. **Risksiz faiz:** 2019 yıllık %18,9, 2020 %10,0 (panel `rf`).

### 6.4 AD7 (aile dışı teşhis)

Ön sonda: S-esm, s201, 2021 katı, tek iterasyon, durdurma yok (`ad7_probe.json`).
- Adım başına ortak KL: 0 → 10,08 → 36,5 → 69,4 → … → 293,5.
- Kırpma oranı ikinci adımda 0,99, dördüncü adımdan itibaren 1.
- İlk güncellemeden sonraki KL 10,08; sınır 1,5. Sonuç **"bu yolla sınanamadı"**:
  - dört tohumluk koşu yapılmadı;
  - deneme kaydına satır girmedi;
  - başarım okunmadı.
- Dizi, F1'in ilk iterasyon kaydını yeniden üretiyor: ortalama 132,8; F1'de ilk 0, ortalama 133, son 293.
- **Okuma:**
  - sonda tek tohum ve tek iterasyondur (§7 #52);
  - sıçrama, tek bir tam parti gradyan adımının kendisinde; epoch düzeyinde durdurma onu önleyemez;
  - F1 §6.4'teki M8 sınırlılık notu açık kalır;
  - sonda, adım boyunu küçültmenin (AD9: `init_std`/lr) işe yarayacağını göstermez. Yalnız epoch düzeyindeki
    durdurmanın yetmediğini gösterir.

### 6.5 M9 ön kaydına (F4 girdisi)

- **Öneri: AD4.**
  - M8 yapılandırması (M-none), son kontrol noktası, 4 tohumluk topluluk; günlük hedef, üyelerin hedef ağırlıklarının
    ortalaması.
  - Katman: yürütme.
  - Taşınan şey adıyla: "günlük karar katkısı saptanmadı; kazanç maliyet/yürütme bileşeninden".
  - Bu bir öneridir, kanıt değil. Doğrulayıcı kanıt yalnız M9'un kendi ileri penceresidir.
- **K-F12-1 ile ilişki** (Fable okuması, §7 #49):
  - M9 = AD4'ün eğitim süreci M8'inkiyle aynıdır (aynı yapılandırma, son kontrol noktası). Fark yeniden eğitim
    penceresi ve 4 tohumluk topluluktur.
  - K-F12-1'in "daha iyi bir eğitim süreci" hedefi bu turda karşılanmadı.
  - M9 yalnız K-F12-8 kapsam notuyla (yürütme katmanı) tanımlanabiliyor.
- **Sabit portföy:** F4'te betimsel referans kolu olur (O3, §2.4).
- **§4 notları geçerli:**
  - çıkarım birimi topluluk;
  - ileri sınamada M8 ile karşılaştırma, M8'in aynı tohumlarından kurulmuş aynı büyüklükte toplulukla yapılır;
  - M9 bu kontrolden yalnız yeniden eğitimle ayrılır (beyan);
  - F4 güç beyanı topluluk birimiyle yeniden hesaplanır.
- **Eğitim katmanında öneri çıkmadı:** AD2, AD6a ve AD6b saptanmadı; AD7 sınanamadı.
- **F4 ön kaydına geçecek beyanlar** (Fable okuması, §7 #55):
  1. M9'un eğitim süreci M8 ile aynıdır; fark yeniden eğitim penceresi ve 4 tohumluk topluluktur. K-F12-1 hedefi bu
     turda karşılanmadı; M9 K-F12-8 ile tanımlıdır.
  2. "M9 ↔ M8'in aynı büyüklükte topluluğu" karşılaştırması AD4'ü sınamaz, yalnız yeniden eğitimi ölçer. AD4'ün ileri
     sınaması F3'teki ölçüyle (topluluk − üyelerin ortalaması) ayrıca tanımlanır. Tanımlanmazsa "AD4 ileri pencerede
     doğrulanmıyor" yazılır.
  3. Grup bileşimi (hangi tohum hangi grupta) eğitimden önce sabitlenir.
  4. Çıkarım birimi üç topluluktur; güç bu birimle yeniden hesaplanır. Yalnız gün yöntemi kullanılırsa koşullu boş durum
     beyanı tekrarlanır.
  5. AD4'ün F3 kapısı diğer adaylarınkinden zayıf kanıttır; AD5'e üstünlüğü gösterilmedi (§6.2).
  6. O3 etiketi taşınır: "günlük karar katkısı saptanmadı". Sabit portföy referans koludur; M9 yine altında kalırsa
     okuma koşudan önce yazılır.
  7. Kazanç maliyet varsayımına bağlıdır: 20 bps'de saptandı, maliyetsiz saptanmadı.
  8. N ≥ 169 alt sınırdır, DSR iyimser yöndedir. DSR `evaluation/sharpe.py::deflated_sharpe_ratio` ile hesaplanır
     (Faz 9 A1: makale örneği 0,9004 ±1e-4, `test_eval_stats`). Fable'ın notundaki 0,4031 sapması eski sürüme aitti;
     Faz 9 A9'dan beri `prediction/evaluator.py` bu işleve yönlenir.
  9. 2019 ve 2020 görülmüş pencerelerdir; `m8-v1` yaması notu ve AD7'nin sınanamadığı taşınır.
- **F4 tasarımına öneri** (Fable, §7 #54): AD5 sarmalayıcısı M8 ve M9 politikalarında ön kayıtlı betimsel kol olsun
  (CPU, K-F12-8 ile uyumlu). Karar F4 tasarımında verilir.
- **İkinci tur** varsayılan değildir (tur sınırı, §3). Açılırsa:
  - ayrı bir belge sürümü ve danışmayla açılır;
  - yalnız adı önceden yazılmış adaylarla sınırlıdır: AD8, AD9, ağırlık azaltma, gözlem gürültüsü, işlem yapmama bandı,
    seyrek dengeleme;
  - sonucu "görülmüş pencerede öneri" diye etiketlenir.
- **Fable'ın yön önerisi** (§7 #53): ikinci tur açmadan F4.
  - Güç yok: AD6'nın %90 güven aralıklarının yarı genişliği 0,25–0,33 Sharpe; yöntem en sıkı eşikte 0,25'lik etkiyi
    ~%40 yakalıyor (§3.1).
  - Yön işareti yok: AD2, AD6a ve AD6b'nin nokta tahminleri negatif.
  - Listenin kalanı yürütme katmanı (AD8 dışında); K-F12-1 sorusuna yanıt vermez.
  - Kullanıcı yine de eğitim katmanında bir deneme isterse tek aday AD8 olur; gerekçesi "AD5 sınırda kaldı" diye açık
    beyan edilir.

  Karar kullanıcınındır. **Karar (2026-12-17, plan K-F12-9):** ikinci tur açılmadı; doğrudan F4.

## 7. Danışma

**2026-12-17, v0.1, ortak paket.** hakem-rl: **Büyük revizyon** (3 BÜYÜK, 4 KÜÇÜK). hakem-finans: **Küçük revizyon**
(2 BÜYÜK, 7 KÜÇÜK). İkisi de pencere disiplinini sağlam buldu.

| # | Kaynak | Bulgu | Karar |
|---|---|---|---|
| 1 | hakem-rl BÜYÜK, hakem-finans BÜYÜK | "Havuzda > 2 SE" yalnız tohum yayılımını ölçüyor. Her pencerede tek piyasa yılı var. İki pencere tohum ve verinin ~%85'ini paylaşıyor, havuzlama sahte tekrar. Çoklu aday düzeltmesi yok | Kabul: iki düzeyli bootstrap (gün blokları + birimler), kapı 2019 Holm (6 aday) + 2020 işaret, "öneri, kanıt değil", beklenen yanlış öneri ve güç beyanı (§3). Pencereler arası havuzlama kaldırıldı |
| 2 | hakem-rl BÜYÜK, hakem-finans BÜYÜK | AD3–AD6 devri mekanik düşürür; kural maliyet azaltmayı "daha iyi eğitim" diye okuyabilir. Sabit portföy tabanı eksik; η gerekçesiz | Kabul: maliyetsiz Sharpe'la mekanizma etiketi, sabit portföy F3'te ikincil taban, η ve AD6 için koşudan önce gerekçe (§2.2, §2.3). Devir eşleşmiş kontrol yerine maliyetsiz karşılaştırma kullanıldı (beyan) |
| 3 | hakem-rl BÜYÜK, hakem-finans KÜÇÜK | Deneme sayımı yetersiz: F0/F1/sonda sayılmıyor, DSR'ın V'si için Sharpe saklanmıyor | Kabul: `prior` alanı, satır başına birim Sharpe'ları ve günlük seri; AD2/AD3 "betimsel kaynaklı" (§3) |
| 4 | hakem-rl KÜÇÜK | Dağılım dışı adaylarda olumsuz sonuç asimetrik; AD8'in koşulu fazla sıkı | Kabul: "bu yolla sınanamadı"; AD5 sınanamazsa AD8 ikinci tur adayı (§2.3) |
| 5 | hakem-rl KÜÇÜK, hakem-finans KÜÇÜK | AD4 kazancı çeşitlenmeden ve devirden gelebilir; null tohumları M-none ile havuzlanmış, pencereler arası birim sayısı eşitsiz | Kabul: AD4 notu ve kendi devrinden maliyet; birincil birim iki pencerede M-none 12 tohum, null ayrı ve betimsel |
| 6 | hakem-rl KÜÇÜK | "lr/entropi: gösterge yok" bulgu 6–7 ile çelişiyor; AD9 (`init_std`/lr) ekle; AD2'nin 2020'ye dayandığını yaz; AD7'nin ana kolla ilgisini yaz | Kısmen: AD2 ve AD7 notları eklendi. AD9 ilk tura alınmadı: bulgu 6 M-none'da yok, 7 betimsel, "daha az uyum" yönü AD2'yle eğitimsiz sınanıyor, her ek değer bir deneme. İkinci tur adayı (§2.5) |
| 7 | hakem-rl KÜÇÜK | İç kat mekaniği doğru; norm istatistiği ve panel hazırlığı doğrulansın, bekçi yazılsın | Kabul: `marl/env.py:74–79` kendi penceresinden kuruyor; yamanın merkezi medyanı beyan edildi; iç kat bekçisi §3 sırası 1 |
| 8 | hakem-finans KÜÇÜK | AD6 60 bps gerekçesiz, nakit köşesi riski; 40 bps değerlendirme duyarlılığı ve ikinci eğitim maliyeti | Kabul: AD6a 40 ve AD6b 60 (iki deneme), gerekçe, nakit raporu, 40 bps değerlendirme (§2.3) |
| 9 | hakem-finans KÜÇÜK | AD5'te karışım ve `project` sırası, bant ve satış engeliyle etkileşim; ileri sürüm `no_sell=None` | Kabul: sıra yazıldı, etkileşim betimsel raporlanır, ileri sürüm F4 notu (§2.2, §4) |
| 10 | hakem-finans KÜÇÜK | Sabit portföy referansı yalnız koşullarla; evren hayatta kalma yanlılığı | Kabul: koşullar (a)–(d) ve evren beyanı (§2.4); F4 açık sorusu |
| 11 | hakem-finans KÜÇÜK | F4'te topluluk ↔ M8'in aynı büyüklükte topluluğu; maliyet topluluğun kendi devrinden; ayrı lot defteri | Kabul (§4) |
| 12 | hakem-finans KÜÇÜK | 2019 yüksek faiz, küçük Sharpe'ta "≥ %75" yazı-tura; panel yamasının 2013–2019 kapsamı | Kabul: ≥ %75 kapıdan çıktı (betimsel); rf düzeyi raporlanır; yama kapsamı doğrulandı (§3 veri notları) |

**İkinci okuma (2026-12-17, v0.2; aynı ajanlar).** hakem-rl **Küçük revizyon**, hakem-finans **Kabul**. İlk turun BÜYÜK
bulguları kapandı, yeni BÜYÜK yok. KÜÇÜK notlar v0.3'te işlendi:

| # | Kaynak | Bulgu | Karar |
|---|---|---|---|
| 13 | hakem-rl, hakem-finans | AD4'te 3 birimle bootstrap dejenere, p kaba; Holm eşiği ulaşılamayabilir | Kabul: AD4 yalnız gün bloklarını örnekler, gruplar sabit (beyan); olumsuz sonuç zaten "sınanamadı" (§3) |
| 14 | hakem-rl, hakem-finans | "Aile hatası ≈ 0,05" bağımsızlık varsayıyor | Kabul: "2019 için ≤ 0,10; 2020 ek koruma, sayısal sınır yok" (§3) |
| 15 | hakem-rl | 10 seanslık blok gerekçesiz | Kabul: 5 ve 20 seansla p betimsel raporlanır; kapı 10'da (§3) |
| 16 | hakem-rl | Mekanizma etiketi kapı gibi okunabilir | Kabul: "betimsel" işareti (§3) |
| 17 | hakem-finans | "Yama farkı yanlılamaz" fazla güçlü | Kabul: "ortak; farka etkisi ölçülmedi" (§3 veri notları) |
| 18 | hakem-finans | `prior` M8'in kendi denemelerini saymıyor; pencereler arası tohum paylaşımı beyan edilsin | Kabul: M8 yapılandırmaları × seçim kuralı `prior`'a eklendi; paylaşım §0'da ve §3'teki yanlış öneri maddesinde |

**Son kapı (2026-12-17, v0.3; Fable).** **"Şu değişikliklerle koşulabilir."** Pencere disiplini, Holm ailesi ve iki
düzeyli bootstrap sağlam bulundu; sızıntı ya da yanlı taban bulunmadı. Değişiklikler metin düzeyindeydi, koşu tasarımı
aynı kaldı. Test yılı çıktıları, ileri defter ve kol sıralaması okunmadı. v0.4'te işlenenler:

| # | Kaynak | Bulgu | Karar |
|---|---|---|---|
| 19 | Fable ZORUNLU | "2019 hiçbir RL politikasıyla okunmadı" yanlış: M8 boyut ölçümü aynı iç katı aynı yapılandırmayla okudu (tohum 101–106); 2019–2020 M2–M7 geliştirme penceresi | Kabul: beyan düzeltildi (§0, §5); boyut ölçümü `prior`'a, N alt sınır beyanı (§3). Adaylar bu okumalardan türemediği için kapı ayakta |
| 20 | Fable ZORUNLU | AD3/AD4'te ortalama almak maliyetsiz Sharpe'ı mekanik yükseltir; "getiri bileşeni" etiketi bunu ayırmaz | Kabul: üçüncü etiket "ortalama/çeşitlenme bileşeni"; üye getiri ortalaması serisi betimsel (§2.2, §3) |
| 21 | Fable ZORUNLU | AD4'ün grupları ve tabanı tanımsız | Kabul: {201–204}, {205–208}, {209–212}; taban üyelerin AD1 Sharpe ortalaması (§2.2) |
| 22 | Fable ZORUNLU | Okuma tablosu yok; hiçbir aday geçmezse ne olacağı ve tur sınırı yazılmamış; AD5 mekanik geçebilir | Kabul: okuma tablosu O1–O4, tur sınırı (en çok bir ikinci tur, adayları önceden yazılı), AD5 beklentisi güç beyanında (§3) |
| 23 | Fable ZORUNLU | İşlem yapmama bandı ve seyrek dengeleme dışlanmış ama kayıtsız | Kabul: dışlama gerekçesi (§2.5) |
| 24 | Fable önerisi | Bootstrap p'si açık tanımlansın; B = 10.000 | Kabul (§3) |
| 25 | Fable önerisi | Güç beyanı getiri ve maliyet kaynaklı farklar için ayrılsın | Kabul (§3) |
| 26 | Fable önerisi | AD5 eğitimsiz politikaya da uygulansın (betimsel) | Kabul (§3) |
| 27 | Fable, çerçeve | "Daha iyi eğitim süreci" aday setiyle örtüşmüyor; AD3–AD5 yürütme sarmalayıcısı | Kabul: iki katman adlandırması, aile bölünmedi; K-F12-1 kapsam notu kullanıcıda (§2); F4 notu (§4) |
| 28 | Fable, referanslar | Sabit portföy F4'te betimsel referans kolu; SARL doğrulayıcı kol değil, AD7 aile dışı teşhis | Kabul (§2.3, §2.4) |
| 29 | Fable, duman | Değerlendirici ve iç kat eşliği, bekçinin olumsuz testi, AD6 maliyet bağımsızlığı, sentetik bootstrap/Holm sınaması; belge, okuyucu ve `prior` koşudan önce commit | Kabul (§3 Sıra) |

**Ek onay (2026-12-17, aynı ajan, SendMessage).** v0.4'te Fable'a danışılmadan eklenen 7 öğe ayrıca okutuldu: AD7
kuralı ve ön sondası, "kendi sabit portföyü" tanımı, O1, O3, O4, tur sınırı, N alt sınır beyanı. Üçü onaylandı, dördü
küçük değişiklikle; yeniden okuma istenmedi, "şu değişikliklerle koşulabilir" kararı geçerli:

| # | Kaynak | Bulgu | Karar |
|---|---|---|---|
| 30 | Fable, ek onay | AD7 eşiği (hedef 0,03, durdurma 0,045) kararlı bölgede de sürekli bağlar: S-esm iterasyon sonu KL'si boyut başına 0,0012–0,0021, ortak KL olarak 0,036–0,063. Gerekçe tek boyutlu ajan KL'sini 30 boyutlu ortak KL'yle kıyaslıyor | Kabul: hedef 0,10, durdurma 0,15 (ortak KL); atlanan adım payı kaydedilir. Fable'ın açık bıraktığı nokta doğrulandı: Tablo 2 `kl_last` / eylem boyutu kullanıyor (§2.3) |
| 31 | Fable, ek onay | Ön sondada "eşiğin çok üstünde" sayıyla yazılsın; sonda tohumu ve deneme sayılmadığı yazılsın | Kabul: ilk güncellemeden sonraki KL > 1,5 (durdurma eşiğinin 10 katı) → "sınanamadı"; s201, başarım okumaz, deneme değil (§2.3) |
| 32 | Fable, ek onay | Sabit portföy kıyası yalnız AD3–AD5 diyor, O2/O3 bütün adaylara uygulanıyor; O3'ün "yürütme katmanı" adı §2'deki katman sınıflamasıyla çakışıyor; O2/O3 nokta tahmini | Kabul: bütün adaylar kendi sabit portföyüyle; O3 etiketi "günlük karar katkısı saptanmadı", katman adı §2'den; nokta tahmini beyanı (§2.4, §3) |
| 33 | Fable, ek onay | O4'te yalnız p'ye bakmak öngörülebilir biçimde AD5'i seçer; birbirini dışlayan çiftler tanımsız; ikinci tur ızgarayla şişebilir; DSR'ın iyimser yönü yazılsın | Kabul: tercih sırası (O2 > O3, eşitlikte p), AD2/AD3 ve AD6a/AD6b dışlama kuralı, ikinci turda aday başına tek değer ve en çok 6 yapılandırma, "N alt sınır olduğu için DSR iyimser yöndedir" cümlesi (§3) |

**Takvim.** Fable'a göre bu denetimler tamamsa 19–20.12'de koşmaya yöntemsel engel yok. Plan §5 "en erken 26–27.12"
diyordu.

**Kullanıcı kararları (2026-12-17).** Kapsam notu: M9 yürütme katmanı içerebilir (K-F12-8, §2). Takvim: F3 19–20.12'de
koşulur (plan §5).

**F2 v0.4.1, koşu öncesi kapı (Fable, 2026-12-17).** Paket: kod, denetim sonuçları, bootstrap bulgusu, 9 netleştirme.
Karar **"şu değişikliklerle koşulabilir"**; kapı kuralı ve bootstrap yöntemi değişmedi. Dört zorunlu madde değerlendirme
commit'inden önce kapandı:

| # | Kaynak | Bulgu | Karar |
|---|---|---|---|
| 34 | Fable ZORUNLU | Benzetim yalnız α = 0,10'u ölçüyor; kapının en sıkı eşiği 0,0167. Bu eşikte güç alternatiflerin yaklaşık yarısı | Kabul: benzetim iki eşikte ve güç satırlarıyla temiz ağaçtan yeniden koşuldu; §3 güç beyanına not, tablo §3.1 |
| 35 | Fable ZORUNLU | "Aile hatası ≤ 0,10" bu hâliyle yazılamaz: AD4'ün p'si yalnız gün yöntemiyle; benzetim bağımsız Gauss günlerle sınırlı | Kabul: iddia beş adayla daraltıldı; AD4 yalnız koşullu boş durumda nominal; AD4 beyanı (AD5'in eşi); benzetim sınırı (§3.1) |
| 36 | Fable ZORUNLU | Okuyucuda birleşim yolu eksik: O2/O3 ve mekanizma yok; tercih sırasının üçüncü anahtarı protokolde yok | Kabul: birleşim maliyetsiz p, mekanizma ve O2/O3 alır; netleştirme 10 (aile sırası); `test_f3_lib` 6 O4 ve `--combo` yolunu sınar |
| 37 | Fable ZORUNLU | Sağlık yalnız raporluyor; var olan dosya atlanıyor; eşlik kaydı kirli ağaçtan; "test okunmadı" sabit yazılmış | Kabul: katı sağlık bekçisi ve dosya SHA denetimi (netleştirme 11); kod SHA'sı manifestoda; eşlik temiz ağaçtan (netleştirme 12); `window_guard` okunan satırlardan |
| 38 | Fable öneri | İç kat ızgarası ve eğitimsiz politika okunuyor ama deneme kaydına yazılmıyor | Kabul: satırlar eklendi, örtüşme işaretli (netleştirme 2) |
| 39 | Fable öneri | İki tek düzeyli p betimsel raporlansın; kapıya girmediği koşudan önce yazılsın | Kabul (§3.1 Karar) |
| 40 | Fable not | Benzetimde çekilişler tekrarlar arasında sabit; S4 tam değiştirilebilir değil; JSON'da SHA ve commit yok; protokol dizgisi v0.4 | Kabul: her tekrarda yeniden çekiliş; SHA, commit ve temiz bayrağı; S4 notu; dizge v0.4.1 |
| 41 | Fable not | Çift sayım açıklaması literatürle uyumlu (Owen 2007) | Kısmen: atıf §3.1'de yalnız özetin içeriğiyle (ortalama tutarlılık). Temkinlilik iddiası yalnız kendi ölçümümüze dayanır. Fable'ın ilk notu bir arama özetinden geliyordu; kapanışta düzeltti (#42). Tam metin okunmadı |

**Kapanış (Fable, ikinci okuma, 2026-12-17).** Karar **"koşulabilir"**: dört zorunlu madde kapandı. Fable `test_f3_lib`'i
kendisi koştu (9/9), ağaç temizdi. Kalan notlar koşudan önce işlendi:

| # | Kaynak | Bulgu | Karar |
|---|---|---|---|
| 42 | Fable, kapanış | Owen atfındaki "tam metin okuması" ifadesi yanlış: Fable tam metni okumamış. Özette "temkinli" ya da "varyansı fazla tahmin eder" yok | Kabul: atıf özetle sınırlandı (özet bu oturumda ayrıca okundu); iddia yalnız ölçüme dayanır (§3.1) |
| 43 | Fable, kapanış | Örtüşmede M8b eşleşmesi farklı tohum kümeleri arasında; "tohum deneme kimliğinin parçası sayılmaz" yazılsın | Kabul (netleştirme 2) |
| 44 | Fable, kapanış | Birleşim işleri ayrı commit'ten gelebilir, iki koşulla: okuyucu SHA'sı ilk okumayla aynı ve ilk okuma önceden arşivlenmiş; iki commit arasında `marl/` ve `scripts/marl/` değişmemiş | Kabul: okuyucu dört koşulu denetler (netleştirme 11); `test_f3_lib` 6 ihlalleri reddeder |
| 45 | Fable, kapanış | "15 / O4'te 18" sayımı AD7'yi içerdiği için karışık | Kabul: sayımlar ayrı yazıldı (netleştirme 2) |

**Sonuç okuması (Fable, 2026-12-17, F3'ten sonra).** Karar **"şu değişikliklerle kabul"**. Kapı, okuma tablosu, mekanizma
etiketi, AD7 kuralı ve N cümlesi ön kayda sadık; sonuç değişmedi. Fable rakamları arşivle nokta denetimle karşılaştırdı;
`read_f3.py`'yi yeniden koşmadı. Dört zorunlu madde yorum cümleleriyle ilgiliydi:

| # | Kaynak | Bulgu | Karar |
|---|---|---|---|
| 46 | Fable ZORUNLU | AD5'in nokta tahmini AD4'ünkinden büyük; AD4'ün yöntemiyle (yalnız gün) AD5'in Holm p'si 0,052 olurdu. "AD4 geçti, AD5 geçmedi" ayrımı örnekleme yöntemini yansıtıyor olabilir | Kabul: §6.2'ye yöntem farkı ve "bu tur AD4'ün AD5'ten iyi olduğunu göstermez" |
| 47 | Fable ZORUNLU | §6.3 madde 3 "tamamına yakını" aşırı: 2019'da üçte iki; maliyetsiz fark saptanmadı | Kabul: nokta tahmini kaydıyla üçte iki / tamamı |
| 48 | Fable ZORUNLU | §6.3 madde 1'in nedensel cümlesi 2020'de tutmuyor (sabit portföy maliyetsiz de üstte); 12 hücre bağımsız değil | Kabul: maliyetsiz sayılar, pencereye göre okuma, bağımsızlık notu; plan §9.2.6 de |
| 49 | Fable ZORUNLU | §6.5 K-F12-1 ile ilişkiyi söylemiyor: M9 = AD4'ün eğitim süreci M8'inkiyle aynı | Kabul: §6.5 ve plan §9.2.6 |
| 50 | Fable öneri | Sonradan denetim: üç grup üzerinde t-testi (tohum yayılımıyla) | Kabul, "sonradan" etiketiyle (§6.2); değerler kendi hesabımla doğrulandı |
| 51 | Fable öneri | §6.3 madde 4 nokta tahmini diye yazılsın, maliyetsiz sayılar eklensin | Kabul (`trials.jsonl` `U` satırlarıyla doğrulandı) |
| 52 | Fable öneri | §6.4: sonda tek tohum ve tek iterasyon | Kabul |
| 53 | Fable yön | İkinci tur açmadan F4; istenirse tek aday AD8 | Kullanıcı kararı (§6.5) |
| 54 | Fable öneri (F4) | AD5 sarmalayıcısı M8 ve M9'da ön kayıtlı betimsel kol | F4 tasarımına not (§6.5) |
| 55 | Fable (F4 beyanları) | F4 ön kaydına geçecek 9 beyan; 8'inci madde eski DSR sapmasını (0,4031) açık sayıyordu | Kabul: §6.5'e işlendi. 8'inci madde düzeltildi: sapma Faz 9 A1/A9'da kapandı (`evaluation/sharpe.py`, makale örneği 0,9004 ±1e-4; eski işlev oraya yönlenir) |
