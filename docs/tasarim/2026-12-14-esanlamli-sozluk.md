# Eşanlamlı sözlük (fikir 10)

Durum: proje sahibi onayladı (14.12), yazıldı ve ölçüldü. Kaynak fikir: Avenox v3.25 terim sözlüğü (kod alınmadı).

## Sorun
Arama sözcük eşler (FTS5: SQLite'ın tam metin arama modülü). "Benim ne iş yaptığımı biliyorsun değil mi?"
sorusunda "iş" yazıyor, notta "memur"; ortak sözcük yok, kayıtlı 17 sorudan aramada kaçan budur.

## COUNCIL'de karşılığı
Yok. Yakın olanlar: ajan talimatındaki "en çok üç kez başka sözcükle yeniden ara" (05.12) ve zayıf sonuçta
`hint`. İkisi de ajana bırakır; sözlük bunu hafızanın kendisine taşır.

## Tasarım
- **Tek not:** `knowledge/esanlamlar.md`. Her satır bir grup: `- iş = memur = görev`. En az iki terim;
  `=` olmayan satırlar, başlıklar ve kod blokları yok sayılır. Bir terim birden çok gruptaysa grupları birleşir.
  Not yoksa arama bugünküyle aynıdır.
- **Eşleme:** sorgudaki içerik sözcükleri (bağlaç ve istek sözcükleri atılmış) terimlerle aramanın kullandığı
  biçimde eşlenir; 3 harf ve daha kısa terimler yalnız tam sözcük olarak ("iş" terimi "iş" sözcüğünü bulur,
  "istiyorum"u bulmaz).
- **Sıra değişmez:** önce bugünkü arama aynen çalışır. Eşleşen terim varsa, sorguda olmayan eşanlamlılarıyla
  ikinci bir arama yapılır; önceki sonuçlarda olmayan bölümler **en çok 3 tane, listenin arkasına** eklenir.
  Her birinde `"via": "memur"` alanı olur, ajan neden geldiğini görür. Sözlük notunun kendisi bu eklere girmez.
- **Kapsam:** `council_search` ve `council search`. Mesajla kendiliğinden gelen bağlama ancak ölçüm zarar
  göstermezse eklenir (aynı puan eşiği ve bütçe ile).
- **Maliyet:** model ya da bellek yok; sözlük notu değişmedikçe yeniden okunmaz; ikinci arama yalnız sorguda
  sözlükte geçen bir sözcük varken yapılır.

## Ölçüm (kurmadan önce, sunucuda canlı veri yalnız okunur, kopyaya taslak sözlük eklenir)
- `council check` 17 soru — bugün: kendiliğinden 16/17, aramayla 16/17. Beklenen: aramayla 17/17, diğerinde düşüş yok.
- Eski 84 soruluk küme (A/B/C): doğrudan sonuçların sırası aynı kalmalı (test bunu zorunlu tutar), C'de kazanç sayılır.
- Kabul: hiçbir kayıtlı soru kaybedilmez; geçmezse eklenmez.

## Testler
Not yokken sonuç birebir aynı; doğrudan sonuçların sırası aynı; ekler arkada, en çok 3, `via` dolu, tekrar yok;
kısa terim yalnız tam sözcükle; sözlük notu eklerde yok; bozuk satırlar yok sayılır.

## İlk sözlük (kullanıcı onaylar)
`- iş = işi = memur = görev = meslek` ile başlanır (ölçüme bakınız); gerisini kullanıcı ya da ajan zamanla ekler.

## Yazarken değişenler (ölçümden sonra)
- "iş" sadeleşince İngilizce dolgu sözcüğü "is" ile aynı oluyor ve aramadan atılıyordu. Sözlük, sorgunun bütün
  sözcüklerine bakar (dolgu sözcükleri dahil): notta yazılan terim bilerek yazılmıştır.
- İlk sürüm ekleri puana göre sıralıyordu; "memur" çok notta geçtiği için üç yerin hepsini o alıyor, beklenen
  not 9. sırada kalıyordu. Şimdi her eşanlamlı, notta yazıldığı sırayla, sırayla bir yer alır.
- Sözlük notunun kendisi, yalnız onun içinde aranırsa gelir (yoksa "görev" araması onu 1. sıraya koyuyordu).
- Mesajla kendiliğinden gelen bağlama eklenmedi: ölçümde hiçbir şey değiştirmedi.

## Ölçüm (14.12, sunucuda canlı verinin kopyası; canlı veri yalnız okundu)
| | kayıtlı 17: kendiliğinden | kayıtlı 17: aramayla | 84 soru: aramayla (A/B/C) | 84: 1. sırada | 84: kendiliğinden |
|---|---|---|---|---|---|
| Önce (eski kod, sözlük yok) | 16 | 16 | 56 (26/20/10) | 34 | 54 |
| Yeni kod, sözlük yok | 16 | 16 | 56 | 34 | 54 |
| Yeni kod, `iş = memur = görev = meslek` | 16 | 16 | 56 | 34 | 54 |
| Yeni kod, `iş = işi = memur = görev = meslek` | 16 | **17** | **57** (26/20/**11**) | 34 | 54 |

Doğrudan sonuçların sırası 84 sorunun hepsinde eski kodla birebir aynı. Sınır: sözlük satırı ve sıralama
kuralı aynı soru kümesine bakılarak seçildi; bağımsız doğrulama yeni sorularla olur. İlk sözlük ikinci satırla
başlar ("işi" biçimi olmadan "iş" sorusu düzelmiyor).
