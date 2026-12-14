# Nota "yanlış / eskimiş" işareti (14.12)

Kaynak: Avenox v3.23–v3.27 incelemesinden çıkan fikir (yalnız fikir, kod alınmadı).

## Sorun

Otomatik bağlamda gelen bir not yanlış ya da eskimiş olabilir. Doğrusunu bilen ajan notu düzeltir. Bilmeyen ajan
ise bunu bir sonraki ajana iletemez: aynı metin her seferinde güvenilir bir not gibi yeniden gelir.

## COUNCIL'de karşılığı var mıydı

Yoktu. Geri bildirim yalnız beceriler için vardı (`council_skill_feedback`: işe yaradı / yaramadı / yanlış).
Sıradan notlar için hiçbir işaret yoktu.

## Tasarım

- Yeni araç `council_flag(path, why, section="", kind="stale")`. `kind` değerleri: `wrong`, `stale` ya da işareti
  kaldırmak için `clear`. `why` zorunludur: ne yanlış, yerine ne biliniyor.
- İşaret, kapsadığı her bölümün o anki metnine bağlıdır. Her bölüm için başlığı ve metninin özeti (hash: metinden
  üretilen kısa parmak izi) saklanır.
- Aynı metin yeniden verildiğinde yanına `⚠ Flagged out of date …` uyarısı eklenir. Bu dört yerde olur:
  - her mesajdaki otomatik bağlam,
  - oturum başı bağlamı,
  - arama sonucu (`flags` alanı),
  - `council_read`.
- Bölümün metni değişince o bölümün işareti düşer. Hiçbir bölümü değişmeden kalmamış işaret dosyadan silinir.
- Arama sırası değişmez: işaretli bölüm yine bulunur, yalnız uyarıyla gelir.
- Kayıt yeri `<data>/flags.json`, kasanın (vault) dışındadır. Yedek kopya `.council/flags.json` içindedir.
- `council check flags` hâlâ geçerli işaretleri listeler. İşaret varsa çıkış kodu 1 olur ("bakılacak bir şey var").
- Ajan yönergesine iki satır eklendi:
  - Doğrusunu biliyorsan notu düzelt, bilmiyorsan işaretle.
  - ⚠ ile gelen bölümü kullanmadan önce doğrula.

## Ölçüm (sunucuda, canlı verinin kopyasında, yalnız okuyarak; 14.12)

| Koşu | Kayıtlı 17: kendiliğinden | Kayıtlı 17: arama | 84 soru: arama | 84: ilk sırada | 84: kendiliğinden | Uyarılı bağlam |
|---|---|---|---|---|---|---|
| Önceki kod (10. fikir dalı) | 16 | 16 | 56 | 34 | 54 | 1* |
| Yeni kod, işaret yok | 16 | 16 | 56 | 34 | 54 | 1* |
| Yeni kod, 20 bölüm işaretli | 16 | 16 | 56 | 34 | 54 | 39 |

\* Bu uyarı bir notun kendi metnindeki ⚠ işaretidir; araçla ilgisi yoktur.

Üç koşunun 84 sorusunda da arama sırası birebir aynı kaldı. İşaretlerle otomatik bağlam %2,6 uzadı
(262.211 → 269.081 karakter).
