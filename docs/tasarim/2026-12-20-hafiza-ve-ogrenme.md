# Hafıza ve öğrenme · COUNCIL 0.5 adım 3 (20.12)

Durum: yapıldı (kod); veri işleri sunucudan sonra. Kaynak: Konsey Karar 3 (hafıza ve öğrenme) ve Karar 6 adım 3 (`projects/council/konsey-kararlari-2026-12-20.md`).
Kullanıcı 20.12 16:57'de "Adım 3'e geç" dedi. Karar 6'nın çalışma kuralına göre ajan bu adımı onay beklemeden yürütür.
Yalnız şu durumlarda durur: silme, geçmişi yeniden yazma, sürüm ya da site yayını. Sunucuyu yeni koda geçirmeden önce
de kullanıcıya sorulur, çünkü bu değişiklik bütün yardımcıları aynı anda etkiler.

## Amaç

Karar 3'ün metni:

> COUNCIL'da beceriler ikiye ayrılır: tarif (yalnız aynı iş yeniden gelince işe yarar) ve ders (başka işlere taşınır).
> Dersler az ve sade tutulur, kullanıcının okuyup "bunu birlikte öğrendik" diyebileceği dilde yazılır ve çıktıkları
> deneyime bağlı kalır. Yeni bir takılmada önce var olan bir dersi keskinleştirip keskinleştirmediğine bakılır, yeni ders
> ancak bundan sonra açılır. Notlar hangi tarihte doğru olduklarını belli eder. Kapanmış konuların notları silinmez,
> COUNCIL tarafından aktif hatırlamadan geri çekilir. Ölçüt notun eskiliği değil, konunun kapanmış olmasıdır. Kullanıcı
> neyin geri çekildiğini görür ve tek dokunuşla geri alabilir. Konu yeniden açılırsa not kendiliğinden döner. Kullanıcının
> kalıcı diye işaretlediği notlara kendiliğinden dokunulmaz.

Neden: 0.5'in amacı, hafıza büyüse de yardımcının önüne gelen bilginin isabetli kalmasıdır. Bugün 293 beceri ve
kapanmış projelerin notları, sorulmadan yardımcıların önüne gelmeye aday. Getirmenin kendisini iyileştirmek adım 5'in
işidir. Bu adım yalnız, neyin getirilmeye aday olduğunu Karar 3'e göre düzenler.

## Bugünkü durum (20.12, canlı hafıza)

- 374 not; 293 beceri. Becerilerin 134'ü council, 54'ü genel, 49'u yesilmavi-allstar, 43'ü havuz-isi projesinde.
  269 aday, 20 yerleşik, 4 emekli. Hepsi tek tür: Karar 3'ün diliyle hepsi tarif.
- Oturum başında yardımcıya giden bağlamda beceri yolları listelenir (bütçe 3.000 karakter). Her mesajla da
  mesaja uyan en çok iki becerinin yolu gönderilir (`council/context.py`: `skills_index`, `skills_block`).
- Kapanmış konular için bir yol yok. `threads.md`'deki `## Closed` bölümü oturum başında gösterilmiyor; başka hiçbir
  not geri çekilmiyor.
- **Karar 3'e aykırı bir kural var:** 30 gün kimsenin açmadığı aday beceri kendiliğinden emekliye ayrılıyor
  (`council/learn.py`: `Learning.tidy`, `RETIRE_UNUSED_DAYS`). Bu, eskiliğe göre geri çekmedir. Sayaç 05.12'de
  başladı; bugüne dek bu yolla emekliye ayrılan beceri yok (`learning.json`'da `retired_unused` boş). Kaldırınca
  hiçbir şey kaybolmuyor.
- Notların tarihi: birçok notta tarihli satırlar var, ama getirilen bir parçanın ne zaman yazıldığı her zaman belli değil.

## Hedefler

1. **Tarif ve ders ayrımı.** Her becerinin bir türü olur: tarif ya da ders.
2. **Az ve sade dersler.** Gerçek deneyimlerden birkaç ders yazılır. Yeni ders açmadan önce benzer bir ders aranır ve
   onu keskinleştirmek önerilir.
3. **Tarih.** Yardımcıya getirilen her not parçası, notun son değiştiği günü taşır.
4. **Geri çekme.** Kapanmış konuların notları kendiliğinden getirilmez, silinmez. Kullanıcı bunları görür ve tek
   dokunuşla geri alır. Konu yeniden açılınca notlar kendiliğinden döner. Kalıcı işaretli notlara dokunulmaz.
5. **Eskiliğe göre emekliye ayırma kaldırılır.**
6. **Kanıt.** Kullanıcının kendi gözüyle bakacağı bir kitapçık.

## Hedef olmayanlar

- Getirme isabetinin ölçülüp iyileştirilmesi (adım 5).
- COUNCIL uygulaması ve Yaşayan Atölye ekranı (adım 4). Bu adımda yalnız mevcut yönetim paneline küçük bir sayfa eklenir.
- Benlik ve koordinasyon (adım 6 ve 7).
- Becerilerin içeriğini yeniden yazmak. Tariflere yalnız tür satırı eklenir; metinleri değişmez.

## Yapılmayacaklar (başarısızlık sayılır)

- Hiçbir not silinmez. Geri çekilen not, aranınca bulunur ve okunur.
- Yedeksiz toplu değişiklik yapılmaz. Yedek alındı: sunucuda `/root/yedek-adim3-20261220-1358/council-veri.tgz`, Mac'te
  `~/COUNCIL yedekleri/2026-12-20 adım 3 öncesi/` (aynı parmak izi; kasa commit'i `bfaa064`).
- Notun yaşı ya da kullanılmamış olması tek başına geri çekme sebebi olmaz.
- Kalıcı işaretli bir nota hiçbir kural kendiliğinden dokunmaz.
- Ders sayısı şişmez. Dersler kullanıcının diliyle (Türkçe, sade) yazılır; teknik ayrıntı tarifte kalır.

## Yaklaşımlar

**Tarif ve ders nerede tutulur**
- **A (seçilen): becerinin başlığına `- **Kind:** recipe | lesson` satırı.** Satır yoksa tarif sayılır. Böylece 293
  beceriye dokunmadan hepsi tarif olur. Ders aynı klasörde durur; geri bildirim, emeklilik ve geri alma
  (`council_unlearn`) değişmeden çalışır.
- B: dersler için ayrı bir `lessons/` klasörü. Kod iki yere bakmak zorunda kalır, mevcut işleyişin çoğu yeniden yazılır.
  Elendi.

**Geri çekilenler nerede tutulur**
- **A (seçilen): kasada tek bir not, `geri-cekilenler.md`.** İçinde geri çekilen konuların ve kalıcı notların listesi
  durur. Kullanıcının "neyin geri çekildiğini görmesi" bu notun kendisidir. Sunucu filtreyi bu nottan okur. Geri almak
  bir satırı çıkarmaktır. Değişiklikler kasanın git geçmişinde kalır.
- B: her projenin `project.md` notuna bir durum satırı. Liste birçok nota dağılır, tek bakışta görülmez; proje dışı
  notlar için yer yok. Elendi.
- C: kapanmış notları bir `arsiv/` klasörüne taşımak. Yollar değişir; nota bağlanan yerler, oturum kartları ve beceriler
  kırılır. Geri almak taşımayı geri çevirmektir. Elendi.

## Tasarım

### 1. Tür: tarif ve ders

- Beceri biçimine `Kind` alanı eklenir: `- **Kind:** lesson` ya da `recipe`. Satır yoksa ya da başka bir değer
  yazılmışsa tarif sayılır (`parse_skill` ve `render_skill`).
- `council_skill` aracına `kind` değiştirgesi eklenir (varsayılan `recipe`). Var olan bir beceri güncellenirken `kind`
  verilmezse türü korunur.
- **Önce keskinleştir.** `kind="lesson"` ile yeni bir ders açılmak istendiğinde sunucu var olan derslere bakar.
  Kurallardaki tekrar denetimiyle aynı ölçüt kullanılır (`_closest_rule`: ortak kök payı `REPEAT_SHARE`, en az
  `REPEAT_MIN` ortak kök). Benzer bir ders varsa yeni ders yazılmaz. Sunucu o dersin yolunu ve "bunu keskinleştir
  (aynı adla `council_skill` çağır) ya da gerçekten yeni bir dersse `new_lesson=true` ile yeniden dene" yanıtını döner.
- **Az tutma.** Canlı ders sayısı `LESSON_SOFT_MAX` (20) değerini geçerse ders yine yazılır, ama yanıtta "dersler
  çoğaldı, birleştirmeyi düşün" notu döner.
- **Dersler oturum başında.** Oturum başı bağlamına "Dersler" başlıklı yeni bir bölüm gelir: her canlı ders tek satır
  (başlık — When), kendi bütçesi `LESSON_BUDGET` (900 karakter). Bu bölüm beceri dizininden önce gelir. Beceri dizini
  yalnız tarifleri listeler. Bütçenin toplamı (`START_BUDGET` 9.000) değişmez; ders bölümü yer kaplarsa yeri
  beceri dizininin bütçesinden alınır (`INDEX_BUDGET` 3.000 → dersler + tarifler birlikte 3.000).
- Her mesajla gelen beceri işaretleri (`skills_block`) iki türü de eşleştirir. Satırın başında `[ders]` ya da
  `[tarif]` yazar.
- Araç açıklaması (`council_skill`) iki türü bir cümleyle anlatır: tarif yalnız aynı iş gelince işe yarar; ders başka
  işlere taşınır, kullanıcının dilinde sade yazılır, çıktığı deneyime bağlanır (Learned from).
- Dersler konu kapanınca geri çekilmez: başka işlere taşındıkları için tür olarak geri çekmenin dışında kalırlar.

### 2. Tarih

- Yardımcıya getirilen her not parçasının başlığına notun son değiştiği gün eklenir. Bu dört yerde olur: oturum başı
  ilgili notlar, her mesajla gelen notlar, `council_search` sonuçları (`updated` alanı) ve `council_read` (`updated`
  alanı).
- Gün, kasanın git geçmişindeki son commit'ten alınır (yerel gün). Commit'i yoksa ya da git çalışmazsa boş kalır;
  dosyanın değişme zamanına bakılmaz (yedekten dönüş, git clone ve rsync onu bozar). Sonuç bellekte (HEAD, yol)
  başına tutulur ki aynı HEAD'de git yeniden çalışmasın.
- Biçim: bağlamda `[Başlık · yol · 2026-12-20]`, araç yanıtlarında `"updated": "2026-12-20"`.
- `core.md`, `rules.md`, `threads.md` ve `sessions.md` sabit bölümlerdir; satırları zaten tarihlidir. Onlara gün eklenmez.

### 3. Geri çekme

**Kayıt.** Kasada `geri-cekilenler.md` notu (sabit adı kodda `RECALL`). Biçim (makine okur, insan okur):

```
# Geri çekilenler

COUNCIL bu listedeki konuların notlarını yardımcılara kendiliğinden getirmez. Notlar silinmedi: aranınca bulunur ve
okunur. Geri almak için satırı sil ya da panelde "Geri getir"e bas. Konuya yeniden yazılınca kendiliğinden döner.

## Geri çekilen konular
- `projects/hermes/` · 2026-12-20 · Kullanıcı 05.12'de Hermes'i bıraktığını söyledi.

## Kalıcı
- `projects/kisisel-finans/project.md` · 2026-12-20 · kullanıcı istedi

## Geçmiş
- 2026-12-21 · `projects/hermes/` yeniden açıldı: `projects/hermes/project.md` yazıldı.
```

- Her satır ters tırnak içinde bir yolla başlar. Yol `/` ile bitiyorsa bir klasördür ve altındaki her notu kapsar; yoksa
  tek bir nottur. Ardından ` · gün · neden` gelir.
- Okunamayan satır yok sayılır ve `council check` bunu bildirir. Kayıt hiç yoksa ya da okunamıyorsa hiçbir şey geri
  çekilmemiş sayılır: hata yardımcıların önünü kesmez.

**Etkisi.** Bir not geri çekilmiş sayılır: bir "Geri çekilen konular" satırının kapsamındaysa, bir "Kalıcı" satırının
kapsamında değilse ve bir ders değilse. Geri çekilmiş not:
- oturum başı ilgili notlara, her mesajla gelen notlara, beceri dizinine ve beceri işaretlerine girmez;
- `council_search` sonuçlarında yine çıkar, yanında `"recalled_from": "2026-12-20 · neden"` alanı olur ve sırası
  değişmez (yardımcı onu bilerek aramıştır);
- `council_read` ile okunur, yanıtta aynı alan olur;
- `council_list` ile görünür.

Sabit notlar (`core.md`, `rules.md`, `threads.md`, `sessions.md`), kaydın kendisi ve `log/` hiçbir zaman geri çekilmez.
Bu yollar yazılsa da yok sayılır ve `council check` bildirir.

**Araç.** Yeni araç `council_recall(path, action, why="", session_id="")`. `action` şunlardan biridir:
- `retract`: konuyu geri çeker, `why` zorunlu;
- `restore`: geri alır;
- `keep`: kalıcı yapar, `why` zorunlu;
- `unkeep`: kalıcılığı kaldırır.

Araç kaydı düzenler, geçmiş bölümüne satır yazar ve kasaya commit eder. Ajan yönergesine bir satır eklenir: bir konu
kapandığında (kullanıcı bittiğini söyler ya da iş bitmiştir) `council_recall` ile geri çekilir. Yalnız eski olduğu için
geri çekilmez. Kalıcı işareti yalnız kullanıcı isteyince konur.

**Kendiliğinden geri dönüş.** Geri çekilmiş bir konunun içindeki bir not yazılırsa (`council_write`, `council_edit`,
`council_skill`, oturum kartı dışındaki her yazma yolu) sunucu o konunun satırını kayıttan çıkarır. Geçmiş bölümüne
"yeniden açıldı: <yol> yazıldı" satırı ekler; işlem aynı commit'te olur. Yazma işi bu yüzden asla başarısız olmaz:
kayıt güncellenemezse yazma yine yapılır, hata günlüğe düşer.

**Panel.** Yönetim paneline "Geri çekilenler" sayfası eklenir. Sayfa iki listeyi gösterir:
- geri çekilen konular (yol, gün, neden, kapsadığı not sayısı) ve her birinin yanında "Geri getir" düğmesi;
- kalıcı notlar.

Düğme, panelin mevcut POST korumasıyla (aynı kaynak) `council_recall(restore)` ile aynı işi yapar. Sayfa Türkçe
yazılır, panelin dilini ve Tek Kesik düğme biçimini kullanır.

### 4. Eskiliğe göre emekliye ayırma kalkar

`Learning.tidy` artık beceri emekliye ayırmaz. `RETIRE_UNUSED_DAYS` ve `retired_unused` kaydı kaldırılır; bunları
deneyen test (`tests/test_learn_unused.py`) yeni kurala göre yeniden yazılır: hiçbir beceri yaşı yüzünden emekliye
ayrılmaz. `wrong` geri bildirimiyle emeklilik kalır (ölçüt yanlışlıktır, eskilik değil). Açılmayan işaretin
susturulması (`MUTE_AFTER`) da kalır: o yalnız her mesajdaki işareti susturur, notu geri çekmez.

### 5. Veri işleri (kod sunucuya geçtikten sonra)

1. **Dersler.** 293 becerinin başlık, When ve Pitfalls bölümleri okunur. Birden çok tarifte tekrar eden takılmalar
   ve kurallar (`rules.md`, `kural-ayrintilari`) bulunur. Bunlardan 8–12 ders yazılır. Her ders Türkçe ve sade olur, en çok
   5–6 satır tutar, çıktığı deneyime (tarih, oturum, hangi tarifte) bağlanır. Zaten ders niteliğinde olan bir tarif
   varsa onun yerine yeni, sade bir ders yazılır ve tarif olduğu gibi kalır. Tariflerin metnine dokunulmaz.
2. **Kapanmış konular.** Her projenin durumu okunur. Yalnız kapandığına dair açık kanıtı olan konular geri çekilir:
   kullanıcının kendi sözü ("artık kullanmıyorum", "bitti") ya da projenin bittiğini söyleyen not. Kanıt yoksa konu
   geri çekilmez; kitapçıkta "belki kapanmıştır" diye kullanıcıya gösterilir.
3. Kalıcı listesi boş başlar: kalıcı işareti yalnız kullanıcı isteyince konur.

### 6. Kanıt (kitapçık)

Kullanıcının bakacağı tek sayfa:
- tarif ve ders sayıları ve her dersin tam metni;
- geri çekilen konular, nedenleri, kapsadıkları not sayısı; "belki kapanmış" listesi;
- aynı ilk mesajla oturum başı bağlamının önce ve sonra hâli (yardımcının önüne ne geliyordu, şimdi ne geliyor);
- panelde "Geri çekilenler" sayfasının ve "Geri getir"in çalıştığını gösteren ekran görüntüleri;
- bir konuya yazınca kendiliğinden geri döndüğünü gösteren deneme.

## Kısıtlar

- Python, mevcut mimari: kasa tek kaynak (`council/store.py`), öğrenme katmanı `council/learn.py`, bağlam
  `council/context.py`, araçlar `council/server.py`, panel `council/panel/`.
- Test önce yazılır. Tam test takımı geçmeden birleştirme olmaz.
- Sunucuya geçmeden önce canlı verinin kopyasında denenir (`projects/council/skills/council-sunucusunu-yeni-koda-gecirme.md`).
- Kişisel bilgi depoya girmez: testlerde ve belgelerde yalnız uydurma örnek notlar kullanılır.

## Yapımcı okumasından sonra verilen kararlar (Claude'un kararları, 20.12)

Bağımsız bir yapımcı okuması altı soru sordu; hepsi kullanıcıya sorulmadan şöyle kapatıldı:

1. **Hangi yazma konuyu yeniden açar.** Yalnız bir yardımcının bilerek yaptığı yazmalar: `council_write`,
   `council_edit` ve `council_skill` (yeni beceri ya da güncelleme). İç yollar açmaz: geri bildirimle
   yerleşme ya da emeklilik (`Learning._settle`), geri alma (`unlearn`), `retired/` klasörüne taşıma, `migrate`,
   `council_flag`, oturum kartı ve günlük. Gerekçe: konuyu yeniden açan, birinin o konuda çalışmasıdır. Eski bir
   beceriye verilen geri bildirim çalışma sayılmaz. Bu yüzden kanca `Store.write` içinde değil, bu üç aracın
   (ve onların paylaştığı tek bir yardımcı işlevin) içinde durur.
2. **Geri çekilen projenin tarifleri.** Geri çekilmiş bir klasördeki tarif `Learning.match`, `index` ve
   `live_among` sonuçlarına girmez: her mesajdaki işaretlerde ve dizinde görünmez. Dersler bunun dışındadır.
   Geri bildirim ve açılma sayaçları değişmeden işler: tarif yalnız önerilmez.
3. **Veri işleri.** Kod sunucuya geçtikten sonra Claude tarafından canlı hafızada araçlarla yapılır; yapım planında
   yalnız araçlar ve kod vardır. Dersler yeni notlar olarak yazılır. **Var olan tariflerin metni değiştirilmez**
   (yalnız gerekirse `Kind` satırı eklenir). Ders metni Claude'un yetkisiyle yazılır; kullanıcı kitapçıkta okur ve
   istediğini düzelttirir. Silme olmadığı ve her şey geri alınabildiği için ayrı onay beklenmez (Karar 6).
4. **`threads.md` bağlantısı yok.** Konu, notuna yazılınca, `council_recall restore` ile ya da panelden geri döner.
   Ajan yönergesine eklenir: geri çekilmiş bir konu yeniden gündeme gelirse `council_recall restore` çağrılır.
5. **`council_recall` bir `display` satırı döner** (beceri ve kuraldaki gibi): kullanıcı neyin geri çekildiğini
   ya da geri geldiğini yanıtın sonunda görür. `hook.py` içindeki `LEARNING` listesine eklenir. Sunucu yönergesi
   (`server.py` başındaki metin) ve `tests/test_learn_api.py`'deki yönerge denetimi aynı değişiklikte güncellenir.
   Kullanıcının Mac'indeki kurulu kanca eski kalsa da çalışır: yalnız satırı kendisi göstermez, yönerge yardımcıya
   satırı yazmasını söyler.
6. **`tidy`.** Bugün tek işi kullanılmayan becerileri emekliye ayırmak. İşlev, iki çağrısı (`server.py`) ve
   `tracking_since`, `tidied`, `retired_unused` durumları kaldırılır. Panel bu alanları okumuyor (denetlendi).
   `learning.json`'da kalan eski alanlar okunmaz, silinmez.

## Yapımcıya kalanlar

- Kayıt ayrıştırıcısının ayrıntıları, dizinde günün saklanma biçimi, panel sayfasının yerleşimi (panelin mevcut
  sayfalarına benzer).
- Geri çekilmiş notun dizinde nasıl ayıklanacağı: arama sonrası süzme ya da dizin sorgusunda süzme. İkisi de olur;
  isabet ve hız değişmemeli.
