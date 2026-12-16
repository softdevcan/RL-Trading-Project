# Faz 12 B1 — Benzer ürünler: yolculuk haritaları ve aktarılabilir kalıplar

**Durum:** 2026-12-16 · Fable araştırması (resmi belgeler; doğrulanamayanlar işaretli) · plan [phase-12-plan.md](phase-12-plan.md) §4 B1
**Kullanım:** B3 (hedef yolculuk ve bilgi mimarisi) bu kalıplardan seçer; seçim B4'te kullanıcı onayına sunulur.

## 1. Freqtrade + FreqUI

Belgelerin sırası: strateji yaz → veri indir → geriye dönük test → optimize et → kuru koşu (kâğıt), sonra canlı → izle →
analiz et (https://www.freqtrade.io/en/stable/).

| Adım | Kullanıcının gördüğü | Hata ya da bayatlık nerede görünür |
|---|---|---|
| Yapılandırma | `dry_run` varsayılan `true`; `dry_run_wallet` (varsayılan 1000) sanal sermaye; kuru koşu veritabanı ayrı dosya `tradesv3.dryrun.sqlite` (https://www.freqtrade.io/en/stable/configuration/) | Canlıya geçerken "farklı / temiz veritabanı" önerilir: kâğıt işlemler gerçek istatistiğe karışmaz |
| Veri indirme | `download-data` artımlı ("eksik aralığı kendisi hesaplar"); `list-data --show-timerange` çift başına kapsamı gösterir (https://www.freqtrade.io/en/stable/data-download/) | Mum eksikse geriye dönük test önce indirmeni söyler; sayfada boşluk uyarısı belgelenmemiş |
| Geriye dönük test | Çift başına tablo + TOPLAM satırı, çıkış nedeni tabloları, özet metrikler (CAGR, Sharpe, Sortino, Calmar, azami düşüş) ve "Market change" satırı; `--strategy-list` yan yana STRATEJİ ÖZETİ; `--breakdown day/week/month` (https://www.freqtrade.io/en/stable/backtesting/) | Varsayımlar açıkça yazılı (ideal dolum, mum içi sıra). Veri sonradan gelirse önbellekteki sonuç yanlışlıkla yeniden kullanılabilir. "Geriye dönük test, kuru koşunun yerini asla tutmaz" |
| Hiperparametre arama | Dönem sonuçları; `hyperopt-list`/`hyperopt-show`; tekrar üretim için rastgele durum kaydedilir (https://www.freqtrade.io/en/stable/hyperopt/) | Kazanan aynı aralıkta yeniden test edilir; aşırı uyum uyarısı hafif |
| Yanlılık denetimi | `lookahead-analysis` strateji başına `has_bias` Evet/Hayır tablosu (https://www.freqtrade.io/en/stable/lookahead-analysis/) | İleriye bakış yanlılığı adı konmuş, birinci sınıf bir denetim |
| Kuru koşu → canlı | İkisi için aynı arayüz; kuru koşu dolum modeli belgelenmiş (piyasa emrinde en çok %5 kayma, limit emir zaman aşımı) | `/health` "son bot döngüsü", ayrıca `/logs`, `/sysinfo` (https://www.freqtrade.io/en/stable/rest-api/) |

**FreqUI** (https://www.freqtrade.io/en/stable/freq-ui/): bağlı bütün botların özeti; işlem görünümü ve başlat/durdur;
cüzdan bakiyesi grafiğinde **"kayıt başlangıcı" işareti** (öncesi "en iyi çabayla" yeniden kurulur, yalnız işaretten sonrası
doğru); ayrı web sunucusu kipinde veri indirme ve geriye dönük test, önceki sonuçları yükleyip karşılaştırma; uygulama içi
bildirim türleri için ayarlar. **[doğrulanmadı]** FreqUI'nin her botta kuru koşu ile canlıyı nasıl etiketlediği ve bayat
nabız uyarısı gösterip göstermediği belgelerde yok; yalnız `/health` ucu belgeli.

## 2. QuantConnect (Bulut Platformu / LEAN)

Yolculuk (https://www.quantconnect.com/docs/v2/cloud-platform/getting-started): giriş → "Yeni algoritma" → IDE → derle →
geriye dönük test → sonuç sayfası → canlıya al → aracı kurum = kâğıt işlem → başlat → canlı sonuç sayfası. Hiçten çalışan bir
kâğıt portföye altı tıklama.

| Adım | Kullanıcının gördüğü | Hata ya da bayatlık nerede görünür |
|---|---|---|
| Araştırma disiplini | Araştırma rehberi panelinde gösterge: geriye dönük test sayısı (0–30 "büyük olasılıkla aşırı uyum yok", 30–70 "olası", 70+ "büyük olasılıkla aşırı uyum"), parametre sayısı, harcanan süre. Kurum düzeyinde **"örneklem dışı dönem"**: geriye dönük testler bugünden N ay önce bitmek zorunda (https://www.quantconnect.com/docs/v2/cloud-platform/backtesting/research-guide) | Aşırı uyum riski arayüzde gösterge olarak |
| Geriye dönük test sonuçları | Çalışma istatistikleri şeridi (özsermaye, ücret, net kâr, getiri). Grafikler: strateji özsermayesi, düşüş, **kıyas**, maruziyet, devir, kapasite. Sekmeler: özet, emirler, işlemler, günlük, kod, rapor (https://www.quantconnect.com/docs/v2/cloud-platform/backtesting/results) | Kota mesajları ("grafik başına azami nokta aşıldı, veri atlandı"). Belgeler, büyük sonuçların sayfayı boş bırakabildiğini ve listenin çalışma hatalarını gizleyebildiğini kabul ediyor |
| Rapor | Olasılıksal Sharpe, CAGR, düşüş, devir, kapasite; birikimli getiri "mavi çizgi = algoritma, gri çizgi = kıyas"; en büyük 5 düşüşlü su altı grafiği, aylık ısı haritası, kayan 6/12 aylık Sharpe ve beta, kriz dönemleri, parametre tablosu (https://www.quantconnect.com/docs/v2/cloud-platform/backtesting/report) | — |
| Kâğıt işleme alma | Sihirbaz: aracı kurum = kâğıt işlem, düğüm, veri sağlayıcı, isteğe bağlı başlangıç nakdi ve pozisyon, bildirimler, otomatik yeniden başlatma, başlat ("5 dakikaya kadar") (https://www.quantconnect.com/docs/v2/cloud-platform/live-trading/brokerages/quantconnect-paper-trading) | Sınırlar yazılı: dolumlar benzetim, varsayılan modelde kayma yok |
| Canlı izleme | Özsermaye grafiğinde üç seri: **canlı**, **"örneklem dışı geriye dönük test"** (canlı dönem üzerinde) ve **"meta"** (başlatma, durdurma, çalışma hataları grafikte nokta). Sekmeler: pozisyonlar, emirler, işlemler, günlük, kod (https://www.quantconnect.com/docs/v2/cloud-platform/live-trading/results) | Çalışma hatası algoritmayı durdurur, e-posta gider, meta noktası olarak görünür. Uzlaştırma sayfası canlı ile geriye dönük eğrinin neden ayrıştığını açıklar (https://www.quantconnect.com/docs/v2/cloud-platform/live-trading/reconciliation) |

Başlangıç tarihi örtük olarak "şimdi"; kâğıt işlem geriye tarihlenemez. Kod sekmesi tam olarak hangi dosyaların canlıya
alındığını gösterir.

## 3. Alpaca kâğıt hesabı (kısa)

Kâğıt hesap varsayılan "100 bin dolar bakiye" ile açılır; bakiye sonradan değiştirilemez, baştan başlamak için yeni hesap
açılır (birden çok hesap olabilir); kâğıt ve canlı, API anahtarı ve adresle ayrılır; benzetimin modellemediklerinin açık
listesi var: piyasa etkisi, kuyruk sırası, temettü, düzenleyici ücretler (https://docs.alpaca.markets/docs/paper-trading).

## 4. Aktarılabilir kalıplar

| # | Kalıp | Nerede | Bizdeki karşılığı |
|---|---|---|---|
| 1 | Kâğıt varsayılan, ayrı defter | Freqtrade `dry_run: true` + ayrı veritabanı | Portföy başına defter (`workspaces/<kullanıcı>/portfolios/<id>`), araştırma ileri paneliyle asla paylaşılmaz; her portföy ekranında kalıcı "Sanal para" etiketi |
| 2 | Üç alanlı "portföy başlat" sihirbazı | QuantConnect sihirbazı; Alpaca 100 bin varsayılanı | Strateji, sermaye (varsayılan 100.000 TL), başlangıç (varsayılan ertesi işlem günü); neyin benzetildiğini ve neyin benzetilmediğini söyleyen onay özeti |
| 3 | Değiştirilemez başlangıç; sıfırlama = yeni portföy | Alpaca | "Sermayeyi düzenle" ya da "başlangıcı düzenle" yok; "Kapat ve yeniden başlat"; kapanan portföyler arşivde görünür |
| 4 | Özsermaye grafiğinde her zaman kıyas çizgisi | QuantConnect raporu (mavi/gri); Freqtrade "Market change" | Her özsermaye grafiği varsayılan olarak 1/N ve BIST-30 al-tut'u soluk gri çizer, açıklamadan hepsi gizlenemez; gösterge satırında "1/N'e göre: −x puan" |
| 5 | Yan yana strateji özet tablosu | Freqtrade `--strategy-list` | İki rol için tek katalog: her strateji bir satır (dondurulmuş öğrenen kollar + 1/N, al-tut, min-varyans, HRP), aynı sütunlar (maliyet sonrası getiri, Sharpe, azami düşüş, devir), kural satırları sabitli |
| 6 | Canlı eğri, paralel referans eğrisi ve olay işaretleri tek grafikte | QuantConnect canlı/örneklem dışı/meta | İleri dönem düz çizgi; yayımlama öncesi geçmiş kesikli ve gölgeli, "geçmiş değerlendirme — ileri değil" etiketli; yayımlama, kaçan gün, iş hatası, marj denetimi süresi için işaretler |
| 7 | "Kayıt başlangıcı" işareti | FreqUI cüzdan grafiği | Her yayımlanmış modelde dikey "ileri test başladı YYYY-AA-GG" çizgisi; istatistik yalnız sağında, Sharpe'ın yanında ileri gün sayısı |
| 8 | Yayımla = canlıya al, dondurulmuş anlık görüntü | QuantConnect kod sekmesi, "algoritmayı kopyala" | Yayımlama kontrol noktası özetini, yapılandırmayı ve veri kesim tarihini kaydeder; özetli "Dondurulmuş" rozeti; "ileri test ertesi işlem günü başlar"; yeni sürüm yeni kayıttır, eskisi sürer |
| 9 | Sonuçların yanında aşırı uyum göstergesi | QuantConnect araştırma rehberi | Araştırmacının değerlendirme sayfasında "kullanılan deneme: N" göstergesi (DSR'ı besler); Yayımla düğmesi açılmadan önce PBO ve DSR trafik ışıkları |
| 10 | Zorunlu ayrılmış pencere | QuantConnect "örneklem dışı dönem" | Eğitim ve değerlendirme formları kayıtlı kesim tarihinden sonrasını griler; ipucunda ön kayıt etiketi |
| 11 | Hesaplamadan önce veri hazırlık kapısı | Freqtrade "önce indir", `list-data --show-timerange` | Veri sayfasında hisse başına kapsam tablosu (ilk/son tarih, boşluk, son çekim) ve tek "Güncelle" düğmesi; eğitim ve değerlendirmede kırmızıda bloke eden ön kontrol listesi; kullanıcı tarafında her portföyde "fiyatlar <tarih> itibarıyla" |
| 12 | Nabız sağlığı | Freqtrade `/health` "son döngü" | Üst çubukta "Günlük güncelleme: tamam, 18:40" çipi; "son başarılı çalışma N gün önce" ile sarıya/kırmızıya döner, iş günlüğüne bağlanır; çip olmadan düz çizgi çizilmez |
| 13 | Günlük ve tekrar üretim verisiyle iş merkezi | QuantConnect günlük sekmesi; Freqtrade `/logs`; hiperparametre aramada rastgele durum | Tek "İşler" sayfası (veri çekme, eğitim sonucu içe alma, değerlendirme, günlük ileri iş): durum, süre, tohum, yapılandırma özeti, hata metni |
| 14 | Benzetim varsayımlarının açıkça yazılması | Alpaca uyarı listesi; Freqtrade dolum kuralları; QuantConnect uzlaştırma | Her portföyde "Bu benzetim nasıl çalışır" paneli: maliyet, yürütme zamanı, %10 fiyat marjı, temettü işlenişi |
| 15 | Altı adımlı başlangıç kontrol listesi | QuantConnect başlangıç; Freqtrade sıralı liste | Role özel, canlı durumlu ana sayfa listesi. Kullanıcı: stratejilere bak → birini seç → portföy başlat → yarın kontrol et. Araştırmacı: veri hazır → eğitim içe alındı → kıyaslarla değerlendirildi → yayımlandı → ileri test sürüyor |

## 5. Kaçınılacak kalıplar

- **Yalnız öğrenen stratejiyi göstermek** ya da kapatılabilir bir kıyas. Kıyas her yerde üst üste çizilmeli.
- **İleri test gibi görünen geriye dönük test:** aynı çizgi stili ya da geriye tarihlenebilen başlangıç. QuantConnect ve
  Alpaca ikisi de kâğıt işlemin geçmişte başlamasına izin vermiyor.
- **Hatayı boş durum gibi göstermek.** Her boş panel üç durumdan hangisi olduğunu söylemeli: henüz veri yok, iş başarısız,
  süzgeçle elendi. (Bu denetimin U7/U25 bulgusu.)
- **Yeniden başlatmada sessizce sıfırlanan istatistik.** İleri defterler yeniden başlatmadan sağ çıkmalı.
- **Veri değişince sessiz önbellek kullanımı.** Her sonuç veri anlık görüntüsünün tarihi ya da özetiyle damgalanmalı.
- **Kâğıt ve araştırma defterlerini karıştırmak.**
- **Son kullanıcıya araç biçimli yolculuk.** Yapılandırma, indirme, hiperparametre arama araştırmacı içindir; Araştırma
  bölümünde kalmalı.
- **Örneklem uzunluğu ya da deneme sayısı olmadan manşet Sharpe.** İleri gün sayısı ve DSR ile birlikte verilmeli.

## Doğrulanmayanlar

FreqUI'nin kuru koşu rozeti ve bayat bot göstergesi; FreqUI geriye dönük test görünümünün "çalıştır, görselleştir, yükle
ve karşılaştır" ötesindeki düzeni; QuantConnect'in kâğıt işlem için hesap ve düğüm gereksinimleri ("kullanılabilir bir canlı
işlem düğümü gerekir" dışında).
