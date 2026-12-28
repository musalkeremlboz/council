"""The panels (site/tus/sahne-*.js) in a real browser: each shows its state, full or empty, wide or narrow, moving or still,
without an error and without spilling out of its frame. Every value here is made up."""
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
        tarayici.bekle("!!document.querySelector('.sahne')?.offsetHeight")
        return tarayici
    yield _ac
    for no in betikler:
        tarayici.komut("Page.removeScriptToEvaluateOnNewDocument", identifier=no)


def hatasiz(t):
    return [h for h in t.hatalar if not h.endswith("/favicon.ico")]   # Chrome asks for one by itself


SOZ = {   # a word each full panel must show, and what an empty one says
    "aliskanlik": ("Gitar", "Henüz alışkanlık yok"), "su": ("900", "0"), "uyku": ("23:40", "Yatıyorum"), "oyun": ("Oyununu seç", "Oynadığın oyun yok"), "kitap": ("Cam Bahçe", "Okuduğun kitap yok"),
    "bekleyen": ("Tatil gününü seç", "Seni bekleyen iş yok"), "suren": ("Fotoğraf arşivi", "Süren iş yok"), "tarihler": ("Konser", "Yaklaşan tarih yok"), "takvim": ("Mart 2026", "Mart 2026"),
    "kisiler": ("Bora", "Yazılı doğum günü yok"), "butce": ("6.000", "0"), "odeme": ("1.500 TL", "Bekleyen ödeme yok"), "market": ("süt", "Alınacak bir şey yok"), "antrenman": ("Yürüyüş", "Boş gün"),
    "planlar": ("Toprak", "Yazılı plan yok"), "saglik": ("70,4 kg", "Henüz ölçüm yok"), "hafiza": ("Toprak karışımı", "beceri"), "izle": ("Kuzey Feneri", "İzlediğin bir şey yok"), "podcast": ("Eski Saatler", "Kulaklıkta bir şey yok")}
TASAN = """[...document.querySelectorAll("header, main, main > *, #yan button, .tuslar > *, .mavi, .duz, .alan, .kart, .et")].filter((e) => e.offsetHeight).filter((e) => { const r = e.getBoundingClientRect();
  return r.left < -0.6 || r.right > innerWidth + 0.6 || r.top < -0.6; }).map((e) => e.className || e.localName)"""


@chrome
@pytest.mark.parametrize("w", DOLU)
@pytest.mark.parametrize("hal", ("full", "empty", "still", "hidden"))
def test_every_panel_shows_its_state_inside_its_frame(ac, w, hal):
    genis = {"bekleyen": 880, "aliskanlik": 880, "takvim": 880, "hafiza": 1080}.get(w, 310)
    t = ac(w, (BOS if hal == "empty" else DOLU)[w], en=342 if hal == "still" else genis, azalt=hal == "still", gizli=hal == "hidden")
    t.bekle(f"document.body.innerText.includes({json.dumps(SOZ[w][hal == 'empty'])})", 5)
    assert t.js("[document.documentElement.scrollWidth - innerWidth, document.documentElement.scrollHeight - innerHeight]") == [0, 0]
    assert t.js(TASAN) == []
    assert hatasiz(t) == []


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


@chrome
def test_a_day_of_a_habit_is_ticked_where_it_stands(ac):
    t = ac("aliskanlik", None, en=880, sahte=f"""globalThis.yazilan = []; globalThis.fetch = async (u, o) => {{ if (o?.method === "POST") {{ const {{ id, ...b }} = JSON.parse(o.body); yazilan.push(b); }}
      return new Response(JSON.stringify({{ state: {json.dumps(DOLU["aliskanlik"])} }}), {{ status: 200 }}); }}""")
    kutu = "[...document.querySelectorAll('.tsat:not(.tbas)')].map((s) => [...s.querySelectorAll('.ku')])"
    t.bekle(f"{kutu}.length === 3")
    assert t.js(f"{kutu}.map((s) => s.map((k) => (k.localName === 'button' ? 'b' : '-') + (k.classList.contains('on') ? 1 : 0)).join(' '))") == ["b1 b1 b0 -0 -0 -0 -0", "b1 b1 b1 -0 -0 -0 -0", "b1 b1 b0 -0 -0 -0 -0"]
    for sira, gun in ((0, 2), (1, 2), (2, 0)):
        t.js(f"{kutu}[{sira}][{gun}].click()")
        t.bekle("![...document.querySelectorAll('button')].some((b) => b.disabled)")
    assert t.js("yazilan") == [{"action": "tick", "habit": "h0", "done": True}, {"action": "tick", "habit": "h1", "done": False}, {"action": "tick", "habit": "h2", "done": False, "ago": 2}]


ESERLER = {"oyun": ("Fener Yolu", "Oynadığın oyun yok"), "izle": ("Kuzey Feneri", "İzlediğin bir şey yok"),
           "kitap": ("Cam Bahçe", "Okuduğun kitap yok"), "podcast": ("Eski Saatler", "Kulaklıkta bir şey yok")}


@chrome
@pytest.mark.parametrize("w", ESERLER)
def test_a_work_has_a_cover_and_a_name_larger_than_every_other_word(ac, w):
    durum = {**DOLU[w], "games": DOLU["oyun"]["games"][:1]} if w == "oyun" else DOLU[w]
    t = ac(w, durum, en=390)
    t.olcu(390, 291)   # the lowest frame a work has in the owner's page
    time.sleep(0.2)
    ad = t.js("""(() => { const a = document.querySelector('.eserad'), k = document.querySelector('.kapak'), y = (e) => e.getBoundingClientRect();
      return { yazi: a.textContent, kapak: y(k).height, altta: y(a).top >= y(k).bottom, tus: Math.max(...[...document.querySelectorAll('.sahne button')].filter((b) => b.offsetHeight).map((b) => y(b).bottom)), boy: parseFloat(getComputedStyle(a).fontSize),
        oteki: Math.max(...[...document.querySelectorAll('main button, main input, .alan')].map((e) => parseFloat(getComputedStyle(e).fontSize))) }; })()""")
    assert ad["yazi"] == ESERLER[w][0] and ad["kapak"] >= 40 and ad["altta"] and ad["tus"] <= 291
    assert ad["boy"] >= 1.3 * ad["oteki"]


@chrome
@pytest.mark.parametrize("w", ESERLER)
@pytest.mark.parametrize("en", (342, 760))
def test_that_there_is_no_work_stands_in_the_middle(ac, w, en):
    t = ac(w, BOS[w], en=en)
    b = t.js("""(() => { const r = document.querySelector('.bos > span').getBoundingClientRect(), k = document.querySelector('.sahne').getBoundingClientRect();
      return { yazi: document.querySelector('.bos').textContent, x: (r.left + r.right - k.left - k.right) / 2, y: (r.top + r.bottom - k.top - k.bottom) / 2, k: k.height, ad: document.querySelector('.eserad').offsetHeight,
        tus: [...document.querySelectorAll('.sahne button, .sahne input')].filter((e) => e.offsetHeight).length }; })()""")
    assert b["yazi"] == ESERLER[w][1] and b["ad"] == 0 and b["tus"] == 0
    assert abs(b["x"]) < 2 and abs(b["y"]) < b["k"] * 0.12


def test_panels_keep_the_panel_pages_promises():
    for yol in [*TUS.glob("*.js"), *(TUS.parent / "widget").glob("*.js")]:
        js = yol.read_text(encoding="utf-8")
        for yasak in ("innerHTML", "console.", "localStorage", "sessionStorage", "document.cookie", "https://", "eval("):
            assert yasak not in js, (yol.name, yasak)
    adlar = set(re.findall(r"(\w+): \"\w+\"", (TUS / "tus.js").read_text(encoding="utf-8").split("const SIK")[0]))
    assert adlar - {"aliskanlik"} == {p.stem.removeprefix("sahne-") for p in TUS.glob("sahne-*.js")} - {"kit"}
    assert adlar == set(DOLU) == set(BOS) == set(SOZ)


@chrome
@pytest.mark.parametrize("en", [342, 880])
def test_a_day_of_the_calendar_tells_what_falls_on_it(ac, en):
    t = ac("takvim", DOLU["takvim"], en=en)
    gun = "[...document.querySelectorAll('.ayizgara button')]"
    assert t.js(f"[{gun}.length, {gun}.filter((b) => !b.classList.contains('baska')).length, {gun}.findIndex((b) => b.classList.contains('bugun'))]") == [42, 31, 16]
    t.js(f"{gun}[20].click()")
    assert t.js("document.querySelector('.gunkart').innerText.split('\\n').filter(Boolean)") == ["15 Mart Pazar", "4 gün sonra", "Ada"]
    t.js(f"{gun}[20].click()")
    assert t.js("document.querySelector('.gunkart').offsetHeight") == 0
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
def test_the_training_of_the_day_opens_and_closes(ac, en):
    t = ac("antrenman", None, en=en, sahte=f"""globalThis.yazilan = []; globalThis.fetch = async (u, o) => {{ if (o?.method === "POST") {{ const {{ id, ...b }} = JSON.parse(o.body); yazilan.push(b); }}
      return new Response(JSON.stringify({{ state: {json.dumps(HAFTA)} }}), {{ status: 200 }}); }}""")
    ac_, gunu, kutu = "document.querySelector('.ac')", "[...document.querySelectorAll('.gunad')]", "[...document.querySelectorAll('.haftagun .ku')]"
    t.bekle(f"{gunu}[0]?.getAttribute('aria-label') === 'Pazartesi: Kuvvet A'")
    assert t.js("document.querySelector('.antrbas').innerText.split('\\n').filter(Boolean)") == ["Kuvvet A", "Bugün"]
    assert t.js("[...document.querySelectorAll('.hareket')].map((h) => h.children[0].textContent + ' ' + h.children[1].textContent)") == [f"Hareket {i} 3 × 8–12" for i in range(6)]
    assert t.js("document.querySelector('.hareket').textContent").endswith("20 / 22,5 kg")
    assert t.js("(() => { const l = document.querySelector('.hareketler').getBoundingClientRect(); return l.height > 90 && l.bottom <= innerHeight; })()")
    t.js(f"{ac_}.click()")
    assert t.js(f"[{ac_}.getAttribute('aria-expanded'), document.querySelector('.hareketler').offsetHeight]") == ["false", 0]
    t.js(f"{gunu}[5].click()")   # a day is looked at by its letter, also one that has not come
    assert t.js("document.querySelector('.antrbas').innerText.split('\\n').filter(Boolean)") == ["Yürüyüş", "Cumartesi", "30 dk"]
    assert t.js("document.querySelector('.antren > .soluk').textContent") == "Düz bantta" and t.js("yazilan.length") == 0
    assert t.js(f"{kutu}.map((k) => k.localName)") == ["span", "button", "button", "span", "span", "span", "span"]   # and ticked by its box, once it has come
    t.js(f"{kutu}[1].click()")
    t.bekle("yazilan.length === 1 && ![...document.querySelectorAll('.haftagun button')].some((b) => b.disabled)")
    t.js("[...document.querySelectorAll('#yan button')][0].click()")
    t.bekle("yazilan.length === 2")
    assert t.js("yazilan") == [{"action": "done", "ago": 1}, {"action": "done"}]
    assert hatasiz(t) == []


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
    t.bekle("[...document.querySelectorAll('.iskart')].map((e) => e.innerText).join().includes('Piyano')")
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
    t.bekle("[...document.querySelectorAll('.iskart')].map((e) => e.innerText).join().includes('Piyano')", 6)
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
    t.bekle("document.querySelectorAll('.kareler i.on').length === 1")
    assert t.js("document.getElementById('duzenle').offsetHeight") == 0


@chrome
@pytest.mark.parametrize("en,boy", ((231, 320), (390, 291), (1711, 320)))
@pytest.mark.parametrize("w,ad", (("suren", "Devam edenler"), ("antrenman", "Antrenman"), ("kitap", "Kitaplık")))
def test_the_name_and_what_can_be_done_stand_above_the_panel(ac, w, ad, en, boy):
    t = ac(w, {**DOLU[w], "undo": True, "edit": []}, en=en)
    t.olcu(en, boy)
    time.sleep(0.3)
    assert t.js("document.getElementById('baslik').innerText") == ad
    assert t.js("""(() => { const R = (e) => e.getBoundingClientRect(), ust = R(document.querySelector('header')), ic = [...document.querySelectorAll('header > *')].filter((e) => e.offsetWidth).map(R);
      return [ust.top >= 0, ust.right <= innerWidth, ust.height <= 40, ic.every((r, i) => r.left >= 0 && r.right <= innerWidth && (!i || r.left >= ic[i - 1].right - 1)), R(document.querySelector('main')).top >= ust.bottom]; })()""") == [True] * 5
    assert t.js("document.getElementById('geri').offsetHeight") > 0


@chrome
@pytest.mark.parametrize("w", ("uyku", "takvim", "antrenman", "odeme", "aliskanlik"))
def test_on_a_phone_the_corner_is_left_to_the_page_around(ac, w):
    """Notion lays a button over the top right corner of a frame on a phone; nothing to press stands under it."""
    durum = {**(BOS if w == "uyku" else DOLU)[w], "undo": True, "edit": []}
    t = ac(w, durum, en=354)
    t.olcu(354, 320, mobil=True)
    try:
        t.ac(f"{t.js('location.href').split('#')[0]}&tel=1#k=deneme")
        t.bekle("!!document.querySelector('.sahne')?.offsetHeight && matchMedia('(pointer: coarse)').matches")
        time.sleep(0.2)
        assert t.js("""(() => { const l = [...document.querySelectorAll('header button, #yan .ayad')].filter((e) => e.offsetWidth).map((e) => e.getBoundingClientRect());
          return [l.length > 1, Math.max(...l.map((r) => r.right)) <= innerWidth - 40, l.every((r) => r.left > document.getElementById('baslik').getBoundingClientRect().right - 1), document.documentElement.scrollWidth <= innerWidth]; })()""") == [True] * 4
    finally:
        t.olcu(354, 320)


@chrome
@pytest.mark.parametrize("yol", ("hafiza/tus/?w=suren", "hafiza/widget/?w=saat"))
def test_an_open_page_loads_a_newer_version_of_itself(ac, adres, yol):  # noqa: F811
    """Unless something would be lost by it; and it stays as it is while the site is the same or does not answer."""
    t = ac("suren", DOLU["suren"])
    t.ac(f"{adres}{yol}&n={time.monotonic()}#k=deneme")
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
    t.ac(f"{adres}hafiza/tus/?w=suren&sayfa={'ab' * 16}&n={time.monotonic()}#k=deneme")
    assert t.js("(() => { const a = document.getElementById('baslik'); return [a.href, a.target]; })()") == [f"https://app.notion.com/p/{'ab' * 16}", "_top"]


@chrome
def test_a_long_message_is_read_to_its_end(ac):
    """What went wrong is told in full, over several lines where the panel is narrow, and stays."""
    soz = "Notion'dan yanıt gelmedi. Yazılmış olabilir; yeni değere bakmadan tekrar basma."
    t = ac("suren", None, en=231, sahte=f"globalThis.fetch = async (u, o) => new Response(JSON.stringify(o?.method === 'POST' ? {{ error: {json.dumps(soz)}, state: {json.dumps(DOLU['suren'])} }} : {{ state: {json.dumps(DOLU['suren'])} }}), {{ status: o?.method === 'POST' ? 502 : 200 }})")
    bas(t, "Bitti")
    t.bekle(f"document.getElementById('haber').textContent === {json.dumps(soz)}", 5)
    assert t.js("(() => { const h = document.getElementById('haber'), r = h.getBoundingClientRect(); return [h.scrollWidth <= h.clientWidth + 1, h.scrollHeight <= h.clientHeight + 1, r.height > 30, document.documentElement.scrollHeight - innerHeight <= 4, r.right <= innerWidth]; })()") == [True] * 5
