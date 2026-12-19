# Faz 12 F7 — Çok ufuklu sinyal kapısı: tasarım ve önceden yazılan okuma

**Durum:** v1.1 (2026-12-19) · **okundu: SİNYAL SAPTANMADI (§7)** · kural okumadan önce donduruldu (v1.0, 5b564dd) · kullanıcı onayı: 2026-12-19 (K-F12-16) · Fable
denetimi: "şu değişiklikle okunabilir", işlendi (§8) · üst belge:
[phase-12-plan.md](phase-12-plan.md) §4 F · M9'a dokunmaz (ön kayıt v1.0 donuk)

## 0. Soru

Yeni bir RL nesli eğitmeden önce: günlük fiyat verisinden kurulan özellikler, **5 ya da 20 işlem günlük** ufukta hangi
hissenin ötekilerden iyi gideceğini maliyeti karşılayacak kadar öngörüyor mu?

- **Neden şimdi:** M8'de hiçbir öğrenen kol basit kuralları geçmedi; maliyetsiz durumda en iyisi 1/N düzeyinde kaldı
  ([M8](phase-10-m8-design.md) §7.3b). F1b sondası politikanın gördüğü 11 özellikle **ertesi gün** için anlamlı sinyal
  saptamadı ([F1](phase-12-f1-design.md) §6). Daha uzun ufuk ve daha yavaş özellikler hiç sınanmadı.
- **Neden denetimli model:** aynı veriden doğrudan en küçük karelerle çıkarılamayan bir sinyali RL'nin bulması beklenmez;
  RL aynı işi daha gürültülü bir hedefle yapar. Geçmesi yeni nesil için gerekli koşuldur, yeterli değildir.

## 1. Pencere ve beyan

- Veri **2020-12-31'de kesilir**; sonrası belleğe alınmaz. 2021–2026 bu okumada kullanılmaz (plan §4 F pencere kuralı).
- **Yürüyen pencere:** 2016, 2017, 2018, 2019 ve 2020'nin her yılı, yalnız ondan önceki yıllarla uydurulan modelle sınanır.
  Hedefi sınama yılına taşan satırlar uydurmadan atılır. Tek yıl yerine beş yıl kullanılır, çünkü 20 günlük ufukta bir yılda
  yalnız ~12 örtüşmeyen gözlem vardır.
- **Bu pencere görülmüş bir penceredir.** Bu belge yazılmadan önce görülenler:
  - F1b sondası 1 günlük hedefle 2019 ve 2020'yi okudu.
  - Fable incelemesi (2026-12-19) yedi ham özelliğin 1, 5, 20 ve 60 günlük kesitsel ilişkisine ≤ 2018, 2019 ve 2020'de
    baktı (28 hücre). Bildirdiği: yalnız 5 günlük tersine dönüş üç dönemde aynı işaretli (IC −0,05 / −0,07 / −0,04),
    momentumun işareti 2019'da dönüyor. Bu özellikler aşağıdaki kümede de var.
  - Yön: görülmüşlük "geçti" sonucunu kolaylaştırır. Bu yüzden **"geçti" kanıt değildir**, yalnız sonraki adımı açar.
- **Evren hayatta kalan evrendir** (bugünkü 30 hisse). Bu da momentum benzeri sinyalleri şişirebilir; yön yine "geçti"
  lehinedir.

## 2. Ölçüm

`scripts/marl/f7_signal_gate.py`; ekran kartı ve RL eğitimi yok.

- **Özellikler (15, sabit):** politikanın gördüğü 11 özellik (`marl-obs-v1`) + momentum 120 ve 250 gün (son 20 gün hariç),
  120 günlük oynaklık, 120 günlük beta (eşit ağırlıklı piyasaya göre). Normalizasyon yalnız uydurma satırlarından. Geçmişi
  yetmeyen yavaş özellik 0 (nötr) sayılır.
- **Hedef:** karar t kapanışında, işlem t+1 açılışında; `log Of[t+1+h] / Of[t+1]`, günün kesitsel ortalamasından fark.
  h = 5 ve 20.
- **Model:** ridge (α = 1; F1b ile aynı). Karar yalnız ridge'e bakar.
- **İlişki ölçüsü (IC):** günün hisseleri arasında tahmin ile gerçekleşenin Spearman ilişkisi; beş yılın ortalaması. Örtüşen
  hedefler için HAC standart hatası (Bartlett, gecikme 2h).
- **Ekonomik ölçü:** tahmine göre en üst beşte bir (30 hissede 6), eşit ağırlık, h günde bir dengeleme. Kıyas **aynı takvimle**
  dengelenen 1/N'dir; seyrek dengelemenin mekanik maliyet kazancı böylece farka girmez. İkisi de var olan defter çekirdeğiyle
  (20 bps gidiş-dönüş) koşar ve h başlangıç gününün ortalaması alınır.

## 3. Önceden yazılan karar kuralı

Her ufuk için üç koşul:

| | Koşul | Eşik |
|---|---|---|
| i | Ortalama IC'nin t değeri | ≥ 2,371 (h = 5), ≥ 2,326 (h = 20) |
| ii | IC'nin pozitif olduğu yıl sayısı | 5 yılda en az 4 |
| iii | Üst beşte bir − 1/N, 20 bps sonrası Sharpe farkı | ≥ 0,20 |

- **(i) eşiği** gerçek sonuca bakılmadan ayarlandı: hisse etiketleri 2.000 kez karıştırıldı, yanlış alarmın %2,5'i geçtiği
  nokta alındı. Olağan 1,96 eşiği bu yapıda %6,0 (h = 5) ve %4,5 (h = 20) yanlış alarm veriyordu.
  - Karıştırılmış veride ortalama IC tam sıfır değil, hafif pozitif (0,002–0,003). Kalıcı özellikler (beta, oynaklık,
    momentum) hisse kimliği gibi davranır ve karıştırılmış hissenin kalıcı getiri farkını öğrenir (Fable denetimi: bu fark
    hedeften çıkarılınca ortalama eksiye döner). Karıştırma bu kanalı koruduğu için eşik onu zaten içerir.
- **(iii) eşiği** kanıtlanabilirlikten gelir: M8'in tohum kümeli çıkarımında ~0,2 Sharpe'ın altındaki farklar zaten
  gösterilemiyor ([M8](phase-10-m8-design.md) §7.5).

| Etiket | Koşul | Sonrası |
|---|---|---|
| **GEÇTİ** | bir ufukta üçü birden | O ufukta seyrek kararlı yeni nesil için tasarım belgesi yazılır; hakem okur, kullanıcı karar verir. Eğitim kendiliğinden başlamaz |
| **SİNYAL VAR, EKONOMİK DEĞERİ GÖSTERİLEMEDİ** | bir ufukta i ve ii var, hiçbirinde üçü birden yok | Bu veri ve bu özelliklerle yeni RL nesli eğitilmez |
| **SİNYAL SAPTANMADI** | hiçbir ufukta i ve ii birlikte yok | Aynı |

Son iki etikette M9 ileri testi ve üründeki yeri değişmez. Yeni nesil ancak yeni bir bilgi kaynağıyla (günlük fiyat dışı
veri) ya da başka bir soruyla gündeme gelir; bu ayrı bir karardır.

## 4. Testin gücü (okumadan önce ölçüldü)

[calibration.json](measurements/phase12-f7/calibration.json). Karıştırılmış etiketli veriye, özelliklerin rastgele bir
bileşimi olarak bilinen büyüklükte sinyal ekildi (406 tekrar). Yanlış alarm (i ve ii birlikte): iki ufukta da %2,4.
**"Yakalama" yalnız i ve ii'nin gücüdür**, "geçti"nin değil.

| Ekilen sinyalin gerçek IC'si | h = 5: yakalama | h = 5: modelin yıllık net kazancı | h = 20: yakalama | h = 20: yıllık net kazanç |
|---|---|---|---|---|
| 0,02 | %10 | −%1,5 | %5 | %0,3 |
| 0,03 | %31 | %0,4 | %7 | %1,0 |
| 0,04 | %60 | %2,8 | %12 | %1,9 |
| 0,06 | %98 | %8,0 | %34 | %4,0 |

0,2 Sharpe, bu dönemdeki piyasa oynaklığıyla (%22,5) yılda ~%4,5 net kazanç demektir.
- **h = 5:** bu büyüklükte bir sinyal (IC ~0,05) kabaca %70–75 olasılıkla yakalanır. "Saptanmadı" burada bilgi taşır.
- **h = 20:** aynı büyüklük yalnız ~%35 olasılıkla yakalanır. "Saptanmadı" burada "sinyal yok" demek değildir; "bu kadar
  veriyle gösterilemiyor" demektir. Karar yine de aynıdır: beş yılda doğrudan ölçülemeyen bir sinyal RL'ye öğretilemez ve bir
  yıllık ileri testte de doğrulanamaz.
- **Koşul iii gürültülüdür.** Sinyalsiz (karıştırılmış) seçimlerin defterdeki Sharpe farkı: h = 5'te ortalama −0,14, standart
  sapma 0,22 (140 tekrar); h = 20'de 0,01 ve 0,20 (70 tekrar). 0,20 eşiği yaklaşık bir standart sapmadır. Gerçek farkı tam
  0,20 olan bir sinyal iii'yi kabaca yarı yarıya geçer (çıkarım, ölçülmedi). Bu yüzden orta etiket "maliyeti
  karşılamıyor" değil, "ekonomik değeri gösterilemedi" der.
- Yıllık kazanç sütunları hızlı bir yaklaşımdır (defter değil); yalnız ölçeği gösterir.

## 5. Betimsel (karara girmez)

1 günlük ufuk; yalnız 11 özellikle ridge; doğrusal olmayan model (HGB, 200 iterasyon, tohum 0); maliyetsiz fark; yıl yıl
değerler; aynı dönemde 1/N, al-tut, min-varyans ve HRP'nin Sharpe'ı; ridge katsayıları.

## 6. Okuma kuralları

- Gerçek okuma **bir kez** yapılır; betik çıktı dosyası varsa durur, kalibrasyondan sonra değişmişse koşmaz.
- Okumadan sonra ufuk, özellik, model ya da eşik değiştirilip yeniden denenmez. Yeni bir deneme yeni belge ister ve bu pencereyi
  bir kez daha kullanmış olduğunu beyan eder.
- Yazım: "sinyal yok" denmez, "saptanmadı" denir ve §4'teki güç yanında verilir.

## 7. Sonuç

[reading.json](measurements/phase12-f7/reading.json); okuma 2026-12-19, v1.0 commit'inden (5b564dd) sonra, bir kez.

### 7.1 Karar: SİNYAL SAPTANMADI

| | h = 5 | h = 20 | Eşik |
|---|---|---|---|
| Ortalama IC (HAC standart hata) | 0,020 (0,014) | 0,015 (0,033) | |
| i: t değeri | 1,42 | 0,45 | 2,371 / 2,326 |
| ii: pozitif yıl | 4 / 5 | 3 / 5 | 4 |
| iii: 20 bps sonrası Sharpe farkı | +0,12 | +0,11 | +0,20 |

- h = 5'te yalnız ii sağlandı, h = 20'de hiçbiri. Önceden yazılan sonuç geçerlidir: **bu veri ve bu özelliklerle yeni RL nesli
  eğitilmez.** M9 ileri testi ve üründeki yeri değişmez.
- "Sinyal yok" denmez. h = 5'te IC'nin %95 aralığı kabaca −0,01 ile 0,05 arasıdır; ekonomik eşiğin karşılığı olan büyüklük bu
  aralığın içindedir. h = 20'de testin gücü zaten düşüktü (§4).
- Sharpe farkları pozitif ama sinyalsiz seçimlerin yayılımı içinde (§4: sd 0,20–0,22); iki ufukta da fark 2020'de eksiye
  dönüyor.

### 7.2 Betimsel: ertesi gün için sinyal var, maliyet onu yiyor

| | IC | t | pozitif yıl | Sharpe farkı, maliyetsiz | 20 bps sonrası |
|---|---|---|---|---|---|
| h = 1, 15 özellik | 0,029 | 4,46 | 5 / 5 | +0,48 | −0,36 |
| h = 1, yalnız 11 özellik | 0,032 | 5,10 | 5 / 5 | | |

- F1b sondası tek yılda (2019) t = 1,65 bulmuş ve "bu gözlemle anlamlı kesitsel sinyal saptanamadı" demişti. Beş yıllık
  yürüyen pencerede aynı 11 özellik ertesi gün için sıfırdan ayrışıyor. **O okuma bu bulguyla düzeltilir:** ertesi gün için
  küçük bir sinyal var; ama onu her gün yeniden dengeleyerek kullanmak 20 bps maliyette 1/N'den kötü.
- Bu satır önceden betimsel ilan edildi; kapıyı geçirmez ve h = 1 için eşik ayarlanmadı. Evren hayatta kalan evrendir ve
  pencere görülmüştür (§1).
- Yavaş özellikler (momentum, oynaklık, beta) hiçbir ufukta ilişkiyi artırmadı (11 özellikle h = 5: 0,017, t 1,70; h = 20:
  0,018, t 1,08). Doğrusal olmayan model daha zayıf (h = 5: 0,008; h = 20: 0,010).
- Aynı dönemde 20 bps sonrası Sharpe: 1/N 0,59, HRP 0,67, min-varyans 0,73, al-tut 0,77; h = 5 üst beşte bir 0,70.

### 7.3 Bundan sonrası

- Yeni RL nesli için ön koşul sağlanmadı; GPU harcanmaz.
- Açık kalan tek gerçek soru, ertesi gün sinyalinin **çok daha az işlemle** (ör. kademeli uyum) maliyeti karşılayıp
  karşılayamayacağıdır. Bu, RL gerektirmeyen ayrı bir denemedir; yapılırsa yeni bir belge, önceden yazılmış kural ve bu
  pencerenin yeniden kullanıldığının beyanı gerekir (§6). Planda yoktur.

## 8. Fable denetimi (okumadan önce, 2026-12-19)

"Şu değişiklikle okunabilir." Geleceğe bakma, bölme ya da zamanlama hatası bulmadı; boş dağılımı geçerli buldu. İstediği üç
değişiklik yapıldı: okumadan önce commit, koşul iii'nin boş dağılımı (§4; kalibrasyona eklendi ve aynı sayılar çıktı), orta
etiketin adı. Not ettiği iki küçük şey değiştirilmedi: 1/N seçimi geçerli bütün hisseleri, üst beşte bir yalnız özellikleri tam
hisseleri kullanır; koşul iii başlangıç günlerinin ortalama serisiyle ölçülür, tek başlangıçlı portföyden daha çeşitlidir.

## Versiyon geçmişi

- v1.1 (2026-12-19): okuma (§7); kural değişmedi.
- v1.0 (2026-12-19): Fable denetimi işlendi, kalibrasyon yenilendi; okumadan önce donduruldu.
- v0.1 (2026-12-19): taslak.
