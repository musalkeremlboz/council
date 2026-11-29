"""The living example page (brand/ornek/index.html): no horizontal overflow, checked in headless Chrome."""
import importlib.util
from pathlib import Path

import pytest

BRAND = Path(__file__).resolve().parent.parent / "brand"
ORNEK = BRAND / "ornek" / "index.html"


def _load():
    spec = importlib.util.spec_from_file_location("denetle", BRAND / "denetle.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


denetle = _load()
pytestmark = pytest.mark.skipif(denetle.chrome_yolu() is None, reason="Chrome is not installed")


def test_no_horizontal_overflow_on_phone():
    assert denetle.tasma_var_mi(ORNEK, 375) is False


def test_no_horizontal_overflow_on_desktop():
    assert denetle.tasma_var_mi(ORNEK, 1280) is False


def test_header_logo_builds_in_order_and_ends_as_its_source():
    sira, ayni = denetle.kimlik_ani(ORNEK)
    assert sira == "kor-c-yazi-isaret", sira   # kor O, then C, wordmark from 160 ms, the wave last
    assert ayni, "after the identity moment the logo and the heading are their source markup again"


def test_the_page_sees_the_motion_preference_the_check_names(tmp_path):
    """Whatever the system setting is: motion unless the run asks for reduced motion."""
    import re
    import tempfile
    sayfa = tmp_path / "hareket.html"
    sayfa.write_text('<!doctype html><script>document.documentElement.dataset.azalt = '
                     'String(matchMedia("(prefers-reduced-motion: reduce)").matches)</script>', encoding="utf-8")
    gorulen = []
    for ek in ([], ["--force-prefers-reduced-motion"]):
        with tempfile.TemporaryDirectory() as profil:
            r = denetle._calistir([*ek, "--dump-dom", sayfa.as_uri()], Path(profil))
        gorulen.append(re.search(r'data-azalt="(\w+)"', r.stdout).group(1))
    assert gorulen == ["false", "true"]
