<!-- Kok CLAUDE.md'den tasindi (2026-11-14). Bu dizindeki bir dosyaya dokununca yuklenir. -->

# CLAUDE.md — data/ (veri hatti)

**RL veri kapisi, ham panel, tam yeniden indirme ve fiyat olcegi kurallari `env/CLAUDE.md` -> "Veri butunlugu"** (RL tarafinda tek kaynak).

## Data pipeline
```
# RL pipeline
yfinance → data_fetcher.py → technical_indicators.py → trading_env.py → SB3 model

# Tahmin pipeline
yfinance       → data_fetcher.py       ─┐
TCMB EVDS      → macro_fetcher.py      ─┤→ feature_engineer.py → feature_selector.py
yfinance       → fundamental_fetcher.py─┤
borsapy/yf     → gold_fetcher.py       ─┘
                                         → trainer.py (walk-forward + purge/embargo)
                                         → models/ (XGB + LGBM + CatBoost + BiLSTM + TFT)
                                         → ensemble.py (stacking meta-learner)
                                         → evaluator.py → trading_env.py (RL obs space)
```

## Sembol evreni (Faz 9 E0, Y11/K7)
- Tek kaynak `data/universe/bist30_panel.json` (RL panelinin 30 hissesi, panel sirasiyla; GERCEK
  BIST-30 uyeligi DEGIL). `BIST30_SYMBOLS`, `STOCK_INFO`, pano listeleri ve egitim rotasinin varsayilan
  cekimi buradan. Elle liste yazma; evren degisirse `scripts/freeze_universe.py` YENI surum adiyla.
- Sektor (E2, Y5): `data/universe/sectors.csv` — KAP 'Sektorler' gomulu verisinden (`scripts/build_sectors.py`),
  satir basina URL + erisim tarihi + ham sayfa SHA-256; `load_sector_groups()`. Grup = KAP alt sektoru,
  evrende <2 uyeli olanlar DIGER (8 grup). Ham KAP/Borsa sayfalari `data/universe/sources/` (gitignore).
- Tarihsel uyelik (E1, suruyor): `scripts/build_membership.py` (index/nodes/fetch/parse/chain/exposure). `/node/<id>`
  301 ile kanonik slug'a yonlenir (slug tahmini gereksiz); 54/54 ceyrek -> `bist30_changes.csv`, eski bicim ad->kod
  `bist_name_map.csv` (birebir unvan esitligi, onek YOK; kullanici onayladi 2026-11-15). `chain` ihlalde uyelik YAZMAZ (`--provisional`: GECICI;
  meta `bist30_membership_meta.json` -> `unknown_intervals`: ihlal basina [d, payin SONRAKI kaydi), segment degil). `universe_mask(date, mode=)`:
  'strict' (varsayilan; bilinmeyen gun None — su an hep None), 'count_checked' (SEZGISEL, yalniz sayi denetimi), 'raw'.
  Tutarlilik dogruluk degil (donem ici takas sayiyi bozmaz). Duyurudaki `(*)` dipnotu = donem ici olay ADAYI
  (`bist30_footnotes.csv`; #11503 DOHOL 21/06/2017) — `_norm_name` isareti dusurur, `marked` sutunu tutar. Donem ici olay listesi (`bist30_events.csv`) E1'in SON adimi. Donem ici olaylar sitede yok/bos govde -> KAP (plan §9.21). Capa
  `data/universe/bist30_anchor.json` = BUGUNKU BIST 30 (KAP XU030); panelin 6 hissesi bugun endekste degil.
  **Arama/WebFetch tablo ozetini kanit sayma** (HALKB 'alinan' okundu, ham tabloda yedek); yalniz ham tablodan.
  Borsa Istanbul duyuru URL'sinde slug zorunlu (yanlis slug 404); TR liste sayfasi statik, sayfalama JS.
- **KAP VYK API (MKK, E1 donem ici olaylar):** `data/kap_api.py` — `.env` `KAP_API_KEY` + `KAP_API_SECRET`, HTTP Basic
  (test gecidi `apigwdev.mkk.com.tr`'de dogrulandi; `generateToken` uretim icin). Dakikada 6 cagri (`MIN_INTERVAL` 10,5 sn).
  Ham yanit `data/universe/sources/kap_api/` (gitignore). **Test gecidinde veri 2023-01-02'den basliyor** (2017-2018 yok).
  Borsa Istanbul sirket kimligi 49. `/disclosures` 50'lik sayfa, ER005 = o indeksten sonra bildirim yok (hata degil).
  Test gecidi YALNIZ 2023-01-03..2023-12-29. Olaylar `scripts/build_kap_index_events.py` -> `bist30_kap_events.csv` (2023'te 0)
  + `bist30_kap_scan.json` (ceyreklik PDF capraz denetimi 4/4). HTML base64 UTF-8; ek Java byte[] sarmali (`_unwrap_java_bytes`).

## data_fetcher.py özellikleri
- `fetch_stock_data()`: Retry (exponential backoff) + class-level cache + coverage check (%80)
- **Ortak panel kuralları `data/panel_update.py` (Faz 12 C2 + P8):** `raw_stock_data.csv` ve `stock_data_with_indicators.csv`
  tek ortak kopyadır. `save_data` bu iki dosyayı daraltan yazmayı (hisse düşer, geçmiş kısalır, son gün geri gider)
  `PanelShrinkError` ile reddeder; yazma geçici dosya + `os.replace`. Bilerek daraltmak için dosyayı elle taşı, korumayı gevşetme.
- `fetch_incremental()`: her hisse KENDİ son gününden devam eder; dosyada olmayan hisse panelin başından çekilir. Çekim 20 gün
  örtüşür; örtüşen kapanış farklıysa (yfinance temettü/bölünmede geçmişi yeniden ölçekler) hissenin serisi baştan iner (D5)
- `fetch_full()`: istenen hisseleri baştan indirir; istenmeyen, çekilemeyen ya da kısa gelen hissenin eski satırları kalır ve
  raporlanır. Başlangıç `BIST_FETCH_START`'tan (2012-01-01 = RL penceresi + 252 seans bağlam + ısınma) geç olamaz
- `fetch_stock_data()` eksik sonucu önbelleğe koymaz; `PANEL_LOCK` yalnız oku-birleştir-yaz adımında tutulur, ağda değil
- `panel_update.readiness()`: "RL/MARL eğitimine hazır mı?"; Veri sayfası ve `/data/status` (`bist_stocks.readiness`) gösterir
- `get_source_status()`: son tarih, eksik gün, hisse bazında son gün (`symbol_last_dates`)
- `clean_data(leading='bfill')`: ffill → bas NaN satirlar ('bfill' varsayilan: gelecek degerle
  doldur | 'drop': at; B7) → negatif fiyat temizleme, sembol bazli. Ham panelde bas NaN yok

## macro_fetcher.py özellikleri
- EVDS (Faz 9 B2, 2026-11-06'da EVDS kataloğundan doğrulandı):
  `policy_rate` = TP.BISPOLFAIZ.TUR (aylık), TÜFE = TP.TUKFIY2025.GENEL, ÜFE = TP.TUFE1YI.T1
  (ikisi de aylık, yıllık % değişim). **Eski kodlar (TP.YSSK.A01, TP.FG.G0) EVDS'de YOK**;
  TP.FG.J0 (2003=100) 2026-01'de bitiyor. Bu yüzden Temmuz 2026'ya kadarki her çekim faizde
  sabit 50'ye, TÜFE/ÜFE'de 0'a düşüyordu — 50 hiçbir zaman EVDS değeri değildi.
- **EVDS tuzakları:** sütun adı alt çizgili döner (`TP_FG_J0`); aylık `Tarih` 'YYYY-M';
  tek istekte en fazla 1000 satır, fazlası aralığın BAŞINDAN kesilir (`_evds_series` parçalar).
- **Nokta-zamanlı (B3):** ay m TÜFE/ÜFE'si ay m+1'in 6'sından, ay m politika faizi ay m+1'in
  1'inden itibaren geçerli (tasarım varsayımı). **`bfill` YOK (B1)**; baş boşluk atılır,
  bitiş tarihinden sonrası yazılmaz. `.bfill()` geri getirme — `tests/test_macro_pit.py`
  ilk satırın değerini DOĞRUDAN denetler (kesme değişmezliği bfill'i YAKALAMAZ).
- Olay zamanlı, **vintage değil**: BIS aylık faizi ~5 hafta gecikmeli; geçmişte ay m−1, canlıda
  m−2 görünür (açık iş, Faz 9 §9.4 #4).
- Artımlı çekim EVDS'i 120 gün geriye bakarak çeker; yedek değerli delta dosyaya YAZILMAZ.
  Kalite bayraklı mevcut dosya artımlı değil TAM çekimle yenilenir.
- **Risksiz faiz ayrı dosyada:** `data/macro/risk_free.csv` (`fetch_risk_free()`; TP.APIFON4
  TCMB ağırlıklı ortalama fonlama maliyeti, iş günü, 2011'den). Veri sayfası makro güncellemesi
  bunu da yeniler. Yedeği yok.
- yfinance: usd_try, eur_try, bist100_index, **vix**, **us10y**, **dxy** (Faz 3.2'de eklendi)
- **XU100 uzun seri ayri dosyada (B6):** `data/index_fetcher.py` -> `data/macro/xu100.csv` + `xu100_source.json`
  (2005..; `macro_data.csv`'deki `bist100_index` 2018'de basliyor). `check_index_series` |r| > %15 sicramada
  YAZMAZ (2020-07 sifir atma yfinance'te duzeltilmis, olculdu).
- **D icin seriler:** `data/macro/xu030.csv` (`fetch_index_close('XU030.IS', path=...)`, fiyat endeksi) ve
  `data/macro/cpi_index.csv` (`MacroDataFetcher().fetch_cpi_index()`: TP.TUKFIY2025.GENEL DUZEYI, aylik, ay basi;
  yalniz ex post raporlama birimi, karar girdisi DEGIL -> aciklanma gecikmesi yok). Ikisi de `_source.json` + SHA.
- **Makro 2018'den başlıyor** (varsayılan `start_date`); RL penceresi 2013-06. Faz 2 RL ortamı
  2013–2017'de makro gözlemi 0 görür — bilinen açık.
