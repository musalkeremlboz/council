"""The small pixel widgets (site/widget): built next to the site, embeddable, out of the menu and the sitemap."""
import importlib.util
import re
import shutil
import subprocess
from pathlib import Path

import pytest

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


def test_widget_follows_the_embedding_pages_theme():
    css = (KOK / "site" / "widget" / "widget.css").read_text(encoding="utf-8")
    assert "color-scheme: light dark" in css and "prefers-color-scheme: dark" in css
    assert re.findall(r"background:\s*([^;}]+)", css) == ["transparent"]


@pytest.mark.skipif(not shutil.which("node"), reason="node not installed")
def test_widget_js():
    r = subprocess.run(["node", "--test", str(KOK / "tests/js/widget.test.mjs")], capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0, r.stdout + r.stderr
