"""The button panel page (site/tus): built next to the site, embeddable, out of the menu and the sitemap."""
import importlib.util
import re
import shutil
import subprocess
from pathlib import Path

import pytest

KOK = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("site_build_tus", KOK / "site" / "build.py")
build = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(build)


def test_panel_page_is_built_and_kept_out_of_the_way(tmp_path):
    assert build.main(["--cikti", str(tmp_path)]) == 0
    sayfa = tmp_path / "hafiza" / "tus" / "index.html"
    html = sayfa.read_text(encoding="utf-8")
    adresler = re.findall(r'(?:href|src)="([^"]+)"', html)
    assert len(adresler) == 2 and all((sayfa.parent / a).resolve().is_file() for a in adresler)
    assert 'name="robots" content="noindex"' in html and 'aria-live="polite"' in html
    assert "hafiza/tus" not in (tmp_path / "sitemap.xml").read_text(encoding="utf-8")


def test_the_key_is_never_shown_stored_or_put_in_an_address():
    js = (KOK / "site" / "tus" / "tus.js").read_text(encoding="utf-8")
    for yasak in ("innerHTML", "console.", "localStorage", "sessionStorage", "document.cookie", "https://"):
        assert yasak not in js, yasak
    assert re.findall(r"\$\{k\}", js) == ["${k}"] and "Authorization: `Panel ${k}`" in js


def test_a_frame_opened_without_the_key_takes_it_when_it_comes():
    js = (KOK / "site" / "tus" / "tus.js").read_text(encoding="utf-8")
    assert js.index('addEventListener("hashchange"') < js.index("if (!ad || !k) return;")


def test_panel_follows_the_embedding_pages_theme():
    css = (KOK / "site" / "tus" / "tus.css").read_text(encoding="utf-8")
    assert "color-scheme: light dark" in css and "prefers-color-scheme: dark" in css and re.search(r"html, body \{[^}]*background: transparent", css)
    assert "height: 44px" in css and ":focus-visible" in css


@pytest.mark.skipif(not shutil.which("node"), reason="node not installed")
def test_panel_js():
    r = subprocess.run(["node", "--test", str(KOK / "tests/js/tus.test.mjs")], capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0, r.stdout + r.stderr
