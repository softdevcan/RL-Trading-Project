# Faz 12 F1/F1b — Eğitim dinamiği teşhisi: tasarım ve önceden yazılan karar tablosu

**Durum:** v0.1 (2026-12-17) · F1 koşusundan ÖNCE yazıldı · üst belge [phase-12-plan.md](phase-12-plan.md) §4 F1, F1b ·
hakem-rl ve Fable danışması §7'de

## 0. Soru ve pencere kuralı

M8 politikaları öğrenmiyor mu, yoksa öğrenip genellemiyor mu? Öğrenmiyorlarsa neden: optimizasyon mu, eleştirmen mi, eylem
doygunluğu mu, gözlemde sinyal yokluğu mu? Bu teşhis, M9'un eğitim sürecinde neyin değişeceğini (F2) belirler.

Pencere kuralı (plan §4 F): yalnız **2021 katı** kullanılır. Eğitim penceresi 2013-08-27..2019-12-31, doğrulama yılı 2020.
Test yılı 2021 okunmaz. Betikler başka katı reddeder (`f1_lib.fold_rows` → `f0_lib.window_rows` bekçisi).

## 1. Ne koşulur

| | |
|---|---|
| Kollar | M-none (MARL, paylaşımlı MLP), S-esm (SARL, satır paylaşımlı eş mimari) |
| Tohumlar | 201–204 (M8 ana tohumları; F1 koşusu aynı tohumla M8 koşusunu yeniden üretmeye çalışır) |
| Yapılandırma | M8 kat koşusunun aynısı: `panel_m8`, 600 bin kare, 6000 kare/parti, 10 epoch, bölünmemiş mini parti, lr 5e-4, 20 bps, α 0,25, toplu ortam, GPU eğitim |
| Fark | 40 kontrol noktası (M8'in 10 noktası bu ızgaranın alt kümesi) + iterasyon 0 (eğitimsiz) ve pasif tanı geri çağırması (RNG kullanmaz) |
| Sağlık denetimi | Aynı tohumda M8'in 10 kontrol noktasının `params_sha`'sı ve son politika özeti yeniden üretilir mi (`m8_parity`). Eşleşirse F1 eğrileri M8'in kendi koşularını anlatır. Eşleşmezse (GPU belirlenimciliği) eğriler yine geçerlidir ama "aynı koşu" denmez |
| Sağlık denetimi 2 (F0 görüldükten sonra eklendi, karar tablosunu değiştirmez) | F0'ın "ilk" noktası M8'in gerçek başlangıç ağırlıkları değil: F0 politikayı CPU'da kuruyor, M8 `--train-device cuda` ile kurulmuştu ve BenchMARL modeli eğitim aygıtında başlatıyor; aynı tohumda ağırlıklar farklı (2021 M-none s201: CPU `93af4552…`, CUDA `24f7bbcb…`; `n_envs` 1 ya da 10 fark etmiyor). F1'in iterasyon 0'ı CUDA'da kurulur; `m8_parity` tutarsa M8'in gerçek başlangıcıdır. Aynı 8 politikada F0'ın CPU çekilişiyle F1'in iterasyon 0'ının eğitim ve doğrulama Sharpe'ı karşılaştırılır: fark, F0'daki "son − ilk" farklarının yanında küçükse F0 okuması başlatma çekilişine duyarsızdır |
| Betikler | `scripts/marl/run_f1.py` (tek komut, kaldığı yerden), `f1_dynamics.py`, `f1_lib.py`, `f1_probe.py` |

## 2. Ne kaydedilir

- **İterasyon başına** (`diag.jsonl`, 100 satır): yaklaşık KL ve kırpma oranı (ilk/son epoch ve ortalama), entropi, ESS,
  kayıplar, politika ve eleştirmen gradyan normu, açıklanan varyans (ilk epoch; toplama anındaki değer tahmini),
  tanh öncesi std (`scale`), eylem doygunluğu (|a| > 0,95 B, B = 5 + ln N), adım ödülü ortalaması ve std'si.
- **Kontrol noktası başına** (41 nokta, eğitim ve doğrulama penceresinde deterministik tek geçiş): 20 bps ve maliyetsiz
  fazla getiri Sharpe'ı, devir, etkin hisse sayısı, 1/N'e uzaklık, nakit, ödül ayrışımı (brüt fazla getiri payı, maliyet
  payı, α terimi), deterministik doygunluk. Doğrulama günlük serisi seçim gürültüsü için saklanır.

## 3. Önceden yazılan karar tablosu

Ölçüt: (son − ilk) 20 bps Sharpe, tohum başına eşli fark (`f0_lib.paired`). **Artış:** ortalama > 0,3 VE ortalama > 2 SE VE
tohumların en az %75'i pozitif. **Düşüş:** simetrik. Gerisi **düz**. Eşik 0,3, M8 güç beyanındaki en küçük saptanabilir etkinin
(~0,25) yukarı yuvarlanmışıdır. Kural `f1_lib.classify`'da koddur.

**Tablo 1: öğrenme × genelleme** (kol başına)

| Satır | Eğitim penceresi | Doğrulama 2020 | Okuma | F2'ye etkisi |
|---|---|---|---|---|
| A | artış | artış | Öğreniyor ve 2020'ye taşıyor | R1 ile gerilim: neden diğer yıllarda taşımadığı F0 kat tablosuyla okunur; 1. kademe (seçim, topluluk) öncelikli |
| B | artış | düz ya da düşüş | **Öğreniyor, genellemiyor** (aşırı uyum ya da durağan olmama) | 1. kademe: erken durdurma, düzenlileştirme, çok yıllı/bootstrap seçim, kontrol noktası ortalaması, topluluk. Daha uzun eğitim yok |
| C | düz | herhangi | **Öğrenmiyor** | Tablo 2'ye bakılır: optimizasyon, eleştirmen, doygunluk; hepsi sağlıklıysa Tablo 4 (sinyal) |
| D | düşüş | herhangi | Eğitim, ölçülen Sharpe'ı düşürüyor: ödül ile ölçüt uyumsuz (α terimi, maliyet, ödül ölçeği) | Ödül ayrışımı okunur; 2. kademe (ödül) adayı |

**Tablo 2: optimizasyon bayrakları** (iterasyon 51–100 medyanı; `f1_lib.optimization_flags`)

| Bayrak | Eşik | Okuma |
|---|---|---|
| adım küçük | KL/boyut < 1e-3 VE kırpma < 0,02 | Güncelleme etkisiz; lr ya da epoch artışı adayı |
| adım büyük | KL/boyut > 0,05 YA DA kırpma > 0,3 | Politika her iterasyonda fazla değişiyor; mini parti, KL ile erken durdurma, lr düşürme adayı |
| eleştirmen zayıf | açıklanan varyans < 0,1 | Avantaj tahmini gürültü; değer normalizasyonu, eleştirmen lr'si adayı |
| doygun | toplanan olasılıklı eylemlerde \|a\| > 0,95 B oranı > 0,5 (parametrizasyon varsayımı yok; eğri ayrıca deterministik oranı verir) | Eylem sınırda; eylem biçimi (2. kademe) adayı |
| gradyan sıçraması | gradyan normu > 10 × medyan olan iterasyon sayısı | Bilgi amaçlı |

KL, olasılık oranının kurulduğu eylem boyutuna bölünür: M-none'da ajan başına 1, S-esm'de ortak eylem N = 30. Kırpma oranı
bölünmez, çünkü kırpmanın kendisi ortak orana uygulanır.

**Tablo 3: seçim gürültüsü** (F1b-1; doğrulama 2020 günlük serisi, 41 nokta ve M8'in 10 noktalık ızgarası ayrı)

| Ölçüt | Eşik | Okuma |
|---|---|---|
| Yarıya bölünmüş Spearman (2020 1. yarı vs 2. yarı) | < 0,3 | Kontrol noktası sıralaması yarılar arasında tutarsız: seçim çoğunlukla gürültü |
| Blok bootstrap (blok 10 gün, 2000 tekrar): gözlenen en iyinin seçilme olasılığı | < 0,3 | Aynı |
| Etkin seçenek sayısı (2^entropi) | > ızgaranın yarısı | Aynı |

İkisi birden gürültü derse F2'de tek yıllık argmax seçimi yerine çok yıllı ya da topluluk seçimi aday olur.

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

## 6. Sonuçlar

(F1 koşusundan sonra doldurulur.)

## 7. Danışma

(hakem-rl ve Fable.)
