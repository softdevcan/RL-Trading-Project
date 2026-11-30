# CLAUDE.md — docs/thesis/ (tez, literatur, akademik yazim)

Kok `CLAUDE.md`'den tasindi; docs/thesis/ altinda calisirken yuklenir.

### Akademik gecerlilik ve literatur (ONEMLI — 2026-10-06)
- **Kanonik tez belgesi `docs/thesis/vision-and-scope.md` (v0.3).** Literatur iddialari
  ve bosluk ifadeleri (G1–G5) oradan alinir.
- **Kaynak tabani `docs/thesis/literature-table.md`** (148 secilmis kayit). Tablo ve
  vision §9 `python scripts/literature/build.py` ile URETILIR — ikisini de elle
  duzenleme; kaynak eklemek icin `scripts/literature/build.py` docstring'indeki adimlar
  (seed.tsv → resolve → s2_batch → meta.py ROLE → coverage.py → build). Secim kurali:
  SCIE/SSCI dergi ya da CORE A*/A konferans + atif esigi; zorunlu atif (Z) ve yontem
  kaynagi (Y) kademeden bagimsiz tutulur. Tam metni okunmamis 2026 kaynaklarindan
  (Hung & Huang, Yuan vd., CAROC, Xiong vd.) ozette olmayan iddia tasima. Seminer belgeleri
  (`docs/thesis/seminar-*.md`) Mayis 2026 anlik goruntusudur; oradan iddia tasima.
- **"Leakage yok" DEME.** 1 gunluk `shift` fiyat turevli ozellikler icin yeterli ama
  kodda dogrulanmis sizinti kaynaklari var. ACIK: statik temel oranlar (opt-in), seri
  butunune ICEEMDAN + hedef filtrelenmis fiyattan (opt-in), gosterge isinma bfill'i (Y15),
  CV'de ozellik secimi (Y16), TATS etiketleri (Y20), dagitimda meta-ogrenici yeniden
  uyumu (K19). RL test olcegi (Y13) KAPANDI (2026-11-06, Faz 9 §9.5–9.6, B9) — yalniz bu
  tarihten sonraki kosumlar icin: val/test ortami egitim penceresinin olcegini kullaniyor.
  Sizintinin metrige etkisi TANIMLANAMADI ("eski sonuclar sisirilmemis" DENEMEZ); bedeli eski
  ortamda test fiyat degerlerinin %98,9'unun egitim destegi disinda kalmasi (K25). KAPANDI
  (2026-11-06, Faz 9 §9.3–9.4): makro ve
  capraz varlik `bfill`'i (B1) ve TUFE/UFE aciklanma gecikmesi (B3, olay zamanli —
  vintage DEGIL; BIS faizi ~5 hafta gecikmeli). Yalnizca bu tarihten SONRA uretilen
  makro dosyasi icin; onceki tum makro (sabit 50 / 0, bfill'li) sinirlilik. ACIK:
  aylik politika faizi olcum hatasi (§9.4 #5), risksiz faiz secimi (#6), RL ortaminda
  ayni gun FX (#12). Protokol: 1/N / min-var / HRP hala yok (D).
  Liste: `docs/development/roadmap.md` → "Bilinen Metodolojik Aciklar"; kapatilma plani
  Faz 9 + Faz 10'da (asagida). Plandaki paket sirasinin disinda "duzeltmeye" girisme.
- **Faz 9 ve Faz 10 planlari ONAYLANDI (2026-11-06):**
  `docs/development/phase-9-research-validity-plan.md`, `docs/development/phase-10-marl-plan.md`
  (§8 hakem-2 eklemeleriyle). Kararlar K1 (varsayilani cevir, golden Milestone 0' ile),
  K17 (RL penceresi 2013-06), K23 (anahtar koddan kaldirildi, yenilenmeyecek).
  **Ilk kapi (V + A + C) yapildi**; durum Faz 9 planinda "Uygulama durumu" bolumunde.
  Tezde istatistik icin `evaluation/` paketi kullanilir. DSR eski haliyle yanlisti (makale
  ornegi 0,9004 → repo 0,4031); duzeltildi, ama tez-final.pdf'te eski fonksiyonla
  raporlanmis bir DSR/DM/t-testi varsa yeniden hesaplanmali. Diger bulgular gecerli:
  oduldeki "Differential Sharpe" turev degil (G); G2'nin log-guven onseli DebUnc dikkat
  olceklemesiyle esdeger.
- **Odul tanimi tek kaynaktan: `docs/thesis/reward-definition.md`** (G3, 2026-11-15). Varsayilan
  Sharpe terimi "EMA Sharpe duzeyi"dir, "diferansiyel Sharpe" DENMEZ; gercek Moody & Saffell
  D_t opt-in `sharpe_term='differential'` (G1). Komisyon odulde iki kez sayiliyor (beyan).
- **RL sonuclari henuz tez sayisi degil.** Bu kapidan ONCE uretilenler 2000–2018 penceresi,
  komsu sembol kopyasi ve tohumsuz egitimle; SONRA uretilenler de test olcegi test penceresinden
  (Y13/B9 — 2026-11-06'da kapandi, §9.5), gosterge bfill (Y15/B7) ve ADX = 0 (K18) ile uretildi.
  B9 sonrasi eski ortamda test fiyat ozellikleri egitim destegi disinda (`price_in_support`
  acik; K18 bunu degistirmiyor, karar K25); HPO gostergesiz ortamda ayar ariyor (Y21). Hepsi yalnizca "on sonuc / sinirlilik" olarak anilabilir (Faz 9 §9.2 #1).
  Deneme kaydinda `protocol_open` etiketlidirler.
  Tam metinler `docs/reference/papers/` (PDF'ler git disi, icindekiler README.md).
- **TATS ozgun degil:** Kazemdehbashi (2026, arXiv 2601.12706). Akademik metinde atif
  zorunlu, katki olarak sunulmaz.
- **Kaynak eklerken dogrula.** Onceki bir YZ taramasi 4 var olmayan kaynak uretmisti.
  Her kunye Crossref/arXiv/yayinci sayfasiyla kontrol edilir; dogrulama kaydi:
  `docs/thesis/literature-review-verification.md`.

### Yazim kurallari
- Her olgusal iddia ya bir kaynaga (literature-table anahtari) ya da repodaki bir olcume
  (dosya/komut) baglanir. Baglanamiyorsa iddia yazilmaz, "dogrulanmadi" diye isaretlenir.
- Kaynak eklemek icin `/kaynak-ekle` skill'ini kullan; kunyeyi asla bellekten yazma.
- Bir bolumu bitirince `hakem-2` alt ajanina okut (metodoloji + iddia denetimi).
- Sonuc rakamlari metne elle kopyalanmaz; hangi `results/` / manifest dosyasindan geldigi yazilir.
- Ozgunluk dili temkinli: "bildigimiz kadariyla", tarama kapsami ve tarihiyle birlikte.

### Tez metni (LaTeX, 2026-11-30)
- Kaynak `docs/thesis/latex/` (Gazi FBE sablonu v10, yuksek lisans, numarali atif); derleme Overleaf'te.
  Akis ve dosya haritasi: `docs/thesis/latex/README.md`. `tez_ayarlar.tex`'e dokunma.
- Ilk donem kapsami: 1 Giris, 2 Literatur, 3 Yontem, 4 Yapilan calismalar ve on bulgular, 5 Sonuc ve calisma plani.
- `kaynaklar.bib` URETILIR (`scripts/literature/build.py`; hook elle duzenlemeyi engeller). Atif `\cite{<seed.tsv anahtari>}`.
- FBE kilavuzu kurallari: GIRIS'te numarali alt baslik YOK (yalniz `\underline{}` ara baslik); literaturde
  gecmis zaman; ucuncu tekil sahis; ondalik virgul, binlik bosluk; cizelge basligi ustte, sekil alti nokta yok;
  dipnotta kaynak gosterilmez; Ozet/Abstract tek paragraf, italik/formul/sembol yok.

### Taslak ve ozgunluk akisi (2026-11-30, kullanici karari)
- Claude bolum TASLAGI hazirlar (`docs/thesis/taslak/<bolum>-taslak.md`, yogun NOT bicimi, cilali paragraf degil);
  yazar kendi cumleleriyle `.tex`'e donusturur. Claude `.tex`'e DUZYAZI yazmaz: yalniz denklem, cizelge, sekil,
  LaTeX ve yazarin metnine oneri. Akis, taslak bicimi ve esikler: `docs/thesis/taslak/README.md`.
- Tespitten kacirmaya yonelik is YAPILMAZ (kelime degistirme / "insanlastirma"). Ozgunluk yazarin donusumuyle
  ve beyanla saglanir (Gazi UYZ rehberi: aciklama yukumlulugu; YOK 2024: seffaflik).
- Her bolum adiminda `docs/thesis/yz-kullanim-kaydi.md` satiri guncellenir; tezdeki beyan paragrafi oradan yazilir.
- Overleaf'ten indirilen her bolum icin `python scripts/thesis/ozgunluk.py <bolum> --spans` kos; uyari varsa
  yazara goster (TASLAK uyarisi = donusum eksik; KAYNAK = atifsiz aktarma suphesi; KENDI = oz-intihal riski).
  Turnitin on taramasi danisman hesabinda "depo yok" ile.
