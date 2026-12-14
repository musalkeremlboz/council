# Benzer beceri ve kuralları yan yana gösterme (14.12)

Kaynak: Avenox v3.23–v3.27 incelemesinden çıkan fikir (yalnız fikir, kod alınmadı).

## Sorun

Ajanlar zamanla aynı işi anlatan birden çok beceri ve kural kaydediyor. 05.12 incelemesi başlık ve "When"
köklerine bakarak 3 yakın çift buldu; biri gerçek tekrardı (oturum başı notlarını kısaltma). Bunları kendiliğinden
gösteren bir şey yoktu.

## COUNCIL'de karşılığı var mıydı

Kısmen. `council_rule`, yeni bir kural eskisine çok benziyorsa onu eklerken "tekrar olabilir" der. Beceriler
arasında ya da beceri ile kural arasında hiçbir karşılaştırma yoktu.

## Tasarım

- **Karşılaştırılanlar:** canlı her becerinin başlığı ile "When" satırı ve `rules.md` ile `projects/*/rules.md`
  içindeki her tarihli kural satırı. Proje kurallarına işaret eden `[kapsam: …]` satırları kural sayılmaz.
- **Ölçüt:** iki öğe, aramanın kullandığı sözcük köklerinden en az 4'ünü paylaşıyorsa ve bunlar kısa olanın
  sözcüklerinin en az %60'ıysa benzerdir. Kök, sözcüğün ekleri atılmış hâlidir.
- **Gruplama:** benzer çiftler zincirlenerek gruplanır.
- **Hız:** yalnız ilk dört harfi ortak en az 4 sözcüğü olan çiftler tek tek karşılaştırılır. Böylece gerçek veride
  süre 30 saniyeden 0,75 saniyeye indi, sonuç aynı kaldı.
- **Hafıza değişmez:** birleştirme ya da silme yok. Tek dosya yazılır: haftalık hatırlatmanın neyi gördüğünü tutan
  `<data>/similar.json`, kasanın (vault) dışında.
- **Panel:** Sağlık sayfasında "Benzer beceriler ve kurallar" kartı.
  - Panelin kuralı gereği yalnız dosya yolları ve tarihler gösterilir: becerinin yolu, kuralın notu ve tarihi.
  - Kural metni ve ortak sözcükler gösterilmez.
  - Sonuç, kasa değişene kadar önbellekte tutulur.
- **Komut:** `council check similar`. Grupları, ortak sözcükleri ve kural metinlerini yazar.
- **Haftalık hatırlatma:** haftanın ilk oturum başında, önceki haftada olmayan bir grup varsa
  `[COUNCIL maintenance]` satırı çıkar. Ajan bunu kullanıcıya bir kez söyler; aynı hafta yeniden çıkmaz.

## Ölçüm (sunucuda, canlı verinin kopyasında, yalnız okuyarak; 14.12)

Kopyada 200 canlı beceri ve 52 kural vardı.

| Eşik (pay / en az sözcük) | Grup | Öğe |
|---|---|---|
| 0,6 / 5 | 7 | 19 |
| **0,6 / 4 (seçilen)** | 7 | 19 |
| 0,6 / 3 | 7 | 19 |
| 0,5 / 4 | 19 | 50 |
| 0,7 / 3 | 2 | 4 |

Seçilen eşikteki 7 grubun hepsi gerçekten aynı işi anlatıyor: belge üretme, oturum başı notlarını kısaltma (iki beceri ve kuralı), sürüm yayınlama, sunucuyu güncelleme (beceri ve kural), alt ajanlarla çalışma ve benzeri. 05.12'deki gerçek tekrar bunların içinde. Arama değişmedi: kayıtlı 17 soruda sonuç önce de sonra da 16/16.
