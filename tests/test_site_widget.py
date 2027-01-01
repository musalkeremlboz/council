"""The small widgets' page (site/widget): built next to the site, embeddable, out of the menu and the sitemap."""
import datetime as dt
import importlib.util
import re
import shutil
import subprocess
import time
from pathlib import Path

import pytest

from test_site_tarayici import adres, chrome, cikti, tarayici  # noqa: F401  (fixtures)

KOK = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("site_build_widget", KOK / "site" / "build.py")
build = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(build)


def test_widget_page_is_built_and_kept_out_of_the_way(tmp_path):
    assert build.main(["--cikti", str(tmp_path)]) == 0
    sayfa = tmp_path / "hafiza" / "widget" / "index.html"
    html = sayfa.read_text(encoding="utf-8")
    adresler = re.findall(r'(?:href|src)="([^"]+)"', html)
    assert len(adresler) == 2 and all((sayfa.parent / a).resolve().is_file() for a in adresler)
    assert 'name="robots" content="noindex"' in html
    assert "widget" not in (tmp_path / "sitemap.xml").read_text(encoding="utf-8")
    assert "widget" not in (tmp_path / "index.html").read_text(encoding="utf-8")


@chrome
@pytest.mark.parametrize("w,en,boy,soz", (("saat", 260, 150, ":"), ("ay", 260, 171, "olunay"), ("yil", 260, 100, "Yeni yıla"), ("geri-sayim&tarih=GUN&ad=Tatil", 260, 170, "gün"),
                                          ("geri-sayim", 260, 170, "Tarih yok"), ("telefon&tarih=GUN&ad=Güz%20finalleri", 354, 195, "Güz finalleri"), ("gezegen", 1200, 260, ""), ("gezegen", 354, 190, "")))
def test_each_small_widget_fits_its_frame(tarayici, adres, w, en, boy, soz):  # noqa: F811
    t = tarayici
    t.hatalar.clear()
    t.olcu(en, boy)
    t.ac(f"{adres}hafiza/widget/?w={w.replace('GUN', (dt.date.today() + dt.timedelta(128)).isoformat())}&tema=notion&n={time.monotonic()}")
    t.bekle("document.getElementById('widget').childElementCount > 0")
    assert soz in t.js("document.body.innerText")
    assert t.js("[...document.querySelectorAll('main *')].filter((e) => !e.closest('svg') || e.localName === 'svg').filter((e) => { const r = e.getBoundingClientRect(); return r.left < -0.6 || r.right > innerWidth + 0.6 || r.top < -0.6 || r.bottom > innerHeight + 0.6; }).map((e) => e.className?.baseVal ?? e.className)") == []
    assert [h for h in t.hatalar if not h.endswith(("/favicon.ico", "/api/panel/theme"))] == []   # there is no server beside the files here


def test_widget_follows_the_embedding_pages_theme():
    css = (KOK / "site" / "widget" / "widget.css").read_text(encoding="utf-8")
    assert "color-scheme: light dark" in css and "prefers-color-scheme: dark" in css and re.search(r"html, body \{[^}]*background: transparent", css)


@pytest.mark.skipif(not shutil.which("node"), reason="node not installed")
def test_widget_js():
    r = subprocess.run(["node", "--test", str(KOK / "tests/js/widget.test.mjs"), str(KOK / "tests/js/hava.test.mjs")], capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0, r.stdout + r.stderr
