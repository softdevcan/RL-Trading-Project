# Faz 12 F1/F1b — Eğitim dinamiği teşhisi: tasarım ve önceden yazılan karar tablosu

**Durum:** v0.3 (2026-12-17) · §0–§5 F1 koşusundan ÖNCE yazıldı (r1 okuma notları §3.1 koşu sürerken, sonuçlar okunmadan) · **§6 sonuçlar** koşudan sonra · v0.1 → v0.2 değişiklikleri F0 sonuçları görüldükten sonra,
hakem-rl ve Fable danışmasıyla yapıldı; her biri §5'te beyanlı · üst belge [phase-12-plan.md](phase-12-plan.md) §4 F1, F1b ·
danışma §7'de

## 0. Soru ve pencere kuralı

M8 politikaları öğrenmiyor mu, yoksa öğrenip genellemiyor mu? Öğrenmiyorlarsa neden: optimizasyon mu, eleştirmen mi, eylem
doygunluğu mu, gözlemde sinyal yokluğu mu? Bu teşhis, M9'un eğitim sürecinde neyin değişeceğini (F2) belirler.

Pencere kuralı (plan §4 F): yalnız **2021 katı** kullanılır. Eğitim penceresi 2013-08-27..2019-12-31, doğrulama yılı 2020.
Test yılı 2021 okunmaz. Betikler başka katı reddeder (`f1_lib.fold_rows` → `f0_lib.window_rows` bekçisi).

## 1. Ne koşulur

| | |
|---|---|
| Kollar | M-none (MARL, paylaşımlı MLP), S-esm (SARL, satır paylaşımlı eş mimari). **Kontrol (v0.2):** S-agr (SARL düz MLP, 30 boyutlu ortak eylem), yalnız Tablo 2 için; Tablo 1 ve 3'e girmez |
| Tohumlar | 201–204 (M8 ana tohumları; F1 koşusu aynı tohumla M8 koşusunu yeniden üretmeye çalışır); S-agr 201–202 |
| Tablo 1'in yeri (v0.2) | **İkincil.** F1'in politikaları, eşlik tutarsa, F0'daki 2021 politikalarının alt kümesidir. 2021'in birincil okuması F0'dır: M-none + null (aynı yapılandırma, 24 tohum) ve S-esm (12 tohum). F1 Tablo 1 tutarlılık denetimidir; kural ve eşik değişmedi |
| Yapılandırma | M8 kat koşusunun aynısı: `panel_m8`, 600 bin kare, 6000 kare/parti, 10 epoch, bölünmemiş mini parti, lr 5e-4, 20 bps, α 0,25, toplu ortam, GPU eğitim |
| Fark | 40 kontrol noktası (M8'in 10 noktası bu ızgaranın alt kümesi) + iterasyon 0 (eğitimsiz) ve pasif tanı geri çağırması (RNG kullanmaz) |
| Sağlık denetimi | Aynı tohumda M8'in 10 kontrol noktasının `params_sha`'sı ve son politika özeti yeniden üretilir mi (`m8_parity`). Eşleşirse F1 eğrileri M8'in kendi koşularını anlatır. Eşleşmezse (GPU belirlenimciliği) eğriler yine geçerlidir ama "aynı koşu" denmez |
| Sağlık denetimi 2 (F0 görüldükten sonra eklendi, karar tablosunu değiştirmez) | F0'ın "ilk" noktası M8'in gerçek başlangıç ağırlıkları değil: F0 politikayı CPU'da kuruyor, M8 `--train-device cuda` ile kurulmuştu ve BenchMARL modeli eğitim aygıtında başlatıyor; aynı tohumda ağırlıklar farklı (2021 M-none s201: CPU `93af4552…`, CUDA `24f7bbcb…`; `n_envs` 1 ya da 10 fark etmiyor). F1'in iterasyon 0'ı CUDA'da kurulur; `m8_parity` tutarsa M8'in gerçek başlangıcıdır. Aynı politikalarda (M-none, S-esm × 4, S-agr × 2) F0'ın CPU çekilişi − F1 iterasyon 0, pencere başına eşli fark. **Kural (v0.2, koşudan önce):** `change_state` 0,15 eşiğiyle iki pencerede de "düz" → F0 okuması başlatma çekilişine duyarsız; değilse F0'ın 2021 farkları F1'in gerçek başlangıcıyla yeniden raporlanır. `m8_parity` bütün politikalarda tutmazsa sonuç yalnız betimseldir (`run_f1.health2`) |
| Bütçe kaydı (v0.2) | İterasyon, epoch, gradyan adımı (100 × 10 = 1000, bölünmemiş mini parti), kare ve eğitim günü başına kare. Bütçe kolu eklenmedi: kat yılıyla düşen örneklem içi kazanç 2022+ katlarında görüldü, pencere kuralı gereği M9 tasarımına giremez; bütçe F3 adayıdır |
| Betikler | `scripts/marl/run_f1.py` (tek komut, kaldığı yerden), `f1_dynamics.py`, `f1_lib.py`, `f1_probe.py` |

## 2. Ne kaydedilir

- **İterasyon başına** (`diag.jsonl`, 100 satır): yaklaşık KL ve kırpma oranı (ilk/son epoch ve ortalama), entropi, ESS,
  kayıplar, politika ve eleştirmen gradyan normu, açıklanan varyans (ilk epoch; toplama anındaki değer tahmini),
  tanh öncesi std (`scale`), eylem doygunluğu (|a| > 0,95 B, B = 5 + ln N), adım ödülü ortalaması ve std'si.
- **Kontrol noktası başına** (41 nokta, eğitim ve doğrulama penceresinde deterministik tek geçiş): 20 bps ve maliyetsiz
  fazla getiri Sharpe'ı, devir, etkin hisse sayısı, 1/N'e uzaklık, nakit, ödül ayrışımı (brüt fazla getiri payı, maliyet
  payı, α terimi), deterministik doygunluk. Doğrulama günlük serisi seçim gürültüsü için saklanır.
- **v0.2:** her kontrol noktasında ağırlıkların zaman ortalaması (`w_mean`, Tablo 6) ve her pencerede 1/N referansı
  (M8'in `rule_series('ew')`'si, aynı maliyet).

## 3. Önceden yazılan karar tablosu

Ölçüt: (son − ilk) 20 bps Sharpe, tohum başına eşli fark (`f0_lib.paired`). **Artış:** ortalama > 0,3 VE ortalama > 2 SE VE
tohumların en az %75'i pozitif. **Düşüş:** simetrik. Gerisi **düz**. Eşik 0,3, M8 güç beyanındaki en küçük saptanabilir etkinin
(~0,25) yukarı yuvarlanmışıdır. Kural `f1_lib.classify`'da koddur.

**Dil (v0.2, iki danışmadan):** eğitim penceresindeki artış "öğreniyor" diye değil **"eğitim verisine uyuyor"** diye
okunur: örneklem içi Sharpe tanım gereği yukarı yanlıdır, eğitim amacı Sharpe değil ödüldür ve artış hisse yoğunlaşmasından
mekanik olarak gelebilir (Tablo 6 ayırır). Tablodaki F2 etkileri **aday hipotezdir**: F1 gözlemseldir, nedensellik kurmaz.

**Tablo 1: eğitim verisine uyum × genelleme** (kol başına; v0.2'de ikincil, §1)

| Satır | Eğitim penceresi | Doğrulama 2020 | Okuma | F2'ye etkisi (aday hipotez) |
|---|---|---|---|---|
| A | artış | artış | Eğitim verisine uyuyor ve 2020'ye taşıyor | 1. kademe (seçim, topluluk) öncelikli. Diğer yıllar bu karara girmez (pencere kuralı); yalnız sınırlılık beyanında anılır |
| B | artış | düz ya da düşüş | **Uyuyor, genellemiyor** (aşırı uyum ya da durağan olmama; 2020 tek rejim) | 1. kademe: erken durdurma, düzenlileştirme, çok yıllı/bootstrap seçim, kontrol noktası ortalaması, topluluk. Daha uzun eğitim yok |
| C | düz | herhangi | **Uymuyor** | Tablo 2'ye bakılır: optimizasyon, doygunluk; hepsi sağlıklıysa Tablo 4 (sinyal) |
| D | düşüş | herhangi | Eğitim, ölçülen Sharpe'ı düşürüyor: ödül ile ölçüt uyumsuz (α terimi, maliyet, ödül ölçeği) | Ödül ayrışımı okunur; 2. kademe (ödül) adayı |

**Tablo 2: optimizasyon bayrakları** (iterasyon 51–100 medyanı; `f1_lib.optimization_flags`)

| Bayrak | Eşik | Okuma |
|---|---|---|
| adım küçük | KL/boyut < 1e-3 VE kırpma < 0,02 (ortak eylemde yalnız KL/boyut, v0.2) | Güncelleme etkisiz; lr ya da epoch artışı adayı |
| adım büyük | KL/boyut > 0,05 YA DA kırpma > 0,3 (ortak eylemde yalnız KL/boyut, v0.2) | Politika her iterasyonda fazla değişiyor; mini parti, KL ile erken durdurma, lr düşürme adayı |
| ~~eleştirmen zayıf~~ (v0.2: yalnız raporlanır) | açıklanan varyans | Finansal ödülde gürültü baskın; 0,1 eşiği hemen her zaman tetiklenir, ayırt etmez. Tohumlar ve iterasyonlar arası eğri betimsel okunur |
| doygun | toplanan olasılıklı eylemlerde \|a\| > 0,95 B oranı > 0,5 (parametrizasyon varsayımı yok; eğri ayrıca deterministik oranı verir) | Eylem sınırda; eylem biçimi (2. kademe) adayı |
| gradyan sıçraması | gradyan normu > 10 × medyan olan iterasyon sayısı | Bilgi amaçlı |

KL, olasılık oranının kurulduğu eylem boyutuna bölünür: M-none'da ajan başına 1, S-esm ve S-agr'da ortak eylem N = 30.
**v0.2:** ortak eylemde kırpma, 30 boyutun oranlarının çarpımına uygulanır; boyut başına KL 0,01 bile ortak KL'yi ~0,3'e
taşır. Kırpma bu yüzden kollar arasında karşılaştırılamaz: ortak eylemli kollarda bayraklar yalnız KL/boyutla kurulur, kırpma
raporlanır. S-esm'in "adım büyük" sonucu duman koşusunda görüldüğü için kör sınama değildir; yorum, aynı ortak eylemi taşıyan
ve eğitim verisine güçlü uyan **S-agr kontrolüyle** yapılır. S-agr da aynı bayrağı yakarsa bayrak S-esm'in uymamasını açıklamaz.
Bütçe bağlamı: 1000 gradyan adımı; "adım küçük" bu bütçeyle beklenen bir sonuç olabilir.

**Tablo 3: seçim** (F1b-1; doğrulama 2020 günlük serisi). **v0.2:** birincil ızgara M8'in 10 noktasıdır; 41 noktalık
ızgara betimseldir (komşu kontrol noktaları neredeyse aynı politika, eşikler mekanik tutar).

| Ölçüt | Kural | Okuma |
|---|---|---|
| **Birincil (v0.2): çapraz yarı seçim kazancı** (`split_half` → `cross`): 2020'nin bir yarısında argmax seç, öbür yarısında puanla, iki yönün ortalaması; seçilen − son nokta (ayrıca − ızgara ortalaması, pişmanlık) | Kol düzeyi: tohumların ≥ %75'inde kazanç ≤ 0 → `secim_yararsiz`; ≥ %75'inde > 0 → `secim_yararli`; aksi `belirsiz` (`f1_lib.selection_reading`) | "Seçim, son noktayı almaktan iyi mi?" sorusunun doğrudan ölçüsü |
| Yarıya bölünmüş Spearman (2020 1. yarı vs 2. yarı; ayrıca ızgaranın son yarısında, eğilimden arındırmak için) | < 0,3 | Betimsel: sıralama yarılar arasında tutarsız |
| Blok bootstrap (blok 10 gün, 2000 tekrar): gözlenen en iyinin seçilme olasılığı | < 0,3 | Betimsel |
| Etkin seçenek sayısı (2^entropi) | > ızgaranın yarısı | Betimsel |

`secim_yararsiz` ise F2'de tek yıllık argmax yerine son nokta, kontrol noktası ortalaması ya da çok yıllı/topluluk seçimi aday
olur. Eşikler keyfidir ve öyle beyan edilir. **Rejim notu:** 2020'nin ilk yarısı Mart çöküşünü içerir; yarılar arası düşük uyum
gürültü kadar rejim farkı da olabilir. Seçilen iterasyonun erken noktalarda toplanması (F0: S-agr'da ilk nokta 72'de 32 kez)
gürültü değil erken durdurma işareti olarak okunur (betimsel).

**Tablo 4: gözlem sinyali sondası** (F1b-3; `f1_probe.py`)

| Ölçüt (birincil: kesitsel ridge, iç sınama 2019) | Okuma |
|---|---|
| IC t ≥ 2 ve 2020'de aynı işaret | Gözlemde kesitsel sinyal var; RL onu kullanamıyorsa sorun süreçte |
| IC t < 2 | Bu gözlemle anlamlı kesitsel sinyal saptanamadı; eğitim süreci iyileştirmesinin üst sınırı düşük |
| Beşli fark maliyet sonrası Sharpe ≤ 0 | Sinyal varsa bile günlük yeniden dengelemeyle maliyeti karşılamıyor |
| Zamanlama: örneklem dışı R² ≤ 0 | Nakit/piyasa zamanlaması için sinyal yok |

HGB ikincildir; ridge ile çelişirse yalnız not edilir.

**Tablo 5: tek öğrenilen davranış devir mi?** (F1b-4; `f1_lib.turnover_reading`, pencere başına) Aynı artış/düşüş
sınıfları maliyetsiz Sharpe'ın (son − ilk) farkına da uygulanır. 20 bps Sharpe değişip maliyetsiz Sharpe düz kalıyorsa
`yalniz_devir`: öğrenilen şey yalnız devir düzeyidir. Maliyetsiz Sharpe de değişiyorsa `brut_getiri_degisiyor`. İkisi de düzse
`degisim_yok`. Eğri ayrıca devir, nakit ve etkin hisse sayısını kontrol noktası başına verir.

**Tablo 6 (v0.2, betimsel; karar tablosuna girmez): 1/N ve sabit yoğunlaşma ayrışımı** (`f1_dynamics.references`). Her
pencerede: 1/N (M8'in `rule_series('ew')`'si, 20 bps), ilk ve son politikanın günlük ağırlıklarının zaman ortalamasıyla
kurulan **sabit portföy** (her gün aynı hedefe dengelenir; ortamın muhasebesi, `f1_lib.static_series`, 1/N hedefte
`rule_series('ew')` ile bit-eş). Okuma: son politika − sabit_son = **dinamik pay** (günlük sinyal ya da zamanlama);
sabit_son − sabit_ilk = **sabit yoğunlaşma payı** (örneklem içinde iyi gitmiş hisselere sabit ağırlık). Eğitim penceresindeki
artış çoğunlukla sabit yoğunlaşmadansa "uyum" dinamik sinyal değildir.

### 3.1 Okuma notları (v0.2-r1; 2026-12-17, F1 koşusu sürerken, sonuçlar okunmadan; hakem-rl ikinci okuması)

Koşan kod (`f0_lib`, `f1_lib`, `f1_dynamics`, `run_f1`) değiştirilmedi; birleştirme bu dosyaların SHA'sını kaydeder. Ek hesaplar
kayıtlı çıktılardan, yeniden eğitim olmadan, ayrı okuyucuda yapılır (`scripts/marl/read_f1.py` → `f1_reading.json`).

1. **Tablo 6 sınırları.** Sabit portföy pencerenin KENDİ zaman ortalamalı ağırlığını kullanır: uygulanabilir değil, ileriye
   bakar (politika kazananı tutuyorsa sabit portföy sonradan bilinen kazananlara yatar). Bu yüzden **sabit yoğunlaşma payı
   üst sınır, dinamik pay alt sınırdır.** Ek, ileriye bakmayan sürüm (yalnız doğrulama): ilk ve son politikanın **eğitim
   penceresi** ağırlık ortalamasının sabit portföyü 2020'de (`val_trainw`). Okumada ikisi yan yana verilir; aralarındaki fark
   ileriye bakmanın payıdır.
2. **Brüt ayrışım.** Sharpe toplanabilir değil ve sabit portföyün devri ≈ 0: dinamik pay sinyali ve devir maliyetini birlikte
   taşır. Ayrışım maliyetsiz Sharpe'ta da (`sr_0bps`) raporlanır. Tablo 6 betimsel kalır, karar tablosuna girmez.
3. **Etiket adları** (kural aynı): A eğitimde ve doğrulamada artış, B eğitimde artış ve doğrulamada eşik düzeyinde artış yok,
   C eğitimde eşik düzeyinde artış yok, D eğitimde düşüş (`read_f0.LABELS`). "Öğreniyor/genellemiyor" yazılmaz.
4. **Tablo 3, 4 tohum.** ≥ 3/4 kuralında tek bir tohum etiketi değiştirebilir. `belirsiz` = kural karar vermedi; yoruma
   dönüştürülmez.
5. **Sağlık 2 tutmazsa** (`m8_parity` eşleşmezse) Tablo 1 (ikincil) okumasına "iterasyon 0 M8'in başlangıcı değil" notu
   düşülür; F0 çekilişiyle karşılaştırma betimsel kalır (kural §1'de).

## 4. Sonda tasarımı (F1b-3)

Girdi politikanın gördüğü 11 hisse özelliğidir (`marl-obs-v1`). Normalizasyon yalnız uydurma satırlarından yapılır.
Ağırlık ve kimlik girdileri sondaya girmez. Hedef ortamın zamanlamasıyla aynıdır: t kapanışında karar, Of[t+2]/Of[t+1].
Bölümler: uydurma 2013-08..2018, iç sınama 2019, doğrulama 2020. Her bölümün son karar satırı, hedef bir sonraki bölüme
taşmasın diye bir gün geri çekilir (betikte assert). İki hedef var: kesitsel (hisse − günün ortalaması) ve zamanlama
(eşit ağırlıklı − rf). Modeller önceden sabittir: ridge (α 1) ve HGB (200 iterasyon, tohum 0).

## 5. Bu tablo yazılmadan önce görülenler (beyan)

- **Duman koşuları** (2 iterasyon, CPU, bilimsel değil): S-esm'de 2. iterasyonun son epoch'unda KL 9,7, kırpma 0,98, ESS
  0,005; M-none'da KL 0,005, kırpma 0,05. Tablo 2'nin boyut normalizasyonu bu gözlemden sonra eklendi.
- **Sonda bir kez koşuldu** (geliştirme sırasında, duman dizinine), Tablo 4'ün eşikleri yazılmadan önce. Birincil ölçüt
  betiğin başlık açıklamasında koşudan önce vardı; t ≥ 2 eşiği yaygın kural olarak sonradan yazıldı. Sonuç §6'da.
- F0 sonuçları (eğitimsiz politika referansı) bu tablo yazılırken henüz okunmamıştı. **Bu sürümden (v0.1) sonra**
  F0'ın kısmi sonuçları okuyucu betiğin (`scripts/marl/read_f0.py`) denemesinde görüldü (2026-12-17 11:2x, 24/36 iş);
  F0'ın tam okuması plan §9.2'de. Bundan sonraki her tasarım değişikliği §7'de "F0 görüldükten sonra" diye işaretlenir.
- **v0.2 değişiklikleri (hepsi F0 görüldükten sonra, F1 koşusundan önce; danışma §7):**
  1. Tablo 1 F0'ın 2021 okumasına ikincil sayıldı; eşik ve kural değişmedi.
  2. Satır A'nın F2 etkisi pencere kuralına uyduruldu; diğer katlar yalnız sınırlılık beyanında.
  3. S-agr, eğitim verisine güçlü uyan 30 boyutlu ortak eylemli kol olduğu F0'da görüldüğü için Tablo 2 kontrolü olarak
     eklendi; Tablo 1 ve 3'e girmez.
  4. Tablo 3'e çapraz yarı seçim kazancı, ≥ 3/4 tohum kuralı ve rejim notu eklendi; birincil ızgara 10 nokta; mevcut
     eşikler değişmedi, betimsel sayıldı.
  5. Sağlık 2'nin eşiği (0,15) koşudan önce sabitlendi.
  6. Sabit yoğunlaşma ayrışımı ve 1/N referansı eklendi (F0'da etkin hisse düşüşü görüldü); betimsel.
  7. Tablo 2: açıklanan varyans yalnız raporlanır; ortak eylemde bayrak yalnız KL/boyut; "öğreniyor" yerine "eğitim
     verisine uyuyor"; F2 etkileri aday hipotez.
- **v0.2 kodunun duman koşusu** (2 iterasyon, CPU, bilimsel değil; Tablo 6 metni bundan sonra yazıldı): eğitimsiz politika
  eğitim penceresinde kendi sabit portföyünün ~0,4–0,5 Sharpe altında (M-none s201: politika −0,04, sabit 0,45, 1/N 0,43;
  S-agr s201: 0,02, 0,39, 0,43). Günlük ağırlık dalgalanmasının devri pahalı.

## 6. Sonuçlar

Koşu 2026-12-17, `run_f1.py --workers 3`: 10 iş, 1928 sn, hata yok. Koşan kod `20b6800`; birleştirme dört betiğin SHA'sını
kaydetti (`f1_summary.json` → `provenance`). §3.1 okuma kuralları sonuçlar okunmadan `28667dd`'de commit edildi. Arşiv
[measurements/phase12-f1/](measurements/phase12-f1/): `f1_summary.json`, `f1_reading.json` (okuyucu arşivden aynı okumayı
üretir; `--in-dir` arşiv dizini, panel gerekir), `probe.json`, koşu başına `summary.json`, `train.json`, `diag.jsonl`.
Sayılar tohum ortalaması ± tohum SE'si (standart hata); parantezde pozitif tohum sayısı.

### 6.1 Sağlık

- **`m8_parity`:** 10 koşunun hepsinde M8'in 10 kontrol noktası ve son politika birebir yeniden üretildi. Eğriler M8'in kendi
  2021 koşularını anlatır.
- **Sağlık 2** (`health2_init_draw`): F0'ın CPU çekilişi − F1 iterasyon 0, eşli, 10 politika. Eğitim penceresi +0,136 ± 0,046
  (9/10), doğrulama −0,001 ± 0,042. İkisi de 0,15 eşiğinin altında → kural: F0 okuması başlatma çekilişine duyarsız.
  Betimsel: eğitim penceresindeki fark eşiğe yakın ve yönü F0'ın eğitim penceresi kazancını küçük gösterir; doğrulama
  etkilenmiyor.
- **Bütçe:** 100 iterasyon × 10 epoch = 1000 gradyan adımı; eğitim günü başına 377 kare.

### 6.2 Önceden yazılan tablolar

**Tablo 1 (ikincil;** 20 bps Sharpe, son − ilk; `f1_summary.json` → `arms.<kol>`)

| Kol | n | Eğitim penceresi | Doğrulama 2020 | Maliyetsiz: eğitim / 2020 | Etiket |
|---|---|---|---|---|---|
| M-none | 4 | +0,73 ± 0,05 (4/4) | +0,298 ± 0,069 (4/4) | +0,68 / +0,27 | B |
| S-esm | 4 | −0,30 ± 0,16 (0/4) | −0,05 ± 0,11 (1/4) | −0,03 / +0,14 | C |
| S-agr (kontrol) | 2 | +5,10 ± 0,10 | −0,51 ± 0,03 | +5,35 / −0,26 | Tablo 1'e girmez |

M-none'un doğrulama ortalaması eşiğin 0,002 altında; kural B verir ve öyle kalır. İki kol da F0'ın birincil 2021
okumasıyla tutarlı: M-none + null 24 tohumda B (+0,25 ± 0,07), S-esm 12 tohumda C.

**Tablo 2** (iterasyon 51–100 medyanı; `opt_flags`): **hiçbir kolda bayrak yanmadı.** KL/boyut: M-none 0,0024–0,016
(kırpma 0,02–0,18), S-esm 0,0012–0,0021, S-agr 0,0020–0,0032. Ortak eylemli kollarda kırpma 0,43–0,54 ve 0,81–0,82; yalnız
raporlanır (§3). Toplanan eylemlerde doygunluk medyanı en çok 0,031 (S-esm). Açıklanan varyans ≥ 0,99 (yalnız rapor). Gradyan sıçraması
M-none'da tohum başına 0–12, SARL kollarında 0.

**Tablo 3** (`selection_reading`, M8'in 10 noktalık ızgarası, çapraz yarı): iki kol da `secim_yararsiz`. M-none'da seçim
kazancı 0/4 tohumda pozitif (seçilen − son ortalaması −0,045), S-esm'de 1/4 (−0,10).

**Tablo 4** (`probe.json`; §5: sonda bir kez, eşikten önce koşuldu):

| Ölçüt | İç sınama 2019 | Doğrulama 2020 |
|---|---|---|
| Ridge kesitsel IC (t) | 0,023 (1,65) | 0,025 (1,60) |
| Beşli fark Sharpe: brüt / 20 bps sonrası (günlük devir) | 0,48 / −2,07 (2,0) | −0,67 / −1,98 (1,8) |
| Zamanlama, örneklem dışı R² | −0,0035 | −0,039 |
| HGB kesitsel IC (t), ikincil | 0,012 (0,86) | −0,020 (−1,40) |

HGB uydurma bölümünde aşırı uyuyor (IC 0,12, t 20). Ridge ile çelişmiyor. Okuma, önceden yazılan satırlarla:
- t < 2: bu gözlemle anlamlı kesitsel sinyal saptanamadı;
- beşli fark maliyeti karşılamıyor;
- zamanlama sinyali yok.

**Tablo 5** (`turnover_reading`):
- M-none: eğitim penceresinde `brut_getiri_degisiyor` (maliyetsiz +0,68); 2020'de `degisim_yok` (maliyetsiz +0,27, eşik altı).
  Devir değişmiyor: eğitim 0,30 → 0,30, 2020 0,31 → 0,32.
- S-esm: iki pencerede de `degisim_yok`. Devir ise 0,30 → 0,73, etkin hisse 21,5 → 6,5.

### 6.3 Betimsel ekler (karar tablosuna girmez)

**Tablo 6, M-none** (`f1_reading.json` → `arms.M-none.table6`). Dinamik pay = politika − sabit portföy. Sabit yoğunlaşma
payı = sabit_son − sabit_ilk. 2020 satırlarında eğik çizginin solu ileriye bakan sürüm (pencerenin kendi ağırlık ortalaması),
sağı ileriye bakmayan sürüm (eğitim penceresi ağırlığı, `val_trainw`).

| Pencere | 1/N | Politika ilk → son | Sabit ilk → son | Dinamik pay ilk → son | Sabit yoğunlaşma payı |
|---|---|---|---|---|---|
| Eğitim, 20 bps | 0,43 | 0,04 → 0,76 | 0,47 → 0,89 | −0,44 → −0,12 | +0,41 |
| Eğitim, maliyetsiz | 0,44 | 0,39 → 1,07 | 0,49 → 0,90 | −0,10 → +0,17 | +0,41 |
| 2020, 20 bps | 0,93 | 0,67 → 0,97 | 1,15 → 1,48 / 1,02 → 1,41 | −0,48 → −0,52 / −0,35 → −0,44 | +0,33 / +0,39 |
| 2020, maliyetsiz | 0,95 | 0,94 → 1,21 | 1,17 → 1,50 / 1,04 → 1,42 | −0,23 → −0,29 / −0,09 → −0,21 | +0,33 / +0,39 |

- Eğitim penceresindeki +0,73'ün +0,41'i sabit yoğunlaşmadan gelir (üst sınır), +0,31'i dinamik payın küçülmesinden.
- 2020'deki +0,30'un tamamı sabit yoğunlaşmadan gelir; ileriye bakmayan sürümde bu pay +0,39.
- 2020'de dinamik pay iyileşmiyor. İleriye bakmayan sürümde maliyetsiz bile kötüleşiyor (−0,09 → −0,21). Eğitim
  penceresinde ağırlıkların günlük değişimiyle elde edilen kazanç 2020'ye taşınmıyor.
- Eğitilmiş politikanın eğitim penceresi ağırlık ortalamasıyla kurulan sabit portföy 2020'de 1,41 Sharpe veriyor. Kıyas:
  1/N 0,93, eğitimsiz politikanın aynı sürümü 1,02. Bu tek yıl, 4 tohum ve tek piyasa yoludur. Sabit portföy önceden
  belirlenmiş bir kol değil, ayrışım ölçüsüdür.
- S-esm ve S-agr'da 2020'nin yönü aynı (ileriye bakmayan sürüm):
  - sabit yoğunlaşma payı: S-esm +0,28, S-agr +0,27;
  - dinamik pay, 20 bps: S-esm −0,68, S-agr −0,93;
  - dinamik pay, maliyetsiz: S-esm −0,23, S-agr −0,32.
  S-agr eğitim penceresindeki uyumunu dinamik payla kuruyor: +4,37, ileriye bakan sürüm.

**Ödül ayrışımı** (koşu `summary.json` → `init/final.<pencere>.reward_parts`; günlük, tohum ortalaması). Kayıttaki brüt
ve maliyet payları, ajan ödülündeki takım teriminin ağırlığıyla, (1 − α) = 0,75 ile çarpılmıştır
(`f1_lib.reward_decomposition`). Aşağıdakiler portföy düzeyine çevrilmiş değerlerdir (÷ 0,75). Maliyet, devir × tek yön
maliyetle uyuşuyor.
- M-none:
  - Eğitim penceresinde ödül artışının tamamı brüt fazla getiriden: 3,3e-4 → 1,05e-3.
  - Maliyet sabit: günde ~3,0e-4, yılda ~%7,5 (× 252).
  - α terimi ihmal edilebilir: < 1e-5.
  - 2020'de brüt 1,08e-3 → 1,56e-3; maliyet 3,1e-4 → 3,2e-4 (yılda ~%8).
- S-esm:
  - Maliyet 2,5 katına çıkıyor: günde 3,0e-4 → 7,3e-4 (yılda ~%18).
  - 2020'deki brüt fazla getirisi M-none'unkinden yüksek (1,66e-3), ama maliyet bunu yiyor.
- **Düzeltme** (2026-12-17, F2 danışması sırasında): bu bölümün ilk sürümü kayıttaki payları portföy düzeyi diye okumuş,
  maliyeti "yılda ~%5,6" yazmıştı. Doğrusu ~%7,5–8.

**Eğriler, M-none:**
- Eğitim Sharpe'ı ilk ~10 iterasyonda düz kalıyor (0,04 → −0,02), sonra 100'e kadar yükseliyor (0,76; 80 → 100 arası
  +0,05).
- 2020 eğrisi önce düşüyor (0,67 → 0,53, iterasyon 10); ~60'tan sonra 0,91–0,96'da yatay.
- Etkin hisse 21,5 → 11,8.
- Tanh öncesi politika std'si 0,12 → 0,02–0,04: keşif koşu sonunda neredeyse kapanıyor.

### 6.4 Koşudan sonra görülen, önceden yazılmış tabloda olmayan gözlem (betimsel; karar değil)

Tablo 2 kararlı bölgeye (iterasyon 51–100) bakar. İlk güncellemeler `diag.jsonl`'da:
- **Ortak başlangıç.** Aynı tohumda M-none ve S-esm aynı başlangıç politikası ve aynı ilk partiyle başlıyor: iterasyon 0
  değerlendirmesi ve avantaj std'si birebir aynı. İki kol arasındaki tek fark, olasılık oranının ajan başına mı yoksa
  30 boyutlu ortak eylemde mi kurulduğu.
- **İterasyon 0, son epoch:**

  | Kol | KL | Kırpma | ESS |
  |---|---|---|---|
  | M-none | 0,02–0,06 | 0,20–0,33 | 0,81–0,95 |
  | S-esm (ortak KL) | 293–359 | 1,00 | ~0,0002 |
  | S-agr | 6,9–29 | 0,99 | 0,0003–0,001 |

  ESS, etkin örneklem oranıdır. Ortak eylemli kollarda ilk güncelleme güven bölgesinin çok dışına çıkıyor. S-esm'in iki
  tohumunda bu iterasyon 1'de de sürüyor (KL 85 ve 96); iterasyon 3'te dört tohumda 0,2–0,5.
- **S-esm'in sonrası.** İterasyon 2 kontrol noktasında devir 0,30 → 0,79, etkin hisse 21,5 → 7,1. Koşu boyunca bu düzeyde
  kalıyor. M-none aynı noktada: 0,38 ve 19,3.
- **S-agr kontrolü.** S-agr aynı sıçramayı gösteriyor, ama eğitim verisine yine güçlü uyuyor. §3'teki kontrol mantığıyla bu
  gözlem S-esm'in uymamasını tek başına açıklamaz. Yalnız S-esm'in kalıcı yüksek devir durumuna geçişiyle zamanda çakışıyor.
  Neden-sonuç kurulmaz.
- **M8'e etkisi.** F1, M8 koşularını birebir ürettiği için gözlem M8'in 2021 S-esm koşuları için de geçerli. M8'e
  dokunulmaz. Sınırlılık beyanına aday not: M8'deki M-none ↔ S-esm farkı, ortak oranlı ilk PPO güncellemesinin davranışıyla
  çakışıyor. Güven bölgesi denetimi olan bir SARL'ın bu farkı kapatıp kapatmadığı açık soru.

### 6.5 Okuma ve F2'ye girdi (aday hipotezler)

- **M-none: B** (ikincil; birincil F0 okumasıyla tutarlı) ve Tablo 3 `secim_yararsiz`. Önceden yazılan F2 etkisi 1.
  kademedir: erken durdurma, düzenlileştirme, çok yıllı/bootstrap seçim, kontrol noktası ortalaması, topluluk. Daha uzun
  eğitim yok. Seçim için tek yıllık argmax yerine son nokta, kontrol noktası ortalaması ya da topluluk.
- **S-esm: C.** Tablo 2 kararlı bölgede sağlıklı. Tablo 4'te bu gözlemle anlamlı sinyal saptanamadı. Önceden yazılan okuma:
  eğitim süreci iyileştirmesinin üst sınırı düşük.
- **Tablo 6 + Tablo 4 + ödül ayrışımı** (betimsel): 2020'ye taşınan, ortalama ağırlık eğilimi. Günlük değişim taşınmıyor ve
  yılda ~%8 maliyet doğuruyor (portföy düzeyi, §6.3). Aday hipotezler:
  - devir denetimi: kısmi uyarlama, işlem yapmama bandı, daha seyrek dengeleme;
  - günlük oynaklığı ortalayan tohum topluluğu ve kontrol noktası ortalaması.
- **§6.4** (betimsel): M9'da SARL karşılaştırma kolu tutulursa, güven bölgesi denetimi (KL ile erken durdurma) adil
  karşılaştırma koşulu adayıdır. MARL kolu için ayrı bir gösterge yok.
- Bunların hiçbiri sonuç değildir. F2 aday listesi ve eleme protokolü danışmayla ayrı yazılır.

## 7. Danışma

**2026-12-17, F1 koşusundan önce, ortak paket** (F0 okuması + bu tasarımın v0.1'i). hakem-rl (sonnet): **Küçük revizyon**
(3 BÜYÜK, 5 KÜÇÜK, 2 öneri). Fable: **"F1 şu değişikliklerle koşulabilir"** (1–5 zorunlu, 6–7 önerilen). İkisi de pencere
sızıntısı görmedi betiklerde; Fable okuma katmanında üç nokta buldu.

| # | Kaynak | Bulgu | Karar |
|---|---|---|---|
| 1 | hakem-rl BÜYÜK, Fable | Eğitim penceresindeki Sharpe artışı "öğrenme" kanıtı değil: amaç ödül, artış maruziyet/yoğunlaşmadan mekanik gelebilir (2021 M-none: etkin hisse 23,8 → 14,6) | Kabul: dil "eğitim verisine uyuyor"; Tablo 6 (1/N + sabit yoğunlaşma ayrışımı) eklendi; F0'a 1/N referansı okuyucuda |
| 2 | hakem-rl BÜYÜK | "Her katta artıyor" M-none 2024–26 C etiketleriyle çelişir; S-agr +3,85 ezber | Kabul: okuma kol ve kat bazında daraltıldı (plan §9.2.2; §9.2.1 danışma öncesi metin olarak kalır) |
| 3 | hakem-rl BÜYÜK, Fable | F1 Tablo 1, F0'ın 2021 okumasının alt kümesi; 4 tohumda kural gevşek | Kabul (Fable'ın yolu): Tablo 1 ikincil, birincil F0 M-none + null 24 tohum. 12 tohuma çıkarma reddedildi (Tablo 1 ikincil olunca dinamik için 4 yeter) |
| 4 | hakem-rl KÜÇÜK | Açıklanan varyans eşiği finansal ödülde ayırt etmez | Kabul: yalnız raporlanır |
| 5 | hakem-rl KÜÇÜK | Ortak eylemde kırpma yapısal yüksek | Kabul: ortak eylemde bayrak yalnız KL/boyut. Boyut başına log-oran kaydı eklenmedi; yerine S-agr kontrolü (Fable) |
| 6 | hakem-rl KÜÇÜK, Fable | Seçim ölçütleri 41 noktada mekanik; asıl karar ölçülmüyor | Kabul: çapraz yarı kazancı birincil, 10 nokta, ≥ 3/4 tohum, rejim notu |
| 7 | hakem-rl KÜÇÜK | Tablo 2 → F2 eşlemesi nedensel | Kabul: "aday hipotez" |
| 8 | hakem-rl KÜÇÜK | 2020 tek yıl, tek rejim | Kabul: sınırlılık; adım ödülü eğriyle yan yana |
| 9 | hakem-rl öneri | Gradyan adımı ve veri üzerinden geçiş kaydı | Kabul: bütçe kaydı |
| 10 | hakem-rl öneri | Eşlik tutmazsa "ilk = M8 başlangıcı" düşer | Kabul: sağlık 2'de yazılı |
| 11 | Fable | Satır A'nın F2 etkisi test yıllarını F2 kararına bağlıyor | Kabul: düzeltildi |
| 12 | Fable | S-agr'ı 2 tohumla Tablo 2 kontrolü olarak ekle | Kabul |
| 13 | Fable | Sağlık 2'ye önceden eşik | Kabul: 0,15 |
| 14 | hakem-rl (Fable karşı) | Bütçe kolu (0,5× / 2× kare) | Ret: kat yılıyla düşüş yalnız 2022+ katlarında görüldü, pencere kuralı; F3 adayı (Fable) |
| 15 | Fable | Okuma katmanında sızıntı: 2022–2026 katlarına dayanan okuma ve eğitimsiz kol farkları F2 gerekçesine ve M9 kol seçimine giremez | Kabul: plan §9.2.2'de ayrıldı (sınırlılık beyanı ↔ M9 tasarım girdisi, yalnız 2021) |

hakem-rl BÜYÜK bulgular düzeltmeden sonra aynı hakemle ikinci okumaya gider (review-panel.md).

**İkinci okuma (2026-12-17, F1 koşusu sürerken; hakem-rl, yeni ajan: ilk bağlam kaybolmuştu).** Karar **Küçük revizyon**;
üç BÜYÜK kapandı, yeni BÜYÜK yok. Pencere sızıntısı görülmedi (okunan satırlar kapsamında). Sonuç dizinine bakmadı.

| # | Bulgu | Karar |
|---|---|---|
| 16 | Tablo 6 sabit portföyü pencerenin kendi ağırlık ortalamasıyla kuruluyor: ileriye bakar, sabit pay şişer | Kabul: §3.1-1 (sınır notu + ileriye bakmayan `val_trainw`) |
| 17 | Sharpe toplanabilir değil; dinamik pay devir maliyetini de taşır | Kabul: §3.1-2 (brüt ayrışım) |
| 18 | Etiket adı "öğreniyor" dil kuralıyla çelişiyor; 2021 hücresinde doğrulama farkı sıfırdan ayırt ediliyor (p 0,002), "ayırt edilemiyor" yalnız katlar boyunca havuz için | Kabul: nötr etiketler (§3.1-3); plan §9.2.2 2021 hücresini ayrı okur |
| 19 | "Aynı yapılandırma" gerekçesini sınayan satır yok | Kabul: `same_config_2021.groups` + `group_difference` (betimsel; yapılandırma tasarım gereği aynı) |
| 20 | Devir hipotezinin kaynağı ve 1/N cümlesi (M8 test yılları) M9'a girmemeli | Kabul: plan §9.2.2'de "yalnız 2021" ve "yalnız beyan" işaretleri |
| 21 | 4 tohumda ≥ 3/4; sağlık 2 tutmazsa ek not | Kabul: §3.1-4, §3.1-5 |
| 22 | `f1_dynamics.py` belge dizesinde karakter bozulması | Koşudan ve arşivden sonra düzeltildi (yalnız belge dizesi, iki karakter). Arşivdeki SHA koşan sürümündür; dosyanın bugünkü SHA'sı farklıdır |
