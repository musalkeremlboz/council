"""site/build.py: four pages, language pairs, text key parity, tool counts, features, reproducibility, asset links."""
import gzip
import html as html_lib
import importlib.util
import json
import re
import shutil
import subprocess
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit

import pytest

KOK = Path(__file__).resolve().parent.parent
FIXTURES = Path(__file__).resolve().parent / "fixtures"


def _yukle(ad: str, yol: Path):
    """Load a module by path (site/ and brand/ are not packages; `site` is also a stdlib name)."""
    spec = importlib.util.spec_from_file_location(ad, yol)
    modul = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modul)
    return modul


build = _yukle("site_build", KOK / "site" / "build.py")

SAYFA_DOSYALARI = {
    ("ana", "tr"): "index.html",
    ("ana", "en"): "en/index.html",
    ("hafiza", "tr"): "hafiza/index.html",
    ("hafiza", "en"): "en/memory/index.html",
}
KABUKLU = {k: v for k, v in SAYFA_DOSYALARI.items() if k[0] != "ana"}   # pages in the shared shell; site/ana brings its own


@pytest.fixture(scope="module")
def cikti(tmp_path_factory) -> Path:
    hedef = tmp_path_factory.mktemp("cikti")
    assert build.main(["--cikti", str(hedef)]) == 0
    return hedef


@pytest.fixture(scope="module")
def yorunge(tmp_path_factory) -> Path:
    """The site with the ASCII orbit as its English home page (--yorunge); not what is published."""
    hedef = tmp_path_factory.mktemp("yorunge")
    assert build.main(["--cikti", str(hedef), "--yorunge"]) == 0
    return hedef


def _oku(cikti: Path, dosya: str) -> str:
    return (cikti / dosya).read_text(encoding="utf-8")


def _cozumle(cikti: Path, sayfa: str, href: str) -> Path:
    """The file a relative href on page `sayfa` points at (a folder means its index.html)."""
    yol = urlsplit(href).path
    hedef = (cikti / sayfa).parent / yol if yol else cikti / sayfa
    if yol.endswith("/") or hedef.is_dir():
        hedef = hedef / "index.html"
    return hedef.resolve()


def test_builds_four_pages(tmp_path):
    hedef = tmp_path / "cikti"
    assert build.main(["--cikti", str(hedef)]) == 0
    for (_, dil), dosya in SAYFA_DOSYALARI.items():
        html = _oku(hedef, dosya)
        assert re.search(rf'<html lang="{dil}"', html), dosya


def test_hreflang_pairs(cikti):
    for (ad, dil), dosya in SAYFA_DOSYALARI.items():
        html = _oku(cikti, dosya)
        kendi = build.SITE_URL + "/" + build.SAYFALAR[ad][dil]
        assert re.findall(r'<link rel="canonical" href="([^"]+)">', html) == [kendi], dosya
        alternatif = dict(re.findall(r'<link rel="alternate" hreflang="([^"]+)" href="([^"]+)">', html))
        assert alternatif == {
            "tr": build.SITE_URL + "/" + build.SAYFALAR[ad]["tr"],
            "en": build.SITE_URL + "/" + build.SAYFALAR[ad]["en"],
            "x-default": build.SITE_URL + "/" + build.SAYFALAR[ad]["tr"],
        }, dosya


def test_language_switch_goes_to_same_page(cikti):
    for (ad, dil), dosya in KABUKLU.items():
        diger = "en" if dil == "tr" else "tr"
        html = _oku(cikti, dosya)
        baglantilar = re.findall(rf'<a href="([^"]+)" hreflang="{diger}" lang="{diger}">', html)
        assert baglantilar, dosya
        for href in baglantilar:
            assert _cozumle(cikti, dosya, href) == (cikti / SAYFA_DOSYALARI[(ad, diger)]).resolve(), (dosya, href)


def test_key_mismatch_stops_build(tmp_path, monkeypatch):
    klasor = tmp_path / "metin"
    klasor.mkdir()
    for dil in build.DILLER:
        (klasor / f"{dil}.json").write_text((build.METIN / f"{dil}.json").read_text(encoding="utf-8"), encoding="utf-8")
    en = json.loads((klasor / "en.json").read_text(encoding="utf-8"))
    en["site"]["fazladan"] = "extra"
    (klasor / "en.json").write_text(json.dumps(en, ensure_ascii=False), encoding="utf-8")
    monkeypatch.setattr(build, "METIN", klasor)
    with pytest.raises(SystemExit, match=r"metin: en fazla anahtar: site\.fazladan"):
        build.metin_yukle()


def test_key_missing_stops_build(tmp_path, monkeypatch):
    klasor = tmp_path / "metin"
    klasor.mkdir()
    for dil in build.DILLER:
        (klasor / f"{dil}.json").write_text((build.METIN / f"{dil}.json").read_text(encoding="utf-8"), encoding="utf-8")
    en = json.loads((klasor / "en.json").read_text(encoding="utf-8"))
    del en["site"]["atla"]
    (klasor / "en.json").write_text(json.dumps(en, ensure_ascii=False), encoding="utf-8")
    monkeypatch.setattr(build, "METIN", klasor)
    with pytest.raises(SystemExit, match=r"metin: en eksik anahtar: site\.atla"):
        build.metin_yukle()


def test_tool_counts():
    kaynak = (KOK / "council" / "server.py").read_text(encoding="utf-8")
    toplam = len(re.findall(r"^\s*@mcp\.tool\b", kaynak, flags=re.M))
    assert toplam == 20
    assert build.arac_sayilari() == (toplam - 5, 5)


def test_tool_counts_need_the_learning_tools(tmp_path, monkeypatch):
    sunucu = tmp_path / "server.py"
    sunucu.write_text("@mcp.tool()\ndef council_rule():\n    pass\n", encoding="utf-8")
    monkeypatch.setattr(build, "SUNUCU", sunucu)
    with pytest.raises(SystemExit, match="council_skill"):
        build.arac_sayilari()


def test_version_from_pyproject():
    import tomllib
    proje = tomllib.loads((KOK / "pyproject.toml").read_text(encoding="utf-8"))
    assert build.surum() == proje["project"]["version"]


def test_features_in_each_language():
    tr, en = build.ozellikler("tr"), build.ozellikler("en")
    assert tr[0] == {"ad": "Hafıza", "aciklama": tr[0]["aciklama"], "durum": "tamam"}
    assert [o["ad"] for o in en[:3]] == ["Memory", "Personal development", "Model tiers"]
    assert en[3] == {"ad": None, "aciklama": None, "durum": "yolda"}
    assert [o["durum"] for o in tr] == [o["durum"] for o in en]


def test_named_feature_without_en_stops_build():
    yol = FIXTURES / "site-ozellikler-adsiz-en.json"
    assert build.ozellikler("tr", yol)[2]["ad"] == "Yeni özellik"
    with pytest.raises(SystemExit, match="ozellikler: Yeni özellik için en yok"):
        build.ozellikler("en", yol)


def _dosyalar(klasor: Path) -> dict[str, bytes]:
    return {p.relative_to(klasor).as_posix(): p.read_bytes() for p in sorted(klasor.rglob("*")) if p.is_file()}


def test_reproducible(tmp_path):
    a, b = tmp_path / "a", tmp_path / "b"
    assert build.main(["--cikti", str(a)]) == 0
    assert build.main(["--cikti", str(b)]) == 0
    assert _dosyalar(a) == _dosyalar(b)


def test_old_asset_folders_are_removed(tmp_path):
    hedef = tmp_path / "cikti"
    eski = hedef / "varlik" / "0123456789"
    eski.mkdir(parents=True)
    (eski / "eski.css").write_text("x", encoding="utf-8")
    assert build.main(["--cikti", str(hedef)]) == 0
    assert not eski.exists()
    assert len(list((hedef / "varlik").iterdir())) == 1


def test_asset_folder_layout(cikti):
    (varlik,) = (cikti / "varlik").iterdir()
    assert re.fullmatch(r"[0-9a-f]{10}", varlik.name)
    for yol in ("css/tokens.css", "css/council.css", "css/site.css", "font/CouncilHalka.woff2",
                "font/OFL-DMSans.txt", "logo/favicon.svg", "logo/council-ikon-180.png", "simge/hafiza.svg", "simge/telefon.svg",
                "simge/bilgisayar.svg", "js/sahne/yazi-kur.js", "js/sahne/ortak.js", "js/denetim.js", "js/site.js",
                *(f"ana/{ad}" for ad in build.ANA_ORTAK), "ana/site.wasm", "ana/site-en.wasm",
                "glifler.json"):
        assert (varlik / yol).is_file(), yol
    for yok in ("font/build_font.py", "font/glifler.json",
                "js/sahne/cizgi-soz.js", "js/sahne/kurul-turu.js", "js/ozellikler.json", "js/metin.json"):   # old home scenes are not shipped
        assert not (varlik / yok).exists(), yok
    assert not [p for p in varlik.rglob("*") if "kasa" in p.name]


def test_orbit_is_not_on_the_site(cikti, yorunge):
    (varlik,) = (cikti / "varlik").iterdir()
    assert [p.name for p in varlik.rglob("*") if re.match(r"yorunge|golgeler|kareler", p.name)] == []
    assert all("yorunge" not in _oku(cikti, dosya) for dosya in SAYFA_DOSYALARI.values())
    (varlik,) = (yorunge / "varlik").iterdir()
    for ad in ("css/yorunge.css", "js/yorunge.js", "js/yorunge-cizim.js", "js/yorunge-hesap.js", "js/golgeler.js", "js/kareler-en.js"):
        assert (varlik / ad).is_file(), ad
    assert "css/yorunge.css" in _oku(yorunge, "en/index.html") and "css/yorunge.css" not in _oku(yorunge, "en/memory/index.html")
    assert 'import("./yorunge.js")' in (varlik / "js" / "site.js").read_text(encoding="utf-8")


def _js_nesnesi(yol: Path) -> dict:
    """The JSON object of a generated `export const AD = {...};` module."""
    return json.loads(re.fullmatch(r"export const \w+ = (\{.*\});\n", yol.read_text(encoding="utf-8"), re.S).group(1))


def test_shaders_reach_the_drawing_code(yorunge):
    """Every shader part the drawing code names exists in golgeler.js, without comments."""
    (varlik,) = (yorunge / "varlik").iterdir()
    golge = _js_nesnesi(varlik / "js" / "golgeler.js")
    kod = (varlik / "js" / "yorunge-cizim.js").read_text(encoding="utf-8")
    adlar = set(re.findall(r"'([opsa]\.[a-zA-Z0-9]+)'", kod))
    assert len(adlar) >= 5 and adlar <= set(golge), adlar - set(golge)
    assert all(parca and "//" not in parca for parca in golge.values())


def test_still_frames(yorunge):
    """Eight frames for wide and for tall screens in each language, written with that language's example sentence."""
    (varlik,) = (yorunge / "varlik").iterdir()
    for dil in build.YORUNGE_DILLERI:
        kareler = _js_nesnesi(varlik / "js" / f"kareler-{dil}.js")
        assert set(kareler) == {"yatay", "dikey"}
        for yon, satir in (("yatay", 73), ("dikey", 89)):
            assert [len(k.split("\n")) for k in kareler[yon]] == [satir] * build.KARE_SAYISI, (dil, yon)
            ilk = build.metin_yukle()[dil]["ana"]["ornekler"][0]["m"].split()[0]
            assert ilk not in kareler[yon][0] and ilk in kareler[yon][5], (dil, yon)   # night has no sentence, the star is written with it
            assert "?" in kareler[yon][7], (dil, yon)   # the star is out: the planets are question marks


def test_missing_still_frame_stops_build(tmp_path, monkeypatch):
    shutil.copytree(build.KARELER, tmp_path / "kareler")
    (tmp_path / "kareler" / "en-dikey-3.txt").unlink()
    monkeypatch.setattr(build, "KARELER", tmp_path / "kareler")
    with pytest.raises(SystemExit, match="kareler: en"):
        build.kareler("en")


def test_glyph_subset_covers_the_built_text(cikti):
    (varlik,) = (cikti / "varlik").iterdir()
    veri = json.loads((varlik / "glifler.json").read_text(encoding="utf-8"))
    for harf in "COUNCILHafızaMemory":
        assert harf in veri["harita"], harf
    assert len(veri["glifler"]) < len(json.loads((KOK / "brand/font/glifler.json").read_text(encoding="utf-8"))["glifler"])


def test_relative_asset_links(cikti):
    for (ad, _), dosya in KABUKLU.items():
        html = _oku(cikti, dosya)
        etiketler = [m.group(0) for m in re.finditer(r"<(?:link|script|img|source)\b[^>]*>", html)]
        kaynaklar = []
        for etiket in etiketler:
            if re.search(r'rel="(?:canonical|alternate)"', etiket):
                continue
            kaynaklar += re.findall(r'\b(?:href|src)="([^"]+)"', etiket)
        assert kaynaklar, dosya
        for href in kaynaklar:
            assert not urlsplit(href).scheme and not href.startswith("//"), (dosya, href)
            assert _cozumle(cikti, dosya, href).is_file(), (dosya, href)
        stiller = ["tokens.css", "council.css", "site.css"] + (["yorunge.css"] if ad == "ana" else [])
        for rel in stiller:
            assert re.search(rf'<link rel="stylesheet" href="(?:\.\./)*varlik/[0-9a-f]{{10}}/css/{rel}">', html), (dosya, rel)
        sira = [html.index(f"css/{rel}") for rel in stiller]
        assert sira == sorted(sira), dosya


def _ust(html: str) -> str:
    return re.search(r"<header class=\"s-ust[^\"]*\">.*?</header>", html, re.S).group(0)


def test_header_layout(cikti):
    """The wordmark linking home on the left; the products, the other language and the setup link on the right."""
    urunler = json.loads((KOK / "site" / "veri" / "urunler.json").read_text(encoding="utf-8"))
    for (ad, dil), dosya in KABUKLU.items():
        m, html = build.metin_yukle()[dil], _oku(cikti, dosya)
        ust = _ust(html)
        diger = "en" if dil == "tr" else "tr"
        logo, gez = re.search(
            r'(<a class="s-logo" href="[^"]+" data-yazi-kur data-denetim-logo[^>]*>.*?</a>)\s*'
            r'<nav class="s-gez" aria-label="[^"]+">(.*?)</nav>', ust, re.S).groups()
        ogeler = re.findall(r"<a\b([^>]*)>([^<]+)</a>", gez)
        assert [t for _, t in ogeler] == [*(m["urunler"][u["anahtar"]]["ad"] for u in urunler), diger.upper(), m["site"]["gezinme"]["kur"]], dosya
        assert [t for _, t in ogeler][:1] == [("Hafıza" if dil == "tr" else "Memory")]   # today only Memory
        urun, dil_bag, kur = (re.search(r'href="([^"]+)"', oz).group(1) for oz, _ in ogeler)
        assert ("aria-current" in ogeler[0][0]) == (ad == "hafiza"), dosya
        assert _cozumle(cikti, dosya, urun) == (cikti / SAYFA_DOSYALARI[("hafiza", dil)]).resolve()
        assert _cozumle(cikti, dosya, dil_bag) == (cikti / SAYFA_DOSYALARI[(ad, diger)]).resolve(), dosya
        assert kur.startswith("#") and f'id="{kur[1:]}"' in html, dosya   # each page has its own setup part
        assert _cozumle(cikti, dosya, re.search(r'href="([^"]+)"', logo).group(1)) == (cikti / SAYFA_DOSYALARI[("ana", dil)]).resolve()
        # the wordmark is inline SVG derived from the logo's text group, not Council Halka text
        assert '<svg focusable="false" viewBox="' in logo and 'role="img" aria-label="COUNCIL"' in logo
        assert 'data-kur="yazi"' in logo and 'data-metin="COUNCIL"' in logo and logo.count("<path") == 7
        assert 'data-kur="kor"' not in logo and "<mask" not in logo
        assert ("s-ust--dolu" in ust) == (ad == "hafiza"), dosya   # the bar is filled from the start where text scrolls under it


def test_wordmark_derived_from_logo_source():
    """build.yazi_svg() keeps the source group verbatim (transform, glyph paths) and only crops the view box."""
    kaynak = (KOK / "brand" / "logo" / "council-logo-kur.html").read_text(encoding="utf-8")
    grup = re.search(r'<g data-kur="yazi".*?</g>', kaynak, re.S).group(0)
    svg = build.yazi_svg("COUNCIL")
    assert grup in svg
    x, y, g, y2 = (float(v) for v in re.search(r'viewBox="([\d.]+) ([\d.]+) ([\d.]+) ([\d.]+)"', svg).groups())
    assert 1100 < g < 1400 and 150 < y2 < 250 and 0 < x < 600 and 0 < y < 200   # letters only, not the 1762x400 logo


def test_shell_header_and_footer(cikti):
    for (ad, dil), dosya in KABUKLU.items():
        html = _oku(cikti, dosya)
        assert html.count("data-yazi-kur") >= 2 or ad == "ana", dosya   # header wordmark + page heading
        assert re.search(rf'<html lang="{dil}" data-theme="dark">', html), dosya   # the whole site is one night sky
        (altlik,) = re.findall(r'<footer class="s-alt">(.*?)</footer>', html, re.S)
        assert '<a href="https://github.com/musalkeremlboz/council" rel="external" lang="en">GitHub</a>' in altlik, dosya
        alt = "© 2026 COUNCIL · MIT lisansı" if dil == "tr" else "© 2026 COUNCIL · MIT license"
        assert alt in altlik and html.count(alt) == 1, dosya
        assert re.search(r'<meta name="description" content="[^"]{40,}">', html), dosya
        assert re.search(r"<title>[^<]+</title>", html), dosya
        for og in ("title", "description", "url", "image", "locale"):
            assert re.search(rf'<meta property="og:{og}" content="[^"]+">', html), (dosya, og)
        assert re.search(r'<link rel="preload" href="(?:\.\./)*varlik/[0-9a-f]{10}/glifler\.json" as="fetch" crossorigin>', html)
        assert '<main id="icerik"' in html and 'href="#icerik"' in html
        if ad == "hafiza":
            assert re.search(r'<a href="[^"]+" aria-current="page">' + ("Hafıza" if dil == "tr" else "Memory"), html)


# Home page: the ASCII orbit (six scenes over one canvas, then the plain part)

ANA = {"en": "en/index.html"}   # the orbit, in the --yorunge build; the published home pages have their own tests below
SLOGAN = {"tr": "Tek hafıza, her yardımcı.", "en": "One memory, every agent."}
KUR_CUMLESI = {
    "tr": "Şu yönergeyi oku ve COUNCIL'i kur:\nhttps://raw.githubusercontent.com/musalkeremlboz/council/main/INSTALL.md",
    "en": "Read these instructions and set up COUNCIL:\nhttps://raw.githubusercontent.com/musalkeremlboz/council/main/INSTALL.md",
}
SAHNELER = ["giris", "sabah", "aksam", "gokyuzu", "sonme", "kurulum"]
SAHNE_METIN = json.loads((KOK / "brand" / "js" / "metin.json").read_text(encoding="utf-8"))
YARDIMCILAR = json.loads((KOK / "site" / "veri" / "yardimcilar.json").read_text(encoding="utf-8"))


def _bolum(html: str, acilis: str) -> str:
    """The element that starts with `acilis` (an opening tag prefix) up to its matching </section>."""
    bas = html.index(acilis)
    derinlik = 0
    for m in re.finditer(r"<(/?)section\b", html[bas:]):
        derinlik += -1 if m.group(1) else 1
        if derinlik == 0:
            return html[bas:html.index(">", bas + m.end()) + 1]
    raise AssertionError(f"{acilis} is not closed")


def _duz(html: str) -> str:
    """Text of a fragment with tags dropped and whitespace folded."""
    return " ".join(html_lib.unescape(re.sub(r"<[^>]+>", " ", html)).split())


@pytest.mark.parametrize("dil", build.DILLER)
def test_home_page(cikti, dil):
    dosya = SAYFA_DOSYALARI["ana", dil]
    html, kok = _oku(cikti, dosya), (cikti / dosya).parent
    (varlik,) = (cikti / "varlik").iterdir()
    adresler = re.findall(r"""<(?:link|script|a|img)\b[^>]*?\b(?:href|src)=["']((?:\.\./)?varlik/[^"']+)["']""", html)
    assert {(kok / a).resolve() for a in adresler} == {(varlik / "ana" / ad).resolve() for ad in build.ANA_ORTAK}
    assert all((varlik / "ana" / ad).is_file() for ad in build.ANA_ORTAK)
    # the web server hands only /varlik/ and the page addresses to the site, so nothing may be asked for next to the page
    kopru = (varlik / "ana" / "kopru.js").read_text(encoding="utf-8")
    assert re.findall(r"fetch\((.*?)\)", kopru) == ["new URL(D.currentScript.dataset.program||'site.wasm',D.currentScript.src"]
    program = build.ANA_SAYFA[dil][1]
    assert re.findall(r"data-program='([^']+)'", html) == ([] if program == "site.wasm" else [program])
    assert (varlik / "ana" / program).read_bytes() == (build.ANA / program).read_bytes()
    assert html.count("<h1") == 1 and "main/INSTALL.md" in html and "main/install.sh" in html
    for og in ("title", "description", "url", "image", "locale"):
        assert re.search(rf'<meta property="og:{og}" content="[^"]+">', html), og
    diger = next(d for d in build.DILLER if d != dil)
    (bag,) = re.findall(rf"<a href='([^']+)' hreflang='{diger}' lang='{diger}'>", html)
    assert _cozumle(cikti, dosya, bag) == (cikti / SAYFA_DOSYALARI["ana", diger]).resolve()
    for parca in re.findall(r"""<a\b[^>]*?href=["']#([^"']+)["']""", html):
        assert re.search(rf"""\bid=["']{re.escape(parca)}["']""", html), parca


def test_english_home_has_no_turkish_letters(cikti):
    okur = _Metin()
    okur.feed(_oku(cikti, "en/index.html"))
    metin = " ".join(okur.parcalar)
    assert "say it once" in metin and re.findall(r"[ğışİĞŞüöçÜÖÇ]", metin) == []


def test_english_is_a_full_translation_of_the_turkish_source(tmp_path):
    """Every Turkish text has its English pair (site/ana/kaynak/ingilizce.py); a changed text without one stops here."""
    _yukle("ana_ingilizce", build.ANA / "kaynak" / "ingilizce.py").main(build.ANA / "kaynak", tmp_path)
    assert "say it once" in (tmp_path / "sayfa" / "main.blood").read_text(encoding="utf-8")


def test_home_scenes_then_the_plain_part(yorunge):
    for dosya in ANA.values():
        html = _oku(yorunge, dosya)
        assert re.findall(r'<section class="sahne sahne--\w+" id="([^"]+)"', html) == SAHNELER, dosya
        assert re.findall(r'<section id="([^"]+)" aria-labelledby', html) == ["komut", "yardimcilar", "yol-haritasi"], dosya
        assert html.index('id="kurulum"') < html.index('class="ayrinti"') < html.index('id="komut"'), dosya
        assert html.count("<h1") == 1 and html.count("<canvas") == 1, dosya
        assert '<canvas id="uzay" data-denetim-sahne aria-hidden="true">' in html, dosya


def test_home_reads_without_js(yorunge):
    """Every scene's words are in the page: the default example fills the conversations. What only the script can work
    (the form, the note reader, the star switch) starts hidden, so nothing dead is on the page without it."""
    for dil, dosya in ANA.items():
        html, a = _oku(yorunge, dosya), build.metin_yukle()[dil]["ana"]
        assert _duz(re.search(r"<h1\b.*?</h1>", html, re.S).group(0)) == build.metin_yukle()[dil]["sayfalar"]["ana"]["h1"]
        ornek = a["ornekler"][0]
        for kimlik, metin in {"q1": ornek["q1"], "a1": ornek["a1"], "n1": ornek["m"], "q2": ornek["q2"], "a2": ornek["a2"],
                              "soz-baslik": a["sonme"]["acik"]["baslik"], "kur-cumlesi": KUR_CUMLESI[dil]}.items():
            (yazi,) = re.findall(rf'<(?:span|h2|p)\b[^>]*\bid="{kimlik}"[^>]*>([^<]*)<', html)
            assert html_lib.unescape(yazi) == metin, (dosya, kimlik)
        for kimlik in ("soyle", "gun", "oku", "sondur", "kare"):
            assert re.search(rf'<\w+\b[^>]*\bid="{kimlik}"[^>]* hidden>', html), (dosya, kimlik)


def test_script_texts_are_in_the_page(yorunge):
    """yorunge.js holds no words of its own: it reads them from #yorunge-metin."""
    for dil, dosya in ANA.items():
        (blok,) = re.findall(r'<script type="application/json" id="yorunge-metin">(.*?)</script>', _oku(yorunge, dosya), re.S)
        veri, a = json.loads(blok), build.metin_yukle()[dil]["ana"]
        assert veri == {k: a[k] for k in ("ornekler", "ozel", "notlar", "gokyuzu", "sonme")}, dosya
        assert len(veri["ornekler"]) == 3 and len(veri["notlar"]) == 4   # yorunge.js YER has seven places
    betik = (KOK / "site" / "sablon" / "yorunge.js").read_text(encoding="utf-8")
    kod = re.sub(r"/\*.*?\*/|(?<!:)//[^\n]*", "", betik, flags=re.S)
    assert re.findall(r"[\"'`][^\"'`\n]*[ğışİĞŞüöçÜÖÇ][^\"'`\n]*[\"'`]", kod.replace('"aş@"', "")) == []


def test_install_sentence_and_commands(yorunge):
    for dil, dosya in ANA.items():
        html = _oku(yorunge, dosya)
        dugmeler = dict(re.findall(r'<button class="(?:dg|in)" type="button" data-kopyala="([^"]+)"([^>]*)>', html))
        assert dugmeler.keys() == {"kur-cumlesi", "kur-unix", "kur-windows"}, dosya
        for hedef, oz in dugmeler.items():
            assert " hidden" in oz and re.search(r'data-tamam="[^"]+"', oz) and re.search(r'data-hata="[^"]+"', oz), (dosya, hedef)
        kodlar = dict(re.findall(r'<pre><code id="(kur-[a-z]+)">(.*?)</code></pre>', html, re.S))
        assert html_lib.unescape(kodlar["kur-unix"]) == build.KUR_UNIX
        assert html_lib.unescape(kodlar["kur-windows"]) == build.KUR_WINDOWS
        komut = _bolum(html, '<section id="komut"')
        (belge,) = re.findall(r'href="https://github\.com/musalkeremlboz/council/blob/main/([^"#]+)#([^"]+)"', komut)
        assert f'<a id="{belge[1]}"></a>' in (KOK / belge[0]).read_text(encoding="utf-8"), belge   # the server guide's anchor exists


def test_version_line_from_pyproject(yorunge):
    for dil, dosya in ANA.items():
        assert {"tr": f"Bugün: sürüm {build.surum()}", "en": f"Today: version {build.surum()}"}[dil] in _oku(yorunge, dosya)


def test_roadmap_rows_come_from_the_feature_list(yorunge):
    for dil, dosya in ANA.items():
        bolum = _bolum(_oku(yorunge, dosya), '<section id="yol-haritasi"')
        oz = build.ozellikler(dil)
        satirlar = re.findall(r'<li data-i="(\d)" data-n="(\d)"><span class="im" aria-hidden="true">([^<]+)</span><h3>([^<]+)</h3>'
                              r'<span class="durum" data-durum="(\w+)">([^<]+)</span><p>([^<]+)</p></li>', bolum)
        durum = SAHNE_METIN[dil]["kurulTuru"]["durum"]
        assert [(i, n) for i, n, *_ in satirlar] == [("0", "1"), ("1", "1"), ("2", "1"), ("3", "3")], dosya   # three named, three unnamed in one row
        for (i, _, im, ad, kod, yazi, _) in satirlar:
            o = oz[int(i)]
            assert kod == o["durum"] and html_lib.unescape(yazi) == durum[kod] and im == build.IMLER[kod], (dosya, i)
            assert html_lib.unescape(ad) == (o["ad"] or {"tr": "Üç özellik", "en": "Three features"}[dil]), (dosya, i)


def test_assistant_rows_come_from_the_data_file(yorunge):
    icerik = _icerik()
    for dil, dosya in ANA.items():
        html = _oku(yorunge, dosya)
        bloklar = ARAC_BLOK.findall(html)
        assert len(bloklar) == 1 and html.count("<!-- yardimcilar:bas -->") == 1, dosya
        assert icerik.arac_adlari_bul(ARAC_BLOK.sub("", html)) == [], dosya   # tool names only inside the block
        assert {"claude", "hermes", "antigravity", "codex", "gemini"} <= set(icerik.arac_adlari_bul(bloklar[0])), dosya
        satirlar = re.findall(r"<li\b.*?</li>", bloklar[0], re.S)
        assert len(satirlar) == len(YARDIMCILAR), dosya
        rozet = build.metin_yukle()[dil]["ana"]["yardimcilar"]["durum"]
        for satir, o in zip(satirlar, YARDIMCILAR, strict=True):
            ad = o["ad"] if isinstance(o["ad"], str) else o["ad"][dil]
            assert html_lib.escape(ad, quote=True) in satir and html_lib.escape(o["destek"][dil], quote=True) in satir
            durum = o["durum"].replace("ı", "i")
            assert f'data-durum="{durum}">{rozet[durum]}</span>' in satir


def test_old_home_is_gone():
    for dil in build.DILLER:
        m = build.metin_yukle()[dil]
        assert "kurul" not in m, dil
        assert all(set(u) == {"ad"} for u in m["urunler"].values()), dil
        assert set(m["ana"]) == {"surum", "giris", "sabah", "aksam", "gokyuzu", "sonme", "kurulum", "ornekler", "ozel", "notlar",
                                 "komut", "yardimcilar", "yol", "devam"}, dil
    assert not list((KOK / "site" / "sablon").glob("masa.*"))


class _Metin(HTMLParser):
    """Visible text and accessible names of a page, outside lang="tr" elements and <script>/<style>."""

    BOS = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr",
           "path", "rect", "circle", "line", "image"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.yigin, self.parcalar = [], []

    def _atla(self) -> bool:
        return any(self.yigin)

    def handle_starttag(self, etiket, oznitelik):
        oz = dict(oznitelik)
        atla = self._atla() or oz.get("lang") == "tr" or etiket in ("script", "style")
        if not atla:
            self.parcalar += [oz[k] for k in ("aria-label", "alt", "title") if oz.get(k)]
        if etiket not in self.BOS:
            self.yigin.append(atla)

    def handle_startendtag(self, etiket, oznitelik):
        if not self._atla():
            oz = dict(oznitelik)
            self.parcalar += [oz[k] for k in ("aria-label", "alt", "title") if oz.get(k)]

    def handle_endtag(self, etiket):
        if etiket not in self.BOS and self.yigin:
            self.yigin.pop()

    def handle_data(self, veri):
        if not self._atla():
            self.parcalar.append(veri)


def test_en_home_has_no_turkish_letters(yorunge):
    okur = _Metin()
    okur.feed(_oku(yorunge, ANA["en"]))
    metin = " ".join(" ".join(okur.parcalar).split())
    assert build.metin_yukle()["en"]["sayfalar"]["ana"]["h1"] in metin   # the parser sees the text
    metin += " " + json.dumps(build.metin_yukle()["en"]["ana"], ensure_ascii=False)   # and what the script puts on the page
    harf = r"[ğışİĞŞüöçÜÖÇ]"
    assert re.findall(harf, metin) == [], [w for w in metin.split() if re.search(harf, w)]
    assert build.metin_yukle()["en"]["site"]["slogan"] == SLOGAN["en"] and build.metin_yukle()["tr"]["site"]["slogan"] == SLOGAN["tr"]


def test_en_memory_has_no_turkish_letters(cikti):
    # Includes the helper table: every row's name must have an English form when it carries Turkish words.
    okur = _Metin()
    okur.feed(_oku(cikti, "en/memory/index.html"))
    metin = " ".join(okur.parcalar)
    assert "Memory" in metin
    harf = r"[ğışİĞŞüöçÜÖÇ]"
    assert re.findall(harf, metin) == [], [w for w in metin.split() if re.search(harf, w)]


def test_home_weight_budget(yorunge):
    """First load of the home page (HTML, CSS, JS, glyph subset, JSON; gzip; fonts and images excluded) <= 250 KB.
    The still frames are not part of it: only a browser without WebGL2 asks for them, and only its language's. Nor is what
    only the embedded pages (site/tus, site/widget) load."""
    (varlik,) = (yorunge / "varlik").iterdir()
    gomulu = {f"js/{p.relative_to(k).as_posix()}" for k in (build.TUS, build.WIDGET) for p in k.rglob("*.js")} | {f"css/{p.name}" for k in (build.TUS, build.WIDGET) for p in k.rglob("*.css")}
    boy = lambda b: len(gzip.compress(b, mtime=0))   # noqa: E731
    for dosya in ANA.values():
        yuk = [(yorunge / dosya).read_bytes()]
        yuk += [p.read_bytes() for p in sorted(varlik.rglob("*")) if p.suffix in (".css", ".js", ".json") and not p.name.startswith("kareler-") and p.relative_to(varlik).as_posix() not in gomulu]
        toplam = sum(map(boy, yuk))
        assert toplam <= 250 * 1024, (dosya, toplam)
    for dil in build.YORUNGE_DILLERI:
        assert boy((varlik / "js" / f"kareler-{dil}.js").read_bytes()) <= 60 * 1024, dil


@pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")
def test_site_js():
    r = subprocess.run(["node", "--test", str(KOK / "tests" / "js" / "site.test.mjs")],
                       capture_output=True, text=True, encoding="utf-8", timeout=120)
    assert r.returncode == 0, r.stdout + r.stderr


def test_unknown_placeholder_stops_build():
    assert build._doldur("Öteki {yolda} özellik", {"yolda": 4}) == "Öteki 4 özellik"
    with pytest.raises(SystemExit, match=r"\{yok\}"):
        build._doldur("{yok}", {"yolda": 4})


def test_site_does_not_reuse_brand_state_classes():
    # brand JS adds these at run time (s-kur/s-kurulum during the identity moment,
    # s-acik/s-etkin/...); a site class with the same name would pick up brand rules
    # and push site rules onto brand elements.
    durum = set()
    for js in (KOK / "brand" / "js").rglob("*.js"):
        for cagri in re.findall(r"classList\.(?:add|toggle|remove)\(([^)]*)\)", js.read_text(encoding="utf-8")):
            durum.update(re.findall(r'"(s-[a-z0-9_-]+)"', cagri))
    assert {"s-kur", "s-kurulum"} <= durum
    sablon = KOK / "site" / "sablon"
    for dosya in sorted(sablon.iterdir()):
        if dosya.suffix not in {".css", ".html", ".js"}:
            continue
        metin = dosya.read_text(encoding="utf-8")
        for ad in sorted(durum):
            assert not re.search(r"(?<![\w-])\.?" + re.escape(ad) + r"(?![\w-])", metin), f"{dosya.name}: {ad}"


# Hafıza product page (Task 6)

HAFIZA = {"tr": "hafiza/index.html", "en": "en/memory/index.html"}
BOLUM_IDLERI = {
    "tr": ["nasil-calisir", "kurulum", "ilk-bes-dakika", "hafizanin-ici", "olcumler", "neden-farkli", "yardimcilar", "sss",
           "belgeler"],
    "en": ["how-it-works", "setup", "first-five-minutes", "inside-the-memory", "measurements", "why-different",
           "supported-agents", "questions", "docs"],
}
ARAC_BLOK = re.compile(r"<!-- yardimcilar:bas -->(.*?)<!-- yardimcilar:son -->", re.S)


def _icerik():
    return _yukle("brand_icerik_t6", KOK / "brand" / "icerik.py")


def test_hafiza_section_order(cikti):
    for dil, dosya in HAFIZA.items():
        html = _oku(cikti, dosya)
        assert re.findall(r'<section id="([^"]+)"', html) == BOLUM_IDLERI[dil], dosya
        for k in BOLUM_IDLERI[dil]:
            assert f'aria-labelledby="{k}-b"' in html and f'<h2 id="{k}-b"' in html, (dosya, k)


def test_assistants_only_in_block(cikti):
    icerik = _icerik()
    veri = json.loads((KOK / "site" / "veri" / "yardimcilar.json").read_text(encoding="utf-8"))
    for dil, dosya in HAFIZA.items():
        html = _oku(cikti, dosya)
        bloklar = ARAC_BLOK.findall(html)
        assert len(bloklar) == 1 and bloklar[0].strip(), dosya
        assert html.count("<!-- yardimcilar:bas -->") == 1 and html.count("<!-- yardimcilar:son -->") == 1
        assert icerik.arac_adlari_bul(ARAC_BLOK.sub("", html)) == [], dosya
        assert {"claude", "hermes", "antigravity", "codex", "gemini"} <= set(icerik.arac_adlari_bul(bloklar[0])), dosya
        satirlar = re.findall(r"<tr>.*?</tr>", bloklar[0], re.S)[1:]   # the first row is the header
        assert len(satirlar) == len(veri), dosya
        for satir, o in zip(satirlar, veri, strict=True):
            ad = o["ad"] if isinstance(o["ad"], str) else o["ad"][dil]
            assert html_lib.escape(ad, quote=True) in satir and html_lib.escape(o["destek"][dil], quote=True) in satir
            assert f'data-durum="{o["durum"].replace("ı", "i")}"' in satir


def test_assistants_data_shape():
    veri = json.loads((KOK / "site" / "veri" / "yardimcilar.json").read_text(encoding="utf-8"))
    assert len(veri) == 10
    for o in veri:
        assert set(o) == {"ad", "destek", "durum", "logolar"} and set(o["destek"]) == {"tr", "en"}
        assert o["durum"] in ("tam", "kullanımda", "denenmedi")


def test_tool_count_copy(cikti):
    temel, ogrenme = build.arac_sayilari()
    beklenen = {"tr": f"{temel} temel araç + {ogrenme} kişisel gelişim aracı (denemede)",
                "en": f"{temel} core tools + {ogrenme} personal-development tools (in trial)"}
    for dil, dosya in HAFIZA.items():
        bolum = _bolum(_oku(cikti, dosya), '<section id="' + BOLUM_IDLERI[dil][4] + '"')
        assert beklenen[dil] in html_lib.unescape(bolum), dosya
        assert build.surum() in bolum, dosya


def test_hafiza_has_no_scene(cikti):
    for dosya in HAFIZA.values():
        html = _oku(cikti, dosya)
        assert not re.search(r'class="[^"]*\bs-(?:cs|tur)\b', html), dosya
        assert "data-denetim-sahne" not in html, dosya
        assert "data-bicim" not in html, dosya


def test_copy_buttons_are_not_kor(cikti):
    for dil, dosya in HAFIZA.items():
        html = _oku(cikti, dosya)
        assert "c-dugme--kor" not in html, dosya
        dugmeler = re.findall(r'<button type="button" class="in"([^>]*)>', html)
        assert len(dugmeler) == 3, dosya
        for oz in dugmeler:
            hedef = re.search(r'data-kopyala="([^"]+)"', oz).group(1)
            assert re.search(rf'<pre><code id="{hedef}">', html), (dosya, hedef)
            assert re.search(r'data-tamam="[^"]+"', oz) and re.search(r'data-hata="[^"]+"', oz) and " hidden" in oz


def test_install_ways_verbatim(cikti):
    yollar = {"kur-cumlesi": KUR_CUMLESI,
              "kur-unix": "curl -fsSL https://raw.githubusercontent.com/musalkeremlboz/council/main/install.sh | sh",
              "kur-windows": "irm https://raw.githubusercontent.com/musalkeremlboz/council/main/install.ps1 | iex"}
    for dil, dosya in HAFIZA.items():
        html = _oku(cikti, dosya)
        bolum = _bolum(html, f'<section id="{BOLUM_IDLERI[dil][1]}"')
        kodlar = dict(re.findall(r'<pre><code id="([^"]+)">(.*?)</code></pre>', bolum, re.S))
        for ad, beklenen in yollar.items():
            beklenen = beklenen[dil] if isinstance(beklenen, dict) else beklenen
            assert html_lib.unescape(kodlar[ad]) == beklenen, (dosya, ad)
        for secenek in ("--no-auto-update", "--no-import", "--from", "--port"):
            assert f"<code>{secenek}" in bolum, (dosya, secenek)


def test_hafiza_hero_emblem(cikti):
    for dil, dosya in HAFIZA.items():
        html = _oku(cikti, dosya)
        (emblem,) = re.findall(r'<div class="s-hf-amblem" data-yazi-kur>(<svg .*?</svg>)</div>', html, re.S)
        assert 'viewBox="0 0 400 400"' in emblem
        assert [r for r in re.findall(r'data-kur="([^"]+)"', emblem)] == ["isaret", "kor", "c", "isaret"]
        assert 'data-kur="yazi"' not in emblem and "data-metin" not in emblem
        kaynak = (KOK / "brand" / "logo" / "council-logo-kur.html").read_text(encoding="utf-8")
        for parca in re.findall(r'<(?:circle|path)[^>]*data-kur="(?:kor|c)"[^>]*/?>', kaynak):
            assert parca.replace("ust-kesik", "amblem-kesik") in emblem, parca   # derived from the logo fragment, not copied by hand
        ids = re.findall(r'\bid="([^"]+)"', html)
        assert len(ids) == len(set(ids)), [i for i in ids if ids.count(i) > 1]
        assert re.search(r'<h1 class="yazi-baslik-xl" data-yazi-kur data-glifler="[^"]+">' +
                         re.escape(build.metin_yukle()[dil]["sayfalar"]["hafiza"]["h1"]) + "</h1>", html), dosya
        assert html.index('class="s-hf-amblem"') < html.index("<h1")


def test_how_it_works_drawing(cikti):
    for dil, dosya in HAFIZA.items():
        bolum = _bolum(_oku(cikti, dosya), f'<section id="{BOLUM_IDLERI[dil][0]}"')
        (svg,) = re.findall(r'<svg class="s-akis".*?</svg>', bolum, re.S)
        assert svg.count("s-kor") == 1
        assert svg.count("Oturum" if dil == "tr" else "Session") == 3
        assert "currentColor" in svg
        assert not re.search(r"#[0-9a-fA-F]{3,8}\b|rgb\(|hsl\(|filter|<linearGradient|<radialGradient", svg)
        assert len(re.findall(r"<li\b", bolum)) == 3


def test_measurements_dated(cikti):
    from_readme = {"tr": ("4,8 ms", "44 sorunun %84'ü", "yaklaşık 70 MB", "Örnek küçüktür"),
                   "en": ("4.8 ms", "84% of 44 questions", "about 70 MB", "The sample is small")}
    for dil, dosya in HAFIZA.items():
        bolum = _bolum(_oku(cikti, dosya), f'<section id="{BOLUM_IDLERI[dil][4]}"')
        assert "2026-11-16" in bolum, dosya
        for parca in from_readme[dil]:
            assert html_lib.escape(parca, quote=True) in bolum or parca in bolum, (dosya, parca)
        assert len(re.findall(r"<tr>", bolum)) == 7, dosya   # header + six measurements


def test_hafiza_misc_sections(cikti):
    for dil, dosya in HAFIZA.items():
        html = _oku(cikti, dosya)
        ilk = _bolum(html, f'<section id="{BOLUM_IDLERI[dil][2]}"')
        assert len(re.findall(r"<li\b", ilk)) == 4, dosya
        ic = _bolum(html, f'<section id="{BOLUM_IDLERI[dil][3]}"')
        for ad in ("core.md", "rules.md", "threads.md", "sessions.md", "projects/", "knowledge/", "imported/", "log/"):
            assert ad in ic, (dosya, ad)
        sss = _bolum(html, f'<section id="{BOLUM_IDLERI[dil][7]}"')
        assert len(re.findall(r"<details>\s*<summary\b", sss)) >= 6, dosya
        belge = _bolum(html, f'<section id="{BOLUM_IDLERI[dil][8]}"')
        yollar = re.findall(r'href="(https://github\.com/musalkeremlboz/council/blob/main/[^"]+)"', belge)
        assert any(y.endswith("/INSTALL.md") for y in yollar) and any(y.endswith("docs/setup.md") for y in yollar), dosya
        assert len(re.findall(r"<li\b", _bolum(html, f'<section id="{BOLUM_IDLERI[dil][5]}"'))) == 6, dosya


def test_hafiza_tree_is_keyboard_scrollable(cikti):
    for dil, dosya in HAFIZA.items():
        html = _oku(cikti, dosya)
        etiket = build.metin_yukle()[dil]["hafiza"]["ic"]["agac_etiket"]
        m = re.search(r'<pre class="s-agac"([^>]*)>', html)
        assert m, dosya
        assert 'tabindex="0"' in m.group(1), dosya
        assert f'aria-label="{html_lib.escape(etiket, quote=True)}"' in m.group(1), dosya
    css = (KOK / "site" / "sablon" / "site.css").read_text(encoding="utf-8")
    assert re.search(r"\.s-agac:focus-visible\s*\{[^}]*outline:[^}]*var\(--", css)


def test_logos_sit_in_the_assistant_rows(yorunge):
    """No moving strip: each logo stands once, beside its assistant's name, on every page."""
    adlar = [ad for satir in YARDIMCILAR for ad in satir["logolar"]]
    assert len(set(adlar)) == len(adlar) == 10
    assert any(s["ad"] == "Dot" and s["logolar"] == ["Dot"] and s["durum"] == "kullanımda" for s in YARDIMCILAR)
    for dosya in (*ANA.values(), *HAFIZA.values()):
        html = _oku(yorunge, dosya)
        blok = ARAC_BLOK.findall(html)[0]
        assert blok.count('<img src="') == html.count("/logolar/") == 10, dosya
        assert blok.count('alt="" loading="lazy"') == 10, dosya   # decorative: the name is written beside it


def test_unknown_logo_stops_build():
    with pytest.raises(SystemExit, match="Yok.png yok"):
        build._logolar({"logolar": ["Yok"]}, "")
