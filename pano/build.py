"""Pano page builder: pano/kaynak/ + brand/ -> pano/cikti/index.html (one self-contained file).

    python pano/build.py [--cikti DIR]

Stdlib only. The output is reproducible (no dates, fixed module order) and committed.
Modules import only siblings with single-line `import { ... } from "./x.js";`; those lines and the
`export ` keywords are dropped and the modules are joined, in MODULLER order, inside one block of
one module script. Top-level names must therefore be unique across modules.
"""
import argparse
import base64
import json
import re
import sys
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
PANO = KOK / "pano"
KAYNAK = PANO / "kaynak"
BRAND = KOK / "brand"
CIKTI = PANO / "cikti"

MODULLER = ("metin", "geometri", "tahta", "model", "ornek", "kaynak", "cizim", "masa", "defter", "uygulama", "ana")

_ICE_AKTAR = re.compile(r"^import\s*\{[^}\n]*\}\s*from\s*\"\./\w+\.js\";[ \t]*\n?", re.M)
_BOS_DISA = re.compile(r"^export\s*\{[^}\n]*\};?[ \t]*\n?", re.M)
_DISA = re.compile(r"^export\s+(?:default\s+)?", re.M)
_ADLAR = re.compile(r"^(?:export\s+)?(?:async\s+)?(?:function\*?|const|let|class)\s+([A-Za-z_$][\w$]*)", re.M)
_MIME = {".woff2": "font/woff2", ".ttf": "font/ttf"}


def paketle(kaynaklar: dict[str, str]) -> str:
    """Join the modules (in the dict's order) into one script body; refuse a top-level name used twice."""
    goruldu: dict[str, str] = {}
    parcalar = []
    for modul, kod in kaynaklar.items():
        for ad in _ADLAR.findall(kod):
            if ad in goruldu:
                raise ValueError(f"top-level name {ad!r} is defined in both {goruldu[ad]} and {modul}")
            goruldu[ad] = modul
        kod = _ICE_AKTAR.sub("", kod)
        if re.search(r"^import\b", kod, re.M):
            raise ValueError(f"{modul}: an import must be one complete line: import {{ ... }} from \"./x.js\";")
        kod = _BOS_DISA.sub("", kod)
        kod = _DISA.sub("", kod)
        parcalar.append(f"// ---- {modul} ----\n{kod.strip()}\n")
    return "\n".join(parcalar)


def _jetonlar() -> str:
    """Brand tokens: dark values on :root (the table), light values on .acik (the booklet)."""
    t = json.loads((BRAND / "tokens.json").read_text(encoding="utf-8"))

    def renkler(tema: str) -> list[str]:
        return [f"  --{k['name']}: {k['value'][tema]};" for k in t["color"]["tokens"]]

    diger = []
    for aile in ("spacing", "radius", "motion"):
        diger += [f"  --{k['name']}: {k['value']};" for k in t[aile]["tokens"]]
    diger += [f"  --font-{ad}: {deger};" for ad, deger in t["type"]["families"].items()]
    return "\n".join([":root {", *renkler("dark"), *diger, "  color-scheme: dark;", "}",
                      ".acik {", *renkler("light"), "  color-scheme: light;", "}"]) + "\n"


def _bilesenler() -> str:
    """brand/css/council.css with its fonts inlined (a src with several urls keeps only its first)."""
    css = (BRAND / "css" / "council.css").read_text(encoding="utf-8")
    css = re.sub(r"(src:\s*url\([^)]*\)\s*format\([^)]*\))\s*,\s*url\([^;]*;", r"\1;", css)

    def satir_ici(m: re.Match) -> str:
        dosya = BRAND / "font" / m.group(1)
        veri = base64.b64encode(dosya.read_bytes()).decode("ascii")
        return f'url("data:{_MIME[dosya.suffix]};base64,{veri}")'

    return re.sub(r'url\("\.\./font/([^"]+)"\)', satir_ici, css)


def olustur() -> str:
    sablon = (KAYNAK / "index.html").read_text(encoding="utf-8")
    css = "\n".join([_jetonlar(), _bilesenler(), (KAYNAK / "pano.css").read_text(encoding="utf-8")])
    js = paketle({m: (KAYNAK / "js" / f"{m}.js").read_text(encoding="utf-8") for m in MODULLER})
    if "</script" in js.lower():
        raise ValueError("a module contains a closing script tag")
    html = sablon.replace("{{CSS}}", css).replace("{{JS}}", f'<script type="module">{{\n{js}}}</script>')
    return html.replace("\r\n", "\n")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--cikti", type=Path, default=CIKTI, help="output folder (default: pano/cikti)")
    args = ap.parse_args(argv)
    try:
        html = olustur()
    except (ValueError, OSError) as e:
        print(f"pano build: {e}", file=sys.stderr)
        return 1
    args.cikti.mkdir(parents=True, exist_ok=True)
    with open(args.cikti / "index.html", "w", encoding="utf-8", newline="\n") as f:
        f.write(html)
    return 0


if __name__ == "__main__":
    sys.exit(main())
