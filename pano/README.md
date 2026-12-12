# Pano

Pano, projelerini tek bakışta gösteren canlı bir sayfa. Her proje yuvarlak bir masanın çevresinde bir klasör olarak durur, çalışan yardımcılar küçük çizgi figürler olarak görünür, seni bekleyen en eski soru masanın ortasında durur. Bir projeye dokunursan bitmiş işlerini resimleriyle gösteren defteri açılır.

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

Sayfa yalnız `council_board_read` ve `council_board_proof` araçlarını çağırır; hiçbir şey yazmaz, depolama kullanmaz.

## Nasıl yenilenir

Biri masada çalışırken ya da son değişikliğin üstünden iki dakika geçmemişse 4 saniyede bir, aksi halde 20 saniyede bir okur; sayfa gizliyken hiç okumaz. Bağlantı sorunlarında masanın ortasında ne yapılacağı yazar; veri geldikten sonra kesilirse pano olduğu gibi kalır ve gün satırı "son güncelleme" saatini söyler.
