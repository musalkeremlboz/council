"""The panels (site/tus/sahne-*.js, yolculuk.js) in a real browser: each shows its state, full or empty, wide or narrow, moving or
still, with its drawing, without an error and without spilling out of its frame. Every value here is made up."""
import datetime as dt
import json
import re
import time
from pathlib import Path

import pytest

from test_site_tarayici import adres, chrome, cikti, tarayici  # noqa: F401  (fixtures)

KOK = Path(__file__).resolve().parent.parent
TUS = KOK / "site" / "tus"
BUGUN = dt.date(2026, 3, 11)


def g(n: int) -> str:
    return (BUGUN + dt.timedelta(n)).isoformat()


def isler(*adlar):
    return [{"id": f"t{i}", "name": a, "next": "Rengine karar ver", "area": "Ev", "days": None} for i, a in enumerate(adlar)]


ALIS = [{"id": f"h{i}", "name": a, "total": 10 * i, "streak": i, "best": i, "done": i == 1, "week": [j < 2 or (j == 2 and i == 1) for j in range(7)], "days": [g(0)]} for i, a in enumerate(("Yürüyüş", "Kitap", "Gitar"))]
BIRAK = [{"id": f"q{i}", "name": a, "since": g(-s), "streak": n, "best": b, "total": t, "week": [i != 1, i != 2, True, None, None, None, None]} for i, (a, s, n, b, t) in enumerate((("Sigara", 40, 12, 17, 38), ("Instagram", 9, 2, 6, 8), ("Tırnak yemek", 70, 1, 60, 65)))]
KALITE, ETKEN = ["Harika", "İyi", "Orta", "Kötü"], ["Kahve", "Ekran", "Yürüyüş"]
DOLU = {
    "aliskanlik": {"today": g(0), "weekday": 2, "goal": 60, "full": False, "habits": ALIS, "undo": False},
    "birak": {"today": g(0), "weekday": 2, "goal": 60, "full": False, "quits": BIRAK, "undo": False},
    "su": {"total": 900, "goal": 2400, "drinks": [], "kinds": ["water", "tea", "coffee"], "undo": True, "week": [{"date": g(i - 6), "ml": 300 * i} for i in range(7)]},
    "uyku": {"night": g(0), "bed": "23:40", "bed_ago": 600, "wake": "07:10", "wake_ago": 150, "minutes": 450, "quality": "Kötü", "factors": ["Kahve"], "options": {"quality": KALITE, "factors": ETKEN}, "next": None,
             "week": [{"date": g(i - 6), "minutes": 400 + 20 * i, "quality": "İyi"} for i in range(7)]},
    "oyun": {"games": [{"id": "a", "name": "Fener Yolu"}, {"id": "b", "name": "Kâğıt Liman"}], "accounts": 1, "today": 1.25, "undo": True},
    "kitap": {"books": [{"id": "b", "name": "Cam Bahçe", "page": 84, "pages": 312}]},
    "bekleyen": {"tasks": isler("Rafı as", "Kütüphaneye uğra", "Tatil gününü seç"), "undo": True},
    "suren": {"tasks": isler("Balkon bahçesi", "Fotoğraf arşivi"), "undo": False},
    "tarihler": {"today": g(0), "dates": [{"id": "d1", "name": "Konser", "date": g(9), "days": 9, "area": "Müzik", "note": ""}, {"id": "d2", "name": "Bakım", "date": g(-2), "days": -2, "area": "Ev", "note": ""}]},
    "takvim": {"today": g(0), "events": [{"date": g(0), "name": "Pazar alışverişi", "kind": "task"}, {"date": g(4), "name": "Ada", "kind": "birthday"}]},
    "kisiler": {"today": g(0), "people": [{"id": "p1", "name": "Ada", "date": g(0), "days": 0, "age": 30, "group": "Arkadaş"}, {"id": "p2", "name": "Bora", "date": g(40), "days": 40, "age": None, "group": ""}]},
    "butce": {"first": g(-10), "last": g(20), "day": 11, "days": 31, "limit": 9000, "spent": 3000, "left": 6000, "income": 0, "expense": 3000, "today": 0, "rows": [{"name": "Hobi", "limit": 500, "spent": 700, "left": -200}], "categories": ["Hobi", "Market"], "undo": True},
    "odeme": {"today": g(0), "pays": [{"id": "y1", "name": "İnternet", "amount": 300, "date": g(0), "days": 0, "to": ""}, {"id": "y2", "name": "Kurs", "amount": 1200, "date": g(12), "days": 12, "to": ""}], "due": 1500, "undo": True},
    "market": {"items": [{"id": "m1", "name": "ekmek", "count": 1}, {"id": "m2", "name": "süt", "count": 2}], "basket": [{"id": "m3", "name": "elma"}], "undo": True},
    "antrenman": {"today": g(0), "weekday": 2, "week": [{"day": i, "name": "Kuvvet" if i % 2 else "Yürüyüş", "program": "", "minutes": 30, "done": i == 0} for i in range(7)], "undo": False},
    "planlar": {"plans": [{"id": "l1", "name": "Balkon bahçesi", "area": "Ev", "stops": ["Ölçü", "Toprak", "Ekim"], "size": 300}]},
    "saglik": {"today": g(0), "weight": [{"date": g(-9), "value": 70.2}, {"date": g(-1), "value": 70.4}], "others": [{"name": "Nabız", "value": 61, "unit": "", "date": g(0)}], "undo": True},
    "hafiza": {"total": 42, "skills": 3, "rules": 5, "projects": [{"name": "bahce", "count": 20}, {"name": "gezi", "count": 12}], "notes": [{"name": "Toprak karışımı", "project": "bahce", "kind": "note", "date": g(0)}, {"name": "Çanta", "project": "gezi", "kind": "note", "date": g(-1)}]},
    "izle": {"shows": [{"id": "w", "name": "Kuzey Feneri", "kind": "Dizi", "season": 1, "episode": 4, "counts": [8, 8], "minutes": 48, "left": 12}], "undo": False},
    "podcast": {"now": [{"id": "c", "name": "Eski Saatler", "minute": 12, "minutes": 40}], "queue": [{"id": "q", "name": "Arıların Dili", "minutes": 20}], "undo": True},
}
BOS = {
    "aliskanlik": {"today": g(0), "weekday": 2, "goal": 60, "full": False, "habits": [], "undo": False},
    "birak": {"today": g(0), "weekday": 2, "goal": 60, "full": False, "quits": [], "undo": False},
    "su": {"total": 0, "goal": None, "drinks": [], "kinds": ["water"], "undo": False, "week": []},
    "uyku": {"night": g(0), "bed": None, "bed_ago": None, "wake": None, "wake_ago": None, "minutes": None, "quality": None, "factors": [], "options": {"quality": KALITE, "factors": ETKEN}, "next": "bed", "week": [{"date": g(i - 6), "minutes": None, "quality": None} for i in range(7)]},
    "oyun": {"games": [], "accounts": 0, "today": 0, "undo": False}, "kitap": {"books": []},
    "bekleyen": {"tasks": [], "undo": False}, "suren": {"tasks": [], "undo": False}, "tarihler": {"today": g(0), "dates": []},
    "takvim": {"today": g(0), "events": []}, "kisiler": {"today": g(0), "people": []},
    "butce": {"first": g(0), "last": g(30), "day": 1, "days": 31, "limit": 0, "spent": 0, "left": 0, "income": 0, "expense": 0, "today": 0, "rows": [], "categories": [], "undo": False},
    "odeme": {"today": g(0), "pays": [], "due": 0, "undo": False}, "market": {"items": [], "basket": [], "undo": False},
    "antrenman": {"today": g(0), "weekday": 2, "week": [{"day": i, "name": "", "program": "", "minutes": None, "done": False} for i in range(7)], "undo": False},
    "planlar": {"plans": []}, "saglik": {"today": g(0), "weight": [], "others": [], "undo": False},
    "hafiza": {"total": 0, "skills": 0, "rules": 0, "projects": [], "notes": []}, "izle": {"shows": [], "undo": False}, "podcast": {"now": [], "queue": [], "undo": False},
}
# The panels that came later, and what the first ones learned: the same shapes the server's own tests hold (test_panels_more.py).
DERS = [{"id": "a", "name": "Bitkiler", "short": "Bitki", "ready": 0.4}, {"id": "b", "name": "Kuşlar", "short": "Kuş", "ready": 0.1}]
SORU = {"id": "s1", "topic": "Ağaçlar", "text": "Hangisi kışın yaprağını döker?", "options": ["Ladin", "Çam", "Meşe", "Ardıç", "Sedir"]}
BELIRTI = [{"name": "Halsizlik", "stop": False, "on": True}, {"name": "Göğüs ağrısı", "stop": True, "on": False}]
DOLU |= {
    "sinav": {"days": 17, "date": g(17), "lesson": "a", "goal": 20, "done": 6, "right": 5, "again": 3, "weak": [{"topic": "Ağaçlar", "wrong": 3}], "question": SORU, "answered": None, "lessons": DERS, "undo": False},
    "bugun": {"items": [{"id": "e", "kind": "exam", "name": "Bitkiler", "note": "6 / 20 soru", "done": False}, {"id": "i", "kind": "task", "name": "Rafı as", "note": "", "done": False}, {"id": "o", "kind": "pay", "name": "İnternet", "note": "300 TL", "done": True}], "undo": True},
    "sayac": {"habits": [{"id": "h1", "name": "Meditasyon", "breath": True, "done": False}, {"id": "h2", "name": "Gitar", "breath": False, "done": True}], "minutes": [5, 10, 25], "today": 15, "running": None, "undo": False},
    "sabah": {"date": g(0), "level": 1, "levels": ["Çok iyi", "İyi", "Orta", "Kötü", "Çok kötü"], "signs": BELIRTI, "week": [{"date": g(i - 6), "level": i % 4 if i < 5 else None} for i in range(7)], "undo": False},
    "gunluk": {"today": "", "old": [{"date": g(-1), "text": "Kıyıda bir şarkı duydum."}, {"date": g(-365), "label": "Geçen yıl bugün", "text": "Kar yağdı."}], "undo": False},
    "karne": {"from": g(-6), "to": g(0), "rows": [{"name": "Su", "now": 1630, "before": 1210, "text": "1.630 ml", "old": "1.210 ml"}, {"name": "Spor", "now": 4, "before": 2, "text": "4 gün", "old": "2 gün"}]},
    "borc": {"total": 9000, "gone": 1500, "debts": [{"id": "b1", "name": "Bisiklet", "left": 9000, "first": 18000, "next": 1500, "days": 12}, {"id": "b2", "name": "Ada", "left": 500, "first": 900, "next": None, "days": None}, {"id": "b3", "name": "Kurs", "left": 0, "first": 900, "next": None, "days": None}]},
}
BOS |= {
    "sinav": {**DOLU["sinav"], "done": 0, "right": 0, "again": 0, "weak": [], "question": None},
    "bugun": {"items": [], "undo": False}, "sayac": {"habits": [], "minutes": [5, 10, 25], "today": 0, "running": None, "undo": False},
    "sabah": {**DOLU["sabah"], "level": None, "signs": [], "week": [{"date": g(i - 6), "level": None} for i in range(7)]}, "gunluk": {"today": "", "old": [], "undo": False},
    "karne": {"from": g(-6), "to": g(0), "rows": []}, "borc": {"total": 0, "gone": 0, "debts": []},
}
DOLU["su"]["amounts"], DOLU["uyku"]["why"] = [250, 330, 450], [{"name": "Ekran", "minutes": -40}]
DOLU["oyun"] |= {"week": 5.5, "limit": 8}
DOLU["oyun"]["games"][0] |= {"hours": 41.5, "week": 4, "today": 1.25, "won": 12, "prizes": 40}
DOLU["kitap"]["books"][0]["end"] = g(9)
for h in ALIS:
    h |= {"excused": [False] * 7, "excuses": 2}
for w in ("bekleyen", "suren"):
    DOLU[w]["edit"] = [{"id": x["id"], "name": x["name"], "next": x["next"]} for x in DOLU[w]["tasks"]]
DOLU["suren"]["tasks"][0]["still"] = 9
for x in DOLU["tarihler"]["dates"]:
    x["steps"] = [{"text": "Bilet", "done": True}, {"text": "Yol", "done": False}]
for x in DOLU["odeme"]["pays"]:
    x["repeat"] = x["id"] == "y1"
DOLU["takvim"] |= {"off": [g(2)], "undo": False}
DOLU["butce"]["recent"] = [{"id": "s1", "name": "Pazar", "amount": 420, "category": "Hobi", "date": g(0)}, {"id": "s2", "name": "Dolmuş", "amount": 45, "category": "Hobi", "date": g(-1)}]
DOLU["market"]["often"] = ["Muz", "Kahve"]
DOLU["planlar"]["plans"][0]["texts"] = ["Bir metre yeter.", "", "Mart sonunda."]
DOLU["saglik"]["others"][0]["before"] = {"value": 64, "date": g(-60)}
DOLU["izle"]["shows"][0]["next"] = {"date": g(4), "season": 1, "episode": 5}
DOLU["kitap"] |= {"queue": [{"id": "q1", "name": "Uzak Kıyı", "author": "Nil Dağ", "pages": 288}, {"id": "q2", "name": "Gece Treni", "author": "Mert Su", "pages": 0}], "waiting": 2, "today": 24, "streak": 3,
                  "week": [{"date": g(i - 6), "pages": 5 * i} for i in range(7)], "goal": 12, "year": 2030, "finished": 5}
DOLU["kitap"]["books"][0] |= {"author": "Ayla Tan", "left": 390}
DOLU["oyun"] |= {"shelf": [{"id": "r1", "name": "Mavi Orman", "is": "done", "stars": 4}, {"id": "r2", "name": "Kum Şehri", "is": "wish", "stars": 0}], "counts": {"playing": 2, "paused": 0, "wish": 1, "done": 1, "dropped": 0}}
DOLU["izle"] |= {"soon": [{"id": "s1", "name": "Uzun Yol", "kind": "Film", "film": True, "minutes": 132}], "waiting": 1, "year": 2030, "finished": 14}
DOLU["podcast"]["casts"] = [{"id": "k1", "name": "Balon", "follow": True, "stars": 4, "on": False, "next": True, "episodes": [{"episode": "e1", "name": "Kumun sesi", "minutes": 38, "date": g(-1)}]}, {"id": "k2", "name": "Kısa Tarih", "follow": False, "stars": 0}]
SOHBET = {"today": g(0), "busy": False, "tasks": [{"id": "t1", "name": "Rafın rengini seç"}, {"id": "t2", "name": "Tatil günü"}], "agents": [
    {"id": "n", "name": "Nara", "does": "her konu", "ready": True, "starts": ["Bugün ne var?", "Yarın için bir görev yaz: …"], "talk": [
        {"id": "x", "text": "Dune kitabını ekle", "about": "", "status": "done", "answer": "Sıraya ekledim.", "date": g(-1), "time": "19:40"}, {"id": "y", "text": "Peki nerede?", "about": "", "status": "done", "answer": "Üç yer var:\n- **Raf:** üst sıra\n- Masa", "date": g(0), "time": "08:05"}]},
    {"id": "o", "name": "Tove", "does": "raflar", "ready": True, "starts": ["Ne izledim?"], "talk": []}]}
SUSKUN = {**SOHBET, "tasks": [], "agents": [{**a, "talk": []} for a in SOHBET["agents"]]}
MEDYA = {"today": g(0), "undo": False, "soon": [{"id": "d", "date": g(4), "season": 1, "episode": 6}], "fresh": [{"id": "p", "episode": "e1", "name": "Kumun sesi", "date": g(-1), "minutes": 38}],
         "stands": {"watch": ["now", "next", "wish", "paused", "done", "dropped"], "film": ["wish", "done", "dropped"], "online": ["now", "paused", "dropped"], "game": ["now", "next", "wish", "paused", "done", "dropped"], "book": ["now", "next", "wish", "paused", "done", "dropped"], "podcast": ["now", "done"]},
         "accounts": [{"place": "steam", "name": "Steam", "on": True, "who": "ornek", "games": 42, "at": g(0) + "T12:40:00+03:00"}, {"place": "riot", "name": "Riot", "on": False}],
         "works": [{"id": "d", "kind": "series", "name": "Kuzey Feneri", "is": "now", "season": 1, "episode": 4, "counts": [9, 10], "called": "Eşik", "year": 2024}, {"id": "f", "kind": "film", "name": "Uzun Yol", "is": "wish", "year": 2023, "by": "Can Umut"},
                   {"id": "o", "kind": "game", "name": "Mavi Orman", "is": "now", "saga": "Cam Kıyılar", "hours": 12.5, "won": 1, "prizes": 2}, {"id": "l", "kind": "game", "name": "Arena", "is": "now", "online": True, "hours": 310}, {"id": "b", "kind": "book", "name": "Cam Bahçe", "is": "now", "page": 84, "pages": 312, "by": "Ayla Tan", "saga": "Cam Kıyılar", "part": 2},
                   {"id": "b2", "kind": "book", "name": "Uzak Kıyı", "is": "done", "page": 90, "pages": 90, "stars": 4, "finished": g(-9), "saga": "cam kıyılar", "part": 1}, {"id": "p", "kind": "podcast", "name": "Balon", "is": "now", "stars": 5}]}
DOLU |= {"medya": MEDYA, "ajan": SOHBET}
BOS |= {"medya": {**MEDYA, "soon": [], "fresh": [], "works": []}, "ajan": SUSKUN}
CIZIMSIZ = ("medya", "ajan")   # covers, and writing
YENILER = ("sinav", "bugun", "sayac", "sabah", "gunluk", "karne", "borc")
BOY = {"sinav": 640, "sabah": 400, "karne": 380, "borc": 380}   # the others stand in 320


@pytest.fixture
def ac(tarayici, adres):  # noqa: F811
    """Opens a panel whose server always answers with the given state; `sahte` can say more about its answers. These scenes are
    looked at in the look they were first drawn for; every other look has test_site_temalar.py."""
    betikler = []

    def _ac(w, durum, en=420, azalt=False, sahte=None, gizli=False, kok=".sahne, .med", tema="notion", boy=None):
        if gizli:   # a tab in the background still gets one picture
            betikler.append(tarayici.komut("Page.addScriptToEvaluateOnNewDocument", source="Object.defineProperty(document, 'hidden', { get: () => true })")["identifier"])
        betik = sahte or f"globalThis.fetch = async () => new Response(JSON.stringify({{ state: {json.dumps(durum)} }}), {{ status: 200 }})"
        betikler.append(tarayici.komut("Page.addScriptToEvaluateOnNewDocument", source=betik)["identifier"])
        tarayici.hatalar.clear()
        tarayici.olcu(en, boy or BOY.get(w.split("&")[0], 340 if w.split("&")[0] in YENILER else 320), azalt=azalt)
        tarayici.ac(f"{adres}hafiza/tus/?w={w}{f"&tema={tema}" if tema and "tema=" not in w else ""}&n={time.monotonic()}#k=deneme")
        tarayici.bekle(f"!!document.querySelector({json.dumps(kok)})?.offsetHeight")
        return tarayici
    yield _ac
    for no in betikler:
        tarayici.komut("Page.removeScriptToEvaluateOnNewDocument", identifier=no)


def hatasiz(t):
    return [h for h in t.hatalar if not h.endswith(("/favicon.ico", "/api/panel/theme"))]   # Chrome asks for the one by itself; the other needs a server beside the files


SOZ = {   # a word each full panel must show, and what an empty one says
    "aliskanlik": ("Gitar", "Henüz alışkanlık yok"), "birak": ("Instagram", "Henüz bir şey yok"), "su": ("900", "0"), "uyku": ("23:40", "Yatıyorum"), "oyun": ("Fener Yolu", "Oynadığın oyun yok"), "kitap": ("Cam Bahçe", "Okuduğun kitap yok"),
    "bekleyen": ("Tatil gününü seç", "Seni bekleyen iş yok"), "suren": ("Fotoğraf arşivi", "Süren iş yok"), "tarihler": ("Konser", "Yaklaşan tarih yok"), "takvim": ("Mart", "Mart"),
    "kisiler": ("Bora", "Yazılı doğum günü yok"), "butce": ("6.000", "0"), "odeme": ("1.500", "Bekleyen ödeme yok"), "market": ("süt", "Alınacak bir şey yok"), "antrenman": ("Yürüyüş", "Boş gün"),
    "planlar": ("Toprak", "Yazılı plan yok"), "saglik": ("70,4", "Henüz ölçüm yok"), "hafiza": ("Toprak karışımı", "beceri"), "sinav": ("Hangisi kışın", "17"), "bugun": ("Rafı as", ""), "sayac": ("Meditasyon", ""), "sabah": ("Halsizlik", "İyi"), "gunluk": ("Kıyıda bir şarkı", ""), "karne": ("1.630 ml", ""), "borc": ("Bisiklet", "0"),
    "izle": ("Kuzey Feneri", "İzlediğin bir şey yok"), "podcast": ("Eski Saatler", "Kulaklıkta bir şey yok"),
    "medya": ("Uzun Yol", "Podcastler"), "ajan": ("Sıraya ekledim.", "Bugün ne var?")}
TASAN = """[...document.querySelectorAll("header, main, main > *, #yan button, .tuslar > *, .dg, .yuzey, .alkart, .et")].filter((e) => e.offsetHeight).filter((e) => { const r = e.getBoundingClientRect();
  return r.left < -0.6 || r.right > innerWidth + 0.6 || r.top < -0.6; }).map((e) => e.className || e.localName)"""
CIZIMLER = "[...document.querySelectorAll('main svg.fig, main .fig svg')]"


@chrome
@pytest.mark.parametrize("w", DOLU)
@pytest.mark.parametrize("hal", ("full", "empty", "still", "hidden"))
def test_every_panel_shows_its_state_inside_its_frame(ac, w, hal):
    genis = {"bekleyen": 880, "aliskanlik": 880, "birak": 880, "takvim": 880, "hafiza": 1080, "medya": 1080, "ajan": 880}.get(w, 310)
    t = ac(w, (BOS if hal == "empty" else DOLU)[w], en=342 if hal == "still" else genis, azalt=hal == "still", gizli=hal == "hidden")
    t.bekle(f"document.body.innerText.includes({json.dumps(SOZ[w][hal == 'empty'])})", 5)
    assert w in CIZIMSIZ or t.js(f"{CIZIMLER}.length > 0 && {CIZIMLER}.every((s) => s.childElementCount > 0)")   # each has its drawing
    assert t.js("[document.documentElement.scrollWidth - innerWidth, document.documentElement.scrollHeight - innerHeight]") == [0, 0]
    assert t.js(TASAN) == []
    assert t.js("[...document.querySelectorAll('.dg, main input, main select')].filter((e) => e.offsetHeight && e.getBoundingClientRect().bottom > innerHeight + 1).length") == 0
    assert hatasiz(t) == []


@chrome
@pytest.mark.parametrize("w", [w for w in DOLU if w not in ("aliskanlik", "birak", *CIZIMSIZ)])
@pytest.mark.parametrize("en", (354, 897))
def test_a_drawing_stays_off_the_words(ac, w, en):
    """The figure stands beside the name, the number and the lines under it, never behind them."""
    t = ac(w, {**DOLU[w], "undo": True, **({"edit": []} if w in ("bekleyen", "suren", "tarihler", "kisiler", "odeme", "market") else {})}, en=en)
    time.sleep(0.5)
    assert t.js("""(() => { const kare = (i) => { const r = i.getBoundingClientRect(), o = i.viewBox.baseVal.width / i.viewBox.baseVal.height, en = Math.min(r.width, r.height * o), boy = en / o; return { l: r.right - en, r: r.right, t: r.bottom - boy, b: r.bottom }; };
      const sek = [...document.querySelectorAll('.yuzey svg.fig, .yuzey .fig svg')].filter((i) => i.getBoundingClientRect().height && i.viewBox.baseVal && getComputedStyle(i).opacity !== '0' && !i.closest('.eserkapak')).map(kare), yazi = [...document.querySelectorAll('.yuzey .buyuk > *, .yuzey .alt, .yuzey .eserad, #baslik span')].filter((e) => e.offsetHeight && e.textContent);
      return yazi.filter((e) => { const m = document.createRange(); m.selectNodeContents(e.firstElementChild || e); const q = m.getBoundingClientRect(); return !e.firstElementChild && sek.some((s) => q.right > s.l + 8 && q.left < s.r - 8 && q.bottom > s.t + 8 && q.top < s.b - 8); }).map((e) => e.textContent); })()""") == []


@chrome
def test_a_press_waits_for_the_answer_and_a_refusal_is_told(ac):
    """The payment leaves only when it was written; when it was not, it is still there and the reason is shown."""
    durum = json.dumps(DOLU["odeme"])
    t = ac("odeme", None, sahte=f"""let once = true; globalThis.fetch = async (u, o) => o?.method !== "POST"
      ? new Response(JSON.stringify({{ state: {durum} }}), {{ status: 200 }})
      : once ? (once = false, new Response(JSON.stringify({{ error: "Yazılamadı, tekrar dene.", state: {durum} }}), {{ status: 502 }}))
      : (() => {{ const d = {durum}; d.pays.shift(); return new Response(JSON.stringify({{ state: d, note: "Tamam." }}), {{ status: 200 }}); }})()""")
    adlar = "[...document.querySelectorAll('.odeme .isad')].map((e) => e.textContent).join()"
    ilk = "document.querySelector('.odeme button.ku')"
    t.bekle(f"{adlar} === 'İnternet,Kurs'")
    t.js(f"{ilk}.click()")
    t.bekle("document.getElementById('haber').textContent.includes('tekrar dene')", 5)
    assert t.js(adlar) == "İnternet,Kurs" and t.js(f"[{ilk}.disabled, {ilk}.classList.contains('basili'), {ilk}.getAttribute('aria-pressed')]") == [False, False, "false"]
    t.js(f"{ilk}.click()")
    t.bekle(f"{adlar} === 'Kurs'", 5)
    t.bekle("document.getElementById('haber').textContent === ''", 5)   # what went well is told for a while only
    assert hatasiz(t) == []


@pytest.fixture
def resimler(tarayici):  # noqa: F811
    """Pictures the panels ask for are answered here, without the network: a cover of 200 by 300, and one that is not there."""
    betik = """(() => { const c = document.createElement('canvas'); c.width = 200; c.height = 300; c.getContext('2d').fillRect(0, 0, 200, 300); const iyi = c.toDataURL(), src = Object.getOwnPropertyDescriptor(HTMLImageElement.prototype, 'src');
      globalThis.__istenen = []; Object.defineProperty(HTMLImageElement.prototype, 'src', { get: src.get, set(v) { if (!v.includes('a.example.com')) return src.set.call(this, v); __istenen.push(v); src.set.call(this, v.includes('/yok') ? 'data:image/png;base64,AAAA' : iyi); } }); })()"""
    no = tarayici.komut("Page.addScriptToEvaluateOnNewDocument", source=betik)["identifier"]
    yield
    tarayici.komut("Page.removeScriptToEvaluateOnNewDocument", identifier=no)


def kapakli(w, *adresler):
    """The full state of a panel with one work for every address."""
    ad = {"oyun": "games", "kitap": "books", "podcast": "now"}[w]
    ilk = DOLU[w][ad][0]
    return {**DOLU[w], ad: [{**ilk, "id": f"k{i}", "name": f"{ilk['name']} {i + 1}", **({"cover": a} if a else {})} for i, a in enumerate(adresler)]}


KUTULAR = """(() => { const y = (e) => e.getBoundingClientRect(), k = document.querySelector('.eserkapak'); if (!k.offsetHeight) return null; const r = y(k);
  return { en: r.width, boy: r.height, icerde: r.left >= 4 && r.top >= 30 && r.bottom <= innerHeight, ayri: [...document.querySelectorAll('.eserad, .eserdurum, .sahne button, .sahne input, .eserorta > .fig')].filter((e) => y(e).height).every((e) => { const q = y(e); return q.left >= r.right + 4 || q.top >= r.bottom + 4; }),
    tasma: [document.documentElement.scrollWidth - innerWidth, document.documentElement.scrollHeight - innerHeight] }; })()"""


@chrome
@pytest.mark.parametrize("w,boy", (("oyun", 306), ("kitap", 291), ("podcast", 331)))
@pytest.mark.parametrize("en", (354, 417, 700))
def test_a_work_shows_its_cover_beside_its_name(ac, resimler, w, boy, en):
    t = ac(w, kapakli(w, "https://a.example.com/bir.jpg?imza=1", "https://a.example.com/iki.jpg?imza=1"), en=en)
    t.olcu(en, boy)
    t.bekle("document.querySelector('.eserkapak').offsetHeight > 60 && document.querySelector('.eserkapak img').complete", 5)
    time.sleep(0.3)
    k = t.js(KUTULAR)
    assert k["icerde"] and k["ayri"] and k["tasma"] == [0, 0] and k["en"] >= 80 and k["boy"] >= 100, k
    ad = "document.querySelector('.eserad').textContent"
    assert t.js(ad).endswith(" 1")
    t.js("document.querySelector('[aria-label=sonraki]').click()")
    assert t.js(ad).endswith(" 2") and t.js("__istenen.at(-1)").startswith("https://a.example.com/iki.jpg")
    t.js("document.querySelector('[aria-label=sonraki]').click()")
    assert t.js(ad).endswith(" 1")   # and round again
    assert hatasiz(t) == []


@chrome
def test_the_same_cover_is_not_loaded_again_when_only_its_signature_changed(ac, resimler):
    ilk = json.dumps(kapakli("oyun", "https://a.example.com/bir.jpg?imza=1"))
    t = ac("oyun", None, sahte=f"""let n = 0; globalThis.fetch = async () => new Response(JSON.stringify({{ state: JSON.parse({json.dumps(ilk)}.replace('imza=1', 'imza=' + ++n)) }}), {{ status: 200 }}); globalThis.__n = () => n;""")
    t.bekle("document.querySelector('.eserkapak').offsetHeight > 60")
    t.js("document.dispatchEvent(new Event('visibilitychange'))")
    t.bekle("__n() >= 2")
    time.sleep(0.2)
    assert t.js("__istenen.length") == 1 and t.js("[...document.querySelectorAll('.cevir')].map((b) => b.offsetHeight)") == [0, 0]   # one game: nothing to turn to


@chrome
@pytest.mark.parametrize("kapak", ("https://a.example.com/yok.jpg", "javascript:alert(1)", "http://a.example.com/x.jpg", ""))
def test_without_a_cover_that_can_be_shown_the_drawing_has_the_room(ac, resimler, kapak):
    t = ac("kitap", kapakli("kitap", kapak), en=417)
    time.sleep(0.6)
    assert t.js(KUTULAR) is None and t.js("document.querySelector('.eserorta > .fig').getBoundingClientRect().height") > 120
    assert (t.js("__istenen.length") == 0) == (not kapak.startswith("https:"))


@chrome
@pytest.mark.parametrize("en", (354, 417))
def test_a_long_name_beside_a_cover_is_not_broken_inside_a_word(ac, resimler, en):
    durum = kapakli("oyun", "https://a.example.com/bir.jpg", "https://a.example.com/iki.jpg")
    durum["games"][0]["name"] = "Karanlıktakiler ve Unutulmuş Denizfenerleri"
    t = ac("oyun", durum, en=en)
    t.olcu(en, 306)
    t.bekle("document.querySelector('.eserkapak').offsetHeight > 60")
    time.sleep(0.3)
    assert t.js("(() => { const a = document.querySelector('.eserad'); return [a.scrollWidth <= a.clientWidth + 1, getComputedStyle(a).overflowWrap, parseFloat(getComputedStyle(a).fontSize) >= 14, a.getBoundingClientRect().bottom <= document.querySelector('.eserdurum').getBoundingClientRect().top + 1]; })()") == [True, "normal", True, True]


ESERLER = {"oyun": ("Fener Yolu", "Oynadığın oyun yok"), "izle": ("Kuzey Feneri", "İzlediğin bir şey yok"),
           "kitap": ("Cam Bahçe", "Okuduğun kitap yok"), "podcast": ("Eski Saatler", "Kulaklıkta bir şey yok")}


@chrome
@pytest.mark.parametrize("w", [w for w in ESERLER if w != "izle"])
@pytest.mark.parametrize("en", (342, 760))
def test_that_there_is_no_work_is_said_beside_a_drawing_of_its_own(ac, w, en):
    t = ac(w, BOS[w], en=en)
    assert t.js("""[document.querySelector('.eserad').textContent, [...document.querySelectorAll('.eserorta > .fig')].filter((e) => e.getBoundingClientRect().height > 100).length, [...document.querySelectorAll('.sahne button, .sahne input')].filter((e) => e.offsetHeight).length]""") == [ESERLER[w][1], 1, 0]


@chrome
@pytest.mark.parametrize("w,boy", [("gezegen", 260), ("saat", 150), ("ay", 170), ("yil", 100), ("geri-sayim", 170), ("telefon", 260)])
@pytest.mark.parametrize("azalt", (False, True))
def test_the_small_widgets_show_their_drawing(tarayici, adres, w, boy, azalt):  # noqa: F811
    t = tarayici
    t.hatalar.clear(); t.olcu(320, boy, azalt=azalt)
    t.ac(f"{adres}hafiza/widget/?w={w}&tarih=2099-01-16&ad=Tatil&tema=notion&n={time.monotonic()}")
    t.bekle("document.querySelector('#widget svg')?.childElementCount > 0", 5)
    assert t.js("[document.documentElement.scrollWidth - innerWidth, document.documentElement.scrollHeight - innerHeight]") == [0, 0]
    assert hatasiz(t) == []


def test_panels_keep_the_panel_pages_promises():
    for yol in [*TUS.rglob("*.js"), *(TUS.parent / "widget").glob("*.js")]:
        js = yol.read_text(encoding="utf-8")
        if yol.name == "tema.js":   # it keeps one word, the name of the look
            assert re.findall(r"localStorage\.\w+\([^)]*\)", js) == ["localStorage.getItem(YER)", "localStorage.setItem(YER, t)"]
            js = js.replace("localStorage", "")
        for yasak in ("innerHTML", "console.", "localStorage", "sessionStorage", "document.cookie", "https://", "eval("):
            assert yasak not in js, (yol.name, yasak)
    adlar = set(re.findall(r"(\w+): \"\w+\"", (TUS / "tus.js").read_text(encoding="utf-8").split("const SIK")[0])) - {"raf", "sor"}   # two old addresses of the talk
    assert adlar - {"aliskanlik"} == {p.stem.removeprefix("sahne-") for p in TUS.glob("sahne-*.js")} - {"kit"}
    assert adlar - {"tema"} == set(DOLU) == set(BOS) == set(SOZ)


def test_every_drawing_a_scene_names_is_there():
    kod = "".join(y.read_text(encoding="utf-8") for y in [*TUS.glob("*.js"), *(TUS.parent / "widget").glob("*.js")])
    adlar = set(re.findall(r'cizim\("([\w-]+)"', kod)) | {a for x in re.findall(r'eserli\(([^)]*)\)', kod) for a in re.findall(r'"([\w-]+)"', x)[1:]}
    assert re.search(r"^  sohbet: ", (TUS / "karbon" / "sekil.js").read_text(encoding="utf-8"), re.M)   # the talk shows its drawing in this look alone
    adlar -= {"sohbet"}
    ek = (TUS / "notion" / "ek.js").read_text(encoding="utf-8")
    assert len(adlar) > 20 and not [a for a in adlar - {"gezegen"} if not re.search(rf'(?:^|[\s"]){a}"?: ', ek)]
    kuzu = {p.stem for p in (TUS / "kuzu" / "resim").glob("*.webp")}
    assert not adlar - kuzu and all(p.stat().st_size < 90_000 for p in (TUS / "kuzu" / "resim").glob("*.webp"))
    assert not list((TUS / "resim").glob("*.*"))   # the first look draws in code


@chrome
@pytest.mark.parametrize("w,no,yazi,basis,giden", (
    ("kitap", 1, "Nil Dağ", 'bul("main button", "Öne al").click()', {"action": "first", "book": "q2"}),
    ("kitap", 1, "Nil Dağ", 'bul("main button", "Başla").click()', {"action": "start", "book": "q1"}),
    ("kitap", 2, "/ 12 kitap", 'bul(".halkayazi").click(); await bekle(50); bul("main button", "24 kitap").click()', {"action": "goal", "books": 24}),
    ("oyun", 1, "Kum Şehri", 'bul("[aria-label^=Kum]").click(); await bekle(50); bul(".rafayr button", "Bitirdim").click()', {"action": "status", "game": "r2", "to": "done"}),
    ("izle", 1, "Uzun Yol", 'bul("main button", "İzledim").click()', {"action": "watched", "show": "s1"}),
    ("podcast", 1, "Balon", 'bul(".rafsec").click(); await bekle(50); bul(".rafic button").click()', {"action": "listen", "cast": "k1", "episode": "e1"}),
    ("podcast", 2, "Kısa Tarih", 'bul("main button", "Takip et").click()', {"action": "follow", "cast": "k2"}),
    ("podcast", 2, "Balon", 'bul("[aria-label=\'Balon 5 yıldız\']").click()', {"action": "rate", "item": "k1", "stars": 5})))
def test_the_views_of_a_shelf(ac, w, no, yazi, basis, giden):
    t = ac(w, None, en=354, sahte=GONDER % json.dumps(DOLU[w]))
    t.js(f"document.querySelectorAll('.sekme')[{no}].click()")
    t.bekle(f"document.body.innerText.includes({json.dumps(yazi)})", 5)
    assert t.js("[document.documentElement.scrollWidth - innerWidth, document.documentElement.scrollHeight - innerHeight]") == [0, 0] and t.js(TASAN) == []
    t.js("(async () => { %s %s; })()" % (YAZ, basis))
    t.bekle("__giden.length > 0", 5)
    assert t.js("__giden[0]") == giden and hatasiz(t) == []


@chrome
@pytest.mark.parametrize("tema", ("karbon", "ascii", "piksel"))
def test_with_nothing_on_the_podcasts_are_what_is_seen(ac, tema):
    gorunen = "[...document.querySelectorAll('main li')].filter((e) => e.offsetHeight).map((e) => e.textContent)"
    acik = "document.querySelector('.sekme[aria-pressed=true]').textContent"
    t = ac("podcast", {**DOLU["podcast"], "now": [], "queue": []}, en=354, tema=tema, kok="main > *")
    t.bekle("document.querySelector('.sekme[aria-pressed=true]')", 5)
    [balon] = t.js(gorunen)   # the podcast itself; its episodes come with a tap
    assert "Sırada" in t.js(acik) and "Balon" in balon
    t.js("document.querySelector('.rafsec').click()")
    assert ["Balon" in x for x in t.js(gorunen)] == [True, False] and "Kumun sesi" in t.js(gorunen)[1] and t.js(TASAN) == []
    t.js("[...document.querySelectorAll('.sekme')].find((e) => e.textContent.includes('Şimdi')).click()")
    assert "Şimdi" in t.js(acik) and hatasiz(t) == []
    t = ac("podcast", DOLU["podcast"], en=354, tema=tema, kok="main > *")
    t.bekle("document.querySelector('.sekme[aria-pressed=true]')", 5)
    assert "Şimdi" in t.js(acik) and hatasiz(t) == []


@chrome
@pytest.mark.parametrize("w,simdi", (("podcast", "now"), ("kitap", "books")))
def test_the_other_views_are_seen_while_nothing_is_on(ac, w, simdi):
    """The rule that empties an idle panel once hid the lists of its other views too."""
    gor = "[...document.querySelectorAll('.sekme')].map((e) => { e.click(); return [...document.querySelectorAll('main .raflist > li, main .raf > *')].filter((x) => x.offsetHeight).length; })"
    sayilar = []
    for durum in (DOLU[w], {**DOLU[w], simdi: []}):
        t = ac(w, durum, en=354, tema="karbon")
        t.bekle("document.querySelector('.sekme[aria-pressed=true]')", 5)
        sayilar.append(t.js(gor))
    dolu, bos = sayilar
    assert sum(dolu[1:]) and bos[1:] == dolu[1:]


@chrome
def test_a_shelf_of_an_older_server_has_no_views(ac):
    for w, eksik in (("kitap", "queue"), ("oyun", "shelf"), ("izle", "soon"), ("podcast", "casts")):
        t = ac(w, {k: v for k, v in DOLU[w].items() if k != eksik}, en=354)
        assert t.js("[...document.querySelectorAll('.sekme')].filter((e) => e.offsetHeight).length") == (2 if w == "podcast" else 0) and hatasiz(t) == []


@chrome
def test_what_was_finished_asks_for_stars_once(ac):
    t = ac("kitap", None, en=354, sahte=GONDER % json.dumps({**DOLU["kitap"], "books": [], "rate": {"id": "b9", "name": "Cam Bahçe"}}))
    t.bekle("document.querySelector('.puansor')?.offsetHeight > 20", 5)
    t.js("document.querySelectorAll('.puansor .puan button')[3].click()")
    t.bekle("__giden.length > 0", 5)
    assert t.js("__giden[0]") == {"action": "rate", "item": "b9", "stars": 4}


# The talk with the agents: a server that keeps what was sent, answers when it is told to (`cevapla`) and may turn a message down.
AJAN = """{ globalThis.__giden = []; globalThis.__d = %s; globalThis.__yok = false; const kim = (id) => __d.agents.find((a) => a.id === id);
  globalThis.cevapla = (metin) => { for (const a of __d.agents) for (const x of a.talk) if (x.status === "working") Object.assign(x, { status: "done", answer: metin }); __d.busy = false; };
  globalThis.fetch = async (u, o) => { if (o?.method === "POST" && !String(u).endsWith("/theme")) { const { id, ...a } = JSON.parse(o.body); __giden.push(a); await new Promise((r) => setTimeout(r, 250));
    if (__yok) return new Response(JSON.stringify({ error: "Ajana ulaşılamadı." }), { status: 502 });
    if (a.action === "clear") kim(a.agent).talk = []; else { kim(a.agent).talk.push({ id, text: a.text, about: __d.tasks.find((t) => t.id === a.task)?.name || "", status: "working", answer: "", date: __d.today, time: "09:00" }); __d.busy = true; } }
    return new Response(JSON.stringify({ state: __d }), { status: 200 }); } }"""
SOZLER = "[...document.querySelectorAll('.soz')].map((e) => e.innerText.replace(/\\s+/g, ' ').trim())"
TUSLA = "document.querySelector('.yazar textarea').dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', shiftKey: %s, bubbles: true, cancelable: true }))"


def _yazdir(t, metin):
    t.js("(() => { %s yaz(document.querySelector('.yazar textarea'), %s); })()" % (YAZ, json.dumps(metin)))


@pytest.fixture
def konus(ac):
    def _ac(durum=SOHBET, en=880, **ek):
        t = ac("ajan", None, en=en, sahte=AJAN % json.dumps(durum), **ek)
        t.bekle("document.querySelector('.kim') && document.querySelector('.yazar')", 5)
        return t
    return _ac


@chrome
def test_what_is_said_stands_there_at_once_and_the_answer_comes_under_it(konus):
    t = konus(tema="karbon")
    assert t.js(SOZLER)[-1].endswith("Masa") and t.js("document.querySelectorAll('.gun_').length") == 2
    _yazdir(t, "Yarın sabah\ndişçiyi ara")
    t.js(TUSLA % "true")
    assert t.js("__giden.length") == 0   # with shift it is a new line
    t.js(TUSLA % "false")
    son = t.js(SOZLER)
    assert son[-2].startswith("Yarın sabah dişçiyi ara") and son[-1] == "Nara çalışıyor"   # before the server has said anything
    assert t.js("document.querySelector('.yazar textarea').value") == ""
    t.bekle("document.querySelectorAll('.ben').length === 3 && document.querySelector('.kim .noktalar')", 5)
    assert t.js("__giden") == [{"action": "send", "agent": "n", "text": "Yarın sabah\ndişçiyi ara"}]
    t.js("cevapla('Yazdım.\\n1. Dişçi, **10.00**')")
    t.bekle("document.querySelector('.soz:last-child').innerText.includes('Dişçi, 10.00')", 9)
    assert t.js("document.querySelectorAll('.calisan').length") == 0 and t.js("document.querySelectorAll('.ben').length") == 3
    assert t.js("(() => { const s = document.querySelector('.sozler'); return s.scrollHeight - s.scrollTop - s.clientHeight; })()") < 3
    assert hatasiz(t) == []


@chrome
def test_words_that_did_not_arrive_come_back_into_the_box(konus):
    t = konus()
    t.js("__yok = true")
    _yazdir(t, "Bunu unutma")
    t.js("document.querySelector('.yolla').click()")
    t.bekle("document.querySelector('.yazar textarea').value === 'Bunu unutma'", 5)
    assert len(t.js(SOZLER)) == 4 and "ulaşılamadı" in t.js("document.getElementById('haber').textContent")


@chrome
def test_each_agent_has_a_talk_of_its_own_and_an_empty_one_offers_lines(konus):
    t = konus(en=360)
    t.js("document.querySelectorAll('.kim')[1].click()")
    assert t.js(SOZLER) == [] and t.js("document.querySelector('.ilk_').textContent") == "Ne izledim?"
    t.js("document.querySelector('.ilk_').click()")
    t.bekle("document.querySelector('.ben')", 5)
    assert t.js("__giden[0]") == {"action": "send", "agent": "o", "text": "Ne izledim?"}
    assert t.js("document.documentElement.scrollWidth - innerWidth") == 0
    t = konus(SUSKUN)
    t.js("document.querySelectorAll('.ilk_')[1].click()")   # a line that waits for its end
    assert t.js("[document.querySelector('.yazar textarea').value, __giden.length]") == ["Yarın için bir görev yaz: ", 0]


@chrome
def test_a_new_talk_is_asked_for_twice(konus):
    t = konus()
    t.js("[...document.querySelectorAll('#yan button')][0].click()")
    assert t.js("[__giden.length, document.querySelector('#yan button').textContent]") == [0, "Burası boşalsın mı?"]
    t.js("document.querySelector('#yan button').click()")
    t.bekle("document.querySelectorAll('.soz').length === 0 && document.querySelector('.ilk_')", 5)
    assert t.js("__giden") == [{"action": "clear", "agent": "n"}]


@chrome
def test_a_waiting_task_is_handed_to_the_talk(konus):
    """"Ajana sor" beside a task (sahne-bekleyen.js) asks over the channel, and the talk says that it has it."""
    t = konus()
    t.js("""globalThis.__aldi = []; const k = new BroadcastChannel("council-sor"); k.onmessage = (e) => { if (e.data.aldi) __aldi.push(e.data.aldi); }; k.postMessage({ sor: "yok" }); k.postMessage({ sor: "t2" }); 0""")
    t.bekle("document.querySelector('.konu_')?.innerText.includes('Tatil günü') && __aldi.length", 5)
    assert t.js("__aldi") == ["t2"]
    t.js("[...document.querySelectorAll('.hakkinda .sec')].at(-1).click()")
    t.bekle("document.querySelector('.ben .konu')", 5)
    assert t.js("__giden[0]") == {"action": "send", "agent": "n", "text": "İlk adım ne?", "task": "t2"} and t.js("document.querySelector('.hakkinda').hidden") is True


@chrome
def test_an_answer_of_an_agent_is_only_words(konus):
    """What an agent writes never becomes a part of the page."""
    kotu = "<img src=x onerror=alert(1)> [aç](javascript:alert(1)) **<b>x</b>**"
    durum = {**SOHBET, "agents": [{**SOHBET["agents"][0], "talk": [{**SOHBET["agents"][0]["talk"][0], "answer": kotu}]}]}
    t = konus(durum)
    assert t.js("[document.querySelector('.o .balon').textContent, document.querySelectorAll('main img, main a, main script').length]") == [kotu.replace("**", ""), 0]


@chrome
def test_an_agent_that_takes_no_messages_says_so(konus):
    t = konus({**SUSKUN, "agents": [{**SUSKUN["agents"][0], "ready": False}]})
    assert t.js("[document.querySelector('.yazar textarea').placeholder, document.querySelector('.yazar textarea').disabled, document.querySelector('.yolla').disabled]") == ["Nara şu an mesaj almıyor", True, True]


@chrome
@pytest.mark.parametrize("w", ["raf", "sor"])
def test_the_two_small_boxes_have_become_the_talk(ac, w):
    t = ac(w, SOHBET, en=880)
    t.bekle("document.querySelector('.yazar textarea')", 5)
    assert t.js("document.getElementById('baslik').textContent") == "Ajanım"


@chrome
@pytest.mark.parametrize("en", [342, 880])
def test_a_day_of_the_calendar_tells_what_falls_on_it(ac, en):
    t = ac("takvim", DOLU["takvim"], en=en)
    gun, kapak = "[...document.querySelectorAll('.ayizgara button')]", "document.querySelector('.yuzic').innerText.split('\\n').filter(Boolean)"
    assert t.js(f"[{gun}.length, {gun}.filter((b) => !b.classList.contains('baska')).length, {gun}.findIndex((b) => b.classList.contains('bugun'))]") == [42, 31, 16]
    assert t.js(kapak) == ["11", "Mart", "Çarşamba", "Pazar alışverişi"]
    t.js(f"{gun}[20].click()")
    assert t.js(kapak) == ["15", "Mart", "Pazar, 4 gün sonra", "Ada"]
    bas(t, "Bugün")
    assert t.js(kapak)[0] == "11"
    ay, sonra = "document.querySelector('.ayad').textContent", "document.querySelector('[aria-label=\"sonraki ay\"]')"
    for ad in ("Nisan", "Mayıs", "Haziran"):
        t.js(f"{sonra}.click()")
        assert t.js(ay) == f"{ad} 2026"
    assert t.js(f"{sonra}.disabled") is True   # the server tells four months


HAREKET = [{"name": f"Hareket {i}", "sets": 3, "reps": "8–12", "muscle": "Sırt", "note": "", "kilos": [20, 22.5]} for i in range(6)]
HAFTA = {"today": g(0), "weekday": 2, "undo": False, "week": [
    {"day": i, "name": ["Kuvvet A / B", "Yürüyüş"][i % 2] if i < 6 else "", "program": "", "minutes": 30 if i % 2 else None, "done": i == 0,
     "note": "Düz bantta" if i % 2 else "", "part": "" if i % 2 or i == 6 else "Kuvvet A", "moves": [] if i % 2 or i == 6 else HAREKET} for i in range(7)]}


@chrome
@pytest.mark.parametrize("en", [310, 480, 700])
def test_a_day_of_the_training_is_looked_at_and_ticked(ac, en):
    t = ac("antrenman", None, en=en, sahte=f"""globalThis.yazilan = []; globalThis.fetch = async (u, o) => {{ if (o?.method === "POST") {{ const {{ id, ...b }} = JSON.parse(o.body); yazilan.push(b); }}
      return new Response(JSON.stringify({{ state: {json.dumps(HAFTA)} }}), {{ status: 200 }}); }}""")
    gunu, kutu, kapak = "[...document.querySelectorAll('.gunad')]", "[...document.querySelectorAll('.haftagun .ku')]", "[document.querySelector('.eserad').textContent, document.querySelector('.yuzic .alt').textContent]"
    t.bekle(f"{gunu}[0]?.getAttribute('aria-label') === 'Pazartesi: Kuvvet A'")
    assert t.js(kapak) == ["Kuvvet A", "Bugün, 6 hareket"]
    assert t.js("[...document.querySelectorAll('.hareket')].map((h) => h.children[0].textContent + ' ' + h.children[1].textContent)") == [f"Hareket {i} 3 × 8–12" for i in range(6)]
    assert t.js("document.querySelector('.hareket').textContent").endswith("20 / 22,5 kg")
    assert t.js("(() => { const l = document.querySelector('.hareketler').getBoundingClientRect(); return l.height > 90 && l.bottom <= innerHeight; })()")
    t.js(f"{gunu}[5].click()")   # a day is looked at by its name, also one that has not come
    assert t.js(kapak) == ["Yürüyüş", "Cumartesi, 30 dk"]
    assert t.js("document.querySelector('.notu').textContent") == "Düz bantta" and t.js("yazilan.length") == 0
    assert t.js(f"{kutu}.map((k) => k.localName)") == ["span", "button", "button", "span", "span", "span", "span"]   # and ticked by its box, once it has come
    t.js(f"{kutu}[1].click()")
    t.bekle("yazilan.length === 1 && ![...document.querySelectorAll('.haftagun button')].some((b) => b.disabled)")
    bas(t, "Bugün yaptım")
    t.bekle("yazilan.length === 2")
    assert t.js("yazilan") == [{"action": "done", "ago": 1}, {"action": "done"}]
    assert hatasiz(t) == []


@chrome
@pytest.mark.parametrize("w", [w for w in DOLU if w not in ("takvim", "hafiza", "planlar", "tarihler", "kisiler")])
@pytest.mark.parametrize("en", (354, 417, 897))
def test_what_a_press_did_is_told_off_the_buttons(ac, w, en):
    """Short or long, the plate stays inside the frame and covers nothing that can be pressed."""
    durum = json.dumps({**DOLU[w], "undo": True})
    t = ac(w, None, en=en, sahte=f"""globalThis.soz = "Yazıldı."; globalThis.fetch = async (u, o) => new Response(JSON.stringify(o?.method === "POST" ? {{ state: {durum}, error: soz }} : {{ state: {durum} }}), {{ status: o?.method === "POST" ? 409 : 200 }})""")
    t.bekle("document.getElementById('geri').offsetHeight > 0")
    for soz in ("Yazıldı.", "Bu kayıt başka bir yerde değiştirilmiş, sayfayı yenileyip tekrar dene."):
        t.js(f"soz = {json.dumps(soz)}; document.getElementById('geri').click()")
        t.bekle(f"document.getElementById('haber').textContent === {json.dumps(soz)}", 5)
        assert t.js("""(() => { const h = document.getElementById('haber').getBoundingClientRect(), k = [...document.querySelectorAll('header button, main button:not(.kapak), main input, main select')].filter((e) => e.offsetHeight).map((e) => { const r = e.getBoundingClientRect(), g = e.closest('.medgovde')?.getBoundingClientRect() || r;   // what is scrolled away is not covered
            return { left: r.left, right: r.right, top: Math.max(r.top, g.top), bottom: Math.min(r.bottom, g.bottom) }; });
          return [h.height > 12 && h.left >= 0 && h.right <= innerWidth && h.top >= 30 && h.bottom <= innerHeight, k.filter((r) => r.left < h.right && r.right > h.left && r.top < h.bottom && r.bottom > h.top).length]; })()""") == [True, 0], soz
        t.bekle("!document.getElementById('geri').disabled")


@chrome
def test_a_day_of_a_habit_is_ticked_where_it_stands(ac):
    """Today by the drawing or its box, a past day by its square (done, then excused, then empty); a day that has not come stays
    shut, also after a press."""
    t = ac("aliskanlik", None, en=897, sahte=f"""globalThis.yazilan = []; globalThis.fetch = async (u, o) => {{ if (o?.method === "POST") {{ const {{ id, ...b }} = JSON.parse(o.body); yazilan.push(b); }}
      return new Response(JSON.stringify({{ state: {json.dumps(DOLU["aliskanlik"])} }}), {{ status: 200 }}); }}""")
    gun = "[...document.querySelectorAll('.hafta7')].map((s) => [...s.children])"
    t.bekle(f"{gun}.length === 3")
    hal = f"{gun}.map((s) => s.map((b) => (b.disabled ? '-' : 'b') + (b.classList.contains('on') ? 1 : 0)).join(' '))"
    bekle = ["b1 b1 b0 -0 -0 -0 -0", "b1 b1 b1 -0 -0 -0 -0", "b1 b1 b0 -0 -0 -0 -0"]
    assert t.js(hal) == bekle and t.js("[...document.querySelectorAll('.alkart')].map((k) => k.classList.contains('v') && k.querySelector('.ku').classList.contains('on'))") == [False, True, False]
    for n, dugme in enumerate((f"{gun}[0][1]", f"{gun}[2][0]", "document.querySelectorAll('.kapak')[0]", "document.querySelectorAll('.alad .ku')[1]"), 1):
        t.js(f"{dugme}.click()")
        t.bekle(f"yazilan.length === {n} && JSON.stringify({hal}) === {json.dumps(json.dumps(bekle, separators=(',', ':')))}", 6)
    assert t.js("yazilan") == [{"action": "excuse", "habit": "h0", "ago": 1}, {"action": "excuse", "habit": "h2", "ago": 2}, {"action": "tick", "habit": "h0", "done": True}, {"action": "tick", "habit": "h1", "done": False}]
    assert hatasiz(t) == []


def test_every_picture_of_what_is_given_up_is_drawn():
    adlar = set(re.findall(r'"(b-[a-z]+)"', (TUS / "sahne-birak.js").read_text(encoding="utf-8")))
    cizilen = set(re.findall(r'^  "(b-[a-z]+)": ', (TUS / "karbon" / "sekil.js").read_text(encoding="utf-8"), re.M))
    assert "b-tirnak" in adlar and adlar == cizilen


@chrome
def test_what_is_given_up_stands_in_the_same_frame_as_the_habits(ac):
    """Two words beside the name turn one into the other, each with its own answer; a slip is told, and can be taken back where it
    was pressed."""
    bozuk = {**DOLU["birak"], "quits": [{**BIRAK[0], "streak": 0, "week": [True, True, False, None, None, None, None]}, *BIRAK[1:]]}
    t = ac("aliskanlik", None, en=417, sahte=f"""globalThis.yazilan = []; let q = {json.dumps(DOLU["birak"])}; globalThis.fetch = async (u, o) => {{ const ad = String(u).split("/").pop(); let note;
      if (o?.method === "POST") {{ const {{ id, ...b }} = JSON.parse(o.body); yazilan.push([ad, b]); q = b.on ? {json.dumps(bozuk)} : {json.dumps(DOLU["birak"])}; note = b.on ? "Sigara: 12 gün dayandın, yeniden başla." : "Geri alındı."; }}
      return new Response(JSON.stringify({{ note, state: ad === "quit" ? q : ad === "habit" ? {json.dumps(DOLU["aliskanlik"])} : {{}} }}), {{ status: 200 }}); }}""")
    adlar, sekme = "[...document.querySelectorAll('.alad .tek')].map((e) => e.textContent).join()", "[...document.querySelectorAll('header .sekme')]"
    t.bekle(f"{adlar} === 'Yürüyüş,Kitap,Gitar'")
    assert t.js(f"{sekme}.map((b) => [b.textContent, b.getAttribute('aria-pressed')])") == [["Yap", "true"], ["Bırak", "false"]]
    t.js(f"{sekme}[1].click()")
    t.bekle(f"{adlar} === 'Sigara,Instagram,Tırnak yemek' && {sekme}[1].getAttribute('aria-pressed') === 'true' && document.getElementById('baslik').textContent === 'Alışkanlıklar'")
    ilk = "document.querySelector('.alkart')"
    t.js(f"{ilk}.querySelector('.bitir').click()")
    t.bekle(f"{ilk}.querySelector('.buyuk').textContent.startsWith('0') && {ilk}.querySelector('.g7.bugun').classList.contains('bozuk') && document.getElementById('haber').textContent.includes('12 gün dayandın')", 6)
    t.js(f"{ilk}.querySelector('.bitir').click()")
    t.bekle(f"{ilk}.querySelector('.buyuk').textContent.startsWith('12')", 6)
    t.js(f"{sekme}[0].click()")
    t.bekle(f"{adlar} === 'Yürüyüş,Kitap,Gitar'")
    assert t.js("yazilan") == [["quit", {"action": "slip", "quit": "q0", "on": True}], ["quit", {"action": "slip", "quit": "q0", "on": False}]]
    assert t.js(TASAN) == [] and hatasiz(t) == []


@chrome
def test_the_arrow_beside_the_name_takes_the_last_press_back(ac):
    son = json.dumps({**DOLU["su"], "total": 700, "undo": False})
    t = ac("su", None, sahte=f"""globalThis.yazilan = []; globalThis.fetch = async (u, o) => {{ if (o?.method !== "POST") return new Response(JSON.stringify({{ state: {json.dumps(DOLU["su"])} }}), {{ status: 200 }});
      yazilan.push(JSON.parse(o.body).action); return new Response(JSON.stringify({{ state: {son}, note: "Geri alındı." }}), {{ status: 200 }}); }}""")
    t.bekle("document.getElementById('geri').offsetHeight > 0")
    t.js("document.getElementById('geri').click()")
    t.bekle("document.getElementById('geri').offsetHeight === 0 && document.querySelector('.buyuk').textContent.startsWith('700')", 6)
    assert t.js("yazilan") == ["undo"] and t.js("document.getElementById('haber').textContent") == "Geri alındı."
    assert hatasiz(t) == []


KOSE = ("uyku", "antrenman", "odeme", "tarihler", "bekleyen", "aliskanlik", "birak")


@chrome
@pytest.mark.parametrize("w,tema", [*((w, "karbon") for w in (*KOSE, "takvim", "kitap", "podcast", "suren", "kisiler")), *((w, "notion") for w in KOSE)])
def test_on_a_phone_the_corner_is_left_to_the_page_around(ac, w, tema):
    """Notion lays a button over the top right corner of a frame on a phone; nothing to press stands under it."""
    satirli = w not in ("takvim", "kitap", "podcast")   # these have no rows to edit, so no "Düzenle"
    durum = {**DOLU[w], "undo": True, **({"edit": []} if satirli else {})}
    t = ac(w, durum, en=354, tema=tema)
    t.olcu(354, 320, mobil=True)
    try:
        t.ac(f"{t.js('location.href').split('#')[0]}&tel=1#k=deneme")
        t.bekle("!!document.querySelector('.sahne')?.offsetHeight && matchMedia('(pointer: coarse)').matches")
        time.sleep(0.2)
        assert t.js("""(() => { const l = [...document.querySelectorAll('header button')].filter((e) => e.offsetWidth && !e.closest('#yan')).map((e) => e.getBoundingClientRect());
          return [l.length, Math.max(...l.map((r) => r.right)) <= innerWidth - 40, l.every((r) => r.left > document.getElementById('baslik').getBoundingClientRect().right - 1), document.documentElement.scrollWidth <= innerWidth]; })()""") == [2 if satirli else 1, True, True, True]
        # a block shown from another page has a wider button there, "View original"
        t.olcu(338, 360, mobil=True)
        time.sleep(0.2)
        orten = "[...document.querySelectorAll('header button')].map((e) => [e.textContent || e.title, e.getBoundingClientRect()]).filter(([, r]) => r.width && r.top < 34 && r.right > innerWidth - 112).map(([n]) => n)"
        assert t.js(orten) == []
        for _ in range(3 if w == "takvim" else 0):   # another month brings one more button
            t.js("document.querySelector('header .ayad').parentNode.lastElementChild.click()")
            time.sleep(0.1)
            assert t.js(orten) == []
        ad = {"odeme": ("ödemeler", "yaklaşan ödemeler"), "tarihler": ("tarihler", "yaklaşan tarihler"), "bekleyen": ("bekleyenler", "beni bekleyenler"),
              "kitap": ("kitap", "kitaplık"), "takvim": ("haziran", "takvim")}.get(w)
        if ad:   # a long name is short on a phone, and whole again where there is room; the calendar goes by its month
            gorunen = "document.getElementById('baslik').innerText.toLocaleLowerCase('tr')"
            assert t.js(gorunen) == ad[0]
            for en, sira in ((338, 0), (354, 1)):   # as narrow as on a phone it is short with a mouse too: a page on a computer does not tell its frames it plays a phone
                t.olcu(en, 360)
                time.sleep(0.2)
                assert t.js(gorunen) == ad[sira]
    finally:
        t.olcu(354, 320)


LISTE = {**DOLU["suren"], "undo": False, "edit": [
    {"id": "t0", "name": "Balkon bahçesi", "next": "Toprak al", "date": ""}, {"id": "t1", "name": "Fotoğraf arşivi", "next": "", "date": "2026-03-20"}]}
SUNUCU = """globalThis.__gelen = []; let S = %s; globalThis.fetch = async (u, o) => { const yanit = (c, status = 200) => new Response(JSON.stringify(c), { status });
  if (o?.method !== "POST") return yanit({ state: S });
  const { id, action, ...b } = JSON.parse(o.body); __gelen.push([action, b]);
  if (b.name === "Olmaz") return yanit({ error: "Bu görev zaten açık.", state: S }, 409);
  const edit = S.edit.map((x) => ({ ...x }));
  if (action === "edit") Object.assign(edit.find((x) => x.id === b.item), { ...b, item: undefined });
  if (action === "remove") edit.splice(edit.findIndex((x) => x.id === b.item), 1);
  if (action === "add") edit.push({ id: "yeni", next: "", date: "", ...b });
  S = { ...S, edit, tasks: edit.map((x) => ({ id: x.id, name: x.name, next: x.next, area: "", days: null })), undo: true };
  return yanit({ state: S, note: "Tamam." }); }""" % json.dumps(LISTE)
SATIR = "[...document.querySelectorAll('.duzliste button')]"
KUTU = "[...document.querySelectorAll('.duzform input')]"


def bas(t, yazi):
    t.js(f"[...document.querySelectorAll('button')].find((b) => b.offsetHeight && b.textContent === {json.dumps(yazi)}).click()")


@chrome
def test_rows_are_changed_added_and_taken_out_in_the_panel(ac):
    t = ac("suren", None, sahte=SUNUCU)
    bas(t, "Düzenle")
    t.bekle(f"{SATIR}.length === 2")
    assert t.js(f"{SATIR}.map((b) => b.innerText.replace(/\\n/g, ' '))") == ["Balkon bahçesi", "Fotoğraf arşivi 20.03.2026"]
    t.js(f"{SATIR}[0].click()")
    assert t.js(f"{KUTU}.map((i) => i.value)") == ["Balkon bahçesi", "Toprak al", ""] and t.js(f"document.activeElement === {KUTU}[0]")
    t.js(f"{KUTU}[2].value = '30 şubat'")
    bas(t, "Kaydet")
    assert "16.01.2027" in t.js("document.getElementById('haber').textContent") and t.js("__gelen.length") == 0
    t.js(f"{KUTU}[2].value = '3.4.2026'; {KUTU}[0].value = 'Teras bahçesi'; {KUTU}[0].dispatchEvent(new KeyboardEvent('keydown', {{ key: 'Enter', bubbles: true }}))")
    t.bekle(f"{SATIR}.length === 2")
    assert t.js("__gelen") == [["edit", {"item": "t0", "name": "Teras bahçesi", "date": "2026-04-03"}]]   # only what was changed is sent
    bas(t, "Yeni")
    t.js(f"{KUTU}[0].value = 'Olmaz'")
    bas(t, "Ekle")
    t.bekle("document.getElementById('haber').classList.contains('hata')")
    assert t.js(f"{KUTU}[0].value") == "Olmaz"   # turned down: what was typed is still there
    t.js(f"{KUTU}[0].value = 'Piyano'")
    t.bekle("![...document.querySelectorAll('.duzen button')].some((b) => b.disabled)")
    bas(t, "Ekle")
    t.bekle(f"{SATIR}.length === 3")
    t.js(f"{SATIR}[1].click()")
    bas(t, "Sil")
    t.bekle(f"{SATIR}.length === 2")
    assert t.js("__gelen.at(-1)") == ["remove", {"item": "t1"}]
    bas(t, "Bitti")
    t.bekle("[...document.querySelectorAll('.sahne .satir')].map((e) => e.innerText).join().includes('Piyano')")
    assert hatasiz(t) == []


@chrome
def test_an_open_form_is_left_as_typed_and_escape_leads_out(ac):
    t = ac("suren", None, sahte=SUNUCU)
    bas(t, "Düzenle")
    t.bekle(f"{SATIR}.length === 2")
    t.js(f"{SATIR}[1].click(); {KUTU}[1].value = 'yarım kal'")
    t.js("document.dispatchEvent(new Event('visibilitychange'))")   # the panel asks the server again
    time.sleep(0.4)
    assert t.js(f"{KUTU}[1].value") == "yarım kal"
    esc = "document.activeElement.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', bubbles: true }))"
    t.js(esc)
    assert t.js(f"{SATIR}.length") == 2
    t.js(f"{SATIR}[0].focus(); {esc}")
    t.bekle("!document.querySelector('.duzen') && document.activeElement.id === 'duzenle'")
    assert t.js("__gelen.length") == 0 and hatasiz(t) == []


@chrome
def test_a_row_written_in_the_list_is_soon_in_the_panel(ac):
    """The server says that the owner's list is being read: the panel asks again by itself."""
    eski, yeni = json.dumps(DOLU["suren"]), json.dumps({**DOLU["suren"], "tasks": isler("Piyano")})
    t = ac("suren", None, sahte=f"""let kac = 0; globalThis.fetch = async () => new Response(JSON.stringify(
      ++kac < 3 ? {{ state: {eski}, soon: true }} : {{ state: {yeni} }}), {{ status: 200 }}); globalThis.__kac = () => kac;""")
    t.bekle("[...document.querySelectorAll('.sahne .satir')].map((e) => e.innerText).join().includes('Piyano')", 6)
    time.sleep(1.8)
    assert t.js("__kac()") == 3   # and then no more


@chrome
@pytest.mark.parametrize("w", ("takvim", "hafiza", "antrenman", "kitap"))
def test_a_panel_without_rows_to_edit_has_no_edit_button(ac, w):
    assert ac(w, DOLU[w]).js("document.getElementById('duzenle').offsetHeight") == 0


@chrome
def test_the_past_half_year_is_only_looked_at(ac, adres):  # noqa: F811
    t = ac("suren", {**LISTE, "today": g(0), "weekday": 2, "goal": 60, "habits": [{"id": "h", "name": "Yürüyüş", "total": 1, "streak": 1, "best": 1, "days": [g(0)]}]})
    assert t.js("document.getElementById('duzenle').offsetHeight") > 0
    t.ac(f"{adres}hafiza/tus/?w=aliskanlik&gorunum=gecmis&tema=notion&n={time.monotonic()}#k=deneme")
    t.bekle("document.querySelectorAll('.kareler i.on').length === 1")
    assert t.js("document.getElementById('duzenle').offsetHeight") == 0


@chrome
@pytest.mark.parametrize("en,boy", ((231, 320), (390, 291), (1711, 320)))
@pytest.mark.parametrize("w,ad", (("suren", "Devam edenler"), ("antrenman", "Antrenman"), ("kitap", "Kitaplık"), ("aliskanlik", "Alışkanlıklar")))
def test_the_name_and_what_can_be_done_stand_over_the_panel(ac, w, ad, en, boy):
    """In one row; only the two words of the habits stand in a second one where the frame is narrow."""
    t = ac(w, {**DOLU[w], "undo": True, "edit": []}, en=en)
    t.olcu(en, boy)
    time.sleep(0.3)
    assert t.js("document.getElementById('baslik').innerText") == ("Kitap" if w == "kitap" and en <= 345 else ad)
    assert t.js("""(() => { const R = (e) => e.getBoundingClientRect(), ust = R(document.querySelector('header')), iki = innerWidth <= 400 && !!document.querySelector('.ikizli'), ic = [...document.querySelectorAll('header > *')].filter((e) => e.offsetWidth).map(R).sort((a, b) => Math.abs(a.top - b.top) > 15 ? a.top - b.top : a.left - b.left), alt = [...document.querySelectorAll('.buyuk, .eserad, .alad, main button')].filter((e) => e.offsetHeight).map(R);
      return [ust.top >= 0, ust.right <= innerWidth, ust.height <= (iki ? 64 : 46), ic.every((r, i) => r.left >= 0 && r.right <= innerWidth && (!i || r.left >= ic[i - 1].right - 1 || (iki && r.top >= ic[i - 1].bottom - 1))), alt.every((r) => r.top >= Math.max(...ic.map((q) => q.bottom)) - 1)]; })()""") == [True] * 5
    assert t.js("document.getElementById('geri').offsetHeight") > 0


@chrome
@pytest.mark.parametrize("yol", ("hafiza/tus/?w=suren", "hafiza/widget/?w=saat"))
def test_an_open_page_loads_a_newer_version_of_itself(ac, adres, yol):  # noqa: F811
    """Unless something would be lost by it; and it stays as it is while the site is the same or does not answer."""
    t = ac("suren", DOLU["suren"])
    t.ac(f"{adres}{yol}&tema=notion&n={time.monotonic()}#k=deneme")
    js = t.js("document.querySelector('script[type=module]').src")
    bu = re.search(r"varlik/([0-9a-f]{10})/", js).group(1)
    t.js(f"""globalThis.__eski = true; globalThis.__bos = false; globalThis.__yanit = 'varlik/{bu}/'; globalThis.__soran = 0;
      globalThis.fetch = async (u) => {{ if (u !== location.pathname) return new Response(JSON.stringify({{ state: {json.dumps(DOLU['suren'])} }})); __soran++; if (__yanit === null) throw new Error(); return new Response(__yanit); }};
      import({json.dumps(js.rsplit('/', 1)[0] + '/tazele.js')}).then((m) => m.tazele(() => globalThis.__bos, 60))""")
    for yanit, bos_ in (("__yanit", "true"), ("null", "true"), ("'<p>bakım</p>'", "true"), ("'varlik/0123456789/js/tus.js'", "false")):
        t.js(f"__yanit = {yanit}; __bos = {bos_}; __soran = 0")
        t.bekle("__soran > 2", 3)
        assert t.js("globalThis.__eski") is True
    t.js("__bos = true")
    t.bekle("!globalThis.__eski", 4)


@chrome
def test_the_name_leads_to_the_page_named_in_the_address(ac, adres):  # noqa: F811
    t = ac("suren", DOLU["suren"])
    assert t.js("document.getElementById('baslik').getAttribute('href')") is None
    t.ac(f"{adres}hafiza/tus/?w=suren&sayfa={'ab' * 16}&tema=notion&n={time.monotonic()}#k=deneme")
    t.bekle("!!document.getElementById('baslik')?.href", 10)
    assert t.js("(() => { const a = document.getElementById('baslik'); return [a.href, a.target]; })()") == [f"https://app.notion.com/p/{'ab' * 16}", "_top"]


@chrome
def test_a_long_message_is_read_to_its_end(ac):
    """What went wrong is told in full, over several lines where the panel is narrow, and stays."""
    soz = "Notion'dan yanıt gelmedi. Yazılmış olabilir; yeni değere bakmadan tekrar basma."
    t = ac("suren", None, en=231, sahte=f"globalThis.fetch = async (u, o) => new Response(JSON.stringify(o?.method === 'POST' ? {{ error: {json.dumps(soz)}, state: {json.dumps(DOLU['suren'])} }} : {{ state: {json.dumps(DOLU['suren'])} }}), {{ status: o?.method === 'POST' ? 502 : 200 }})")
    bas(t, "Bitti")
    t.bekle(f"document.getElementById('haber').textContent === {json.dumps(soz)}", 5)
    assert t.js("(() => { const h = document.getElementById('haber'), r = h.getBoundingClientRect(); return [h.scrollWidth <= h.clientWidth + 1, h.scrollHeight <= h.clientHeight + 1, r.height > 30, document.documentElement.scrollHeight - innerHeight <= 4, r.right <= innerWidth]; })()") == [True] * 5


@chrome
def test_the_past_of_four_habits_fits_the_frame_of_the_owners_page(ac, adres):  # noqa: F811
    """Four habits stand side by side and end inside the frame (1247 by 320); nothing of the last one is below its edge."""
    ad = ["Yürüyüş", "Kitap", "Gitar", "Resim"]
    t = ac("suren", {**LISTE, "today": g(0), "weekday": 2, "goal": 60, "habits": [{"id": f"h{i}", "name": a, "total": 1, "streak": 1, "best": 1, "days": [g(0)]} for i, a in enumerate(ad)]})
    t.olcu(1247, 320)
    t.ac(f"{adres}hafiza/tus/?w=aliskanlik&gorunum=gecmis&tema=notion&n={time.monotonic()}#k=deneme")
    t.bekle("document.querySelectorAll('.gecmis .gecm').length === 4")
    time.sleep(0.3)
    kutular = t.js("[...document.querySelectorAll('.gecmis .gecm')].map((e) => { const r = e.getBoundingClientRect(); return [Math.round(r.top), r.bottom <= innerHeight, r.right <= innerWidth]; })")
    assert len({k[0] for k in kutular}) == 1 and all(k[1] and k[2] for k in kutular), kutular


GONDER = """globalThis.__giden = []; const durum = %s; globalThis.fetch = async (u, o) => { if (o?.method === "POST" && !String(u).endsWith("/theme")) { const { id, ...a } = JSON.parse(o.body); __giden.push(a); }
  return new Response(JSON.stringify({ state: durum }), { status: 200 }); }"""
YAZ = """const yaz = (e, v) => { e.value = v; e.dispatchEvent(new Event("input", { bubbles: true })); }, sade = (y) => y.toLocaleLowerCase("tr").replace(/^[\\[\\s]+/, ""), bul = (s, m) => [...document.querySelectorAll(s)].find((e) => e.offsetHeight && (!m || sade(e.textContent).startsWith(sade(m)))), bekle = (ms) => new Promise((r) => setTimeout(r, ms));"""
BAS = {   # what is pressed, and what COUNCIL is sent for it: the same words panels.py and panels_more.py take
    "sinav": ('bul("button.cevap", "").click()', {"action": "answer", "question": "s1", "choice": 0}),
    "bugun": ('bul("button", "Yarın").click()', {"action": "later", "item": "i"}),
    "sayac": ('bul("button", "Başla").click()', {"action": "start", "habit": "h1", "minutes": 10}),
    "sabah": ('bul("button", "Göğüs").click()', {"action": "sign", "value": "Göğüs ağrısı"}),
    "gunluk": ('yaz(bul("textarea, main input"), "Bugün güneş vardı."); bul("button", "Kaydet").click()', {"action": "write", "text": "Bugün güneş vardı."}),
    "su": ('bul("button", "250").click()', {"action": "add", "kind": "water", "ml": 250}),
    "oyun": ('bul(".haftasi").click(); await bekle(50); bul("button", "12 sa").click()', {"action": "limit", "hours": 12}),
    "kitap": ('bul("[aria-label^=Beğendiğin]").click(); await bekle(50); yaz(bul("main input[aria-label^=Beğendiğin], main input"), "Deniz sakindi."); bul("button", "Yaz").click()', {"action": "quote", "book": "b", "text": "Deniz sakindi."}),
    "bekleyen": ('bul(".isyazi").click(); await bekle(50); bul("button", "Yarın").click()', {"action": "later", "task": "t0", "to": "tomorrow"}),
    "tarihler": ('bul("button.satir").click(); await bekle(50); [...document.querySelectorAll(".adimlar button.ku")][1].click()', {"action": "step", "item": "d1", "step": 1}),
    "odeme": ('[...document.querySelectorAll(".acilir")][1].click(); await bekle(50); bul("button", "Her ay").click()', {"action": "repeat", "pay": "y2", "on": True}),
    "takvim": ('bul(".gun.bugun").click(); await bekle(50); bul("button", "İzinliyim").click()', {"action": "off", "date": g(0), "on": True}),
    "butce": ('bul("header button", "Harcamalar").click(); await bekle(50); bul(".acilir").click(); await bekle(50); yaz(bul("main input"), "1.250,50"); bul("button", "Kaydet").click()', {"action": "fix", "item": "s1", "amount": 1250.5}),
    "market": ('bul("header button", "Fiş").click(); await bekle(50); yaz(bul("main input"), "385"); bul("button", "Bütçeden").click()', {"action": "receipt", "amount": 385}),
    "saglik": ('bul("header button", "Tahliller").click(); await bekle(50); const k = [...document.querySelectorAll("main input")].filter((e) => e.offsetHeight); yaz(k[0], "Demir"); yaz(k[1], "81,5"); bul("button", "Yaz").click()', {"action": "lab", "name": "Demir", "value": 81.5}),
    "podcast": ('bul("header button", "Sırada").click(); await bekle(50); bul("main button", "Dinle").click()', {"action": "listen", "cast": "k1"}),
    "hafiza": ('yaz(bul("main input"), "toprak"); bul("main input").dispatchEvent(new KeyboardEvent("keydown", { key: "Enter", bubbles: true }))', {"action": "search", "query": "toprak"}),
    "aliskanlik": ('bul(".g7.on").click()', {"action": "excuse", "habit": "h0", "ago": 2}),
    "birak": ('bul(".g7.on").click()', {"action": "slip", "quit": "q0", "on": True, "ago": 2}),
    "medya": ('bul("[aria-label^=\'Kuzey Feneri: 1. sezon 5\']").click()', {"action": "seen", "item": "d", "season": 1, "number": 5}),
    "ajan": ('yaz(bul("main textarea"), "Kum Şehri oyununu ekle"); bul("[aria-label=Gönder]").click()', {"action": "send", "agent": "n", "text": "Kum Şehri oyununu ekle"}),
}


@chrome
@pytest.mark.parametrize("w", BAS)
def test_each_press_says_what_the_server_understands(ac, w):
    basis, giden = BAS[w]
    t = ac(w, None, en=880 if w in ("bekleyen", "takvim", "aliskanlik", "birak", "hafiza", "sinav", "medya", "ajan") else 417, sahte=GONDER % json.dumps(DOLU[w]))
    t.js("(async () => { %s %s; })()" % (YAZ, basis))
    t.bekle("__giden.length > 0", 5)
    assert t.js("__giden[0]") == giden
    assert hatasiz(t) == []


# ---------------------------------------------------------------- what is written on a work, and the accounts

YAZILAN = {"film": {"review": {"good": "Işık", "bad": "", "text": ""}, "sections": [{"at": 0, "title": "Sahneler", "as": "list", "items": [{"text": "İskele"}]}], "photos": []},
           "game": {"review": {"good": "", "bad": "", "text": ""}, "sections": [{"at": 0, "title": "Hedefler", "as": "todo", "items": [{"text": "Fenerleri yak", "done": False}]}], "photos": []},
           "book": {"review": {"good": "", "bad": "", "text": ""}, "sections": [], "quotes": [{"text": "Deniz sakindi.", "page": 12}], "photos": []}}
ACIK = {"film": {"cells": [{"name": "where", "label": "Nerede", "as": "select", "value": None, "options": ["Ev", "Sinema"]}]},
        "game": {"cells": [], "told": True, "won": 1, "achievements": [{"id": "a", "name": "Usta", "text": "", "won": True, "at": g(-3)}, {"id": "b", "name": "Çırak", "text": "", "won": False}]}, "book": {"cells": []}}
ESER = """globalThis.__giden = []; { const durum = %s, acik = %s, yazi = %s; globalThis.fetch = async (u, o) => { const a = o?.method === "POST" ? JSON.parse(o.body) : {}; delete a.id;
  if (a.action && !["show", "words"].includes(a.action) && !String(u).endsWith("/theme")) __giden.push(a);
  return new Response(JSON.stringify({ state: { ...durum, ...(a.action === "show" ? { open: acik } : a.action === "words" ? { words: yazi } : {}) } }), { status: 200 }); } }"""


def eser(ac, kind, no, en=880):
    w = next(x for x in MEDYA["works"] if x["id"] == no)
    t = ac("medya", None, en=en, sahte=ESER % tuple(json.dumps(x) for x in (MEDYA, {**w, **ACIK[kind]}, YAZILAN[kind])))
    t.js("[...document.querySelectorAll('.medsek')].find((e) => e.dataset.k === 'tur-%s').click()" % kind)
    t.bekle("document.querySelector('.medgovde [data-k$=\"-%s\"]')" % no, 5)
    t.js("document.querySelector('.medgovde [data-k$=\"-%s\"]').click()" % no)
    t.bekle("document.querySelector('.medses textarea')", 5)
    return t


@chrome
@pytest.mark.parametrize("kind,no,basis,giden", (
    ("film", "f", 'yaz(document.querySelector(".m-text textarea"), "Güzeldi."); await bekle(50); bul("button", "Kaydet").click()', {"action": "review", "item": "f", "voice": "text", "text": "Güzeldi."}),
    ("film", "f", 'bul("button", "Sinema").click()', {"action": "set", "item": "f", "cell": "where", "value": "Sinema"}),
    ("film", "f", 'bul("button", "İzledim").click()', {"action": "status", "item": "f", "to": "done"}),
    ("film", "f", 'yaz(bul(".medform input"), "Son sahne"); bul("button", "Ekle").click()', {"action": "note", "item": "f", "at": 0, "text": "Son sahne"}),
    ("game", "o", 'bul("[aria-label^=Fenerleri]").click()', {"action": "tick", "item": "o", "at": 0, "item_at": 0, "text": "Fenerleri yak"}),
    ("book", "b", 'const k = [...document.querySelectorAll(".medform input")]; yaz(k[0], "Cam kırıldı."); yaz(k[1], "41"); bul("[aria-label=\'Alıntı ekle\']").click()', {"action": "quote", "item": "b", "text": "Cam kırıldı.", "page": 41})))
def test_what_is_written_on_a_work(ac, kind, no, basis, giden):
    t = eser(ac, kind, no)
    t.js("(async () => { %s %s; })()" % (YAZ, basis))
    t.bekle("__giden.length > 0", 5)
    assert t.js("__giden[0]") == giden and hatasiz(t) == []


@chrome
def test_a_film_is_never_half_seen_and_an_account_tells_what_was_won(ac):
    t = eser(ac, "film", "f")
    assert t.js("[...document.querySelectorAll('.medhal button')].map((e) => e.textContent)") == ["İzleyeceğim", "İzledim", "Bıraktım"]
    t = eser(ac, "game", "o")
    assert t.js("document.querySelector('.medodul').querySelectorAll('button').length") == 0 and "1 / 2" in t.js("document.querySelector('main').textContent")
    t = eser(ac, "game", "l")
    assert "Bitirdim" not in t.js("document.querySelector('.medhal').textContent")


@chrome
def test_a_work_shows_the_others_of_its_series_and_a_kind_its_series(ac):
    yan = "[...document.querySelectorAll('.medayni .medafis')].map((e) => [e.querySelector('b').textContent, e.querySelector('.medrozet')?.textContent || '', e.getAttribute('aria-current') || ''])"
    t = eser(ac, "book", "b")
    assert t.js(yan) == [["Uzak Kıyı", "1", ""], ["Cam Bahçe", "2", "true"], ["Mavi Orman", "", ""]]
    t.js("document.querySelector('.medayni .medafis').click()")
    t.bekle("document.querySelector('.medad h1').textContent === 'Uzak Kıyı'", 5)
    t.js("document.querySelector('.medsek[data-k=tur-book]').click()")
    t.bekle("document.querySelector('[data-k=hap-seri]')", 5)
    t.js("document.querySelector('[data-k=hap-seri]').click()")
    assert t.js("[...document.querySelectorAll('.medgovde .medbolum')].map((e) => [e.querySelector('h2').textContent, e.querySelectorAll('.medafis').length])") == [["Cam Kıyılar", 2]]
    t = eser(ac, "film", "f")
    assert t.js(yan) == [] and hatasiz(t) == []


@chrome
def test_the_name_a_series_begins_with_is_said_once(ac):
    l = [{"id": f"s{i}", "kind": "book", "name": ad, "is": "wish", "saga": "Cam Kıyılar", "part": i} for i, ad in enumerate(("Cam Kıyılar ve Kum", "Cam Kıyılar: Uzak Ada", "Cam Kıyılar 3", "Öteki"), 1)]
    t = ac("medya", None, tema="karbon", sahte=ESER % tuple(json.dumps(x) for x in ({**MEDYA, "works": l}, {**l[0], "cells": []}, YAZILAN["book"])))
    t.js("document.querySelector('.medsek[data-k=tur-book]').click()")
    t.bekle("document.querySelector('[data-k=hap-seri]')", 5)
    t.js("document.querySelector('[data-k=hap-seri]').click()")
    assert t.js("[...document.querySelectorAll('.medgovde .medafis b')].map((e) => e.textContent)") == ["Kum", "Uzak Ada", "Cam Kıyılar 3", "Öteki"]
    assert t.js("document.querySelector('.medgovde .medafis').title") == "Cam Kıyılar ve Kum" and hatasiz(t) == []


@chrome
def test_words_not_saved_yet_outlive_a_redraw(ac):
    t = eser(ac, "film", "f")
    t.js("(async () => { %s yaz(document.querySelector('.m-text textarea'), 'Yarım'); bul('button', 'Sinema').click(); })()" % YAZ)
    t.bekle("document.querySelector('.medsecim [aria-pressed=true]')", 5)
    assert t.js("document.querySelector('.m-text textarea').value") == "Yarım"


@chrome
def test_a_picture_is_made_small_before_it_is_sent(ac):
    t = eser(ac, "film", "f")
    t.js("""(async () => { const c = document.createElement("canvas"); c.width = 3200; c.height = 1000; c.getContext("2d").fillRect(0, 0, 900, 900); const b = await new Promise((r) => c.toBlob(r, "image/png"));
      const s = new DataTransfer(), i = document.querySelector("input[type=file]"); s.items.add(new File([b], "a.png", { type: "image/png" })); i.files = s.files; i.dispatchEvent(new Event("change")); })()""")
    t.bekle("__giden.length > 0", 8)
    assert t.js("(async () => { const a = __giden[0], r = new Image(); r.src = 'data:image/jpeg;base64,' + a.data; await r.decode(); return [a.action, r.width, r.height, a.data.slice(0, 4)]; })()") == ["photo", 1600, 500, "/9j/"]


@chrome
def test_an_account_is_connected_and_its_key_leaves_the_page(ac):
    t = ac("medya", None, en=880, sahte=GONDER % json.dumps(MEDYA))
    t.js("(async () => { %s document.querySelector('[data-k=tur-hesap]').click(); await bekle(100); const k = [...document.querySelectorAll('.medform input')]; yaz(k[0], 'Ad#TR1'); yaz(k[1], 'uydurma-anahtar'); bul('button', 'Bağla').click(); })()" % YAZ)
    t.bekle("__giden.length > 0", 5)
    assert t.js("__giden[0]") == {"action": "connect", "place": "riot", "who": "Ad#TR1", "key": "uydurma-anahtar"}
    t.bekle("[...document.querySelectorAll('.medform input')].every((i) => !i.value)", 5)
    assert t.js("document.querySelector('.medform input[type=password]') !== null") and hatasiz(t) == []


@chrome
@pytest.mark.parametrize("tema", ("notion", "karbon"))
def test_in_a_tall_panel_the_answer_stands_beside_what_was_pressed(ac, tema):
    """The frame of all works is taller than a screen: at its foot nobody saw why an account was not connected."""
    t = ac("medya", None, en=940, boy=1800, tema=tema, sahte="""globalThis.fetch = async (u, o) => o?.method === "POST" && !String(u).endsWith("/theme")
      ? new Response(JSON.stringify({ error: "Böyle bir hesap bulunamadı." }), { status: 400 }) : new Response(JSON.stringify({ state: %s }), { status: 200 });""" % json.dumps(MEDYA))
    t.js("(async () => { %s document.querySelector('[data-k=tur-hesap]').click(); await bekle(100); const k = [...document.querySelectorAll('.medform input')]; yaz(k[0], 'ornek'); yaz(k[1], 'uydurma-anahtar-0'); const b = bul('button', 'Bağla'); b.focus(); b.click(); })()" % YAZ)
    t.bekle("document.getElementById('haber').textContent.includes('bulunamadı')", 5)
    fark = t.js("document.getElementById('haber').getBoundingClientRect().top - [...document.querySelectorAll('button')].find((b) => b.textContent === 'Bağla').getBoundingClientRect().bottom")
    assert 0 <= fark < 200
