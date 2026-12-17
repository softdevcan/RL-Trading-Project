# Faz 12 F4 — M9 ön kaydı

**Durum:** **v1.0 DONDURULDU (2026-12-17)**, etiket `m9-prereg-v1` · kullanıcı kararları K-F4-1..4 §10'da · girdi: F3 sonucu ([F2 belgesi](phase-12-f2-candidates.md) §6: okuma
O3, M9 önerisi AD4) ve plan kararları K-F12-1, K-F12-8, K-F12-9 · danışma: hakem-rl + hakem-finans iki okuma yaptı (ilk
okumada ikisi de küçük revizyon, ikinci okumada ikisi de Kabul); son kapı Fable **G-F** ilk okumada "şu değişikliklerle
dondurulabilir" dedi (3 BÜYÜK, 6 KÜÇÜK), v0.4 bunları işledi; ikinci okumada "dondurulabilir" (5 KÜÇÜK, v0.5'te
işlendi; §12) · dondurma: kullanıcı onayıyla commit ve gönderilmiş
etiket `m9-prereg-v1`; bu belge bundan sonra değişmez, sapma yeni sürümle (v1.x) yazılır · üst belge [phase-12-plan.md](phase-12-plan.md) §4 F4–F6.

## 0. Özet

- **M9 nedir:** M8'in ana kolu (M-none) M8 yapılandırmasıyla, 2026-11-09'a kadarki veriyle yeniden eğitilir. Dörder
  tohumluk üç topluluk kurulur. Topluluğun günlük kararı, dört politikanın hedef ağırlıklarının ortalamasıdır.
- **Eğitim süreci M8 ile aynıdır.** K-F12-1'in "daha iyi bir eğitim süreci" hedefi F3'te karşılanmadı (K-F12-9). M9'un
  M8'den farkı yürütme katmanı (topluluk, K-F12-8) ve güncel eğitim verisidir.
- **Birincil soru (K1, yürütme katmanı testi):** topluluk, kendi üyelerinin ortalamasından yüksek maliyet sonrası Sharpe
  verir mi? F3'te bu fark
  2019'da +0,143, 2020'de +0,108 idi. Farkın çoğu devir düşüşünden (maliyet bileşeni) geliyordu.
- **K1 mekanik bir etkiyi sınar.** Eğitimsiz politikalardan aynı biçimde kurulan topluluk da tasarım pencerelerinde aynı
  büyüklükte fark verdi: 2019'da +0,168, 2020'de +0,117 (§1). "Destekler" M9'un bir strateji olarak işe yaradığını
  göstermez; eğitimden bağımsız bir yürütme etkisinin yeni veride sürdüğünü gösterir. Eğitimin katkısını K4 (eğitimsiz
  topluluk), günlük kararların katkısını K3 (sabit portföy) gösterir; ikisi de betimseldir. Tasarım pencerelerinde M9
  adayı sabit portföyün iki yılda da altındaydı, eğitimsiz topluluğa göre farkın işareti yıldan yıla değişti.
- **Bu ön kayıtta M9'un eğitimine ya da günlük kararlarının değerine dair doğrulayıcı hipotez yoktur.** O sorular K3 ve
  K4'te yalnız betimsel okunur (Fable G-F ikinci okuma A2).
- **Doğrulayıcı tek kanıt:** ileri pencerenin ilk L = 252 seansı (K-F4-1). İlk yürütme günü **2027-01-04** (§4; K-F4-4).
  126. seansta betimsel ara bakış; okuma bir kez yapılır.
- **Test ve güç** (§5, §6; Fable G-F B1): bootstrap testi nominal %5 eşiğinde fazla "destekler" diyordu. Gerçek etkinin
  sıfır olduğu yapay ileri pencerelerde bu oran 2019 günlerinde 0,07, 2020 günlerinde 0,10–0,19 idi. Eşik, koşudan önce
  yazılan kuralla tasarım pencerelerinde kalibre edildi: **p ≤ 0,001**. Bağımsız doğrulama koşusunda (gerçek testteki
  10.000 tekrar, yeni tohum) bu eşikte gerçek etki sıfırken red oranı en çok 0,036 idi. Etki gözlenen kadar sürerse güç
  126 seansta 0,49–0,62, 252 seansta 0,80–0,82; yarısı kadarsa 0,09–0,21 ve 0,18–0,24. Boş kol gruplarında 0,31–0,35.
  Etki altı aday arasından seçilmiş iki görülmüş yıldan alındı; gerçek etki daha küçük olabilir.

## 1. Soru ve hipotez

**K1 — yürütme katmanı testi (topluluk, üyelerine göre; birincil, tek hipotez; F2 §6.5 beyan 2):** M9'un dörder tohumluk toplulukları, ileri pencerenin ilk L seansında
kendi üyelerinin ortalamasından daha yüksek maliyet sonrası fazla getiri Sharpe'ı üretir mi? Tek yönlü; yön F3'te koşudan
önce yazılan protokolle seçildi.

- **Ölçü** F3'teki AD4 ölçüsüdür: T = (1/3) Σ_g [SR(topluluk_g) − (1/4) Σ_{s∈g} SR(üye_s)].
  - SR: yıllıklandırılmış fazla getiri Sharpe oranı (`marl.selection.excess_sharpe`).
  - Maliyet 20 bps gidiş-dönüştür, yani tek yönde 10 bps (`marl/CLAUDE.md`).
  - Risksiz faiz M8 ileri okumasınınkiyle aynıdır (M8 ileri okuma eki §3): EVDS fonlama oranı, A8 gecikmesi, ileri deponun
    kendi kopyası.
- **Kapsam:** K1 yalnız "topluluk kendi üyelerinden iyi mi" sorusunu sorar. Piyasayı, endeksi ya da kural portföylerini
  yenme sorusu değildir; etiket her yerde "üyelerine göre" diye yazılır (§5).
  - Çıkarım bu üç sabit gruba ve bu piyasa yoluna koşulludur (§5, beyan).
  - Kazancın kaynağı F3'te maliyetti; maliyetsiz fark saptanmadı. K1 bu yüzden "topluluk daha iyi öğreniyor" diye değil,
    "topluluğun devir avantajı yeni veride sürüyor" diye okunur.
  - **K1'in iki bileşeni de mekaniktir** (Fable G-F B3). Eğitimsiz politikalardan kurulan topluluk tasarım pencerelerinde
    aynı büyüklükte T verdi: 2019'da +0,168, 2020'de +0,117; M9 adayınınki +0,143 ve +0,108 (`scripts/marl/f4_untrained_ad4.py`
    → `measurements/phase12-f4/untrained_ad4.json`, commit e0f6728, temiz ağaç; F3 değerlendiricisi, yalnız doğrulama
    pencereleri). "Destekler" M9'un bir strateji olarak işe yaradığını göstermez; eğitimden bağımsız, mekanik bir yürütme
    etkisinin sürdüğünü gösterir. Bilgi taşıyan karşıtlıklar K3 ve K4'tür; ikisi de betimseldir.
- **T'nin iki bileşeni** (§5'te önceden yazılan okuma kuralı): T = T₀ + T_m.
  - T₀ maliyetsiz T'dir (0 bps): ortalama alma ya da çeşitlenme bileşeni. Dört üyenin ortalaması üyelerden daha az
    oynaktır. Bu bileşenin işareti üyelerin getirisinin işaretine bağlıdır: üyeler kazanırken T'yi artırır, kaybederken
    düşürür.
  - T_m = T − T₀ maliyet bileşenidir: topluluğun devri üyelerinkinden düşük olduğu için maliyeti de düşüktür.

**Betimsel karşıtlıklar (karar kuralı yok):**
- **K2 yeniden eğitim:** M9 topluluğu ↔ M8'in aynı tohum gruplarından, son kontrol noktasıyla kurulmuş topluluğu (§2).
  - Yalnız yeniden eğitimi ölçer, AD4'ü sınamaz (F2 §6.5 beyan 2).
  - **Veri asimetrisi:** M9, 2025'i ve 2026-11-09'a kadarki veriyi gördü, M8 görmedi. K2'deki fark yeniden eğitimin yanında
    eğitim verisinin uzunluğunu ve yakınlığını da içerir. İleri pencere ikisi için de örneklem dışıdır.
  - Güç yok (§6): 126 seansta en küçük saptanabilir fark ~0,51 Sharpe.
- **K3 sabit portföy:** M9 topluluğu ↔ kendi sabit portföyü (O3 referans kolu; F2 §2.4, §6.5). Okuması §5'te önceden
  yazılı. Tasarım pencerelerinde topluluk sabit portföyün altındaydı: 2019'da −0,088, 2020'de −0,280 Sharpe
  (`untrained_ad4.json`).
- **K4 eğitimin katkısı:** M9 topluluğu ↔ eğitimsiz topluluk (aynı gruplar, aynı katman, aynı maliyet). Tasarım
  pencerelerinde fark 2019'da −0,093 (üç grubun hiçbirinde pozitif değil), 2020'de +0,143 (üç grubun ikisinde pozitif)
  Sharpe; işaret tutarsız (`untrained_ad4.json`). Güç yok (K2 gürültü tabanı, §6). Okuması §5'te önceden yazılı.
- **K1-R replikasyon:** K1'in aynısı M9'un boş kol tohumlarıyla (§2).
- **K1-M8 katmanın eski politikalarda etkisi:** K1'in aynısı M8-son-nokta topluluğu ile M8 üyeleri arasında (K-F12-8: M8
  politikaları aynı katmanla da raporlanır). K1, K1-M8 ve K2 birlikte, kazancın katmandan mı yeniden eğitimden mi
  geldiğini ayırır.
- **Eğitimsiz üyeler, AD5 sarmalayıcısı, kural portföyleri** (§2).

## 2. Kollar

| Kol | Tanım | Tohumlar | Rol |
|---|---|---|---|
| **M9-üye** | M-none, M8 yapılandırması, son kontrol noktası | 201–212 | K1 tabanı |
| **M9-topluluk** | M9-üyelerinden dörder tohumluk topluluk: hedef ağırlıkların günlük ortalaması, tek `weights.project` | {201–204}, {205–208}, {209–212} | K1 adayı |
| **M9-boş** | M9-üye ile aynı, yalnız tohum farklı; toplulukları da kurulur | 213–224; {213–216}, {217–220}, {221–224} | K1-R, K2 gürültü tabanı |
| **M8-son-nokta topluluğu** | M8 2026 katının M-none politikaları, son kontrol noktası (`ckpt_0100`), aynı gruplar | 201–212 | K2, K1-M8 (betimsel) |
| **Sabit portföy** | M9-topluluğun eğitim penceresindeki ortalama hedefi, sabit ağırlıkla tutulur (F3 kurulumu) | grup başına | K3 (betimsel) |
| **Eğitimsiz** | M9 yapılandırmasıyla kurulan eğitimsiz politikalar (F0 kurulumu), üye ve topluluk | 201–212 | K4 ve eğitimsiz T (betimsel; plan F4) |
| **AD5** | η = 0,25 kısmi uyarlama; M9-üyelerine ve M8 2026 M-none politikalarına (son nokta, K2 ile aynı politikalar) | 201–212 | betimsel (F2 §7 #54) |
| **Kural portföyleri** | ew, bh, minvar, hrp (M8 ile aynı defter, aynı maliyet, aynı panel, aynı L seans) | — | betimsel |

- **Grup bileşimi** koşudan önce sabittir (F2 §6.5 beyan 3). F3'teki gruplarla aynıdır.
- **M8'in yapılandırmasının yeniden koşusu** (plan F4 satırı) ayrı bir kol değildir: M9-üye zaten odur.
- **M8-son-nokta topluluğu neden son nokta?**
  - M8'in ileri defteri doğrulamada seçilmiş noktaları kullanır. Seçimi karıştırmamak için K2'de son nokta alınır; F3'te
    seçim yararsız ya da belirsiz çıktı.
  - Bu politikalar ayrı bir arşive (`m8-2026-final`) SHA'larıyla kopyalanır. M8'in kendi arşivi, ileri defteri ve ön kaydı
    değişmez.
  - Raporlarda iki ad hep ayrı yazılır: "M8-son-nokta topluluğu" (bu belge) ve "M8 ileri defter politikaları" (M8 ön kaydı,
    seçilmiş noktalar).
- **Ürün portföyü** (standart kullanıcının ikinci simülasyonda gördüğü) ayrı bir tam sayılı lot defteridir; okumaya girmez.
  Lot yuvarlaması devri biraz artırabilir; ürün tablosu "araştırma defterinden farklıdır" notunu taşır. Grup: **1. grup
  {201–204}** (K-F4-2).
  - Seçilen grubun bir üyesi eksikse (§3 hata kuralı), ürün portföyü mekanik olarak sıradaki tam gruba geçer ({201–204} →
    {205–208} → {209–212}). Geçiş eğitimden sonra, ilk yürütme gününden önce yapılır ve kaydedilir.

## 3. Eğitim

- **Yapılandırma** M8 §6.2–§6.3 ile birebir:
  - MAPPO; lr 5e-4; 10 epoch; `frames_per_batch` 6000; F = 600.000 kare;
  - başlangıç std 0,12; α = 0,25; ödül `'excess'`; 20 bps gidiş-dönüş;
  - `n_envs` 10; 10 eşit aralıklı kontrol noktası.
  - HPO yok.
- **Eğitim penceresi:** 2013-06-03..2026-11-09; panel `panel_m8` (`m8-v1`, SHA `2b7ea84c…`, 3.364 satır). Panelin son
  satırı 2026-11-09'dur.
  - Etkin eğitim satırları 59..3363 (2013-08-27..2026-11-09; ilk 59 satır gösterge ısınması).
  - Normalizasyon istatistikleri bu pencereden kurulur.
  - **Doğrulama yılı yoktur.** Seçim yapılmaz, son nokta kullanılır (F3: seçim yararsız/belirsiz). Böylece bütün pencere
    eğitime gider.
- **Kare bütçesi** M8 ile aynı (600.000). Eğitim günü başına düşen kare M8'in geç katlarından da azdır (beyan; M8 §6.3).
- **Koşu sayısı:** 24 (M9-üye 12, M9-boş 12) ve 2 eşlik koşusu (§7). F3 hızıyla ~45 dk GPU (3 eş zamanlı koşu).
- **Koşucu:** `scripts/marl/run_m9_train.py`.
  - M8'in eğitim komutunu (`run_m8.train_cmd`, 2026 katı, M-none) birebir kurar; tek fark eğitim sonudur.
  - Bekçi ön kayıtta olmayan işi, tohumu ve pencereyi reddeder.
  - Öz-test 7/7 geçti: komut eşliği, M9 penceresi, bekçi, panel satırları, yapı denetimi, 4 mutasyon ve yarım dizin
    işleyişi.
- **Tohum ve tekrar üretim:**
  - Tohumlama BenchMARL `Experiment` içinde `seed_everything` ile yapılır: Python `random`, NumPy, torch ve torch.cuda.
  - Eğitim GPU'da (cuda), örnekleme CPU'da, iş parçacığı 1, 3 eş zamanlı koşu: M8 ve F3 ile aynı.
  - F3'te aynı ayarlarla eşlik denetimi GPU'da 10/10 bit-eş geçti (`measurements/phase12-f3/train_manifest.json`).
  - Bit-eş tekrar üretim yalnız bu makinede, bu sürücüde ve bu kütüphane sürümlerinde gösterilmiştir: RTX 4060, torch
    2.6.0+cu124, BenchMARL 1.4.0, TorchRL 0.7.2. Başka donanımda tekrar üretim iddia edilmez. Arşiv SHA'ları bu koşunun
    kaydıdır.
- **Yarım kalan koşu:**
  - Kontrol noktasından sürdürülmez; aynı tohumla boş bir dizinde sıfırdan yeniden başlar.
  - Yarım dizin silinmez: yanına `s<tohum>.yarim<k>` adıyla taşınır. Başlangıç sayısı (`n_starts`) taşınan dizinlerden ve
    `run.log`'dan sayılır; manifest'te `restarted` listesine yazılır.
  - Yeniden başlatılan her koşu `run_m9_train.py --repro` ile ayrı bir dizinde (`train/repro/`) aynı komut ve bekçiyle bir
    kez daha sıfırdan koşulur. Manifest'in `repro` bölümü kontrol noktası ve son politika SHA'larını karşılaştırır. Fark
    raporlanır; okumada ilk tamamlanan koşu kullanılır.
- **Hata kuralı:** çöken koşu aynı tohumla bir kez yeniden başlatılır. İkinci çöküşte hücre eksiktir. Eksik üyesi olan
  grup K1'e girmez; sayısı raporlanır.

## 4. İleri pencere ve defter

- **İlk yürütme günü (tek tanım; Fable G-F B2):** etiketten önce yazılmış bir tarihtir: **2027-01-04** (K-F4-4, kullanıcı
  kararı).
  Piyasaya bakılarak ertelenmez. Bu tarihten önce (commit zamanı, TRT) şu dört koşul sağlanmış olmalıdır:
  1. `m9-prereg-v1` etiketi gönderilmiş;
  2. politika arşivleri ve SHA'ları commit'lenmiş (§7);
  3. topluluk yolu eşliği geçmiş ve commit'lenmiş (§7);
  4. okuma betiği öz-testi ve sabit çıktı şemasıyla commit'lenmiş (§7, okuma kodu).
  - Dört koşul daha önce sağlansa da başlangıç öne alınmaz.
  - Biri gecikirse ilk yürütme günü, en geç sağlanan koşulun commit'inden (etiket için gönderiminden) sonraki ilk seanstır.
    Kayma ve nedeni olay tarihli `log.jsonl`'a yazılır. Pencere yine tam ilk L seanstır.
  - Kayma 20 seansı aşarsa ilk yürütme günü ön kaydın yeni sürümüyle (v1.x) yeniden yazılır. Yeni tarih yine önceden
    yazılır, kayma beyan edilir (Fable G-F ikinci okuma A5).
  - F5 eğitimi dondurmadan sonraki ilk uygun günde başlar; arşiv ve SHA commit'i eğitim bittikten sonraki ilk iş gününde
    yapılır.
- **İlk karar satırı:** ilk yürütme gününden önceki son panel satırı (M8 ileri okuma eki §2 kuralı,
  `eval_fold_m8.decision_rows`). Defter tam nakitle başlar.
- **Geriye doldurma (yazılı kural):** defter ilk yürütme gününden itibaren işler. Günlük iş seans kaçırırsa ya da M9
  defteri VDS'e ilk yürütme gününden sonra dağıtılırsa eksik seanslar M8 günlük işinin boşluk doldurma kuralıyla aynı
  panel satırlarından doldurulur (`marl/forward_job.py`: k gün sonra tek çalışma = her gün çalışma, bit-eş). Politikalar ve
  kod ilk yürütme gününden önce dondurulduğu için doldurulan seanslar canlı çalışmayla aynıdır. İlk yürütme gününden önceki
  seanslar doldurulmaz ve okumaya girmez.
- **Uzunluk:** tam olarak ilk L = 252 yürütme seansı (K-F4-1; M8 ileri okuma eki §2 ile aynı sayım kuralı). Sonraki seanslar bu
  okumaya girmez.
- **Ara bakış:** 126. seansta betimsel ara bakış yapılır.
  - Verilenler: T, T₀, T_m, üyelerin ortalama Sharpe'ı ve devir. Güven aralığı, p ve etiket verilmez (Fable G-F K1).
  - Durdurma yok. Ara bakıştan sonra hiçbir şey değişmez (§9).
  - Sonuç tablosunda ara bakış ayrı bir satırdır; belirsizlik ölçüsü taşımadığı için nihai okumanın sınırıyla karışmaz.
  - İlk yürütme günü 2027-01-04 ise ara bakış ~2027 Temmuz'dadır, M8'in ileri okumasından (~2027 Mayıs sonu) sonra.
- **2026-11-10..başlangıç arası** satırlar eğitimde de okumada da yoktur.
  - Yalnız gözlem geçmişi olarak girer (göstergelerin geriye bakan penceresi).
  - Bu satırlar ileri panelin nedensel yama kuralıyla kurulur (aşağıda).
- **Panel:** M8 ileri paneli (`marl/forward_panel.py`; aynı veri kapısı, aynı nedensel yama kuralı; M8 ileri okuma eki §3).
  - Ortak piyasa verisidir. M8 deposu ve tek yazar bekçisi değişmez; M9 defteri paneli salt okur.
  - **Yama farkı:** M9'un eğitim verisi `m8-v1` kuralıyla, ileri verisi nedensel kuralla kurulur (M8 ileri okuma eki §3).
    Fark ölçülmedi; K1'e etkisi bilinmiyor. K1 aynı paneldeki iki portföyü karşılaştırdığı için farkın etkisinin mutlak
    düzeylerde ve K3'te daha büyük olması beklenir (beklenti, ölçüm değil).
- **Defter:** `marl/sim_ledger.py`, kesirli mod, tam nakitle başlar, t kapanışında karar, t+1 açılışında yürütme.
  - Topluluk için yeni bir strateji sınıfı yazılır.
  - M8 yolu bit-eş kalır.
  - Topluluk yolu F3 değerlendiricisinin AD4 serisini 2020 penceresinde bit-eş üretmelidir (§7).
- **Veri olayları:** M8 ileri okuma eki §5'in kuralları aynen (evren sabit, eksik hücre, uzun işlem dışı kalma, gün
  kapısı, kaynak bozulması).
- **M8 ile ortak piyasa yolu:** M8 ve M9 ileri okumaları aynı günleri paylaşır (M8 ileri penceresi 2026-11-23'te başladı).
  İki okuma bağımsız örneklem değildir; ortak kanıt gibi birleştirilmez.
- **M8 ile sıra (Fable G-F K3):** M9'un ara bakışı ve K1-M8 ile K2 tabloları, M8'in ileri okumasından (126. seans) önce
  üretilmez. M9 defterine bakarak hiçbir M8 kararı değişmez (M8 ileri okuma eki §9).

## 5. İstatistik ve karar kuralı

**K1 — yürütme katmanı testi (birincil).**
- **Birim:** üç sabit grup.
- **Belirsizlik:** gün bloklu dairesel bootstrap (blok 10, B = 10.000, tohum 0). Gruplar sabit kalır; F3'teki AD4
  yöntemidir.
- **Tek yönlü bootstrap p:** bootstrap T'lerinin ≤ 0 payı (yüzdelik yöntem; v0.3 ile aynı hesap).
- **Eşik p ≤ 0,001 (kalibre; Fable G-F B1, §6).**
  - Nominal 0,05 eşiği bu testte nominali aşıyor. Tasarım günlerinden kurulan ve gerçek etkinin sıfır olduğu yapay ileri
    pencerelerde p ≤ 0,05 oranı 2019'da 0,065–0,066, 2020'de 0,098–0,153, 2020 boş kol gruplarında 0,158–0,188 idi.
  - Eşik koşudan önce yazılan kuralla seçildi: altı durumun (3 gün havuzu × 2 pencere uzunluğu) hepsinde boyutu ≤ 0,05
    tutan en büyük p değeri. Aynı kuralla kalibre edilen iki düzeltilmiş yöntemden (temel ve BC bootstrap) hiçbiri daha
    yüksek güç vermedi: BC benzetim hatası içinde aynı (en küçük güç 0,331'e karşı 0,337), temel daha düşük (0,214).
  - Bu eşikte boyut, bağımsız doğrulama koşusunda (B = 10.000, yeni tohum) 0,006–0,036'dır; seçim koşusunda
    0,004–0,045'ti. Eşik en kötü durumdan (boş kol grupları) gelir; ana gruplarda test tutucudur.
- **Etiket (önceden):** her yerde "K1 yürütme katmanı testi (topluluk, üyelerine göre): <etiket>" biçiminde yazılır.
  - **üyelerine göre destekler:** p ≤ 0,001;
  - **üyelerine göre çelişir:** T < 0 ve bootstrap'ın tek yönlü %95 üst sınırı < 0;
  - aksi hâlde **belirsiz**. T < 0 ise "belirsiz (nokta tahmini negatif)" yazılır.
  - Etki sürerse çelişir etiketine pratikte ulaşılmaz: doğrulama koşusunun yapay pencerelerinde oranı en çok 0,004 idi.
    Gerçek etki sıfırsa oranı 0,031–0,070'tir (§6). Etki sürerken okuma fiilen "destekler" ile "belirsiz" arasındadır.
  - Sonuç tablosunda p, eşik ve T hep birlikte verilir.
- **Tanımsız Sharpe** (Fable G-F K5; M8 ileri okuma eki §6, §7): bir serinin pencere içindeki fazla getiri standart
  sapması 0 ise (tümüyle nakit) SR 0 alınır. Tanımsız seri sayısı raporlanır; varsa etikete `tanimsiz_uyarisi` eklenir.
- **Koşullu boş durum beyanı** (F2 §3.1):
  - Eşik "bu üç grupta etki sıfır" koşullu boş durumunda kalibre edildi (§6).
  - K1'in sorusu dağıtılan, sabitlenmiş bu üç topluluk hakkındadır. Bu soru için koşullu boş durum doğru boş durumdur.
  - Başka tohumlarla kurulacak topluluklara genelleme iddiası kurulmaz. O soruda yöntem nominali aşabilir: F3
    benzetiminde yalnız gün yöntemi tohum etkisi varken (S2–S3) 0,10 eşiğinde 0,137–0,273, 0,0167 eşiğinde 0,043–0,170
    oranında reddetti. Koşullu boş durumda boyut bu belgede ölçüldü (§6); tohum etkisi varken 0,001 eşiği ölçülmedi.
  - Etiket her yerde bu beyanla aynı satırda yazılır.
- **Ayrışım ve okuma kuralı (önceden; etiketi değiştirmez):**
  - Etiketin yanında T₀, T_m ve üyelerin pencere içindeki ortalama Sharpe'ı yazılır.
  - Üyelerin ortalama Sharpe'ı ≤ 0 ise etiketin yanına **"rejim koşullu"** notu eklenir: ortalama alma bileşeni o rejimde
    T'yi aşağı çeker. 126 seanslık yapay pencerelerin %27–40'ında üye ortalaması ≤ 0'dı; o pencerelerde T'nin ortalaması
    0,014–0,095'e düştü (§6).
  - Bu aralık yalnız 2019 ve 2020 gün havuzundan gelir; iki yılda da üyelerin Sharpe'ı pozitifti. Derin negatif bir rejim
    ölçülmedi. T₀ üyelerin Sharpe düzeyiyle ölçeklendiği için böyle bir pencerede T₀ bu aralıktan çok daha negatif
    olabilir.
  - **T_m neden tek başına sınanmıyor?** T_m yapay pencerelerin hepsinde pozitifti (§6). Devri düşüren ortalamanın
    neredeyse mekanik sonucudur; sınaması bilgi taşımaz. T, devir avantajının net olarak sürüp sürmediğini sorar. T₀
    üyeler kazanırken T'yi yukarı, kaybederken aşağı iter; bu yüzden T₀ her zaman ayrı raporlanır.
- **Önceden yazılan okuma cümleleri:**
  - destekler ve üye ortalaması > 0: "Topluluğun maliyet sonrası avantajı yeni veride üyelerine göre sürdü. Kaynağı devir
    düşüşü (T_m) ve ortalama alma (T₀)."
  - destekler, rejim koşullu: "Avantaj, üyelerin zarar ettiği bir pencerede sürdü. Ortalama alma bu rejimde T'yi düşürür;
    kalan avantaj devir düşüşünden."
  - belirsiz, T_m > 0, T₀ < 0 ve rejim koşullu: "Devir düşüşü sürdü. Ortalama alma, üyelerin negatif getirisiyle T'yi
    aşağı çekti. K1 bu pencerede ayırt edilemedi."
  - diğer belirsizler: "K1 bu pencerede ayırt edilemedi (güç §6)."
  - çelişir: "Bu pencerede topluluk, üyelerinin ortalamasından düşük maliyet sonrası Sharpe verdi." Ardından iki durumdan
    biri yazılır:
    - T_m ≤ 0 ise "devir avantajı kayboldu";
    - T_m > 0 ise "ortalama almanın negatif katkısı (T₀) devir avantajını aştı".
  - **K3 ile birlikte:**
    - destekler ve topluluk sabit portföyün altında: "Topluluk üyelerinin işlem maliyetini düşürüyor; ama günlük kararlar
      sabit ortalama ağırlığa göre değer katmıyor (F3'teki O3 tablosu sürüyor)."
    - destekler ve topluluğun nokta tahmini sabit portföyünkinden yüksek: "Bu pencerede topluluğun nokta tahmini sabit
      portföyün üstünde. K3 betimseldir: tek pencere, karar kuralı yok."
  - **Eğitimsiz kolla birlikte (Fable G-F B3):**
    - Eğitimsiz topluluğun T'si M9'un T'sinin yarısından büyükse: "Kazanç eğitimden değil, yürütme katmanından geliyor."
      Tasarım pencerelerinde durum buydu (§1). Kural yalnız M9'un T'si > 0 iken uygulanır; değilse bu cümle yazılmaz
      (Fable G-F ikinci okuma A3).
    - K4'te M9 topluluğu eğitimsiz topluluğun altındaysa: "Bu pencerede eğitim, aynı katmandaki eğitimsiz politikalara göre
      değer katmadı." Üstündeyse: "Bu pencerede M9 topluluğunun nokta tahmini eğitimsiz topluluğun üstünde. K4 betimseldir:
      tek pencere, karar kuralı yok."
- **K1'in yanında verilenler** (etiketi değiştirmez):
  - grup başına T_g ve işaret sayısı;
  - grup t-testi (serbestlik 2; F3'te sonradan yapılan denetim, burada önceden yazıldı);
  - blok 5 ve 20 ile p;
  - devir;
  - K1-R (boş kol grupları) ve K1-M8 (M8-son-nokta topluluğu), aynı ayrışımla.

**Betimsel** (K2, K3, K4, eğitimsiz T, AD5, kurallar):
- Δ ve gün bloklu %95 güven aralığı;
- devir, nakit, etkin hisse, satış engeli;
- 0 / 10 / 25 / 50 bps ex post;
- kural portföyleri (ew, bh, minvar, hrp) maliyet sonrası, aynı panelde ve aynı L seansta;
- M8 ileri okuma eki §6.4'teki girdi desteği oranları (eşik §7'de).

Betimsel karşıtlıklarda "üstün" ya da "daha iyi" denmez.

**DSR** (şişirilmiş Sharpe düzeltmesi; Fable G-F K4): **N ≥ 180** (alt sınır). F3'e kadar 169 ayrık deneme (F2 §6.5 beyan
8) ve bu ön kaydın ileri pencerede ölçtüğü 11 ayrık yapılandırma: M9-topluluk, M9-üye, M9-boş topluluğu, M9-boş üye,
M8-son-nokta topluluğu ve üyeleri, eğitimsiz üye ve topluluk, AD5 (M9 ve M8-son-nokta üzerinde), sabit portföy. Kural
portföyleri M8'de de vardı, yeniden sayılmaz. Okumada deneme kaydına eklenir. Hesap
`evaluation/sharpe.py::deflated_sharpe_ratio` ile yapılır ve betimseldir. M8 ileri okuması ile M9 ayrı denemedir, ama aynı
piyasa yolunu paylaştıkları için bağımsız değildir (beyan).

## 6. Boyut ve güç (ölçüm)

**Gerçek test, iç içe benzetim** (Fable G-F B1): `scripts/marl/f4_size.py` → `measurements/phase12-f4/size_m9.json`
(commit b910e11, temiz ağaç). Yalnız F3'ün 2019 ve 2020 doğrulama serilerini okur.
- **Dış pencere** bir yapay ileri penceredir: gün havuzundan L günlük dairesel blok örneklemi (blok 10, 1.000 pencere).
- **İç bootstrap** ön kayıtlı testin kendisidir: pencerenin kendi günleri içinde (blok 10, 1.000 tekrar).
- **Senaryolar:** "boş" (her grubun havuzdaki T'si topluluk serisine sabit günlük kaymayla 0'a çekilir), "yarı"
  (gözlenenin yarısı), "gözlenen" (kayma yok).
- **Yöntemler:** yüzdelik (v0.3), temel (pivot) ve BC (yanlılık düzeltmeli yüzdelik).
- **Seçim kuralı** betiğin başına tam koşudan önce yazıldı. İki duman denemesinden sonra iki kez değişti, ikisi de tam
  koşudan önce:
  1. 40 pencerelik denemeden sonra: ilk taslak yöntemleri yalnız nominal 0,05'te karşılaştırıyordu. Bu, fazla reddeden
     yöntemleri dışlar, az reddedeni ödüllendirirdi. Kural bütün yöntemleri aynı boyutta karşılaştıracak biçime getirildi
     (betikte yazılı).
  2. 30 pencerelik ikinci denemede boş durumdaki p'lerin 0'da yığıldığı görüldü. Kalibre eşik "boş p'lerin %5 yüzdeliği"
     yerine "boyutu ≤ 0,05 tutan en büyük p değeri" (tutucu eşik) olarak tanımlandı.
- Tam koşu bir kez yapıldı. Sonra betimsel bir sütun (çelişir oranı) eklenip aynı tohumlarla yeniden koşuldu; bütün
  hücreler ve seçim bit-eş çıktı.

**Nominal 0,05'te boyut** (gerçek etki sıfırken p ≤ 0,05 oranı; 126 / 252 seans):

| Gün havuzu | yüzdelik (v0.3) | temel | BC |
|---|---|---|---|
| 2019 | 0,066 / 0,065 | 0,016 / 0,016 | 0,070 / 0,069 |
| 2020 | 0,153 / 0,098 | 0,063 / 0,039 | 0,167 / 0,099 |
| 2020, boş kol grupları | 0,188 / 0,158 | 0,078 / 0,066 | 0,192 / 0,153 |

- Gerçek etki sıfırken de pencere T'sinin ortalaması pozitiftir (+0,006 ile +0,036): küçük örneklem yanlılığı.
- Fable'ın kendi benzetimi (400 × 1.000) aynı yönü vermişti: 2019'da 0,058–0,062, 2020'de 0,113–0,120, boş kol
  gruplarında 0,140–0,168.

**Seçilen test: yüzdelik, p ≤ 0,001.** Kalibre eşikte en küçük güç (gözlenen senaryo, altı durum) yüzdelikte 0,337, BC'de
0,331, temelde 0,214 idi. Seçim koşusunun boyut ve güç tablosu (iç bootstrap B = 1.000, eşiğin seçildiği çekilişler; yalnız
seçim kaydı olarak):

| Gün havuzu | Gözlenen T | Boyut (126 / 252) | Güç, gözlenen (126 / 252) | Güç, yarı (126 / 252) |
|---|---|---|---|---|
| 2019 | +0,143 | 0,010 / 0,004 | 0,54 / 0,84 | 0,11 / 0,22 |
| 2020 | +0,108 | 0,032 / 0,012 | 0,65 / 0,86 | 0,25 / 0,27 |
| 2020, boş kol grupları | +0,100 | 0,038 / 0,045 | 0,34 / 0,35 | 0,15 / 0,15 |

**Doğrulama koşusu** (Fable G-F ikinci okuma A1; kural koşudan önce yazıldı): yukarıdaki boyut eşiğin seçildiği
çekilişlerde ölçüldüğü için kural gereği ≤ 0,05'tir; bağımsız bir doğrulama değildir. Güç de iç bootstrap B = 1.000 ile
ölçüldü, gerçek test B = 10.000'dir.
- Yöntem ve eşik sabit (yüzdelik, p ≤ 0,001). Yeni tohum; iç bootstrap B = 10.000; 1.000 dış pencere; aynı altı durum ve
  üç senaryo (`f4_size.py --validate` → `measurements/phase12-f4/size_m9_validation.json`).
- Eşik bu koşuya göre değişmez. Herhangi bir durumda boyut 0,064'ü (0,05 + iki benzetim hatası) aşarsa ön kayıt G-F'e geri
  döner. Aşmazsa §0, §6 ve K-F4-1'in boyut ve güç sayıları bu koşudan yazılır.
- **Sonuç: geçti** (commit 5ce9b57, temiz ağaç). En büyük boyut 0,036 (boş kol grupları, 126 seans). Bu belgedeki boyut ve
  güç sayıları bundan sonra bu koşudandır:

| Gün havuzu | Gözlenen T | Boyut (126 / 252) | Güç, gözlenen (126 / 252) | Güç, yarı (126 / 252) |
|---|---|---|---|---|
| 2019 | +0,143 | 0,009 / 0,006 | 0,49 / 0,82 | 0,09 / 0,18 |
| 2020 | +0,108 | 0,019 / 0,021 | 0,62 / 0,80 | 0,21 / 0,24 |
| 2020, boş kol grupları | +0,100 | 0,036 / 0,024 | 0,31 / 0,35 | 0,13 / 0,15 |

- Güç, seçim koşusundakinden (B = 1.000) 0,01–0,06 düşük. Fable'ın beklediği yön budur: 10.000 tekrarla "p ≤ 0,001" daha
  keskin bir sınırdır.
- Nominal 0,05'te boyut doğrulama koşusunda da aşılıyor: 2019'da 0,078, 2020'de 0,107–0,137, boş kol gruplarında 0,176.

- **"Belirsiz" olasılığı** ≈ 1 − güç; çelişir oranı doğrulama koşusunda gözlenen senaryoda en çok 0,004, boş senaryoda
  0,031–0,070 (`contradict_rate`). Etki gözlenen kadar sürerse ana gruplarda "belirsiz" olasılığı 126 seansta 0,38–0,51,
  252 seansta 0,18–0,20.
- **Eşik kesiklidir** ve seçim koşusunun en kötü durumundan (boş kol grupları, 252 seans) gelir. Seçim koşusunda boyut,
  eşiğin seçildiği çekilişlerde ölçüldü; bu yüzden bağımsız doğrulama koşusu yapıldı (yukarıda).
- **Sınır:** yapay pencereler iki tek yılın günlerinden kurulur ve koşullu boş durumu (gruplar sabit) sınar. İleri dönemin
  rejimi farklıysa boyut da güç de farklıdır. Bu güç "etki sürerse" gücüdür; etkinin süreceğine dair kanıt değildir.

**Yaklaşık güç ve ayrışım** (v0.2 ölçümü: `scripts/marl/f4_power.py` → `measurements/phase12-f4/power_m9.json`, commit
48429ba). Normal yaklaşımla ve nominal 0,05'le hesaplandı; gerçek testin gücü değildir. Aşağıdaki ayrışım ve gürültü
ölçüleri için kullanılır.
- **Ayrışım:**
  - T_m yapay pencerelerin hepsinde pozitif (`share_cost_component_positive` 1,0).
  - T₀ 126 seanslık pencerelerin %22–27'sinde negatif.
  - Üyelerin ortalama Sharpe'ı 126 seanslık pencerelerin %27–40'ında ≤ 0. O pencerelerde T'nin ortalaması 2019'da 0,095,
    2020'de 0,054, boş kol gruplarında 0,014.
- **Maliyet duyarlılığı** (ana gruplar, `k1_cost_sensitivity`): 10 bps gidiş-dönüşte gözlenen T +0,092 (2019) ve +0,069
  (2020); 40 bps'te +0,246 ve +0,187. Bu maliyetlerde güç yalnız normal yaklaşımla ölçüldü (10 bps'te 126 seansta
  0,26–0,41); kalibre testle ölçülmedi.
- **K2 gürültü tabanı:** aynı yapılandırmanın iki farklı tohum grubunun toplulukları arasındaki fark, iki düzeyli.
  - En küçük saptanabilir fark (MDE80, iki yönlü 0,05): 126 seansta 0,51, 252 seansta 0,36 Sharpe.
  - Yalnız gün belirsizliğiyle 0,30 ve 0,20.
  - K2 ve K4 bu yüzden betimseldir. K4 iki farklı portföyü karşılaştırır; gürültüsü ayrıca ölçülmedi, bu taban onun için
    yaklaşık bir ölçüdür.

## 7. Koşu ve okuma öncesi denetimler

Bu denetimlerden biri bozuksa okuma `UYARILI` olur.

**UYARILI okuma da tek okumadır:**
- etiket UYARILI nedeniyle birlikte raporlanır;
- pencere kaydırılmaz, yeniden okunmaz, seans eklenmez.

Bütünlük denetimi (defter, panel, SHA) okumadan önce bozulursa önce düzeltilebilir bir veri olayı mı diye bakılır.
Düzeltme yalnız M8 ileri okuma eki §5'in olay kurallarıyla yapılır ve olay tarihli kaydedilir.

**Eğitimden önce:**
- **Eşlik denetimi:**
  - M9'u eğitecek koşucunun kendisiyle (`run_m9_train.py --jobs parity`) yapılır. Koşucu değişikliği eşlikten önce
    yapıldığı için eşlik, M9'u eğitecek kodu sınar.
  - Tohum 201 ve 202, `--train-end 2024-12-31`, M9 koşularıyla aynı aygıt ve bayraklar.
  - M8 2026 katı M-none s201 ve s202 koşularının 10 kontrol noktası parametre SHA'sı, son politika SHA'sı ve panel SHA'sı
    bit-eş üretilmelidir.
  - Yalnız SHA karşılaştırılır, başarım okunmaz.
- **Eşlik tutmazsa F5 başlamaz.** Nedeni aranır:
  - kod farkıysa düzeltilir ve ön kaydın yeni sürümüyle (v1.x) eğitimden önce kayda geçer;
  - aynı tohumun iki koşusu birbirini de üretmiyorsa (GPU belirlenimsizliği), bulgu Fable'a götürülür ve tekrar üretim
    kuralı eğitimden önce yeniden yazılır.
- **Pencere bekçisi:** panel 3.364 satır, son satır 2026-11-09 (öz-test). Eğitim bu satırın ötesini görmez.

**Eğitimden sonra:**
- 24/24 koşu, tek commit, temiz ağaç; `restarted` listesi raporlanır.
- **Yapı denetimi (M9 yolu)**, manifest'te ve çıktı değeri okunmadan:
  - her koşunun ayarları ve görev yapılandırması M8 referansıyla (2026 M-none s201) tohum, pencere ve yol dışında aynı;
  - eğitim penceresi ve normalizasyon satırları 59..3363 (2013-08-27..2026-11-09);
  - 10 kontrol noktası M8 ile aynı iterasyon ve karede, dosyaları var.
- Politika arşivleri `data/marl/frozen/m9` ve `data/marl/frozen/m8-2026-final` kurulur ve `verify_archive`'dan geçer.
  M9 arşivi K4 için eğitimsiz başlangıç politikalarını da (aynı tohumlar) içerir.
- Topluluk yolu: `sim_ledger` + `FrozenPolicy` toplulukları, F3 değerlendiricisinin 2020 AD4 serisini bit-eş üretir.

**Okuma kodu (M8 ileri okuma eki §8'in karşılığı; Fable G-F B2):**
- `scripts/marl/analyze_forward_m9.py`, öz-testi ve sabit çıktı şemasıyla **ilk yürütme gününden önce** commit'lenir
  (§4'teki dördüncü koşul). SHA'sı okuma JSON'una yazılır.
- **Öz-test** ileri defteri okumaz:
  - sentetik bir kayıtla K1 hesabını, etiketi, eşiği ve okuma cümlesi seçimini sınar;
  - F3'ün 2020 AD4 serisinden K1'in T'sini (+0,108) bir kez yeniden üretir (tasarım penceresi).
- **Çıktı şeması (sabit):**
  - `checks` (§7);
  - `k1`: `T`, `T0`, `Tm`, `T_g`, `member_mean_sr`, `p`, `threshold`, `verdict`, `regime_conditional`, `sentence`,
    `p_block5`, `p_block20`, `p_ttest`, `undefined`, `missing`;
  - `k1_r`, `k1_m8` (aynı alanlar);
  - `descriptive`: `k2`, `k3`, `k4`, `untrained_T`, `ad5`, `rules`, `input_support`, `cost_ex_post`;
  - `interim` (yalnız L = 252);
  - `provenance`.
- Kod bu ön kayda aykırıysa ön kayıt geçerlidir. Okumadan önce düzeltilebilir, ama ara görünümdeki bir sayıya göre
  değiştirilmez; her değişiklik commit mesajında gerekçelenir.

**Okumadan önce:**
- defter satırları ile `log.jsonl` seans sayacı eşit;
- pencere tam ilk L seans; ilk yürütme günü §4'teki tanımla aynı (kaydıysa nedeni `log.jsonl`'da);
- panel SHA zinciri M8 ileri paneliyle aynı;
- politika SHA'ları arşivle aynı;
- yapılandırma bu ön kayıtla aynı;
- **girdi kayması eşiği:**
  - Ölçü: ileri pencerenin karar satırlarında, M9'un normalizasyon istatistikleriyle kırpılan gözlem (|z| > 5) oranının
    özellik ortalaması. Hesap `analyze_forward_m8.input_support` ile aynıdır.
  - Eşik 0,0082'dir: 2020'nin, 2021 katının eğitim istatistikleriyle ölçülen değeri. Tasarım pencerelerinde görülen en
    büyük kayma budur (COVID yılı). 2019'da oran 0,0007, eğitim pencerelerinde 0,0013–0,0014'tü
    (`measurements/phase12-f4/input_support_design.json`, commit c10a1e9, temiz ağaç).
  - F3'ün kanıtı (AD4, 2020'de de kapıyı geçti) en fazla bu düzeyde bir kaymayı kapsar.
  - Eşik yaklaşık bir sınırdır, tam eşdeğer bir ölçüm değildir. 0,0082, `m8-v1` panelinde ve 2021 katının istatistikleriyle
    ölçüldü. İleri ölçüm ise nedensel yama kuralıyla kurulan panelde ve M9'un daha uzun penceresinin istatistikleriyle
    yapılır. Eşik okumadan sonra değiştirilmez (§9).
  - Oran eşiği aşarsa okuma UYARILI olur, nedeni "girdi kayması" diye yazılır.

## 8. Beyanlar (F2 §6.5, Fable okuması, hakem okumaları)

1. M9'un eğitim süreci M8 ile aynıdır. Fark yeniden eğitim penceresi ve 4 tohumluk topluluktur. K-F12-1 hedefi
   karşılanmadı; M9 K-F12-8 ile tanımlıdır.
2. K2 (M9 ↔ M8-son-nokta topluluğu) AD4'ü sınamaz. Yalnız yeniden eğitimi ve eğitim verisinin uzunluğunu ve yakınlığını
   ölçer (§1). AD4'ün ileri sınaması K1'dir.
3. Grup bileşimi eğitimden önce sabittir (§2).
4. Çıkarım birimi üç topluluktur. Yalnız gün yöntemi kullanıldığı için koşullu boş durum beyanı tekrarlanır (§5).
5. AD4'ün F3 kapısı diğer adaylarınkinden zayıf kanıttır. AD5'e üstünlüğü gösterilmedi (F2 §6.2).
6. O3 etiketi taşınır: "günlük karar katkısı saptanmadı". Sabit portföy referans koludur (K3). M9 yine altında kalırsa
   okuma §5'teki K3 cümlesidir.
7. Kazanç maliyet varsayımına bağlıdır: 20 bps gidiş-dönüşte saptandı, maliyetsiz saptanmadı. 10 bps'te gözlenen T
   yaklaşık üçte bir küçülür (+0,092 ve +0,069), 40 bps'te büyür (+0,246 ve +0,187). Bu maliyetlerde güç yalnız normal
   yaklaşımla ölçüldü (§6).
8. N ≥ 180 alt sınırdır, DSR iyimser yöndedir. M8 ileri okuması ve M9 ayrı denemedir, bağımsız değildir (§5).
9. 2019 ve 2020 görülmüş pencerelerdir; güçteki etki altı aday arasından seçilmiş adaydandır (§6). `m8-v1` yaması notu ve
   AD7'nin sınanamadığı taşınır.
10. K1'in iki bileşeni de mekaniktir: eğitimsiz topluluk tasarım pencerelerinde aynı büyüklükte T verdi (§1). "Destekler"
    eğitimin değil yürütme katmanının etkisidir. Eğitimin katkısı K4'te, günlük kararların katkısı K3'te betimsel okunur.
11. Bootstrap testi nominal 0,05'te fazla reddediyordu; eşik tasarım pencerelerinde kalibre edildi (p ≤ 0,001; §5, §6).
    Kalibrasyon iki görülmüş yılın günlerinden ve koşullu boş durumdan gelir; ileri rejimde boyut farklı olabilir.

Ek beyanlar:
- **Eğitim penceresi** M8'in 2026 katından ~2 yıl daha uzundur (2025 ve 2026-11-09'a kadar). Bu, M8'in 2025 doğrulama ve
  2026 test yıllarını içerir; o yıllar M9 için örneklem içidir (plan §4 F kuralı). K2'deki veri asimetrisi buradan gelir.
- **İleri panel** `m8-v1` yerine nedensel yama kuralıyla kurulur (M8 ileri okuma eki §3, sapma beyanı). Fark ölçülmedi
  (§4).
- **Tekrar üretim** yalnız bu makinede gösterilmiştir (§3).

## 9. Sonuç görüldükten sonra yapılmayanlar

- tohum, grup ya da kol eklemek veya çıkarmak (§3 hata kuralı dışında);
- eşiği, testi, B'yi, blok uzunluğunu, maliyeti, pencere uzunluğunu ya da başlangıcını değiştirmek;
- seçilmemiş bir kontrol noktasını okumak;
- K1'i maliyetsiz ölçüyle ya da yalnız maliyet bileşeniyle (T_m) değiştirmek;
- L seans dolmadan etiketli okuma yapmak (ara bakış §4'teki gibi betimseldir);
- arşivlendikten sonra M9 politikalarını yeniden eğitmek ya da kontrol noktasını değiştirmek;
- ileri pencere içinde politikaları yenilemek ya da ince ayar yapmak;
- topluluğu ağırlık ortalaması dışında bir kuralla (medyan, ağırlıklı ortalama) birleştirmek;
- K-F4-3'ten sonra eğitim penceresini uzatmak;
- UYARILI bir okumanın ardından pencereyi kaydırıp yeniden okumak;
- ürün portföyünün grubunu (K-F4-2) ara bakışa ya da K1 sonucuna bakarak değiştirmek.

**Pano ara görünümü** (Fable G-F K2; M8 ileri okuma eki §9 ile aynı): M9 defteri panoda günlük görünür (ikinci
simülasyon). Bu ara okuma sayılmaz, ama hiçbir karar ona göre değişmez: pencere, kollar, ölçüt, eşik, veri kuralı.
Araştırmacının ara görünümü gördüğü okumada beyan edilir.

Gerekirse yeni bir ön kayıt yazılır ve deneme sayısına eklenir.

## 10. Kullanıcı kararları (2026-12-17, dondurmadan önce)

Dört maddede de öneri seçildi: **K-F4-1 L = 252 seans**, **K-F4-2 1. grup {201–204}**, **K-F4-3 eğitim sonu 2026-11-09**,
**K-F4-4 ilk yürütme günü 2027-01-04**. Kullanıcı ayrıca dondurmayı, gönderimi ve F5'in hemen koşulmasını onayladı.
Aşağıdaki seçenek metni karar anında sunulan hâliyle korunur.

- **K-F4-1 ileri pencere uzunluğu L.**
  - **Öneri 252 seans** (ilk yürütme günü 2027-01-04 ise ~2027 sonu), 126. seansta betimsel ara bakışla (§4).
    - Kalibre testte, etki gözlenen kadar sürerse güç 0,80–0,82; yarısı kadarsa 0,18–0,24 (§6, doğrulama koşusu).
    - Ara bakış ~2027 Temmuz'da, M8'in ileri okumasından sonra betimsel bir sonuç verir.
  - Seçenek 126 seans (~2027 Temmuz): daha erken etiketli sonuç. 252 seçilirse 2027 sonundan önce yalnız aralıksız ve
    etiketsiz ara bakış vardır; daha önce etiketli bir sonuç gerekiyorsa bu seçenek seçilmelidir (Fable G-F ikinci okuma A4).
    - Güç 0,49–0,62 (gözlenen) ve 0,09–0,21 (yarı).
    - "Belirsiz" sonuç olasılığı etki sürse bile 0,38–0,51.
    - Bu seçilirse ara bakış kalkar, metindeki L 126 olur.
- **K-F4-2 ürün portföyü.** Standart kullanıcının ikinci simülasyonda göreceği tek lot portföyü.
  - **Öneri 1. grup** {201–204}: sınanan nesnenin kendisi.
  - Seçenek 12 tohumlu topluluk: F3'te sınanmadı; devri daha da düşük olabilir.
- **K-F4-3 eğitim penceresinin sonu.**
  - **Öneri 2026-11-09:** `panel_m8`'in sonu; VDS'ye bağımlılık yok; M8'in ileri penceresi M9'un eğitimine girmez.
  - Seçenek dondurma tarihi: ileri panelin VDS'deki satırları gerekir; ~6 hafta daha veri. Bu satırlar nedensel yama
    kuralıyla kurulduğu için yama farkını eğitim girdisine de taşır.
- **K-F4-4 ileri pencerenin ilk yürütme günü** (Fable G-F B2: etiketten önce yazılan bir tarih).
  - **Öneri 2027-01-04**, 2027'nin ilk seansı. 252 seanslık pencere kabaca 2027 takvim yılı olur.
  - Gerekçe: F5 eğitimi (eşlik 2 koşu ~6 dk, sonra 24 koşu ~45 dk GPU), arşiv, topluluk yolu eşliği, okuma betiği ve VDS
    dağıtımı için ~2 hafta.
  - Koşullar o güne yetişmezse başlangıç §4'teki kuralla mekanik olarak kayar.
  - F5 dondurmadan sonraki ilk uygun günde koşulur. İlk talimat "bu hafta sonu nihai uzun eğitim yok" diyordu; bu koşu
    uzun değil, ama nihai eğitimdir.

## 11. Sıra ve bütçe

1. Taslak v0.5 (Fable G-F iki okuma, ikincisinde "dondurulabilir") → kullanıcı kararları (K-F4-1..4) → dondurma v1.0
   (commit + etiket `m9-prereg-v1`, kullanıcı onayıyla gönderildi). **Yapıldı, 2026-12-17.**
2. Eğitimden önceki denetimler (§7): eşlik koşusu ~6 dk GPU.
3. F5 eğitim: 24 koşu, ~45 dk GPU; yapı denetimi manifest'te.
4. Arşiv, topluluk yolu eşliği, okuma betiği, ikinci simülasyonun defteri (F6, D paketi); hepsi ilk yürütme gününden önce
   (§4). VDS dağıtımı kullanıcıda.
5. İleri pencere 2027-01-04'ten 252 seans; okuma bir kez, 126. seansta betimsel ara bakış.

## 12. Danışma

**İlk okuma (v0.1, 2026-12-17):** hakem-rl küçük revizyon (2 BÜYÜK, 6 KÜÇÜK), hakem-finans küçük revizyon (2 BÜYÜK,
5 KÜÇÜK ve 3 not). Hepsi kabul edildi.

| # | Hakem | İtiraz | Yapılan |
|---|---|---|---|
| R1 | hakem-rl BÜYÜK | Eşlik M9 yolunu sınamıyor; koşucuda M9 katı yok; tek tohum | Yeni koşucu `run_m9_train.py` (eşlik aynı koşucuyla, koşucu değişikliğinden sonra); eşlik 2 tohum; M9 yolu için yapı denetimi (ayarlar, görev, normalizasyon penceresi, kontrol noktaları), öz-test 6/6, v0.3'te 7/7 (§3, §7) |
| R2 | hakem-rl BÜYÜK | Tohumlama ve GPU belirlenimciliği tanımsız; tutmazsa kural yok | Tohumlamanın yeri, aygıt ve bayraklar, F3'teki GPU eşliği, tekrar üretimin kapsamı (yalnız bu makine) ve tutmama kuralı yazıldı (§3, §7) |
| R3 | hakem-rl | Yeniden başlatma ve "kaldığı yerden" belirsiz | Sıfırdan başlar, kontrol noktasından sürdürülmez; `restarted` kaydı ve koşullu SHA karşılaştırması (§3) |
| R4 | hakem-rl | Girdi kayması eşiği yok | Eşik tasarım pencerelerinden ölçüldü (0,0082 = 2020 düzeyi), aşılırsa UYARILI (§7; `input_support_design.json`) |
| R5 | hakem-rl | K1 ve K3'ün birlikte okuması önceden yazılmalı | İki K3 cümlesi önceden yazıldı (§5) |
| R6 | hakem-rl | §9 eksik; UYARILI sonrası belirsiz | Altı madde eklendi; UYARILI okuma da tek okumadır (§7, §9) |
| R7 | hakem-rl | İki M8 topluluğu karışabilir | "M8-son-nokta topluluğu" ile "M8 ileri defter politikaları" adları ayrıldı (§2) |
| R8 | hakem-rl | K2'de M9 daha çok veri gördü | K2 tanımına veri asimetrisi yazıldı (§1, beyan 2) |
| F1 | hakem-finans BÜYÜK | Güç aralığı iyimser; boş kol satırı ve seçilmiş-kazanan etkisi özette yok | Güç üç senaryoyla yeniden ölçüldü (yapay, gözlenen, yarı; commit 48429ba); özet, §6 ve K-F4-1 bu aralıkla; P(belirsiz) açıkça yazıldı. Öneri 252 seansa çevrildi |
| F2 | hakem-finans BÜYÜK | T'nin işareti üyelerin getirisinin işaretine bağlı (ortalama alma bileşeni) | T = T₀ + T_m ayrışımı ölçüldü; "rejim koşullu" notu ve önceden yazılan okuma cümleleri (§1, §5, §6). T_m birincil yapılmadı: yapay pencerelerin hepsinde pozitif, sınaması bilgi taşımaz |
| F3 | hakem-finans | Çelişir pratikte erişilemez | Olasılığı ölçüldü (en çok 0,021) ve yazıldı; "belirsiz (nokta tahmini negatif)" alt etiketi; p ile T birlikte (§5, §6) |
| F4 | hakem-finans | Maliyet birimi ve risksiz faiz yazılmamış; 10 bps'te güç | 20 bps gidiş-dönüş (tek yön 10 bps); risksiz faiz M8 eki §3; 10 ve 40 bps güç ölçüldü (§1, §6, beyan 7) |
| F5 | hakem-finans | "Destekler" piyasayı yendi gibi okunabilir | Etiket her yerde "üyelerine göre"; kural portföyleri aynı maliyet, panel ve pencereyle (§1, §2, §5) |
| F6 | hakem-finans | Yama farkının etkisi ölçülmedi | "Ölçülmedi, K1'e etkisi bilinmiyor" yazıldı; 2026-11-10..başlangıç satırlarının rolü (§4) |
| F7 | hakem-finans | Başlangıç ertelenebilir; M8 ile ortak piyasa yolu | Mekanik başlangıç takvimi; ortak yol ve DSR'de bağımsız olmama beyanı (§4, §5, beyan 8) |
| F-not | hakem-finans | "tek yönlü bootstrap p"; normal yaklaşımın çarpıklığı; K2 asimetrisi | Üçü de yazıldı (§5, §6, §1) |

**İkinci okuma (v0.2, 2026-12-17; aynı hakemler SendMessage ile):** ikisi de **Kabul**. Bütün ilk okuma maddeleri kapandı,
yalnız R3 kısmen açıktı; aşağıdaki küçük notlarla kapandı. Notlar dondurmadan önce v0.3'te işlendi.

| # | Hakem | Not | Yapılan |
|---|---|---|---|
| N1 | hakem-rl | Yarım dizin temizlenmiyor; eski dosyalar karışabilir | Yarım dizin silinmeden `s<tohum>.yarim<k>` olarak taşınır, koşu boş dizinde başlar; öz-test 7/7 (§3) |
| N2 | hakem-rl | "Ayrı dizinde tekrar koş" adımının kodu yok | `run_m9_train.py --repro` ve manifest `repro` bölümü; aynı komut ve bekçi (§3) |
| N3 | hakem-rl | Girdi kayması eşiği tam eşdeğer karşılaştırma değil | "Yaklaşık sınır" beyanı (§7) |
| Y1 | hakem-finans | Rejim aralığı yalnız 2019/2020 havuzundan | Derin negatif rejim ölçülmedi beyanı (§5) |
| Y2 | hakem-finans | "Rağmen" ifadesi tek yönlü | T₀'ın iki yönlü etkisi yazıldı (§5) |
| Y3 | hakem-finans | Çelişir için okuma cümlesi yok | İki durumlu çelişir cümlesi önceden yazıldı (§5) |
| Y4 | hakem-finans | Ara bakışın %90 aralığı nihai %95 sınırıyla karışmasın | Ara bakış sonuç tablosunda ayrı satır (§4); v0.4'te aralık tümden kaldırıldı (Fable G-F K1) |

Her iki hakem de K-F4-1 önerisini (252 seans ve 126'da etiketsiz, durdurmasız ara bakış) savunulabilir buldu. §9 pencere
uzunluğunu ve ürün portföyünün grubunu sonradan değiştirmeyi yasakladığı için sıralı test sorunu doğmuyor.

**Fable G-F ilk okuma (v0.3, 2026-12-17):** "şu değişikliklerle dondurulabilir" (3 BÜYÜK, 6 KÜÇÜK). Hepsi v0.4'te
işlendi.

| # | Fable | İtiraz | Yapılan |
|---|---|---|---|
| B1 | BÜYÜK | Güç tablosu ön kayıtlı testin gücü değil; 0,05'te boyut ölçülmemiş, 2020'de nominali aşıyor | Boyut ve güç gerçek testle, üç yöntemle, iç içe benzetimle ölçüldü (`f4_size.py`, `size_m9.json`). Seçim kuralı tam koşudan önce yazıldı; yüzdelik yöntem kalibre eşikle (p ≤ 0,001) seçildi. §0, §5, §6, beyan 7 ve 11, K-F4-1 yenilendi |
| B2 | BÜYÜK | Üç ayrı başlangıç tanımı; topluluk defteri ve okuma kodu yok | Tek tanım: etiketten önce yazılan ilk yürütme günü (öneri 2027-01-04) ve dört koşul; gecikmede mekanik kayma; geriye doldurma kuralı (§4). Okuma kodu bölümü M8 eki §8'in karşılığı (§7). Plan F4 ve F6 satırları tarihli notla hizalandı |
| B3 | BÜYÜK | K1'in iki bileşeni de mekanik; "destekler" strateji kanıtı gibi okunabilir | Eğitimsiz topluluk T'si ölçüldü (`f4_untrained_ad4.py`, `untrained_ad4.json`: 2019 +0,168, 2020 +0,117). Cümleler §0, §1, §5'te; K4 karşıtlığı; beyan 10 |
| K1 | KÜÇÜK | Ara bakıştaki %90 aralık etiket gibi okunabilir | Kaldırıldı; ara bakışta belirsizlik ölçüsü yok (§4) |
| K2 | KÜÇÜK | Pano ara görünümü beyanı yok | §9'a eklendi |
| K3 | KÜÇÜK | M8 okumasıyla sıra | M9 tabloları M8 okumasından önce üretilmez; M8 kararı M9'a göre değişmez (§4) |
| K4 | KÜÇÜK | DSR sayısı sayı olarak yok | N ≥ 180 ve sayılan yapılandırmalar (§5) |
| K5 | KÜÇÜK | Tanımsız Sharpe; ürün grubunda eksik üye | SR 0 ve uyarı (§5); sıradaki tam gruba mekanik geçiş (§2) |
| K6 | KÜÇÜK | Plan F4 satırındaki "~0,25" | Plan satırına tarihli not |

**Fable G-F ikinci okuma (v0.4, 2026-12-17; SendMessage):** "dondurulabilir". İlk okumanın 9 maddesi kapandı; §0, §5, §6
ve K-F4-1 sayıları ölçüm dosyalarıyla karşılaştırıldı. 5 KÜÇÜK not, hepsi v0.5'te:

| # | Fable | Not | Yapılan |
|---|---|---|---|
| A1 | KÜÇÜK | Boyut eşiğin seçildiği çekilişlerde ve B = 1.000 ile ölçüldü; gerçek test B = 10.000 | Doğrulama koşusu, kuralı koşudan önce yazılarak (yöntem ve eşik sabit, yeni tohum, B = 10.000; boyut > 0,064 ise G-F'e geri): geçti, en büyük boyut 0,036. Sayılar bu koşudan (§0, §5, §6, K-F4-1) |
| A2 | KÜÇÜK | K1'in adı eğitilmiş modelin sınandığı izlenimi veriyor | K1 "yürütme katmanı testi (topluluk, üyelerine göre)"; §0'a "eğitime ya da günlük kararlara dair doğrulayıcı hipotez yok" cümlesi |
| A3 | KÜÇÜK | "Eğitimsiz T > M9 T'nin yarısı" M9 T ≤ 0 iken anlamsız | Kural yalnız M9 T > 0 iken uygulanır (§5) |
| A4 | KÜÇÜK | Takvim sorusu kullanıcıya açıkça sorulmalı | K-F4-1'e not (§10); soru kullanıcıya soruldu |
| A5 | KÜÇÜK | Kayma kuralında takdir payı | Kayma 20 seansı aşarsa yeni sürüm (§4) |

Fable'ın iki sorumuza yanıtı: kalibrasyon ve kuralın iki kez değişmesi kabul edilebilir (ikisi de tam koşudan önce, yalnız
boş senaryoya bakılarak; yeni kural mevcut yöntemi yalnız eşitlikte kayırıyor); K1 birincil kalsın, çünkü gücü olan tek
soru bu; ama yeniden adlandırılsın (A2).

Fable'ın K-F4 görüşleri: K-F4-1 B1'den sonra karara bağlanmalı (yön: 252, etiketsiz ve aralıksız ara bakış); K-F4-2 1. grup;
K-F4-3 2026-11-09; K-F4-4 bir başlangıç tarihi olmalı. Sıralı (O'Brien-Fleming) tasarım önerilmedi.

**Kullanıcı kararlarına notlar:** iki hakem de K-F4-2 (1. grup) ve K-F4-3 (2026-11-09) önerisine katıldı. hakem-rl R1 ve
R2 kapanmadan F5'in başlamamasını istedi; ikisi metinde ve koşucuda kapandı, eşlik koşusu F5'ten önce koşulur.

## Versiyon geçmişi

- v0.1 (2026-12-17): ilk taslak; F3 sonucu, K-F12-9 ve güç ölçümüyle.
- v0.2 (2026-12-17): hakem-rl ve hakem-finans ilk okuması işlendi (§12). Güç üç senaryo, ayrışım ve maliyet duyarlılığıyla
  yeniden ölçüldü. Girdi kayması eşiği ölçüldü. M9 eğitim koşucusu yazıldı. K-F4-1 önerisi 252 seans ve 126'da betimsel ara
  bakış oldu.
- v0.3 (2026-12-17): ikinci okuma (iki hakem Kabul) notları işlendi: yarım dizin taşıma, `--repro`, eşik beyanı, rejim
  aralığının sınırı, çelişir cümlesi, ara bakış satırı (§12).
- v0.4 (2026-12-17): Fable G-F ilk okuması işlendi (§12). Testin boyutu ve gücü gerçek testle ölçüldü; eşik p ≤ 0,001'e
  kalibre edildi. Eğitimsiz topluluk ölçüldü; K1'in mekanik niteliği ve K4 karşıtlığı yazıldı. Tek başlangıç tanımı
  (öneri 2027-01-04), geriye doldurma kuralı ve okuma kodu bölümü eklendi.
- v0.5 (2026-12-17): Fable G-F ikinci okuması ("dondurulabilir") notları işlendi: bağımsız doğrulama koşusu (B = 10.000,
  yeni tohum; geçti, en büyük boyut 0,036) ve sayılar ondan; K1 "yürütme katmanı testi" adını aldı; eğitimsiz-T kuralı
  yalnız M9 T > 0 iken; kayma sınırı 20 seans; K-F4-1'e takvim notu.
- **v1.0 (2026-12-17): DONDURULDU.** Kullanıcı kararları K-F4-1..4 (252 seans, 1. grup, eğitim sonu 2026-11-09, ilk yürütme
  günü 2027-01-04) yazıldı (§10); etiket `m9-prereg-v1`. İçerik v0.5 ile aynı, yalnız karar metni. Bundan sonraki her
  değişiklik yeni sürümdür (v1.x) ve gerekçesiyle yazılır.
