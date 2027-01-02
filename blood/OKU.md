# COUNCIL'in Blood ile yazılan parçaları

COUNCIL'in Python parçaları burada, aynı davranışla, [Blood](https://blood-lang.org) diliyle yeniden yazılır. Ölçü tektir: aynı girdiye aynı çıktı. Python'daki aslı yerinde durur ve cevap anahtarıdır.

| Parça | Klasör | Aslı | Durum |
|---|---|---|---|
| Not araması | `arama/` | `council/index.py` | `Index` sınıfının aramaları ve `excerpt` aynı: süzme, gizleme, eşanlamlı, karşılama, geçmeyen söz, tek notu yenileme, klasörle eşitleme. Becerilerin `build_query`'sinin yalnız gövdeleri var (`govdeler`) |
| Notları okuma ve yazma | `saklama/` | `council/store.py`, `council/index.py` | Okur: yol denetimi, notu ve özet kodunu verme, not ve beceri listesi, bölümler, kısa başlık listesi, uzun metni parçalama, bölüm bulma. Yazar: yeni not, düzenleme, silme, taşıma, birkaç notu birlikte yazma, oturum kartı ve arşivi, günlük, yeni konu; kilit ve git geçmişi Python ile ortak. Yazma yalnız uydurma klasörde denendi. Henüz yok: klasörü ilk açma ve `repair`, yedekleme, `session-logs.json`, sunucunun yazmadan önce ve sonra araya giren denetimleri (`write_guard`, `validate`, `before_write`, `after_write`). Harf tablolarını `arama/`dan alır |
| Hatırlatmanın hazır parçaları | `hatirlatma/` | `council/similar.py`, `council/history.py`, `council/learn.py` | Benzer beceri ve kural kümeleri (`groups`, `key`), başka yardımcıların kayıtlarını sayma ve oturum başı bölümü (`count`, `start_section`), bunların kullandığı gizli söz bulma ve beceri okuma (`find_secret`, `parse_skill`). Kayıt ekleme (`upsert`) `aktarim/` içindedir |
| Hatırlatma metni | `baglam/` | `council/context.py`, `council/similar.py`, `council/flags.py`, `council/store.py` | Yardımcıya giden metnin kendisi: mesajla giden notlar ve beceriler (`relevant`, `skills_block`, `SessionSeen`), oturum başı (`start_plan`, `bootstrap`), dersler ve tarifler (`skills_start`), haftalık benzerler satırı (`weekly_line`), ekrana yazma (`render`'lar), notların son değiştiği gün (`updated`, `saklama/` içinde). Çağıran verir: saatler, yedek ve güncelleme haberi, bağdaştırıcı rafı ve Notion satırları, kısaltma damgası |
| Geçmiş aktarımı | `aktarim/` | `council/transfer.py`, `council/history.py` | Gizli sözleri ayıklama (`mask`), kişinin yazdığını ayırma (`typed`), oturum dosyasından kısa kayıt (`read_session`) ve düz metin (`render`), klasör ve proje adı, gelen kayıtları aylık nota işleme (`upsert`). Kayıtları gönderme ve neyin gönderildiğini izleme (`sync`, `pending`, `mark_sent`, `catch_up`), oturumları listeleme ve gösterme (`_list`, `_show`). Ağa kendisi çıkmaz, arka plan işini kendisi başlatmaz: ikisini de çağıran yapar. Gerçek kullanımda `gonder_hepsini`ye gönderen iş verilir; `gecmis_gonder` cevapları önceden alır, yalnız karşılaştırma içindir. `sessions` komutunun seçeneklerini okuyan kısım (`cli`) ile açma kapama Python'da kalır. Kancaya henüz bağlı değil: kanca bu iş için hâlâ `transfer.py`'yi çağırır |
| Öğrenme ve düzen | `ogrenme/` | `council/flags.py`, `council/recall.py`, `council/learn.py`, `council/librarian.py`, `council/shorten.py` | Not işaretleri (`Flags`, `flag_lines`, `report`), geri çekilmiş konular (`parse`, `entries`, `problems`, `finder`, `apply`, `reopen_if_inside`), kullanıcıya gösterilen satır (`display_line`), mesaja uyan beceriyi bulma (`current_request`, `skills`, `lessons`, `live_among`, `match`, `offer`, `index`), beceri ve kural yazma (`write_skill`, `propose_skill`, `add_rule`), geri alma (`unlearn`), geri bildirim ve sayaçlar (`feedback`, `note_pointed`, `note_opened`, `reuse`, `summary`), raf düzeni (`Librarian`), uzun notları kısaltma (`Shortener`, `problem`). Yeni kimliği, saati ve becerinin hangi işte yazıldığını çağıran verir: iş defteri (`council/workshop.py`) Python'da kalır. Henüz yok: sunucunun yazma izni denetimi (`write_guard`). Yazma yalnız uydurma klasörde denendi |
| Program | `program/` | | Python'un yanında açık duracak tek program: `program dinle KLASÖR` satır satır JSON istek alır, `arama/`, `saklama/`, `hatirlatma/`, `ogrenme/`, `baglam/` ve `aktarim/` cevaplar. `program oturumlar` oturum dosyalarının durduğu bilgisayar içindir; sunucunun `dinle`si oturum dosyası okuyamaz. Henüz kullanımda değil |
| Kanca | `kanca/` | `council/hook.py` | Beş olay aynı. Geçmiş aktarımı (`transfer.py`), Antigravity, `sessions` ve `connect` için işi `~/.council/hook.py`'ye devreder. Mac'in vekil sunucu ayarını okuduğu için yalnız Mac'te derlenir |

## Çalıştırma

```sh
sh blood/derleyici.sh blood/derleyici                        # Blood 0.0.28'i indirir, sağlamasına bakar
BLOOD=$PWD/blood/derleyici/blood sh blood/dene.sh arama      # derle, denetle, Python ile karşılaştır
BLOOD=$PWD/blood/derleyici/blood sh blood/dene.sh saklama
BLOOD=$PWD/blood/derleyici/blood sh blood/dene.sh hatirlatma
BLOOD=$PWD/blood/derleyici/blood sh blood/dene.sh ogrenme
BLOOD=$PWD/blood/derleyici/blood sh blood/dene.sh ogrenme-yazma
BLOOD=$PWD/blood/derleyici/blood sh blood/dene.sh baglam
BLOOD=$PWD/blood/derleyici/blood sh blood/dene.sh aktarim
BLOOD=$PWD/blood/derleyici/blood sh blood/dene.sh kanca      # yalnız Mac
```

`dene.sh` fark bulursa hata koduyla biter. Aynısı GitHub'da `.github/workflows/blood.yml` ile çalışır. Aramada `adimlar.py`, okumada, hatırlatmada, öğrenmede ve hatırlatma metninde `karsilastir.py` (becerileri bulmada `raf.py`, beceri yazma ve raf düzeninde `ogren.py`, kısaltmada `kisa.py`, geçmiş aktarımında `gizle.py`, `oturum.py` ve `durum.py`), yazmada `yazma.py` iki tarafa aynı işleri sırayla yaptırır (yaz, sil, eşitle, ara, oku, böl), `hata_koy.py` Blood koduna bilerek hata koyup bunun yakalandığını gösterir. Karşılaştırmada uydurma notlar ve bu bilgisayarda açılan sahte bir sunucu kullanılır; gerçek hafızaya gidilmez.

## Kurallar

- Yeni parça: `blood/<ad>/` içinde kod ve denetimleri, `blood/olcum/<ad>/` içinde karşılaştırması, `dene.sh` ile `blood.yml` içinde satırı olur.
- Aslı değişirse Blood hâli de aynı değişiklikte güncellenir.
- Şifreleme, giriş ve sunucunun güvenli bağlantısı Blood'a taşınmaz: Blood 0.0.28 bu kısımlar için "canlıda kullanmayın" diyor. Kancada güvenli bağlantıyı `/usr/bin/curl` kurar, anahtar komut satırında görünmez.
- `arama/harf.blood` ve `kanca/sozler.blood` elle yazılmaz. Üretmek: `python3.12 blood/olcum/arama/harf_uret.py blood/arama/harf.blood` ve `python3 blood/olcum/kanca/soz_uret.py council/hook.py > blood/kanca/sozler.blood`.
- Blood'un kılavuzu derleyicinin içindedir: `blood guide`, `blood guide KONU`, `blood show SEMBOL`.

## Köprü: Python, Blood'u nasıl çağırır

Karar (Kerem, 2 Ocak 2027): yanında açık duran **program**. Blood'da bir hata çıkınca sunucu ayakta kalır, program yeniden açılır. İki yol aynı arama koduyla denendi: yanında açık duran **program** (`program dinle`) ve aynı süreçte **kütüphane**. 500 uydurma not, 300 soru, buluttaki Linux makinesi:

| | Bugünkü Python | Program | Kütüphane |
|---|---|---|---|
| Açılış (dizin sıfırdan) | 2,9 sn | 0,08 sn | 0,08 sn |
| Bir soru, ortanca | 18,8 ms | 0,51 ms | 0,22 ms |
| Yalnız köprünün payı | yok | 0,17 ms | 0,006 ms |
| Tek notu yenileme | 7,1 ms | 0,9 ms | 0,8 ms |
| Eklenen bellek | 43 MB | 39 MB | 36 MB |
| Blood hata verip durursa | | yeniden açılır, 0,1 sn sonra aynı sonuç | Python ayakta, dizin yeniden kurulur |
| İç içe çağrı taşarsa | | yeniden açılır, 0,1 sn sonra aynı sonuç | **Python da düşer** |
| Blood takılırsa | | süre dolunca kapatılıp açılır (denemede 5 sn) | **Python takılır, dışarıdan öldürmek gerekir** |

Yinelemek (`BLOOD` derleyicinin tam yolu): `python3.12 blood/olcum/kopru/hazirla.py /tmp/kp`, `sed 's/range(160)/range(500)/' blood/olcum/arama/uydurma.py > /tmp/uydurma.py`, `ARAMA=/tmp/kp python3.12 /tmp/uydurma.py`, `python3.12 blood/olcum/kopru/olc.py /tmp/kp`. Deneme kodudur, `dene.sh` çalıştırmaz.

## Yazma işini sunucuya bağlarken

- Program yazarken kilidi (`.write.lock`) kendisi alır. Sunucu kilidi tutarken programdan yazma isterse ikisi birbirini bekler.
- Program istekleri sırayla cevaplar: kilit başkasındayken gelen arama da bekler.
- Süre dolunca programı öldürmek yazmada tehlikelidir: iş diske yazılmış, yalnız geçmişe işlenmesi kalmış olabilir. Yarıda kalan yazma kendiliğinden yeniden gönderilmez (günlük iki kez yazılır), yazmaya uzun süre tanınır (her git işi 30 saniye sürebilir, kilit beklemenin sınırı yoktur) ve öldürmeden sonra sunucu `repair` çalıştırır. Programın başlattığı git o ölünce de işini bitirir.
- Saati sunucu verir (`saat` alanı). Günlükten sonra `session-logs.json` dosyasını sunucu yazar.
- Yazma yarıda kesilirse not ya eski ya yeni hâliyle durur: `olcum/saklama/yazma.py` programı yazının ortasında öldürür ve dosya boyunu sınırlar. Elektrik kesilmesi denenmedi; Python da bu durumda yalnız iş kaydı açıkken diske zorlar (`fsync`).

## Bilinen farklar

- Arama dizini bellekte durur, her açılışta klasörden yeniden kurulur (Python diskte saklar). Puanı tam eşit notların sırası yazılış sırasıdır: ilk kuruluşta Blood ada göre, Python işletim sisteminin verdiği sıraya göre yazar; yeniden açılınca Python eski sırayı hatırlar, Blood hatırlamaz.
- Adı UTF-8 olmayan dosya ya da klasör Blood'un not ve beceri listesinde hiç görünmez, içindekiler de; Python listeler. Hafıza klasörünün kendi yolu UTF-8 değilse liste boş çıkar.
- Birleşmiş "token:token:…" dizisi gizli söz aramasını iki tarafta da yavaşlatır: 80 KB'lık böyle bir metin Blood'da 2,0 sn, Python'da 5,5 sn sürdü.
- Elle bozulmuş `flags.json`: eşi olmayan yarım harfin (`\ud83d` gibi) yerinde Blood'un cevabında � durur; dosyaya geri yazmaz, hata verir. Python da öyle yapar, yalnız yolunda `\udc80` ile `\udcff` arası yarım harf olan kaydı atıp kaydeder. 1000 kattan derin iç içe dosyayı (`learning.json` da) Blood hatayla geri çevirir, Python sürümüne göre birkaç bine kadar okur ama geri yazamaz; ikisinde de dosya olduğu gibi kalır. İşaret raporunda tarihi yazı değil sayı ya da liste olan kayıtları Python sıralayabilirse sıralar, Blood hata verir.
- Kendine dönen bağlantı olan beceri ya da proje notunda Python'un beceri listesi hata verir, Blood o notu atlar.
- Beceri puanı üç basamağa yuvarlanırken sayı tam ortadaki değere en yakın sayıysa son basamak bir oynayabilir; bir milyon rastgele puanda hiç görülmedi.
- Konuyu geri getirme, üstündeki konu yüzünden reddedilince Blood yalnız hata yazısını verir; Python'daki `Covered.parent` alanı ayrıca gelmez.
- 950'den uzun bağlantı zincirinde Blood "döngü" der; Python da yaklaşık aynı yerde vazgeçer, sınırı o anki çağrı derinliğine göre oynar.
- Adı UTF-8 olmayan dosyada Python'un eşitlemesi hata verip durur, Blood o dosyayı atlar. Sıfır karakteri içeren yol (diskte olamaz) süzmede farklı davranır.
- Arama harfleri Python 3.12'nin tanıdığı gibi tanır; daha yeni bir Python'un sonradan eklenen harflerinde fark çıkabilir.
- Mesajdaki ya da metindeki yarım emoji (`\ud83d` tek başına) Blood'da � olur; Python özet kodunda hata verir. Dosyadan okunan notta olamaz.
- Notları okumada Python'un `StoreError` sözleri harfi harfine aynıdır; bozuk yazı, açılamayan dosya, dönen bağlantı ve yoldaki sıfır karakteri için yalnız hatanın türü aynıdır. Yol kuralları Python 3.12'ninkidir.
- Birkaç notu birlikte yazarken iş yarıda hata verirse diske yazılmış notlar Blood'un arama dizinine girer, Python'unkine girmez.
- Kilit dosyası açılamıyorsa Blood "dosya" hatası verir, Python önce girdiyi denetler. UTF-8 olmayan ortam değişkenleri git'e geçmez.
- Kanca mesajda 7 saniyede vazgeçer (Python 8'de, uygulama onu daha önce kapatır) ve başka adrese yönlendirilirse gitmez.
- Kayıtta bozuk harf varsa Python durur, Blood sürdürür.

`olcum/arama/` içindeki `eski.py`, `karsilastir.py`, `python_ayni.py` ve `olcum/kanca/` içindeki `gercek.py`, `sure.py` kişinin kendi notları ya da kayıtlarıyla elde çalıştırılır; notlar depoya konmaz.
- Elle bozulmuş `learning.json`: yarım harf geri yazılamadığında Python boş bir `.learning.json.tmp` bırakır, Blood bırakmaz. Sayacı 64 bite sığmayan beceride Blood hata verir, Python sayar. Elle yazılmış saatler Python 3.12'nin okuduğu gibi okunur; başka Python sürümleri bazı tuhaf yazılışları (`10:00:00:12` gibi) başka okur.
- Kısaltmada satır sırası `²` gibi rakam sayılan ama sayı olmayan bir harfse, başında ya da sonunda \x1c ile \x1f arası bir harf varsa ya da 4300 basamağı aşarsa Python beklenmeyen hata verir, Blood "yazılabilecek satır değil" der. Başlangıç notlarının payları `council/context.py`'den elle alındı; orada değişirse `kisalt.blood`'daki `PAY` ve `HEPSI` de değişmeli (`kisa.py` bunu yakalar).
- Elle bozulmuş kısaltma kayıtları: 309 basamaktan uzun sayıda Python hata verir, Blood sonsuz sayar; `pairs` içinde iki harflik yazı ya da iki alanlı nesne varsa Python onu çift sayar, Blood "bozuk kayıt" der; eski satırda ya da yolda yarım harf varsa ikisi de geri almaz, Python boş bir `.core.md.tmp` bırakabilir ya da başka sözle geri çevirir.
- Notların günleri: Python geçmişi arka planda okur, hazır olana kadar tarihi yazmaz; yeni kayıttan sonraki ilk mesajda bir önceki günü yazabilir. Blood ilk soruda kendisi okur ve tarihi hemen doğru yazar. O ilk okuma mesajı bekletir: 8.000 kayıtlık geçmişte 1, 30.000 kayıtta 4 saniye ölçüldü. 10 saniyede bitmezse tarihsiz sürer, on dakika sonra yeniden dener; sonraki okumalarda iki git işinin sınırı üçer saniyedir. Sunucu açılışta `gunleri_kur` istemeli: o zaman ilk mesaj beklemez, sınır 30 saniyedir. Adı yalnız rakam olan bir dosya (`123`) kaydedilmişse Python onu saat sanıp ardından gelen notlara 1970 yazar, Blood yazmaz. 9999 yılından sonraki kayıtta Python tarihi boş bırakır, Blood yazar.
- Oturum başı metninin harf sınırı 64 bite sığmayan bir sayıysa Blood isteği geri çevirir.
- Gizli söz ayıklamasında bilinen fark yoktur; kalıplar `council/transfer.py`'de değişirse `aktarim/gizle.blood` da değişmeli. Çevresindekiler: eşi olmayan yarım harf kayıtta � olur, Python o kayıtla birlikte bütün isteği geri çevirir. Gönderirken Python kaydı yollar ama durum dosyasını yazamaz, her seferinde yeniden yollar; Blood bir kez yollar. Düz metinde yazı beklenen yerde yarım harfli bir liste ya da nesne varsa Blood bütününü gizler. Adı UTF-8 olmayan oturum dosyası ya da klasörü atlanır. Kimliği yazı olmayan kaydı gönderilmiş saymak (`mark_sent`) iki tarafta farklı adla tutulur. 1000 kattan derin iç içe satırı Blood atlar, Python sürümüne göre okur ya da durur. UTF-16 yazılmış satırı Blood atlar. 1678'den önceki ve 2261'den sonraki oturum saatinin yerine dosyanın değiştiği an yazılır. 1000 yılından önceki kayıtta yılın basamakları Python'un çalıştığı işletim sistemine göre değişir, Blood başına sıfır koymaz. Okunamayan oturumu gösterirken hatanın işletim sistemindeki sözü yazılmaz. Çok iç içe yazılmış durum dosyasında Python hata verir, Blood dosyayı boş sayar.
