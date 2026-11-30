# Bölüm 1 — GİRİŞ: taslak (not biçimi)

**Hedef dosya:** `docs/thesis/latex/bolum/ch1.tex` · **Taslak:** Claude, 2026-11-30 · **Dönüştürme:** yazar (bekliyor)
**Biçim ve akış:** [README.md](README.md). Bu notlar teze aynen aktarılmaz; yazar kendi cümleleriyle kurar.

Kılavuz hatırlatmaları:
- Giriş'te numaralı alt başlık yok; yalnız `\underline{...}` ara başlıklar (ch1.tex'te hazır).
- Üçüncü tekil şahıs ("bu çalışmada ... incelenmiştir").
- Ondalık virgül.
- Giriş sonuç rakamı taşımaz. Bulgular Bölüm 4'te. Burada en fazla yön ve kapsam söylenir.

Önerilen uzunluk: 4–6 sayfa. Ara başlık başına 2–4 paragraf.

---

## Problem durumu

**[P1] Amaç:** portföy yönetimi problemini tanımlamak ve klasik yaklaşımın dayanağını vermek.
- iddia: portföy seçimi, beklenen getiri ile varyans arasındaki ödünleşim olarak kuruldu \cite{Markowitz1952}.
- iddia: örneklem dışında, optimize edilmiş portföyler basit eşit ağırlıklı (1/N) portföyü tutarlı biçimde geçemedi \cite{DeMiguel2009}.
  Bu bulgu, bu tezde kural portföylerinin neden her karşılaştırmada yer aldığının gerekçesidir (P8 ile bağla).
- SENİN YORUMUN: BIST gibi oynak, enflasyonu yüksek bir piyasada parametre tahmininin (ortalama, kovaryans) neden ayrıca zor olduğu. 1–2 cümle, kendi gözlemin.
**Terim önerileri:** portföy seçimi, ortalama-varyans çerçevesi, örneklem dışı başarım, eşit ağırlıklı portföy (1/N), tahmin hatası.

**[P2] Amaç:** derin pekiştirmeli öğrenmeyi (DRL) alternatif olarak tanıtmak.
- iddia: DRL'nin finansta kullanımı son yıllarda hızla genişledi; güncel derlemeler \cite{Hambly2023_MF, Pippas2025_CSUR}.
- iddia: açık kaynak çatılar karşılaştırılabilir deney altyapısı sundu \cite{Liu2021_FinRL}.
- iddia: ana referans çalışma, teknik göstergelerden kurulan durum temsiliyle pekiştirmeli öğrenme tabanlı alım-satım önerdi \cite{Ansari2024}.
  [DOĞRULA] Ansari vd.'nin yöntem ayrıntıları (algoritmalar, veri, ödül) tam metinden kontrol edilmeli; taslakta yalnız başlık ve anahtar kelimelere dayanıldı (literature-table satır 162).
- dayanak: bu çalışmanın ilk aşaması Ansari vd. yöntemini BIST-30'a uyarladı (`docs/development/roadmap.md` Faz 1–2).
**Terim önerileri:** model gerektirmeyen (model-free) öğrenme, ajan, durum (gözlem), eylem, ödül, politika (`docs/sozluk.md` → Politika, Ajan).

**[P3] Amaç:** tek ajanlı yaklaşımın sınırlarını söylemek.
- iddia (gerekçe, tasarım argümanı): tek ajan bütün hisseleri tek bir gözlem vektöründe görür ve tek bir eylem vektörüyle karar verir. Hisse sayısı arttıkça gözlem ve eylem boyutu büyür (`docs/thesis/vision-and-scope.md` §1.2).
- [DOĞRULA] "BIST-30 için gözlem boyutu ~800" sayısı vision §1.2'de var ama ölçüm dosyası yok. Ya tek ajan ortamından ölçülür (`env/trading_env.py` gözlem boyutu, 30 hisse) ya da cümleden çıkarılır.
- dayanak (karşılaştırma için): çok ajanlı ortamda ajan başına gözlem boyutu 44 (`docs/development/phase-10-m2-design.md` §9 tablo satırı 1, `measurements/phase10-m2/obs_health.json`).
- SENİN YORUMUN: tek bir politikanın banka hissesi ile sanayi hissesine aynı kuralı uygulamasının neden sorun olabileceği (vision §1.2 madde 2'deki "heterojen rol" fikri, kendi örneğinle).
**Terim önerileri:** ölçeklenme, boyut laneti (dikkat: mecaz; gerekirse "boyutun hızla büyümesi"), heterojenlik, ortak politika.

**[P4] Amaç:** çok ajanlı pekiştirmeli öğrenmeyi (MARL) ve iletişimi gerekçelendirmek.
- iddia: portföy yönetiminde her varlığı ya da varlık grubunu bir ajan olarak modelleyen çok ajanlı sistemler önerildi \cite{Lee2020_MAPS, Zhang2025_GAT}.
- iddia: MARL'da işbirlikçi görevler için PPO'nun çok ajanlı biçimi (MAPPO) güçlü bir taban olarak raporlandı \cite{Yu2022_MAPPO}.
- iddia: ajanlar arası öğrenilmiş iletişim finansta emir yürütme probleminde çalışıldı \cite{Fang2023}. Graf yapısı üzerinden dikkat mekanizması GAT ile tanımlandı \cite{Velickovic2018_GAT}.
- [DOĞRULA] Hung & Huang (2026) \cite{Hung2026_SelfAttn} tam metni okunmadı; yalnız başlık düzeyinde anılabilir ("öz-dikkatli MARL ile çok hisseli portföy").
- SENİN YORUMUN: piyasanın kendisinin çok katılımcılı bir sistem olması fikri (vision §1.3). Bunu benzetme olarak mı, gerekçe olarak mı kullanacağın senin kararın. Benzetme olarak kullanmak daha güvenli.
**Terim önerileri:** çok ajanlı pekiştirmeli öğrenme, merkezi eğitim–merkezi olmayan yürütme (CTDE), parametre paylaşımı, öğrenilmiş iletişim, dikkat mekanizması (`docs/sozluk.md` → Çok ajanlı öğrenme).

**[P5] Amaç:** BIST bağlamını ve boşluğu kısaca anmak (ayrıntı Bölüm 2).
- iddia: BIST'te tek ajanlı DRL ile portföy optimizasyonu çalışmaları var \cite{Candar2022_Thesis, Beyhan2026_EPFAD}.
- iddia (dar ifade, vision §2.5 G4): erişilebilen literatürde BIST-30'da çok ajanlı DRL uygulamasına rastlanmadı.
  Tarama kapsamı yazılmalı: seçilmiş kaynakça, Ekim 2026 (`docs/thesis/literature-table.md`).
  **"İlk" denmez.** YÖK Ulusal Tez Merkezi taraması yapılmadı (vision §2.5 G4 satırı).
- [KARAR] YÖK taraması tezden önce yapılacak mı? Yapılırsa bu cümle tarih ve kapsamla güçlenir.
**Terim önerileri:** gelişmekte olan piyasa, bildiğimiz kadarıyla, erişilebilen literatürde.

---

## Araştırmanın amacı ve soruları

**[P6] Amaç:** genel amacı tek cümlede vermek.
- dayanak: vision §1.4 ana sorusu (orijinal ifade): "… tahmin destekli iletişimin bulunduğu çok ajanlı çerçeve, tek ajanlı alternatiflere göre (i) risk ayarlı getiri, (ii) rejim uyumu, (iii) yorumlanabilirlik açılarından ne düzeyde üstünlük sağlar?"
- [KARAR — K-Y4, `docs/thesis/publication-plan.md` §6] Soruların M8 sonrası yeniden çerçevelenmesi açık karar. Orijinal ifade "üstünlük" varsayıyor ve iki soruyu (rejim, tahmin sinyali) M8 sınamadı. Önerim: soruları sınanan karşıtlıklara göre dar ve yönsüz yazmak (aşağıda).

**[P7] Amaç:** alt soruları sınanan biçimiyle listelemek. Öneri (KARAR bekliyor):
- AS1 (öğrenme yapısı): Aynı gözlem, eylem, ağ mimarisi, maliyet ve tohumlarla eğitilen çok ajanlı politika (MAPPO), tek ajanlı politikadan farklı bir maliyet sonrası risk ayarlı getiri üretir mi?
  - dayanak: M8 H1 ve H2 (`docs/development/phase-10-m8-design.md` §6.1, §7.2).
  - Kol adları teze açık adlarıyla girer: "iletişimsiz paylaşımlı MAPPO", "aynı mimarili tek ajan", "ağırlık çıktılı tek ajan". Kod adları (M-none, S-esm, S-agr) teze girmez.
- AS2 (iletişim): Graf maskeli dikkatle iletişim kuran ajanlar, aynı parametre sayısında iletişim kurmayan kontrol koluna göre farklı sonuç verir mi?
  - dayanak: M8 H3 (§7.2); M4 pilotları (`phase-10-m4-design.md` §3.7, §6.4) yalnız ön çalışma.
- AS3 (tahmin sinyali): Topluluk tahmin modelinin sinyali gözleme ya da ajanlar arası mesaja eklendiğinde fark oluşur mu?
  - dayanak: M5 gerçek sinyal kolları (`phase-10-m5-design.md` §5.10), pilot düzeyinde.
- AS4 (ileri veri): Bulgular, politikalar dondurulduktan sonraki en az 126 işlem gününde korunuyor mu?
  - dayanak: Faz 11 (`docs/development/phase-11-integration-plan.md` §0 madde 1). İleri veri penceresi 2026-11-23'te açıldı; okuma yaklaşık Haziran 2027.
- [KARAR] Rejim sorusu (vision AQ3): M6/M7'de tanı ve pilot yapıldı, M8'de rejime koşullu okuma yok (vision §2.5 G5 alt notu). Seçenekler: kapsam dışı ya da betimsel alt soru. Önerim: betimsel ve "ileride" olarak işaretlemek.
- SENİN YORUMUN: soruları neden "üstün mü" değil "farklı mı" diye kurduğun. Ön kayıtlı, iki yönlü test. Bu bir yöntem tercihi ve savunmada sorulur.
**Terim önerileri:** ön kayıt, iki yönlü sınama, karşıtlık, maliyet sonrası Sharpe oranı, kural portföyü.

---

## Araştırmanın önemi

**[P8] Amaç:** katkıları dar ve savunulabilir biçimde söylemek. Kaynak: vision §2.5 "savunulabilir dar ifade" sütunu. İfadeler değiştirilmeden anlamı korunur.
- G1 (iletişim karşılaştırması): BIST-30 portföy yönetiminde graf maskeli dikkat ile mimari-eş öz-dikkat iletişiminin, iletişimsiz bir kolla birlikte; eşit bütçe, 12 tohum × 6 yıllık ileri yürüyen bölme ve ön kayıtlı eşli testle karşılaştırılması.
  Giriş'te sonuç verilmez; "Bölüm 4'te raporlanmıştır" denir.
- G4 (BIST): BIST-30'da çok ajanlı bir uygulama ("ilk" denmez; P5).
- Yöntemsel katkı: ön kayıt, tohum protokolü ve kural portföyleriyle karşılaştırma \cite{Henderson2018_Matters, Agarwal2021_Precipice, DeMiguel2009}.
  - dayanak: M8 ön kaydı, etiket `m8-prereg-v1` (`phase-10-m8-design.md` §6).
  - dayanak: 432 koşu, 6 kol × 12 tohum × 6 kat (§7.1; `measurements/phase10-m8/m8_reading.json` → `checks`).
- G2, G3, G5: bu tezde sınanmadı ya da pilot düzeyinde kaldı (vision §2.5 M8 kanıtı alt notu). Giriş'te katkı olarak sunulmaz.
- SENİN YORUMUN: bu çalışmanın asıl değerinin "yeni bir model" değil "dikkatli bir karşılaştırma" olduğunu nasıl çerçevelediğin. Olumsuz ya da sıfır bulguların neden değerli olduğu da buraya girer.
**Terim önerileri:** yeniden üretilebilirlik, ön kayıt, eşit hesaplama bütçesi, olumsuz bulgu, karşılaştırmalı değerlendirme.

---

## Sınırlılıklar

**[P9] Amaç:** veri, dönem ve evren sınırları.
- dayanak: günlük veri; yalnız uzun pozisyon (açığa satış yok); türev yok; canlı para yok (vision §4.2).
- dayanak: test yılları 2021–2026, altı yıllık ileri yürüyen bölme; işlem maliyeti gidiş-dönüş 20 baz puan (`phase-10-m8-design.md` §7.2, §7.4).
- dayanak (ZORUNLU beyan): evren dondurulmuş bir 30 hisselik liste. Tarihsel BIST-30 üyeliği değil; 6 hissesi bugün XU030'da değil. Evren sonradan seçildi.
  Bu yüzden mutlak performans iddiası yapılmaz, yalnız aynı evrende göreli karşılaştırma yapılır (`phase-10-m2-design.md` §2.5 ve §9 #12: "Bu beyan tez metnine de girer").
  Hayatta kalma yanlılığı \cite{Brown1992_Survivorship}.
- dayanak: çıkarım 6 yıla ve tek bir piyasa yoluna koşullu; nominal TL; 2022–2026 pencereleri araştırmacıya önceden açıktı (`phase-10-m8-design.md` §7.4 "Kapsam").

**[P10] Amaç:** yöntemsel sınırlar.
- dayanak: tek ajanlı kollar MAPPO'ya göre ayarlanmış hiperparametrelerle eğitildi; tek ajana göre ayrıca ayarlanmış kol yok (`phase-10-m8-design.md` §7.3 a, §6.1 yorum sınırı).
- dayanak: eşler bağımsız değil, 12 tohum kümesi; birincil okuma kümeli güven aralığıyla (§7.4 "Bağımlılık", §7.5).
- dayanak: 20 baz puanda öğrenen kolların hiçbiri basit kural portföylerini (1/N, al-tut, min-varyans, HRP) 6 kat ortalamasında geçmedi (§7.3 b, §7.4). Bu Giriş'te sonuç olarak değil, "karşılaştırmanın kapsamı" olarak anılır: M8, "çok ajanlı öğrenme basit kurallardan iyi mi" sorusunu yanıtlamaz.
- dayanak: sızıntı. **"Sızıntı yok" denmez.** Bilinen açıklar ve kapatılma durumu `docs/development/roadmap.md` → "Bilinen Metodolojik Açıklar" ve `docs/thesis/CLAUDE.md` (Akademik geçerlilik maddesi).
  [DOĞRULA] M8 veri hattında bu açıklardan hangilerinin etkin olduğu tek tek yazılmalı. Opt-in olanlar (ICEEMDAN, statik temel oranlar) M8'de kullanılmadıysa bu belirtilir; kanıt `marl/CLAUDE.md` ya da M2 tasarımı gözlem tanımı.
- dayanak: Faz 9 öncesi tek ajanlı sonuçlar yalnız "ön sonuç / sınırlılık" olarak anılabilir (`docs/thesis/CLAUDE.md`, "RL sonuçları henüz tez sayısı değil").
- SENİN YORUMUN: bu sınırların hangisinin sonucu en çok etkileyebileceğini düşündüğün. Bir paragraf; savunmada kesin sorulur.
**Terim önerileri:** hayatta kalma yanlılığı, sonradan seçilmiş evren, göreli karşılaştırma, ön sonuç, iç geçerlilik / dış geçerlilik.

---

## Tanımlar

**[P11] Amaç:** tezde özel anlamıyla kullanılan terimler. Her biri 1–2 cümle, kendi cümlelerinle.
Kaynak: `docs/sozluk.md` (üretilir: `dashboard/content/glossary.yaml`).
Kısaltmalar ayrıca `bolum/sembollervekisaltmalar.tex`'te.
- Ajan; Politika; Çok ajanlı pekiştirmeli öğrenme (MARL); MAPPO; CTDE.
- İletişim kanalı / mesaj; graf maskeli dikkat (GAT).
- Kol (deney koşulu); tohum; kat (ileri yürüyen bölmenin bir yılı).
- Ön kayıt: sonuçtan önce dondurulan karar kuralı (etiket `m8-prereg-v1`).
- Kural portföyü: 1/N, al-tut, minimum varyans, HRP.
- Devir: günlük toplam ağırlık değişimi.
- Maliyet sonrası fazla getiri Sharpe oranı: risksiz faiz üstü, 20 baz puan maliyet sonrası.
- [DOĞRULA] Risksiz faiz serisinin tanımı Yöntem'den alınır (`evaluation/CLAUDE.md`, A8).
**Terim önerileri:** sözlükteki "sade" tanımı başlangıç olarak kullan, teknik tanımı Yöntem'e bırak.

---

## Tezin düzeni

**[P12] Amaç:** bölümleri birer cümleyle tanıtmak (`docs/thesis/CLAUDE.md` "İlk dönem kapsamı").
- Bölüm 2: kavramsal çerçeve ve literatür (DRL temelleri, portföyde DRL, tahmin destekli RL, MARL ve iletişim, BIST, değerlendirme yöntemleri, boşluklar).
- Bölüm 3: yöntem (veri ve evren, tahmin hattı, tek ve çok ajanlı ortam, ödül, değerlendirme protokolü ve ön kayıt).
- Bölüm 4: yapılan çalışmalar ve ön bulgular (replikasyon, araştırma geçerliliği düzeltmeleri, MARL kapıları M3–M8).
- Bölüm 5: ara değerlendirme ve kalan çalışma planı (ileri veri testi, makaleler).
- [KARAR] Bu bir ilk dönem raporu mu, nihai tez mi? Bölüm 5'in adı ve bu paragrafın zaman kipi buna bağlı.

---

## Yazara kontrol listesi (dönüştürmeden sonra)

- [ ] Her paragraf kendi cümlelerinle; taslaktan kopya cümle yok (`python scripts/thesis/ozgunluk.py ch1 --spans` → TASLAK uyarısı olmamalı).
- [ ] Bütün "SENİN YORUMUN" alanları dolduruldu.
- [ ] [DOĞRULA] maddeleri ya bağlandı ya da cümle çıkarıldı.
- [ ] [KARAR] maddeleri verildi (K-Y4 soru ifadesi, rejim sorusu, YÖK taraması, rapor türü).
- [ ] `\yazilacak` kalmadı.
- [ ] `docs/thesis/yz-kullanim-kaydi.md` → Giriş satırına dönüştürme tarihi yazıldı.
