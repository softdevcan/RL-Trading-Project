# Faz 12 F4 — M9 ön kaydı

**Durum:** v0.1 TASLAK (2026-12-17) · dondurulmadı · girdi: F3 sonucu ([F2 belgesi](phase-12-f2-candidates.md) §6: okuma
O3, M9 önerisi AD4) ve plan kararları K-F12-1, K-F12-8, K-F12-9 · danışma: hakem-rl + hakem-finans, son kapı Fable **G-F**
(plan §4 F4) · dondurma: kullanıcı onayıyla commit ve gönderilmiş etiket `m9-prereg-v1` · üst belge
[phase-12-plan.md](phase-12-plan.md) §4 F4–F6.

## 0. Özet

- **M9 nedir:** M8'in ana kolu (M-none) M8 yapılandırmasıyla, 2026-11-09'a kadarki veriyle yeniden eğitilir. Dörder
  tohumluk üç topluluk kurulur. Topluluğun günlük kararı, dört politikanın hedef ağırlıklarının ortalamasıdır.
- **Eğitim süreci M8 ile aynıdır.** K-F12-1'in "daha iyi bir eğitim süreci" hedefi F3'te karşılanmadı (K-F12-9). M9'un
  M8'den farkı yürütme katmanı (topluluk, K-F12-8) ve güncel eğitim verisidir.
- **Birincil soru (K1):** topluluk, kendi üyelerinin ortalamasından yüksek maliyet sonrası Sharpe verir mi? F3'te bu fark
  2019'da +0,143, 2020'de +0,108 idi. Kaynağı devir düşüşüydü (maliyet/yürütme bileşeni).
- **Doğrulayıcı tek kanıt:** dondurmadan sonraki ilk 126 seans (§4). Okuma bir kez yapılır.
- **Ölçülen güç** (§6): etki 2019/2020'deki gibi sürerse K1'in 126 seansta tek yönlü %5 düzeyinde gücü 0,54–0,66.

## 1. Soru ve hipotez

**K1 (birincil, tek hipotez; F2 §6.5 beyan 2):** M9'un dörder tohumluk toplulukları, ileri pencerenin ilk 126 seansında
kendi üyelerinin ortalamasından daha yüksek maliyet sonrası fazla getiri Sharpe'ı üretir mi? Tek yönlü; yön F3'te koşudan
önce yazılan protokolle seçildi.

- **Ölçü** F3'teki AD4 ölçüsüdür: T = (1/3) Σ_g [SR(topluluk_g) − (1/4) Σ_{s∈g} SR(üye_s)], 20 bps.
- **Kapsam:** çıkarım bu üç gruba ve bu piyasa yoluna koşulludur (§5, beyan). Kazancın kaynağı maliyettir; maliyetsiz
  fark F3'te saptanmadı. K1 bu yüzden "topluluk daha iyi öğreniyor" diye değil, "topluluğun devir avantajı yeni veride
  sürüyor" diye okunur.

**Betimsel karşıtlıklar (karar kuralı yok):**
- **K2 yeniden eğitim:** M9 topluluğu ↔ M8'in aynı tohum gruplarından kurulmuş topluluğu (§2). Yalnız yeniden eğitimi
  ölçer, AD4'ü sınamaz (F2 §6.5 beyan 2). Güç yok (§6): 126 seansta en küçük saptanabilir fark ~0,51 Sharpe.
- **K3 sabit portföy:** M9 topluluğu ↔ kendi sabit portföyü (O3 referans kolu; F2 §2.4, §6.5).
- **K1-R replikasyon:** K1'in aynısı M9'un boş kol tohumlarıyla (§2).
- **K1-M8 katmanın eski politikalarda etkisi:** K1'in aynısı M8-topluluk ile M8 üyeleri arasında (K-F12-8: M8 politikaları
  aynı katmanla da raporlanır). K1, K1-M8 ve K2 birlikte, kazancın katmandan mı yeniden eğitimden mi geldiğini ayırır.
- **Eğitimsiz referans, AD5 sarmalayıcısı, kural portföyleri** (§2).

## 2. Kollar

| Kol | Tanım | Tohumlar | Rol |
|---|---|---|---|
| **M9-üye** | M-none, M8 yapılandırması, son kontrol noktası | 201–212 | K1 tabanı |
| **M9-topluluk** | M9-üyelerinden dörder tohumluk topluluk: hedef ağırlıkların günlük ortalaması, tek `weights.project` | {201–204}, {205–208}, {209–212} | K1 adayı |
| **M9-boş** | M9-üye ile aynı, yalnız tohum farklı; toplulukları da kurulur | 213–224; {213–216}, {217–220}, {221–224} | K1-R, K2 gürültü tabanı |
| **M8-topluluk** | M8 2026 katının M-none politikaları, son kontrol noktası (`ckpt_0100`), aynı gruplar | 201–212 | K2 (betimsel) |
| **Sabit portföy** | M9-topluluğun eğitim penceresindeki ortalama hedefi, sabit ağırlıkla tutulur (F3 kurulumu) | grup başına | K3 (betimsel) |
| **Eğitimsiz** | M9 yapılandırmasıyla kurulan eğitimsiz politikalar (F0 kurulumu), üye ve topluluk | 201–212 | betimsel (plan F4) |
| **AD5** | η = 0,25 kısmi uyarlama; M9-üyelerine ve M8 2026 M-none politikalarına (son nokta, K2 ile aynı politikalar) | 201–212 | betimsel (F2 §7 #54) |
| **Kural portföyleri** | ew, bh, minvar, hrp (M8 ile aynı defter) | — | betimsel |

- **Grup bileşimi** koşudan önce sabittir (F2 §6.5 beyan 3). F3'teki gruplarla aynıdır.
- **M8'in yapılandırmasının yeniden koşusu** (plan F4 satırı) ayrı bir kol değildir: M9-üye zaten odur.
- **M8-topluluk neden son nokta?** M8'in ileri defteri doğrulamada seçilmiş noktaları kullanır. Seçimi karıştırmamak için
  K2'de son nokta alınır; F3'te seçim yararsız ya da belirsiz çıktı. Bu politikalar ayrı bir arşive (`m8-2026-final`)
  SHA'larıyla kopyalanır. M8'in kendi arşivi, ileri defteri ve ön kaydı değişmez.
- **Ürün portföyü** (standart kullanıcının ikinci simülasyonda gördüğü) ayrı bir tam sayılı lot defteridir; okumaya girmez.
  Hangisi olacağı karar bekliyor (§10, K-F4-2).

## 3. Eğitim

- **Yapılandırma** M8 §6.2–§6.3 ile birebir:
  - MAPPO; lr 5e-4; 10 epoch; `frames_per_batch` 6000; F = 600.000 kare;
  - başlangıç std 0,12; α = 0,25; ödül `'excess'`; 20 bps;
  - `n_envs` 10; 10 eşit aralıklı kontrol noktası.
  - HPO yok.
- **Eğitim penceresi:** 2013-06-03..2026-11-09; panel `panel_m8` (`m8-v1`, SHA `2b7ea84c…`). Panelin son satırı
  2026-11-09'dur.
  - Normalizasyon istatistikleri bu pencereden kurulur.
  - **Doğrulama yılı yoktur.** Seçim yapılmaz, son nokta kullanılır (F3: seçim yararsız/belirsiz). Böylece bütün pencere
    eğitime gider.
- **Kare bütçesi** M8 ile aynı (600.000). Eğitim günü başına düşen kare M8'in geç katlarından da azdır (beyan; M8 §6.3).
- **Koşu sayısı:** 24 (M9-üye 12, M9-boş 12). F3 hızıyla ~45 dk GPU (3 eş zamanlı koşu).
- **Koşucu:** F3 eğitim düzenleyicisi (`run_f3_train.py`) M9 penceresiyle; kaldığı yerden sürer, tek commit ve temiz
  ağaç kaydeder.
- **Hata kuralı:** çöken koşu aynı tohumla bir kez yeniden başlatılır. İkinci çöküşte hücre eksiktir. Eksik üyesi olan
  grup K1'e girmez; sayısı raporlanır.

## 4. İleri pencere ve defter

- **Başlangıç:** iki olaydan geç olanından sonraki ilk seans:
  1. `m9-prereg-v1` etiketinin gönderildiği commit;
  2. M9 politika arşivinin (S0 karşılığı) SHA'larının commit'i.
- **Uzunluk:** tam olarak ilk 126 yürütme seansı (K-F4-1; M8 ileri okuma eki §2 ile aynı sayım kuralı). Sonraki seanslar
  bu okumaya girmez.
- **2026-11-10..başlangıç arası** veri eğitimde de, okumada da kullanılmaz; yalnız gözlem ısınması için okunur (beyan).
- **Panel:** M8 ileri paneli (`marl/forward_panel.py`; aynı veri kapısı, aynı nedensel yama kuralı; M8 ileri okuma eki §3).
  Ortak piyasa verisidir. M8 deposu ve tek yazar bekçisi değişmez; M9 defteri paneli salt okur.
- **Defter:** `marl/sim_ledger.py`, kesirli mod, tam nakitle başlar, t kapanışında karar, t+1 açılışında yürütme.
  - Topluluk için yeni bir strateji sınıfı yazılır.
  - M8 yolu bit-eş kalır.
  - Topluluk yolu F3 değerlendiricisinin AD4 serisini 2020 penceresinde bit-eş üretmelidir (§7).
- **Veri olayları:** M8 ileri okuma eki §5'in kuralları aynen (evren sabit, eksik hücre, uzun işlem dışı kalma, gün
  kapısı, kaynak bozulması).

## 5. İstatistik ve karar kuralı

**K1 (birincil).**
- **Birim:** üç sabit grup.
- **Belirsizlik:** gün bloklu dairesel bootstrap (blok 10, B = 10.000, tohum 0). Gruplar sabit kalır; F3'teki AD4
  yöntemidir.
- **p:** tek yönlü, bootstrap T'lerinin ≤ 0 payı.
- **Etiket (önceden):**
  - **destekler:** p ≤ 0,05;
  - **çelişir:** T < 0 ve bootstrap'ın tek yönlü üst sınırı (%95) < 0;
  - aksi hâlde **belirsiz**.
- **Koşullu boş durum beyanı** (F2 §3.1):
  - p yalnız "bu üç grupta etki sıfır" koşullu boş durumunda nominaldir.
  - K1'in sorusu dağıtılan, sabitlenmiş bu üç topluluk hakkındadır. Bu soru için koşullu boş durum doğru boş durumdur.
  - Başka tohumlarla kurulacak topluluklara genelleme iddiası kurulmaz. O soruda yöntem nominali aşabilir: F3
    benzetiminde yalnız gün yöntemi tohum etkisi varken (S2–S3) 0,10 eşiğinde 0,137–0,273, 0,0167 eşiğinde 0,043–0,170
    oranında reddetti. 0,05 eşiği ölçülmedi.
  - Etiket her yerde bu beyanla aynı satırda yazılır.
- **K1'in yanında verilenler** (etiketi değiştirmez):
  - grup başına T_g ve işaret sayısı;
  - grup t-testi (serbestlik 2; F3'te sonradan yapılan denetim, burada önceden yazıldı);
  - blok 5 ve 20 ile p;
  - maliyetsiz T (mekanizma: "maliyet/yürütme" beklenir);
  - devir;
  - K1-R (boş kol grupları).

**Betimsel** (K2, K3, eğitimsiz, AD5, kurallar):
- Δ ve gün bloklu %95 güven aralığı;
- devir, nakit, etkin hisse, satış engeli;
- 0 / 10 / 25 / 50 bps ex post;
- M8 ileri okuma eki §6.4'teki girdi desteği oranları.

Betimsel karşıtlıklarda "üstün" ya da "daha iyi" denmez.

**DSR:** N ≥ 169 + M9 (alt sınır; F2 §6.5 beyan 8). `evaluation/sharpe.py::deflated_sharpe_ratio` ile, betimsel.

## 6. Güç (ölçüm)

`scripts/marl/f4_power.py` → `measurements/phase12-f4/power_m9.json`. Commit 3cb1b89, temiz ağaç. Yalnız F3'ün 2019 ve
2020 doğrulama serilerini okur.

**Yöntem:**
- L seanslık yapay pencereler, F3'teki 2019 ve 2020 günlerinden dairesel bloklarla kurulur (blok 10, 4.000 pencere).
- T'nin ortalaması ve standart sapması ölçülür.
- Güç normal yaklaşımla hesaplanır: Φ(ort/sd − z_α).

**K1 gücü (etki sürerse):**

| Gün havuzu | L = 126, α 0,05 | L = 126, α 0,10 | L = 252, α 0,05 | L = 252, α 0,10 |
|---|---|---|---|---|
| 2019 (gözlenen T +0,143) | 0,66 | 0,78 | 0,91 | 0,95 |
| 2020 (+0,108) | 0,54 | 0,68 | 0,76 | 0,86 |
| 2020, boş kol grupları (+0,100) | 0,31 | 0,45 | 0,41 | 0,56 |

- **K1'in en küçük saptanabilir etkisi** (MDE80, tek yönlü 0,05): 126 seansta ~0,19, 252 seansta ~0,13 Sharpe (2019 ve
  2020 havuzu). Boş kol gruplarında 0,32 ve 0,22: o gruplarda üyelerin yayılımı daha büyük.
- **K2 gürültü tabanı:** aynı yapılandırmanın iki farklı tohum grubunun toplulukları arasındaki fark, iki düzeyli.
  - En küçük saptanabilir fark (MDE80, iki yönlü 0,05): 126 seansta 0,51, 252 seansta 0,36 Sharpe.
  - Yalnız gün belirsizliğiyle 0,30 ve 0,20.
  - K2 bu yüzden betimseldir.
- **Sınır:** yapay pencereler iki tek yılın günlerinden kurulur. İleri dönemin rejimi farklıysa güç farklıdır. Bu güç
  "etki sürerse" gücüdür; etkinin süreceğine dair kanıt değildir.

## 7. Koşu ve okuma öncesi denetimler (biri bozuksa okuma `UYARILI`)

**Eğitimden önce:**
- **eğitim düzenleyicisi eşliği:** M9 koşucusu `--train-end 2024-12-31` ve tohum 201 ile M8'in 2026 katı M-none s201
  koşusunun 10 kontrol noktasını bit-eş üretir. Yalnız parametre SHA'ları karşılaştırılır, başarım okunmaz;
- pencere bekçisi: panel 2026-11-09'da kesilir, sonraki satırlar bellekte de yoktur.

**Eğitimden sonra:**
- 24/24 koşu, tek commit, temiz ağaç;
- politika arşivi `data/marl/frozen/m9` ve `data/marl/frozen/m8-2026-final` kurulur ve `verify_archive`'dan geçer;
- topluluk yolu: `sim_ledger` + `FrozenPolicy` toplulukları, F3 değerlendiricisinin 2020 AD4 serisini bit-eş üretir.

**Okumadan önce:**
- defter satırları ile `log.jsonl` seans sayacı eşit;
- pencere tam ilk 126 seans;
- panel SHA zinciri M8 ileri paneliyle aynı;
- politika SHA'ları arşivle aynı;
- yapılandırma bu ön kayıtla aynı.

## 8. Beyanlar (F2 §6.5, Fable okuması)

1. M9'un eğitim süreci M8 ile aynıdır. Fark yeniden eğitim penceresi ve 4 tohumluk topluluktur. K-F12-1 hedefi
   karşılanmadı; M9 K-F12-8 ile tanımlıdır.
2. K2 (M9 ↔ M8 topluluğu) AD4'ü sınamaz, yalnız yeniden eğitimi ölçer. AD4'ün ileri sınaması K1'dir.
3. Grup bileşimi eğitimden önce sabittir (§2).
4. Çıkarım birimi üç topluluktur. Yalnız gün yöntemi kullanıldığı için koşullu boş durum beyanı tekrarlanır (§5).
5. AD4'ün F3 kapısı diğer adaylarınkinden zayıf kanıttır. AD5'e üstünlüğü gösterilmedi (F2 §6.2).
6. O3 etiketi taşınır: "günlük karar katkısı saptanmadı". Sabit portföy referans koludur (K3). M9 yine altında kalırsa
   okuma şudur: "topluluk, kendi ortalama eğiliminin üstüne günlük kararla bir şey eklemedi".
7. Kazanç maliyet varsayımına bağlıdır: 20 bps'de saptandı, maliyetsiz saptanmadı.
8. N ≥ 169 alt sınırdır, DSR iyimser yöndedir.
9. 2019 ve 2020 görülmüş pencerelerdir. `m8-v1` yaması notu ve AD7'nin sınanamadığı taşınır.

Ek beyanlar:
- **Eğitim penceresi** M8'in 2026 katından ~2 yıl daha uzundur (2025 ve 2026-11-09'a kadar). Bu, M8'in 2025 doğrulama ve
  2026 test yıllarını içerir; o yıllar M9 için örneklem içidir (plan §4 F kuralı).
- **İleri panel** `m8-v1` yerine nedensel yama kuralıyla kurulur (M8 ileri okuma eki §3, sapma beyanı). M9'un eğitim
  verisi `m8-v1`, ileri verisi nedensel kuraldır.

## 9. Sonuç görüldükten sonra yapılmayanlar

- tohum, grup ya da kol eklemek veya çıkarmak (§3 hata kuralı dışında);
- eşiği, testi, B'yi, blok uzunluğunu, maliyeti, pencere uzunluğunu ya da başlangıcını değiştirmek;
- seçilmemiş bir kontrol noktasını okumak;
- K1'i maliyetsiz ölçüyle değiştirmek;
- 126 seans dolmadan okumak.

Gerekirse yeni bir ön kayıt yazılır ve deneme sayısına eklenir.

## 10. Karar bekleyen maddeler (kullanıcı)

- **K-F4-1 ileri pencere uzunluğu.**
  - **Öneri 126 seans** (~2027 Haziran/Temmuz): M8 ileri okumasıyla aynı takvim. Güç 0,54–0,66.
  - Seçenek 252 seans (~2027 Aralık): güç 0,76–0,91.
- **K-F4-2 ürün portföyü.** Standart kullanıcının ikinci simülasyonda göreceği tek lot portföyü.
  - **Öneri 1. grup** {201–204}: sınanan nesnenin kendisi.
  - Seçenek 12 tohumlu topluluk: F3'te sınanmadı; devri daha da düşük olabilir.
- **K-F4-3 eğitim penceresinin sonu.**
  - **Öneri 2026-11-09:** `panel_m8`'in sonu; VDS'ye bağımlılık yok; M8'in ileri penceresi M9'un eğitimine girmez.
  - Seçenek dondurma tarihi: ileri panelin VDS'deki satırları gerekir; ~6 hafta daha veri.
- **K-F4-4 F5 zamanlaması.** Ön kayıt dondurulunca 24 koşu (~45 dk GPU). İlk talimat "bu hafta sonu nihai uzun eğitim
  yok" diyordu; bu koşu uzun değil, ama nihai eğitimdir.

## 11. Sıra ve bütçe

1. Bu taslak → hakem-rl + hakem-finans (paralel) → düzeltme → Fable G-F → kullanıcı onayı → dondurma (commit + etiket
   `m9-prereg-v1`; etiket gönderimi kullanıcı onayıyla).
2. Eğitimden önceki denetimler (§7): eşlik koşusu ~5 dk GPU.
3. F5 eğitim: 24 koşu, ~45 dk GPU.
4. Arşiv, topluluk yolu eşliği, ikinci simülasyonun defteri (F6, D paketi); VDS dağıtımı kullanıcıda.
5. İleri pencere 126 seans; okuma bir kez.

## 12. Danışma

(Hakem okumalarından sonra doldurulur.)

## Versiyon geçmişi

- v0.1 (2026-12-17): ilk taslak; F3 sonucu, K-F12-9 ve güç ölçümüyle.
