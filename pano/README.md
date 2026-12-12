# Pano

Projelerin canlı panosu: yuvarlak bir kurul masasında klasör kartları, çalışan yardımcıların çizgi maskotları ve her proje için biten işleri resimleriyle gösteren bir defter. Tek dosyalık bir Claude sayfası (artifact) olarak yayımlanır.

## Dosyalar

- `kaynak/index.html` sayfanın kabuğu, `kaynak/pano.css` stil, `kaynak/js/` küçük modüller.
- `build.py` hepsini markanın renk ve yazı tipleriyle tek bir dosyada birleştirir: `cikti/index.html` (git'e girer, yayımlanan budur).

## Derleme

    python pano/build.py            # pano/cikti/index.html
    python pano/build.py --cikti X  # başka bir klasöre

Testler: `node --test tests/js/pano_*.test.mjs` ve `pytest tests/test_pano.py`.

Yayımlama ve bildirim adımları sonraki aşamada eklenecek.
