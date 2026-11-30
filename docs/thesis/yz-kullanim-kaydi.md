# Üretken yapay zekâ kullanım kaydı (tez)

Gazi Üniversitesi ÜYZ etik rehberinin (Sürüm 1.0) "açıklama yükümlülüğü" ve YÖK etik rehberinin (2024)
şeffaflık ilkesi gereği tutulur. Tezdeki beyan paragrafı bu kayıttan yazılır. Akış: [taslak/README.md](taslak/README.md).

Araç: Claude (Anthropic), Claude Code üzerinden. Model sürümü her satırda.

## Bölüm kaydı

| Bölüm | Taslak (Claude) | Dönüştürme (yazar) | Dil/biçim önerisi (Claude) | Kaynak doğrulama (Claude) | Ön tarama | Hakem | Turnitin |
|---|---|---|---|---|---|---|---|
| 1 Giriş | 2026-11-30, `claude-opus-5-5` | — | — | anahtarlar `kaynaklar.bib`'de denetlendi | — | — | — |
| 2 Literatür | — | — | — | — | — | — | — |
| 3 Yöntem | — | — | — | — | — | — | — |
| 4 Yapılan çalışmalar | — | — | — | — | — | — | — |
| 5 Sonuç | — | — | — | — | — | — | — |
| Özet / Abstract | — | — | — | — | — | — | — |

"Dönüştürme" sütununa yazar, bölümün tüm cümlelerinin üzerinden geçtiği tarihi yazar.
"Ön tarama" sütunu `scripts/thesis/ozgunluk.py` çıktısının JSON yolunu taşır.

## Düzyazı dışı katkılar

Denklem dizgisi, çizelge ve şekil kodu, kaynakça üretimi (`scripts/literature/build.py`), sembol listesi.
Deney kodu ve ölçümler de yapay zekâ destekli geliştirildi. Bu, Yöntem bölümünde ayrıca belirtilir.

## Beyan paragrafı (taslak; yeri danışmanla seçilir: Önsöz ya da Yöntem)

> Bu tez çalışmasında üretken yapay zekâ aracı Claude (Anthropic) şu amaçlarla kullanılmıştır: bölüm
> taslaklarının ve ana hatlarının hazırlanması, dil ve biçim düzeltme önerileri, kaynak künyelerinin
> doğrulanması, LaTeX dizgisi ve deney yazılımının geliştirilmesi. Tez metni yazar tarafından yazılmış;
> tüm içerik, bulgu ve yorumların doğruluğundan yazar sorumludur.

Son biçimi danışman onayından sonra kesinleşir.
