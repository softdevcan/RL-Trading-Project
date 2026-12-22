<!-- Kok CLAUDE.md'den tasindi (2026-11-14). Bu dizindeki bir dosyaya dokununca yuklenir. -->

# CLAUDE.md — tests/ (test komutlari)

Testler bagimsiz betik (`python tests/<ad>.py`, pytest degil). Parantezdeki sayi beklenen kontrol sayisi. `tests/archive/`: arsivlenen
hattin (Faz 12 E) uclarindan gecen testler; o koda dokunulursa kosulur (uclari `_legacy.py` test uygulamasina kaydeder). `test_training.py` ve
`test_daily_trading.py` calisan sunucuya istek atan elle betiklerdi, orada kayit olarak durur. RL/env testlerinde CPU icin `CUDA_VISIBLE_DEVICES=-1`.

**Elle betikler (rutin kosuma girmez):** ag ya da anahtar isteyenler `test_evds_*` (4), `test_gold_fetcher`, `test_macro_alternatives`,
`test_policy_rate`; calisan sunucu isteyen `test_smoke`; kayitli model isteyen `test_model_manual`; Faz 2 uctan uca `test_phase2_pipeline`
(onbellek yoksa agdan cekip ortak panele yazar) ve `test_psr_integration`; pytest ile kosan `test_env_pytest`. **Kosmayan Faz 1 betikleri:**
`test_env`, `test_ppo`, `test_all_algorithms` (proje kokunu yola eklemiyor; `test_env` 5 hisselik gozlem boyutunu bekliyor). Ortami bekleyen
testler `test_env_*` ve `test_rl_*`.

## Running tests
```bash
python tests/test_env_lookup_equivalence.py # RL env lookup cache bit-eslik (41 kontrol)
python tests/test_env_price_guards.py       # Gecersiz fiyat korumalari (26 kontrol)
python tests/test_training_eta.py           # Egitim suresi tahmini (57 kontrol)
python tests/archive/test_training_status.py # (arsiv) /train/status progress, sembol uyarisi (metin beklentileri Turkce, §3.15),
                                           #        RL + tahmin egitimi durumunun sayfaya
                                           #        donunce geri gelmesi (19 kontrol)
python tests/test_daily_trading_tz.py     # Gunluk karar: CSV (tz'siz) + yfinance (tz'li)
                                           #        birlesimi, sessiz sembol dusmesi (18 kontrol)
python tests/test_paper_portfolio.py      # Kagit portfoy: ortalama maliyet,
                                           #        gerceklesmis/gerceklesmemis kar,
                                           #        cift uygulama bekcisi (43 kontrol)
python tests/archive/test_paper_execution.py # (arsiv) Faz 11 S7: Uygula ertesi ACILIS fiyatiyla (reprice_to_open, next_session_opens),
                                           #        409 ertesi seans yok, decision_close eski davranis, canli gozlem
                                           #        uyarilari K13 (4 kontrol, ag yok)
python tests/test_panel_freshness.py      # Gunluk karar: tazelik olcutu (seans),
                                           #        taslak satir, kapsam esigi,
                                           #        panel onbellegi (21 kontrol)
python tests/test_trade_universe.py       # Gunluk karar: modelin sembol evreni model
                                           #        ADINDAN degil MODELDEN cozulur (22 kontrol)
python tests/test_dash_props.py             # dbc/dcc/html kwarg uyumu (4 kontrol)
python tests/test_api_async_guard.py        # Faz 11 §3.19: rota isleyicisi async def ise await icermeli (olay dongusu kilidi); mutasyonlu (1)
python tests/test_data_catalog.py           # Faz 11 §3.17 veri katalogu: 4 grup, ham durumu /data/status'tan, "Bu sayfa: Guncelle"
                                           #        yalniz ham grupta, ileri veri n/126, group_of yol eslemesi (2, veri gerektirmez)
python tests/test_auth.py                  # Faz 7: oturum akisi + create_admin.py (rol yalniz acikca istenince degisir) + erisim dolunca ilk istek (GY2) + kapatilan oturum, giris siniri, parola denetimi; 50 kontrol
python tests/test_roles.py                 # Faz 12 B2: iki rol. Her /api ucu tek tek: standart kullaniciya acik liste birebir, kalan 403,
                                           #        oturumsuz 401, arsivlenen uclar kayitli degil; rota tablosu (sayfa, menu, arama, kirinti, arsiv notu); strateji vitrini
                                           #        (tohum/kol/uye yok), guncellik; viewer gocu; rol degisince oturum kapanir (20, ~15 sn, ag yok)
python tests/test_panel_update.py          # Faz 12 C2 + P8: ortak BIST paneli guncelleme yolu (sahte kaynak; dosya = gercek seri): artimli hisse bazinda,
                                           #        temettu/bolunmede tek taban (D5), tam indirme daraltmaz, save_data reddi, hazirlik denetimi, yetki 403, sayfa (31 kontrol, ~1 dk, ag yok)
python tests/test_check_install.py         # Faz 12 C0: scripts/check_install.py (requirements <-> kurulu; 7 kontrol, ag yok)
python tests/test_workspace_isolation.py   # Faz 7: izolasyon + RBAC + CV deney dizini; Faz 12 E arsive tasima betigi: deneme, tasima, cakisma, geri alma (22 kontrol)
python tests/test_prediction_regression.py # Faz 6: golden davranis dondurma; CPU'ya sabit (~1 dk), YESIL (K1 2026-11-15
                                           #    CPU'da yenilendi, §9.36). Bilincli degisiklikte --update (CPU); --gpu yalniz kiyas
python tests/test_tft_fast_vsn.py          # Faz 6: gruplanmis-VSN esdegerlik (12 kontrol)
python tests/test_train_batch_parallel.py  # Faz 6: batch paralellik + izolasyon (18 kontrol)
python tests/test_manifest_workspace.py    # Faz 6: manifest calisma alani cozumleme (13 kontrol)
python tests/test_hpo_resume.py            # Faz 6: HPO sqlite resume (12 kontrol)
python tests/test_cv_feature_selection.py  # Faz 9/B8: CV ozellik secimi kat ici; test y karisinca
                                           #          kume bit-es + mutasyon (13, < 1 dk)
python tests/test_tats_labels.py           # Faz 9/B10: TATS uyum girdileri HAM kapanis + gercek
                                           #          getiri; gunluk/haftalik, ICEEMDAN kolu, kisa OOF, mutasyon; K21: TATS'li/TATS'siz
                                           #          test + kaydet/yukle; Y25 gercek correct degerle; Y28 canli predict_next
                                           #          son satir = df.index[-1] gunluk/haftalik + mutasyon, stale_features bekcisi (43, ~1 dk)
python tests/test_dl_alignment.py          # Faz 9/B11: BiLSTM/TFT egitim<->cikarim penceresi ayni satir,
                                           #          yon etiketi ham hedeften (gunluk/haftalik), _fit -> ham y, target_type aktarimi, tohumlu mutasyon (18, ~1 dk)
python tests/test_prediction.py            # Tahmin zinciri (7 test; DL kucuk veride egitilmez, beyan);
                                           #          TEST 7 Y29: hedef tarih veriden, gercek h. seans, gecersiz kayit, mutasyon
python tests/test_macro_quality_flag.py    # Faz 6: makro kalite bayragi cache turu (14 kontrol)
python tests/test_macro_pit.py             # Faz 9/B1-B3: EVDS ayristirma, aciklanma
                                           #          gecikmesi, bfill yok (kesme
                                           #          degismezligi), artimli + BIS gecikmesi,
                                           #          mutasyon oz-testi, risksiz faiz (33, ag yok)
python tests/test_theme_contrast.py        # Faz 8: token kontrasti, kacak hex,
                                           #        ucuncu parti cakismasi, kendi
                                           #        CSS siniflarimiz, devre disi
                                           #        varyantlar; §3.16 acilir liste + takvim bekcisi (97 kontrol)
python tests/test_theme_preference.py      # Faz 8: 3 durumlu tema, sema gocu, CSRF (31 kontrol)
python tests/test_topbar.py                # Faz 8/G: ust cubuk, kirinti, arama (+ K28 R4 sozluk),
                                           #          bildirim zili, menude surum (31 kontrol)
python tests/archive/test_delete_artifacts.py # (arsiv) Faz 8/I: model + optimizasyon kaydi
                                           #          silme, RBAC (32 kontrol)
python tests/test_account_profile.py       # Faz 8/F: profil ucu, oturum yonetimi,
                                           #          etkinlik kaydi, Dash callback
                                           #          smoke (84 kontrol)
python tests/test_eval_stats.py            # Faz 9/A: DSR makale ornegi, DM/LW boyut
                                           #          simulasyonu, MCS, rliable, PBO,
                                           #          BH, risksiz faiz (51 kontrol, ~45 sn)
python tests/test_data_integrity.py        # Faz 10/V: artefakt, hayalet gun, RL
                                           #          penceresi, gercek panel saglik (27)
python tests/test_env_missing_mode.py      # Faz 10/V: env eksik hucre modu (17)
python tests/test_rl_reproducibility.py    # Faz 9/C: tohum, deneme kaydi, veri
                                           #          anlik goruntusu, manifest, HPO sampler tohumu + mutasyon (43)
python tests/test_price_stats_window.py    # Faz 9/B9: val/test olcegi = egitim olcegi;
                                           #          env + rota + HPO uctan uca, mutasyon,
                                           #          main ile bit-es varsayilan (git show, 11
                                           #          yapilandirma), olcek kokeni, destek, AST
                                           #          bekcisi, sarmalayicili betikler (106)
python tests/test_indicator_warmup.py      # Faz 9/B7: gosterge isinma bfill'i — B0 kesme
                                           #          degismezligi, RL kapisi, olculen protokol (28)
python tests/test_k18_obs_health.py        # Faz 9/K18+K25: ADX wilder (2 bagimsiz referans),
                                           #          causal fiyat olcegi B0 + mutasyon, obs_health,
                                           #          main ile bit-es, rota uctan uca (109)
python tests/test_universe.py              # Faz 9/E: evren tek kaynak (E0, Y11) — panel sirasi, kod + pano
                                           #          listeleri; E2 KAP sektor gruplari + ham kopyadan bit-es yeniden uretim; E1 capa (bugunku XU030),
                                           #          duyuru ayristirici (3 bicim), geriye zincir + mutasyon, uyelik/maske/maruziyet SHA bagi,
                                           #          zincir + parse bit-es yeniden uretim, degismezler, 5 ceyreklik elle referans, dipnot, DOHOL tipi aralik, capa gunu; KAP VYK ayristirici + ceyreklik capraz denetim (36, ag yok)
python tests/test_reward_differential.py   # Faz 9/G1: Moody-Saffell D_t — denklem 13 (O(eta^2), eta ile dogrusal),
                                           #          denklem 16 sonlu fark, fazla getiri, isinma, 2 mutasyon; varsayilan
                                           #          'ema_level' main'deki reward_functions.py ile bit-es; nakitte taban; env + hpo_reward_mismatch tam odul tanimi (22)
python tests/test_regimes.py               # Faz 9/B6: nedensel XU100 rejim etiketi — B0 kesme degismezligi (sentetik +
                                           #          gercek), 2 mutasyon, eski Y3 metrigi yok, as-of, ozet; kayan tercil + USD kolu B0, episodes_min20 (17, ag yok)
python tests/test_regimes_hmm.py           # Faz 10/M6a: HMM ikinci rejim tanimi — yalniz filtrelenmis olasilik B0 (3 kesim) + duzeltilmis
                                           #          olasilik mutasyonu, capa oncesi uyum, deterministik uyum (search_reps kuresel RNG), BIC, kanonik sira (4, ~5 sn; ana venv)
python tests/test_regime_contrast.py       # Faz 10/M6c: rejime kosullu kol karsilastirmasi (H4 araci) — hucre D + kontrast elle, guc,
                                           #          etkisiz seride red orani <= 0,12 (100 seri, dairesel blok bootstrap) (3, ~15 sn; ana venv)
python tests/test_calibration.py           # Faz 9/F1-F4: ECE (15 kutu) ve Brier elle, sicaklik T~3 bulur; ensemble
                                           #          legacy/calibrated, p_up_raw+p_up_cal, fiyat ayni, kaydet/yukle, test
                                           #          bozulunca yon modeli bit-es + arindirma 0 mutasyonu; AUC/BSS bilgi kapisi (18, ~1 dk)
python tests/test_pit_table.py            # Faz 9/P: PIT tahmin tablosu — B0 gunluk + haftalik (t sonrasi bozma), arindirmasiz
                                           #          taban ve meta mutasyonu B0'i kirar, K19 tarihleri, havuzlu T, acik maske,
                                           #          P2 kapsam, parquet + manifest, bootstrap p-degeri + BH; kapi v2 + I3 duyarlilik (capa kumesi bootstrap); P4 env adaptoru B0 + env uctan uca + mutasyon; Milestone 0' pozitif kontrol tablosu;
                                           #          P5a pit-v2 (O_{t+1}->O_{t+2}): etiket elle, varsayilan main ile bit-es (git show), B0, etiket siniri +
                                           #          purge 1 seans mutasyonu, bant disi acilis maskesi (44, ~2 dk; gercek panel;
                                           #          main P5a'siz bir dalda bit-eslik iki kontrol -> 45)
python tests/test_baselines.py             # Faz 9/D1-D4: 1/N aylik + al-tut elle hesap, gec listeleme, maliyet izgarasi,
                                           #          reel (TUFE basamak) / USD (kur t-1) + ayni gun kur mutasyonu, A8 0,02 yok,
                                           #          gercek 2021 penceresi (19, ~10 sn)
python tests/test_rl_walk_forward.py       # Faz 9/R1 + P4 + M8 secim kurali: wf-v1 katlari, kat sinirinda B0 (purge 0
                                           #          kaniti), test secime sizmiyor, geri cagri
                                           #          bit-es (A2C/PPO/TD3/SAC), rota<->HPO ayni gozlem, kayit; rota P tablosuyla (DTF), argmax + son nokta iki test kaydi (98, ~1 dk)
python tests/test_marl_core.py            # Faz 10/M2 saf cekirdek: logit siniri 5+ln N, projeksiyon (500 rastgele), muhasebe
                                           #          elle hesap + maliyet bir kez + katki, K5 emir + apply_decisions gidis-donus,
                                           #          listeleme kilidi B0, satis engeli (taban acilis; maske B0, K5 bekcisi, v0.7 donem bagimli marj), gozlem B0 + mutasyon + K2 bit-es, panel, M8 m8-v1 veri duzeltmesi, M8 secim kurali rl_folds paritesi (63, ~5 sn; ana venv)
python tests/test_marl_baselines.py         # Faz 10/M8 A4 kural portfoyleri (marl/rule_baselines.py): Ledoit-Wolf sklearn paritesi, uzun-yalniz min-var SLSQP,
                                           #          HRP kosegende ters varyans, (e) kesilmis panelle ayni agirlik (gercek panel 2021), ay basi dengeleme (7, ~2 sn; ana venv)
python tests/test_marl_forward_job.py       # Faz 11/S4 gunluk is (marl/forward_job.py) + marj kapsami (marl/margin_coverage.py): kapsam kurali,
                                           #          ilk ileri gun yokken depo yok, her gun = 4 gun bosluk sonrasi = tek seferde = dogrudan defter (bit-es),
                                           #          idempotent (SHA), cokme kurtarma + strateji/panel/baslangic bekcileri, tek yazar WRITER; §3.20 hata gizlenmez:
                                           #          panel cekimi hatasi -> 'panel_hatasi' + pano uyarisi, anahtar maskeli (6, ~10 sn; ana venv, ag yok; veri yoksa 1 ve 6 kosar)
python tests/test_marl_forward_m9.py        # Faz 12/D2 nesil genellemesi + M9 ileri defteri (marl/generations.py, marl/forward_m9.py): M8 sabitleri literal
                                           #          degerlerle ayni; D2 oncesi forward_job (68dee10, git show) ile 6 gun state.json + rows.csv + M8 gunluk kaydi bayt-es
                                           #          (M9 normal / cokmus); M9 sozlesmesi = okuyucu (91 strateji, arsiv SHA, sabit portfoy = archives.json); 91 stratejili defter:
                                           #          gunluk = bosluk sonrasi = tek sefer, urun toplulugu dogrudan sim_ledger ile esit, idempotent, gunlukte code_sha256 (LF);
                                           #          okuyucu butunlugu sentetik depoda + 3 mutasyon; hata yalitimi (M9 cokmesi / modul yuklenemezse M8 ayni; ileri kok
                                           #          yonlendirilmisse M9 atlanir, gercek M9 deposu olusmaz; servis uyarilari); ikinci simulasyon gorunumu (forward_views.m9_*,
                                           #          /api/marl/forward/m9/*, pages/simulation_m9.py) sentetik depoda: sabit sira, m8final yok (veri, etiket, API 422), urun
                                           #          portfoyunun kesirli esi arastirma defteriyle bit-es, sayfa kurulur; m8final kilidi yalniz tam pencereli M8 okumasiyla
                                           #          acilir; tek egitim Sharpe'i M8 okumasina kadar gizli (K-F12-10); dagitim kapisi
                                           #          scripts/marl/ledger_gate.py iki nesilde + mutasyonlar (8, ~35 sn; ana venv; arsivler yoksa 2-5, 7 ve 8 atlanir)
python tests/test_e2e_journeys.py          # Faz 12 E: iki rolun yolculugu gercek Chrome'da (8 kontrol, ~50 sn; internet: CDN stilleri). Arayuz, rota,
                                           #          oturum ya da yetki degisince kos; `--shots D` goruntu yazar. Surucu `_browser.py`
python tests/test_portfolios.py            # Faz 12 D1: sanal portfoy (8 kontrol, ~25 sn): urun gorunumu cekirdegiyle bit-es, sabit lotlar
                                            # (arsiv ve panel yoksa HATA, atlanmaz), kapatma/ilk gun kurallari, 5 siniri eszamanli, API sahipligi, sid sizmaz;
                                            # 8. kontrol sayfalari gercek API ile uctan uca surer (baslat, izle, gun sec, kapat, yeniden baslat)
python tests/test_marl_forward_api.py       # Faz 11/S4 /api/marl/forward/*: MARL_FORWARD_AUTORUN varsayilan kapali, status 401/403/200, run standart 403 /
                                           #          admin 200 + denetim kaydi (tetik sahte), zamanlayici kurali; S5 view/product 401/200/422 + lot tablosu muhasebesi (lot x kapanis + nakit = deger) + /dash/simulation
                                           #          sayfa ve callback'leri; Faz 12 D2 M9 uclari 401; standart kullanici iki nesilde 403 (tek egitim uyesi dahil) + iki sayfa
                                           #          "Yetkisiz erisim" + menude/aramada yok, admin 200 (arsiv yoksa 409) / M8-son-nokta 422 + /dash/simulation-m9
                                           #          sayfa ve callback zinciri (gercek M9 deposu); status'ta M9 alan kumesi sabit (getiri/Sharpe yok); Faz 12 E: Basla'nin durum listesi
                                           #          ve Nesiller tablosu API'nin seans sayilariyla ayni, Deneyler'de M8 grafigi = snapshot m8_ozet, son calisma TRT damgasi (6, ~25 sn; arsiv yoksa 5-6 atlanir)
python tests/test_marl_sim_book.py          # Faz 11 §3.13 simulasyon sayfasi gunluk defteri (forward_views.daily_book): gercek step_integer ile sentetik gunler;
                                           #          sum(katki)+faiz-komisyon = dV, lot x fiyat + nakit = deger, ort. maliyet bagimsiz denetim, islem goremeyen hissede emir yok,
                                           #          2 mutasyon; sayfa render (iz sayisi, 1A, tablo satirlari, gun secimi, kol ortalamasi karti), ileri pencere on kayit dili, §3.18 secim/tablo + bos kol tohumu, sade ozet + esli fark + kisa pencerede Sharpe yok (7, ~3 sn; ana venv, VERI GEREKMEZ)
python tests/test_marl_sim_ledger.py        # Faz 11/S3 sanal para defteri (marl/sim_ledger.py): 2026 penceresi M-none + S-agr M8 test kaydiyla,
                                           #          minvar + bh rule_series ile bit-es; JSON durumla kaldigi yerden devam bit-es, sermaye R'yi degistirmez;
                                           #          mutasyon (maliyet, 1e-12 agirlik, kaydirilmis baslangic); ileri panelde marj kapsami hatasi; S5 tam sayi mod (5, ~5 sn; ana venv, torch)
python tests/test_marl_forward_panel.py     # Faz 11/S1 M8 ileri paneli (marl/forward_panel.py): sifir satirla panel_m8 bit-es (rf dahil), zincir
                                           #          (temettu, kesik cubuk yamasi, %1 esik), gun kapisi sebepleri, rows.csv yaz/oku (round_trip) bit-es + varsayilan read_csv kaybi yakalanir, 3 sentetik gun: onceki satirlar bit-es + B0 +
                                           #          mutasyon + marj kapsami hatasi; Is Yatirim eski yanit/hata yeniden istenir (sahte yanit); §3.20 rows.csv ile panel arasinda kesilen guncelleme
                                           #          kurtarilir, kesintisiz calismayla bit-es (7, ~30 sn; ana venv, ag yok)
python tests/test_marl_frozen.py            # Faz 11/S0 dondurulmus M8 arsivi (marl/frozen.py): kur + dogrula, tek bayt / agirlik degisimi
                                           #          (params_sha) / on kayit listesi farki yakalanir; gercek arsiv varsa 72/72; S2 sade ileri gecis (marl/frozen_policy.py)
                                           #          her kol turunden 6 politika venv-marl referansiyla bit-es + gat maskesi mutasyonu (referans varsa) (4, ~25 sn; ana venv, torch)
python scripts/marl/analyze_forward_m8.py --self-test  # Faz 11/S6 ileri veri okumasi (ek phase-11-m8-forward-annex.md): vektor SR = excess_sharpe, pencere tam 126,
                                           #          karar kurallari, sema, gun bloklu GA ortak indis, tanimsiz/EKSIK, cikarim yolu M8 ile bit-es, tek okuma (9, ~15 sn; ana venv)
python scripts/marl/analyze_forward_m9.py --self-test  # Faz 12/F6 M9 ileri okumasi (on kayit phase-12-m9-prereg.md v1.0, koda ustun): SR ve tanimsiz -> 0,
                                           #          91 strateji sozlesmesi, pencere tam 252, etiket (esik 0,001) ve okuma cumleleri, ortak gun indisleri, celisir /
                                           #          belirsiz (negatif), rejim kosullu, tanimsiz / eksik grup, F3 2020 AD4 yeniden uretimi (T, T0, T_g, p blok 10/5/20,
                                           #          grup t-testi, bos kol), tek okuma (sabit yol), pencere butunlugu (ardisik row, panel tarihi), ilk
                                           #          yurutme gunu ve kayma kurali, UYARILI eki uc satirda + beyanlar + saat dilimli damga, devir tanimi, defteri ureten kodun SHA denetimi (LF)
                                           #          (18, ~10 sn; ana venv; 12. kontrol F3 serileri olan makinede, yoksa atlanir). `--preflight`: yalniz
                                           #          butunluk denetimleri (Sharpe yok, dosya yok); D2 defteri kurulunca ve okumadan once
python scripts/marl/m9_ledger_parity.py    # Faz 12/F5 defter M9 siniflari (sim_ledger Ensemble / Static / Smooth) F3 2020 serileriyle bit-es (3 + 3 + 12;
                                           #          ~5 sn; ana venv; F3 serileri olan makinede)
python scripts/marl/analyze_m8.py --self-test  # M8 okuma: etiketler, Holm, eksik -> EKSIK, kirli agac -> UYARILI, tanimsiz uyarisi, --status test acmaz, deneme kaydi (11, ~40 sn; ana venv)
venv-marl\Scripts\python tests/test_marl_env.py  # Faz 10/M2 PettingZoo ortami: parallel_api_test, acik hatalar, tohum,
                                           #          K2 60 adim, deger = prod(1+R), eksik hucre, held-out olcek, tam sayi <-> kesirli,
                                           #          listeleme kilidi, satis engeli + kontrol kolu, DSR yalniz alpha=0 + isinma bekcisi, TorchRL sarmalayici (36, ~10 sn; YALNIZ venv-marl)
venv-marl\Scripts\python tests/test_marl_m3.py  # Faz 10/M3 BenchMARL gorevi: tek grup, bolum sonu terminated=False +
                                           #          GAE bootstrap, MAPPO anahtar baglantisi, kisa MAPPO (iki elestirmen), tohum bit-es, kaydet/yukle + deterministik eval, ayni muhasebeyle baseline, R7 baslangic gurultusu, M6b S-reg yayin blogu (extras_path), M8 kontrol noktalari (esit aralik, son = son politika, kayitsiz kosuyla bit-es), Faz 12 F2 AD7 KL erken durdurma kancasi (tetiklenmeyen esik bit-es, kucuk esik adim atlar) (21, ~2 dk)
venv-marl\Scripts\python tests/test_marl_sarl.py  # Faz 10/M8 A2 SARL kollari: tek-ajan gorunumu MARL ile muhasebe bit-es + takim odulu
                                           #          (alpha 0 / 0,25), toplu yol bit-es, esmimari = MARL ajan MLP'si (ayni agirlikla ayni
                                           #          loc/scale), kisa MAPPO iki kol + tohum + kaydet/yukle + deterministik eval (4, ~1 dk; YALNIZ venv-marl)
venv-marl\Scripts\python tests/test_marl_m4.py  # Faz 10/M4 iletisim kollari (attn, gat): graf maskesi, esit butce (formul, attn = gat,
                                           #          M4 boyutlarinda none'a gore <= %10), gat'te komsu olmayan ajan etkisiz + attn'de etkili,
                                           #          self (M4b mimari-es kontrol: ayni parametre, iletisim yok), M7a gonderici maskesi (kapali gonderici etkisiz, None bit-es, durum sozlugunde yok), M7b tek bicimli dikkat (q,k sifir yoluyla esit) + karistirilmis mesaj + dikkat kaydi (kapaliyken bit-es), kisa MAPPO + tohum bit-es + kaydet/yukle (20, ~1 dk; YALNIZ venv-marl)
venv-marl\Scripts\python tests/test_marl_batched_env.py  # Faz 10 §3.2.8 toplu yerel ortam: B=1 PettingZooWrapper ile bit-es (bolum sonu dahil),
                                           #          B=3 alt ortamlar bagimsiz tek ortamla bit-es, gorev parti boyutsuz spec, kisa MAPPO + tohum, varsayilan kapali (4, ~1 dk; YALNIZ venv-marl)
venv-marl\Scripts\python tests/test_marl_m5_msg.py  # Faz 10/M5 S-msg guvenle agirlikli dikkat: conf_mode='none' 62b4023 ile bit-es, guven terimi (prob/zlogodds),
                                           #          gat maskesi + guven, beta>0 dikkati arttirir, karistirilmis guven, gecit, H3 bulgusu (zlogodds sicakligi siler), kisa MAPPO,
                                           #          GLM gonderici sicakligi yalniz guven teriminde + egitici conf_fields (z_scale egitim satirlarindan) (20, ~1 dk; YALNIZ venv-marl)
python scripts/marl/analyze_m5.py --self-test  # M5 mekanizma okumasi: H2 (i)-(v) etiket + tek okuma (karistirilmis guven, beta esigi, gurultu tabani, dogrulama), H3 sabit sira + KISMI, eksik kol ayrimi, m = ceil(2k/3) (10, ~10 sn; ana venv)
python scripts/marl/analyze_m5real.py --self-test  # M5 gercek sinyal okumasi: O1-O4 oncelik sirasi, siralama tabani (b), tabansiz ikincil, boyut tanisi, O3 negatif notu, brut SR, eksik kol (9, ~10 sn; ana venv)
python scripts/marl/analyze_m6sreg.py --self-test  # M6b S-reg kisa pilot okumasi: FARK_YOK / BOZULMA / IYILESME_ISARETI, ters isaretli tohum, dogrulama celiskisi, eksik tohum (6, ~5 sn; ana venv)
python tests/test_f0_lib.py               # Faz 12/F0 egitimsiz politika referansi saf hesaplari (scripts/marl/f0_lib.py): test penceresi bekcisi
                                           #          (test adi, kesisen pencere mutasyonu, dogrulamaya tasan egitim, bilinmeyen test satiri reddedilir), etkin hisse /
                                           #          1/N uzakligi / nakit, maliyetsiz donusum, esli ozet, kat x kol birlestirme el hesabi (18, < 1 sn; ana venv)
python tests/test_f1_lib.py               # Faz 12/F1 egitim dinamigi saf hesaplari (scripts/marl/f1_lib.py): yalniz 2021 kati bekcisi (baska kat reddedilir),
                                           #          onceden yazilan karar tablosu A-D + belirsiz + Tablo 5 (yalniz devir), secim gurultusu (bootstrap + yari bolme),
                                           #          v0.2 capraz yari secim kazanci el hesabi + >= 3/4 tohum kurali, odul ayrisimi kimligi, optimizasyon bayraklari
                                           #          (KL eylem boyutuna bolunur; ortak eylemde kirpma kurala girmez), sabit hedefli portfoy = rule_series('ew')
                                           #          bit-es (tum hisseler gecerli pencere; panel yoksa atlanir) (17, < 10 sn; ana venv)
python tests/test_f3_lib.py               # Faz 12/F3 M9 aday elemesi (F2 belgesi §3, v0.4.1): egitim duzenleyicisi komutu M8 / boyut olcumuyle ayni +
                                           #          is sayilari + bekci + ic kat esligi karari; pencere bekcisi (test adi, kat siniri otesi, baska katin politikasi,
                                           #          maliyet; kesilmis panel); sarmalayicilar kimlik bit-es + AD5 = 0,75 w~ + 0,25 u; bootstrap (kimlik indisi =
                                           #          excess_sharpe, degistirilebilir bos durumda nominali asmaz, ekilmis etki, Holm); okuma tablosu O1-O4 (esitlikte aile
                                           #          sirasi, birlesim adlandirmasi, deneme kaydi ortusmesi); okuyucu uctan uca sentetik agacta: O4 + --combo birlesim yolu,
                                           #          42 satir, saglik bekcisi kirli seriyi, SHA farkini ve birlesim yolunda kod/okuyucu degisimini reddeder (9, ~1 dk; ana venv; 2/3/6 panel ve M8 kosusu yoksa atlanir)
python tests/test_jobs.py                  # Faz 12 E is merkezi: gunluk is gecmisi + veri guncellemesi (gercek uc, sahte cekici) -> /api/jobs, Isler
                                           #        sayfasi ve zil birlikte; 401/403/409, hata ve eksik ayri; Basla satirlari (5, ~8 sn, ag yok)
python tests/test_transport.py             # Faz 12 C1: pano iletim katmani. Result (hata / bos ayri), gercek zaman asimi, her geri
                                           #        cagirma x 4 hata x 2 rol: neden ekranda, gecerli durum cumlesi yok; her cagri
                                           #        tipli, canli sayfa arsivden ice aktarmaz; biten oturum girise yonlenir (11, ~7 sn, ag yok)
python tests/test_api_contract.py         # Faz 12/A1 pano <-> API sozlesmesi (U26 sinifi): canli sayfalarin (`pages/*.py`; arsiv haric) api.* sonucundan okudugu anahtar yollari (AST, scripts/audit/contract_keys.py; yardimci isleve 2 duzey,
                                           #          yedek zinciri = grup) <-> OpenAPI semasi (response_model'li uclar) ya da kayitli sema (tests/fixtures/api_contract_schema.json);
                                           #          KNOWN triyaj listesi (yeni bulgu ve bayat KNOWN kirar), sentetik sayfa mutasyonu (4, ~15 sn; ana venv, veri gerekmez).
                                           #          D2 ikinci simulasyon sayfasi (simulation_m9) taranir; M9 uclarinin semasi M8 karsiliginin kaydindan (SAME_SHAPE: ayni
                                           #          cekirdek, M9 deposu 2027-01-04'ten once bos, kayit ondan sema cikaramaz).
                                           #          `--record`: semayi tohumlanmis surec ici uygulamadan yeniden uretir (gecici kimlik + calisma alani, yalniz okuma; yerel veri gerekir)
python tests/test_guide.py                 # K28 R1 sistem sozlugu: sema, ilgili + kisaltma baglantisi, kod/belge yollari, kaynak
                                           #          literature-table'da, yasakli ifade, docs/sozluk.md tazeligi; her biri mutasyonla; R2 Rehber ve Deneyler sayfalari (bolumler ayrik) + arama + menu; nesillerin arsiv sayilari; R3 deney kartlari kaynaga esit + snapshot/harita bayatligi;
                                           #          kademeye gore rozet (M8 nihai), M8 ozeti (m8_ozet) kaynaga esit, bilinmeyen kademe mutasyonu (9, ~5 sn; ana venv)
python scripts/analyze_milestone0.py --self-test  # M0' m0p-v2 analizi sentetik kayitla: hucre/N sayimi, 2021 dogrulayici penceresi,
                                           #          sifir etkide red yok, PC060 tespiti, Q3 okuma kurali, eksik kayitta durur (9, ~5 sn)
```
