"""COUNCIL promo site generator: site/metin + site/veri + brand/ → site/cikti/ (four pages, one hashed asset folder).

    python site/build.py [--cikti DIR]

Stdlib only. The output is reproducible (no dates, sorted walks) and committed.
"""
import argparse
import ast
import hashlib
import html
import importlib.util
import json
import re
import shutil
import sys
import tomllib
from pathlib import Path
from string import Template

KOK = Path(__file__).resolve().parent.parent
SITE = KOK / "site"
BRAND = KOK / "brand"
SABLON = SITE / "sablon"
METIN = SITE / "metin"
VERI = SITE / "veri"
GOLGE = SABLON / "golge"
ANA = SITE / "ana"               # the home pages: finished files printed by their own Blood source (ana/kaynak)
ANA_SAYFA = {"tr": ("index.html", "site.wasm"), "en": ("en.html", "site-en.wasm")}   # the page and the program behind it
ANA_ORTAK = ("stil.css", "yazi.css", "kopru.js", "simge.svg", "simge-telefon.png", "lisanslar.txt")
YORUNGE_DILLERI = ("en",)        # the ASCII orbit, the home page before this one: not on the site, built with --yorunge
WIDGET = SITE / "widget"
WIDGET_YOL = "hafiza/widget/"   # under a path the web server already hands to the site
TUS = SITE / "tus"
TUS_YOL = "hafiza/tus/"         # the button panels; they talk to /api/panel/ on the same origin
TEMALAR = ("karbon", "notion", "renkli", "kuzu", "piksel", "ascii")   # their looks, as in tus/tema.js
KARELER = VERI / "kareler"
CIKTI = SITE / "cikti"
SUNUCU = KOK / "council" / "server.py"
OZELLIKLER = BRAND / "js" / "ozellikler.json"
SAHNE_METIN = BRAND / "js" / "metin.json"
LOGO_KUR = BRAND / "logo" / "council-logo-kur.html"

SITE_URL = "https://council.systems"
DILLER = ("tr", "en")
SAYFALAR = {"ana": {"tr": "", "en": "en/"}, "hafiza": {"tr": "hafiza/", "en": "en/memory/"}}
GITHUB = "https://github.com/musalkeremlboz/council"
OGRENME_ARACLARI = ("council_rule", "council_skill", "council_skill_feedback", "council_unlearn", "council_librarian")
KARE_SAYISI = 8     # still frames per screen shape: night, day, morning, evening, sky, star, install, star put out
OZET_YER = "__ozet__"   # stands for the asset hash until the assets are copied
YARDIMCI_DURUMLARI = {"tam": "tam", "kullanımda": "kullanimda", "denenmedi": "denenmedi"}   # veri/yardimcilar.json -> data-durum, metin key
KUR_UNIX = "curl -fsSL https://raw.githubusercontent.com/musalkeremlboz/council/main/install.sh | sh"
KUR_WINDOWS = "irm https://raw.githubusercontent.com/musalkeremlboz/council/main/install.ps1 | iex"


def _brand_build():
    """brand/build.py by path (brand is not a package)."""
    spec = importlib.util.spec_from_file_location("brand_build", BRAND / "build.py")
    modul = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modul)
    return modul


def _json(yol: Path):
    return json.loads(yol.read_text(encoding="utf-8"))


def _anahtarlar(veri, on: str = "") -> set[str]:
    """Every nested key path of a text tree ("a.b.c"; list items by index)."""
    if isinstance(veri, dict):
        cocuklar = veri.items()
    elif isinstance(veri, list):
        cocuklar = ((str(i), v) for i, v in enumerate(veri))
    else:
        return set()
    out = set()
    for k, v in cocuklar:
        yol = f"{on}.{k}" if on else k
        out |= {yol} | _anahtarlar(v, yol)
    return out


def metin_yukle() -> dict[str, dict]:
    """site/metin/<dil>.json for every language; the key trees must match the first language's."""
    metin = {dil: _json(METIN / f"{dil}.json") for dil in DILLER}
    temel = _anahtarlar(metin[DILLER[0]])
    for dil in DILLER[1:]:
        kendi = _anahtarlar(metin[dil])
        for tur, fark in (("eksik", temel - kendi), ("fazla", kendi - temel)):
            if fark:
                raise SystemExit(f"metin: {dil} {tur} anahtar: {min(fark)}")
    return metin


def surum() -> str:
    return tomllib.loads((KOK / "pyproject.toml").read_text(encoding="utf-8"))["project"]["version"]


def _arac_mi(dekorator: ast.expr) -> bool:
    hedef = dekorator.func if isinstance(dekorator, ast.Call) else dekorator
    return (isinstance(hedef, ast.Attribute) and hedef.attr == "tool"
            and isinstance(hedef.value, ast.Name) and hedef.value.id == "mcp")


def arac_sayilari() -> tuple[int, int]:
    """(core, learning) tool counts from the @mcp.tool functions in council/server.py (read with ast, never imported)."""
    agac = ast.parse(SUNUCU.read_text(encoding="utf-8"))
    adlar = [d.name for d in ast.walk(agac)
             if isinstance(d, (ast.FunctionDef, ast.AsyncFunctionDef)) and any(map(_arac_mi, d.decorator_list))]
    for ad in OGRENME_ARACLARI:
        if ad not in adlar:
            raise SystemExit(f"arac_sayilari: {ad} {SUNUCU.name} içinde yok")
    return len(adlar) - len(OGRENME_ARACLARI), len(OGRENME_ARACLARI)


def ozellikler(dil: str, yol: Path = OZELLIKLER) -> list[dict]:
    """The six features as {"ad", "aciklama", "durum"} in one language; an unnamed feature has ad None."""
    out = []
    for o in _json(yol):
        ad, aciklama = o["ad"], o.get("aciklama")
        if ad is not None and dil != "tr":
            if dil not in o:
                raise SystemExit(f"ozellikler: {ad} için {dil} yok")
            ad, aciklama = o[dil]["ad"], o[dil]["aciklama"]
        out.append({"ad": ad, "aciklama": aciklama, "durum": o["durum"]})
    return out


def glif_altkumesi(sayfalar_html: list[str]) -> str:
    """The glyph subset (JSON text) for every [data-yazi-kur] text and logo word on the given pages."""
    bb = _brand_build()
    metinler = [m for h in sayfalar_html for m in bb.kurulan_metinler(h)]
    alt = bb.glif_altkumesi(_json(bb.GLIFLER), metinler)
    return json.dumps(alt, ensure_ascii=False, separators=(",", ":")) + "\n"


def _varliklar(yorunge: bool = False) -> list[tuple[str, Path]]:
    """(path under varlik/<ozet>/, source) for every copied asset; css/ and font/ stay siblings for ../font/ urls."""
    secim = [
        ("logolar", VERI / "logolar", ["*.png"]),
        ("css", BRAND / "css", ["*.css"]),
        ("font", BRAND / "font", ["*.woff2", "*.ttf", "OFL-*.txt"]),
        ("logo", BRAND / "logo", ["*.svg", "*.png"]),
        ("simge", BRAND / "simge", ["*.svg"]),
        ("js/sahne", BRAND / "js" / "sahne", ["ortak.js", "yazi-kur.js"]),   # the identity moment; the other scenes are not on the site
        ("js", BRAND / "js", ["denetim.js"]),
        ("css", SABLON, ["site.css", *(["yorunge.css"] if yorunge else [])]),
        ("js", SABLON, ["site.js", *(["yorunge*.js"] if yorunge else [])]),   # imported by site.js where the orbit's canvas is
        ("css", WIDGET, ["widget.css"]),                # the widget page only
        ("js", WIDGET, ["*.js"]),                        # it takes its parts from the button panels' sahne-kit.js
        ("css", TUS, ["*.css"]),                         # the button panels only
        ("resim", TUS / "resim", ["*.webp"]),            # the ink drawings on the covers; the small widgets show them too
        ("resim/tema", TUS / "resim" / "tema", ["*.webp"]),   # a small picture of each look, for the panel that chooses it
        ("js", TUS, ["*.js"]),                          # yolculuk.js is imported by tus.js for the habits only
        ("ana", ANA, [*ANA_ORTAK, *(program for _, program in ANA_SAYFA.values())]),   # the home pages only
        *(parca for ad in TEMALAR for parca in (        # what a look (tus/tema.js) brings with it
            ("css", TUS / ad, ["*.css"]), (f"js/{ad}", TUS / ad, ["*.js"]), ("font", TUS / ad / "font", ["*.woff2"]),
            (f"resim/{ad}", TUS / ad / "resim", ["*.webp", "*.svg"]), (f"resim/{ad}/ui", TUS / ad / "ui", ["*.svg"]))),
    ]
    out = []
    for hedef, kaynak, desenler in secim:
        for desen in desenler:
            for yol in sorted(kaynak.glob(desen)):
                if "kasa" not in yol.name:   # Kasa is archived and stays off the site
                    out.append((f"{hedef}/{yol.name}", yol))
    return out


def golgeler() -> str:
    """js/golgeler.js: the shader parts of sablon/golge/*.glsl ("//@ name" starts a part) without comments, as one object."""
    parcalar = {}
    for ad in ("ortak", "pisir", "sahne", "ascii"):
        kaynak = (GOLGE / f"{ad}.glsl").read_text(encoding="utf-8")
        for parca in re.split(r"^//@ ", kaynak, flags=re.M)[1:]:
            isim, govde = parca.split("\n", 1)
            satirlar = (s.strip() for s in re.sub(r"//[^\n]*", "", govde).split("\n"))
            parcalar[f"{ad[0]}.{isim.strip()}"] = "\n".join(s for s in satirlar if s)
    return f"export const GOLGE = {json.dumps(parcalar, ensure_ascii=False, indent=0)};\n"


def kareler(dil: str) -> str:
    """js/kareler-<dil>.js: the still frames (veri/kareler, written by site/kare.py), loaded only where WebGL2 is missing."""
    veri = {yon: [yol.read_text(encoding="utf-8") for yol in sorted(KARELER.glob(f"{dil}-{yon}-*.txt"))] for yon in ("yatay", "dikey")}
    if {len(v) for v in veri.values()} != {KARE_SAYISI}:
        raise SystemExit(f"kareler: {dil} için {KARE_SAYISI} yatay ve {KARE_SAYISI} dikey kare olmalı (python site/kare.py)")
    return f"export const KARELER = {json.dumps(veri, ensure_ascii=False)};\n"


def _bayt(yol: Path) -> bytes:
    """File bytes; text files with LF line ends, so a CRLF checkout builds the same site."""
    veri = yol.read_bytes()
    return veri if yol.suffix in (".woff2", ".ttf", ".png", ".webp", ".wasm") else veri.replace(b"\r\n", b"\n")


def varlik_kopyala(hedef: Path, glifler: str, yorunge: bool = False) -> str:
    """Copy the assets and the glyph subset into hedef/varlik/<ozet>/ (old varlik/* removed first); returns <ozet>."""
    dosyalar = {ad: _bayt(yol) for ad, yol in _varliklar(yorunge)}
    dosyalar["glifler.json"] = glifler.encode("utf-8")
    if yorunge:
        dosyalar["js/golgeler.js"] = golgeler().encode("utf-8")
        dosyalar |= {f"js/kareler-{dil}.js": kareler(dil).encode("utf-8") for dil in YORUNGE_DILLERI}
    ozet = hashlib.sha256()
    for ad in sorted(dosyalar):
        ozet.update(f"{ad}\0{len(dosyalar[ad])}\0".encode("utf-8"))
        ozet.update(dosyalar[ad])
    ozet = ozet.hexdigest()[:10]
    varlik = hedef / "varlik"
    if varlik.exists():
        for eski in sorted(varlik.iterdir()):
            shutil.rmtree(eski) if eski.is_dir() else eski.unlink()
    for ad in sorted(dosyalar):
        yol = varlik / ozet / ad
        yol.parent.mkdir(parents=True, exist_ok=True)
        yol.write_bytes(dosyalar[ad])
    return ozet


def _e(metin: str) -> str:
    return html.escape(metin, quote=True)


def _kok(yol: str) -> str:
    """Relative prefix from a page folder ("", "en/", "en/memory/") back to the site root."""
    return "../" * yol.count("/")


def _bag(kimden: str, kime: str) -> str:
    return _kok(kimden) + kime or "./"


def _cizgi_sinirlari(d: str) -> tuple[float, float, float, float]:
    """(x0, y0, x1, y1) of the points in an absolute M/L/H/V/Q/Z path (control points included)."""
    xs, ys, komut, sayilar = [], [], "", []
    for t in re.findall(r"[A-Za-z]|-?\d+(?:\.\d+)?", d):
        if t.isalpha():
            if t not in "MLHVQZ":
                raise SystemExit(f"yazi_svg: desteklenmeyen yol komutu {t}")
            komut, sayilar = t, []
            continue
        sayilar.append(float(t))
        if komut in "MLQ" and len(sayilar) == 2:
            xs.append(sayilar[0]); ys.append(sayilar[1]); sayilar = []
        elif komut == "H":
            xs.append(sayilar[0]); sayilar = []
        elif komut == "V":
            ys.append(sayilar[0]); sayilar = []
    return min(xs), min(ys), max(xs), max(ys)


def yazi_svg(ad: str) -> str:
    """The header wordmark: the logo's text group (data-kur="yazi") from brand/logo/council-logo-kur.html as its own
    inline SVG. The mark is dropped (amblem_svg() does the opposite) and the view box shrinks to the letters, measured
    from the group's transform and glyph paths. Letters are outlines, so the 24 px floor of Council Halka text does not
    apply; the identity moment can still build them (the group keeps data-metin and data-ara)."""
    bulunan = re.search(r'<g data-kur="yazi"[^>]*transform="translate\(([\d.]+) ([\d.]+)\) scale\(([\d.]+) -([\d.]+)\)".*?</g>',
                        LOGO_KUR.read_text(encoding="utf-8"), re.S)
    if not bulunan:
        raise SystemExit(f"yazi_svg: {LOGO_KUR.name} içinde logo yazısı grubu bulunamadı")
    tx, ty, sx, sy = (float(v) for v in bulunan.groups())
    kutular = []
    for g in re.finditer(r'<path transform="translate\(([\d.]+) 0\)" d="([^"]+)"', bulunan.group(0)):
        x0, y0, x1, y1 = _cizgi_sinirlari(g.group(2))
        kutular.append((float(g.group(1)) + x0, y0, float(g.group(1)) + x1, y1))
    if not kutular:
        raise SystemExit(f"yazi_svg: {LOGO_KUR.name} içinde harf yolu yok")
    sol, alt, sag, ust = (min(k[0] for k in kutular), min(k[1] for k in kutular),
                          max(k[2] for k in kutular), max(k[3] for k in kutular))
    kutu = [tx + sx * sol, ty - sy * ust, sx * (sag - sol), sy * (ust - alt)]
    return (f'<svg focusable="false" viewBox="{" ".join(f"{v:.1f}" for v in kutu)}" role="img" aria-label="{_e(ad)}">'
            f'{bulunan.group(0)}</svg>')


def ust_yap(ad: str, dil: str, m: dict, ozet: str) -> str:
    """The header of every page: the wordmark linking home on the left; the products (veri/urunler.json), the same page
    in the other language and the way to the setup on the right."""
    yol = SAYFALAR[ad][dil]
    diger = next(d for d in DILLER if d != dil)
    s = m["site"]
    urunler = "".join(
        f'<a href="{_bag(yol, SAYFALAR[u["sayfa"]][dil])}"{" aria-current=\"page\"" if u["sayfa"] == ad else ""}>'
        f'{_e(m["urunler"][u["anahtar"]]["ad"])}</a>' for u in _json(VERI / "urunler.json"))
    kurulum = "kurulum" if ad == "ana" else m["hafiza"]["kurulum"]["id"]
    dolu = "" if ad == "ana" else " s-ust--dolu"   # on the home page yorunge.js fills the bar where it is needed
    return (f'<header class="s-ust{dolu}">\n'
            f'  <a class="s-logo" href="{_bag(yol, SAYFALAR["ana"][dil])}" data-yazi-kur data-denetim-logo '
            f'data-glifler="{kok_varlik(yol, ozet)}glifler.json">{yazi_svg(s["ad"])}</a>\n'
            f'  <nav class="s-gez" aria-label="{_e(s["gezinme"]["etiket"])}">{urunler}'
            f'<a href="{_bag(yol, SAYFALAR[ad][diger])}" hreflang="{diger}" lang="{diger}">{_e(s["digerDil"])}</a>'
            f'<a class="s-kur-bag" href="#{kurulum}">{_e(s["gezinme"]["kur"])}</a></nav>\n'
            f'</header>')


def kok_varlik(yol: str, ozet: str) -> str:
    return f"{_kok(yol)}varlik/{ozet}/"


def sayfa_yaz(ad: str, dil: str, govde: str, m: dict, ozet: str, once: str = "") -> str:
    """Fill sablon/sayfa.html for page `ad` in language `dil`. m: that language's texts (metin_yukle()[dil]).
    once: markup between the header and <main> (the home page's canvas). Every page is dark: the site is one night sky."""
    yol = SAYFALAR[ad][dil]
    diger = next(d for d in DILLER if d != dil)
    varlik = kok_varlik(yol, ozet)
    s = m["site"]
    alternatifler = "\n".join(
        f'<link rel="alternate" hreflang="{d}" href="{SITE_URL}/{SAYFALAR[ad][d]}">' for d in DILLER
    ) + f'\n<link rel="alternate" hreflang="x-default" href="{SITE_URL}/{SAYFALAR[ad][DILLER[0]]}">'
    github = f'<a href="{GITHUB}" rel="external" lang="en">{_e(s["gezinme"]["github"])}</a>'
    dil_bag = f'<a href="{_bag(yol, SAYFALAR[ad][diger])}" hreflang="{diger}" lang="{diger}">{_e(s["digerDil"])}</a>'
    alt = (f'<footer class="s-alt">\n  <div class="s-alt__ic">\n'
           f'    <nav class="s-gez" aria-label="{_e(s["altbilgi"]["etiket"])}">{github}{dil_bag}</nav>\n'
           f'    <p class="s-alt__lisans">{_e(s["altbilgi"]["lisans"])}</p>\n  </div>\n</footer>\n')
    sayfa = m["sayfalar"][ad]
    return Template((SABLON / "sayfa.html").read_text(encoding="utf-8")).substitute(
        lang=dil,
        baslik=_e(sayfa["baslik"]),
        aciklama=_e(sayfa["aciklama"]),
        kanonik=f"{SITE_URL}/{yol}",
        alternatifler=alternatifler,
        og_gorsel=f"{SITE_URL}/paylas-{dil}.png",
        og_yerel=_e(s["ogYerel"]),
        varlik=varlik,
        stiller=f'<link rel="stylesheet" href="{varlik}css/yorunge.css">\n' if ad == "ana" else "",
        atla=_e(s["atla"]),
        ust=ust_yap(ad, dil, m, ozet),
        once=once,
        ana_sinif="s-ana" if ad == "ana" else "s-sayfa",
        govde=govde,
        alt=alt,
    )


def ana_sayfa(dil: str, m: dict, ozet: str) -> str:
    """The home page in `dil`: its page in ana/ with the files taken from varlik/<ozet>/ana/ and the head lines every page has."""
    ad, yol = ANA_SAYFA[dil][0], SAYFALAR["ana"][dil]
    sayfa = (ANA / ad).read_text(encoding="utf-8")
    for dosya in ANA_ORTAK:
        sayfa, n = re.subn(rf"""(\b(?:href|src)=)["']{re.escape(dosya)}["']""", rf'\1"{kok_varlik(yol, ozet)}ana/{dosya}"', sayfa)
        if n != 1:
            raise SystemExit(f"ana/{ad}: {dosya} bir kez geçmeli, {n} kez geçiyor")
    (aciklama,) = re.findall(r'<meta name="description" content="([^"]+)">', sayfa)
    baslik = f"COUNCIL · {_e(m['site']['slogan'])}"
    bas = [f'<link rel="canonical" href="{SITE_URL}/{yol}">',
           *(f'<link rel="alternate" hreflang="{d}" href="{SITE_URL}/{SAYFALAR["ana"][d]}">' for d in DILLER),
           f'<link rel="alternate" hreflang="x-default" href="{SITE_URL}/">',
           '<meta property="og:type" content="website">', '<meta property="og:site_name" content="COUNCIL">',
           f'<meta property="og:title" content="{baslik}">', f'<meta property="og:description" content="{aciklama}">',
           f'<meta property="og:url" content="{SITE_URL}/{yol}">', f'<meta property="og:image" content="{SITE_URL}/paylas-{dil}.png">',
           f'<meta property="og:locale" content="{_e(m["site"]["ogYerel"])}">']
    for eski, yeni in (("<title>COUNCIL</title>", f"<title>{baslik}</title>"), ("</head>", "\n".join(["", *bas, "</head>"]))):
        if sayfa.count(eski) != 1:
            raise SystemExit(f"ana/{ad}: {eski} bir kez geçmeli")
        sayfa = sayfa.replace(eski, yeni)
    return sayfa


def _doldur(metin: str, degerler: dict) -> str:
    """Fill {ad} placeholders; an unknown one stops the build."""
    def koy(e):
        if e.group(1) not in degerler:
            raise SystemExit(f"metin: bilinmeyen yer tutucu {{{e.group(1)}}}: {metin!r}")
        return str(degerler[e.group(1)])
    return re.sub(r"\{(\w+)\}", koy, metin)


IMLER = {"tamam": "[x]", "denemede": "[~]", "yolda": "[ ]"}   # roadmap marks, as in a plain text to-do list


def yol_haritasi(dil: str, m: dict) -> list[str]:
    """Roadmap rows. Named features (brand/js/ozellikler.json) get a row of their own, a run of unnamed ones one row
    ("Three features"); statuses and names come from the feature list."""
    y, durumlar = m["ana"]["yol"], _json(SAHNE_METIN)[dil]["kurulTuru"]["durum"]
    oz = ozellikler(dil)
    cumleler = iter(y["cumleler"])
    satirlar, i = [], 0
    while i < len(oz):
        n = 1
        if oz[i]["ad"] is None:
            while i + n < len(oz) and oz[i + n]["ad"] is None and oz[i + n]["durum"] == oz[i]["durum"]:
                n += 1
            ad, cumle = _doldur(y["yolda"]["baslik"], {"sayi": y["sayilar"][n]}), y["yolda"]["cumle"]
        else:
            ad, cumle = oz[i]["ad"], next(cumleler, oz[i]["aciklama"])
        durum = oz[i]["durum"]
        satirlar.append(f'    <li data-i="{i}" data-n="{n}"><span class="im" aria-hidden="true">{IMLER[durum]}</span><h3>{_e(ad)}</h3>'
                        f'<span class="durum" data-durum="{durum}">{_e(durumlar[durum])}</span><p>{_e(cumle)}</p></li>')
        i += n
    return satirlar


def ana_once() -> str:
    """Home page markup before <main>: the canvas of the orbit and the still frame that replaces it without WebGL2."""
    return ('<canvas id="uzay" data-denetim-sahne aria-hidden="true"></canvas>\n'
            '<pre id="kare" aria-hidden="true" hidden></pre>\n')


def betik_metni(m: dict) -> str:
    """The texts yorunge.js puts on the page (the examples, the notes, the button words) as JSON for a <script> block."""
    a = m["ana"]
    veri = {"ornekler": a["ornekler"], "ozel": a["ozel"], "notlar": a["notlar"], "gokyuzu": a["gokyuzu"], "sonme": a["sonme"]}
    return json.dumps(veri, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")


def _logolar(satir: dict, varlik: str) -> str:
    """The logo image(s) of one assistant row (veri/logolar/<name without spaces and "CLI">.png); decorative, the name follows."""
    out = []
    for ad in satir["logolar"]:
        dosya = ad.removesuffix(" CLI").replace(" ", "")
        if not (VERI / "logolar" / f"{dosya}.png").is_file():
            raise SystemExit(f"yardimcilar: {dosya}.png yok")
        out.append(f'<img src="{varlik}logolar/{dosya}.png" width="24" height="24" alt="" loading="lazy">')
    return f'<span class="s-logolar">{"".join(out)}</span>'


def ana_govde(dil: str, m: dict, ozet: str) -> str:
    """Home body (sablon/ana.html): the six scenes of the orbit, then the plain part (commands, assistants, roadmap)."""
    yol = SAYFALAR["ana"][dil]
    varlik = kok_varlik(yol, ozet)
    a = m["ana"]
    duz = {f"{bolum}_{re.sub(r'([A-Z])', r'_\1', anahtar).lower()}": _e(deger)
           for bolum in ("giris", "sabah", "aksam", "gokyuzu", "kurulum", "komut") for anahtar, deger in a[bolum].items()}
    duz |= {f"sonme_{k}": _e(v) for k, v in a["sonme"]["acik"].items()}
    duz |= {f"ornek_{k}": _e(v) for k, v in a["ornekler"][0].items()}
    rozet = a["yardimcilar"]["durum"]
    yardimcilar_satirlari = "\n".join(
        f'    <li>{_logolar(o, varlik)}<h3>{_e(o["ad"])}</h3>'
        f'<span class="durum" data-durum="{o["durum"]}">{_e(rozet[o["durum"]])}</span><p>{_e(o["destek"])}</p></li>' for o in yardimcilar(dil))
    return Template((SABLON / "ana.html").read_text(encoding="utf-8")).substitute(
        duz,
        h1=_e(m["sayfalar"]["ana"]["h1"]),
        kur_unix=_e(KUR_UNIX), kur_windows=_e(KUR_WINDOWS), telefon_bag=f'{GITHUB}/blob/main/{_e(a["komut"]["telefonYol"])}',
        yardimcilar_baslik=_e(a["yardimcilar"]["baslik"]), yardimcilar_satirlari=yardimcilar_satirlari,
        yol_baslik=_e(a["yol"]["baslik"]), yol_onu=_e(a["yol"]["onu"]), yol_satirlari="\n".join(yol_haritasi(dil, m)),
        surum=_e(_doldur(a["surum"], {"surum": surum()})),
        hafiza_bag=_bag(yol, SAYFALAR["hafiza"][dil]), devam=_e(a["devam"]),
        betik_metni=betik_metni(m),
    ).rstrip("\n")


def _kod(metin: str) -> str:
    """Escaped text with `code` spans (backticks in the texts) as <code>."""
    return re.sub(r"`([^`]+)`", r"<code>\1</code>", _e(metin))


def amblem_svg() -> str:
    """The Hafıza hero emblem (circle, C, wave; no wordmark) derived from brand/logo/council-logo-kur.html:
    the wordmark group is dropped, the view box shrinks to the emblem and the mask id is renamed (the header logo
    carries the same fragment, and an id must be unique in a page). Decorative: the h1 beside it names the page."""
    svg, adet = re.subn(r'<g data-kur="yazi".*?</g>', "", LOGO_KUR.read_text(encoding="utf-8").strip(), flags=re.S)
    if adet != 1:
        raise SystemExit(f"amblem: {LOGO_KUR.name} içinde logo yazısı grubu bulunamadı")
    for eski, yeni in (('viewBox="0 0 1762 400"', 'viewBox="0 0 400 400"'), ('role="img" aria-label="COUNCIL"', 'aria-hidden="true"'),
                       ("ust-kesik", "amblem-kesik")):
        if eski not in svg:
            raise SystemExit(f"amblem: {LOGO_KUR.name} içinde {eski} yok")
        svg = svg.replace(eski, yeni)
    return svg


def akis_cizimi(n: dict) -> str:
    """How it works: three session boxes, each reading from and writing to one memory (the only s-kor element).
    Strokes are currentColor; the arrows are 45-degree chevrons on straight lines."""
    parca = []
    for i in range(3):
        x, cx = 20 + 155 * i, 85 + 155 * i
        parca.append(f'<rect x="{x}" y="20" width="130" height="70"/>'
                     f'<text class="s-akis__yazi" x="{cx}" y="61" text-anchor="middle">{_e(n["oturum"])} {i + 1}</text>')
        parca.append(f'<path d="M{cx - 24} 90V210M{cx - 32} 198L{cx - 24} 210L{cx - 16} 198"/>')   # reads: memory -> session
        parca.append(f'<path d="M{cx + 24} 210V90M{cx + 16} 102L{cx + 24} 90L{cx + 32} 102"/>')   # writes: session -> memory
        if i < 2:
            parca.append(f'<path d="M{x + 134} 55H{x + 151}M{x + 143} 47L{x + 151} 55L{x + 143} 63"/>')   # next session continues
    parca.append('<rect class="s-kor" x="20" y="210" width="440" height="70" stroke-width="4"/>'
                 f'<text class="s-akis__yazi" x="240" y="251" text-anchor="middle">{_e(n["hafiza"])}</text>')
    return (f'    <svg class="s-akis" viewBox="0 0 480 300" role="img" aria-label="{_e(n["gorsel"])}" fill="none" '
            f'stroke="currentColor" stroke-width="2" stroke-linejoin="miter">{"".join(parca)}</svg>')


def _tablo(basliklar: list[str], satirlar: list[list[str]], sinif: str = "") -> str:
    """A data table; cells are HTML. Each cell carries its column name (data-etiket) for the narrow layout."""
    ust = "".join(f'<th scope="col">{_e(b)}</th>' for b in basliklar)
    govde = "\n".join("    <tr>" + "".join(f'<td data-etiket="{_e(b)}">{h}</td>' for b, h in zip(basliklar, satir, strict=True))
                      + "</tr>" for satir in satirlar)
    return (f'  <table class="s-tablo{" " + sinif if sinif else ""}">\n    <thead><tr>{ust}</tr></thead>\n'
            f'    <tbody>\n{govde}\n    </tbody>\n  </table>')


def _yol_kutusu(kimlik: str, baslik_kimlik: str, baslik: str, notu: str, kod: str, kur: dict) -> str:
    return (f'    <div class="s-yol"><h3 id="{baslik_kimlik}" class="yazi-govde-l">{_e(baslik)}</h3>'
            f'<p class="yazi-govde">{_kod(notu)}</p>\n'
            f'      <pre><code id="{kimlik}">{_e(kod)}</code></pre>\n'
            f'      <button type="button" class="in" data-kopyala="{kimlik}" '
            f'data-tamam="{_e(kur["kopyalandi"])}" data-hata="{_e(kur["secin"])}" aria-describedby="{baslik_kimlik}" '
            f'aria-live="polite" hidden>{_e(kur["kopyala"])}</button></div>')


def yardimcilar(dil: str, yol: Path = VERI / "yardimcilar.json") -> list[dict]:
    """The supported-assistant rows in one language as {"ad", "destek", "durum", "logolar"} (veri/yardimcilar.json)."""
    out = []
    for o in _json(yol):
        ad = o["ad"] if isinstance(o["ad"], str) else o["ad"][dil]
        if o["durum"] not in YARDIMCI_DURUMLARI:
            raise SystemExit(f"yardimcilar: {ad}: bilinmeyen durum {o['durum']!r}")
        out.append({"ad": ad, "destek": o["destek"][dil], "durum": YARDIMCI_DURUMLARI[o["durum"]], "logolar": o["logolar"]})
    return out


def hafiza_govde(dil: str, m: dict, ozet: str) -> str:
    """Hafıza page body (sablon/hafiza.html): hero with the emblem, then the nine sections."""
    varlik = f"{_kok(SAYFALAR['hafiza'][dil])}varlik/{ozet}/"
    h = m["hafiza"]
    nasil, kur, ilk, ic, olc, fark, yar, sss, bel = (h[k] for k in (
        "nasil", "kurulum", "ilk", "ic", "olcumler", "fark", "yardimcilar", "sss", "belgeler"))
    sec = kur["secenekler"]
    temel, ogrenme = arac_sayilari()

    adimlar = "\n".join(f'    <li><h3 class="yazi-govde-l">{_e(a["baslik"])}</h3><p class="yazi-govde">{_e(a["govde"])}</p></li>'
                        for a in nasil["adimlar"])
    kodlar = (m["ana"]["kurulum"]["cumle"], KUR_UNIX, KUR_WINDOWS)
    yollar = "\n".join(_yol_kutusu(k, f"{k}-b", y["baslik"], y["not"], kod, kur)
                       for k, y, kod in zip(("kur-cumlesi", "kur-unix", "kur-windows"), kur["yollar"], kodlar, strict=True))
    secenekler = _tablo([sec["sutunlar"]["secenek"], sec["sutunlar"]["ne"]],
                        [[f'<code>{_e(s["ad"])}</code>', _e(s["ne"])] for s in sec["satirlar"]])
    ilk_adimlar = "\n".join(
        f'    <li><h3 class="yazi-govde-l">{_e(a["baslik"])}</h3>'
        f'<p class="s-liste__yaz yazi-govde"><span class="yazi-etiket">{_e(ilk["etiketler"]["yaz"])}</span> “{_e(a["yaz"])}”</p>'
        f'<p class="yazi-govde"><span class="yazi-etiket">{_e(ilk["etiketler"]["olur"])}</span> {_kod(a["olur"])}</p></li>'
        for a in ilk["adimlar"])
    olcumler = _tablo([olc["sutunlar"]["olcum"], olc["sutunlar"]["sonuc"]],
                      [[_e(s["olcum"]), _e(s["sonuc"])] for s in olc["satirlar"]])
    maddeler = "\n".join(f'    <li><h3 class="yazi-govde-l">{_e(a["baslik"])}</h3><p class="yazi-govde">{_e(a["cumle"])}</p></li>'
                         for a in fark["maddeler"])
    satirlar = [[_logolar(o, varlik) + _e(o["ad"]), _e(o["destek"]),
                 f'<span class="durum" data-durum="{o["durum"]}">{_e(m["ana"]["yardimcilar"]["durum"][o["durum"]])}</span>']
                for o in yardimcilar(dil)]
    ss = "\n".join(f'    <details>\n      <summary class="yazi-govde-l">{_e(q["s"])}</summary>\n'
                   f'      <p class="yazi-govde">{_kod(q["c"])}</p>\n    </details>' for q in sss["maddeler"])
    belgeler = "\n".join(
        f'    <li><a class="c-baglanti yazi-govde-l" href="{GITHUB}/blob/main/{b["yol"]}">{_e(b["ad"])}</a>'
        f'<p class="yazi-govde">{_e(b["aciklama"])}</p></li>' for b in bel["baglantilar"])

    return Template((SABLON / "hafiza.html").read_text(encoding="utf-8")).substitute(
        varlik=varlik, github=GITHUB, amblem=amblem_svg(),
        h1=_e(m["sayfalar"]["hafiza"]["h1"]), tanim=_e(h["tanim"]),
        nasil_id=nasil["id"], nasil_baslik=_e(nasil["baslik"]), nasil_onu=_e(nasil["onu"]), nasil_son=_e(nasil["son"]),
        nasil_cizim=akis_cizimi(nasil), nasil_adimlar=adimlar,
        kurulum_id=kur["id"], kurulum_baslik=_e(kur["baslik"]), kurulum_onu=_e(kur["onu"]), kurulum_yollar=yollar,
        kurulum_sonra=_e(kur["sonra"]), secenekler_baslik=_e(sec["baslik"]), secenekler_onu=_kod(sec["onu"]),
        secenekler_tablo=secenekler,
        ilk_id=ilk["id"], ilk_baslik=_e(ilk["baslik"]), ilk_adimlar=ilk_adimlar,
        ic_id=ic["id"], ic_baslik=_e(ic["baslik"]), ic_agac=_e(ic["agac"]), ic_agac_etiket=_e(ic["agac_etiket"]), ic_son=_e(ic["son"]),
        olcumler_id=olc["id"], olcumler_baslik=_e(olc["baslik"]), olcumler_onu=_e(olc["onu"]), olcumler_tablo=olcumler,
        olcumler_araclar=_e(_doldur(olc["araclar"], {"surum": surum(), "temel": temel, "ogrenme": ogrenme})),
        fark_id=fark["id"], fark_baslik=_e(fark["baslik"]), fark_maddeler=maddeler,
        yardimcilar_id=yar["id"], yardimcilar_baslik=_e(yar["baslik"]), yardimcilar_onu=_e(yar["onu"]),
        yardimcilar_tablo=_tablo([yar["sutunlar"]["yardimci"], yar["sutunlar"]["baglanti"], yar["sutunlar"]["durum"]],
                                 satirlar, "s-tablo--yardimci"),
        yardimcilar_son=_e(yar["son"]), yardimcilar_bildir=_e(yar["bildir"]),
        sss_id=sss["id"], sss_baslik=_e(sss["baslik"]), sss_maddeler=ss,
        belgeler_id=bel["id"], belgeler_baslik=_e(bel["baslik"]), belgeler_baglantilar=belgeler,
    ).rstrip("\n")


def govde_yap(ad: str, dil: str, m: dict, ozet: str) -> tuple[str, str]:
    """(markup before <main>, body): the home page (sablon/ana.html) or the Hafıza page (sablon/hafiza.html)."""
    return (ana_once(), ana_govde(dil, m, ozet)) if ad == "ana" else ("", hafiza_govde(dil, m, ozet))


def sitemap() -> str:
    """sitemap.xml: the four pages, each with its language alternates."""
    def bag(ad: str, dil: str) -> str:
        return f"{SITE_URL}/{SAYFALAR[ad][dil]}"

    satirlar = ['<?xml version="1.0" encoding="UTF-8"?>',
                '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">']
    for ad in SAYFALAR:
        for dil in DILLER:
            satirlar += ["  <url>", f"    <loc>{bag(ad, dil)}</loc>"]
            satirlar += [f'    <xhtml:link rel="alternate" hreflang="{d}" href="{bag(ad, d)}"/>' for d in DILLER]
            satirlar += [f'    <xhtml:link rel="alternate" hreflang="x-default" href="{bag(ad, DILLER[0])}"/>', "  </url>"]
    return "\n".join([*satirlar, "</urlset>", ""])


def robots() -> str:
    return f"User-agent: *\nAllow: /\nSitemap: {SITE_URL}/sitemap.xml\n"


def paylas_gorselleri(hedef: Path) -> None:
    """paylas-<dil>.png in hedef: the committed share images copied (site/kare.py draws them from the live scene)."""
    for dil in DILLER:
        png = hedef / f"paylas-{dil}.png"
        if png != CIKTI / png.name:
            png.write_bytes((CIKTI / png.name).read_bytes())


def _argumanlar(argv: list[str] | None) -> argparse.Namespace:
    ap = argparse.ArgumentParser(prog="build.py", description="Build the COUNCIL promo site.")
    ap.add_argument("--cikti", type=Path, default=CIKTI, help="output folder (default: site/cikti)")
    ap.add_argument("--yorunge", action="store_true", help="put the ASCII orbit back as the English home page (tests, kare.py)")
    return ap.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    arg = _argumanlar(argv)
    hedef = arg.cikti.resolve()
    metin = metin_yukle()
    for dil in DILLER:
        ozellikler(dil)   # a named feature without this language stops the build
    arac_sayilari()
    sayfalar = {(ad, dil): sayfa_yaz(ad, dil, govde, metin[dil], OZET_YER, once)
                for ad in SAYFALAR for dil in DILLER for once, govde in [govde_yap(ad, dil, metin[dil], OZET_YER)]}
    sayfalar |= {("ana", dil): ana_sayfa(dil, metin[dil], OZET_YER) for dil in DILLER if not (arg.yorunge and dil in YORUNGE_DILLERI)}
    ozet = varlik_kopyala(hedef, glif_altkumesi(list(sayfalar.values())), arg.yorunge)
    for (ad, dil), icerik in sayfalar.items():
        yol = hedef / SAYFALAR[ad][dil] / "index.html"
        yol.parent.mkdir(parents=True, exist_ok=True)
        yol.write_bytes(icerik.replace(OZET_YER, ozet).encode("utf-8"))   # same bytes on every system
    widget = hedef / WIDGET_YOL / "index.html"   # one page, ?w=<name>: small widgets to embed elsewhere; not in the menu or sitemap
    widget.parent.mkdir(parents=True, exist_ok=True)
    widget.write_bytes(_bayt(WIDGET / "index.html").replace(OZET_YER.encode(), ozet.encode()))
    tus = hedef / TUS_YOL / "index.html"         # embedded in the owner's own page; not in the menu or sitemap either
    tus.parent.mkdir(parents=True, exist_ok=True)
    tus.write_bytes(_bayt(TUS / "index.html").replace(OZET_YER.encode(), ozet.encode()))
    resimler = hedef / WIDGET_YOL / "resim"      # dividers and card pictures of each look, at an address that never changes: Notion keeps it
    shutil.rmtree(resimler, ignore_errors=True)
    for ad in TEMALAR:
        (resimler / ad).mkdir(parents=True)
        for yol in sorted((TUS / ad / "ayirici").glob("*.svg")):
            (resimler / ad / yol.name).write_bytes(_bayt(yol))
    (hedef / "sitemap.xml").write_text(sitemap(), encoding="utf-8", newline="\n")
    (hedef / "robots.txt").write_text(robots(), encoding="utf-8", newline="\n")
    paylas_gorselleri(hedef)
    return 0


if __name__ == "__main__":
    sys.exit(main())
