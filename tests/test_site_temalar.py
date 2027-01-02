"""The looks of the embedded pages (site/tus/tema.js): every panel and small widget in each of them, their dividers and card
pictures, and the panel that changes them all at once. Every value here is made up (test_site_sahneler.py)."""
import importlib.util
import json
import re
import time
from pathlib import Path

import pytest

from test_site_sahneler import BAS, GONDER, YAZ, BOS, DOLU, ac, hatasiz  # noqa: F401  (a fixture and the made-up states)
from test_site_tarayici import adres, chrome, cikti, tarayici  # noqa: F401  (fixtures)

KOK = Path(__file__).resolve().parent.parent
TUS = KOK / "site" / "tus"
_spec = importlib.util.spec_from_file_location("site_build_tema", KOK / "site" / "build.py")
build = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(build)
TEMALAR = build.TEMALAR
YENI = list(TEMALAR)   # the first look has more of its own in test_site_sahneler.py
KUCUK = {"gezegen": 260, "saat": 150, "ay": 171, "yil": 100, "geri-sayim": 170, "telefon": 195}
GENIS = {"bekleyen": 880, "aliskanlik": 880, "birak": 880, "takvim": 880, "hafiza": 1080, "medya": 1080, "ajan": 880}
TASAN = """[...document.querySelectorAll("header, main, main > *, .tuslar > *, .dizi > *, .dg")].filter((e) => e.offsetHeight).filter((e) => { const r = e.getBoundingClientRect();
  return r.left < -1 || r.right > innerWidth + 1; }).map((e) => e.className || e.localName)"""


def test_the_build_knows_every_look():
    js = (TUS / "tema.js").read_text(encoding="utf-8")
    assert tuple(re.findall(r'^  (\w+): \{ ad: "', js, re.M)) == TEMALAR


def test_every_look_has_the_same_dividers_and_a_picture_of_itself(tmp_path):
    adlar = {t: {p.stem for p in (TUS / t / "ayirici").glob("*.svg")} for t in TEMALAR}
    assert len(adlar["notion"]) == 42 + 4 and all(a == adlar["notion"] for a in adlar.values())
    assert {p.stem for p in (TUS / "resim" / "tema").glob("*.webp")} == set(TEMALAR)
    for t in TEMALAR:
        for p in (TUS / t / "ayirici").glob("*.svg"):
            svg = p.read_text(encoding="utf-8")
            assert svg.startswith("<svg") and "<script" not in svg and p.stat().st_size < 90_000, p
            assert "prefers-color-scheme" in svg or p.stem.startswith("kart-"), p   # it is seen on a light page and on a dark one
    assert build.main(["--cikti", str(tmp_path)]) == 0
    resim = tmp_path / "hafiza" / "widget" / "resim"   # the address the server writes into Notion (council/panels_look.py)
    assert {t: {p.stem for p in (resim / t).iterdir()} for t in TEMALAR} == adlar


def test_every_file_a_sheet_of_a_look_names_is_there(tmp_path):
    assert build.main(["--cikti", str(tmp_path)]) == 0
    (varlik,) = (tmp_path / "varlik").iterdir()
    for css in (varlik / "css").glob("*.css"):
        for yol in re.findall(r"url\(\s*['\"]?([^'\")]+)", css.read_text(encoding="utf-8")):
            assert yol.startswith("#") or (css.parent / yol).resolve().is_file(), (css.name, yol)


@chrome
@pytest.mark.parametrize("tema", YENI)
@pytest.mark.parametrize("hal", ("full", "empty", "narrow"))
def test_every_panel_in_every_look(ac, tema, hal):  # noqa: F811
    for w in DOLU:
        t = ac(f"{w}&tema={tema}", (BOS if hal == "empty" else DOLU)[w], en=342 if hal == "narrow" else GENIS.get(w, 374), kok="main > :not(.iskelet)")
        t.bekle("getComputedStyle(document.body).opacity === '1'", 5)
        assert t.js("document.documentElement.dataset.tema") == tema
        assert t.js(TASAN) == [], (tema, w)
        assert t.js("[...document.querySelectorAll('main img')].filter((i) => i.getAttribute('src') && i.complete && !i.naturalWidth).map((i) => i.src)") == [], (tema, w)
        assert hatasiz(t) == [], (tema, w)


UZUN = {   # numbers and names as long as they get
    "su": {**DOLU["su"], "total": 2630}, "odeme": {**DOLU["odeme"], "due": 173418}, "butce": {**DOLU["butce"], "limit": 90000, "spent": 69120, "left": 20880},
    "kisiler": {**DOLU["kisiler"], "people": [{**DOLU["kisiler"]["people"][0], "name": "Abdurrahman Karaosmanoğlu"}]},
    "tarihler": {**DOLU["tarihler"], "dates": [{**DOLU["tarihler"]["dates"][0], "name": "Güz dönemi final sınavları"}]}, "saglik": DOLU["saglik"], "uyku": DOLU["uyku"], "market": BOS["market"], "takvim": DOLU["takvim"]}


@chrome
@pytest.mark.parametrize("en", (283, 354))
@pytest.mark.parametrize("tema", [t for t in TEMALAR if not (TUS / t / "kabuk.js").exists()])   # the looks that share the scenes
def test_no_word_lies_on_a_drawing(ac, tema, en):  # noqa: F811
    for w, d in UZUN.items():
        t = ac(f"{w}&tema={tema}", d, en=en, kok="main .sahne")
        t.bekle("getComputedStyle(document.body).opacity === '1'", 5)
        t.js("import(document.querySelector('script[src]').src.replace('tus.js', 'sigdir.js')).then((m) => { globalThis.__degen = m.degenler; })")
        t.bekle("globalThis.__degen && document.fonts.status === 'loaded' && [...document.images].every((i) => i.complete) && __degen().length === 0", 4)
        assert t.js(TASAN) == [], (tema, w)


@chrome
@pytest.mark.parametrize("tema", TEMALAR)
def test_what_can_be_pressed_follows_the_name(ac, tema):  # noqa: F811
    """The page around lays its own buttons over the right corner of a frame; nothing of ours stands under them where there is room."""
    for w in ("oyun", "izle", "market", "butce", "bekleyen", "takvim"):
        en = GENIS.get(w, 417)
        t = ac(f"{w}&tema={tema}", {**DOLU[w], "undo": True, "edit": []}, en=en, kok="main > :not(.iskelet)")
        t.olcu(en, 320)
        time.sleep(0.25)
        sag, ilk = t.js("""(() => { const R = (e) => e.getBoundingClientRect(), l = [...document.querySelectorAll('header button')].filter((e) => e.offsetWidth).map(R), ad = R(document.getElementById('baslik'));
          return [innerWidth - Math.max(...l.map((r) => r.right)), Math.min(...l.map((r) => r.left)) - ad.right]; })()""") if t.js("[...document.querySelectorAll('header button')].some((e) => e.offsetWidth)") else (999, 0)
        assert sag >= 80 and ilk >= -1, (w, sag, ilk)   # the last one, undo, has 9 px of air of its own


@chrome
@pytest.mark.parametrize("tema", YENI)
def test_every_small_widget_in_every_look(tarayici, adres, tema):  # noqa: F811
    t = tarayici
    for w, boy in KUCUK.items():
        t.hatalar.clear()
        t.olcu(1200 if w == "gezegen" else 354 if w == "telefon" else 288, boy)
        t.ac(f"{adres}hafiza/widget/?w={w}&tarih=2099-01-16&ad=Tatil&tema={tema}&n={time.monotonic()}")
        t.bekle("document.getElementById('widget').childElementCount > 0 && getComputedStyle(document.body).opacity === '1'", 5)
        assert t.js("document.documentElement.scrollWidth - innerWidth") <= 0, (tema, w)
        assert hatasiz(t) == [], (tema, w)


SUNUCU = """globalThis.__gonderilen = []; const asil = globalThis.fetch; globalThis.fetch = async (u, o) => {
  if (!String(u).includes('/api/panel/')) return asil(u, o);
  if (String(u).endsWith('/theme')) { if (o?.method === 'POST') { localStorage.setItem('sunucu', JSON.parse(o.body).value); }
    const t = localStorage.getItem('sunucu') || ''; return new Response(JSON.stringify({ state: { theme: t }, theme: t })); }
  return new Response(JSON.stringify({ state: %s })); }""" % json.dumps(DOLU["suren"])


@chrome
def test_one_press_changes_every_frame_of_the_page(tarayici, adres):  # noqa: F811
    """The panel that chooses, another panel and two small widgets stand on one page; after a press all four have the new look, a
    page opened later begins in it, and one held to a look by its address stays."""
    t = tarayici
    no = t.komut("Page.addScriptToEvaluateOnNewDocument", source=SUNUCU)["identifier"]
    try:
        t.olcu(1200, 900)
        t.ac(f"{adres}hafiza/widget/?w=saat&tema=renkli&n={time.monotonic()}")
        t.js("""(() => { localStorage.clear(); document.body.replaceChildren(...['tus/?w=tema#k=a', 'tus/?w=suren#k=a', 'widget/?w=saat', 'widget/?w=yil', 'tus/?w=suren&tema=renkli#k=a'].map((y) => { const f = document.createElement('iframe'); f.src = `/hafiza/${y}`; f.style.cssText = 'width: 900px; height: 160px'; return f; })); })()""")
        hepsi = "[...document.querySelectorAll('iframe')].map((f) => f.contentDocument?.documentElement).map((d) => (d?.classList.contains('hazir') ? d.dataset.tema : ''))"
        t.bekle(f"JSON.stringify({hepsi}) === '[\"karbon\",\"karbon\",\"karbon\",\"karbon\",\"renkli\"]'", 8)
        t.bekle("document.querySelector('iframe').contentDocument.querySelectorAll('.temalar button').length === %d" % len(TEMALAR), 5)
        t.js("[...document.querySelector('iframe').contentDocument.querySelectorAll('.temalar button')].find((b) => b.textContent === 'Cult of the Lamb').click()")
        t.bekle(f"JSON.stringify({hepsi}) === '[\"kuzu\",\"kuzu\",\"kuzu\",\"kuzu\",\"renkli\"]'", 8)
        t.bekle("document.querySelector('iframe').contentDocument.querySelector('.temalar button[aria-pressed=true]')?.textContent === 'Cult of the Lamb'", 5)
        t.js("localStorage.setItem('sunucu', 'ascii')")   # chosen on another device: the next look at the server finds out
        t.ac(f"{adres}hafiza/widget/?w=ay&n={time.monotonic()}")
        t.bekle("document.documentElement?.dataset.tema === 'ascii'", 8)
    finally:
        t.komut("Page.removeScriptToEvaluateOnNewDocument", identifier=no)
        t.js("localStorage.clear()")


@chrome
def test_a_look_that_is_not_known_is_shown_as_the_first(tarayici, adres):  # noqa: F811
    t = tarayici
    t.ac(f"{adres}hafiza/widget/?w=saat&tema=__proto__&n={time.monotonic()}")
    t.js("localStorage.setItem('council-tema', 'eskiden-vardi')")
    t.ac(f"{adres}hafiza/widget/?w=saat&n={time.monotonic()}")
    t.bekle("document.documentElement.classList.contains('hazir')", 8)
    assert t.js("document.documentElement.dataset.tema") == "karbon"


@chrome
def test_what_is_being_typed_is_not_lost_to_a_new_look(ac):  # noqa: F811
    t = ac("bekleyen", {**DOLU["bekleyen"], "edit": []}, en=880, tema="")
    t.js("(() => { const i = document.querySelector('main input'); i.value = 'yarım kalan'; globalThis.__ayni = true; new BroadcastChannel('council-tema').postMessage('renkli'); })()")
    time.sleep(0.6)
    assert t.js("[globalThis.__ayni, document.querySelector('main input').value]") == [True, "yarım kalan"]
    t.js("document.querySelector('main input').value = ''")
    t.bekle("document.documentElement?.dataset.tema === 'renkli' && !globalThis.__ayni", 6)
    t.js("localStorage.clear()")


OZ = {   # where a look with scenes of its own has the thing to press somewhere else
    ("piksel", "bekleyen"): 'bul("button.is").click(); await bekle(50); bul("button", "Yarın").click()',
    ("piksel", "tarihler"): 'bul(".adimac").click(); await bekle(50); bul("button[aria-label=Yol]").click()',
    ("piksel", "odeme"): 'bul("button[aria-label=sonraki]").click(); await bekle(50); bul("button", "Her ay").click()',
    ("piksel", "takvim"): 'bul("main .bugun").click(); await bekle(50); bul("button", "İzinliyim").click()',
    ("piksel", "butce"): 'bul("header button", "Harcamalar").click(); await bekle(50); bul(".harcama").click(); await bekle(50); yaz(bul("main input"), "1.250,50"); bul("button", "Kaydet").click()',
    ("piksel", "aliskanlik"): 'bul("[aria-label$=yapıldı]").click()',
    ("ascii", "kitap"): 'bul("button", "Cümle").click(); await bekle(50); yaz([...document.querySelectorAll("main input")].find((e) => e.offsetHeight && e.getAttribute("aria-label").startsWith("Beğen")), "Deniz sakindi."); bul("button", "Yaz").click()',
    ("piksel", "kitap"): 'bul("button", "Cümle").click(); await bekle(50); yaz([...document.querySelectorAll("main input")].find((e) => e.offsetHeight && e.getAttribute("aria-label").startsWith("Beğen")), "Deniz sakindi."); bul("button", "Yaz").click()',
    ("ascii", "bekleyen"): 'bul("button.is").click(); await bekle(50); bul("button", "Yarın").click()',
    ("ascii", "tarihler"): 'bul("main [aria-pressed=true]").click(); await bekle(50); [...document.querySelectorAll("button.adim")][1].click()',
    ("ascii", "odeme"): 'bul("button[aria-label=sonraki]").click(); await bekle(50); bul(".odemead").click(); await bekle(50); bul("button", "Her ay").click()',
    ("ascii", "takvim"): 'bul("main .bugun").click(); await bekle(50); bul("button", "İzinliyim").click()',
    ("ascii", "butce"): 'bul("header button", "Harcamalar").click(); await bekle(50); bul(".harcama").click(); await bekle(50); yaz(bul("main input"), "1.250,50"); bul("button", "Kaydet").click()',
    ("ascii", "aliskanlik"): 'bul("[aria-label$=yapıldı]").click()',
}


@chrome
@pytest.mark.parametrize("w", BAS)
@pytest.mark.parametrize("tema", [t for t in TEMALAR if (TUS / t / "kabuk.js").exists()])
def test_each_press_in_the_looks_with_scenes_of_their_own(ac, tema, w):  # noqa: F811
    basis = OZ.get((tema, w), BAS[w][0])
    t = ac(f"{w}&tema={tema}", None, en=GENIS.get(w, 417), sahte=GONDER % json.dumps(DOLU[w]), kok="main > :not(.iskelet)")
    t.bekle("getComputedStyle(document.body).opacity === '1'", 5)
    t.js("(async () => { %s await bekle(80); %s; })()" % (YAZ, basis))
    t.bekle("__giden.length > 0", 5)
    assert t.js("__giden[0]") == BAS[w][1]
    assert hatasiz(t) == []


YAPRAK = """(async () => { const y = performance.getEntriesByType('resource').map((r) => r.name).find((n) => n.endsWith('/karbon/baski.js')), { Baski } = await import(y), { SEKIL } = await import(y.replace('baski.js', 'sekil.js'));
  const s = SEKIL.takvim, b = new Baski(s, ''), P = []; b.c.style.cssText = 'position: fixed; width: 122px; height: 122px; left: 0; top: 0'; document.body.append(b.c); b.sessiz = true; b.gorunur = true; b.olcu();
  for (let i = 0; i < s.kare; i++) { b.iste(i); while (!b.poz.has(i)) await new Promise((t) => setTimeout(t, 10)); P.push(b.poz.get(i)); }
  const fark = P.map((p, i) => { const q = P[(i + 1) % P.length]; let f = 0; p.T.forEach((v, k) => { f += v !== q.T[k]; }); return f / p.T.length; }), kirmizi = P.map((p) => p.T.filter((v) => v === 2).length / p.T.length);
  return { son: fark.at(-1), ust: Math.max(...P.map((p) => p.T.slice(0, p.sutun).filter(Boolean).length)), kirmizi: Math.max(...kirmizi) / kirmizi[0] }; })()"""


@chrome
def test_the_leaf_of_the_calendar_is_turned_and_not_lost(ac):  # noqa: F811
    """A month goes over the rings and hangs behind: nothing jumps when the movement ends, no leaf is cut by the edge or all red."""
    t = ac("takvim&tema=karbon", DOLU["takvim"], en=880, kok="main .sahne")
    k = t.komut("Runtime.evaluate", expression=YAPRAK, awaitPromise=True, returnByValue=True)["result"]["value"]
    assert k["son"] < 0.03 and k["ust"] == 0 and k["kirmizi"] < 1.5, k


HEPSI = """(async () => { const y = performance.getEntriesByType('resource').map((r) => r.name).find((n) => n.endsWith('/karbon/baski.js')), { Baski } = await import(y), { SEKIL } = await import(y.replace('baski.js', 'sekil.js')), bos = [];
  for (const [ad, s] of Object.entries(SEKIL)) { const b = new Baski(s, ''); b.c.style.cssText = 'position: fixed; width: 40px; height: 40px; left: 0; top: 0'; document.body.append(b.c); b.sessiz = true; b.gorunur = true; b.olcu();
    for (const i of s.kare ? [0, Math.floor(s.kare / 2)] : [0]) { b.iste(i); for (let n = 0; n < 200 && !b.poz.has(i); n++) await new Promise((t) => setTimeout(t, 10)); if (!b.poz.get(i)?.T.some(Boolean)) bos.push(`${ad} ${i}`); }
    b.c.remove(); b.bitir(); }
  return [Object.keys(SEKIL).length, bos]; })()"""


@chrome
def test_every_thing_of_the_carbon_look_is_printed(ac):  # noqa: F811
    t = ac("takvim&tema=karbon", DOLU["takvim"], en=880, kok="main .sahne")
    n, bos = t.komut("Runtime.evaluate", expression=HEPSI, awaitPromise=True, returnByValue=True)["result"]["value"]
    assert n > 35 and bos == []


@chrome
@pytest.mark.parametrize("en", (328, 420))
def test_an_overspent_amount_is_read_to_its_last_digit(ac, en):  # noqa: F811
    d = DOLU["butce"]
    t = ac("butce&tema=karbon", {**d, "rows": [{**r, "limit": 9000, "spent": 9000 + 10230 * (i + 1)} for i, r in enumerate(d["rows"])]}, en=en, kok="main .sahne")
    tasan = t.js("[...document.querySelectorAll('.butkat .sayi')].filter((e) => { const r = document.createRange(); r.selectNodeContents(e); const q = r.getBoundingClientRect(), k = e.closest('.butkat').getBoundingClientRect(); return q.right > k.right + 0.5 || q.left < e.previousElementSibling.getBoundingClientRect().right; }).map((e) => e.textContent)")
    assert t.js("document.querySelectorAll('.butkat .sayi').length") > 0 and tasan == []
