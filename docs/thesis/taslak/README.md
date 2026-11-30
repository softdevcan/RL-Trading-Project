# Tez taslakları ve özgünlük akışı

Bu klasör tez bölümlerinin **yoğun not biçimindeki taslaklarını** tutar. Taslağı Claude hazırlar.
Tez metni (`docs/thesis/latex/bolum/*.tex`) yazarın bu notlardan **kendi cümleleriyle** kurduğu metindir.
Yazarın üzerinden geçmediği hiçbir cümle teze girmez.

Dayanak (2026-11-30'da okundu):
- Gazi Üniversitesi *Üretken Yapay Zekâ Araçlarının Kullanımına İlişkin Etik İlkeler ve Öneriler Rehberi* (Sürüm 1.0):
  ÜYZ "fikir üretme, geliştirme ve kavramada ek kaynak olarak" kullanılabilir, özgün çalışmanın yerine kullanılamaz.
  Tezde kullanıldıysa "dokümanlarda uygun bir şekilde ve yerde beyan edilir".
- YÖK *Üretken Yapay Zekâ Kullanımına Dair Etik Rehber* (2024): şeffaflık. ÜYZ'nin hangi aşamada ve ne ölçüde
  kullanıldığı açıkça belirtilir.
- Gazi FBE tezli YL akış şeması: Turnitin, kabul edilebilir azami benzerlik **%20**. Danışman hesabında
  **"depo yok"** seçilir (Gazi kütüphanesinin Turnitin notu). Aksi halde sonraki taramalarda tez kendisiyle eşleşir.

## Akış (her bölüm)

| # | Adım | Kim | Çıktı |
|---|---|---|---|
| 1 | Taslak: paragraf paragraf notlar (biçim aşağıda) | Claude | `taslak/<bölüm>-taslak.md` |
| 2 | Dönüştürme: notlardan kendi cümlelerinle metin; zenginleştirme, "SENİN YORUMUN" alanları | Yazar | `latex/bolum/<bölüm>.tex` |
| 3 | Düzyazı dışı kısımlar: denklem, çizelge, şekil, LaTeX, kaynakça, sembol listesi | Claude | `.tex` içinde |
| 4 | Dil ve biçim önerileri: yazarın metni üzerinde öneri; yazar kabul eder ya da etmez | Claude → Yazar | `.tex` |
| 5 | Yerel ön tarama: `python scripts/thesis/ozgunluk.py <bölüm> --spans` | Claude | uyarı listesi |
| 6 | Hakem okuması: `hakem-2` (metodoloji ve iddia denetimi) | Claude | bulgu listesi |
| 7 | Turnitin ön taraması: danışman hesabı, depo yok, alıntılar ve kaynakça hariç | Yazar + danışman | oran |
| 8 | Kayıt: [../yz-kullanim-kaydi.md](../yz-kullanim-kaydi.md) satırı güncellenir | Claude | kayıt |

Overleaf'te yazılan metin, 5. adımdan önce **Menu → Download → Source** ile indirilip `docs/thesis/latex/`
üzerine açılır ([../latex/README.md](../latex/README.md)).

## Taslak biçimi

Taslak cilalı paragraf **değildir**. Not biçimi, anlamı sabit tutar ve cümle kurmayı yazara bırakır.

```
### <Ara başlık>
**[P1] Amaç:** paragrafın tek cümlelik işi
- iddia: ... \cite{Anahtar}                 # literatür iddiası -> seed.tsv anahtarı
- dayanak: <dosya / ölçüm JSON alanı>        # repo iddiası -> dosya yolu; rakam elle uydurulmaz
- [DOĞRULA] ...                              # henüz bağlanamayan iddia; bağlanmadan teze girmez
- [KARAR] ...                                # yazarın vereceği karar
- SENİN YORUMUN: ...                         # yazarın katkısı; savunmada soru gelecek yer
**Terim ve ifade önerileri:** ...            # Türkçe akademik terim (sözlük: docs/sozluk.md)
```

Kurallar:
- Her iddia bir `\cite` anahtarına ya da repodaki bir dosyaya bağlanır (`docs/thesis/CLAUDE.md`).
  Anahtar `latex/kaynaklar.bib` içinde olmalı.
- Rakamlar taslağa ölçüm dosyasından alınır ve dosya yolu yanına yazılır.
- Kaynak metinden çeviri ya da aktarma yapılmaz. Doğrudan alıntı gerekiyorsa tırnak + atıf + sayfa.
- Kılavuz kuralları: Giriş'te numaralı alt başlık yok; literatürde geçmiş zaman; üçüncü tekil şahıs;
  ondalık virgül.

## Ön tarama eşikleri (iç hedef, resmi değil)

`scripts/thesis/ozgunluk.py` aynı 8 kelimelik dizileri arar. Tırnak içindeki alıntılar hariç tutulur
(Gazi benzerlik formundaki "tırnak içerisindeki ifadeler hariç" ölçütü).

| Denetim | Uyarı eşiği | Anlamı |
|---|---|---|
| Taslakla ortak pay | > %20 ya da tek dizi ≥ 15 kelime | Dönüştürme tamamlanmamış: bölüm yazarın cümleleri değil |
| Tek Zotero kaynağıyla ortak pay | > %1 | Atıfsız aktarma şüphesi (Gazi formundaki %1 küçük eşleşme süzgeci) |
| Kendi önceki belgelerimizle (`docs/thesis/*.md`) | > %5 | Öz-intihal riski: seminer raporu daha önce Turnitin'e girdiyse |
| Atıfsız paragraf (≥ 40 kelime) | bilgi | Literatür bölümünde her paragraf en az bir atıf taşımalı |
| `\yazilacak` | bilgi | Teslimden önce sıfır olmalı |

Turnitin'de iç hedef: toplam **≤ %10**, tek kaynak **≤ %2** (%20 sınırına güvenlik payı). Kapak ve etik
beyan gibi şablon sayfalar her tezde eşleşir; bölüm taramalarında bunları çıkar.

Sınır: yerel tarama yalnız Zotero'da tam metni olan kaynaklara (2026-11-30: 77) ve repodaki belgelere karşıdır.
Turnitin'in veritabanının yerini tutmaz.
