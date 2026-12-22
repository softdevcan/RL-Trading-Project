# Sistem akış haritası

**Son güncelleme:** 2026-12-22 · `v2.44.2` · Dağıtım kapısı M8 ve M9 defterlerini birlikte ölçüyor (`scripts/marl/ledger_gate.py`, plan §9.2.37). Önceki: 2026-12-22 · `v2.44.1` · Faz 12 kapandı (plan §9.2.36): hedefler ve sonuçları, sınırlılıklar, açık maddeler; Rehber, sözlük ve belge dizinleri güncel. M9 ileri testi 2027-01-04'te başlar. 2.44.1 dağıtıldı. Önceki: 2026-12-21 · `v2.44.0` · Güvenlik paketi bitti (plan §9.2.35): kapatılan oturum yenilenemez, giriş sınırı gerçek istemci adresine göre çalışır, parola denetimi sunucuyu bekletmez, menüde çalışan sürüm; `test_auth` 50. 2.44.0 dağıtıldı. Önceki: 2026-12-21 · `v2.43.0` · E PR 3 bitti, E paketi kapandı (plan §9.2.34): iki rolün yolculuğu gerçek tarayıcıda test ediliyor (`test_e2e_journeys` 8), telefon genişliğindeki taşmalar düzeldi; 2.43.0 dağıtıldı. Önceki: 2026-12-21 · `v2.42.0` · E PR 2 bitti (plan §9.2.33): eski tek ajanlı hattın altı sayfası ve uçları arşivde, çalışma alanı arşiv betiği, giriş ekranı ve hata metinlerinde Türkçe karakterler; `test_roles` 20, `test_workspace_isolation` 22. 2.42.0 dağıtıldı. Önceki: 2026-12-21 · `v2.41.0` · E PR 1 bitti (plan §9.2.32): yeni menü (Araştırma bölümü, eski hat kapalı grupta), İşler, Nesiller ve Deneyler sayfaları, Başla'nın araştırmacı görünümü, Rehber'in bölünmesi; `test_jobs` 5. Önceki: 2026-12-19 · `v2.40.0` · D1 PR 2 bitti (plan §9.2.31): sanal portföyün sayfaları (Stratejiler, Portföylerim, Portföy başlat, Portföy) ve Başla'nın standart kullanıcı görünümü; M8'in görünüm uçları ve `/dash/simulation` yalnız araştırmacıya; `test_portfolios` 8. 2.39.0 ve 2.40.0 dağıtıldı. Önceki: 2026-12-19 · `v2.39.0` · D1 PR 1 bitti (plan §9.2.30): sanal portföyün kaydı, hesabı ve API'si (`/api/portfolios`). F7 sinyal kapısı okundu (plan §9.2.29): 5 ve 20 günlük ufukta sinyal saptanmadı, günlük fiyat verisiyle yeni RL nesli eğitilmez; M9 değişmez. D1 sanal portföy tasarımı birleşti, kararlar onaylandı (K-D1-1…4). GY2 dağıtıldı (v2.38.0, plan §9.2.27). Önceki: 2026-12-19 · `v2.37.0` · B2 dağıtıldı (v2.36.0, plan §9.2.23; sunucuda M8 defteri önce ve sonra birebir). C1 bitti (plan §9.2.24): pano hata ile boş sonucu ayırır, zaman aşımı gerçek, biten oturum girişe yönlenir; `test_transport` 11. Önceki: 2026-12-19 · `v2.36.0` · B2 bitti (plan §9.2.22): iki rol (araştırmacı, standart kullanıcı), araştırma uçları ve sayfaları standart kullanıcıya kapalı, tek rota tablosu `dashboard/routes.py`, strateji vitrini ucu `/api/marl/catalog`; `test_roles` 19, M8 defteri yerelde bit-eş. Önceki: 2026-12-19 · `v2.35.0` · C0 ve C2 dağıtıldı (plan §9.2.21): sunucuda M8 defteri dağıtımdan önce ve sonra birebir aynı. Önceki: 2026-12-19 · `v2.35.0` · C2 + P8 (plan §9.2.20): ortak BIST paneline yazan her yol `data/panel_update.py` kurallarına uyar (dosya daraltılamaz, güncelleme hisse bazında ve tek fiyat tabanında, tam indirme 2012'den geç başlamaz), veri güncellemesi yalnız araştırmacıya, Veri sayfasında "RL/MARL için hazır mı?" denetimi; `test_panel_update` 31, M8 paneli ve defteri yerelde bit-eş. Önceki: 2026-12-19 · `v2.34.0` · C0 bitti (plan §9.2.19): parola sıfırlama betiği rolü yalnız açıkça istenince değiştirir ve oturumları kapatır; tek komutluk kurulum denetimi `scripts/check_install.py`; sıra değişti (K-F12-14): C2 + P8 öne alındı. Önceki: 2026-12-18 · `v2.33.0` · B2a dağıtıldı (plan §9.2.18): #77–#79 birleşti, `v2.33.0` sunucuda; §2 eşlik kapısı sunucuda dağıtımdan önce ve sonra: baştan kurulan M8 defteri bayt bayt aynı (satır ve durum özetleri birebir), `handover_parity` iki ölçümde de beyanlı devir farkı (`fark_var`, ≤ 1,29e-3 TL); farkın kaynağı devirde yerelde yazılan iki seans, durum karşılaştırmasıyla doğrulandı (M-none ve kurallarda da 64 bit son basamak). Önceki: 2026-12-18 · `v2.33.0` · B2a (plan §9.2.17): M9 ikinci simülasyon uçları ve sayfası yalnız araştırmacıya (`RequireAdmin`; menü maddesinde `admin_only`, kenar çubuğu, arama ve sayfa koruması aynı işaretten); izleyici ve standart kullanıcı 403; durum ucu açık, M9 alanları testle sabit (getiri/Sharpe yok); `test_marl_forward_api` 6, üç bozma denemesi yakalandı. Önceki: 2026-12-18 · `v2.32.0` · B4: B3 tasarımı onaylandı (plan §9.2.16): sekiz karar öneriyle kabul; K-F12-11 geçmiş başlangıç günü yok, K-F12-12 Veri sayfası kalır ve üç veri hatası düzeltilir (K-F12-5 kısmen geri açıldı), K-F12-13 M8 vitrin stratejisi (beyanlı sapma); sırada B2a. Uygulama davranışı değişmedi. Önceki: 2026-12-18 · `v2.32.0` · B3 yolculuk tasarımı v0.3 (plan §9.2.15): standart kullanıcı ve araştırmacı yolculuğu, tek rota tablosu, kaldırma listesi (90 uçtan 54'ü kalkar; `measurements/phase12-b3/`), sekiz karar; Fable G-B geçti (ikinci okuma); bulgu B2a: M9'un iki ileri test ucu her girişli hesaba açık, 2027-01-04'ten önce araştırmacıya alınması önerildi; B4 kullanıcı onayı bekliyor. Önceki: 2026-12-17 · `v2.32.0` · M9 ileri testi sunucuda kuruldu (plan §9.2.14): 2.32.0 dağıtıldı, M9 arşivleri kopyalandı (194 dosya bayt-eş), F6 sunucu eşliği geçti (48/48 politika bit-eş; `measurements/phase12-f6/vds_result.json`), M9 günlüğü `baslamadi`; ilk yürütme günü 2027-01-04. Önceki: 2026-12-17 · `v2.32.0` · D2 bitti (plan §9.2.12): ikinci simülasyon sayfası `/dash/simulation-m9` (M9 ürün portföyü tam sayı lotla ve kural portföyleri, sabit sıra; M8-son-nokta stratejileri M8 ileri okumasından önce görünmez; nesil karşılaştırması yok) ve API `/api/marl/forward/m9/view`, `/api/marl/forward/m9/product`; M8 görünümü ortak çekirdekle bayt-eş; ilk yürütme gününden önce sayfa boş durum notu verir (`test_marl_forward_m9` 7). Önceki: 2026-12-17 · `v2.31.4` · F6 yerel eşlik (plan §9.2.11): M9'un 48 üye politikası sade ileri geçişte eğitim yığınıyla bit-eş (S2, 48/48, fark 0); VDS referansı ve eşlik betiği imajda (`m9_f6_parity.py vds`, kullanıcı adımı). Önceki: D2 arka ucu (plan §9.2.10): nesil yapılandırması (`marl/generations.py`, M8 sabitleri bayt bayt aynı), M9 ileri defteri (`marl/forward_m9.py`, 91 strateji, M8'in ileri panelini salt okur, ilk yürütme günü 2027-01-04) ve günlük işte hata yalıtımı (M9 çökse de M8 aynı ilerler; D2 öncesi kodla 6 gün bayt-eş; `test_marl_forward_m9` 6). İkinci simülasyon görünümü sırada. Önceki: F5 M9 eğitimi bitti (24/24, tek commit, temiz ağaç, eşlik 2/2) ve ilk yürütme günü öncesi dört koşul sağlandı: politika arşivleri (`m9` 36, `m8-2026-final` 12), topluluk yolu F3 2020 serileriyle bit-eş, okuma betiği öz-test 13/13 (plan §9.2.8). Önceki: F4 M9 ön kaydı v1.0 DONDURULDU ([phase-12-m9-prereg.md](phase-12-m9-prereg.md), etiket `m9-prereg-v1`, plan §9.2.7): K1 yürütme katmanı testi (eşik p ≤ 0,001); ileri pencere 2027-01-04'ten 252 seans; ürün portföyü 1. grup; eğitim sonu 2026-11-09. Sırada F5 eğitimi. Uygulama davranışı değişmedi. Önceki: 2026-12-17 · `v2.31.4` · F4 M9 ön kaydı taslağı v0.5 ([phase-12-m9-prereg.md](phase-12-m9-prereg.md), plan §9.2.7): Fable G-F iki okuma, ikincisinde "dondurulabilir"; K1 testinin boyutu gerçek testle ölçüldü, eşik p ≤ 0,001'e kalibre edildi ve bağımsız doğrulama koşusuyla sınandı (`f4_size.py`); K1 "yürütme katmanı testi"; eğitimsiz topluluk aynı büyüklükte fark verdi, K1 mekanik bir yürütme etkisini sınar (`f4_untrained_ad4.py`); tek ileri başlangıç tanımı (öneri 2027-01-04). Dondurulmadı. Uygulama davranışı değişmedi. Önceki: 2026-12-17 · `v2.31.4` · F4 M9 ön kaydı taslağı v0.3 ([phase-12-m9-prereg.md](phase-12-m9-prereg.md), plan §9.2.7): hakem-rl + hakem-finans iki okuma, ikincisinde Kabul; güç üç etki senaryosuyla ve girdi kayması eşiği tasarım pencerelerinden ölçüldü; M9 eğitim koşucusu yazıldı (`run_m9_train.py`, öz-test 7). Dondurulmadı. Uygulama davranışı değişmedi. Önceki: 2026-12-17 · `v2.31.4` · F3 ilk tur bitti ([phase-12-f2-candidates.md](phase-12-f2-candidates.md) §6, plan §9.2.6): okuma O3, M9 önerisi AD4 (4 tohumluk topluluk; kazanç maliyet/yürütme bileşeninden, kendi sabit portföyünün altında); eğitim katmanında öneri çıkmadı; AD7 ön sondada sınanamadı. Uygulama davranışı değişmedi. Önceki: 2026-12-17 · `v2.31.4` · F1 bitti (2021 katı; [phase-12-f1-design.md](phase-12-f1-design.md) §6, plan §9.2.4): M8 koşuları birebir yeniden üretildi, M-none B, S-esm C; F2 aday havuzu ve F3 eleme protokolü v0.4 ([phase-12-f2-candidates.md](phase-12-f2-candidates.md), plan §9.2.5): uzman danışması ve Fable son kapısı bitti ("şu değişikliklerle koşulabilir", hepsi işlendi). Uygulama davranışı değişmedi. Önceki: 2026-12-17 · `v2.31.4` · F0 bitti (eğitimsiz politika referansı, betimsel; [phase-12-plan.md](phase-12-plan.md) §9.2.2), F1 tasarımı v0.2 ve koşusu. Uygulama davranışı değişmedi. Önceki: 2026-12-17 · `v2.31.4` · Faz 12 haritaya eklendi: A canlı denetim + A1 sözleşme testi, kararlar K-F12-1..7, F0/F1 eğitim teşhisi betikleri ([phase-12-plan.md](phase-12-plan.md) §9.2). Uygulama davranışı değişmedi. Önceki: 2026-12-14 · `v2.31.3` · Günlük ileri veri işinin hatası panoda uyarı olarak görünür, panel yazımı yarıda kesilmeye dayanıklı; marj denetimi ufku 2027-01-14 ([phase-11-integration-plan.md](phase-11-integration-plan.md) §3.20). Bileşen durumları değişmedi. Önceki: 2026-12-01 · `v2.31.1` · Literatür hattı isteğe bağlı olarak `kaynaklar.bib` de üretir (`scripts/literature/build.py`); guard hook elle düzenlemeyi engeller. Önceki: 2026-11-26 · `v2.29.0` · Veri sayfası veri haritası: diskteki veri setleri dört grupta (ham piyasa / referans serileri / M8 ve ileri veri / evren), her biri için kullanan ve güncelleme yolu; `GET /api/trading/data/catalog` ([phase-11-integration-plan.md](phase-11-integration-plan.md) §3.17). Önceki: 2026-11-26 · `v2.28.1` · Açılır listeler ve takvim koyu temada düzeltildi, iç metinleri Türkçe ([phase-11-integration-plan.md](phase-11-integration-plan.md) §3.16). Önceki: 2026-11-25 · `v2.28.0` · Arayüz metinleri ve kullanılabilirlik: eski sayfalar Türkçe karakterle, ortak Türkçe biçim (para, saat TRT), veri dosya listesi sayfalı tablo, boş durumlar, tek ajanlı sayfalara kapsam notu ([phase-11-integration-plan.md](phase-11-integration-plan.md) §3.15). Önceki: 2026-11-25 · `v2.27.0` · Ana sayfa güncel duruma: M8 nihai testinin özeti (öğrenen kolların en yükseği kural portföylerinin yanında; sıralama değil), simülasyon kutusu ve durum şeridi; rehberde M8 kartları ([phase-11-integration-plan.md](phase-11-integration-plan.md) §3.14). Önceki: 2026-11-25 · `v2.26.0` · Simülasyon sayfası yeniden tasarımı: eldeki hisseler (ort. maliyet, gün/toplam K/Z), gün özeti (katkı + emirler), gün seçimi, dağılım ve tohum grafiği; günlük defter `forward_views.daily_book` ([phase-11-integration-plan.md](phase-11-integration-plan.md) §3.13). Önceki: 2026-11-25 · `v2.25.0` · M8 ileri veri deposunun VDS'ye devri: tek yazar bekçisi, devir paritesi betiği, imajda günlük iş ([phase-11-integration-plan.md](phase-11-integration-plan.md) §3.12). Önceki: 2026-11-24 · `v2.24.0` · Sunucu dağıtımı: GitHub Actions CI (imaj + sağlık) ve sürüm etiketiyle GHCR → VDS dağıtımı, sağlıksız sürümde geri dönüş ([ci-cd.md](../deployment/ci-cd.md)); M8 defteri yerelde. Önceki: 2026-11-22 · `v2.22.0` · Faz 11 S7 bitti: kâğıt portföy ertesi açılış yürütmesi + canlı gözlem uyarıları ([phase-11-integration-plan.md](phase-11-integration-plan.md) §3.8). Önceki: 2026-11-22 · `v2.21.0` · Faz 11 S5 bitti: simülasyon panosu `/dash/simulation` ([phase-11-integration-plan.md](phase-11-integration-plan.md) §3.7). Önceki: 2026-11-22 · `v2.20.0` · Faz 11 S6 ileri veri ön kayıt eki v0.3 (hakem Kabul) + okuma betiği; dondurma kullanıcı onayı bekliyor ([phase-11-integration-plan.md](phase-11-integration-plan.md) §3.6). Önceki: 2026-11-22 · `v2.19.0` · Faz 11 S4 bitti: günlük iş (panel → karar → defter) idempotent, boşluk doldurma bit-eş, marj kapsamı düzeneği ([phase-11-integration-plan.md](phase-11-integration-plan.md) §3.5). Önceki: 2026-11-22 · `v2.18.0` · Faz 11 S3 bitti: simülasyon defteri 2026 test penceresinde 72/72 politika M8 serisiyle bit-eş ([phase-11-integration-plan.md](phase-11-integration-plan.md) §3.4); sırada S6 ön kayıt eki. Önceki: 2026-11-22 · `v2.17.0` · Faz 11 S1 bitti: M8 ileri paneli append-only, önceki satırlar bit-eş, 9 gerçek seans eklendi ([phase-11-integration-plan.md](phase-11-integration-plan.md) §3.3); sırada S3 simülasyon defteri. Önceki: 2026-11-22 · `v2.16.0` · Faz 11 S2 bitti: dondurulmuş M8 politikalarının sade ileri geçişi ana venv'de, 72/72 bit-eş; referans seri M8 test kaydıyla aynı ([phase-11-integration-plan.md](phase-11-integration-plan.md) §3.2); sırada S1 ileri panel. Önceki: 2026-11-22 · `v2.15.0` · Faz 11 S0 bitti: dondurulmuş M8 politika arşivi (72/72 doğrulandı), harici disk yedeği ve geri yükleme denemesi ([phase-11-integration-plan.md](phase-11-integration-plan.md) §3.1); sırada S2 politika aktarımı. Önceki: 2026-11-22 · `v2.14.0` · Faz 10 M8 nihai koşumlar bitti ve okundu ([phase-10-m8-design.md](phase-10-m8-design.md) §7): 432/432, denetimler tamam; H1 FARK_VAR_MARL (yila_bagli, secime_dayanikli; 6 yılda ortalama), H2 FARK_VAR_M-none (katlar_tutarli, secime_dayanikli; 6 yılda ortalama), H3 ve negatif kontrol FARK_GOZLENMEDI; betimsel: H2'nin farkı maliyet sürüklemesiyle açıklanıyor, H1'in yaklaşık yarısı maliyetten bağımsız; kural portföyleri 20 bps'de öğrenen kolların üstünde. Faz 10 araştırma kapanışı TAMAM: hakem-2 Büyük revizyon (yalnız metin) işlendi, ikinci okuma Kabul (plan §9); vision v0.3.1 G1 daraltıldı; Faz 11 entegrasyon planı v0.1 taslak ([phase-11-integration-plan.md](phase-11-integration-plan.md)). Önceki: 2026-11-21 · Faz 10 M8 ön kaydı v1.0 DONDURULDU ([phase-10-m8-design.md](phase-10-m8-design.md) §6): H1 MAPPO ↔ SARL-eşmimari, H2/H3 Holm, boş kol negatif kontrol; 6 kol × 12 tohum × 6 kat = 432 koşu, yıl yıl partiler ve sağlık kaydı; A4 (min-var/HRP baseline, `analyze_m8.py`) bitti. Sırada 2021 katı. Önceki: 2026-11-21 · Faz 10 M8 tasarımı v0.3 TASLAK ([phase-10-m8-design.md](phase-10-m8-design.md)): A1 kat koşucusu (eşit aralıklı kontrol noktası, doğrulamada `rl_folds` kuralıyla seçim, test bir kez) ve A2 SARL kolları (`marl/sarl.py`; eşmimari = MARL ajan MLP'si) bitti; K-M8-1: çıkarım tohum × kat düzeyinde. Sırada gürültü tabanı. Önceki: 2026-11-20 · M8 tasarımı v0.1: eksik altyapı belirlendi, gürültü tabanı tasarlandı, karar bekleyen maddeler K-M8-1..6. Koşu yok. Önceki: `v2.13.0` · Faz 10 M8 engel 1a: fiyat marjı 2021+ kaynakla doğrulandı. Borsa İstanbul 2020/20 sayılı duyurunun %10'u hâlâ yürürlükte; takvime yeni giriş yok, doğrulanmış kapsam 2026-11-09 ([M2 tasarımı](phase-10-m2-design.md) §2.5, `measurements/phase10-m8/price_limit_audit.json`). Panel kaynağı İş Yatırım ile denetlendi ve M8 paneli `m8-v1` düzeltmesiyle kuruldu: kesik gün çubukları yamandı, SKBNK'nin yanlış günden düzeltilmiş iki bedelli artırımı çarpanla düzeltildi, 2023-02-08 iptal seansı atıldı; 2021+ bant dışı kapanış 38 → 0 ([M2 tasarımı](phase-10-m2-design.md) §6.1). Önceki: `v2.12.0` · Faz 10 §3.2.8 ortam hızı: toplu yerel ortam (`marl/batched_env.py`, parite bit-eş), tek koşu 1,55×, üç eş zamanlı koşuyla saatte 3,4× koşu; M3a pozitif kontrolü bu toplayıcıyla tekrarlandı, GEÇTİ ([M3 tasarımı](phase-10-m3-design.md) §5.4). M8'in ortam hızı engeli kalktı. Önceki: `v2.11.0` · Faz 10 M6b S-reg pilotu FARK_YOK, M7b dikkat testleri (betimsel), HMM eşlemesi `calm_vs_rest` ([M6 tasarımı](phase-10-m6-design.md) §3.3, §6.1). Önceki: Faz 10 M6/M7: tasarım v0.5, M6a HMM, M6c okuma aracı, M7a maskeleme bitti; M6b pilot ön kayıtlı ([M6 tasarımı](phase-10-m6-design.md)). Önceki: `v2.10.0` · Faz 10 M5 gerçek sinyal kolları koşuldu: SO ve SB yollarında `O1_fark_yok` (bu sinyal ve bu güçle fark tespit edilmedi; [M5 tasarımı](phase-10-m5-design.md) §5.10). Önceki: `v2.9.0` · K28 R4 bitti: sözlük 171 terim (8 kategori; yazılım ve ürün eklendi), üst çubuk aramasında sözlük terimleri ([rehber planı](system-guide-plan.md) §15). Önceki: 2026-11-19 · `v2.8.0` · Faz 10 M5 mekanizma kolları: H2 KISMİ (`gurultu_tabani`), H3 SINANMADI ([M5 tasarımı](phase-10-m5-design.md) §4.11). Önceki: K28 R3: Rehber'e aşama çizelgesi ve deney kartları (kaynaklı sayılar, `snapshot.json`); M2 satırı "bitti" olarak düzeltildi. Önceki: K28 R2: panoda "Rehber" sayfası (`/dash/guide`). Önceki: K28 R1: sistem sözlüğü (73 terim, sade + teknik) [`docs/sozluk.md`](../sozluk.md), tek kaynak `dashboard/content/glossary.yaml`. Önceki: `v2.6.0` · K28 rehber + sözlük planı onaylandı. Faz 10 M4b pilotu: PİLOT_İŞARETİ, mimari-eş kontrolde gat'ın iletişimi bilgi taşıyor işareti (G 0,26, z 3,05; [M4 tasarımı](phase-10-m4-design.md) §6.4). Önceki: M4a bitti, gat KISMİ, attn GÖZLENMEDİ (§3.7). Önceki: Faz 10 M4 tasarımı v0.1: `attn`/`gat` eşit bütçe, GAT grafı `sector + mst` önerisi, M4a komşu sinyali ön kaydı taslağı ([M4 tasarımı](phase-10-m4-design.md)). Önceki: Faz 10 M5 ön kaydı v0.1: P5c okuma kuralı sonuçtan önce yazıldı; gerçek sinyal kolları sağlamlık sorusu, mekanizma iddiaları yalnız pozitif kontrolde ([M5 tasarımı](phase-10-m5-design.md) §2). Önceki: Faz 10 M3b Aşama 1 (20 bps kapısı) koşuldu, etiket KISMİ: tohum sıralama koşulu sağlanmadı, ön kayıt gereği Aşama 2 koşulmadı ([M3 tasarımı](phase-10-m3-design.md) §6.7). Kullanıcı kararı: M4'e referans yapılandırmayla (MAPPO, tüm yerel gözlemler, α = 0,25; varsayılan, kanıta dayanmaz) geçilir (§6.8). Önceki (2026-11-18) Faz 10 M3a boru hattı kapısı koşuldu, etiket GEÇTİ (maliyetsiz, gelecekten türetilmiş pozitif kontrol; tez bulgusu değil); sırada M3b ön kaydı ([M3 tasarımı](phase-10-m3-design.md) §5.2). Önceki (2026-11-17) Faz 10 P5: `pit_v2` (hedef O_{t+1} → O_{t+2}) kuruldu, kapı `pit_v1` ile yan yana; ikisi de geçmiyor (0/30). `pit_v1` dondurulmuş, bit-eş. Önceki (2026-11-16) Faz 10 M2: `marl/` çekirdeği + PettingZoo ortamı; hakem-rl + hakem-finans Kabul; gerçek 30 sembollü panelde gözlem sağlığı ölçüldü, taban açılışta satış engeli (ön kayıtlı kural) uygulandı. S-obs ufuk hizası ölçüldü: PC060 yeni ortamda pozitif kontrol değil, M3 kontrolü PC060-K12 (§9.1). Hakem-2 kapanışı Küçük revizyon, işlendi; satış engeli dönem bağımlı fiyat marjı (v0.7). M2 çekirdeği kapandı, sırada M3 ([M2 tasarımı](phase-10-m2-design.md) §9).

Bu belge sistemin **canlı haritasıdır**: hangi bileşen var, veri nereden nereye akıyor, hangi aşama bitti, hangisi sürüyor, hangisi planlı. Diyagramlar Mermaid metni olduğu için GitHub'da çizilir ve PR'da fark olarak okunur.

## Nasıl güncellenir

Bir PR bir bileşenin ya da aşamanın **durumunu** değiştiriyorsa aynı PR bu belgeyi de günceller:
1. Diyagramdaki düğümün sınıfını değiştir (`:::done`, `:::active`, `:::planned`, `:::decision`, `:::partial`).
2. [Durum tablosundaki](#durum-tablosu) satırı güncelle (durum, kanıt, sıradaki).
3. Yukarıdaki "Son güncelleme" satırını sürüm ve tarihle güncelle.

Yeni bir bileşen ya da aşama eklerken üçünü birden yap: düğüm, ok ve tablo satırı. Ayrıntı buraya yazılmaz, bağlantı verilir: plan §9 alt bölümü, test, ölçüm JSON'u. Bu belge özet ve harita; tek gerçek kaynak plan belgeleridir.

**Renk anahtarı:**

| Sınıf | Anlamı |
|---|---|
| `done` (koyu yeşil) | Bitti, testli; kanıtı plan §9'da |
| `partial` (koyu kırmızı) | Var, ama bilinen açığı beyanlı (sınırlılık) |
| `active` (koyu kahverengi) | Şu an üzerinde çalışılıyor |
| `decision` (mor) | Kullanıcı kararı bekliyor |
| `planned` (beyaz, kesik çizgi) | Planlı, başlamadı |

---

## 1. Sistem mimarisi: veri akışı

```mermaid
flowchart LR
  classDef done fill:#1b5e20,stroke:#0b3d10,color:#ffffff
  classDef partial fill:#b71c1c,stroke:#7f0000,color:#ffffff
  classDef active fill:#8a4b00,stroke:#5a3000,color:#ffffff
  classDef decision fill:#4a148c,stroke:#2a0060,color:#ffffff
  classDef planned fill:#ffffff,stroke:#1a1a1a,stroke-dasharray:5 4,color:#1a1a1a

  subgraph SRC["Kaynaklar"]
    YF["yfinance<br/>OHLCV 2005+"]:::done
    EVDS["TCMB EVDS<br/>makro + risksiz faiz"]:::done
    IDX["XU100 / XU030 / USDTRY / TÜFE"]:::done
    FUND["Temel oranlar<br/>tek anlık görüntü"]:::partial
    KAP["KAP VYK API + Borsa İst.<br/>endeks duyuruları"]:::partial
  end

  subgraph DATA["Veri katmanı"]
    PANEL["Panel 30 hisse<br/>data_fetcher"]:::done
    GATE["Veri kapısı V<br/>hayalet gün, bayat hücre"]:::done
    IND["Göstergeler<br/>ADX wilder, B7"]:::done
    UNI["Evren E0/E2 + üyelik E1<br/>E1 geçici, beyanlı"]:::partial
  end

  subgraph PRED["Tahmin katmanı"]
    FE["Özellik + seçim<br/>kat içi B8"]:::done
    ENS["Ensemble: 3 GBM + BiLSTM + TFT<br/>meta, TATS, kalibrasyon F"]:::done
    PIT["P tablosu: nokta-zamanlı<br/>3 GBM + lojistik meta"]:::done
    TRK["Canlı tahmin + takip<br/>Y28/Y29"]:::done
  end

  subgraph RL["RL katmanı"]
    SPLIT["wf-v1 katları + ölçek<br/>rl_folds, K25"]:::done
    ENV["TradingEnv tek ajan<br/>+ P4 tahmin bloğu"]:::done
    SB3["SB3 A2C/PPO/TD3/SAC<br/>doğrulamada seçim"]:::done
    HPO["HPO Optuna<br/>tohumlu sampler"]:::done
    MENV["MARL ortamı M2<br/>hisse başına ajan, CTDE<br/>marl/ çekirdek + env"]:::active
    DEC["Karar katmanı K<br/>canlı parite K13"]:::planned
  end

  subgraph EVAL["Değerlendirme"]
    REG["Deneme kaydı + protokol<br/>N, açık maddeler"]:::done
    STAT["DSR, LW, MCS, PBO, BH<br/>rliable"]:::done
    BASE["Baseline + birimler + rejim<br/>D, B6"]:::done
  end

  subgraph PROD["Ürün"]
    API["FastAPI /api<br/>RBAC, çalışma alanı"]:::done
    DASH["Dash pano /dash"]:::done
    LIVE["Günlük karar + kâğıt portföy"]:::partial
    VDS["VDS dağıtımı<br/>CI/CD: GHCR + SSH, Cloudflare<br/>M8 defteri tek yazar §3.12"]:::active
  end

  YF --> PANEL --> GATE --> IND
  EVDS --> BASE
  IDX --> BASE
  FUND --> ENV
  KAP --> UNI
  UNI -.-> PANEL
  IND --> FE --> ENS --> TRK
  IND --> PIT
  PIT --> ENV
  IND --> SPLIT --> ENV --> SB3 --> REG
  HPO --> SB3
  REG --> STAT
  BASE --> STAT
  PIT -.-> MENV
  SPLIT -.-> MENV
  MENV -.-> DEC
  SB3 --> LIVE
  API --> DASH
  API --> LIVE
  DASH -.-> VDS
```

**Okuma notları:**
- Kesik oklar henüz kurulmamış bağlantılar.
- **Tahmin RL'ye yalnız P tablosundan girer** (P4); canlı ensemble RL gözlemine bağlı değil.
- Temel oranlar ve E1 üyeliği `partial`: ilki nokta-zamanlı değil (`fundamentals_pit` açık), ikincisi geçici (§9.32).
- Günlük karar `partial`: canlı durum vektörü eğitim gözlemiyle tam eşleşmiyor (K13).

---

## 2. Geliştirme aşamaları

```mermaid
flowchart TB
  classDef done fill:#1b5e20,stroke:#0b3d10,color:#ffffff
  classDef partial fill:#b71c1c,stroke:#7f0000,color:#ffffff
  classDef active fill:#8a4b00,stroke:#5a3000,color:#ffffff
  classDef decision fill:#4a148c,stroke:#2a0060,color:#ffffff
  classDef planned fill:#ffffff,stroke:#1a1a1a,stroke-dasharray:5 4,color:#1a1a1a

  subgraph URUN["Ürün fazları (tamamlandı)"]
    F1["Faz 1 POC"]:::done
    F2["Faz 2 tahmin sistemi"]:::done
    F3["Faz 3 üretim iyileştirmeleri"]:::done
    F6["Faz 6 performans"]:::done
    F7["Faz 7 kimlik + çok kullanıcı"]:::done
    F8["Faz 8 UI/UX"]:::done
  end

  subgraph F9["Faz 9: araştırma geçerliliği"]
    P9A["A, C, V, B1-B3, B7-B11<br/>K18, R1, E0, E2<br/>§9.1-9.21"]:::done
    P9B["Kapanış 1-6: G1+G3, B6, F1-F4<br/>sampler tohumu, P, D<br/>§9.23-9.31"]:::done
    P9E["Kapanış 7: E1<br/>beyanla, §9.32"]:::partial
    P9M["Kapanış 8: Milestone 0' protokolü<br/>donduruldu m0-protocol-v1, §9.35"]:::done
    H2["Kapanış kapısı hakem-2<br/>Büyük → ikinci okuma Kabul"]:::done
  end

  subgraph M0["Milestone 0' koşumları"]
    GOLD["Golden yenileme K1, CPU<br/>v2.0.0, §9.36"]:::done
    PRE["Protokol m0p-v2 donduruldu<br/>m0-protocol-v2, 180 eğitim"]:::done
    FIN["Koşum 180/180 + hakem-2 Kabul<br/>ara karar, §9.37"]:::done
  end

  subgraph M2P["Makale 2"]
    B5["B5 nedensel ICEEMDAN"]:::planned
    K0K4["K0-K4 kolları<br/>ICEEMDAN x TATS"]:::planned
  end

  subgraph F10["Faz 10: MARL"]
    M1["M1 spike: BenchMARL seçildi<br/>7/7, §3.2.7"]:::done
    M2["M2 ortam + K karar katmanı<br/>çekirdek kapandı (hakem-2 Küçük rev., işlendi)"]:::active
    M34["M3/M4 MAPPO, iletişim<br/>M3a GEÇTİ, M3b Aşama 1 KISMİ"]:::active
    M5["M5 güvenli mesaj + gerçek sinyal<br/>H2 KISMİ; gerçek sinyal O1 (fark yok)"]:::decision
    M67["M6/M7 rejim, yorum<br/>tanı + pilotlar bitti"]:::done
    M8["M8 ön kayıt<br/>v1.0 donduruldu"]:::done
    FINAL["Nihai koşumlar 432/432<br/>H1, H2 fark var; H3 yok; §7"]:::done
    K27["K27 pano: ajan türü seçimi<br/>+ karşılaştırma görünümü"]:::planned
  end
  subgraph F11["Faz 11: entegrasyon"]
    S0["S0 dondurulmuş arşiv + yedek<br/>72/72, geri yükleme geçti"]:::done
    S2["S2 politika aktarımı<br/>72/72 bit-eş"]:::done
    S1["S1 ileri panel<br/>append-only, 9 seans eklendi"]:::done
    S3["S3 simülasyon defteri<br/>72/72 M8 serisiyle bit-eş"]:::done
    S4["S4 günlük iş<br/>idempotent, boşluk doldurma bit-eş"]:::done
    S5["S5 simülasyon panosu<br/>/dash/simulation, §3.13 yeniden tasarım"]:::done
    S7["S7 kâğıt portföy<br/>ertesi açılış yürütmesi"]:::done
    SIM["İleri test sürüyor (S6 eki donduruldu)<br/>126. seansta bir kez okunur, ~2027-05"]:::active
  end
  subgraph F12["Faz 12: denetim, sadeleştirme, M9"]
    Z12A["A canlı denetim<br/>U1–U40; A1 sözleşme testi"]:::done
    Z12F0["F0 eğitimsiz politika referansı<br/>432 politika; betimsel, sınırlılık"]:::done
    Z12F1["F1 eğitim dinamiği (2021 katı)<br/>M-none B, S-esm C; sonda anlamlı sinyal saptanmadı"]:::done
    Z12F2["F2 aday havuzu + F3 eleme<br/>O3: M9 önerisi AD4 (4 tohumluk topluluk)"]:::done
    Z12B["B/C/D tasarım, düzeltme, yolculuk<br/>B2a (2.33.0), C0 ve C2 + P8 (2.35.0), B2 (2.36.0), C1 (2.37.0), GY2 (2.38.0), D1 (2.39.0, 2.40.0), E (2.41.0–2.43.0) dağıtıldı; güvenlik paketi (2.44.0), kapanış (2.44.1)"]:::done
    Z12M9["M9 ön kaydı (v1.0) + eğitim (F5) + D2<br/>sunucuda kurulu (2.32.0, F6 eşliği geçti)"]:::done
    Z12M9F["M9 ileri testi<br/>ilk gün 2027-01-04, 252 seansta bir kez okunur"]:::planned
  end

  subgraph TEZ["Tez"]
    T1["Milestone 1 literatür<br/>148 kaynak"]:::partial
    T4["Makaleler, savunma"]:::planned
  end

  F1 --> F2 --> F3 --> F6 --> F7 --> F8 --> P9A --> P9B --> P9E --> P9M --> H2
  H2 --> GOLD --> PRE --> FIN
  FIN --> K0K4
  B5 --> K0K4
  M1 --> M2
  FIN --> M2 --> M34 --> M5 --> M67 --> M8 --> FINAL
  M2 --> K27
  FINAL --> S0 --> S2 --> S1 --> S3 --> S4 --> S5 --> S7 --> SIM
  K27 --> SIM
  S7 --> Z12A --> Z12B --> Z12M9
  FINAL --> Z12F0 --> Z12F1 --> Z12F2 --> Z12M9 --> Z12M9F
  T1 --> T4
  FINAL --> T4
  K0K4 --> T4
```

---

## Durum tablosu

| Aşama / bileşen | Durum | Kanıt | Sıradaki |
|---|---|---|---|
| Faz 1–3, 6–8 | bitti | [roadmap.md](roadmap.md) "Tamamlanan Fazlar" | — |
| Faz 9 A, C, V, B, K18, R1, E0, E2 | bitti | plan §9.1–9.21 | — |
| Faz 9 kapanış 1–6 (G, B6, F, sampler, P, D) | bitti | plan §9.23–9.31; İ1–İ3 uzman okumaları | — |
| Faz 9 kapanış 7: E1 tarihsel üyelik | beyanla kapandı | plan §9.32; `test_universe` 36 | Üretim KAP erişimi olursa 2013–2022 dönem içi olaylar |
| P4: P tablosu → eski RL ortamı | bitti | plan §9.32; `test_pit_table` 31 | — |
| Rota DTF + M8 son nokta test kaydı + koşum betiği | bitti | plan §9.33; `test_rl_walk_forward` 98 | — |
| Faz 9 kapanış 8: Milestone 0' protokolü | **donduruldu** (`m0-protocol-v1`) | [milestone0-protocol.md](milestone0-protocol.md); plan §9.33–9.35 | — (değişiklik = m0p-v2) |
| Golden yenileme (K1) | bitti (CPU; `v2.0.0`) | plan §9.36; `test_prediction_regression` yeşil | — (yeniden yenileme yalnız bilinçli davranış değişikliğinde) |
| Milestone 0' koşumları | **bitti, ara karar** (180/180; Q2 boş, PC060 boş). Pozitif kontrol ölçümleri: (a) RL'siz değer MDE'yi aşıyor, (b) politika bloktan değer üretmiyor | plan §9.37–9.39; `measurements/phase10-m0/` | İleri veri; S-obs girdisi Faz 10 §3.2.7 |
| Makale 2 (B5 + K0–K4) | planlı | plan §4 "Makale 2 deney tasarımı", §9.14 | B5 nedensel ICEEMDAN, sonra kollar |
| Faz 10 M1 çerçeve spike'ı | **bitti**: BenchMARL + TorchRL seçildi (K9, 2026-11-16) | Faz 10 plan §3.2.7; `measurements/phase10-m1/` | M2 ortam (spike girdileri: nakit üst sınırı, eksik hücre maskesi, M4 parametre eşitliği) |
| Faz 10 M2 ortam + karar çekirdeği | **bitti** (2026-11-16; hakem-rl + hakem-finans Kabul; hakem-2 kapanış ikinci okuma Kabul, [review-panel.md](review-panel.md)): `marl/` (muhasebe, projeksiyon, K5, `obs_spec` v1, K2) + PettingZoo ortamı; logit sınırı 5 + ln N; hakem-rl + hakem-finans Kabul; gerçek panel ölçüldü; taban açılışta satış engeli | [phase-10-m2-design.md](phase-10-m2-design.md); `test_marl_core` 61, `test_marl_env` 36; `measurements/phase10-m2/obs_health.json` | M3: BenchMARL görevi + PC060-K12 P tablosu; 2021+ öncesi fiyat marjı geçmişi doğrulaması (tasarım §2.5, §9) |
| Faz 10 P5: tahmin hedefi K12 yürütme ufkuna (`pit_v2`) | **bitti**: `target='open_to_open'`, purge h+1, bant dışı açılış maskesi; `pit_v1` bit-eş. Kapı: 0/30 bilgili (`pit_v1` gibi); havuzlu AUC 0,5044 | Faz 10 plan §3.1.3 "P5 durumu"; `test_pit_table` 45; `measurements/phase10-p5/` | M5 ön kaydı §2'de okuma kuralı yazıldı ([phase-10-m5-design.md](phase-10-m5-design.md), v0.1) |
| Faz 10 M3a boru hattı kapısı | **bitti, GEÇTİ**: A1 (PC060-K12) ↔ S1 (karıştırılmış), 3 tohum, maliyetsiz, 600 bin kare. Tez bulgusu değil | [phase-10-m3-design.md](phase-10-m3-design.md) §5.2; `test_marl_m3` 18; `measurements/phase10-m3/m3a_results.json` | — |
| Faz 10 M3b 20 bps kapısı | **Aşama 1 bitti, KISMİ**: A1c ↔ S1c, 3 tohum, 600 bin kare; sıralama koşulu sağlanmadı, Aşama 2 koşulmadı. Tez bulgusu değil | [phase-10-m3-design.md](phase-10-m3-design.md) §6.7; `measurements/phase10-m3/m3b_stage1.json` | M4 temeli referans yapılandırma (kullanıcı kararı 2026-11-19, §6.8) |
| Sistem rehberi ve sözlük (K28) | **R1–R4 bitti (2026-11-20)**: sözlük 182 terim, 8 kategori, üst çubuk aramasında terimler (`dashboard/content/glossary.yaml` → [`docs/sozluk.md`](../sozluk.md)); pano `/dash/guide` "Rehber" sayfası (anlatım, sınırlar, sık sorulanlar, sözlük araması); deney kartları, akış ve aşama çizelgesi Faz 12 E'den beri `/dash/research/experiments` (`snapshot.json`); `tests/test_guide.py` 9/9 | [system-guide-plan.md](system-guide-plan.md) | Görsel denetim + konteyner (R4 araması ve yeni terimler) |
| Faz 10 M4 iletişim kapıları | **bitti**: M4a gat KISMİ, attn GÖZLENMEDİ; M4b pilotu PİLOT_İŞARETİ (gat ↔ mimari-eş `self`). Tez bulgusu değil | [phase-10-m4-design.md](phase-10-m4-design.md) §3.7, §6.4; `measurements/phase10-m4/` | — (taban gat: kullanıcı kararı) |
| Faz 10 M5 tahmin sinyali + güvenle ağırlıklı iletişim | **bitti (pilot), karar kullanıcıda**: mekanizma kolları (sentetik) H2 KISMİ (gürültü tabanı aşılmadı), H3 SINANMADI; gerçek sinyal kolları (pit_v2, 20 bps, 24 koşu) gözlem ve gözlem + mesaj yollarında `O1_fark_yok`. Tez bulgusu değil | [phase-10-m5-design.md](phase-10-m5-design.md) §4.11, §5.10; `measurements/phase10-m5/m5_results.json`, `m5real_results.json`; `test_marl_m5_msg` 20 | Kullanıcı kararı: M6/M7'ye geçiş ya da daha bilgili sinyalle yeni ön kayıt; M8 öncesi ortam hızı (§3.2.8) |
| Faz 10 M6/M7 rejim ve yorumlanabilirlik | **bitti (tanı ve pilotlar)**: tasarım v0.8; K-M6-1..5 kapandı (HMM iki hücre `calm_vs_rest`). M6a HMM ikinci tanım, M6c rejime koşullu okuma aracı, M7a mesaj maskeleme; **M6b S-reg pilotu FARK_YOK** (öğrenme bozulmuyor; S-reg ana tasarımda); **M7b dikkat testleri**: dikkat neredeyse tek biçimli, karıştırılmış mesaj M7a'nın dağılım dışı payını ayırıyor (betimsel) | [phase-10-m6-design.md](phase-10-m6-design.md) §2–§6.1; `measurements/phase10-m6/`, `phase10-m7/` | M8 ön kaydı (engeller satır altında) |
| Faz 10 M8, nihai koşumlar | **bitti, okundu (2026-11-22)**: 432/432 koşu, denetimler tamam (tek commit, temiz ağaç, eksik/tanımsız 0). H1 M-none ↔ S-esm FARK_VAR_MARL (yila_bagli, secime_dayanikli; 6 yılda ortalama; Δ̄ +0,47), H2 M-none ↔ S-agr FARK_VAR_M-none (katlar_tutarli, secime_dayanikli; 6 yılda ortalama; +0,28), H3 gat ↔ self FARK_GOZLENMEDI (yila_bagli, secime_duyarli; 6 yılda ortalama), negatif kontrol FARK_GOZLENMEDI. Betimsel: H2'nin farkı maliyet sürüklemesiyle açıklanıyor (0 bps'de tohum kümeli GA [−0,14, 0,13]), H1'in yaklaşık yarısı maliyetten bağımsız; eşler 12 tohum kümesi, H1/H2 kümeli testte sağlam (§7.5); kural portföyleri (1/N 0,54, min-var/HRP 0,61) 20 bps'de öğrenen kolların hepsinin üstünde (en iyi M-none 0,31). Hakem-2 Büyük revizyon (yalnız metin) işlendi, ikinci okuma Kabul; Faz 10 araştırma kapanışı tamam | [M8 tasarımı](phase-10-m8-design.md) §6 (ön kayıt), §7 (okuma); `measurements/phase10-m8/m8_reading.json`, `m8_robustness.json`, `status/`; `test_marl_baselines` 7, `analyze_m8 --self-test` 11 | İleri veri okuması (2026-11-23'ten itibaren ≥ 126 seans, §6.7) |
| K27 pano: ajan türü seçimi + karşılaştırma | planlı (karar 2026-11-15) | Faz 10 plan §6 K27 | M2 + karar katmanından (K1–K10) sonra |
| Faz 11 entegrasyon + sanal para simülasyonu | **ileri test sürüyor (21 seans, 2026-12-21); S0–S7 bitti, S6 eki donduruldu (2026-11-22)**: S7 "Uygula" ertesi açılışta (`/trading/apply-decision`, K-F11-5) + canlı gözlem uyarıları (K13; `test_paper_execution` 4). S5 pano `/dash/simulation` (`dashboard/pages/simulation.py`, `marl/forward_views.py`): ileri / 2026 penceresi, kol ort. ± std, ürün portföyü tam lot (`orders.step_integer`; `test_marl_forward_api` 5); §3.13 yeniden tasarım (2026-11-25): incelenen portföyün gün gün defteri (`forward_views.daily_book`: lot, ort. maliyet, gerçekleşen K/Z, hisse katkısı, emirler), gün seçimi, dağılım, 12 tohum grafiği (`test_marl_sim_book` 5); §3.14 ana sayfa (2026-11-25): M8 özeti + simülasyon kutusu + durum şeridi (`dashboard/pages/home.py`, `snapshot.json` `m8_ozet`; `test_marl_forward_api` 6). S4 günlük iş (`marl/forward_job.py`, `app/services/marl_forward.py`, `/api/marl/forward/*`) idempotent, boşluk doldurma bit-eş; marj kapsamı tarihli kaynak denetimi + 31 gün (`marl/margin_coverage.py`; `test_marl_forward_job` 4, `test_marl_forward_api` 4). S3 defter (`marl/sim_ledger.py`) 2026 test penceresinde 72/72 politika M8 test serisiyle, 4/4 kural `rule_series` ile bit-eş; durum JSON'la kaldığı yerden devam bit-eş (`measurements/phase11-s3/s3_parity.json`, `test_marl_sim_ledger` 4). S1 ileri panel (`marl/forward_panel.py`) append-only, dondurulmuş kaynaktan baştan kurulur, önceki satırlar bit-eş; 9 gerçek seans (2026-11-10 → 11-20) eklendi (`measurements/phase11-s1/s1_forward_panel.json`, `test_marl_forward_panel` 4). S2: S2 sade ileri geçiş (`marl/frozen_policy.py`, ana venv, BenchMARL'sız) 72/72 bit-eş, referans R serisi M8 test kaydıyla 72/72 aynı (`measurements/phase11-s2/s2_parity.json`). S0: dondurulmuş M8 arşivi `data/marl/frozen/m8-2026` 72/72 doğrulandı (dosya SHA + params_sha + ön kayıt listesi), harici disk yedeği 8.660 dosya ve geri yükleme denemesi geçti (`measurements/phase11-s0/s0_archive.json`, `test_marl_frozen` 4). Plan: simülasyon = M8 ileri veri testi; dondurulmuş defterler (72 politika + 4 kural) ve ürün portföyleri ayrı; kapılar: politika aktarımı paritesi (K9), defter ↔ `eval_fold_m8` seri paritesi | [phase-11-integration-plan.md](phase-11-integration-plan.md) §3.8, §3.14 | İleri okuma 126. seansta, bir kez (~2027-05); aylık marj denetimi |
| Faz 12 denetim, sadeleştirme, M9 yeniden eğitim | **bitti (2026-12-22; plan §9.2.36)**; M9 ileri testi 2027-01-04'te başlar. Ayrıntı: A canlı denetim raporu v0.7 (U1–U40; A1 sözleşme testi ve üç durumlu çağrı sınıflaması, kapsam K-F12-5'e göre daraltıldı; `test_api_contract` 4); kararlar K-F12-1..7 (B0 eski tek ajanlı SB3 hattı arşive, B2 iki rol, eski çalışma alanları arşive); F0 eğitimsiz politika referansı bitti (432 politika, betimsel; eğitim doğrulama yılında maliyet sonrası Sharpe'ı tutarlı artırmıyor, sınırlılık beyanına girer; `test_f0_lib` 18); F1 eğitim dinamiği bitti (2021 katı, M8 koşuları birebir yeniden üretildi; önceden yazılan tabloyla M-none B, S-esm C, seçim yararsız, sonda bu gözlemle anlamlı sinyal saptamadı; betimsel: 2020'ye taşınan kazanç ortalama ağırlık eğiliminden, günlük değişim maliyet doğuruyor; `test_f1_lib` 17); F3 ilk tur bitti (60 eğitim koşusu + 489 değerlendirme serisi, tek okuma, test okunmadı): okuma O3, kapıyı yalnız AD4 (4 tohumluk topluluk) geçti; kazancı maliyet/yürütme bileşeninden ve iki pencerede de kendi sabit portföyünün altında ("günlük karar katkısı saptanmadı"); eğitim katmanında öneri çıkmadı, AD7 ön sondada sınanamadı (`test_f3_lib` 9); K-F12-9 ikinci tur yok; F4 M9 ön kaydı v1.0 DONDURULDU (etiket `m9-prereg-v1`; uzman okuması iki tur, Kabul; Fable G-F iki okuma, ikincisinde "dondurulabilir": test eşiği p ≤ 0,001'e kalibre edildi ve doğrulandı, eğitimsiz topluluk aynı büyüklükte fark verdi, K1 yürütme katmanı testi; ileri pencere 2027-01-04'ten 252 seans); F5 M9 eğitimi bitti (24/24, tek commit decc586, temiz ağaç, eşlik 2/2, yapı denetimi 24/24) ve ilk yürütme günü öncesi dört koşul sağlandı: arşivler `data/marl/frozen/m9` (36) ve `m8-2026-final` (12), defterde topluluk / sabit portföy / AD5 sınıfları F3 2020 serileriyle bit-eş (3 + 3 + 12), okuma betiği `analyze_forward_m9.py` öz-test 18/18 (F3 2020 topluluk sonucunu birebir üretir; Fable uygunluk okuması "uygun"); D2 bitti (2.32.0): arka uç (nesil yapılandırması, M9 ileri defteri: 91 strateji, ilk yürütme günü 2027-01-04; hata yalıtımı: M9 çökse de M8 aynı, D2 öncesi kodla bayt-eş) ve ikinci simülasyon sayfası `/dash/simulation-m9` (M9 ürün portföyü ve kurallar, sabit sıra, M8-son-nokta M8 okumasından önce gizli, nesil karşılaştırması yok; `test_marl_forward_m9` 7); F6 yerel eşlik: 48 üye politika sade ileri geçişte eğitim yığınıyla bit-eş (S2), VDS referansı hazır; sunucu hazırlığı bitti (2.32.0 dağıtıldı, arşivler kopyalandı, F6 sunucu eşliği geçti: 48/48 bit-eş, M9 günlüğü `baslamadi`); B3 yolculuk tasarımı v1.0, B4'te onaylandı (sekiz karar öneriyle; K-F12-11…13) (tek rota tablosu, Stratejiler vitrini, Portföylerim, Araştırma bölümü; 90 uçtan 54'ü kalkar; Fable G-B geçti; bulgu B2a: M9'un iki ileri test ucu her girişli hesaba açıktı; B2a ile araştırmacıya alındı, 2.33.0 dağıtıldı, sunucu eşlik kapısı geçti); paketler: C0 (2.34.0; `test_auth` 36, `test_check_install` 7), C2 + P8 (2.35.0; `test_panel_update` 31), B2 (2.36.0), C1 (2.37.0; `test_transport` 11), GY2 (2.38.0), D1 (2.39.0, 2.40.0; `test_portfolios` 8), E (2.41.0–2.43.0; `test_jobs` 5, `test_roles` 20, `test_e2e_journeys` 8), güvenlik (2.44.0; `test_auth` 50); F7 sinyal kapısı: saptanmadı, yeni nesil eğitilmez. M8'e dokunulmaz | [phase-12-plan.md](phase-12-plan.md) §9; [phase-12-ux-audit.md](phase-12-ux-audit.md); [phase-12-f1-design.md](phase-12-f1-design.md); [phase-12-f2-candidates.md](phase-12-f2-candidates.md) §6; [phase-12-m9-prereg.md](phase-12-m9-prereg.md); [phase-12-b3-journey.md](phase-12-b3-journey.md); [phase-12-d1-design.md](phase-12-d1-design.md); [phase-12-f7-signal-gate.md](phase-12-f7-signal-gate.md) | Açık maddeler plan §9.2.36: marj denetimi (2027-01-08…14), M9'un ilk günü (2027-01-04), M8 ileri okuması (126 seans dolunca), M9 ara bakışı ve okuması; altı çekirdek dosya M9 okumasına kadar değişmez |
| Sunucu dağıtımı (VDS, CI/CD) | **çalışıyor (v2.44.1, 2026-12-22)**: `https://rl.softdevcan.com` (Cloudflare → Nginx Proxy Manager → `rltrading:8000`); PR'da imaj + `/health` + oturumsuz `/api` 401 (`ci.yml`); `v*.*.*` etiketiyle GHCR + SSH dağıtımı, sağlıksız sürümde geri dönüş. M8 ileri veri defterinin tek yazarı VDS (2026-11-25, beyanla devir: dikkatli iki kolda float32 son basamak farkı; Faz 11 §3.12) | [ci-cd.md](../deployment/ci-cd.md) §5; [phase-11-integration-plan.md](phase-11-integration-plan.md) §3.12 | Yedeğin VDS'den çekilmesi; CI'a veri gerektirmeyen Python testleri |
| Canlı karar paritesi (K13) | arşivle kapandı (eski hat yayında değil, Faz 12 E; kod geri alınırsa açık) | Faz 10 plan §6 | Karar katmanında |
| Y30 SHAP ucu, Y31 altın birimi | arşivle kapandı (tahmin uçları yayında değil, Faz 12 E; kod geri alınırsa açık) | `prediction/CLAUDE.md` | Tez sonucu değil |
| Tez Milestone 1 (literatür) | kısmen | [roadmap.md](roadmap.md) Milestone 1 | Dört 2026 tam metni, YÖK taraması |
