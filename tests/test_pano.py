"""Pano page: the node tests of its pure modules, and the build into one self-contained file."""
import hashlib
import importlib.util
import re
import shutil
import subprocess
from pathlib import Path

import pytest

KOK = Path(__file__).resolve().parent.parent
JS = KOK / "tests" / "js"

_spec = importlib.util.spec_from_file_location("pano_build", KOK / "pano" / "build.py")
build = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(build)


def _build(tmp_path) -> str:
    assert build.main(["--cikti", str(tmp_path)]) == 0
    return (tmp_path / "index.html").read_text(encoding="utf-8")


@pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")
def test_node_tests_pass():
    dosyalar = sorted(str(p) for p in JS.glob("pano_*.test.mjs"))
    r = subprocess.run(["node", "--test", *dosyalar], capture_output=True, text=True, encoding="utf-8", timeout=300)
    assert r.returncode == 0, r.stdout + r.stderr


def test_build_is_fresh(tmp_path):
    assert build.main(["--cikti", str(tmp_path)]) == 0
    # Compare digests: a failed == on two half-megabyte strings makes pytest diff them for many minutes.
    yeni = hashlib.sha256((tmp_path / "index.html").read_bytes()).hexdigest()
    eski = hashlib.sha256((KOK / "pano" / "cikti" / "index.html").read_bytes()).hexdigest()
    assert yeni == eski, "pano/cikti/index.html is not a fresh build: run pano/build.py"


def test_build_is_one_self_contained_file(tmp_path):
    html = _build(tmp_path)
    assert html.startswith("<!DOCTYPE html>") and "<title>Pano</title>" in html
    assert re.search(r'<meta name="claude:search" content="[^"]{80,600}">', html)
    assert not re.search(r'(src|href)="(https?:)?//', html)          # nothing loads from outside
    assert not re.search(r'url\((?!"?data:|#)', html)                  # every font is inlined (url(#id) is local)
    assert "fetch(" not in html and "XMLHttpRequest" not in html
    assert html.count("localStorage") == 1 and '"pano.tahta.1"' in html  # only the guarded wrapper touches storage
    assert html.count("@font-face") == 4 and len(html.encode()) < 1_000_000
    assert "\r" not in html


def test_themes_come_from_the_brand_tokens(tmp_path):
    html = _build(tmp_path)
    assert re.search(r":root\s*{[^}]*--zemin: #111416;[^}]*color-scheme: dark", html)
    assert re.search(r"\.acik\s*{[^}]*--zemin: #F4F5F3;[^}]*color-scheme: light", html)


def test_only_the_two_read_tools(tmp_path):
    html = _build(tmp_path)
    assert set(re.findall(r"council_\w+", html)) == {"council_board_read", "council_board_proof"}
    assert 'SUNUCU = "COUNCIL"' in html and 'claude.use("db")' not in html


def test_duplicate_top_level_names_are_refused():
    with pytest.raises(ValueError, match="iki"):
        build.paketle({"metin": "export const iki = 1;", "geometri": "const iki = 2;"})


def test_imports_and_exports_are_stripped():
    js = build.paketle({"metin": "export function a() {}", "geometri": 'import { a } from "./metin.js";\nexport const b = a;'})
    assert "import" not in js and "export" not in js and js.index("function a") < js.index("const b")


def test_hidden_wins_over_display_rules(tmp_path):
    assert "[hidden] { display: none !important; }" in _build(tmp_path)


def test_multiline_import_is_refused():
    with pytest.raises(ValueError, match="import"):
        build.paketle({"metin": "export const a = 1;", "geometri": 'import {\n a\n} from "./metin.js";'})


def test_no_test_hook_left(tmp_path):
    assert "#masa-dene" not in _build(tmp_path)


def test_no_desktop_permissions(tmp_path):
    assert "claude-artifacts-manifest" not in _build(tmp_path)


def test_app_window_keeps_buttons_out_of_the_drag_strip(tmp_path):
    # In the installed app the top strip drags the window and swallows clicks: the booklet's close button and
    # the enlarged proof's button sit below it, and the strip is the same height the window options ask for.
    html = _build(tmp_path)
    strip = re.search(r"dragHeight: (\d+)", html).group(1)
    assert f":root.uygulama {{ --serit: {strip}px; }}" in html
    assert ":root.uygulama .defter__ust { padding-block-start: calc(var(--ara-3) + var(--serit)); }" in html
    assert ":root.uygulama .buyuk .c-dugme { inset-block-start: calc(var(--ara-4) + var(--serit)); }" in html
    assert ".defter__ust button, .defter__ust a { app-region: no-drag" in html
