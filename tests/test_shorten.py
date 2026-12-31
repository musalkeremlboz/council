"""Notes every session pays for are shortened by the agent at work, without a question to the user: the memory
finds them, asks one session, checks every rewritten line, keeps the old ones and can put them back."""
import asyncio
import json

import pytest

from council import server, shorten
from council.context import START_BUDGET, TARGETS, bootstrap, relevant
from council.learn import Learning
from council.mirror import docs
from council.shorten import HANDED, KEPT_DIR, ROOM, Shortener, problem
from council.store import Store, StoreError

FAT = "ayrıntılı açıklama burada uzun uzun anlatılıyor ve aynı konuya yeniden değiniliyor"
RULES = "# Kurallar\n\n" + "\n".join(
    f"- 2026-01-{i:02d}: Kural{i} için yayından önce mutlaka sor, `araç{i}` olmadan silme yapılmaz; {FAT}" for i in range(1, 19)) + "\n"

# The three notes share one room: with core.md this long there is too little of it for the rules.
CORE = "# Core\n\n" + "\n".join(f"- Bilgi {i}: {FAT} {FAT}" for i in range(24)) + "\n"


def short(i):
    return f"Kural{i} için yayından önce sor, `araç{i}` olmadan silme yapılmaz; ayrıntılı"


@pytest.fixture
def store(tmp_path):
    s = Store(tmp_path / "data")
    s.write("rules.md", RULES, expected_sha=s.read("rules.md").sha)
    s.write("core.md", CORE, expected_sha=s.read("core.md").sha)
    return s


def rewritten(offer):
    return {n: short(int(text.split()[0].removeprefix("Kural"))) for n, text in offer["lines"].items()}


# ---------- what is offered ----------

def test_the_first_call_gives_the_longest_lines_without_bullet_and_date(store):
    got = Shortener(store).apply("rules.md")
    assert int(START_BUDGET * TARGETS["rules.md"]) <= got["goal"] < got["chars"] and got["sha"]
    assert all(t.startswith("Kural") for t in got["lines"].values())
    assert store.read("rules.md").text == RULES


def test_only_as_many_lines_are_offered_as_the_work_needs(store):
    core = "\n".join(CORE.split("\n")[:19]) + "\n"
    store.write("core.md", core, expected_sha=store.read("core.md").sha)
    got = Shortener(store).apply("rules.md")
    assert 0 < len(got["lines"]) < 18


def test_notes_that_fit_together_are_left_alone_even_when_one_is_long(store):
    store.write("core.md", "# Core\n\n- Kısa.\n", expected_sha=store.read("core.md").sha)
    assert "nothing to do" in Shortener(store).apply("rules.md")["notice"] and Shortener(store).notice() == ""


def test_the_goals_together_make_just_enough_room(store):
    goals = [Shortener(store).apply(p) for p in ("core.md", "rules.md")]
    rest = len(store.read("threads.md").text.split("## Closed")[0].strip())
    limit = START_BUDGET * sum(TARGETS.values()) * ROOM
    assert limit <= sum(g["goal"] for g in goals) + rest <= limit + 3


def test_a_note_within_its_size_is_left_alone(store):
    store.write("rules.md", "# Kurallar\n\n- 2026-01-01: Kısa.\n", expected_sha=store.read("rules.md").sha)
    got = Shortener(store).apply("rules.md")
    assert "lines" not in got and "nothing to do" in got["notice"]


@pytest.mark.parametrize("path", ["sessions.md", "projects/a/project.md"])
def test_other_notes_have_no_size_to_keep(store, path):
    store.exists(path) or store.write(path, "# A\n\n" + FAT * 100)
    with pytest.raises(StoreError, match="size to keep"):
        Shortener(store).apply(path)


# ---------- writing ----------

def test_rewritten_lines_replace_the_old_ones_and_nothing_else_moves(store):
    offer = Shortener(store).apply("rules.md")
    got = Shortener(store).apply("rules.md", rewritten(offer), offer["sha"], "s1")
    assert got["chars"] <= got["goal"] < got["was"] and "Not kısaltıldı · rules.md" in got["display"]
    old, new = RULES.split("\n"), store.read("rules.md").text.split("\n")
    assert len(old) == len(new)
    for i, (a, b) in enumerate(zip(old, new), 1):
        if str(i) in offer["lines"]:
            assert b.startswith(a[:14]) and len(b) < len(a)  # bullet and date stay
        else:
            assert a == b


def test_the_old_lines_are_kept_word_for_word_and_search_finds_them(store):
    offer = Shortener(store).apply("rules.md")
    got = Shortener(store).apply("rules.md", rewritten(offer), offer["sha"], "s1")
    kept = store.read(got["old_lines"]).text
    old = RULES.split("\n")
    assert got["old_lines"].startswith(KEPT_DIR + "/") and all(old[int(n) - 1] in kept for n in offer["lines"])
    assert any(h["path"] == got["old_lines"] for h in store.index.search("ayrıntılı açıklama değiniliyor", prefix=KEPT_DIR))


def test_no_session_is_given_the_old_lines_unasked_and_notion_does_not_show_them(store):
    offer = Shortener(store).apply("rules.md")
    kept = Shortener(store).apply("rules.md", rewritten(offer), offer["sha"], "s1")["old_lines"]
    assert kept not in relevant(store, "ayrıntılı açıklama yeniden değiniliyor", min_score=0.0)
    assert kept not in [d.key for d in docs(store, ["notes", "rules"])[0]]


def test_undo_puts_the_old_lines_back_and_keeps_what_was_added_since(store):
    offer = Shortener(store).apply("rules.md")
    Shortener(store).apply("rules.md", rewritten(offer), offer["sha"], "s1")
    note = store.read("rules.md")
    store.write("rules.md", note.text + "- 2026-03-01: Sonradan gelen.\n", expected_sha=note.sha)
    out = Learning(store).unlearn("s1")
    assert out["undone"] == "shortened" and "Geri alındı" in out["display"]
    assert store.read("rules.md").text == RULES + "- 2026-03-01: Sonradan gelen.\n"
    with pytest.raises(StoreError, match="nothing to undo"):
        Learning(store).unlearn("s1")


def test_undo_does_not_guess_when_a_shortened_line_changed_since(store):
    offer = Shortener(store).apply("rules.md")
    Shortener(store).apply("rules.md", rewritten(offer), offer["sha"], "s1")
    note = store.read("rules.md")
    changed = note.text.replace(short(3), "Bambaşka")
    store.write("rules.md", changed, expected_sha=note.sha)
    with pytest.raises(StoreError, match="changed since"):
        Learning(store).unlearn("s1")
    assert store.read("rules.md").text == changed


def test_a_note_changed_meanwhile_is_not_overwritten(store):
    offer = Shortener(store).apply("rules.md")
    store.write("rules.md", RULES + "- 2026-03-01: Yeni.\n", expected_sha=offer["sha"])
    with pytest.raises(StoreError, match="again"):
        Shortener(store).apply("rules.md", rewritten(offer), offer["sha"], "s1")
    assert "Yeni." in store.read("rules.md").text


def test_one_bad_line_stops_the_whole_change_and_is_named(store):
    offer = Shortener(store).apply("rules.md")
    lines = rewritten(offer)
    first = next(iter(lines))
    lines[first] = lines[first].replace("`", "")
    got = Shortener(store).apply("rules.md", {**lines, "1": "Başlık", "999": "yok"}, offer["sha"], "s1")
    assert set(got["lines"]) == {first, "1", "999"} and "lost" in got["lines"][first]
    assert store.read("rules.md").text == RULES and not store.list(KEPT_DIR + "/")


def test_a_cut_too_small_to_matter_is_refused(store):
    offer = Shortener(store).apply("rules.md")
    n, text = next(iter(offer["lines"].items()))
    got = Shortener(store).apply("rules.md", {n: text.replace(" uzun uzun", "")}, offer["sha"], "s1")
    assert "Rewrite more" in got["error"] and store.read("rules.md").text == RULES


def test_a_careful_cut_that_stops_short_of_the_goal_is_taken(store):
    offer = Shortener(store).apply("rules.md")
    lines = dict(list(rewritten(offer).items())[:3])
    got = Shortener(store).apply("rules.md", lines, offer["sha"], "s1")
    assert got["goal"] < got["chars"] and 0.90 < got["chars"] / got["was"] <= 0.95


# ---------- what may stand for a line ----------

OLD = ("Sunucuya kurmadan önce kullanıcıya sor, `kur v1.2` dışında komut çalıştırılmaz; ayrıntı "
       "https://ornek.com/a ve [[projects/a/not.md]] içinde (bunu 3 kez söyledi)")


@pytest.mark.parametrize("new, why", [
    ("Sunucuya kurmadan önce sor, `kur v1.2` dışında çalıştırılmaz https://ornek.com/a [[projects/a/not.md]] kullanıcıya", "nothing is left of"),
    ("Sunucuya kurmadan önce sor, `kur v1.2` dışında komut çalıştırılmaz; ayrıntı https://ornek.com/a, [[projects/a/not.md]]", ""),
    ("Sunucuya kurmadan önce sor, `kur v1.2` dışında komut çalıştırma; ayrıntı https://ornek.com/a, [[projects/a/not.md]]", ""),
    ("Sunucuya kurmadan önce sor, başka komut çalıştırılmaz; ayrıntı https://ornek.com/a, [[projects/a/not.md]]", "`kur v1.2`"),
    ("Sunucuya kurmadan önce sor, `kur v1.2` dışında komut çalıştırılmaz; ayrıntı [[projects/a/not.md]]", "https://ornek.com/a"),
    ("Sunucuya kurmadan önce sor, `kur v1.2` dışında komut çalıştırılmaz; ayrıntı https://ornek.com/a", "projects/a/not.md"),
    ("Sunucuya kurarken sor, `kur v1.2` komutu çalıştırılır; ayrıntı https://ornek.com/a, [[projects/a/not.md]]", "not to do"),
    ("Sunucuya kurmadan önce 5 kez sor, `kur v1.2` dışında çalıştırılmaz; ayrıntı https://ornek.com/a, [[projects/a/not.md]]", "number"),
    ("Sunucuya sor, `kur v1.2` çalıştırılmaz ayrıntı https://ornek.com/a [[projects/a/not.md]] yedek bulut maliyet fatura takvim pazar", "mostly words"),
    ("sor", "too little"),
    (OLD + " ek", "not shorter"),
    ("bir\niki", "one line"),
    ("", "one line"),
])
def test_what_a_new_line_may_not_lose_or_bring_in(new, why):
    got = problem(OLD, new)
    assert (why in got) if why else got == ""


# ---------- topics and skills ----------

def test_a_topic_line_is_shortened_and_the_closed_list_is_not_offered(store):
    topics = "\n\n".join(f"### Konu{i}\n- Konu{i} sürüyor, sırada deneme var; {FAT}" for i in range(20))
    text = f"# Threads\n\n## Active\n\n{topics}\n\n## Closed\n- Kapanan iş; {FAT}; {FAT}; {FAT}\n"
    store.write("threads.md", text, expected_sha=store.read("threads.md").sha)
    offer = Shortener(store).apply("threads.md")
    assert all(t.startswith("Konu") for t in offer["lines"].values())
    lines = {n: t.replace(FAT, "ayrıntılı") for n, t in offer["lines"].items()}
    assert "error" not in Shortener(store).apply("threads.md", lines, offer["sha"], "s1")
    after = store.read("threads.md").text
    assert after.count("### Konu") == 20 and after.split("## Closed")[1] == text.split("## Closed")[1]


def test_a_long_skill_keeps_its_fields_and_its_steps(store):
    L = Learning(store)
    steps = "\n".join(f"{i}. Adım{i} için `komut{i}` çalıştır; {FAT}; {FAT}" for i in range(1, 18))
    path = L.write_skill("Uzun yöntem", "uzun bir iş yapılırken", steps, "Denendi.", session="s1")["path"]
    offer = Shortener(store).apply(path)
    lines = {n: t.replace(f"; {FAT}; {FAT}", f"; {FAT}") for n, t in offer["lines"].items()}
    got = Shortener(store).apply(path, lines, offer["sha"], "s2")
    assert "error" not in got and got["chars"] <= got["goal"] == 3000
    kept = L.skills()[path][1]
    assert kept["when"] == "uzun bir iş yapılırken" and all(f"{i}. Adım{i} için `komut{i}`" in kept["steps"] for i in range(1, 18))
    L.unlearn("s2")
    assert L.skills()[path][1]["steps"] == steps


# ---------- who is asked ----------

def test_one_session_is_asked_and_told_not_to_ask_the_user(store, monkeypatch):
    first = bootstrap(store).split("[COUNCIL maintenance]")[1].splitlines()[0]
    assert "council_shorten" in first and "Do not ask" in first and "rules.md is" in first and "core.md is" in first
    assert "council_shorten" not in bootstrap(store)  # the others are left in peace
    now = shorten.time.time()
    monkeypatch.setattr(shorten.time, "time", lambda: now + HANDED + 1)
    assert "council_shorten" in bootstrap(store)  # it was not done: the next one is asked


def test_a_note_is_not_asked_for_again_until_it_has_grown(store):
    s, offer = Shortener(store), Shortener(store).apply("rules.md")
    some = dict(list(rewritten(offer).items())[:6])
    left = s.apply("rules.md", some, offer["sha"], "s1")
    assert left["chars"] > left["goal"]  # a real cut that stops short of the goal is accepted
    assert "rules.md" not in s.notice()
    note = store.read("rules.md")
    store.write("rules.md", note.text + "\n".join(f"- 2026-04-{i:02d}: Yeni{i} {FAT}" for i in range(1, 9)), expected_sha=note.sha)
    state = s.learning._load(); state["shorten"].pop("asked"); s.learning._save(state)
    assert "rules.md" in s.notice()


def test_after_an_undo_the_user_is_not_overruled(store):
    offer = Shortener(store).apply("rules.md")
    Shortener(store).apply("rules.md", rewritten(offer), offer["sha"], "s1")
    Learning(store).unlearn("s1")
    assert "rules.md" not in Shortener(store).notice()


def test_a_damaged_state_does_not_stop_the_start(store):
    store.data.joinpath("learning.json").write_text('{"shorten": {"asked": "x", "left": 3}}')
    assert "council_shorten" in bootstrap(store)


# ---------- through the server ----------

@pytest.fixture
def tools(tmp_path, monkeypatch):
    made = []
    real = server.MCPServer
    monkeypatch.setattr(server, "MCPServer", lambda *a, **k: made.append(real(*a, **k)) or made[-1])
    monkeypatch.setenv("COUNCIL_TOKEN", "t0k")
    _, store = server.build(str(tmp_path / "data"))
    store.write("rules.md", RULES, expected_sha=store.read("rules.md").sha)
    store.write("core.md", CORE, expected_sha=store.read("core.md").sha)

    def call(name, **args):
        return json.loads(asyncio.run(made[0].call_tool(name, args)).content[0].text)

    call.store = store
    return call


def test_the_tool_shortens_and_council_unlearn_undoes_it(tools):
    offer = tools("council_shorten", path="rules.md", session_id="s1")
    got = tools("council_shorten", path="rules.md", lines=rewritten(offer), sha=offer["sha"], session_id="s1")
    assert got["display"].startswith("◉ COUNCIL · Not kısaltıldı")
    assert tools("council_unlearn", session_id="s1")["undone"] == "shortened"
    assert tools.store.read("rules.md").text == RULES


def test_opening_a_long_skill_or_project_rules_names_the_tool(tools):
    steps = "\n".join(f"{i}. Adım{i} yapılır; {FAT}; {FAT}" for i in range(1, 18))
    path = Learning(tools.store).write_skill("Uzun yöntem", "uzun bir iş yapılırken", steps, "Denendi.", session="s1")["path"]
    assert "council_shorten" in tools("council_read", path=path)["size_hint"]
    tools.store.write("projects/a/rules.md", RULES * 3)
    assert "size_hint" in tools("council_read", path="projects/a/rules.md", full=True)
    tools.store.write("projects/a/not.md", RULES * 3)
    assert "size_hint" not in tools("council_read", path="projects/a/not.md", full=True)
    assert "size_hint" not in tools("council_read", path="rules.md")
