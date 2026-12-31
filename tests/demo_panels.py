"""The button panels on this machine, with a made-up Notion, to click through in a browser. Not part of the package.

    python tests/demo_panels.py      then open http://127.0.0.1:8899/hafiza/tus/?w=su#k=demo
                                     (also w=uyku, w=oyun, w=kitap and the others). Ctrl+C stops it.

Everything lives in a temporary folder and is gone afterwards. It listens on 127.0.0.1 only.
"""
import datetime as dt
import hashlib
import importlib.util
import json
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]

import uvicorn  # noqa: E402
from starlette.staticfiles import StaticFiles  # noqa: E402

from council import notion, panels, server  # noqa: E402
from council.items import Items  # noqa: E402
from council.learn import render_skill  # noqa: E402
from fake_panels import PanelNotion, demo_rows, world  # noqa: E402

PORT = 8899


def turkish(fake: PanelNotion, ids: dict, config: dict) -> None:
    """The option names the panels show."""
    quality, factors = ["Harika", "İyi", "İdare eder", "Kötü"], ["Geç yemek", "Ekran", "Yürüyüş"]
    prop = fake.sources[ids["nights"]]["properties"]["Quality"]
    prop["select"]["options"] = [{"id": f"q{i}", "name": n} for i, n in enumerate(quality)]
    config["sleep"].update(quality=quality, factors=factors)


def own_records(store) -> None:
    """Made-up tasks, money, training, health, habits and notes, dated around today."""
    items, today = Items(store, "tr"), dt.date.today()

    def on(days: int) -> str:
        return (today + dt.timedelta(days)).isoformat()

    for title, fields in (
            ("Sunum taslağını onayla", {"waiting": True, "due": on(1), "area": "İş",
                                        "next": "İki sayfalık taslağa bak"}),
            ("Tatil tarihini seç", {"waiting": True, "due": on(6), "area": "Ev", "next": "Takvime bak"}),
            ("Yeni rafın rengine karar ver", {"waiting": True, "area": "Ev"}),
            ("Balkon bahçesi", {"status": "doing", "due": on(12), "area": "Ev", "next": "Saksı toprağı al"}),
            ("Fotoğraf arşivini düzenle", {"status": "doing", "area": "Hobi", "next": "2024 klasörünü ayır"}),
            ("İspanyolca çalışması", {"status": "doing", "due": on(25), "area": "Öğrenme", "next": "4. üniteyi bitir"}),
            ("Kütüphane kitabını geri ver", {"due": on(-2), "area": "Ev", "note": "Süresi geçti"}),
            ("Bisiklet bakımı", {"due": on(9), "area": "Hobi"}),
            ("Pasaport yenileme", {"due": on(41), "area": "Resmi", "note": "Fotoğraf gerekiyor"})):
        items.add("task", title, fields)
    for title, fields in (("Mutfak", {"limit": 9000, "covers": "Market, Dışarıda yemek"}), ("Market", {"limit": 6000}),
                          ("Ulaşım", {"limit": 2500}), ("Eğlence", {"limit": 2000}), ("Ev", {"limit": 4000})):
        items.add("budget", title, fields)
    start = today.replace(day=1).isoformat()
    items.add("money", "Maaş", {"flow": "income", "amount": 45000, "date": start})
    for category, amount, back in (("Market", 1240.5, 6), ("Market", 860, 3), ("Market", 315, 0), ("Ulaşım", 720, 4),
                                   ("Eğlence", 1650, 2), ("Dışarıda yemek", 940, 1), ("Ev", 1100, 5)):
        items.add("money", category, {"flow": "expense", "amount": amount, "category": category,
                                      "date": max(on(-back), start)})
    for title, amount, days, to in (("İnternet faturası", 420, -1, ""), ("Elektrik faturası", 685.4, 3, ""),
                                    ("Kira", 14000, 8, ""), ("Kart ödemesi", 5200, 14, "Kart"),
                                    ("Spor salonu", 900, 22, ""), ("Sigorta", 3100, 48, "")):
        items.add("money", title, {"flow": "payment", "amount": amount, "date": on(days), "to": to})
    routine = {0: ("Üst vücut", "Kuvvet", 50), 1: ("Tempolu yürüyüş", "Kondisyon", 35), 2: ("Bacak", "Kuvvet", 55),
               4: ("Sırt ve karın", "Kuvvet", 45), 5: ("Bisiklet", "Kondisyon", 60)}
    for day, (title, program, minutes) in routine.items():
        items.add("workout", title, {"day": ("mon", "tue", "wed", "thu", "fri", "sat", "sun")[day],
                                     "program": program, "minutes": minutes})
    for back in range(1, 29):
        date = today - dt.timedelta(back)
        if date.weekday() in routine and back % 5:
            title, program, minutes = routine[date.weekday()]
            items.add("workout", title, {"date": date.isoformat(), "done": True, "program": program, "minutes": minutes})
    for back in range(40, 0, -2):
        items.add("health", "Kilo", {"type": "kilo", "value": round(78 + back * 0.07 + (back % 3) * 0.2, 1),
                                     "unit": "kg", "date": on(-back)})
    for kind, value, unit, back in (("Adım", 8450, "adım", 0), ("Nabız", 62, "bpm", 1), ("Bel", 84, "cm", 9)):
        items.add("health", kind, {"type": kind, "value": value, "unit": unit, "date": on(-back)})
    for title, backs in (("Sabah yürüyüşü", range(0, 12)), ("Kitap oku", range(1, 30, 1)), ("Su iç", range(0, 45, 2))):
        items.add("habit", title, {})
        with items.change("habit", "demo") as records:
            records[-1]["days"] = " ".join(sorted(on(-b) for b in backs))
            items.work_out("habit", records, on(0))
    for name, area, stops in (
            ("Balkon bahçesi", "Ev", ("Ölçü al", "Saksıları seç", "Toprak ve tohum", "Sulama düzeni")),
            ("Kıyı yürüyüşü", "Gezi", ("Rota", "Konaklama", "Çanta listesi", "Yola çıkış", "Dönüş")),
            ("İspanyolca", "Öğrenme", ("Alfabe", "Günlük kalıplar", "İlk kısa hikâye"))):
        body = "".join(f"\n## {s}\n\nBu durakta yapılacaklar kısaca burada yazar.\n" for s in stops)
        store.write(f"personal/plans/{len(store.list('personal/plans/'))}.md", f"# {name}\n\n- Alan: {area}\n{body}")
    for project, title in (("bahce", "Sulama notları"), ("bahce", "Toprak karışımı"), ("bahce", "Güneş alan köşe"),
                           ("gezi", "Kıyı rotası"), ("gezi", "Çanta listesi"), ("mutfak", "Ekmek denemeleri"),
                           ("mutfak", "Haftalık menü"), ("atolye", "Raf ölçüleri")):
        slug = str(len(store.list(f"projects/{project}/")))
        store.write(f"projects/{project}/not-{slug}.md", f"# {title}\n\nKısa bir deneme notu.\n")
    for name, title in (("saksi-degisimi", "Saksı değiştirme"), ("canta-hazirlama", "Gezi çantası hazırlama")):
        store.write(f"skills/{name}.md", render_skill(title, "Sırası geldiğinde", "1. Listeye bak.\n2. Sırayla yap.",
                                                      "Deneme verisi"))
    path = "rules.md"
    store.write(path, expected_sha=store.read(path).sha if store.exists(path) else "", content="# Kurallar\n\n- 2026-01-05: Notlar kısa tutulur.\n- 2026-02-11: Ölçüler santimle yazılır.\n")


def make(folder: Path):
    """The app: the built site's files, everything else the memory server with the fake Notion behind it."""
    spec = importlib.util.spec_from_file_location("site_build_demo", HERE.parent / "site" / "build.py")
    build = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(build)
    build.main(["--cikti", str(folder / "site")])

    os.environ["COUNCIL_TOKEN"] = "demo-owner-token"
    os.environ.pop("COUNCIL_NOTION_TOKEN", None)
    app, store = server.build(str(folder / "data"))
    fake = PanelNotion()
    config, ids = world(fake)
    turkish(fake, ids, config)
    demo_rows(fake, ids, dt.datetime.now().astimezone())
    own_records(store)
    files = notion.Files(store.data)
    files.save_config({"lang": "tr"})
    files.write(files.token_file, "ntn_demo\n")
    files.write(panels.config_file(store.data), json.dumps(config))
    files.write(panels.key_file(store.data), hashlib.sha256(b"demo").hexdigest() + "\n")
    panels.Client = fake.client
    pages = StaticFiles(directory=folder / "site", html=True)

    async def both(scope, receive, send):
        static = scope["type"] == "http" and scope["path"].startswith(("/hafiza", "/varlik"))
        await (pages if static else app)(scope, receive, send)

    return both


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        application = make(Path(tmp))
        print(f"http://127.0.0.1:{PORT}/hafiza/tus/?w=su#k=demo")
        uvicorn.run(application, host="127.0.0.1", port=PORT, log_level="warning")
