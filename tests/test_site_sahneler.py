"""The drawn panels (site/tus/sahne-*.js, yolculuk.js) in a real browser: each draws its state, full or empty, wide or narrow, moving
or still, without an error and without spilling out of its frame. Every value here is made up."""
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
KALITE, ETKEN = ["Harika", "İyi", "Orta", "Kötü"], ["Kahve", "Ekran", "Yürüyüş"]
DOLU = {
    "aliskanlik": {"today": g(0), "weekday": 2, "goal": 60, "full": False, "habits": ALIS, "undo": False},
    "su": {"total": 900, "goal": 2400, "drinks": [], "kinds": ["water", "tea", "coffee"], "undo": True, "week": [{"date": g(i - 6), "ml": 300 * i} for i in range(7)]},
    "uyku": {"night": g(0), "bed": "23:40", "bed_ago": 600, "wake": "07:10", "wake_ago": 150, "minutes": 450, "quality": "Kötü", "factors": ["Kahve"], "options": {"quality": KALITE, "factors": ETKEN}, "next": None,
             "week": [{"date": g(i - 6), "minutes": 400 + 20 * i, "quality": "İyi"} for i in range(7)]},
    "oyun": {"games": [{"id": "a", "name": "Fener Yolu"}, {"id": "b", "name": "Kâğıt Liman"}], "running": None, "today": 1.25, "undo": True},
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
    "su": {"total": 0, "goal": None, "drinks": [], "kinds": ["water"], "undo": False, "week": []},
    "uyku": {"night": g(0), "bed": None, "bed_ago": None, "wake": None, "wake_ago": None, "minutes": None, "quality": None, "factors": [], "options": {"quality": KALITE, "factors": ETKEN}, "next": "bed", "week": [{"date": g(i - 6), "minutes": None, "quality": None} for i in range(7)]},
    "oyun": {"games": [], "running": None, "today": 0, "undo": False}, "kitap": {"books": []},
    "bekleyen": {"tasks": [], "undo": False}, "suren": {"tasks": [], "undo": False}, "tarihler": {"today": g(0), "dates": []},
    "takvim": {"today": g(0), "events": []}, "kisiler": {"today": g(0), "people": []},
    "butce": {"first": g(0), "last": g(30), "day": 1, "days": 31, "limit": 0, "spent": 0, "left": 0, "income": 0, "expense": 0, "today": 0, "rows": [], "categories": [], "undo": False},
    "odeme": {"today": g(0), "pays": [], "due": 0, "undo": False}, "market": {"items": [], "basket": [], "undo": False},
    "antrenman": {"today": g(0), "weekday": 2, "week": [{"day": i, "name": "", "program": "", "minutes": None, "done": False} for i in range(7)], "undo": False},
    "planlar": {"plans": []}, "saglik": {"today": g(0), "weight": [], "others": [], "undo": False},
    "hafiza": {"total": 0, "skills": 0, "rules": 0, "projects": [], "notes": []}, "izle": {"shows": [], "undo": False}, "podcast": {"now": [], "queue": [], "undo": False},
}
BOYALI = """[...document.querySelectorAll("main canvas")].filter((c) => c.width && c.offsetHeight).reduce((n, c) => {
  const d = c.getContext("2d").getImageData(0, 0, c.width, c.height).data; for (let i = 3; i < d.length; i += 4) if (d[i]) n++; return n; }, 0)"""


@pytest.fixture
def ac(tarayici, adres):  # noqa: F811
    """Opens a panel whose server always answers with the given state; `sahte` can say more about its answers."""
    betikler = []

    def _ac(w, durum, en=420, azalt=False, sahte=None, gizli=False):
        if gizli:   # a tab in the background still gets one picture
            betikler.append(tarayici.komut("Page.addScriptToEvaluateOnNewDocument", source="Object.defineProperty(document, 'hidden', { get: () => true })")["identifier"])
        betik = sahte or f"globalThis.fetch = async () => new Response(JSON.stringify({{ state: {json.dumps(durum)} }}), {{ status: 200 }})"
        betikler.append(tarayici.komut("Page.addScriptToEvaluateOnNewDocument", source=betik)["identifier"])
        tarayici.hatalar.clear()
        tarayici.olcu(en, 320, azalt=azalt)
        tarayici.ac(f"{adres}hafiza/tus/?w={w}&n={time.monotonic()}#k=deneme")
        tarayici.bekle("!!document.querySelector('main canvas')?.width")
        return tarayici
    yield _ac
    for no in betikler:
        tarayici.komut("Page.removeScriptToEvaluateOnNewDocument", identifier=no)


def hatasiz(t):
    return [h for h in t.hatalar if not h.endswith("/favicon.ico")]   # Chrome asks for one by itself


@chrome
@pytest.mark.parametrize("w", DOLU)
@pytest.mark.parametrize("hal", ("full", "empty", "still", "hidden"))
def test_every_scene_draws_inside_its_frame(ac, w, hal):
    genis = {"bekleyen": 880, "aliskanlik": 880, "takvim": 880, "hafiza": 1080}.get(w, 310)
    t = ac(w, (BOS if hal == "empty" else DOLU)[w], en=342 if hal == "still" else genis, azalt=hal == "still", gizli=hal == "hidden")
    t.bekle(f"{BOYALI} > 60", 5)
    assert t.js("document.documentElement.scrollWidth - innerWidth") <= 0
    assert t.js("document.documentElement.scrollHeight - innerHeight") <= (0 if hal != "still" else 40)   # a phone's frame may scroll a little
    assert hatasiz(t) == []
    kare_ = t.js("""[...document.querySelectorAll('main canvas')].filter((c) => c.offsetHeight).map((c) => [c.offsetWidth / c.width, c.offsetHeight / c.height, getComputedStyle(c).imageRendering])""")
    assert kare_ and all(k == [2, 2, "pixelated"] for k in kare_)   # every pixel is a clean square of the page


@chrome
@pytest.mark.parametrize("w", [w for w in DOLU if w not in ("aliskanlik", "bekleyen", "suren", "takvim", "butce", "hafiza")])
def test_a_picture_stays_off_the_buttons(ac, w):
    """The picture ends above the first row of buttons: nothing is written over it but its own number."""
    t = ac(w, DOLU[w])
    t.bekle(f"{BOYALI} > 60", 5)
    assert t.js("""(() => { const c = document.querySelector('.sahne canvas').getBoundingClientRect();
      return [...document.querySelectorAll('.sahne button, .sahne input')].filter((b) => b.offsetHeight && !b.closest('.kose')).every((b) => { const r = b.getBoundingClientRect(); return r.top >= c.bottom - 1 || r.bottom <= c.top + 1; }); })()""")


@chrome
def test_a_press_waits_for_the_answer_and_a_refusal_is_told(ac):
    """The block breaks only when the payment was written; when it was not, it is still there and the reason is shown."""
    durum = json.dumps(DOLU["odeme"])
    t = ac("odeme", None, sahte=f"""let once = true; globalThis.fetch = async (u, o) => o?.method !== "POST"
      ? new Response(JSON.stringify({{ state: {durum} }}), {{ status: 200 }})
      : once ? (once = false, new Response(JSON.stringify({{ error: "Yazılamadı, tekrar dene.", state: {durum} }}), {{ status: 502 }}))
      : (() => {{ const d = {durum}; d.pays.shift(); return new Response(JSON.stringify({{ state: d, note: "Tamam." }}), {{ status: 200 }}); }})()""")
    bas = "[...document.querySelectorAll('.sahne button')].find((b) => b.textContent === 'Ödendi')"
    t.bekle(f"!!{bas}")
    t.js(f"{bas}.click()")
    t.bekle("document.getElementById('haber').textContent.includes('tekrar dene')", 5)
    time.sleep(1)   # a press keeps its weight for a moment; the next one counts after it
    assert t.js("document.querySelector('.sahne .iri').textContent") == "İnternet"
    assert t.js(f"{bas}.disabled") is False
    t.js(f"{bas}.click()")
    t.bekle("document.querySelector('.sahne .iri').textContent === 'Kurs'", 5)
    assert hatasiz(t) == []


@pytest.fixture
def resimler(tarayici):  # noqa: F811
    """Pictures the panels ask for are answered here, without the network: a cover of 200 by 300, and one that is not there."""
    betik = """(() => { const c = document.createElement('canvas'); c.width = 200; c.height = 300; c.getContext('2d').fillRect(0, 0, 200, 300); const iyi = c.toDataURL(), src = Object.getOwnPropertyDescriptor(HTMLImageElement.prototype, 'src');
      globalThis.__istenen = []; Object.defineProperty(HTMLImageElement.prototype, 'src', { get: src.get, set(v) { __istenen.push(v); src.set.call(this, v.includes('/yok') ? 'data:image/png;base64,AAAA' : iyi); } }); })()"""
    no = tarayici.komut("Page.addScriptToEvaluateOnNewDocument", source=betik)["identifier"]
    yield
    tarayici.komut("Page.removeScriptToEvaluateOnNewDocument", identifier=no)


def kapakli(w, *adresler):
    """The full state of a panel with one work for every address."""
    ad = {"oyun": "games", "kitap": "books", "izle": "shows", "podcast": "now"}[w]
    ilk = DOLU[w][ad][0]
    return {**DOLU[w], ad: [{**ilk, "id": f"k{i}", "name": f"{ilk['name']} {i + 1}", **({"cover": a} if a else {})} for i, a in enumerate(adresler)]}


KUTULAR = """(() => { const y = (e) => e.getBoundingClientRect(), k = document.querySelector('.kapak'), c = y(document.querySelector('.sahne canvas')); if (!k.offsetHeight) return null; const r = y(k);
  return { en: r.width, boy: r.height, resim: [y(k.firstChild).width, y(k.firstChild).height], icerde: r.left >= 4 && r.top >= 30 && r.bottom <= innerHeight, ayri: [...document.querySelectorAll('.eserbas, .eserli > .soz, .sahne canvas, .sahne button, .sahne input, .psayi')].filter((e) => e.offsetHeight).every((e) => { const q = y(e); return q.left >= r.right + 4 || q.top >= r.bottom + 4; }),
    resimli: c.width > 90 && c.height > 60, tasma: [document.documentElement.scrollWidth - innerWidth, document.documentElement.scrollHeight - innerHeight] }; })()"""


@chrome
@pytest.mark.parametrize("w,boy", (("oyun", 306), ("kitap", 291), ("izle", 320), ("podcast", 331)))
@pytest.mark.parametrize("en", (354, 417, 700))
def test_a_work_shows_its_cover_beside_the_picture(ac, resimler, w, boy, en):
    t = ac(w, kapakli(w, "https://a.example.com/bir.jpg?imza=1", "https://a.example.com/iki.jpg?imza=1"), en=en)
    t.olcu(en, boy)
    t.bekle("document.querySelector('.kapak').offsetHeight > 60 && document.querySelector('.kapak img').complete", 5)
    time.sleep(0.3)
    k = t.js(KUTULAR)
    assert k["icerde"] and k["ayri"] and k["resimli"] and k["tasma"] == [0, 0], k
    assert abs(k["en"] / k["boy"] - 2 / 3) < 0.02 and k["resim"] == [k["en"], k["boy"]]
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
    t.bekle("document.querySelector('.kapak').offsetHeight > 60")
    t.js("document.dispatchEvent(new Event('visibilitychange'))")
    t.bekle("__n() >= 2")
    time.sleep(0.2)
    assert t.js("__istenen.length") == 1 and t.js("[...document.querySelectorAll('.cevir')].map((b) => b.offsetHeight)") == [0, 0]   # one game: nothing to turn to


@chrome
@pytest.mark.parametrize("kapak", ("https://a.example.com/yok.jpg", "javascript:alert(1)", "http://a.example.com/x.jpg", ""))
def test_without_a_cover_that_can_be_shown_the_picture_keeps_the_whole_panel(ac, resimler, kapak):
    t = ac("kitap", kapakli("kitap", kapak), en=417)
    time.sleep(0.6)
    assert t.js(KUTULAR) is None and t.js("document.querySelector('.sahne canvas').offsetWidth") > 400
    assert (t.js("__istenen.length") == 0) == (not kapak.startswith("https:"))


@chrome
@pytest.mark.parametrize("en", (354, 417))
def test_a_long_name_beside_a_cover_is_not_broken_inside_a_word(ac, resimler, en):
    durum = kapakli("oyun", "https://a.example.com/bir.jpg", "https://a.example.com/iki.jpg")
    durum["games"][0]["name"] = "Karanlıktakiler ve Unutulmuş Denizfenerleri"
    t = ac("oyun", durum, en=en)
    t.olcu(en, 306)
    t.bekle("document.querySelector('.kapak').offsetHeight > 60")
    time.sleep(0.3)
    sigdi = t.js("(() => { const a = document.querySelector('.eserad'); return [a.scrollWidth <= a.clientWidth + 1, a.scrollHeight <= a.clientHeight + 1, parseFloat(getComputedStyle(a).fontSize) >= 19]; })()")
    assert sigdi == [True, en > 400, True]   # on a phone what is left of it ends in dots


ESERLER = {"oyun": ("Fener Yolu", "Oynadığın oyun yok"), "izle": ("Kuzey Feneri", "İzlediğin bir şey yok"),
           "kitap": ("Cam Bahçe", "Okuduğun kitap yok"), "podcast": ("Eski Saatler", "Kulaklıkta bir şey yok")}


@chrome
@pytest.mark.parametrize("w", ESERLER)
def test_a_work_is_named_above_its_picture(ac, w):
    """The name stands over the picture, larger than every other word."""
    durum = {**DOLU[w], "games": DOLU["oyun"]["games"][:1]} if w == "oyun" else DOLU[w]
    t = ac(w, durum)
    ad = t.js("""(() => { const a = document.querySelector('.eserad'), c = document.querySelector('.sahne canvas').getBoundingClientRect(), r = a.getBoundingClientRect();
      return { yazi: a.textContent, ustte: r.height > 0 && r.bottom <= c.top + 1, boy: parseFloat(getComputedStyle(a).fontSize), bos: document.querySelector('.eserbos').offsetHeight,
        oteki: Math.max(...[...document.querySelectorAll('.sahne button, .sahne input, .soz')].map((e) => parseFloat(getComputedStyle(e).fontSize))) }; })()""")
    assert ad["yazi"] == ESERLER[w][0] and ad["ustte"] and ad["bos"] == 0
    assert ad["boy"] >= 1.4 * ad["oteki"]


@chrome
@pytest.mark.parametrize("w", ESERLER)
@pytest.mark.parametrize("en", (342, 760))
def test_that_there_is_no_work_stands_in_the_middle(ac, w, en):
    t = ac(w, BOS[w], en=en)
    b = t.js("""(() => { const r = document.querySelector('.eserbos > *').getBoundingClientRect(), k = document.querySelector('.sahne').getBoundingClientRect();
      return { yazi: document.querySelector('.eserbos').textContent, x: (r.left + r.right - k.left - k.right) / 2, y: (r.top + r.bottom - k.top - k.bottom) / 2, k: k.height,
        boy: parseFloat(getComputedStyle(document.querySelector('.eserbos')).fontSize), ad: document.querySelector('.eserad').offsetHeight, tus: [...document.querySelectorAll('.sahne button, .sahne input')].filter((e) => e.offsetHeight).length }; })()""")
    assert b["yazi"] == ESERLER[w][1] and b["boy"] >= 17 and b["ad"] == 0
    assert abs(b["x"]) < 2 and abs(b["y"]) < b["k"] * 0.08
    assert b["tus"] == 0


@chrome
@pytest.mark.parametrize("w,boy", [("gezegen", 260), ("saat", 150), ("ay", 170), ("yil", 100), ("geri-sayim", 170), ("telefon", 260)])
@pytest.mark.parametrize("azalt", (False, True))
def test_the_small_widgets_draw_and_answer_a_touch(tarayici, adres, w, boy, azalt):  # noqa: F811
    t = tarayici
    t.hatalar.clear(); t.olcu(320, boy, azalt=azalt)
    t.ac(f"{adres}hafiza/widget/?w={w}&tarih=2099-01-16&ad=Tatil&n={time.monotonic()}")
    dolu = """(() => { const c = document.querySelector('canvas'); if (!c || !c.width) return 0; const d = c.getContext('2d').getImageData(0, 0, c.width, c.height).data; let n = 0; for (let i = 3; i < d.length; i += 4) if (d[i]) n++; return n / (c.width * c.height); })()"""
    t.bekle(f"{dolu} > 0.6", 5)
    once = t.js("document.querySelector('.alt').textContent")
    t.js("document.getElementById('widget').click()")
    if w != "gezegen":
        t.bekle(f"document.querySelector('.alt').textContent !== {json.dumps(once)}", 3)
    assert t.js("[document.documentElement.scrollWidth - innerWidth, document.documentElement.scrollHeight - innerHeight]") == [0, 0]
    assert hatasiz(t) == []


def test_scenes_keep_the_panel_pages_promises():
    for yol in [*TUS.glob("*.js"), *(TUS.parent / "widget").glob("*.js")]:
        js = yol.read_text(encoding="utf-8")
        for yasak in ("innerHTML", "console.", "localStorage", "sessionStorage", "document.cookie", "https://", "eval("):
            assert yasak not in js, (yol.name, yasak)
    adlar = set(re.findall(r"(\w+): \"\w+\"", (TUS / "tus.js").read_text(encoding="utf-8").split("const SIK")[0]))
    assert adlar - {"aliskanlik"} == {p.stem.removeprefix("sahne-") for p in TUS.glob("sahne-*.js")} - {"kit"}
    assert adlar == set(DOLU) == set(BOS)


@chrome
@pytest.mark.parametrize("en", [342, 420, 577, 700, 880])
def test_the_small_moons_do_not_touch_the_day_numbers(ac, en):
    t = ac("takvim", BOS["takvim"], en=en)
    t.bekle(f"[...document.querySelectorAll('.sahne canvas')].length > 1 && {BOYALI} > 1500", 5)
    time.sleep(0.6)   # the small moons are drawn twice a second
    degen = t.js("""(() => {
      const tuval = [...document.querySelectorAll(".sahne canvas")].map((c) => [c, c.getBoundingClientRect(), c.getContext("2d").getImageData(0, 0, c.width, c.height).data]);
      return [...document.querySelectorAll(".ayizgara button")].filter((b) => {
        const s = document.createRange(); s.selectNodeContents(b); const y = s.getBoundingClientRect();
        return tuval.some(([c, r, d]) => { const o = c.width / r.width;
          for (let py = Math.ceil((y.top - r.top) * o); py < (y.bottom - r.top) * o; py++) for (let px = Math.floor((y.left - r.left - 1) * o); px < (y.right - r.left) * o; px++)
            if (px >= 0 && py >= 0 && px < c.width && py < c.height && d[(py * c.width + px) * 4 + 3]) return true;
          return false; });
      }).map((b) => b.textContent); })()""")
    assert t.js("document.querySelectorAll('.ayizgara button').length") == 31
    assert degen == []


HAREKET = [{"name": f"Hareket {i}", "sets": 3, "reps": "8–12", "muscle": "Sırt", "note": "", "kilos": [20, 22.5]} for i in range(6)]
HAFTA = {"today": g(0), "weekday": 2, "undo": False, "week": [
    {"day": i, "name": ["Kuvvet A / B", "Yürüyüş"][i % 2] if i < 6 else "", "program": "", "minutes": 30 if i % 2 else None, "done": i == 0,
     "note": "Düz bantta" if i % 2 else "", "part": "" if i % 2 or i == 6 else "Kuvvet A", "moves": [] if i % 2 or i == 6 else HAREKET} for i in range(7)]}


@chrome
@pytest.mark.parametrize("en", [310, 480, 700])
def test_a_button_opens_the_training_of_the_day(ac, en):
    t = ac("antrenman", None, en=en, sahte=f"""globalThis.yazilan = []; globalThis.fetch = async (u, o) => {{ if (o?.method === "POST") yazilan.push(o.body);
      return new Response(JSON.stringify({{ state: {json.dumps(HAFTA)} }}), {{ status: 200 }}); }}""")
    dugmesi = "[...document.querySelectorAll('.antren > .dizi button')][0]"
    gunu = "[...document.querySelectorAll('.hafta button')]"
    t.bekle(f"{dugmesi}?.textContent === 'Antrenmanı gör' && {gunu}[0].getAttribute('aria-label') === 'Pazartesi: Kuvvet A, yapıldı'")
    assert t.js("document.querySelector('.antrdetay').offsetHeight") == 0
    t.js(f"{dugmesi}.click()")
    assert t.js("document.querySelector('.antrbas').innerText.split('\\n').filter(Boolean)") == ["Kuvvet A", "bugün"]
    assert t.js("[...document.querySelectorAll('.hareket')].map((h) => h.children[0].textContent + ' ' + h.children[1].textContent)") == [f"Hareket {i} 3 × 8–12" for i in range(6)]
    assert t.js("document.querySelector('.hareket').textContent").endswith("20 / 22,5 kg")
    # the list stays inside its place, above the days, and beside the picture if there is one
    assert t.js("""(() => { const l = document.querySelector('.antrdetay').getBoundingClientRect(), h = document.querySelector('.hafta').getBoundingClientRect(), c = document.querySelector('.sahne canvas'), k = c.getBoundingClientRect();
      return l.height > 90 && l.bottom <= h.top && (!c.offsetHeight || k.right <= l.left) && document.documentElement.scrollWidth <= innerWidth; })()""")
    t.js(f"{gunu}[5].click()")   # with the day open a day is looked at, not ticked: also one that has not come
    assert t.js("document.querySelector('.antrdetay').innerText.split('\\n').filter(Boolean)") == ["Yürüyüş", "Cumartesi · 30 dk", "Düz bantta"]
    t.js(f"{gunu}[1].click()")
    x, y = t.js(f"(() => {{ const r = {gunu}[1].getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2]; }})()")
    t.komut("Input.dispatchMouseEvent", type="mouseMoved", x=x, y=y)   # the mouse is still on the day it pressed: its letter can be read
    renk = t.js(f"(() => {{ const c = getComputedStyle({gunu}[1]); return [{gunu}[1].matches(':hover'), c.color, c.backgroundColor, getComputedStyle({gunu}[0]).color]; }})()")
    assert renk[0] and renk[1] == t.js("(() => { const e = document.createElement('i'); e.style.color = 'var(--ters)'; document.querySelector('.hafta').append(e); const c = getComputedStyle(e).color; e.remove(); return c; })()"), renk
    assert t.js("yazilan.length") == 0
    t.js(f"{dugmesi}.click()")
    assert t.js("document.querySelector('.antrdetay').offsetHeight") == 0
    assert t.js(f"{gunu}.map((b) => b.disabled)") == [True, False, False, True, True, True, True]
    assert hatasiz(t) == []


# ---------------------------------------------------------------- the name over the picture, and the edit form

@chrome
@pytest.mark.parametrize("w", DOLU)
def test_the_name_stands_over_the_panel_without_a_frame(ac, w):
    """Icon and name on the left, what can be done on the right, all of it above the picture and in the page's own face."""
    durum = {**DOLU[w], "undo": True, "edit": []}
    t = ac(w, durum, en=374)
    t.bekle("document.fonts.check('20px \"Jersey 15\"')", 5)
    assert t.js("""(() => { const y = (e) => e.getBoundingClientRect(), b = document.getElementById('baslik'), c = y(document.querySelector('main canvas')), l = [document.querySelector('#baslik svg'), document.querySelector('#baslik span'), document.getElementById('geri'), document.getElementById('duzenle')];
      return [b.textContent.length > 1, l.every((e) => y(e).width > 8 && y(e).left >= 0 && y(e).right <= innerWidth && y(e).bottom <= Math.max(c.top + 1, y(document.querySelector('main')).top + 1)),
        l.slice(1).every((e, i) => y(e).left >= y(l[i]).right), ['::before', '::after'].every((x) => getComputedStyle(document.body, x).content === 'none'), document.documentElement.scrollWidth <= innerWidth]; })()""") == [True] * 5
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
        assert t.js("""(() => { const h = document.getElementById('haber').getBoundingClientRect(), k = [...document.querySelectorAll('header button, main button:not(.gezegen), main input, main select')].filter((e) => e.offsetHeight).map((e) => e.getBoundingClientRect());
          return [h.height > 12 && h.left >= 0 && h.right <= innerWidth && h.top >= 30 && h.bottom <= innerHeight, k.filter((r) => r.left < h.right && r.right > h.left && r.top < h.bottom && r.bottom > h.top).length]; })()""") == [True, 0], soz
        t.bekle("!document.getElementById('geri').disabled")


@chrome
def test_a_day_of_a_habit_is_ticked_where_it_stands(ac):
    """Today by the planet or its button, a past day by its letter; a day that has not come stays shut, also after a press."""
    t = ac("aliskanlik", None, en=897, sahte=f"""globalThis.yazilan = []; globalThis.fetch = async (u, o) => {{ if (o?.method === "POST") {{ const {{ id, ...b }} = JSON.parse(o.body); yazilan.push(b); }}
      return new Response(JSON.stringify({{ state: {json.dumps(DOLU["aliskanlik"])} }}), {{ status: 200 }}); }}""")
    gun = "[...document.querySelectorAll('.gunler')].map((s) => [...s.children])"
    t.bekle(f"{gun}.length === 3")
    kapali = f"{gun}.map((s) => s.map((b) => (b.disabled ? '-' : 'b') + (b.classList.contains('dolu') ? 1 : 0)).join(' '))"
    bekle = ["b1 b1 b0 -0 -0 -0 -0", "b1 b1 b1 -0 -0 -0 -0", "b1 b1 b0 -0 -0 -0 -0"]
    assert t.js(kapali) == bekle
    for sira, g_ in ((0, 1), (2, 0)):
        t.js(f"{gun}[{sira}][{g_}].click()")
        t.bekle(f"yazilan.length === {1 if sira == 0 else 2} && JSON.stringify({kapali}) === {json.dumps(json.dumps(bekle, separators=(',', ':')))}", 6)
    assert t.js("yazilan") == [{"action": "tick", "habit": "h0", "done": False, "ago": 1}, {"action": "tick", "habit": "h2", "done": False, "ago": 2}]
    assert hatasiz(t) == []


@chrome
def test_the_arrow_beside_the_name_takes_the_last_press_back(ac):
    son = json.dumps({**DOLU["su"], "total": 700, "undo": False})
    t = ac("su", None, sahte=f"""globalThis.yazilan = []; globalThis.fetch = async (u, o) => {{ if (o?.method !== "POST") return new Response(JSON.stringify({{ state: {json.dumps(DOLU["su"])} }}), {{ status: 200 }});
      yazilan.push(JSON.parse(o.body).action); return new Response(JSON.stringify({{ state: {son}, note: "Geri alındı." }}), {{ status: 200 }}); }}""")
    t.bekle("document.getElementById('geri').offsetHeight > 0")
    t.js("document.getElementById('geri').click()")
    t.bekle("document.getElementById('geri').offsetHeight === 0 && document.querySelector('.psayi').textContent.startsWith('700')", 6)
    assert t.js("yazilan") == ["undo"] and t.js("document.getElementById('haber').textContent") == "Geri alındı."
    assert hatasiz(t) == []


@chrome
@pytest.mark.parametrize("w", ("uyku", "takvim", "antrenman", "odeme", "aliskanlik"))
def test_on_a_phone_the_corner_is_left_to_the_page_around(ac, w):
    """Notion lays a button over the top right corner of a frame on a phone; nothing to press stands under it."""
    durum = {**DOLU[w], "undo": True, "edit": []}
    t = ac(w, durum, en=354)
    t.olcu(354, 320, mobil=True)
    try:
        t.ac(f"{t.js('location.href').split('#')[0]}&tel=1#k=deneme")
        t.bekle("!!document.querySelector('main canvas')?.width && matchMedia('(pointer: coarse)').matches")
        time.sleep(0.2)
        assert t.js("""(() => { const l = [...document.querySelectorAll('header button')].filter((e) => e.offsetWidth).map((e) => e.getBoundingClientRect());
          return [l.length === 2, Math.max(...l.map((r) => r.right)) <= innerWidth - 40, l.every((r) => r.left > document.getElementById('baslik').getBoundingClientRect().right - 1), document.documentElement.scrollWidth <= innerWidth]; })()""") == [True] * 4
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
    bas(t, "Yeni ekle")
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
    t.bekle("[...document.querySelectorAll('.gemi .yazi')].map((e) => e.innerText).join().includes('Piyano')")
    t.bekle(f"{BOYALI} > 60", 5)   # the picture is back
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
    t.bekle("[...document.querySelectorAll('.gemi .yazi')].map((e) => e.innerText).join().includes('Piyano')", 6)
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
    t.ac(f"{adres}hafiza/tus/?w=aliskanlik&gorunum=gecmis&n={time.monotonic()}#k=deneme")
    t.bekle("!!document.querySelector('.takvim .dolu')")
    assert t.js("document.getElementById('duzenle').offsetHeight") == 0


@chrome
def test_the_past_of_four_habits_fits_the_frame_of_the_owners_page(ac, adres):  # noqa: F811
    """Four habits stand side by side and end inside the frame (1247 by 320); nothing of the last one is below its edge."""
    ad = ["Yürüyüş", "Kitap", "Gitar", "Resim"]
    t = ac("suren", {**LISTE, "today": g(0), "weekday": 2, "goal": 60, "habits": [{"id": f"h{i}", "name": a, "total": 1, "streak": 1, "best": 1, "days": [g(0)]} for i, a in enumerate(ad)]})
    t.olcu(1247, 320)
    t.ac(f"{adres}hafiza/tus/?w=aliskanlik&gorunum=gecmis&n={time.monotonic()}#k=deneme")
    t.bekle("document.querySelectorAll('.gecmis .alis').length === 4")
    time.sleep(0.3)
    kutular = t.js("[...document.querySelectorAll('.gecmis .alis')].map((e) => { const r = e.getBoundingClientRect(); return [Math.round(r.top), r.bottom <= innerHeight, r.right <= innerWidth]; })")
    assert len({k[0] for k in kutular}) == 1 and all(k[1] and k[2] for k in kutular), kutular
