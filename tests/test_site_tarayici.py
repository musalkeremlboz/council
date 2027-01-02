"""The built site in headless Chrome (skipped without Chrome), plus the files around it: sitemap, robots, share images."""
import importlib.util
import json
import re
import shutil
import struct
import sys
import time
from pathlib import Path

import pytest

KOK = Path(__file__).resolve().parent.parent
BRAND = KOK / "brand"
HAFIZA = ("hafiza/index.html", "en/memory/index.html")   # in the shared shell; the home pages have their own test below


def _yukle(ad: str, yol: Path):
    spec = importlib.util.spec_from_file_location(ad, yol)
    modul = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modul)
    return modul


build = _yukle("site_build_tarayici", KOK / "site" / "build.py")
sys.path.insert(0, str(BRAND))
denetle = _yukle("denetle_tarayici", BRAND / "denetle.py")
kare = _yukle("site_kare", KOK / "site" / "kare.py")
chrome = pytest.mark.skipif(denetle.chrome_yolu() is None, reason="Chrome is not installed")


@pytest.fixture(scope="module")
def cikti(tmp_path_factory) -> Path:
    hedef = tmp_path_factory.mktemp("cikti")
    assert build.main(["--cikti", str(hedef)]) == 0
    return hedef


def test_sitemap_lists_four_pages(cikti):
    xml = (cikti / "sitemap.xml").read_text(encoding="utf-8")
    adresler = re.findall(r"<url>\s*<loc>([^<]+)</loc>", xml)
    assert adresler == ["https://council.systems/", "https://council.systems/en/",
                        "https://council.systems/hafiza/", "https://council.systems/en/memory/"]
    assert 'xmlns:xhtml="http://www.w3.org/1999/xhtml"' in xml
    for blok in re.findall(r"<url>.*?</url>", xml, re.S):
        assert len(re.findall(r'<xhtml:link rel="alternate" hreflang="(?:tr|en)" href="https://council.systems/[^"]*"/>', blok)) == 2
        assert 'hreflang="x-default"' in blok


def test_robots(cikti):
    assert (cikti / "robots.txt").read_text(encoding="utf-8") == (
        "User-agent: *\nAllow: /\nSitemap: https://council.systems/sitemap.xml\n")


def _boyut(png: Path) -> tuple[int, int]:
    veri = png.read_bytes()
    assert veri[:8] == b"\x89PNG\r\n\x1a\n"
    return struct.unpack(">II", veri[16:24])


def test_share_images_committed_and_copied(cikti):
    for dil in build.DILLER:
        kayitli = KOK / "site" / "cikti" / f"paylas-{dil}.png"
        assert _boyut(kayitli) == (1200, 630)
        assert (cikti / f"paylas-{dil}.png").read_bytes() == kayitli.read_bytes()


@chrome
def test_waiting_outlives_a_page_that_loads_itself_again(tarayici, tmp_path):
    """The question is asked while the page is leaving; the page that comes after it answers."""
    (tmp_path / "index.html").write_text(
        "<!DOCTYPE html><script>const n = +(sessionStorage.n || 0); if (n < 150) { sessionStorage.n = n + 1; "
        "setTimeout(() => location.reload(), 4) } else globalThis.bitti = true</script>", encoding="utf-8")
    with kare.sunucu(tmp_path) as a:
        tarayici.komut("Page.navigate", url=a)
        tarayici.bekle("(() => { const s = performance.now(); while (performance.now() - s < 3); return globalThis.bitti })()", 40)
        with pytest.raises(RuntimeError, match="yok is not defined"):   # a mistake in the question itself still shows at once
            tarayici.bekle("yok", 5)
    tarayici.hatalar.clear()


@chrome
@pytest.mark.parametrize("sayfa", HAFIZA)
@pytest.mark.parametrize("genislik", (375, 1280))
def test_no_horizontal_overflow(cikti, sayfa, genislik):
    assert denetle.tasma_var_mi(cikti / sayfa, genislik) is False


@chrome
@pytest.mark.parametrize("sayfa", HAFIZA)
def test_identity_moment_builds_the_wordmark(cikti, sayfa):
    """The header holds the wordmark only (no mark): the identity moment draws it, then the source markup returns."""
    sira, ayni = denetle.kimlik_ani(cikti / sayfa)
    assert sira == "yazi"
    assert ayni is True


@chrome
@pytest.mark.parametrize("sayfa", HAFIZA)
@pytest.mark.parametrize("genislik", (375, 1280))
def test_no_hidden_text_without_js(cikti, sayfa, genislik):
    assert denetle.gizli_say(cikti / sayfa, genislik, azalt=False, js=False) == 0


@chrome
@pytest.mark.parametrize("sayfa", HAFIZA)
@pytest.mark.parametrize("genislik", (375, 1280))
def test_no_hidden_text_with_reduced_motion(cikti, sayfa, genislik):
    assert denetle.gizli_say(cikti / sayfa, genislik, azalt=True, js=True) == 0


@chrome
@pytest.mark.parametrize("yol", ("", "en/"))
def test_home_runs_on_every_screen(cikti, tarayici, yol):
    """The Blood program starts, asks only this site for files, fails nowhere down the page, and never scrolls sideways."""
    tarayici.hatalar.clear()
    with kare.sunucu(cikti) as a:
        for g, y in ((320, 568), (375, 812), (812, 375), (820, 1180), (1280, 800), (1920, 1080)):
            tarayici.olcu(g, y, mobil=g < 1000)
            tarayici.ac(a + yol)
            tarayici.bekle("document.documentElement.classList.contains('canli')")
            for k in range(0, tarayici.js("document.body.scrollHeight"), y):
                tarayici.js(f"scrollTo({{ left: 50, top: {k}, behavior: 'instant' }})")
                time.sleep(.05)
                assert tarayici.js("scrollX") == 0, (g, y, k)
            assert tarayici.js("performance.getEntriesByType('resource').every((r) => r.name.startsWith(location.origin) || r.name.startsWith('data:'))")
    assert tarayici.hatalar == []


# The ASCII orbit (the --yorunge build, not published) driven in real time by site/kare.py's Tarayici. ?durgun=1 asks for the still frames, so
# these tests give the same result with and without a graphics card; the live scene has its own test below.

SAHNE_SAYISI = 6
BOYUTLAR = ((320, 568), (375, 667), (375, 812), (430, 932), (568, 320), (812, 375), (820, 1180), (1180, 820), (1280, 800), (1920, 1080))


@pytest.fixture(scope="module")
def yorunge(tmp_path_factory) -> Path:
    hedef = tmp_path_factory.mktemp("yorunge")
    assert build.main(["--cikti", str(hedef), "--yorunge"]) == 0
    return hedef


@pytest.fixture(scope="module")
def adres(cikti):
    with kare.sunucu(cikti) as a:
        yield a


@pytest.fixture(scope="module")
def yorunge_adres(yorunge):
    with kare.sunucu(yorunge) as a:
        yield a


@pytest.fixture(scope="module")
def tarayici():
    with kare.Tarayici() as t:
        yield t


@pytest.fixture
def sayfa(tarayici, yorunge_adres):
    """Opens a home page in still-frame mode; after the test no script may have failed on it."""
    def ac(yol: str = "en/", olcu: tuple[int, int] = (1280, 800), azalt: bool = False, sorgu: str = "?denetim=1&durgun=1"):
        tarayici.olcu(*olcu, mobil=olcu[0] < 1000, azalt=azalt)
        tarayici.ac(yorunge_adres + yol + sorgu)
        tarayici.bekle("!!globalThis.yorunge?.hazir()", 60)
        return tarayici
    tarayici.hatalar.clear()
    yield ac
    assert tarayici.hatalar == []


SAHNE_OLC = """(() => {
  const o = { tasma: document.documentElement.scrollWidth > innerWidth, acik: [], disari: [], kucuk: [], ortusen: [] };
  const ust = document.querySelector(".s-logo").getBoundingClientRect().bottom - 14;
  for (const s of document.querySelectorAll(".sahne")) {
    if (!s.classList.contains("acik")) continue;
    o.acik.push(s.id);
    const gorunen = [...s.querySelectorAll("h1, h2, p, form, button, a.in")].filter((e) => e.checkVisibility({ visibilityProperty: true, opacityProperty: false }));
    for (const e of gorunen) {
      const r = e.getBoundingClientRect(), ad = e.id || e.textContent.slice(0, 24);
      if (r.top < ust || r.bottom > innerHeight + 1 || r.left < 0 || r.right > innerWidth) o.disari.push([ad, r.top, r.bottom, r.left, r.right].join(" "));
      if (/^(BUTTON|A)$/.test(e.tagName) && r.height < 43.5) o.kucuk.push(ad);
    }
  }
  const adlar = [...document.querySelectorAll(".yil")].filter((b) => getComputedStyle(b).visibility === "visible").map((b) => b.firstChild.getBoundingClientRect());
  adlar.forEach((a, i) => adlar.slice(i + 1).forEach((b) => {
    if (Math.min(a.right, b.right) - Math.max(a.left, b.left) > 6 && Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top) > 6) o.ortusen.push(i);
  }));
  return JSON.stringify(o);
})()"""


@chrome
@pytest.mark.parametrize("yol", ("en/",))
@pytest.mark.parametrize("olcu", BOYUTLAR, ids=lambda o: f"{o[0]}x{o[1]}")
def test_each_scene_fits_the_screen(sayfa, yol, olcu):
    t = sayfa(yol, olcu)
    for hal in ({"s": 0}, {"s": 0, "gun": True}, *({"s": i, "gun": True} for i in range(1, SAHNE_SAYISI)), {"s": 4, "gun": True, "sonsun": True}):
        t.js(f"yorunge.ayarla({json.dumps(hal)}); dispatchEvent(new Event('scroll'))")
        time.sleep(.05)
        o = json.loads(t.js(SAHNE_OLC))
        assert len(o["acik"]) == 1, (hal, o)
        assert o["tasma"] is False and o["disari"] == [] and o["kucuk"] == [] and o["ortusen"] == [], (hal, o)


@chrome
def test_a_visitor_walks_through_the_orbit(sayfa):
    t = sayfa()
    metin = lambda kimlik: t.js(f"document.getElementById({json.dumps(kimlik)}).textContent")   # noqa: E731
    tikla = lambda secici: t.js(f"document.querySelector({json.dumps(secici)}).click()")   # noqa: E731
    acik = lambda: t.js("[...document.querySelectorAll('.sahne.acik')].map((x) => x.id).join()")   # noqa: E731
    m = build.metin_yukle()["en"]["ana"]

    # a ready sentence, then the visitor's own (kept as text, never as markup)
    tikla("#hazir button:nth-child(2)")
    assert t.js("document.documentElement.classList.contains('dogdu')") and metin("cumle") == m["ornekler"][1]["m"]
    assert metin("a1") == m["ornekler"][1]["a1"]
    tikla("#degis")
    assert not t.js("document.documentElement.classList.contains('dogdu')") and t.js("document.activeElement.id") == "yaz"
    t.js("document.getElementById('yaz').value = '<b>Çayı</b> demli'; document.getElementById('soyle').requestSubmit()")
    assert metin("cumle") == metin("n1") == "<b>Çayı</b> demli" and metin("a1") == m["ozel"]["a1"]

    # the notes: seven lights; read, edit, delete
    t.js("yorunge.git(3)")
    t.bekle("document.querySelector('#gokyuzu.acik') && document.querySelectorAll('.yil').length === 7")
    tikla(".yil:nth-child(3)")
    assert metin("met") == m["notlar"][1]["m"]
    tikla("#duzelt")
    t.js("document.getElementById('duz').value = 'Yeni not'")
    tikla("#duzelt")
    assert metin("met") == "Yeni not" and metin("duzelt") == m["gokyuzu"]["duzelt"]
    tikla("#sil")
    assert metin("met") == m["gokyuzu"]["baska"]
    t.bekle("getComputedStyle(document.querySelector('.yil:nth-child(3)')).visibility === 'hidden'")

    # the star
    t.js("yorunge.git(4)")
    t.bekle("document.querySelector('#sonme.acik')")
    tikla("#sondur")
    t.bekle(f"document.getElementById('soz-baslik').textContent === {json.dumps(m['sonme']['sonuk']['baslik'])}")
    t.bekle(f"[...document.querySelectorAll('.sel')].some((x) => x.textContent === {json.dumps(m['sonme']['yabanci'])} && +x.style.opacity > .9)")
    tikla("#sondur")
    t.bekle(f"document.getElementById('soz-baslik').textContent === {json.dumps(m['sonme']['yine']['baslik'])}")

    # the header: setup scene, then back to the start; the plain part covers the sky and fills the bar
    tikla(".s-kur-bag")
    t.bekle("document.querySelector('#kurulum.acik')")
    assert acik() == "kurulum"
    t.js("document.querySelector('#yardimcilar').scrollIntoView()")
    t.bekle("document.querySelector('.s-ust').classList.contains('s-ust--dolu')")
    tikla(".s-logo")
    t.bekle("scrollY === 0 && document.querySelector('#giris.acik') && !document.querySelector('.s-ust--dolu')")


@chrome
def test_keyboard_focus_brings_its_scene(sayfa):
    """The scenes are fixed to the screen, so the page scrolls to the scene of the focused button by itself."""
    t = sayfa()
    for kimlik, sahne in (("sondur", "sonme"), ("duzelt", "gokyuzu"), ("yaz", "giris")):
        t.js(f"document.getElementById('{kimlik}').focus({{ preventScroll: true }})")
        t.bekle(f"document.querySelector('#{sahne}').classList.contains('acik')")


@chrome
def test_setup_address_opens_the_setup_scene(sayfa):
    t = sayfa(sorgu="?denetim=1&durgun=1#kurulum")
    t.bekle("document.querySelector('#kurulum').classList.contains('acik')")


@chrome
@pytest.mark.parametrize("azalt", (False, True), ids=("motion", "reduced"))
def test_live_scene_writes_the_sentence(sayfa, azalt):
    """With a graphics card: the drawn characters spell the visitor's sentence, in the star too, without shader errors."""
    t = sayfa(azalt=azalt, sorgu="?denetim=1")
    if t.js("document.documentElement.classList.contains('yedek')"):
        pytest.skip("no WebGL2 graphics card")
    t.js("yorunge.ayarla({ s: 4, gun: true, cumle: 'Limonlu dondurma' })")
    t.bekle("yorunge.metin().includes('Limonlu dondurma * ')")
    ilk = t.js("yorunge.metin()")
    t.js("yorunge.ayarla({ s: 1, gun: true })")
    t.bekle("document.querySelector('#sabah').classList.contains('acik')")
    time.sleep(.2)
    assert t.js("yorunge.metin()") != ilk
    assert t.js("document.getElementById('uzay').getContext('webgl2').getError()") == 0


@chrome
def test_page_stays_readable_when_the_orbit_does_not_load(yorunge, tarayici, tmp_path):
    """A script that fails to arrive leaves the stacked page, as without JS: no fixed scene, no dead control."""
    kopya = tmp_path / "eksik"
    shutil.copytree(yorunge, kopya)
    next((kopya / "varlik").iterdir()).joinpath("js", "yorunge-cizim.js").unlink()
    with kare.sunucu(kopya) as a:
        tarayici.olcu(1280, 800)
        tarayici.ac(a + "en/")
        time.sleep(.6)
        assert tarayici.js("!document.documentElement.matches('.yorunge-js, .yedek')")
        assert tarayici.js("[...document.querySelectorAll('.sahne')].every((s) => getComputedStyle(s).position === 'relative' && getComputedStyle(s).opacity === '1')")
        assert tarayici.js("['soyle', 'gun', 'oku', 'sondur'].every((k) => !document.getElementById(k).checkVisibility())")
        assert tarayici.js("document.querySelector('.s-ust').classList.contains('s-ust--dolu')")   # text now scrolls under the bar
        assert tarayici.js("document.querySelector('[data-kopyala=kur-cumlesi]').checkVisibility()")   # site.js itself still works
    tarayici.hatalar.clear()
