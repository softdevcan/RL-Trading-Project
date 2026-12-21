<!-- Kok CLAUDE.md'den tasindi (2026-11-14). Bu dizindeki bir dosyaya dokununca yuklenir. -->

# CLAUDE.md — app/ (API, kimlik, servisler)

## Uc yazarken: async mi, def mi (Faz 11 §3.19, ONEMLI)
- Rota isleyicisi `await` kullanmiyorsa `def` yaz, `async def` DEGIL. `async def` olay dongusunde kosar; icinde CSV okuma,
  ag istegi, model tahmini gibi engelleyici is varsa o surede sunucunun TAMAMI bekler (olculdu: altin fiyati cekilirken
  hafif istek 2,8 sn). `def` is parcacigi havuzunda kosar. Bekci: `python tests/test_api_async_guard.py`.
- Paralel kosan `def` isleyiciler ayni dosyaya yazabilir: tek yazar gereken yerde kilit kullan (`update_data`: 409).
- Buyuk CSV'den yalniz ozet donduren uc her istekte dosyayi okumasin: `app/services/file_summary.get(path, ad, build)`
  (yol + mtime anahtarli; DataFrame tutma, ozet tut).

## Auth & kullanici bazli calisma (Faz 7)
- Giris: `/login` (cerez tabanli oturum — Dash WSGI header tasiyamaz)
- Kapi: `app/auth/middleware.py` — `/dash/*`, `/api/*`, `/docs` korumali;
  acik yollar: `/login`, `/auth/login`, `/auth/refresh`, `/health`, `/static/*`
- Sessiz yenileme (Faz 12 GY2): kapi yeni jetonlari hem yanita hem istegin Cookie basligina yazar; uc istekteki cerezi okuyabilir.
  Panonun ic cagrisi (`api_client._forward_auth`) taze erisim jetonu tasir ve oturumu YENILEMEZ (yeni cerez tarayiciya
  ulasamaz). Kapida yenilemeden sonra donen her yanit `finish()`'ten gecer. Bekci `test_auth` 10
- Iki rol (Faz 12 B2, K-F12-6): `admin` = arastirmaci (her sey), `user` = standart kullanici (kendi hesabi, strateji
  vitrini, kendi sanal portfoyleri). `viewer` kalkti; acilista `user`'a tasinir (`service.retire_viewer_role`). Etiketler
  `Role.LABELS`. Veri yonlendiricisi (`routes/data.py`, `/api/trading/data/*`) `RESEARCHER_ONLY` alir:
  yeni uc kapali baslar. Standart kullaniciya acik uclarin tam listesi `tests/test_roles.py` `OPEN`; bilincli
  guncellenmeden uc acilamaz. Rol degisince oturumlar kapanir (`service.update_user`)
- Kayit yok: hesaplari admin acar (`/dash/users` veya `python scripts/create_admin.py`). Betikte parola sifirlama rolu
  yalniz `--role` yazilirsa degistirir, hesabin acik oturumlarini kapatir, kayitsiz e-postada hesap acmaz
- Dizin cozumleme: `app/auth/workspace.py` → `models_dir()`, `results_dir()`,
  `live_trading_dir()`, `training_runs_dir()`, `find_file(kind, name)`, `use_workspace(user_id)`
- Faz 6 manifest de kullanici bazli: `prediction/manifest.py` → `runs_dir()`/`find_manifest()`;
  `train_batch(user_id=)` arka plan gorevinde calisma alanini sarmalar (thread'e de tasinir)
- Detay: `docs/development/phase-7-auth.md`, `docs/development/phase-6-backend-performance.md`

## Arsivlenen eski hat (Faz 12 E, K-F12-5; ONEMLI)
- `app/api/routes/{trading,hyperopt,prediction,config,items}.py` uygulamaya KAYITLI DEGIL; canli surec bu modulleri ve kullandiklari
  servisleri (`prediction_service`, `daily_trading`, `portfolio`, `model_analysis`, `training_eta`) yuklemez. Kod diskte: betikler
  (`run_milestone0.py` vb.) ve islev testleri dogrudan ice aktarir. Canli koda bunlardan ice aktarma ekleme (`test_roles` 2e).
- Uctan gecen testler `tests/archive/` altinda; uclari `_legacy.legacy_app()` test uygulamasina kaydeder.
- Calisma alanindaki eski dosyalar `scripts/archive_workspaces.py` ile `<id>/_arsiv_faz12/` altina tasinir (`--dry-run`, `--apply`,
  `--undo`; silmez, ustune yazmaz). `ensure_workspace` yalniz `portfolios/` acar.
- Asagida "(arsiv)" yazan bolumler bu hattin kurallaridir: kod geri alinirsa gecerlidir.

## MARL ileri veri isi (Faz 11 S4)
- `app/services/marl_forward.py` zamanlar, isi `marl/forward_job.run_daily` yapar. Defter ORTAK arastirma alani
  (`data/marl/forward/m8/ledger`), kullanici calisma alanina yazilmaz -> is kullanici kimligi TASIMAZ (bilincli).
- `MARL_FORWARD_AUTORUN` varsayilan False (testler TestClient ile lifespan acar); `run_server.py` True yapar. Faz 11 §3.12:
  defterin TEK YAZARI VDS (`.env`: AUTORUN True + `MARL_FORWARD_WRITER_ID`, `data/marl` bind mount); yerel kopyada `WRITER`
  dosyasi farkli kimlik tasidigi icin yerel is 'yazar_degil' der ve dosyaya dokunmaz. Uclar `/api/marl/forward/status` (RequireAdmin: hata metni ve uyarilar), `/run` (RequireAdmin + denetim).
  Gorunum uclari da RequireAdmin: M8 `/forward/view`, `/forward/product` (Faz 12 D1'den beri) ve M9 `/forward/m9/*` (B2a); tek egitim
  serileri K-F12-10'un gizledigi Sharpe'i hesaplatir. M9 durum alanlari `test_marl_forward_api` 2. kontrolde birebir
  sabit (getiri/Sharpe alani eklenirse kirilir).
- Standart kullanicinin ucu `GET /api/marl/catalog` (`marl/forward_catalog.py`, Faz 12 B2): nesil basina 1 ogrenen + 4 kural,
  sabit sira; yukte `sid`, tohum, kol ya da uye anahtari YOK. Istemciden `sid` alma: `resolve(katalog_kimligi)`.

## Is merkezi (Faz 12 E)
- `app/services/jobs.py` + `GET /api/jobs` (RequireAdmin): gunluk ileri test isinin gecmisi (nesillerin `log.jsonl`'i; salt okuma,
  degismedikce onbellekten) ve veri guncellemesi. Zil (`account._job_items`) ayni servisi okur; defter dosyasi acmaz.
- Veri guncellemesi: `update_data` baslangicta `update_started`, her kaynakta `update_step`, sonda HER yolda `update_finished` cagirir
  (basari, eksik, istisna). Biten is `data.update` denetim kaydidir; gecmis oradan okunur. Kismi sorun basari sayilmaz (`summarize`).

## Sanal portfoy (Faz 12 D1; tasarim `docs/development/phase-12-d1-design.md`)
- `app/services/virtual_portfolios.py` yalniz KAYIT tutar (`workspaces/<kullanici>/portfolios/<id>.json`); deger saklanmaz,
  `marl/portfolio_book.py` ortak ileri panelden hesaplar. Uclar `/api/portfolios/*`: her rol, yalniz kendi portfoyu; baskasininki 404.
- Kurallar: ilk gun = olusturma gununden sonraki gun (Istanbul), M9 >= 2027-01-04; kapatma o gunun kapanisiyla; silme yok,
  yalniz ilk gunu gelmemis portfoyden vazgecilir (`DELETE`); en cok 5 acik. Bunlari gevsetme: hepsi geriye bakarak secimi kapatir.
- Yanitta `sid` ve `owner` YOK (`_head`); istemciden `sid` alinmaz. `portfolios` turunun ortak karsiligi yok: kullanici alani
  yoksa `ws.NoWorkspace` -> 409. Liste en cok 5 acik + 20 kapali hesaplar. Bekci `test_portfolios`.

## Yapit silme (Faz 8/I) (arsiv)
- Model: `DELETE /api/trading/models/{name}` (RequireAdmin). Panoda: Modeller
  sayfasinda cok secimli liste + "Secilenleri sil".
- Ortak (kullanici oncesi) modelin silinmesi `model.delete_shared` denetim kaydi yazar.
- Optimizasyon: `DELETE /api/hyperopt/studies/{id}` **kaydi kalici siler**;
  iptal ayri uctadir (`POST /studies/{id}/cancel`). Calisan kosum silmede 409.
- **`OPTUNA_STORAGE` calisma alanina gore COZULMUYOR** — depo kokune sabit
  bagli, yani optimizasyon calismalari tum kullanicilar arasinda ORTAK.
  Bilinen gedik, ayri is olarak ele alinmali (bkz. Faz 8/I.3).

## Hesap ve profil (Faz 8/F)
- Sayfa: `/dash/account` ("Hesabim") — kenar cubugu altindaki **avatar satiri**
  buraya gider (`dashboard/components/sidebar.py::_account_link`). Her rol erisir.
- Uclar: `app/api/routes/account.py` → `GET /api/account/me`,
  `PATCH /api/account/profile`, `GET /api/account/sessions`,
  `POST /api/account/sessions/revoke-others`, `GET /api/account/activity`,
  `GET /api/account/notifications`. Hepsi `CurrentUser`.
- **Neden `/api/*`, `/auth/*` degil:** pano callback'leri `api_client` uzerinden
  cagiriyor; `/api/*` altinda CSRF + RBAC middleware'den bedava geliyor.
  `/auth/*` tarayicinin dogrudan cagirdigi yuzey (giris formu, tema anahtari) —
  orada CSRF ucun kendi isi.
- **Hedef her zaman oturumdaki kullanici**; govdeden kullanici kimligi ALINMAZ.
  `role`/`is_active`/`email` semada yok → kendi rolunu yukseltme yolu kapali.
- **Kasitli oturum kapatma kaydi SILER** (`service._close`; cikis, parola, rol, pasiflestirme, yonetici). `revoked_at`
  yalniz yenilemede dolar ve 30 sn kabul gorur (`REFRESH_REUSE_GRACE_SEC`); kapatma onu kullanmaz. Cikis, ayni giristen
  dogan zinciri (`auth_sessions.family`) kapatir. Oturum yazan `AuthError` DB blogu ICINDE yakalanir, yoksa geri alinir.
- **Istemci IP'si yalniz `app/auth/client_ip.py`'den** okunur; baslik elle cozulmez. **bcrypt olay dongusunde kosmaz:**
  `async` ucta `routes._with_password` (tek is parcacigi), senkron ucta zaten havuzda. Bekci `test_auth` 11-12.
- **Kendi etkinligi yalnizca `user_id` ile filtrelenir**, `target` ile DEGIL:
  yoneticinin bu hesap uzerindeki islemi o satirda YONETICIYI tasir; gostermek
  admin kimligini ve IP'sini yonetici olmayan bir yuzeye sizdirirdi
  (`service.list_audit_for_user`).
- `dbc.NavLink`'e `title` VERME — kabul etmedigi prop tum Dash agacini
  render edilemez yapar, `/dash/` 500 doner. Ipucunu sarmalayan Div'e koy.
- Detay: `docs/development/phase-8-ui-theming.md` → "Faz F — Profil sayfasi"

## Egitim suresi tahmini (ETA) (arsiv)
- Servis: `app/services/training_eta.py` — `estimate()` (on tahmin), `live_eta()` (canli), `record_run()`
- Uclar: `GET /api/trading/train/estimate?algorithm=&phase=&total_timesteps=` ve
  `GET /api/trading/train/status` (eta_seconds/eta_text/finish_at/steps_per_sec/phase_name)
- Model: `toplam = hazirlik + total_timesteps x adim_maliyeti(algoritma, sembol) + degerlendirme`
- Ogrenme: her tamamlanan kosum `results/training_eta_history.json`'a yazilir (kullanici bazli);
  sonraki tahmin medyanini kullanir. Gecmis yoksa yerlesik katsayi (`confidence='default'`)
- **`n_symbols` `get_symbols(phase)`'ten ALINMAZ** — egitim rotasi o listeyi yalnizca veri
  cekerken kullanir, egitim yuklenen CSV'nin tamamiyla yapilir (faz 1 secilse de 30 sembol)
- Varsayilan katsayilari yeniden olcmek icin:
  `python scripts/benchmarking/measure_training_eta_defaults.py --steps 10000,25000`
  (kucuk N'de olcum ~2x oynar; egim buyuk N'de kararli)

## Kagit portfoy ve kar/zarar (arsiv)
- **`summary.daily_return_pct` KAR/ZARAR DEGILDIR.** `portfolio_before` ve
  `portfolio_after` ayni gunun ayni fiyatlariyla hesaplanir; alim-satim
  nakit<->hisse takasi oldugu icin portfoy degeri degismez, geriye yalnizca
  komisyon kalir. Metrik tanim geregi ~0 veya negatif cikar (olculdu:
  100.000,00 -> 99.998,99 = "-0,0010%", komisyon 1,01 TL). Kar/zarar icin
  `portfolio.value_portfolio()` kullan — pozisyonu BASKA BIR GUNUN fiyatiyla
  degerler.
- Tek gercek kaynak `workspaces/<uid>/data/live_trading/portfolio.json`
  (`app/services/portfolio.py`). `daily_trading.py` kararin NASIL uretildigini,
  `portfolio.py` SONUCUNU bilir.
- **Nakit tanimlari `interpret_actions_with_risk` ile ayni olmali:**
  `BUY -> cost = adet*fiyat*(1+komisyon)` (komisyon DAHIL),
  `SELL -> revenue = adet*fiyat*(1-komisyon)` (DUSULMUS). `avg_cost` bu yuzden
  komisyon dahil tutulur; aksi halde gerceklesmis kar komisyon kadar sisik cikar.
- **Ayni tarih iki kez uygulanmaz** (`applied_dates`) — "Uygula"ya iki kez
  basmak pozisyonu iki katina cikarirdi.
- `/daily-decision` icin `balance`/`shares` artik OPSIYONEL: verilmezse
  portfoyden yuklenir. Panoda "Portfoyu elle gir" anahtari acikken gonderilir
  ve o karar UYGULANAMAZ (uydurma bir baslangictan ilerletirdi).
- Fiyati cekilemeyen sembol ortalama maliyetiyle degerlenir ve
  `missing_prices` ile raporlanir — 0 saymak portfoyu kucuk, sessiz kalmak
  kar/zarari sahte gosterirdi.
- `POST /portfolio/reset` gecmis dosyalarina DOKUNMAZ (trade_decisions.json,
  portfolio_history.csv); silmek geri alinamaz, ayri bir istek olmali.
- **Yurutme ertesi ACILISTA (Faz 11 S7, K-F11-5):** `/apply-decision` varsayilan `execution=next_open`;
  `portfolio.reprice_to_open` adedi korur, fiyat/maliyet/gelir/komisyonu t+1 acilisiyla yeniden hesaplar. Ertesi
  seans yoksa 409 (pano bilgi olarak gosterir). Eski ayni-gun kapanisi yalniz `execution=decision_close`.
- **Canli gozlem (K13 ACIK):** `build_live_state` egitim `price_stats`'ini KULLANMIYOR (50/50 yedek) ve legacy ADX
  kuruyor; `/daily-decision` ozeti `observation_warnings` tasir. Duzeltmek canli karari degistirir: plana ekletmeden yapma.
- Test: `python tests/test_paper_portfolio.py` (43 kontrol), `python tests/archive/test_paper_execution.py` (4)

## Panel tazeligi ve yfinance taslak satiri (arsiv; `fetch_incremental` kurali canli)
- **Tazelik olcutu takvim gunu DEGIL, kapanmis olmasi beklenen son SEANS.**
  `cached_last < end_date.date()` sorusu 30 Agustos Pazar hedefinde CSV 28
  Agustos Cuma'ya kadar dolu olsa bile dogru cikiyordu; tek karar istegi 30 CSV
  okumasi + **30 yfinance indirmesi** yapiyordu, sonuc hic degismeden.
  `daily_trading.last_expected_session()` hafta sonunu geriye sarar. Resmi BIST
  tatilleri bilinmiyor; o gunlerde tek bosuna tur atilir, TTL onbellegi keser.
- **yfinance seans kapanmadan once OHLC'si NaN, volume'u DOLU taslak satir
  dondurur.** Bu satir diske yazilirsa iki zarar birden: panelde tamamen bos
  bir gun kalir **ve** `fetch_incremental`'in `min_last_date`'i o gune kayar,
  `fetch_from` ertesi gun olur, o seansin gercek verisi bir daha HIC cekilmez.
  Filtre `fetch_incremental`'da **yalnizca yeni veriye** uygulanir — `existing`
  ham panel ve 2005 oncesi negatif fiyat artefaktlarini tasiyor (asagiya bak);
  oraya `close > 0` uygulamak gecmisi sessizce degistirirdi.
- **`actual_date` sembol kapsamina bakar** (`MIN_SESSION_COVERAGE`, %90).
  Panelin bir kismi tazelenip kalani tazelenmeyince (28.08.2026: 30 sembolden
  3'u) en son tarihte yalnizca o 3 sembolun kapanisi oluyordu; kalan 27 sembol
  tek tek bir onceki gune dusuyor, durum vektoru **iki gunun karisimini**
  tasiyordu. Esigi gecemeyen gun atlanir.
- Panel `(semboller, hedef, lookback, CSV mtime)` anahtariyla 15 dk onbellege
  alinir. Veri sayfasi yeni veri indirince mtime degisir, onbellek TTL
  beklemeden duser. Testte `dt.clear_panel_cache()` cagir — yoksa ikinci
  cagriyi onbellek karsilar ve test sahte yesil verir.
- Test: `python tests/test_panel_freshness.py` (21 kontrol)

## Modelin sembol evreni model ADINDAN cozulmez (arsiv)
- Egitim rotasi `get_symbols(phase)` listesini YALNIZCA veri cekerken kullanir;
  egitimi yuklenen panelin tamamiyla yapar. Yani `ppo_phase1_...` adli bir model
  pekala 30 sembolle egitilmistir (obs=331, PHASE1_SYMBOLS ise 5 -> obs=56).
  `/trading/daily-decision` evreni adindan tahmin edince durum vektoru 56
  cikiyordu ve SB3 `predict` asamasinda patliyordu:
  `Unexpected observation shape (56,) ... please use (331,)`.
- Tek gercek kaynak MODELIN KENDISI: `action_space.shape[0]` = sembol sayisi.
  `daily_trading.resolve_trade_universe()` adaylari bu sayiya gore eler:
  yan dosya -> egitim paneli (yeniden uretilir) -> ad tabanli sabitler.
- **Yeni modeller kendi evrenini tasir**: egitim `model.save()` yanina
  `<model>.meta.json` yazar (`write_model_meta`). Eski modeller icin:
  `python scripts/backfill_model_meta.py --write` (once `--write`siz deneme kosumu).
- **Sembol SIRASI onemli** — durum vektoru sembolleri env'deki sirayla diziyor
  (`TradingEnv.symbols` = panelin gorunme sirasi). `sorted()` uygulamak state'i
  sessizce bozar; cozumleyici sirayi oldugu gibi tasir.
- Model silinince yan dosya da silinir (`delete_model`); `list_models` yalnizca
  `.zip` suzdugu icin meta dosyasi model gibi listelenmez.
- Evren dogru sayida cikip durum yine de uymazsa (faz 2 modeli: hisse basina 17
  ozellik + 6 makro; `build_live_state` 10 uretir) rota SB3'a girmeden 400 ile
  nedeni soyler.
