# Elle girilen meta veri: rol, yayin yeri duzeltmeleri, indeks bilgisi, arsiv dosyasi.
# Rol: Z = zorunlu atif (ozgunluk siniri / dogrudan oncul) · Y = yontem kaynagi
#      B = baglam / karsilastirma (filtreye tabi) · I = ikincil (cikarilabilir)
ROLE = {
 "Ansari2024":("Z","Ana referans; tek-ajan baseline metodolojisi"),
 "Lee2020_MAPS":("B","Varlık başına ajan; MARL-portföyün temel örneği"),
 "Huang2022_MSPM":("B","Modüler varlık ajanları"),
 "Li2024_MASA":("B","Rol tabanlı ajan + piyasa gözlemcisi"),
 "Hao2025":("Z","Karma ödül (α·bireysel + (1−α)·portföy) doğrudan öncülü"),
 "Zhang2025_GAT":("Z","G2/G3/G5 en yakın finans çalışması; GAT + güvenle konsensüs"),
 "Sun2025_CAIS":("B","Hiyerarşik çok-ajanlı DRL portföy"),
 "Khemlichi2025_MPLS":("Z","G3: sektör dağıtan üst ajan — zorunlu baseline"),
 "Kim2025_MAMA":("Z","G3: varlık sınıfı başına ajan + GNN"),
 "Yan2025":("B","Sektör rotasyonu DRL"),
 "Chen2026_MARS":("B","Heterojen risk profilli ajan topluluğu"),
 "Ren2025_SAMP":("B","Dinamik gruplama; rejim bazında raporlama"),
 "Kang2025_RLBHRP":("B","Sektör–hisse iki düzeyli risk dağıtımı (G3)"),
 "Coriat2025_HARLF":("I","Konumlandırma: LLM duyarlılığı + hiyerarşik RL"),
 "Zou2025_StockMARL":("I","Konumlandırma: simülasyon platformu"),
 "Rout2026_Review":("B","Tek ajandan çok ajana sistematik derleme (2018–2025)"),
 "Hung2026_SelfAttn":("Z","YENİ — G1: portföyde öz-dikkatli MARL; tam metin okunmalı"),
 "Yuan2026_EAAI":("Z","YENİ — çok-ajanlı DRL hisse alım-satım (Q1 dergi); tam metin okunmalı"),
 "ManiShankar2026":("B","YENİ — tek vs çok ajan karşılaştırması"),
 "Ozturk2026_CWDE":("Z","YENİ — Türk dergisi; güvenle ağırlıklı DRL topluluğu (G2 ifadesi, jüri riski)"),
 "Chaudhari2026_MAETS":("I","YENİ — TNNLS iddiası Crossref'te yok; Zenodo deposu, hakemli sayılmaz"),
 "Fang2023":("Z","G1: finansta iletişim mimarisi karşılaştırmasının tek öncülü"),
 "Shi2025":("Z","G5 motivasyonu (LLM, kesitsel)"),
 "Sukhbaatar2016_CommNet":("Y","CommNet — iletişim mimarisi soy çizgisi"),
 "Foerster2016_DIAL":("Y","DIAL/RIAL — kapsam dışı bırakılan kolun kaynağı"),
 "Das2019_TarMAC":("Y","Dikkat kolunun (M4) yöntem kaynağı"),
 "Iqbal2019_MAAC":("B","Dikkatli merkezi eleştirmen"),
 "Yang2018_MeanField":("I","Büyük N için; kapsam dışı gerekçesi"),
 "Velickovic2018_GAT":("Y","GAT kolunun (M4) yöntem kaynağı"),
 "Niu2021_MAGIC":("Y","GAT tabanlı MARL iletişimi — GAT kolunun MARL öncülü"),
 "Guo2023_Email":("I","Ölçeklenebilir iletişim; 8–30 ajanda gerekmiyor"),
 "Jiang2024_Teammate":("I","Hedefli iletişim, takım arkadaşı modelleme"),
 "Hu2024_CommFormer":("B","Öğrenilen iletişim grafiği"),
 "Fan2025_GraphModeling":("I","Graf modelleme ile iş birliği"),
 "Li2025_ExpoComm":("I","Büyük ölçek seyrek topoloji; gerekmiyor"),
 "Wojtala2025_MACTAS":("I","Öz-dikkat iletişimi, ön baskı"),
 "Wittner2026_Survey":("B","İletişim derlemesi; 'genel optimum yok' argümanı"),
 "Sun2021_IMMAC":("Z","G2: içsel belirsizlik tabanlı dikkat"),
 "Yu2024_ADMAC":("Z","G2: alıcı tarafında öğrenilen güvenilirlik (ablation kolu)"),
 "Yoffe2024_DebUnc":("Z","G2: dikkat ölçekleme — log-güven önseliyle matematiksel eşdeğer"),
 "Farr2026_Herding":("B","Güven ağırlıklı birleştirmede sürüleşme (analoji)"),
 "deWitt2020_IPPO":("Y","IPPO baseline'ının kaynağı"),
 "Yu2022_MAPPO":("Y","MAPPO baseline'ı + uygulama önerileri"),
 "Terry2021_PettingZoo":("Y","Ortam API'si"),
 "Bettini2024_BenchMARL":("B","Çerçeve alternatifi (M1)"),
 "Yang2020_Ensemble":("B","A2C+PPO+DDPG topluluğu; FinRL soy çizgisi"),
 "Gao2023_StockFormer":("B","Tahmin gözlem yoluyla RL'e"),
 "Choi2024_DeepClair":("B","Önceden eğitilmiş tahminci → RL portföy"),
 "Lyu2025_RTSPnO":("B","Belirsizliğe duyarlı tahmin-ve-dağıt"),
 "Zhang2025_OPS_NeurIPS":("B","Tahmin-destekli portföy seçiminde teorik alt sınır"),
 "Kazemdehbashi2026_TATS":("Y","TATS'ın özgün kaynağı — atıf zorunlu"),
 "Torres2011_CEEMDAN":("Y","CEEMDAN özgün kaynağı"),
 "Colominas2014_ICEEMDAN":("Y","ICEEMDAN özgün kaynağı"),
 "Carnelossi2017_EMDbias":("Z","Finans verisinde EMD sızıntısı — Makale 2'nin ana dayanağı"),
 "Yang2024_EMDleak":("Y","Sızıntısız ayrıştırma stratejileri (su kalitesi verisi)"),
 "Zhang2024_RollingCEEMDAN":("Y","Kayan pencereli CEEMDAN (finans) — B5 yöntem kaynağı"),
 "Valdivieso2026_LeakNotDecomp":("B","YENİ — ayrıştır-sonra-böl sızıntı denetimi (yük tahmini), SSRN"),
 "Hewamalage2023":("Y","Tahmin değerlendirme ve sızıntı rehberi"),
 "Lones2024_Pitfalls":("B","ML tuzakları rehberi"),
 "Rahimikia2025_TSFM":("B","TSFM'ler günlük getiride GBM gerisinde"),
 "Lim2021_TFT":("Y","Kodda kullanılan TFT'nin kaynağı"),
 "Guo2017_Calibration":("Y","Sıcaklık ölçekleme + ECE (F paketi)"),
 "Moody2001":("Y","Diferansiyel Sharpe ödülü (G paketi)"),
 "Ayari2025":("B","Riske odaklı DRL değerlendirmesi; permütasyon + FDR örneği"),
 "Zhang2020_DRLTrading":("B","Maliyet duyarlılığı raporlama örneği"),
 "Millea2022_HRP":("B","DRL + HRP"),
 "LopezdePrado2016_HRP":("Y","HRP baseline'ının kaynağı"),
 "Ledoit2004_Shrinkage":("Y","Min-varyans baseline'ı için daraltmalı kovaryans"),
 "DeMiguel2009":("Z","1/N baseline'ının zorunluluk gerekçesi"),
 "Bailey2014_DSR":("Y","Deflated Sharpe — A1 altın değeri"),
 "Bailey2017_PBO":("Y","PBO/CSCV — A6"),
 "Ledoit2008_SharpeTest":("Y","Sharpe farkı testi — A3"),
 "Hansen2011_MCS":("Y","Model Confidence Set — A4"),
 "Diebold1995_DM":("Y","DM testi — A2"),
 "Diebold2015_DM20":("Y","DM'nin doğru kullanımı"),
 "Harvey1997_HLN":("Y","DM küçük örneklem düzeltmesi"),
 "NeweyWest1987":("Y","HAC varyans"),
 "Politis1994_StatBoot":("Y","Durağan bootstrap"),
 "Benjamini1995_FDR":("Y","Çoklu karşılaştırma düzeltmesi"),
 "Agarwal2021_Precipice":("Y","Tohum protokolü, IQM, katmanlı bootstrap"),
 "Henderson2018_Matters":("Y","DRL'de tohum varyansı"),
 "Jain2019_AttnNot":("Y","Dikkat yorumlanabilirliği sınırı"),
 "Wiegreffe2019_AttnNotNot":("Y","Dikkat yorumlanabilirliği testleri (M7)"),
 "Candar2022_Thesis":("Z","BIST30 tek-ajan RL öncülü — LNNS bildirisi olarak da yayımlanmış"),
 "Beyhan2026_EPFAD":("Z","BIST30 DRL portföy öncülü (G4)"),
 "Ege2024_Thesis":("B","BIST'te RL + duyarlılık (YL tezi)"),
 "Altuner2022_TJEECS":("B","BIST'te derin RL fiyat tahmini"),
 "Akyapak2025_ASYU":("B","Türk makro göstergeleriyle RL"),
 "Karacam2026_BIR":("B","Borsa İstanbul'da ters RL"),
 "SumerliSarigul2024":("I","BIST endeks tahmini (ML)"),
 "Ergenc2025":("B","BIST100 tahmini (ML)"),
 "Erdag2026":("B","BIST100: likidite + duyarlılık + makro"),
 "BIR2026_InflationSurprise":("Z","YENİ — Türkiye'de enflasyon sürprizi: TÜFE açıklanma hizalamasının (S3) gerekçesi"),
 "CBAYAR2026_Rebalancing":("B","YENİ — BIST Katılım 30'da yeniden dengeleme (1/N karşılığı)"),
 "Thongkairat2025_SET50":("B","Gelişen piyasa (SET50) örneği"),
}

# key -> (gosterilen yayin yeri, tur, kademe, yil)
VENUE = {
 "Lee2020_MAPS":("IJCAI 2020","konf. CORE A*","K2",2020),
 "Li2024_MASA":("AAMAS 2024","konf. CORE A*","K2",2024),
 "Hao2025":("ACM CIBDA 2025","konf. sıralamasız","K3",2025),
 "Chen2026_MARS":("AAAI 2026","konf. CORE A*","K2",2026),
 "Ren2025_SAMP":("arXiv","ön baskı","K4",2025),
 "Kang2025_RLBHRP":("arXiv","ön baskı","K4",2025),
 "Coriat2025_HARLF":("arXiv / SSRN","ön baskı","K4",2025),
 "Zou2025_StockMARL":("Procedia Computer Science (EMSS 2025)","bildiri serisi","K3",2025),
 "Hung2026_SelfAttn":("LNCS — IEA/AIE 2026","konf. (LNCS)","K3",2026),
 "ManiShankar2026":("LNNS","konf. (LNNS)","K3",2026),
 "Chaudhari2026_MAETS":("Zenodo (TNNLS iddiası doğrulanmadı)","depo","K4",2026),
 "Fang2023":("KDD 2023","konf. CORE A*","K2",2023),
 "Shi2025":("arXiv","ön baskı","K4",2025),
 "Sukhbaatar2016_CommNet":("NIPS 2016","konf. CORE A*","K2",2016),
 "Foerster2016_DIAL":("NIPS 2016","konf. CORE A*","K2",2016),
 "Das2019_TarMAC":("ICML 2019","konf. CORE A*","K2",2019),
 "Iqbal2019_MAAC":("ICML 2019","konf. CORE A*","K2",2019),
 "Yang2018_MeanField":("ICML 2018","konf. CORE A*","K2",2018),
 "Velickovic2018_GAT":("ICLR 2018","konf. CORE A*","K2",2018),
 "Niu2021_MAGIC":("AAMAS 2021","konf. CORE A*","K2",2021),
 "Guo2023_Email":("IJCAI 2023","konf. CORE A*","K2",2023),
 "Hu2024_CommFormer":("ICLR 2024","konf. CORE A*","K2",2024),
 "Fan2025_GraphModeling":("AAAI 2025","konf. CORE A*","K2",2025),
 "Li2025_ExpoComm":("ICLR 2025","konf. CORE A*","K2",2025),
 "Wojtala2025_MACTAS":("arXiv","ön baskı","K4",2025),
 "Wittner2026_Survey":("arXiv","ön baskı","K4",2026),
 "Sun2021_IMMAC":("AAMAS 2021 (genişletilmiş özet)","konf. özet","K3",2021),
 "Yu2024_ADMAC":("AAAI 2024","konf. CORE A*","K2",2024),
 "Yoffe2024_DebUnc":("Findings of EMNLP 2025","konf. (Findings)","K2",2025),
 "Farr2026_Herding":("arXiv","ön baskı","K4",2026),
 "deWitt2020_IPPO":("arXiv","ön baskı (çok atıflı)","K4",2020),
 "Yu2022_MAPPO":("NeurIPS 2022 (Datasets & Benchmarks)","konf. CORE A*","K2",2022),
 "Terry2021_PettingZoo":("NeurIPS 2021","konf. CORE A*","K2",2021),
 "Bettini2024_BenchMARL":("Journal of Machine Learning Research 25","dergi","K1",2024),
 "Yang2020_Ensemble":("ACM ICAIF 2020","konf. sıralamasız","K3",2020),
 "Gao2023_StockFormer":("IJCAI 2023","konf. CORE A*","K2",2023),
 "Choi2024_DeepClair":("CIKM 2024","konf. CORE A","K2",2024),
 "Lyu2025_RTSPnO":("KDD 2025 (ADS)","konf. CORE A*","K2",2025),
 "Zhang2025_OPS_NeurIPS":("NeurIPS 2025","konf. CORE A*","K2",2025),
 "Kazemdehbashi2026_TATS":("arXiv","ön baskı","K4",2026),
 "Torres2011_CEEMDAN":("ICASSP 2011","konf. CORE B","K3",2011),
 "Valdivieso2026_LeakNotDecomp":("SSRN","ön baskı","K4",2026),
 "Rahimikia2025_TSFM":("arXiv / SSRN","ön baskı","K4",2025),
 "Guo2017_Calibration":("ICML 2017","konf. CORE A*","K2",2017),
 "Agarwal2021_Precipice":("NeurIPS 2021","konf. CORE A*","K2",2021),
 "Henderson2018_Matters":("AAAI 2018","konf. CORE A*","K2",2018),
 "Jain2019_AttnNot":("NAACL 2019","konf. CORE A","K2",2019),
 "Wiegreffe2019_AttnNotNot":("EMNLP-IJCNLP 2019","konf. CORE A*","K2",2019),
 "Candar2022_Thesis":("LNNS 505 (INFUS 2022); ayrıca İTÜ YL tezi","konf. (LNNS)","K3",2022),
 "Ege2024_Thesis":("İTÜ YL tezi","tez","K4",2024),
 "Akyapak2025_ASYU":("IEEE ASYU 2025","konf. sıralamasız","K3",2025),
 "SumerliSarigul2024":("JOEEP (DergiPark)","dergi","K3",2024),
 "DeMiguel2009":("Review of Financial Studies 22","dergi","K1",2009),
 "Ledoit2004_Shrinkage":("Journal of Multivariate Analysis 88","dergi","K1",2004),
 "Bailey2017_PBO":("Journal of Computational Finance 20(4)","dergi","K1",2017),
 "Hewamalage2023":("Data Mining and Knowledge Discovery 37","dergi","K1",2023),
}

# Dergi indeksi: ISSN-L -> (indeks, dayanak). WD = Wikidata'da kayitli; B = bilgiye dayali, MJL'de dogrulanmali
# MJL = kullanicinin 2026-10-07 Clarivate Master Journal List kontrolu
INDEX = {
 "2169-3536":("SCIE","WD"), "1932-6203":("SCIE","WD"), "2045-2322":("SCIE","WD"), "2198-6053":("SCIE","WD"),
 "2369-0739":("WoS dışı (Scopus)","B"), "2079-9292":("SCIE","WD"), "2948-2992":("belirsiz (2024 ad değişikliği)","B"),
 "0952-1976":("SCIE","B"), "2636-8129":("WoS dışı (TR Dizin)","B"), "2162-237X":("SCIE","WD"),
 "0925-2312":("SCIE","WD"), "1746-8094":("SCIE","WD"), "0957-4174":("SCIE","WD"), "0927-7099":("SCIE + SSCI","WD"),
 "1384-5810":("SCIE","WD"), "2666-3899":("belirsiz (ESCI olabilir)","B"), "0169-2070":("SSCI","WD"),
 "1045-9227":("SCIE (2011'de TNNLS oldu)","B"), "1469-7688":("SCIE + SSCI","WD"),
 "2640-3943":("SCIE/SSCI değil (ESCI olabilir)","B"), "2227-7072":("ESCI","B"),
 "0095-4918":("SSCI","B"), "0047-259X":("SCIE","WD"), "0893-9454":("SSCI","B"), "1460-1559":("SSCI","WD"),
 "0927-5398":("SSCI","WD"), "0012-9682":("SSCI","B"), "0735-0015":("SSCI + SCIE","B"), "0162-1459":("SCIE","WD"),
 "1369-7412":("SCIE","WD"), "2587-151X":("WoS dışı (TR Dizin)","B"), "1300-0632":("SCIE","WD"), "2214-8450":("SSCI","WD"),
 "1213-2446":("ESCI","WD"), "1940-5979":("ESCI","WD"), "2146-2844":("WoS dışı (TR Dizin)","B"), "2227-7390":("SCIE","B"),
 "1877-0509":("WoS dışı (CPCI olabilir)","B"), "JMLR":("SCIE","B"), "JOEEP":("WoS dışı","B"),
}
# Kullanicinin MJL kontrolu (2026-10-07) yukaridaki tahminlerin uzerine yazar
INDEX.update({
 "0952-1976":("SCIE","MJL"),                       # Engineering Applications of AI
 "2948-2992":("SCIE/SSCI","MJL"),                  # Discover Computing
 "JMLR":("SCIE","MJL"),
 "2666-3899":("SCIE/SSCI","MJL"),                  # Patterns
 "1045-9227":("SCIE (bugünkü adı TNNLS)","MJL"),   # IEEE TNN -> TNNLS
 "0095-4918":("SSCI","MJL"),                       # Journal of Portfolio Management
 "2227-7072":("SCIE/SSCI","MJL"),                  # International Journal of Financial Studies
 "0012-9682":("SSCI","MJL"),                       # Econometrica
 "0735-0015":("SSCI + SCIE","MJL"),                # JBES
 "0893-9454":("SSCI","MJL"),                       # Review of Financial Studies
 "0162-1459":("SCIE","MJL"),                       # JASA
 "2369-0739":("WoS dışı","MJL"),                   # MMEP
 "2587-151X":("WoS dışı (TR Dizin)","MJL"),        # EPFAD — MJL'de yok
 "2636-8129":("WoS dışı (TR Dizin)","MJL"),        # SAUCIS — MJL'de yok
 "2146-2844":("WoS dışı (TR Dizin)","MJL"),        # Celal Bayar — MJL'de yok
 "JOEEP":("WoS dışı","MJL"),
 # The Journal of Financial Data Science (PMR, 2640-3943) MJL'de BULUNMADI; kullanicinin buldugu
 # "Journal of Finance and Data Science" ayri bir dergi (KeAi) — bkz. belge §4
 "2640-3943":("MJL'de bulunamadı (benzer adlı başka dergi var)","MJL"),
})

PDF = {
 "Lee2020_MAPS":"A_marl-portfolio/2020_Lee_MAPS_IJCAI.pdf","Huang2022_MSPM":"A_marl-portfolio/2022_Huang_MSPM_PLOSONE.pdf",
 "Li2024_MASA":"A_marl-portfolio/2024_Li_MASA.pdf","Kang2025_RLBHRP":"A_marl-portfolio/2025_Kang_RL-BHRP.pdf",
 "Ren2025_SAMP":"A_marl-portfolio/2025_Ren_SAMP-HDRL.pdf","Sun2025_CAIS":"A_marl-portfolio/2025_Sun_HierMARL_CAIS.pdf",
 "Zhang2025_GAT":"A_marl-portfolio/2025_Zhang_GAT-HMARL_SciRep.pdf","Chen2026_MARS":"A_marl-portfolio/2026_Chen_MARS.pdf",
 "Rout2026_Review":"A_marl-portfolio/2026_Rout_SystematicReview_DiscoverComputing.pdf",
 "Sukhbaatar2016_CommNet":"B_marl-comm/2016_Sukhbaatar_CommNet.pdf","Foerster2016_DIAL":"B_marl-comm/2016_Foerster_DIAL.pdf",
 "Velickovic2018_GAT":"B_marl-comm/2018_Velickovic_GAT.pdf","Yang2018_MeanField":"B_marl-comm/2018_Yang_MeanField.pdf",
 "Das2019_TarMAC":"B_marl-comm/2019_Das_TarMAC.pdf","Iqbal2019_MAAC":"B_marl-comm/2019_Iqbal_MAAC.pdf",
 "Niu2021_MAGIC":"B_marl-comm/2021_Niu_MAGIC_AAMAS.pdf","Sun2021_IMMAC":"B_marl-comm/2021_Sun_IMMAC_AAMAS.pdf",
 "Fang2023":"B_marl-comm/2023_Fang_IntentionComm_KDD.pdf","Guo2023_Email":"B_marl-comm/2023_Guo_EmailMechanism_IJCAI.pdf",
 "Hu2024_CommFormer":"B_marl-comm/2024_Hu_CommFormer.pdf","Yoffe2024_DebUnc":"B_marl-comm/2024_Yoffe_DebUnc.pdf",
 "Yu2024_ADMAC":"B_marl-comm/2024_Yu_ADMAC.pdf","Li2025_ExpoComm":"B_marl-comm/2025_Li_ExpoComm.pdf",
 "Shi2025":"B_marl-comm/2025_Shi_MarketDependentComm.pdf","Wojtala2025_MACTAS":"B_marl-comm/2025_Wojtala_MACTAS.pdf",
 "Farr2026_Herding":"B_marl-comm/2026_Farr_EpistemicHerding.pdf","Wittner2026_Survey":"B_marl-comm/2026_Wittner_CommSurvey.pdf",
 "deWitt2020_IPPO":"C_marl-algo/2020_deWitt_IPPO.pdf","Terry2021_PettingZoo":"C_marl-algo/2021_Terry_PettingZoo.pdf",
 "Yu2022_MAPPO":"C_marl-algo/2022_Yu_MAPPO.pdf","Bettini2024_BenchMARL":"C_marl-algo/2024_Bettini_BenchMARL_JMLR.pdf",
 "Yang2020_Ensemble":"D_pred-rl/2020_Yang_EnsembleStrategy_ICAIF.pdf","Gao2023_StockFormer":"D_pred-rl/2023_Gao_StockFormer_IJCAI.pdf",
 "Choi2024_DeepClair":"D_pred-rl/2024_Choi_DeepClair.pdf","Lyu2025_RTSPnO":"D_pred-rl/2025_Lyu_RTS-PnO.pdf",
 "Zhang2025_OPS_NeurIPS":"D_pred-rl/2025_Zhang_OnlinePortfolioPredictions_NeurIPS.pdf",
 "Diebold2015_DM20":"E_forecast-leakage/2015_Diebold_DM-TwentyYearsLater.pdf","Guo2017_Calibration":"E_forecast-leakage/2017_Guo_Calibration_ICML.pdf",
 "Hewamalage2023":"E_forecast-leakage/2023_Hewamalage_ForecastPitfalls_DMKD.pdf","Lones2024_Pitfalls":"E_forecast-leakage/2024_Lones_MLPitfalls.pdf",
 "Yang2024_EMDleak":"E_forecast-leakage/2024_Yang_EMD-Leakage_SciRep.pdf","Rahimikia2025_TSFM":"E_forecast-leakage/2025_Rahimikia_TSFM-Finance.pdf",
 "Kazemdehbashi2026_TATS":"E_forecast-leakage/2026_Kazemdehbashi_TATS.pdf","Zhang2020_DRLTrading":"F_regime-reward/2020_Zhang_DRL-Trading-Costs.pdf",
 "Ledoit2008_SharpeTest":"G_evaluation/2008_LedoitWolf_SharpeTest_WP.pdf","Bailey2014_DSR":"G_evaluation/2014_Bailey_DeflatedSharpe.pdf",
 "Bailey2017_PBO":"G_evaluation/2017_Bailey_PBO.pdf","Henderson2018_Matters":"G_evaluation/2018_Henderson_DRL-Matters.pdf",
 "Agarwal2021_Precipice":"G_evaluation/2021_Agarwal_StatisticalPrecipice.pdf",
 "Jain2019_AttnNot":"H_xai/2019_Jain_AttentionNotExplanation.pdf","Wiegreffe2019_AttnNotNot":"H_xai/2019_Wiegreffe_AttentionNotNotExplanation.pdf",
}

# Bu turda duzeltilen DOI'ler
DOI_OVERRIDE = {
 "Yoffe2024_DebUnc":"10.18653/v1/2025.findings-emnlp.1265",
 "Candar2022_Thesis":"10.1007/978-3-031-09176-6_16",
 "Zou2025_StockMARL":"10.1016/j.procs.2025.12.091",
 "Yu2022_MAPPO":"10.52202/068431-1787",
}

# OpenAlex'in cozemedigi kayitlar
MANUAL = {
 "Hansen2011_MCS": dict(authors=["Peter R. Hansen","Asger Lunde","James M. Nason"]),
 "Velickovic2018_GAT": dict(title="Graph Attention Networks", authors=["Petar Veličković","Guillem Cucurull","Arantxa Casanova","Adriana Romero","Pietro Liò","Yoshua Bengio"],
     keywords=["graph neural networks","attention mechanism","node classification","masked self-attention"], url="https://arxiv.org/abs/1710.10903", oa=None),
 "deWitt2020_IPPO": dict(title="Is Independent Learning All You Need in the StarCraft Multi-Agent Challenge?", authors=["Christian Schroeder de Witt","Tarun Gupta","Denys Makoviichuk","Viktor Makoviychuk","Philip H. S. Torr","Mingfei Sun","Shimon Whiteson"],
     keywords=["independent PPO","cooperative multi-agent reinforcement learning","centralized training decentralized execution","StarCraft Multi-Agent Challenge"], url="https://arxiv.org/abs/2011.09533", oa=183),
 "SumerliSarigul2024": dict(title="Stock Market Index Prediction Using Machine Learning Techniques: Application of BIST Indices", authors=["Sevgi Sümerli Sarıgül","Rabia Aldemir","Hüseyin Uzunoğlu"],
     keywords=["BIST indices","machine learning","index prediction"], url="https://dergipark.org.tr/en/search?q=Stock+Market+Index+Prediction+BIST+Indices", oa=None, issn="JOEEP"),
}

# ===== Tur 2 (2026-10-07): kapsam denetimi + ileri atif taramasi ile eklenenler =====
ROLE.update({
 "Sattar2025_RMS":("Z","Ansari ekibinin devam çalışması (Gillani, Bukhari); 'RMS' = Reports+Max drawdown+Sentiment — tez-final'deki 'Root Mean Square' yorumunu düzeltir"),
 "Pippas2025_CSUR":("B","RL'in nicel finanstaki evrimi — 167 yayın, çok-ajan dahil (ACM CSUR)"),
 "Wang2025_ESWAsurvey":("B","Yatırım kararında RL — güncel derleme"),
 "Hambly2023_MF":("B","Finansta RL — kapsamlı derleme (Mathematical Finance)"),
 "Jiang2017_DRLPortfolio":("B","DRL portföy yönetiminin temel çalışması (EIIE)"),
 "Deng2017_TNNLS":("B","Doğrudan derin RL ile işlem — erken temel çalışma"),
 "Theate2021_ESWA":("B","DRL algoritmik işlem; değerlendirme metodolojisi"),
 "Liu2021_FinRL":("B","FinRL çerçevesi — Yang vd. 2020'nin devamı"),
 "Schulman2017_PPO":("Y","PPO — kodda kullanılan algoritma"),
 "Mnih2016_A3C":("Y","A2C/A3C — kodda kullanılan algoritma"),
 "Fujimoto2018_TD3":("Y","TD3 — kodda kullanılan algoritma"),
 "Lillicrap2016_DDPG":("Y","DDPG — TD3'ün temeli; BIST öncüllerinin (Beyhan, Candar) algoritması"),
 "Raffin2021_SB3":("Y","Stable-Baselines3 — tek-ajan RL uygulaması"),
 "Towers2024_Gymnasium":("Y","Gymnasium ortam API'si"),
 "Lowe2017_MADDPG":("Y","CTDE paradigmasının kaynağı"),
 "Rashid2020_QMIX":("B","Değer ayrıştırmalı işbirlikçi MARL"),
 "Foerster2018_COMA":("Y","Kredi ataması / karşı-olgusal temel — karma ödül ve M7 mesaj maskeleme gerekçesi"),
 "Christianos2021_SePS":("Y","Parametre paylaşımı — sektör ajanlarında paylaşım kararı"),
 "Liang2018_RLlib":("Y","RLlib — M1 çerçeve adayı"),
 "Fey2019_PyG":("Y","PyTorch Geometric — GAT kolu uygulaması"),
 "HernandezLeal2019_Survey":("B","Çok-ajanlı derin RL derlemesi; durağan olmama"),
 "Gronauer2022_Survey":("B","Çok-ajanlı derin RL derlemesi"),
 "Zhu2024_CommSurvey":("Z","İletişimli MARL derlemesi — G1 konumlandırmasının dayanağı"),
 "Lin2025_CAROC":("Z","YENİ — güvenilirlik ağırlıklı seçici iletişim (G2'ye yakın)"),
 "Hu2026_CommFormerTKDE":("B","CommFormer'ın dergi sürümü (TKDE)"),
 "Vaswani2017_Attention":("Y","Ölçekli nokta çarpımı dikkat — dikkat kolu ve G2 mekanizmasının temeli"),
 "Mantegna1999_Hierarchy":("Y","Korelasyon tabanlı hisse grafı — GAT kolunda graf kurulumu"),
 "Feng2019_RelationalRank":("B","Hisse ilişki grafıyla tahmin (TOIS)"),
 "Chen2016_XGBoost":("Y","XGBoost — topluluk bileşeni + TATS sınıflandırıcısı"),
 "Ke2017_LightGBM":("Y","LightGBM — topluluk bileşeni"),
 "Prokhorenkova2018_CatBoost":("Y","CatBoost — topluluk bileşeni"),
 "Hochreiter1997_LSTM":("Y","LSTM — BiLSTM bileşeninin temeli"),
 "Schuster1997_BiRNN":("Y","Çift yönlü RNN"),
 "Graves2005_BiLSTM":("Y","BiLSTM"),
 "Wolpert1992_Stacking":("Y","Stacking meta-öğrenicinin özgün kaynağı"),
 "Breiman1996_StackedReg":("B","Stacked regression (Ridge meta-öğrenici gerekçesi)"),
 "Hoerl1970_Ridge":("Y","Ridge meta-öğrenici"),
 "Breiman2001_RF":("Y","Permütasyon önemi (özellik seçimi)"),
 "Kraskov2004_MI":("Y","Karşılıklı bilgi kestirimi (özellik seçimi)"),
 "Ross2014_MI":("Y","Karışık tip karşılıklı bilgi (scikit-learn uygulaması)"),
 "Akiba2019_Optuna":("Y","Optuna HPO"),
 "Bergstra2011_TPE":("Y","TPE örnekleyici"),
 "Bergmeir2012_TSCV":("Y","Zaman serisinde çapraz doğrulama"),
 "Bergmeir2018_TSCV":("Y","Zaman serisinde CV geçerliliği"),
 "Lundberg2017_SHAP":("Y","SHAP"),
 "Lundberg2020_TreeSHAP":("Y","TreeSHAP"),
 "Gu2020_MLAssetPricing":("B","Finansta ML'in referans çalışması"),
 "Fischer2018_LSTMFinance":("B","Finansta LSTM — referans çalışma"),
 "Huang1998_EMD":("Y","EMD'nin özgün kaynağı"),
 "Wu2009_EEMD":("Y","EEMD — CEEMDAN'ın öncülü"),
 "Xiong2025_OneTimeDenoise":("Z","YENİ — hisse tahmininde tek seferlik gürültü giderme sızıntısı; Makale 2'nin en yakın finans öncülü"),
 "Pang2025_WindLeak":("B","Ön işlemede gelecek veri sızıntısı (rüzgâr)"),
 "Kapoor2023_Leakage":("Y","Sızıntı taksonomisi — B0 kesme değişmezliği testinin gerekçesi"),
 "LopezdePrado2018_AFML":("Y","Purge/embargo, CPCV — walk-forward tasarımının kaynağı"),
 "Croushore2001_RealTime":("Y","Gerçek zamanlı (açıklanma tarihli) makro veri — S3"),
 "NiculescuMizil2005_Calib":("Y","Olasılık kalibrasyonu (Platt / izotonik)"),
 "Naeini2015_ECE":("Y","ECE'nin kaynağı"),
 "Brier1950":("Y","Brier skoru"),
 "Markowitz1952":("Y","Ortalama-varyans portföy kuramı"),
 "Sharpe1966":("Y","Sharpe oranı"),
 "Sortino1994":("Y","Sortino oranı"),
 "Lo2002_SharpeStats":("Y","Sharpe'ın istatistiği ve yıllıklandırma (otokorelasyon)"),
 "Kelly1956":("Y","Kelly kriteri"),
 "MacLean2010_Kelly":("B","Kelly'nin iyi/kötü özellikleri — çeyrek-Kelly gerekçesi"),
 "Kritzman2010_Turbulence":("Y","Türbülans indeksi (teknik gösterge seti)"),
 "Hamilton1989_Regime":("Y","Markov rejim değişimi — HMM rejim etiketi"),
 "Ang2002_RegimeAlloc":("B","Rejime bağlı varlık dağılımı"),
 "Nystrup2018_HMMPortfolio":("B","Gizli rejimlerde dinamik portföy"),
 "Akhmedov2026_ConfReward":("B","YENİ — RL işleminde güven tahmini (ödül şekillendirme yoluyla; iletişim değil)"),
 "Harvey2016_CrossSection":("Z","Finansta çoklu test — DSR/FDR zorunluluğunun gerekçesi"),
 "White2000_RealityCheck":("B","Veri madenciliği için Reality Check"),
 "Hansen2005_SPA":("B","Üstün tahmin yeteneği testi"),
 "Brown1992_Survivorship":("Y","Hayatta kalma yanlılığı — D5"),
 "Bekaert1997_EMVol":("B","Gelişen piyasa oynaklığı — EM'e özgü dinamik gerekçesi"),
 # 2026-12-01 (tez Bölüm 2-3 taslakları): künyeler OpenLibrary ISBN / arXiv + OpenAlex (DBLP: ICLR 2016) / OpenAlex ile doğrulandı
 "Sutton2018_RLBook":("Y","MDP, değer fonksiyonu, politika gradyanı teoremi — RL temel tanımlarının kaynağı (ders kitabı)"),
 "Schulman2016_GAE":("Y","Genelleştirilmiş avantaj kestirimi (GAE) — MAPPO eğitiminde kullanılan avantaj kestiricisi"),
 "Holm1979":("Y","Holm sıralı reddetme — M8 ikincil karşıtlıklarının (H2, H3) çoklu test düzeltmesi"),
})

VENUE.update({
 "Jiang2017_DRLPortfolio":("arXiv","ön baskı (çok atıflı)","K4",2017),
 "Liu2021_FinRL":("ACM ICAIF 2021","konf. sıralamasız","K3",2021),
 "Schulman2017_PPO":("arXiv","ön baskı (çok atıflı)","K4",2017),
 "Mnih2016_A3C":("ICML 2016","konf. CORE A*","K2",2016),
 "Fujimoto2018_TD3":("ICML 2018","konf. CORE A*","K2",2018),
 "Lillicrap2016_DDPG":("ICLR 2016","konf. CORE A*","K2",2016),
 "Towers2024_Gymnasium":("arXiv","ön baskı","K4",2024),
 "Lowe2017_MADDPG":("NeurIPS 2017","konf. CORE A*","K2",2017),
 "Rashid2020_QMIX":("Journal of Machine Learning Research 21","dergi","K1",2020),
 "Foerster2018_COMA":("AAAI 2018","konf. CORE A*","K2",2018),
 "Christianos2021_SePS":("ICML 2021","konf. CORE A*","K2",2021),
 "Liang2018_RLlib":("ICML 2018","konf. CORE A*","K2",2018),
 "Fey2019_PyG":("ICLR 2019 RLGM Workshop","çalıştay","K3",2019),
 "Vaswani2017_Attention":("NeurIPS 2017","konf. CORE A*","K2",2017),
 "Chen2016_XGBoost":("KDD 2016","konf. CORE A*","K2",2016),
 "Ke2017_LightGBM":("NeurIPS 2017","konf. CORE A*","K2",2017),
 "Prokhorenkova2018_CatBoost":("NeurIPS 2018","konf. CORE A*","K2",2018),
 "Akiba2019_Optuna":("KDD 2019","konf. CORE A*","K2",2019),
 "Bergstra2011_TPE":("NeurIPS 2011","konf. CORE A*","K2",2011),
 "Lundberg2017_SHAP":("NeurIPS 2017","konf. CORE A*","K2",2017),
 "NiculescuMizil2005_Calib":("ICML 2005","konf. CORE A*","K2",2005),
 "Naeini2015_ECE":("AAAI 2015","konf. CORE A*","K2",2015),
 "LopezdePrado2018_AFML":("Kitap — Wiley, ISBN 978-1-119-48208-6","kitap","K3",2018),
 "Sutton2018_RLBook":("Kitap — MIT Press (Bradford), 2. baskı, ISBN 978-0-262-03924-6","kitap","K3",2018),
 "Schulman2016_GAE":("ICLR 2016","konf. CORE A*","K2",2016),
 "Holm1979":("Scandinavian Journal of Statistics 6, 65–70","dergi","K1",1979),
})

YEAR = {
 "Deng2017_TNNLS":2017, "Gronauer2022_Survey":2022, "Bergmeir2018_TSCV":2018, "Fischer2018_LSTMFinance":2018,
 "Nystrup2018_HMMPortfolio":2018, "Harvey2016_CrossSection":2016, "Wu2009_EEMD":2009, "Theate2021_ESWA":2021,
 "Hambly2023_MF":2023, "Pippas2025_CSUR":2025, "Ledoit2004_Shrinkage":2004, "DeMiguel2009":2009,
 "Bailey2017_PBO":2017, "Hewamalage2023":2023, "Bekaert1997_EMVol":1997, "Zhu2024_CommSurvey":2024,
}

INDEX.update({
 "0360-0300":("SCIE","WD"), "0960-1627":("SCIE + SSCI","WD"), "1532-4435":("SCIE","MJL"), "1387-2532":("SCIE","WD"),
 "0269-2821":("SCIE","WD"), "0308-1079":("SCIE","WD"), "1041-4347":("SCIE","WD"), "1434-6028":("SCIE","WD"),
 "1046-8188":("SCIE","WD"), "0899-7667":("SCIE","WD"), "1053-587X":("SCIE","WD"), "0893-6080":("SCIE","WD"),
 "0885-6125":("SCIE","WD"), "0040-1706":("SCIE","WD"), "1539-3755":("SCIE","WD"), "0020-0255":("SCIE","B"),
 "0167-9473":("SCIE","WD"), "2522-5839":("SCIE","B"), "0377-2217":("SCIE","WD"), "1364-5021":("SCIE","B"),
 "1793-7175":("WoS dışı olabilir","B"), "0924-669X":("SCIE","WD"), "0307-904X":("SCIE","WD"), "0304-4076":("SCIE + SSCI","WD"),
 "0027-0644":("SCIE","WD"), "0022-1082":("SSCI","B"), "0021-9398":("SSCI (dergi 2006'da kapandı)","B"),
 "1068-0896":("WoS dışı olabilir","B"), "0015-198X":("SSCI","WD"), "0005-8580":("tarihsel (dergi 1983'te kapandı)","B"),
 "0304-405X":("SSCI","B"),
 "0303-6898":("SCIE","B"),  # Scandinavian Journal of Statistics (Holm1979); MJL teyidi bekliyor
})

MANUAL.update({
 "Schulman2017_PPO": dict(title="Proximal Policy Optimization Algorithms", authors=["John Schulman","Filip Wolski","Prafulla Dhariwal","Alec Radford","Oleg Klimov"],
     keywords=["policy gradient","trust region","clipped surrogate objective","reinforcement learning"], url="https://arxiv.org/abs/1707.06347", oa=None),
 "Vaswani2017_Attention": dict(title="Attention Is All You Need", authors=["Ashish Vaswani","Noam Shazeer","Niki Parmar","Jakob Uszkoreit","Llion Jones","Aidan N. Gomez","Łukasz Kaiser","Illia Polosukhin"],
     keywords=["transformer","scaled dot-product attention","multi-head attention","sequence modeling"], url="https://arxiv.org/abs/1706.03762", oa=None),
 "LopezdePrado2018_AFML": dict(title="Advances in Financial Machine Learning", authors=["Marcos López de Prado"],
     keywords=["financial machine learning","purged cross-validation","embargo","backtest overfitting","meta-labeling"],
     url="https://www.wiley.com/en-us/Advances+in+Financial+Machine+Learning-p-9781119482086", oa=None),
 "Sutton2018_RLBook": dict(title="Reinforcement Learning: An Introduction (2nd ed.)", authors=["Richard S. Sutton","Andrew G. Barto"],
     keywords=["Markov decision process","value function","temporal difference","policy gradient"],
     url="https://openlibrary.org/isbn/9780262039246", oa=None),  # OpenAlex'te 2. baski kaydi yok (yalniz 1998)
 "Holm1979": dict(title="A Simple Sequentially Rejective Multiple Test Procedure", authors=["Sture Holm"],
     keywords=["multiple testing","Bonferroni","sequentially rejective","family-wise error rate"],
     url="https://openalex.org/W2121044470"),
})
DOI_OVERRIDE.update({"LopezdePrado2018_AFML": "", "Schulman2017_PPO": "", "Vaswani2017_Attention": "",
                     "Sutton2018_RLBook": "", "Holm1979": ""})

PDF.update({
 "Lowe2017_MADDPG":"C_marl-algo/2017_Lowe_MADDPG.pdf","Rashid2020_QMIX":"C_marl-algo/2020_Rashid_QMIX_JMLR.pdf",
 "Foerster2018_COMA":"C_marl-algo/2018_Foerster_COMA.pdf","Christianos2021_SePS":"C_marl-algo/2021_Christianos_SePS.pdf",
 "Liang2018_RLlib":"C_marl-algo/2018_Liang_RLlib.pdf","Fey2019_PyG":"C_marl-algo/2019_Fey_PyG.pdf",
 "Schulman2017_PPO":"J_single-drl/2017_Schulman_PPO.pdf","Mnih2016_A3C":"J_single-drl/2016_Mnih_A3C.pdf",
 "Fujimoto2018_TD3":"J_single-drl/2018_Fujimoto_TD3.pdf","Lillicrap2016_DDPG":"J_single-drl/2016_Lillicrap_DDPG.pdf",
 "Towers2024_Gymnasium":"J_single-drl/2024_Towers_Gymnasium.pdf","Jiang2017_DRLPortfolio":"J_single-drl/2017_Jiang_DRLPortfolio.pdf",
 "Hambly2023_MF":"J_single-drl/2023_Hambly_RLFinance_MF.pdf","Liu2021_FinRL":"J_single-drl/2021_Liu_FinRL_ICAIF.pdf",
 "Pippas2025_CSUR":"J_single-drl/2025_Pippas_RLQuantFinance_CSUR.pdf","Vaswani2017_Attention":"B_marl-comm/2017_Vaswani_Attention.pdf",
 "Zhu2024_CommSurvey":"B_marl-comm/2024_Zhu_CommSurvey_JAAMAS.pdf","Feng2019_RelationalRank":"B_marl-comm/2019_Feng_RelationalRank_TOIS.pdf",
 "Prokhorenkova2018_CatBoost":"K_pred-models/2018_Prokhorenkova_CatBoost.pdf","Lundberg2017_SHAP":"K_pred-models/2017_Lundberg_SHAP.pdf",
 "Lundberg2020_TreeSHAP":"K_pred-models/2020_Lundberg_TreeSHAP_NMI.pdf","Chen2016_XGBoost":"K_pred-models/2016_Chen_XGBoost.pdf",
 "Akiba2019_Optuna":"K_pred-models/2019_Akiba_Optuna.pdf","Kraskov2004_MI":"K_pred-models/2004_Kraskov_MI.pdf",
 "Ross2014_MI":"K_pred-models/2014_Ross_MI_PLOSONE.pdf","Kapoor2023_Leakage":"E_forecast-leakage/2023_Kapoor_Leakage_Patterns.pdf",
 "Diebold2015_DM20":"E_forecast-leakage/2015_Diebold_DM-TwentyYearsLater.pdf",
})

ROLE["Yang2018_MeanField"] = ("B", "Büyük N için ortalama alan — iletişim tablosunda kapsam dışı gerekçesi")

# Faz 9 / R1 secim protokolu (2026-11-13; kunyeler Crossref / jmlr.org / PMLR + arXiv API ile
# dogrulandi, gerekceler OZETTEN — tam metin okunmadi)
ROLE.update({
 "Varma2006_CVBias":("Y","R1 — ayarı CV ile seçilmiş modelin CV hata tahmini belirgin yanlı; iç içe CV (özetten; tam metin okunmalı)"),
 "Cawley2010_SelectionBias":("Y","R1 — model seçim ölçütüne aşırı uyum ve değerlendirmede seçim yanlılığı (özetten; tam metin okunmalı)"),
 "Eimer2023_RLHPO":("Y","R1 — RL HPO'da ayar ve sınama tohumlarının ayrılması (özetten; tam metin okunmalı)"),
})
VENUE.update({
 "Cawley2010_SelectionBias":("Journal of Machine Learning Research 11","dergi","K1",2010),
 "Eimer2023_RLHPO":("ICML 2023 (PMLR 202)","konf. CORE A*","K2",2023),
 "Khemlichi2025_MPLS":("Mathematical Modelling of Engineering Problems","dergi","K3",2025),  # OpenAlex adi yanlis ("and"); Crossref + DOI oneki mmep
})
INDEX.update({
 "1471-2105":("SCIE","B"),   # BMC Bioinformatics — MJL'de dogrulanmali
})

# BibTeX'e ozel alan duzeltmeleri (tablo metnini degistirmez). gen_final.py genel kurali
# (dergi adindan cilt/sayi/sayfa, "Kitap — Yayinci, ..." -> yayinci) ve kunye.json cozemeyen kayitlar icin.
BIB = {
 "DeMiguel2009": {"title": "Optimal Versus Naive Diversification: How Inefficient is the 1/N Portfolio Strategy?"},  # kaynakta 1/<i>N</i>
 "Bailey2017_PBO": {"pages": "39--69"},  # yayıncı sayfası (risk.net): 20(4), Nisan 2017
 "Hamilton1989_Regime": {"pages": "357--384"},  # JSTOR kaydı yalnız ilk sayfayı verir; IDEAS/RePEc
 "Khemlichi2025_MPLS": {"pages": "1959--1970"},  # yayıncı sayfası (iieta.org)
 "NeweyWest1987": {"pages": "703--708"},  # IDEAS/RePEc
 "Sharpe1966": {"pages": "119--138"},  # Sun2025_CAIS'in Crossref'teki kaynakça kaydı
 "Beyhan2026_EPFAD": {"journal": "Ekonomi, Politika & Finans Araştırmaları Dergisi"},  # makalenin ilk sayfası; kayıtta Türkçe harfler yok
 "NiculescuMizil2005_Calib": {"booktitle": "Proceedings of the 22nd International Conference on Machine Learning"},
 "Fey2019_PyG": {"booktitle": "ICLR 2019 Workshop on Representation Learning on Graphs and Manifolds"},  # arXiv yorumu + rlgm.github.io
 "Candar2022_Thesis": {"booktitle": "Intelligent and Fuzzy Systems (INFUS 2022), LNNS 505"},
 "Hung2026_SelfAttn": {"booktitle": "IEA/AIE 2026, LNCS"},
}
