# Pano

Pano, projelerini tek bakışta gösteren canlı bir sayfa. Projeler koyu bir tahtanın üzerinde birer klasör olarak durur; her klasörün yanında çalışan yardımcılar küçük çizgi figürler olarak görünür, seni bekleyen en eski soru tahtada ayrı bir blok olarak durur. Bir klasörü basılı tutup sürükleyerek istediğin yere taşıyabilirsin; klasöre kısaca dokunursan bitmiş işlerini resimleriyle gösteren defteri açılır. Klasörlerin yerleri yalnız bu tarayıcıda saklanır, başka yere gönderilmez; "düzeni sıfırla" dersen klasörler başlangıçtaki sıralarına döner.

## Nasıl açarsın

Claude'da Pano sayfasını (özel artifact) aç; COUNCIL bağlıysa kendiliğinden canlı veriyi gösterir. Bağlı değilse ya da sayfayı Claude dışında açtıysan sağ altta "Örnek veri" yazan, uydurma bilgilerle dolu bir örnek görürsün. Mac'te sayfadaki "Uygulama olarak kur" düğmesiyle ayrı bir uygulama gibi de kurabilirsin.

---

## Ajanlar ve geliştiriciler için

## Dosyalar

- `kaynak/index.html` sayfanın kabuğu, `kaynak/pano.css` stil, `kaynak/js/` küçük modüller.
- `build.py` hepsini markanın renk ve yazı tipleriyle tek bir dosyada birleştirir: `cikti/index.html` (git'e girer, yayımlanan budur).

## Derleme

    python pano/build.py            # pano/cikti/index.html
    python pano/build.py --cikti X  # başka bir klasöre

Testler: `node --test tests/js/pano_*.test.mjs` ve `pytest tests/test_pano.py`.

## Yerelde bakmak

    python -m http.server -d pano/cikti

Sonra tarayıcıda `http://localhost:8000/#ornek` aç. `#ornek` sayfayı gömülü örnek veriyle gösterir (sağ altta "Örnek veri" yazar); örnek canlıdır, birkaç adımda bir kâğıt kendiliğinden dosyalanır. Claude dışında `window.claude` olmadığından sayfa zaten örnek veriye düşer.

## Yayımlama

1. `python pano/build.py` ile derle, `pano/cikti/index.html` dosyasını özel bir artifact olarak yayımla.
2. Artifact'a bağlantıyı bildir: `mcp` için `{servers: [{server: "COUNCIL", tools: ["council_board_read", "council_board_proof"]}]}` ve `desktop: {}` (uygulama izni istenmez, sayfada izin etiketi yoktur).
3. Bağlayıcının görünen adı "COUNCIL" değilse `pano/kaynak/js/kaynak.js` içindeki `SUNUCU` değerini değiştirip yeniden derle.

Sayfa yalnız `council_board_read` ve `council_board_proof` araçlarını çağırır; hiçbir şey yazmaz. Tek sakladığı şey klasörlerin yerleridir: bu tarayıcının `localStorage` alanında `pano.tahta.1` anahtarıyla durur, başka hiçbir yere gitmez; depolama kapalıysa sayfa yine çalışır, yalnız yerleri unutur.

## Nasıl yenilenir

Biri masada çalışırken ya da son değişikliğin üstünden iki dakika geçmemişse 4 saniyede bir, aksi halde 20 saniyede bir okur; sayfa gizliyken hiç okumaz. Bağlantı sorunlarında masanın ortasında ne yapılacağı yazar; veri geldikten sonra kesilirse pano olduğu gibi kalır ve gün satırı "son güncelleme" saatini söyler.
