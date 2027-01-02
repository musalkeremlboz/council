# COUNCIL tanıtım sitesi

`site/build.py`, `brand/` tasarım sisteminden ve buradaki metin ve veri dosyalarından dört sayfalık iki dilli siteyi üretir: ana sayfa (ASCII Yörünge) ve Hafıza sayfası, her biri Türkçe ve İngilizce. Yalnız Python'un kendi kitaplığını kullanır.

```sh
python site/build.py              # site/cikti/ altına yazar
python site/build.py --cikti DIR  # başka bir klasöre yazar
python site/kare.py               # canlı sahneden durağan kareleri ve paylaşım görsellerini yeniden çeker (Chrome ve ekran kartı ister)
```

## Dosyalar

| Yol | İçerik |
|---|---|
| `build.py` | Üretici. Sayfaları doldurur, varlıkları kopyalar, glif alt kümesini yazar. |
| `sablon/sayfa.html` | Sayfa kabuğu (`string.Template`, `$` yer tutucuları): başlık, açıklama, dil eşleri, `<main>`. Üst şeridi ve alt bilgiyi `build.py` üretir; bütün sayfalar koyudur. |
| `ana/` | Ana sayfalar: siyah kırmızı, Blood diliyle yazıldı. Kaynak Türkçedir (`ana/kaynak/`); `kur.sh` ondan `index.html` ve `site.wasm`, `ingilizce.py` ile çevrilmiş kopyasından `en.html` ve `site-en.wasm` üretir (Blood 0.0.28 ve `wasm-ld` ister). Türkçe bir söz değişince İngilizcesi de `ingilizce.py` içinde yenilenir, yoksa üretim durur. `build.py` dosyaları `varlik/<özet>/ana/` altına koyar, başlık ve paylaşım satırlarını ekler. |
| `sablon/ana.html` | Önceki ana sayfa, ASCII Yörünge: yayında değil, `build.py --yorunge` ile İngilizce ana sayfanın yerine üretilir. Gövdesi: tek tuval üstünde altı sahne (`giris`, `sabah`, `aksam`, `gokyuzu`, `sonme`, `kurulum`), ardından düz bölüm (`komut`, `yardimcilar`, `yol-haritasi`). Tekrarlanan satırlar `build.py` içinde üretilir. |
| `sablon/yorunge.css`, `sablon/yorunge.js` | Ana sayfanın biçemi ve betiği; yalnız orada yüklenir (`yorunge.js`'i `site.js`, `#uzay` tuvali varsa içe aktarır). Kaydırma altı sahneyi gezdirir, ziyaretçinin cümlesi uzayı yazar. Sahneleri sabitleyen ve gizleyen her kural kökteki `yorunge-js` sınıfının altındadır; betik yüklenmezse bölümler alt alta okunur. |
| `sablon/yorunge-cizim.js`, `sablon/golge/*.glsl` | Uzayı WebGL2 ile çizer, sonra her hücreyi bir harfe çevirir. Gölgelendiriciler (ekran kartında çalışan küçük programlar) derlemede yorumsuz `js/golgeler.js` olur. |
| `sablon/yorunge-hesap.js` | Kameranın ve gök cisimlerinin yeri; yalnız hesap, `node` ile denenir. |
| `kare.py`, `veri/kareler/` | Canlı sahneden çekilen durağan yazı kareleri (dil ve yön başına 8). WebGL2 yoksa sayfa bunları gösterir, kökte `yedek` sınıfı olur. Sahne, sahne metni ya da örnek cümle değişince `kare.py` yeniden çalıştırılır, sonra derlenir. |
| `sablon/site.css` | Kabuğun yerleşimi. Yalnız `tokens.css` değişkenleri; renk değeri yazılmaz. |
| `sablon/site.js` | Açılış betiği: denetim kancası (`?denetim=1`), kimlik anı (üst şeritteki yazıyı kurar), kopyala düğmeleri (`data-kopyala`; sonuç yazıları sayfadan, `data-tamam` / `data-hata`) ve ana sayfada `yorunge.js`. Betik yoksa kopyala düğmesi gizli kalır, cümle seçilebilir metindir. |
| `metin/tr.json`, `metin/en.json` | Bütün metinler (yalnız README.md ve README.en.md'den, kısaltılarak). İki dosyanın anahtarları birebir aynı olmalı; eksik ya da fazla anahtar derlemeyi durdurur. `{yolda}`, `{surum}`, `{temel}` gibi yer tutucular derlemede tek kaynaktan dolar. |
| `veri/urunler.json` | Üst şeritteki ürünler (bugün yalnız Hafıza). Adları `metin` içinde `urunler.<anahtar>.ad`. |
| `veri/yardimcilar.json` | Desteklenen yardımcı satırları (ad, destek metni, durum); hem ana sayfanın düz bölümünde hem Hafıza sayfasında. Araç adları yalnız bu dosyadan gelen bloklarda geçer. |
| `widget/` | Küçük widget'lar (saat, gezegen, ay, yıl, geri sayım): Notion gibi başka bir sayfaya gömülür; düz pastel zemin üstünde mürekkep çizimler. Adres `/hafiza/widget/?w=saat` (`gezegen`, `ay`, `yil`, `geri-sayim&tarih=2030-01-31&ad=...`, hepsinin telefon için tek kutuluk özeti `telefon&tarih=...&ad=...`). Yalnız gezegen kımıldar, yıldızlar yalnız onun çevresinde yanıp söner; hareketi azaltma ayarında durağandır. Menüde ve site haritasında yok; her şey tarayıcıda hesaplanır (`zaman.js`). Arka planı saydamdır, gömüldüğü sayfanın açık ya da koyu temasına uyar. Kapak ve çizim parçalarını `tus/sahne-kit.js`'ten alır; hangi temada görüneceğini `giris.js` `tus/tema.js`'e sorar. |
| `tus/` | Notion sayfasına gömülen tuş panelleri (su, uyku, oyun, kitap). Adres `/hafiza/tus/?w=su` (`uyku`, `oyun`, `kitap` ve öbürleri; liste `tus.js`'te). Her panelin düz pastel bir kapağı vardır: üstünde tek büyük sayı ve hep aynı kişinin mürekkep çizimi (`resim/*.webp`; bu site için çizildi, zemini saydam); altında Notion'un görsel dilinde satırlar, kutular, tuşlar (`sahne-kit.js`, `tus.css`). `-once` ile biten çizim aynı işin "yapmadan önce"sidir. Widget'lardan ayrıdır: aynı kaynaktaki `/api/panel/` ile konuşur; anahtar adresin `#` sonrasındadır. Kurulum `docs/notion-tuslar.md`; denemek için `python tests/demo_panels.py`. Panelin adı üstünde yazar (`&sayfa=<Notion sayfası>` adı bağlantı yapar); açık kalan sayfa yeni sürümü kendi yükler (`tazele.js`); satır düzenleme `duzenle.js`. **Temalar:** görünüş `tema.js`'te seçilir (`notion`, `cam`, `defter`, `kuzu`, `piksel`, `ascii`, `sade`; aynı liste `build.py`, `TEMALAR`), `?w=tema` paneli hepsini birden değiştirir, seçimi sunucu tutar. Çoğu tema buradaki sahneleri kullanır ve klasöründe yalnız stilini (`<tema>.css`, `<tema>-widget.css`), çizimlerini (`resim/`), yazısını (`font/`) ve kendi parçalarını (`ek.js`) getirir; `piksel`, `ascii` ve `sade` kendi sahnelerini taşır (`kabuk.js`). Ayırıcılar ve kart resimleri `<tema>/ayirici/*.svg`; adresleri hiç değişmez (`/hafiza/widget/resim/<tema>/<ad>.svg`), Notion'a sunucu yazar (`council/panels_look.py`). `&tema=<ad>` bir çerçeveyi tek temada tutar. Çizimler ve iki yazı tipi (`SeyirEl`, `Kuzu`) bu site için yapıldı. |
| `cikti/` | Üretilen site. Depoya girer; yayın buradan yapılır. Elle düzenlenmez. |

## Tek kaynaktan gelenler

- Renk, ölçü, bileşenler `brand/css/`; yazı tipleri `brand/font/`; logo `brand/logo/`; simgeler `brand/simge/`; sahneler `brand/js/sahne/`.
- Özellik adları ve durumları `brand/js/ozellikler.json`. Adı olan bir özelliğin `en` bloğu yoksa derleme durur. Yol haritası satırları buradan kurulur (adlı özellik kendi satırı, art arda adsızlar tek satır). Rozetteki durum sözcüğü `brand/js/metin.json`dan.
- Yardımcı satırları `veri/yardimcilar.json`; kurulum cümlesi `ana.kurulum.cumle`; komutlar `build.py` içinde `KUR_UNIX`, `KUR_WINDOWS`.
- Sahnelerdeki konuşmalar, notlar ve örnek cümleler metin dosyasında (`ana.ornekler`, `ana.ozel`, `ana.notlar`, `ana.gokyuzu`, `ana.sonme`); betiğe sayfadaki `#yorunge-metin` ile gider, `yorunge.js` içinde metin yazılmaz. Ziyaretçinin yazdığı cümle sayfadan çıkmaz ve saklanmaz.
- Araç sayıları `council/server.py` içindeki `@mcp.tool` işlevlerinden (`ast` ile okunur, sunucu içe aktarılmaz); sürüm `pyproject.toml`.

## Çıktı

- `cikti/index.html` (TR ana sayfa), `cikti/en/index.html`, `cikti/hafiza/index.html`, `cikti/en/memory/index.html`.
- `cikti/varlik/<özet>/`: kopyalanan varlıklar ve `glifler.json` (yalnız kimlik anında kurulan harfler). `<özet>`, kopyalanan her şeyin sha256 özetinin ilk 10 karakteridir; içerik değişince klasör adı da değişir, eski klasör silinir.
- `cikti/paylas-tr.png`, `cikti/paylas-en.png`: sayfaların `og:image` görselleri. `kare.py --paylas` canlı sahneden çeker ve depoya girer; derleme bunları olduğu gibi kopyalar (Chrome gerekmez).
- `cikti/sitemap.xml` (dört adres, her birinde dil eşleri ve `x-default`) ve `cikti/robots.txt`.
- Derleme tekrarlanabilir: aynı girdi aynı baytları verir. `python site/build.py` sonrası `git status` temiz kalmalı; `tests/test_site_denetim.py` taze bir derlemeyi `cikti/` ile karşılaştırır.

## Denetim

`tests/test_site_build.py` ve `tests/test_site_denetim.py`: dört sayfa, dil eşleri, anahtar eşliği, araç sayıları, tekrarlanabilirlik, göreli varlık bağlantıları; ana sayfada altı sahne ve düz bölümün sırası, betiksiz okunma, kurulum cümlesi, yol haritası ve yardımcı satırlarının kaynaklardan gelmesi, durağan kareler, üst şerit düzeni, EN sayfalarda Türkçe harf yok, ağırlık bütçesi; araç adı ve kişisel sözcük taraması (`brand/icerik.py`), renk değeri yok, dış kaynak yok, dış bağlantılar yalnız GitHub, iç bağlantılar var olan dosyalara gider, sahne sınırı (ana sayfada tek tuval, Hafıza'da yok). `tests/js/site.test.mjs`: kopyalama ve kamera hesabı (kamera hiçbir gök cisminin içine girmez, sıçramaz).

Tarayıcı denetimi (`tests/test_site_tarayici.py`, Chrome yoksa atlanır): yatay taşma yok; kimlik anı üst şeritteki yazıyı kurar; ana sayfada on pencere boyutunda ve iki dilde her sahne ekrana sığar, düğmeler parmakla basılacak büyüklüktedir, not adları birbirinin üstüne binmez; bir ziyaretçinin yolu (cümle yazma, not okuma, düzeltme, silme, yıldızı söndürme ve yakma, kurulum bağı) çalışır; klavye odağı kendi sahnesini getirir; canlı sahne cümleyi yazar (ekran kartı yoksa atlanır); betik yüklenmezse sayfa düz okunur. Açık olmayan sahneler tasarım gereği saydamdır, bu yüzden azaltılmış harekette görünmeyen yazı sayımı yalnız Hafıza'da, betiksiz sayım dört sayfada yapılır.

Elle bakmak için `?denetim=1` (`globalThis.yorunge`), durağan kareler için `?denetim=1&durgun=1`.

## Yayın

Yayın, `site/` temizken (commitli) yapılır. İlk yayından önce aşağıdaki Caddy bloğu eklenmiş olmalı.

```sh
python site/build.py
site/yayinla.sh kullanici@sunucu:/var/www/council-site   # ya da yerel bir klasör
site/dogrula.sh https://council.systems
```

- `yayinla.sh <hedef>`: önce `site/cikti/` klasörünün taze bir `build.py` çıktısıyla aynı olduğunu denetler (farklıysa durur). Sonra `site/cikti/` klasörünü `<hedef>/surumler/<git kısa özeti>/` altına `rsync -a --delete` ile kopyalar, `<hedef>/guncel` bağını yeni sürüme çevirir (uzakta `ln -sfn` ve `mv -T` ile tek adımda; yerelde `ln -sfn`); yayından önce o an canlı sürümün `varlik/<özet>/` klasörlerinden yeni sürümde olmayanlar yeni sürüme taşınır (`rsync --ignore-existing`), böylece geçiş sırasında açık olan sayfaların istediği varlıklar 404 olmaz, `surumler/` içinde en yeni 3 klasörü tutar. `site/` kirliyse durur. `SURUM=ad` sürüm adını değiştirir (testler için).
- `dogrula.sh <temel-adres>`: `/`, `/en/`, `/hafiza/`, `/en/memory/`, `/sitemap.xml` için 200; değişmeyen hizmet yolları için `/health`, `/icon.svg`, `/.well-known/oauth-authorization-server` 200, `/mcp` ve `/login` 404 değil. `/` yanıtında yeni sitenin canonical bağı aranır (eski sunucu da 200 verir). Her denetim bir satır; biri başarısızsa çıkış kodu sıfırdan farklıdır. `DOGRULA_SAYFALAR_YALNIZ=1` hizmet yollarını atlar (yerel dosya sunucusu).

### Uzak hedef

- Hedefte kullanıcı adı yazılmalı (`kullanici@sunucu:/yol`): `yayinla.sh` uzak hedefi `@` ile tanır; `@` yoksa hedefi yerel klasör sanar.
- Sunucuda `rsync` ve GNU `mv -T` gerekir. Caddy'nin kullanıcısı dosyaları okuyabilmeli; `site/cikti/` dosyaları herkese okunur.

### Caddy bloğu

Canlı `council.systems` bloğunda, hizmete giden diğer `handle` kurallarının yanında ve her şeyi yakalayan `reverse_proxy` satırından önce (sırayı görmek için `caddy adapt`):

```caddy
@varlik path /varlik/*
@site path / /en /en/* /hafiza /hafiza/* /sitemap.xml /robots.txt /paylas-tr.png /paylas-en.png
handle @varlik {
	root * /var/www/council-site/guncel
	header Cache-Control "public, max-age=31536000, immutable"
	file_server
}
handle @site {
	root * /var/www/council-site/guncel
	header Cache-Control "no-cache"
	file_server
}
```

`/varlik/*` yolları içerik özetli olduğu için sonsuza dek önbelleğe alınır; HTML ve diğer dosyalar `no-cache`. Yayından önce `caddy validate` ve `curl -I` ile iki yolun başlığına bakılmalı.

### Geri alma

- Bir sürüm geri: `guncel` bağını bir önceki `surumler/<ad>` klasörüne çevir (`ln -sfn surumler/<ad> guncel`).
- Bütünüyle: bloğu sil, `caddy validate`, `systemctl reload caddy`.
