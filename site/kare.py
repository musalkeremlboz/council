"""Pictures made from the live orbit of the home page: the still frames and the share images.

    python site/kare.py            both; run it after changing the scene, its texts or the examples, then build again
    python site/kare.py --kare     only site/veri/kareler/ (what a browser without WebGL2 shows, as plain text)
    python site/kare.py --paylas   only site/cikti/paylas-<dil>.png (1200x630, link previews)

Needs Chrome with a graphics card. Stdlib only. The pages come from a fresh build in a temporary folder.
"""
import argparse
import base64
import contextlib
import json
import os
import socket
import struct
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "brand"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import build  # noqa: E402
import denetle  # noqa: E402

BICIMLER = {"yatay": (1280, 800, 178), "dikey": (450, 974, 62)}   # window width, height, characters per line; a cell is 7x11 px (yorunge.js PENCERE)
HALLER = ({"s": 0}, {"s": 0, "gun": True}, {"s": 1, "gun": True}, {"s": 2, "gun": True}, {"s": 3, "gun": True},
          {"s": 4, "gun": True}, {"s": 5, "gun": True}, {"s": 4, "gun": True, "sonsun": True})   # yorunge.js: goster()
PAYLAS_BICEM = ".s-ust nav, #gun-alt, #degis { visibility: hidden } .s-logo svg { block-size: 26px } .s-ust { padding: 26px 40px } .sahne.sahne--giris { padding-block-start: 164px } #cumle.cumle { font-size: 82px; max-inline-size: none }"

PAYLAS_BICEM_TR = ".kose, .uyari, .giris > :not(.soz), main > :not(.acilis), footer { display: none !important } .acilis { min-height: 630px; box-sizing: border-box; display: flex; flex-direction: column; justify-content: center } .soz { font-size: 30px !important }"


class Tarayici:
    """One headless Chrome tab driven over the DevTools protocol. Unlike brand/denetle.py it uses the graphics card, runs
    in real time and can scroll, click and type."""

    def __init__(self, *ek: str):
        self.profil = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.surec = subprocess.Popen(
            [denetle.chrome_yolu(), "--headless=new", "--remote-debugging-port=0", "--hide-scrollbars", "--no-first-run",
             "--remote-allow-origins=*", f"--user-data-dir={self.profil.name}", *ek, "about:blank"],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        kapi_dosyasi = Path(self.profil.name) / "DevToolsActivePort"
        for _ in range(200):
            if kapi_dosyasi.exists() and "\n" in kapi_dosyasi.read_text():
                break
            time.sleep(.05)
        kapi = kapi_dosyasi.read_text().split("\n")[0]
        with urllib.request.urlopen(f"http://127.0.0.1:{kapi}/json", timeout=10) as r:
            adres = next(x for x in json.load(r) if x["type"] == "page")["webSocketDebuggerUrl"]
        yer, yol = adres.removeprefix("ws://").split("/", 1)
        self.uc = socket.create_connection(("127.0.0.1", int(kapi)), timeout=90)
        self.uc.sendall(f"GET /{yol} HTTP/1.1\r\nHost: {yer}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Version: 13\r\n"
                        f"Sec-WebSocket-Key: {base64.b64encode(os.urandom(16)).decode()}\r\n\r\n".encode())
        bas = b""
        while b"\r\n\r\n" not in bas:
            bas += self.uc.recv(1)
        self.no, self.hatalar = 0, []   # hatalar: script errors and failed loads on the visited pages
        for alan in ("Runtime", "Log", "Page"):
            self.komut(f"{alan}.enable")
        self.komut("Emulation.setFocusEmulationEnabled", enabled=True)   # focus events also fire with no window in front

    def _al(self, n: int) -> bytes:
        parca = bytearray()
        while len(parca) < n:
            gelen = self.uc.recv(min(1 << 20, n - len(parca)))
            if not gelen:
                raise EOFError("Chrome closed the connection")
            parca += gelen
        return bytes(parca)

    def _oku(self) -> dict:
        ileti = b""
        while True:
            a, b = self._al(2)
            n = b & 127
            if n > 125:
                n = struct.unpack(">H", self._al(2))[0] if n == 126 else struct.unpack(">Q", self._al(8))[0]
            parca = self._al(n)
            if a & 15 in (9, 10):
                continue
            ileti += parca
            if a & 128:
                return json.loads(ileti)

    def komut(self, ad: str, **degerler) -> dict:
        self.no += 1
        veri, maske = json.dumps({"id": self.no, "method": ad, "params": degerler}).encode(), os.urandom(4)
        n = len(veri)
        boy = bytes([128 | n]) if n < 126 else b"\xfe" + struct.pack(">H", n) if n < 65536 else b"\xff" + struct.pack(">Q", n)
        self.uc.sendall(b"\x81" + boy + maske + bytes(c ^ maske[i & 3] for i, c in enumerate(veri)))
        while True:
            r = self._oku()
            if r.get("method") == "Runtime.exceptionThrown":
                d = r["params"]["exceptionDetails"]
                self.hatalar.append(d.get("exception", {}).get("description", d["text"]))
            elif r.get("method") == "Log.entryAdded" and r["params"]["entry"]["level"] == "error":
                self.hatalar.append(f'{r["params"]["entry"]["text"]} {r["params"]["entry"].get("url", "")}')
            if r.get("id") == self.no:
                if "error" in r:
                    raise RuntimeError(f'{ad}: {r["error"]}')
                return r["result"]

    def olcu(self, genislik: int, yukseklik: int, oran: float = 1, mobil: bool = False, azalt: bool = False) -> None:
        self.komut("Emulation.setDeviceMetricsOverride", width=genislik, height=yukseklik, deviceScaleFactor=oran, mobile=mobil)
        self.komut("Emulation.setTouchEmulationEnabled", enabled=mobil)
        self.komut("Emulation.setEmulatedMedia",
                   features=[{"name": "prefers-reduced-motion", "value": "reduce" if azalt else "no-preference"}])

    def ac(self, adres: str) -> None:
        self.komut("Page.navigate", url=adres)
        self.bekle("document.readyState === 'complete' && location.href !== 'about:blank'")

    def js(self, ifade: str):
        r = self.komut("Runtime.evaluate", expression=ifade, awaitPromise=True, returnByValue=True)
        if "exceptionDetails" in r:
            raise RuntimeError(r["exceptionDetails"].get("exception", {}).get("description", r["exceptionDetails"]["text"]))
        return r["result"].get("value")

    def bekle(self, ifade: str, saniye: float = 30) -> None:
        """Wait until it holds. A page that loads itself again meanwhile cannot answer; the new one is asked."""
        son = time.monotonic() + saniye
        while True:
            try:
                if self.js(f"!!({ifade})"):
                    return
            except RuntimeError as e:
                if "navigated or closed" not in str(e):
                    raise
            if time.monotonic() > son:
                raise TimeoutError(ifade)
            time.sleep(.05)

    def goruntu(self, yol: Path) -> None:
        yol.write_bytes(base64.b64decode(self.komut("Page.captureScreenshot", format="png")["data"]))

    def kapat(self) -> None:
        with contextlib.suppress(OSError, EOFError, RuntimeError):
            self.komut("Browser.close")
        self.uc.close()
        try:
            self.surec.wait(10)
        except subprocess.TimeoutExpired:
            self.surec.kill()
        self.profil.cleanup()

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.kapat()


class _Sessiz(SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass


class _Sunucu(ThreadingHTTPServer):
    request_queue_size = 64   # a page asks for some twenty files at once


@contextlib.contextmanager
def sunucu(klasor: Path):
    """Serve a folder on this computer; gives its address."""
    s = _Sunucu(("127.0.0.1", 0), partial(_Sessiz, directory=str(klasor)))
    threading.Thread(target=s.serve_forever, daemon=True).start()
    try:
        yield f"http://127.0.0.1:{s.server_port}/"
    finally:
        s.shutdown()
        s.server_close()


def sahne_ac(t: Tarayici, adres: str) -> None:
    """Open a home page with its audit handle and wait until the scene is drawn."""
    t.ac(adres + "?denetim=1")
    t.bekle("!!globalThis.yorunge?.hazir()", 60)


def kareler(t: Tarayici, adres: str) -> None:
    build.KARELER.mkdir(parents=True, exist_ok=True)
    for dil in build.YORUNGE_DILLERI:
        for bicim, (g, y, sutun) in BICIMLER.items():
            t.olcu(g, y)
            sahne_ac(t, adres + build.SAYFALAR["ana"][dil])
            for i, hal in enumerate(HALLER):
                t.js(f"yorunge.ayarla({json.dumps({**hal, 'hucre': g / sutun})})")
                time.sleep(1.4)   # the text fades and the light settle
                metin = "\n".join(s.rstrip() for s in t.js("yorunge.metin()").split("\n"))
                (build.KARELER / f"{dil}-{bicim}-{i}.txt").write_text(metin, encoding="utf-8", newline="\n")


def paylas(t: Tarayici, adres: str) -> None:
    t.olcu(1200, 630)   # the Turkish home page has its own design: its opening screen as it is
    t.ac(adres)
    t.bekle("document.documentElement.classList.contains('canli')", 60)
    t.js(f"document.head.insertAdjacentHTML('beforeend', {json.dumps('<style>' + PAYLAS_BICEM_TR + '</style>')})")
    time.sleep(3)
    t.goruntu(build.CIKTI / "paylas-tr.png")
    for dil in build.YORUNGE_DILLERI:
        t.olcu(1200, 630)
        sahne_ac(t, adres + build.SAYFALAR["ana"][dil])
        hal = {"s": 0, "gun": True, "cumle": build.metin_yukle()[dil]["site"]["slogan"]}
        t.js(f"document.head.insertAdjacentHTML('beforeend', {json.dumps('<style>' + PAYLAS_BICEM + '</style>')}),"
             f"yorunge.ayarla({json.dumps(hal)})")
        time.sleep(3)
        t.goruntu(build.CIKTI / f"paylas-{dil}.png")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="kare.py", description="Still frames and share images of the COUNCIL home page.")
    ap.add_argument("--kare", action="store_true", help="only the still frames")
    ap.add_argument("--paylas", action="store_true", help="only the share images")
    arg = ap.parse_args(argv)
    hepsi = arg.kare == arg.paylas
    with tempfile.TemporaryDirectory() as gecici:
        build.main(["--cikti", gecici])
        with sunucu(Path(gecici)) as adres, Tarayici() as t:
            if hepsi or arg.kare:
                kareler(t, adres)
            if hepsi or arg.paylas:
                paylas(t, adres)
            if t.hatalar:
                raise SystemExit("\n".join(t.hatalar))
    return 0


if __name__ == "__main__":
    sys.exit(main())
