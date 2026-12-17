# Faz 12 F4 — M9 ön kaydı

**Durum:** v0.3 TASLAK (2026-12-17) · dondurulmadı · girdi: F3 sonucu ([F2 belgesi](phase-12-f2-candidates.md) §6: okuma
O3, M9 önerisi AD4) ve plan kararları K-F12-1, K-F12-8, K-F12-9 · danışma: hakem-rl + hakem-finans iki okuma yaptı (ilk
okumada ikisi de küçük revizyon, ikinci okumada ikisi de Kabul; §12), son kapı Fable **G-F** (plan §4 F4) · dondurma: kullanıcı onayıyla commit ve gönderilmiş
etiket `m9-prereg-v1` · üst belge [phase-12-plan.md](phase-12-plan.md) §4 F4–F6.

## 0. Özet

- **M9 nedir:** M8'in ana kolu (M-none) M8 yapılandırmasıyla, 2026-11-09'a kadarki veriyle yeniden eğitilir. Dörder
  tohumluk üç topluluk kurulur. Topluluğun günlük kararı, dört politikanın hedef ağırlıklarının ortalamasıdır.
- **Eğitim süreci M8 ile aynıdır.** K-F12-1'in "daha iyi bir eğitim süreci" hedefi F3'te karşılanmadı (K-F12-9). M9'un
  M8'den farkı yürütme katmanı (topluluk, K-F12-8) ve güncel eğitim verisidir.
- **Birincil soru (K1):** topluluk, kendi üyelerinin ortalamasından yüksek maliyet sonrası Sharpe verir mi? F3'te bu fark
  2019'da +0,143, 2020'de +0,108 idi. Farkın çoğu devir düşüşünden (maliyet bileşeni) geliyordu.
- **Doğrulayıcı tek kanıt:** dondurmadan sonraki ilk L seans (§4; L kullanıcı kararı K-F4-1, öneri 252). Okuma bir kez
  yapılır.
- **Ölçülen güç** (§6): K1'in tek yönlü %5 düzeyinde gücü etki büyüklüğüne çok bağlı. Etki ölçülen kadar sürerse 126
  seansta 0,43–0,59, 252 seansta 0,68–0,88; yarısı kadarsa 0,18–0,24 ve 0,28–0,41. Boş kol gruplarında daha düşük. Etki
  altı aday arasından seçilmiş iki görülmüş yıldan alındı; gerçek etki daha küçük olabilir. 126 seansta "belirsiz" sonuç
  olasılığı etki sürse bile yarı yarıya.

## 1. Soru ve hipotez

**K1 (birincil, tek hipotez; F2 §6.5 beyan 2):** M9'un dörder tohumluk toplulukları, ileri pencerenin ilk L seansında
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
  yazılı.
- **K1-R replikasyon:** K1'in aynısı M9'un boş kol tohumlarıyla (§2).
- **K1-M8 katmanın eski politikalarda etkisi:** K1'in aynısı M8-son-nokta topluluğu ile M8 üyeleri arasında (K-F12-8: M8
  politikaları aynı katmanla da raporlanır). K1, K1-M8 ve K2 birlikte, kazancın katmandan mı yeniden eğitimden mi
  geldiğini ayırır.
- **Eğitimsiz referans, AD5 sarmalayıcısı, kural portföyleri** (§2).

## 2. Kollar

| Kol | Tanım | Tohumlar | Rol |
|---|---|---|---|
| **M9-üye** | M-none, M8 yapılandırması, son kontrol noktası | 201–212 | K1 tabanı |
| **M9-topluluk** | M9-üyelerinden dörder tohumluk topluluk: hedef ağırlıkların günlük ortalaması, tek `weights.project` | {201–204}, {205–208}, {209–212} | K1 adayı |
| **M9-boş** | M9-üye ile aynı, yalnız tohum farklı; toplulukları da kurulur | 213–224; {213–216}, {217–220}, {221–224} | K1-R, K2 gürültü tabanı |
| **M8-son-nokta topluluğu** | M8 2026 katının M-none politikaları, son kontrol noktası (`ckpt_0100`), aynı gruplar | 201–212 | K2, K1-M8 (betimsel) |
| **Sabit portföy** | M9-topluluğun eğitim penceresindeki ortalama hedefi, sabit ağırlıkla tutulur (F3 kurulumu) | grup başına | K3 (betimsel) |
| **Eğitimsiz** | M9 yapılandırmasıyla kurulan eğitimsiz politikalar (F0 kurulumu), üye ve topluluk | 201–212 | betimsel (plan F4) |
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
  Lot yuvarlaması devri biraz artırabilir; ürün tablosu "araştırma defterinden farklıdır" notunu taşır. Hangi grup olacağı
  karar bekliyor (§10, K-F4-2).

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

- **Başlangıç takvimi mekaniktir, piyasaya bakılarak ertelenmez:**
  1. `m9-prereg-v1` etiketi gönderilir.
  2. F5 eğitimi ilk uygun günde başlar.
  3. Arşiv (S0 karşılığı) ve SHA commit'i eğitim bittikten sonraki ilk iş gününde yapılır.
  4. İleri pencere bu commit'ten sonraki ilk seansta başlar.
  - Takvimden sapma olursa nedeniyle olay tarihli `log.jsonl`'a yazılır.
- **Uzunluk:** tam olarak ilk L yürütme seansı (K-F4-1; M8 ileri okuma eki §2 ile aynı sayım kuralı). Sonraki seanslar bu
  okumaya girmez.
- **Ara bakış** (yalnız L = 252 seçilirse): 126. seansta betimsel ara bakış yapılır.
  - Verilenler: T, T₀, T_m, üyelerin ortalama Sharpe'ı ve gün bloklu %90 güven aralığı.
  - Etiket yok, durdurma yok. Ara bakıştan sonra hiçbir şey değişmez (§9).
  - Sonuç tablosunda ara bakış ayrı bir satırdır. Ara bakışın %90 aralığı, nihai okumanın tek yönlü %95 sınırıyla
    karıştırılmaz.
  - Böylece M9'un ilk betimsel sonucu M8'in ileri okumasıyla aynı dönemde görülür.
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

## 5. İstatistik ve karar kuralı

**K1 (birincil).**
- **Birim:** üç sabit grup.
- **Belirsizlik:** gün bloklu dairesel bootstrap (blok 10, B = 10.000, tohum 0). Gruplar sabit kalır; F3'teki AD4
  yöntemidir.
- **Tek yönlü bootstrap p:** bootstrap T'lerinin ≤ 0 payı.
- **Etiket (önceden; her yerde "üyelerine göre" diye yazılır):**
  - **üyelerine göre destekler:** p ≤ 0,05;
  - **üyelerine göre çelişir:** T < 0 ve bootstrap'ın tek yönlü %95 üst sınırı < 0;
  - aksi hâlde **belirsiz**. T < 0 ise "belirsiz (nokta tahmini negatif)" yazılır.
  - Çelişir etiketine bu pencere uzunluklarında pratikte ulaşılmaz: etki sürerse olasılığı en çok ~0,02 (§6). Okuma
    fiilen "destekler" ile "belirsiz" arasındadır.
  - Sonuç tablosunda p ile T hep birlikte verilir.
- **Koşullu boş durum beyanı** (F2 §3.1):
  - p yalnız "bu üç grupta etki sıfır" koşullu boş durumunda nominaldir.
  - K1'in sorusu dağıtılan, sabitlenmiş bu üç topluluk hakkındadır. Bu soru için koşullu boş durum doğru boş durumdur.
  - Başka tohumlarla kurulacak topluluklara genelleme iddiası kurulmaz. O soruda yöntem nominali aşabilir: F3
    benzetiminde yalnız gün yöntemi tohum etkisi varken (S2–S3) 0,10 eşiğinde 0,137–0,273, 0,0167 eşiğinde 0,043–0,170
    oranında reddetti. 0,05 eşiği ölçülmedi.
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
- **K1'in yanında verilenler** (etiketi değiştirmez):
  - grup başına T_g ve işaret sayısı;
  - grup t-testi (serbestlik 2; F3'te sonradan yapılan denetim, burada önceden yazıldı);
  - blok 5 ve 20 ile p;
  - devir;
  - K1-R (boş kol grupları) ve K1-M8 (M8-son-nokta topluluğu), aynı ayrışımla.

**Betimsel** (K2, K3, eğitimsiz, AD5, kurallar):
- Δ ve gün bloklu %95 güven aralığı;
- devir, nakit, etkin hisse, satış engeli;
- 0 / 10 / 25 / 50 bps ex post;
- kural portföyleri (ew, bh, minvar, hrp) maliyet sonrası, aynı panelde ve aynı L seansta;
- M8 ileri okuma eki §6.4'teki girdi desteği oranları (eşik §7'de).

Betimsel karşıtlıklarda "üstün" ya da "daha iyi" denmez.

**DSR** (şişirilmiş Sharpe düzeltmesi): N ≥ 169 + M9 (alt sınır; F2 §6.5 beyan 8). Hesap
`evaluation/sharpe.py::deflated_sharpe_ratio` ile yapılır ve betimseldir. M8 ileri okuması ile M9 ayrı denemedir, ama aynı
piyasa yolunu paylaştıkları için bağımsız değildir (beyan).

## 6. Güç (ölçüm)

`scripts/marl/f4_power.py` → `measurements/phase12-f4/power_m9.json`. Commit 48429ba, temiz ağaç. Yalnız F3'ün 2019 ve
2020 doğrulama serilerini okur.

**Yöntem:**
- L seanslık yapay pencereler, F3'teki 2019 ve 2020 günlerinden dairesel bloklarla kurulur (blok 10, 4.000 pencere).
- Her yapay pencerede T (üç grubun ortalaması) hesaplanır; T'nin standart sapması (sd) bu pencereler üzerindendir.
- Güç normal yaklaşımla hesaplanır: Φ(etki/sd − z_α). T'nin yapay dağılımı sağa çarpık olabilir (pozitif pay 0,91–1,0);
  normal yaklaşım kaba güçtür.
- **Üç etki senaryosu:**
  - "yapay": yapay pencerelerdeki T ortalaması. Tam pencerede gözlenenden yüksek çıktı: 126 seansta ana gruplarda
    %10–20, boş kol gruplarında %45.
  - "gözlenen": tam pencerede gözlenen T.
  - "yarı": gözlenenin yarısı. Seçilmiş-kazanan payı için: AD4 altı aday arasından seçildi (F2 §6.2).

**K1 gücü, tek yönlü α 0,05 (yapay / gözlenen / yarı):**

| Gün havuzu | Gözlenen T (T₀ + T_m) | L = 126 | L = 252 |
|---|---|---|---|
| 2019 | +0,143 (+0,041 + 0,103) | 0,66 / 0,59 / 0,24 | 0,91 / 0,88 / 0,41 |
| 2020 | +0,108 (+0,030 + 0,079) | 0,54 / 0,43 / 0,18 | 0,76 / 0,68 / 0,28 |
| 2020, boş kol grupları | +0,100 (+0,042 + 0,058) | 0,31 / 0,20 / 0,11 | 0,41 / 0,31 / 0,14 |

- **α 0,10'da** ana gruplar 126 seansta 0,29–0,78, 252 seansta 0,41–0,95 (aynı dosya, `power_scenarios_10`).
- **"Belirsiz" olasılığı:** çelişir olasılığı ana gruplarda ≤ 0,009, boş kol gruplarında ≤ 0,021 (`p_contradict_05`). Bu
  yüzden P(belirsiz) ≈ 1 − güç.
  Etki gözlenen kadar sürerse 126 seansta 0,41–0,57, 252 seansta 0,12–0,32.
- **En küçük saptanabilir etki** (MDE80, tek yönlü 0,05): 126 seansta 0,19, 252 seansta 0,13 Sharpe (2019 ve 2020). Boş
  kol gruplarında 0,32 ve 0,22: o gruplarda üyelerin yayılımı daha büyük.
- **Ayrışım:**
  - T_m yapay pencerelerin hepsinde pozitif (`share_cost_component_positive` 1,0).
  - T₀ 126 seanslık pencerelerin %22–27'sinde negatif.
  - Üyelerin ortalama Sharpe'ı 126 seanslık pencerelerin %27–40'ında ≤ 0. O pencerelerde T'nin ortalaması 2019'da 0,095,
    2020'de 0,054, boş kol gruplarında 0,014.
- **Maliyet duyarlılığı** (ana gruplar, `k1_cost_sensitivity`):
  - 10 bps gidiş-dönüşte gözlenen T +0,092 (2019) ve +0,069 (2020). 126 seansta güç 0,26–0,41, 252 seansta 0,43–0,63
    (gözlenen ve yapay senaryolar).
  - 40 bps'te gözlenen T +0,246 ve +0,187. Güç 126 seansta 0,69–0,95.
  - Maliyet varsayımı hem etkinin büyüklüğünü hem gücü taşır (§8 beyan 7).
- **K2 gürültü tabanı:** aynı yapılandırmanın iki farklı tohum grubunun toplulukları arasındaki fark, iki düzeyli.
  - En küçük saptanabilir fark (MDE80, iki yönlü 0,05): 126 seansta 0,51, 252 seansta 0,36 Sharpe.
  - Yalnız gün belirsizliğiyle 0,30 ve 0,20.
  - K2 bu yüzden betimseldir.
- **Sınır:** yapay pencereler iki tek yılın günlerinden kurulur. İleri dönemin rejimi farklıysa güç farklıdır. Bu güç
  "etki sürerse" gücüdür; etkinin süreceğine dair kanıt değildir.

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
- Topluluk yolu: `sim_ledger` + `FrozenPolicy` toplulukları, F3 değerlendiricisinin 2020 AD4 serisini bit-eş üretir.

**Okumadan önce:**
- defter satırları ile `log.jsonl` seans sayacı eşit;
- pencere tam ilk L seans;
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
7. Kazanç maliyet varsayımına bağlıdır: 20 bps gidiş-dönüşte saptandı, maliyetsiz saptanmadı. 10 bps'te 126 seanslık güç
   0,26–0,41'e iner, 40 bps'te 0,69–0,95'e çıkar (§6).
8. N ≥ 169 alt sınırdır, DSR iyimser yöndedir. M8 ileri okuması ve M9 ayrı denemedir, bağımsız değildir (§5).
9. 2019 ve 2020 görülmüş pencerelerdir; güçteki etki altı aday arasından seçilmiş adaydandır (§6). `m8-v1` yaması notu ve
   AD7'nin sınanamadığı taşınır.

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

Gerekirse yeni bir ön kayıt yazılır ve deneme sayısına eklenir.

## 10. Karar bekleyen maddeler (kullanıcı)

- **K-F4-1 ileri pencere uzunluğu L.**
  - **Öneri 252 seans** (~2027 sonu/2028 Ocak), 126. seansta betimsel ara bakışla (§4).
    - Etki gözlenen kadar sürerse güç 0,68–0,88; yarısı kadarsa 0,28–0,41.
    - Ara bakış, M8'in ileri okumasıyla aynı dönemde (~2027 yaz) betimsel bir sonuç verir.
  - Seçenek 126 seans (~2027 Haziran sonu/Temmuz): M8 ile aynı takvimde etiketli sonuç.
    - Güç 0,43–0,59 (gözlenen) ve 0,18–0,24 (yarı).
    - "Belirsiz" sonuç olasılığı etki sürse bile 0,41–0,57.
    - Bu seçilirse ara bakış kalkar, metindeki L 126 olur.
- **K-F4-2 ürün portföyü.** Standart kullanıcının ikinci simülasyonda göreceği tek lot portföyü.
  - **Öneri 1. grup** {201–204}: sınanan nesnenin kendisi.
  - Seçenek 12 tohumlu topluluk: F3'te sınanmadı; devri daha da düşük olabilir.
- **K-F4-3 eğitim penceresinin sonu.**
  - **Öneri 2026-11-09:** `panel_m8`'in sonu; VDS'ye bağımlılık yok; M8'in ileri penceresi M9'un eğitimine girmez.
  - Seçenek dondurma tarihi: ileri panelin VDS'deki satırları gerekir; ~6 hafta daha veri. Bu satırlar nedensel yama
    kuralıyla kurulduğu için yama farkını eğitim girdisine de taşır.
- **K-F4-4 F5 zamanlaması.** Ön kayıt dondurulunca önce eşlik (2 koşu, ~6 dk), sonra 24 koşu (~45 dk GPU). İlk talimat "bu
  hafta sonu nihai uzun eğitim yok" diyordu; bu koşu uzun değil, ama nihai eğitimdir.

## 11. Sıra ve bütçe

1. Bu taslak (v0.3; hakemlerin ikinci okuması Kabul) → Fable G-F → kullanıcı kararları (K-F4-1..4) → dondurma (commit + etiket
   `m9-prereg-v1`; etiket gönderimi kullanıcı onayıyla).
2. Eğitimden önceki denetimler (§7): eşlik koşusu ~6 dk GPU.
3. F5 eğitim: 24 koşu, ~45 dk GPU; yapı denetimi manifest'te.
4. Arşiv, topluluk yolu eşliği, ikinci simülasyonun defteri (F6, D paketi); VDS dağıtımı kullanıcıda.
5. İleri pencere L seans; okuma bir kez (L = 252 ise 126'da betimsel ara bakış).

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
| Y4 | hakem-finans | Ara bakışın %90 aralığı nihai %95 sınırıyla karışmasın | Ara bakış sonuç tablosunda ayrı satır (§4) |

Her iki hakem de K-F4-1 önerisini (252 seans ve 126'da etiketsiz, durdurmasız ara bakış) savunulabilir buldu. §9 pencere
uzunluğunu ve ürün portföyünün grubunu sonradan değiştirmeyi yasakladığı için sıralı test sorunu doğmuyor.

**Kullanıcı kararlarına notlar:** iki hakem de K-F4-2 (1. grup) ve K-F4-3 (2026-11-09) önerisine katıldı. hakem-rl R1 ve
R2 kapanmadan F5'in başlamamasını istedi; ikisi metinde ve koşucuda kapandı, eşlik koşusu F5'ten önce koşulur.

## Versiyon geçmişi

- v0.1 (2026-12-17): ilk taslak; F3 sonucu, K-F12-9 ve güç ölçümüyle.
- v0.3 (2026-12-17): ikinci okuma (iki hakem Kabul) notları işlendi: yarım dizin taşıma, `--repro`, eşik beyanı, rejim
  aralığının sınırı, çelişir cümlesi, ara bakış satırı (§12).
- v0.2 (2026-12-17): hakem-rl ve hakem-finans ilk okuması işlendi (§12). Güç üç senaryo, ayrışım ve maliyet duyarlılığıyla
  yeniden ölçüldü. Girdi kayması eşiği ölçüldü. M9 eğitim koşucusu yazıldı. K-F4-1 önerisi 252 seans ve 126'da betimsel ara
  bakış oldu.
