"""Reading one Claude Code session file into the short record the memory keeps (`council/transfer.py`)."""

import json

import pytest
from claude_sessions import agent_sent, human, said, titled, write_session

from council import hook, transfer

FINAL = transfer.FINAL_AFTER + 1


def read(path, home, final=False):
    now = path.stat().st_mtime + (FINAL if final else 10)
    return transfer.read_session(path, home, now=now, computer="Evdeki-Mac")


def test_a_session_the_owner_started_becomes_a_record(tmp_path):
    path = write_session(tmp_path, "aaaaaaaa-1111", [
        human("Sitenin sürümü kaç?", at="2026-12-19T11:53:07.000Z", cwd=str(tmp_path / "Projects" / "ornek"), gitBranch="main"),
        said("0.4.0"), titled("ORNEK · Site sürümü · 19.12"), human("Güncelle")])
    r = transfer.read_session(path, tmp_path, now=path.stat().st_mtime + 10, computer="Evdeki-Mac")
    assert r["id"] == "aaaaaaaa-1111" and r["assistant"] == "claude-code"
    assert r["first_request"] == "Sitenin sürümü kaç?" and r["title"] == "ORNEK · Site sürümü · 19.12"
    assert r["folder"] == "~/Projects/ornek" and r["branch"] == "main" and r["computer"] == "Evdeki-Mac"
    assert r["ended"] is None and r["requests"] is None            # still fresh
    done = transfer.read_session(path, tmp_path, now=path.stat().st_mtime + 1801, computer="Evdeki-Mac")
    assert done["requests"] == 2 and done["ended"]
    assert set(r) == {"id", "assistant", "started", "ended", "requests", "title", "first_request", "folder",
                      "branch", "computer"}


def test_started_is_local_time_with_its_offset(tmp_path):
    import datetime as dt

    path = write_session(tmp_path, "s", [human("merhaba", at="2026-12-19T11:53:07.123Z")])
    started = dt.datetime.fromisoformat(read(path, tmp_path)["started"])
    assert started.utcoffset() is not None
    assert started == dt.datetime(2026, 12, 19, 11, 53, 7, tzinfo=dt.timezone.utc)
    ended = dt.datetime.fromisoformat(read(path, tmp_path, final=True)["ended"])
    assert ended.utcoffset() is not None


def test_without_a_title_the_title_is_the_start_of_the_first_request(tmp_path):
    words = "Kanca ulaşılamıyor satırına hatanın sebebini de yazalım mı, yoksa kısa mı kalsın?"
    r = read(write_session(tmp_path, "s", [human(words)]), tmp_path)
    assert len(r["title"]) == transfer.TITLE_FROM_REQUEST and words.startswith(r["title"][:-1])
    long_title = "Başlık " * 40
    r = read(write_session(tmp_path, "t", [human("x"), titled("eski"), titled(long_title + "\nikinci satır")]), tmp_path)
    assert "\n" not in r["title"] and len(r["title"]) == transfer.TITLE_MAX and r["title"].endswith("…")


@pytest.mark.parametrize("lines", [
    [agent_sent("Do the task in the brief"), said("done")],                       # an agent started it
    [human("merhaba", entrypoint="openbot")],                                     # an OpenBot agent's session
    [human("yan iş", isSidechain=True)],
    [human("<task-notification>x</task-notification>")],                          # only an app-sent message
    [said("hello")],
    [human("merhaba"), human("sonra", entrypoint="openbot")],                     # any OpenBot line is enough
    [human("not", isMeta=True)],
    [human("başka", origin={"kind": "agent"})],
])
def test_sessions_that_are_not_the_owners_get_no_record(tmp_path, lines):
    path = write_session(tmp_path, "s", lines)
    assert read(path, tmp_path) is None and read(path, tmp_path, final=True) is None


def test_a_fork_is_recorded_by_what_was_typed_after_it(tmp_path):
    copied = [human("eski istek", rowSource="local"), said("…", rowSource="local")]
    r = read(write_session(tmp_path, "fork", copied + [human("yeni istek")]), tmp_path, final=True)
    assert r["first_request"] == "yeni istek" and r["requests"] == 1
    assert read(write_session(tmp_path, "fork2", copied), tmp_path, final=True) is None


def test_an_older_file_without_origin_fields_still_counts(tmp_path):
    line = human("eski sürüm")
    del line["origin"], line["turnOrigin"]
    r = read(write_session(tmp_path, "old", [line]), tmp_path, final=True)
    assert r["first_request"] == "eski sürüm" and r["requests"] == 1


def test_first_request_is_one_masked_line_of_at_most_200(tmp_path):
    words = "## Başlık\nşifre: hunter2xyz ve `kod`" + "x" * 400
    fr = read(write_session(tmp_path, "s", [human(words)]), tmp_path)["first_request"]
    assert "\n" not in fr
    assert not f'- First request: "{fr}"'.startswith("#")
    assert "hunter2xyz" not in fr and "[hidden]" in fr
    assert len(fr) == 200 and fr.endswith("…")


def test_a_first_message_with_only_an_image_uses_the_next_typed_one(tmp_path):
    image = human("", content=[{"type": "image", "source": {"type": "base64", "data": "aGVsbG8="}}])
    r = read(write_session(tmp_path, "s", [image, said("Bir görsel."), human("Bu ekranda ne var?",
                                                                            at="2026-12-19T12:00:00.000Z")]),
             tmp_path, final=True)
    assert r["first_request"] == "Bu ekranda ne var?" and r["requests"] == 1
    assert r["started"] == transfer.read_session(
        write_session(tmp_path, "t", [human("x", at="2026-12-19T12:00:00.000Z")]), tmp_path)["started"]


def test_the_words_around_the_apps_wrapping_are_what_counts(tmp_path):
    wrapped = human("", content=[{"type": "text", "text": "<system-reminder>bağlam</system-reminder>"},
                                 {"type": "text", "text": "Asıl soru"}])
    assert read(write_session(tmp_path, "s", [wrapped]), tmp_path)["first_request"] == "Asıl soru"


SECRET_PART = {
    "sk-abcdefghijklmnop1234": "abcdefghijklmnop1234",
    "ghp_" + "a1" * 18: "a1" * 18,
    "Bearer abc.def-123456": "abc.def-123456",
    "https://kullanici:gizli@ornek.test/x": "gizli",
    "parola=Deneme123": "Deneme123",
    "A1b2" * 10: "A1b2" * 10,
}


@pytest.mark.parametrize("secret", ["sk-abcdefghijklmnop1234", "ghp_" + "a1" * 18, "Bearer abc.def-123456",
                                    "https://kullanici:gizli@ornek.test/x", "parola=Deneme123", "A1b2" * 10])
def test_mask_hides_what_looks_like_a_secret(secret):
    masked = transfer.mask(f"önce {secret} sonra")
    assert SECRET_PART[secret] not in masked and transfer.HIDDEN in masked
    assert masked.startswith("önce ") and masked.endswith(" sonra")


@pytest.mark.parametrize("secret", [
    "AKIAABCDEFGHIJKLMNOP", "AIza" + "B" * 35, "eyJhbGciOi.eyJzdWIiOi.c2lnbmF0dXJl",
    "-----BEGIN RSA PRIVATE KEY-----\nMIIEow\nabc\n-----END RSA PRIVATE KEY-----",
    "token: zz9", "api key = qq7", "xoxb-1234567890-abc", "github_pat_11AAbb22", "Zm9v" * 9 + "YmFy+/==",
    "DB_PASSWORD=hunter2", "export GITHUB_TOKEN=abc123", "OPENAI_API_KEY=sk-ab", "my_secret: q1w2e3",
])
def test_mask_knows_the_other_kinds(secret):
    masked = transfer.mask(f"önce {secret} sonra")
    assert transfer.HIDDEN in masked and masked.startswith("önce ") and masked.endswith(" sonra")
    assert secret not in masked


@pytest.mark.parametrize("text", [
    "Dün 19.12.2026 tarihinde Ayşe ile toplantı yaptık, 14:30'da bitti.",
    "~/Projects/ornek-proje/docs/tasarim/2026-12-19-oturum-aktarimi.md",
    "60f5d01c-bd92-4240-931f-cbd4a7f40a96",
    "sürüm 0.4.2 yayında mı?",
    "skip-list and task-runner",
])
def test_mask_leaves_ordinary_words_alone(text):
    assert transfer.mask(text) == text


@pytest.mark.parametrize("text, secret", [
    ("sunucunun şifresi: Xy7pq9!a ile gir", "Xy7pq9!a"),
    ("parolası=abc123xyz", "abc123xyz"),
    ("şifrem Kedi2024! unuttum", "Kedi2024!"),
    ("pw: Gizli123", "Gizli123"),
    ("Authorization: Basic dXNlcjpwYXNz", "dXNlcjpwYXNz"),
    ("mysql -u root -pS3cretPass", "S3cretPass"),
    ("ŞİFRESİ: Gizli99", "Gizli99"),
    ("PAROLASI = Deneme55", "Deneme55"),
    ("mysqldump -h db -pAb12cd ornek", "Ab12cd"),
])
def test_mask_hides_a_password_typed_with_a_suffix_or_after_a_word(text, secret):
    masked = transfer.mask(text)
    assert secret not in masked and transfer.HIDDEN in masked


def test_mask_keeps_the_words_around_a_password():
    assert transfer.mask("şifrem Kedi2024! unuttum") == f"şifrem {transfer.HIDDEN} unuttum"
    assert transfer.mask("sunucunun şifresi: Xy7pq9!a ile gir") == f"sunucunun şifresi: {transfer.HIDDEN} ile gir"
    assert transfer.mask("mysql -u root -pS3cretPass ornek") == f"mysql -u root -p{transfer.HIDDEN} ornek"


@pytest.mark.parametrize("text", [
    "şifre nedir", "parola ekranını düzelt", "password reset page", "token limit aşıldı",
    "mysql -u root -p ornek", "mysql -h db -P3306 -u root",
])
def test_mask_leaves_a_password_word_with_an_ordinary_word_alone(text):
    assert transfer.mask(text) == text


def test_the_assignment_rule_stops_at_the_end_of_the_line():
    assert transfer.mask("token:\nsonraki satır") == "token:\nsonraki satır"


WRAPPED = [
    "<system-reminder>Bugün 19.12</system-reminder>\nSiteyi güncelle",
    "<openbot_memory>eski not</openbot_memory> Merhaba",
    "Önceki konuşmadan\n--- collaborator message ---\nŞunu da yap",
    "<task-notification><task-id>x</task-id></task-notification>",
    "<system-reminder>r</system-reminder> <ci-event>kırmızı</ci-event>",
    "Sadece düz bir istek",
]


def test_typed_matches_the_hooks_own_reading():                                   # the two copies stay in step
    for sample in WRAPPED:   # a <system-reminder> block, an <openbot_…> block, the forward marker, a machine event
        assert transfer.typed(sample) == ("" if hook.machine_sent(sample) else hook.user_words(sample))
    assert transfer.MACHINE_EVENT.pattern == hook.MACHINE_EVENT.pattern
    assert transfer.HOST_BLOCK.pattern == hook.HOST_BLOCK.pattern and transfer.HOST_FORWARD == hook.HOST_FORWARD


def test_a_cut_off_last_line_and_bad_bytes_do_not_raise(tmp_path):
    path = write_session(tmp_path, "s", [human("ilk"), said("tamam")])
    with path.open("ab") as f:
        f.write(b'\xff\xfe\n["user"]\n"user"\n{"type":"user","message":"x"}\n{"type":"user","mess')
    r = read(path, tmp_path, final=True)
    assert r["first_request"] == "ilk" and r["requests"] == 1
    assert "User: ilk" in transfer.render(path)
    odd = write_session(tmp_path, "odd", [human("saat yok", at="2026-13-40T99:00:00.000Z")])
    assert read(odd, tmp_path)["started"]                    # the file's own time stands in


def test_a_file_that_cannot_be_read_gives_no_record(tmp_path):
    assert transfer.read_session(tmp_path / "yok.jsonl", tmp_path) is None


def test_folder_of_writes_the_home_as_a_tilde_on_any_system():
    assert transfer.folder_of("/Users/ornek/Projects/ornek", "/Users/ornek") == "~/Projects/ornek"
    assert transfer.folder_of("C:\\Users\\ornek\\Projects\\ornek", "c:\\users\\ornek") == "~/Projects/ornek"
    assert transfer.folder_of("/srv/is", "/Users/ornek") == "/srv/is"
    assert transfer.folder_of("/Users/ornek", "/Users/ornek/") == "~"
    assert transfer.folder_of("/Users/ornekler/x", "/Users/ornek") == "/Users/ornekler/x"


def test_session_files_are_the_jsonl_files_one_folder_down(tmp_path):
    a = write_session(tmp_path, "a", [human("x")])
    b = write_session(tmp_path, "b", [human("y")], folder="-Users-ornek-Projects-baska")
    (tmp_path / ".claude" / "projects" / "-x" / "a" / "subagents").mkdir(parents=True)
    (tmp_path / ".claude" / "projects" / "-x" / "a" / "subagents" / "agent.jsonl").write_text("{}\n")
    assert sorted(transfer.session_files(tmp_path)) == sorted([a, b])
    assert transfer.session_files(tmp_path / "bos") == []


def test_the_reader_table_names_claude_code(tmp_path):
    reader = transfer.READERS[transfer.ASSISTANT]
    path = write_session(tmp_path, "a", [human("x")])
    assert reader.files(tmp_path) == [path]
    assert reader.read(path, tmp_path, computer="Evdeki-Mac")["id"] == "a"
    assert reader.render(path).startswith("User: x")


def test_computer_defaults_to_the_short_name_of_this_one(tmp_path, monkeypatch):
    monkeypatch.setattr(transfer.platform, "node", lambda: "Evdeki-Mac.local")
    r = transfer.read_session(write_session(tmp_path, "a", [human("x")]), tmp_path)
    assert r["computer"] == "Evdeki-Mac"


def test_tool_result_lines_are_never_parsed(tmp_path, monkeypatch):
    big = {"type": "user", "isSidechain": False, "timestamp": "2026-12-19T11:54:00.000Z",
           "message": {"role": "user", "content": [{"type": "tool_result", "tool_use_id": "t0",
                                                    "content": "y" * 2_000_000}]}}
    path = write_session(tmp_path, "s", [human("dosyayı oku"), said("", tools=("Read",)), big, human("devam")])
    sizes, real = [], json.loads

    def spy(s, *a, **kw):
        sizes.append(len(s))
        return real(s, *a, **kw)

    monkeypatch.setattr(transfer.json, "loads", spy)
    r = read(path, tmp_path, final=True)
    assert r["requests"] == 2 and sizes and max(sizes) < 100_000


def test_only_user_and_title_lines_are_parsed(tmp_path, monkeypatch):
    copy = {"type": "api-request-blob",   # a copy of a request: holds "role":"user", is far larger than any typed line
            "message": {"role": "user", "content": [{"type": "text", "text": "q" * 300_000}]}}
    path = write_session(tmp_path, "s", [human("ilk"), copy])
    spaced = dict(human("ikinci", at="2026-12-19T12:00:00.000Z"), sessionId="s", cwd=str(tmp_path))
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(spaced, ensure_ascii=False, separators=(",", ": ")) + "\n")   # a space after each colon
    sizes, real = [], json.loads

    def spy(s, *a, **kw):
        sizes.append(len(s))
        return real(s, *a, **kw)

    monkeypatch.setattr(transfer.json, "loads", spy)
    r = read(path, tmp_path, final=True)
    assert r["requests"] == 2 and max(sizes) < 100_000


def test_a_compacted_session_keeps_its_first_request(tmp_path):
    lines = [human("ilk istek"), said("…"), human("This session is being continued…", isCompactSummary=True),
             human("devam")]
    r = read(write_session(tmp_path, "s", lines), tmp_path, final=True)
    assert r["first_request"] == "ilk istek" and r["requests"] == 2


def test_folder_and_branch_come_from_the_last_typed_line(tmp_path):
    lines = [human("a", cwd=str(tmp_path / "eski"), gitBranch="main"),
             human("b", cwd=str(tmp_path / "Projects" / "yeni"), gitBranch="dal")]
    r = read(write_session(tmp_path, "s", lines), tmp_path)
    assert r["folder"] == "~/Projects/yeni" and r["branch"] == "dal"


def test_render_gives_words_and_tool_names_only(tmp_path):
    result = {"type": "user", "isSidechain": False,
              "message": {"role": "user", "content": [{"type": "tool_result", "tool_use_id": "t0",
                                                       "content": "DOSYANIN-ICERIGI"}]}}
    thinking = {"type": "assistant", "isSidechain": False,
                "message": {"role": "assistant", "content": [{"type": "thinking", "thinking": "GIZLI-DUSUNCE"}]}}
    side = said("YAN-ZINCIR", isSidechain=True)
    path = write_session(tmp_path, "s", [
        human("<system-reminder>HATIRLATMA</system-reminder>Dosyayı oku, şifre: hunter2xyz"),
        thinking, said("Okuyorum.", tools=("Read",)), result, side,
        human("<task-notification>BITTI</task-notification>"), said("Bitti.")])
    text = transfer.render(path)
    assert text.splitlines() == ["User: Dosyayı oku, şifre: [hidden]", "Assistant: Okuyorum.", "[tool: Read]",
                                 "Assistant: Bitti."]
    for absent in ("DOSYANIN-ICERIGI", "GIZLI-DUSUNCE", "YAN-ZINCIR", "HATIRLATMA", "BITTI", "hunter2xyz"):
        assert absent not in text


def test_render_over_the_limit_keeps_both_ends(tmp_path):
    lines = [human("BAŞTAKİ istek")] + [said(f"cevap {i} " + "z" * 50) for i in range(200)] + [human("SONDAKİ istek")]
    path = write_session(tmp_path, "s", lines)
    whole = transfer.render(path, max_chars=10**9)
    text = transfer.render(path, max_chars=1000)
    assert text.startswith("User: BAŞTAKİ istek") and text.endswith("User: SONDAKİ istek")
    assert len(text) < 1200 and f"{len(whole) - 1000} characters left out" in text


@pytest.mark.parametrize("text, secret", [
    ("Authorization: Basic dXNlcjpwYXNz", "dXNlcjpwYXNz"),
    ('curl -H "authorization: basic dXNlcjpwYXNz"', "dXNlcjpwYXNz"),
    ("Basic dXNlcjpwYXNzMQ==", "dXNlcjpwYXNzMQ=="),
])
def test_mask_hides_a_basic_credential(text, secret):
    masked = transfer.mask(text)
    assert secret not in masked and transfer.HIDDEN in masked


@pytest.mark.parametrize("text", ["add basic tests", "basic settings page", "Basic kurulum adımları"])
def test_mask_leaves_the_word_basic_alone(text):
    assert transfer.mask(text) == text


@pytest.mark.parametrize("folder, name", [
    ("~/Library/Application Support/Claude/scratch-workspaces/aaa/bbb/scratch-2026-12-19-3d1977", "no folder"),
    ("~/AppData/Roaming/Claude/scratch-workspaces/aaa/bbb/scratch-2026-12-19-3d1977", "no folder"),
    ("~/Projects/ornek/.claude/worktrees/sakin-ornek-1a2b3c", "ornek"),
    ("~/Projects/ornek/.claude/worktrees/sakin-ornek-1a2b3c/alt", "ornek"),
    ("~/Projects/ornek", "ornek"),
    ("~/Projects/scratch-workspaces/ornek", "ornek"),
    ("", "-"),
])
def test_project_of_names_the_folder_a_session_is_shown_by(folder, name):
    assert transfer.project_of(folder) == name


@pytest.mark.parametrize("text", ["yalova-ornek-sk-sitesi", "ornek-xoxb-takimi1", "~/Projects/yalova-ornek-sk-sitesi/x"])
def test_mask_leaves_a_name_holding_a_key_prefix_alone(text):
    assert transfer.mask(text) == text


@pytest.mark.parametrize("text", ["anahtar sk-abcdef1234567890", "key=sk-abcdefghijklmnop1234",
                                  "(sk-abcdef1234567890)", "xoxb-1234567890-abc", "sk-abcdef1234567890"])
def test_mask_still_hides_a_key_after_punctuation_or_space(text):
    masked = transfer.mask(text)
    assert transfer.HIDDEN in masked and "1234567890" not in masked and "abcdef" not in masked
