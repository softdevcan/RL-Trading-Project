# Tez LaTeX kaynağı (Gazi Üniversitesi FBE şablonu v10)

Yüksek lisans tezi. Şablon: FBE LaTeX Şablonu v10 (`tez_ayarlar.tex`, kapak görselleri `fig/`). Biçim kuralları
FBE Tez Yazım Kılavuzu'ndan gelir; özeti ve tez yazım kuralları [../CLAUDE.md](../CLAUDE.md).

## Yapı

| Dosya | İçerik | Durum |
|---|---|---|
| `tez.tex` | Ana dosya: tez bilgileri (başlık, düzey, danışman, jüri, tarih) ve bölüm sırası | Düzey YL; yazar, ana bilim dalı, danışman, jüri, tarih **TODO** |
| `tez_ayarlar.tex` | Şablon ayarları. Tek değişiklik: iki satırlı başlık için iç kapaktaki `\vspace` kapatıldı | dokunma |
| `bolum/ch1.tex` | 1. GİRİŞ (numarasız ara başlıklar) | iskelet |
| `bolum/ch2.tex` | 2. KAVRAMSAL ÇERÇEVE VE LİTERATÜR | iskelet |
| `bolum/ch3.tex` | 3. YÖNTEM | iskelet |
| `bolum/ch4.tex` | 4. YAPILAN ÇALIŞMALAR VE ÖN BULGULAR | iskelet |
| `bolum/sonuc.tex` | 5. SONUÇ VE ÖNERİLER (ara değerlendirme + kalan plan) | iskelet |
| `bolum/ozet.tex`, `abstract.tex` | Özet / Abstract; bilim kodu **TODO** | en son yazılır |
| `bolum/sembollervekisaltmalar.tex` | Simgeler ve kısaltmalar (alfabetik) | başlangıç listesi |
| `bolum/ozgecmis.tex` | Özgeçmiş: kişisel bilgi repoya yazılmaz (KVKK); `\label{LastPage}` silinmez | yer tutucu |
| `kaynaklar.bib` | **ÜRETİLİR**: `python scripts/literature/build.py`. Elle düzenleme (hook engeller) | 151 kayıt |
| `gazi-numarali.bst` | Numaralı kaynakça biçimi: ilk atıf sırası, kılavuz 3.12.1 | |

Her bölüm başındaki `%` yorumları o bölümün kaynak belgelerini ve uyulması gereken kuralları listeler.
`\yazilacak{...}` PDF'te gri italik yer tutucu olarak görünür. Teslimden önce hiç kalmamalı:
`grep -rn yazilacak bolum/`.

## Atıf

Metinde `\cite{Anahtar}`; anahtarlar `literature-table.md` / `scripts/literature/data/seed.tsv` anahtarlarıdır
(ör. `\cite{Ansari2024}` → [1]). Kaynakçada yalnız atıf yapılan kaynaklar, ilk atıf sırasıyla listelenir.
Yeni kaynak: `/kaynak-ekle` → `build.py` → yeni `kaynaklar.bib` Overleaf'e yüklenir.

**Bilinen eksik:** künyelerde cilt, sayı ve sayfa yok (`resolved.json` tutmuyor). Bazı yayın yeri
alanları tablo notu biçiminde (ör. "Kitap — Wiley, ISBN …") ve bazı başlıklar kısaltılmış (ör. Optuna).
Bunlar teslimden önce `meta.py` / literatür hattında düzeltilmeli; `.bib` elle düzeltilmez.

## Yazım akışı ve özgünlük

Bölüm taslağı `../taslak/<bölüm>-taslak.md` (Claude, not biçimi) → yazar `.tex`'e kendi cümleleriyle dönüştürür →
`python scripts/thesis/ozgunluk.py <bölüm> --spans` (yerel ön tarama) → `hakem-2` → danışmanla Turnitin ön taraması
(**depo yok**). Kurallar ve eşikler: [../taslak/README.md](../taslak/README.md). Yapay zekâ kullanım kaydı ve beyan
paragrafı: [../yz-kullanim-kaydi.md](../yz-kullanim-kaydi.md).

Enstitü teslimi: FBE akış şeması tez dosyalarını "Word ve pdf" olarak istiyor. LaTeX ile yazanların ne
göndereceği enstitüye (tezkontrolfbe1@gazi.edu.tr) sorulacak. Word zorunluysa yalnız o teslim için pandoc ile
dönüştürülür (biçim yaklaşık kalır). Turnitin PDF kabul eder.

## Overleaf ile çalışma

Derleme Overleaf'te yapılır (pdfLaTeX; yerel MiKTeX'te şablonun paketleri eksik).

1. Paket: `python -c "import shutil; shutil.make_archive('tez_overleaf', 'zip', 'docs/thesis/latex')"`
   (repo kökünden) → Overleaf **New Project → Upload Project**.
2. Overleaf'te ana belge `tez.tex`, derleyici **pdfLaTeX**. BibTeX'i Overleaf kendisi çalıştırır.
3. Repo ile eşitleme: ücretsiz planda Git eşitlemesi yok. Overleaf'te yazılanlar **Menu → Download → Source**
   ile indirilip `docs/thesis/latex/` üzerine açılır ve commit edilir. `kaynaklar.bib` ters yönde akar
   (repo → Overleaf). Overleaf'te değiştirilmez.
