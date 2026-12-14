# OpenBot ajanına hafızadan iş gönderme · Uygulama planı

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Hafızaya bağlı bir uygulama (Claude Duet) aynı makinedeki OpenBot ajanlarını listeleyebilsin, birine iş gönderebilsin ve cevabını alabilsin.

**Architecture:** Yeni `council/openbot_api.py`, OpenBot'un yerel otomasyon arayüzüyle (`<OpenBot>/automation/url` + `token`, yalnız 127.0.0.1) konuşan tek modüldür; ağ işi yalnız oradadır. `server.py` üç ince MCP aracı ekler. `duet.py` ön büro metnine bir cümle ekler.

**Tech Stack:** Python 3, standart kütüphane `urllib` (yeni bağımlılık yok), mevcut `MCPServer`, pytest.

**Spec:** `docs/tasarim/2026-12-14-openbot-ajana-gonder.md`

## Global Constraints

- Yeni bağımlılık eklenmez; HTTP için `urllib.request`.
- `INSTRUCTIONS` (oturum başı yönergesi) değişmez.
- `WAIT` = 45 saniye, yoklama aralığı 2 saniye, her HTTP isteği en çok 20 saniye.
- `text` boş olamaz, en çok 20.000 karakter.
- `url` yalnız `http://127.0.0.1:<port>` ya da `http://localhost:<port>`.
- Anahtar (token) hiçbir dönüşe, hata metnine ya da günlüğe girmez.
- Mesajın başına eklenen satır: `[COUNCIL · <gönderen>]` ve bir satır sonu; gönderen `apps.APPS[key].name` ya da "COUNCIL".
- Bitmiş durumlar: `completed` → done; `failed`, `interrupted`, `cancelled` → failed.
- Duet metni: araç adı yok, alt çizgi yok, biçimlendirme yok, "two jobs"/"İki işin var" yapısı korunur, en çok 1500 karakter.
- Araç adları README'de yalnız "Desteklenen yardımcılar" / "Supported agents" bölümünde.
- Depoya girecek dosyalara ev klasörü yolu yazılmaz.

## Review Focus

- OpenBot gönderimden hemen sonra yeniden başlar: bağlantı hatası → dosyaları bir kez yeniden oku, aynı `clientMessageId` ile bir kez daha dene; iki mesaj gitmemeli. (Task 1, `test_retry_after_restart_reuses_the_message_id`)
- `url` dosyası sonunda satır sonu ya da boşluk taşır: kırpılarak okunmalı. (Task 1, `test_files_are_read_trimmed`)
- Ajan adı farklı büyük-küçük harfle ya da boşlukla yazılır ("hephaistos "): bulunmalı. (Task 1, `test_find_agent_by_name_ignores_case_and_space`)
- OpenBot 403 `This agent does not allow local scripts.` ya da 429 döner: düz cümleli `{"error": ...}` olmalı, istisna fırlamamalı. (Task 1, `test_refusals_become_plain_errors`)
- Kapı hiç yokken araç çağrılır: diğer araçlar etkilenmeden, beklemeden hata döner. (Task 2, `test_tools_without_openbot_answer_at_once`)

---

### Task 1: OpenBot yerel arayüz istemcisi

**Files:**
- Create: `council/openbot_api.py`
- Test: `tests/test_openbot_api.py`

**Interfaces:**
- Produces:
  - `WAIT: float = 45.0`, `POLL: float = 2.0`, `TIMEOUT: float = 20.0`, `MAX_TEXT: int = 20_000`
  - `automation_dir() -> Path | None`: spec'teki sıra (`COUNCIL_OPENBOT_AUTOMATION`; `pwd.getpwnam("openbot").pw_dir/.config/OpenBot/automation`; sunucuyu çalıştıran kullanıcının OpenBot klasörü). İlk var olan klasör, yoksa `None`.
  - `class OpenBotError(Exception)`: mesajı kullanıcıya gösterilecek düz cümle.
  - `class Door:` `__init__(self, folder: Path | None = None, wait: float = WAIT, poll: float = POLL)`
    - `agents(self) -> list[dict]`: `[{"id", "name"}]`
    - `send(self, agent: str, text: str, sender: str = "COUNCIL") -> dict`
    - `reply(self, agent: str, delivery: str) -> dict`
  - `send`/`reply` dönüşleri spec'teki tablo: `{"status": "done"|"working"|"waiting_for_owner"|"failed", "agent": <ad>, ...}`. Hata durumlarında `OpenBotError` fırlatır (araç katmanı `{"error": str(e)}` yapar).

Testlerin hepsi tek bir sahte OpenBot ile çalışır: `tests/test_openbot_api.py` içinde `http.server.ThreadingHTTPServer` 127.0.0.1:0'da arka iş parçacığında. Uç noktaları: `GET /v1/agents`, `POST /v1/agents/<id>/messages` (gövdeyi ve `clientMessageId`yi kaydeder, `{"messageId", "deliveries":[{"id","recipientAgentId","status":"queued"}]}`), `GET /v1/agents/<id>/deliveries/<d>` (testin ayarladığı durum dizisini sırayla döner), `GET /v1/agents/<id>/pending` (`{"prompts":[],"approvals":[],"browserTakeovers":[]}` ya da ayarlı). `Authorization: Bearer <token>` yanlışsa 401. Fixture geçici klasöre `url` (sonunda `\n`) ve `token` yazar ve `Door(folder, wait=1.0, poll=0.05)` verir.

- [ ] **Step 1: Write the failing tests**

```python
def test_lists_agents(door):            assert door.agents() == [{"id": "agent-1", "name": "Hephaistos"}]
def test_send_waits_for_the_answer(door, fake):
    fake.statuses["d1"] = ["queued", "running", "completed"]; fake.answer = "tamam"
    out = door.send("Hephaistos", "dene", sender="Claude Duet")
    assert out == {"status": "done", "agent": "Hephaistos", "answer": "tamam"}
    assert fake.bodies[0]["text"] == "[COUNCIL · Claude Duet]\ndene"
    assert fake.bodies[0]["clientMessageId"].startswith("council-")
def test_slow_agent_gives_a_number_then_the_answer(door, fake):
    fake.statuses["d1"] = ["running"] * 1000
    out = door.send("Hephaistos", "uzun iş")
    assert out["status"] == "working" and out["delivery"] == "d1" and "hint" in out
    fake.statuses["d1"] = ["completed"]; fake.answer = "bitti"
    assert door.reply("Hephaistos", "d1") == {"status": "done", "agent": "Hephaistos", "answer": "bitti"}
def test_agent_waiting_for_owner(door, fake):
    fake.statuses["d1"] = ["running"] * 1000; fake.pending = {"prompts": [{}], "approvals": [], "browserTakeovers": []}
    out = door.send("Hephaistos", "x")
    assert out["status"] == "waiting_for_owner" and out["delivery"] == "d1"
def test_failed_turn(door, fake):
    fake.statuses["d1"] = ["failed"]; fake.error = "boom"
    assert door.send("Hephaistos", "x") == {"status": "failed", "agent": "Hephaistos", "error": "boom"}
def test_restart_rereads_url_and_token_once(door, fake, folder):   # token rotated: first call 401, files rewritten
def test_retry_after_restart_reuses_the_message_id(door, fake):   # first POST drops the connection after recording
    # assert len({b["clientMessageId"] for b in fake.bodies}) == 1 and fake.messages_queued == 1
def test_files_are_read_trimmed(door): ...                        # url file ends with "\n  " -> works
def test_find_agent_by_name_ignores_case_and_space(door):          # door.send(" hephaistos ", ...) works; by id too
def test_two_agents_with_one_name_is_an_error(door, fake):        # OpenBotError mentioning "ID"
def test_unknown_agent_lists_the_known_names(door):                # OpenBotError text contains "Hephaistos"
def test_refusals_become_plain_errors(door, fake):                 # 403 {"error":"This agent does not allow local scripts."} and 429 -> OpenBotError with that sentence
def test_no_folder_is_a_plain_error(tmp_path):                     # Door(tmp_path/"yok").agents() -> OpenBotError, no wait
def test_remote_url_is_refused(folder):                            # url "http://10.0.0.5:9" -> OpenBotError, no request made
def test_empty_or_long_text_is_refused(door):                      # "" and "x"*20_001 -> OpenBotError
def test_token_never_leaks(door, fake):                            # every return value and every OpenBotError str() lacks the token
def test_automation_dir_order(tmp_path, monkeypatch):              # env var wins; missing folders skipped; None when none
```

Bodies the fake must support are listed above; write each test's asserts as in its comment.

- [ ] **Step 2: Run to verify they fail**

Run: `.venv/bin/pytest tests/test_openbot_api.py -q`
Expected: FAIL, `ModuleNotFoundError: council.openbot_api`

- [ ] **Step 3: Implement `council/openbot_api.py`**

`_target()` reads `url` and `token` (stripped) on every call and checks the URL with `urllib.parse` (scheme `http`, host `127.0.0.1` or `localhost`, a port). `_request(method, path, body=None)` sends with a 20 s timeout; on 401 or a connection error it reads the files once more and, only if they changed, tries once again; other non-2xx become `OpenBotError` with OpenBot's `error` text or `OpenBot answered HTTP <code>.`. `send` makes one `clientMessageId` and passes the same body to both attempts. Waiting: poll the delivery every `poll` seconds until `wait`; while `queued`/`running`, also read `/pending` and stop with `waiting_for_owner` if any list is non-empty. Module docstring says, in the project's style, why the door exists and that it is reached only on this machine.

- [ ] **Step 4: Run to verify they pass**

Run: `.venv/bin/pytest tests/test_openbot_api.py -q`
Expected: all pass, under 15 s.

- [ ] **Step 5: Commit**

```bash
git add council/openbot_api.py tests/test_openbot_api.py
git commit -m "feat(openbot): a client for OpenBot's local automation door"
```

### Task 2: Üç MCP aracı

**Files:**
- Modify: `council/server.py` (araçlar `council_unlearn`un ardına)
- Test: `tests/test_agent_tools.py`

**Interfaces:**
- Consumes: Task 1'deki `Door`, `OpenBotError`, `automation_dir`; `apps.known`, `apps.APPS`.
- Produces (MCP araçları):
  - `council_agents() -> dict`: `{"agents": ["Hephaistos", ...]}` ya da `{"error": ...}`
  - `council_agent_send(agent: str, text: str, app: str = "") -> dict`
  - `council_agent_reply(agent: str, delivery: str) -> dict`

Docstrings (modelin gördüğü tek açıklama), kısa ve İngilizce: `council_agents` "List the OpenBot agents on this machine that accept work (the owner turned on Local scripts for them)."; `council_agent_send` "Send work to an OpenBot agent and wait up to 45 s for its answer. Pass `app` as in council_context. If it is still working you get a delivery number: ask later with council_agent_reply. If it waits for the owner, tell the owner to answer in OpenBot; never answer for them."; `council_agent_reply` "The state and answer of work sent earlier with council_agent_send. Does not wait."

`Door` her çağrıda `Door(automation_dir())` ile yaratılır (sunucu açılırken OpenBot kapalı olabilir). Gönderen: `apps.APPS[k].name if (k := apps.known(app)) else "COUNCIL"`. `OpenBotError` → `{"error": str(e)}`. Araçlar `async def` olur ve `Door` çağrısını `anyio.to_thread.run_sync` ile iş parçacığında çalıştırır (45 s bekleyiş sunucunun diğer isteklerini durdurmasın).

- [ ] **Step 1: Write the failing tests**

`tests/test_agent_tools.py`, Task 1'in sahte OpenBot'unu `tests/test_openbot_api.py`den içe aktarır (gerekirse fixture'ı `tests/conftest.py`'ye taşı), `COUNCIL_OPENBOT_AUTOMATION`ı onun klasörüne ayarlar, `openbot_api.WAIT`/`POLL`u monkeypatch ile kısaltır, sunucuyu `conftest.built` ile kurar ve araçları `asyncio.run(mcp.call_tool(name, args))` ile çağırır.

```python
def test_list_send_and_reply_through_the_tools(...):
    # council_agents -> {"agents": ["Hephaistos"]}
    # council_agent_send(agent="hephaistos", text="dene", app="Duet") -> status done, answer
    # the fake saw "[COUNCIL · Claude Duet]\ndene"
    # slow agent: send -> working + delivery; council_agent_reply(agent, delivery) -> done
def test_unknown_or_missing_app_signs_as_council(...):  # app="chatgpt" and app="" -> the fake saw text starting "[COUNCIL · COUNCIL]\n"
def test_tools_without_openbot_answer_at_once(...):  # env var -> missing folder; each tool returns {"error": ...} in < 1 s; council_search still works
def test_instructions_unchanged():                 # server.INSTRUCTIONS mentions none of the three tool names
```

- [ ] **Step 2: Run to verify they fail**

Run: `.venv/bin/pytest tests/test_agent_tools.py -q`
Expected: FAIL, unknown tool `council_agents`

- [ ] **Step 3: Implement the three tools in `council/server.py`**

- [ ] **Step 4: Run the new tests and the whole suite**

Run: `.venv/bin/pytest -q; echo "exit=$?"`
Expected: all pass, `exit=0` (read the code from `echo`, with nothing piped after pytest).

- [ ] **Step 5: Commit**

```bash
git add council/server.py tests/test_agent_tools.py tests/conftest.py
git commit -m "feat(server): list, send to and hear back from OpenBot agents"
```

### Task 3: Duet metni ve README

**Files:**
- Modify: `council/duet.py` (`_FRONT` en ve tr)
- Modify: `README.md`, `README.en.md` (yalnız "Desteklenen yardımcılar" / "Supported agents" tablosunda OpenBot satırı)
- Test: `tests/test_duet.py`

**Interfaces:**
- Consumes: yok (metin).

- [ ] **Step 1: Write the failing test**

```python
def test_the_front_desk_text_passes_work_to_agents():
    en = duet.text("", "en").lower()
    assert "openbot" in en and "agent" in en and "answer in openbot" in en
    tr = duet.text("", "tr")
    assert "OpenBot" in tr and "OpenBot'ta cevaplamasını" in tr
```

Mevcut testler (biçim yok, alt çizgi yok, "two jobs" ve "third" yok, ≤1500 karakter) değişmeden geçmeli.

- [ ] **Step 2: Run to verify it fails**

Run: `.venv/bin/pytest tests/test_duet.py -q`
Expected: FAIL on the new test only

- [ ] **Step 3: Add one sentence to each `_FRONT` text**

"Specialist work stays with the agent that owns it…" cümlesinin ardına. Tam metin:
- en: `When work belongs to an OpenBot agent, list the agents that take work, send it to the right one, and ask again later if no answer came yet; if the agent waits for the owner, tell the owner to answer in OpenBot.`
- tr: `Bir iş bir OpenBot ajanına aitse iş alabilen ajanları listele, işi doğru ajana gönder, cevap henüz gelmediyse sonra yeniden sor; ajan sahibini bekliyorsa sahibe OpenBot'ta cevaplamasını söyle.`

README OpenBot satırının ikinci sütununa (tr) `"Local scripts" açık ajanlarına hafıza üzerinden iş gönderilebilir (council_agents, council_agent_send).` ve (en) `Agents with "Local scripts" on can take work through the memory (council_agents, council_agent_send).`; üçüncü sütuna `İş gönderme Linux sunucuda elle denendi.` / `Sending work was tried by hand on a Linux server.` ekle.

- [ ] **Step 4: Run to verify it passes**

Run: `.venv/bin/pytest tests/test_duet.py tests/test_site_build.py -q`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add council/duet.py tests/test_duet.py README.md README.en.md
git commit -m "feat(duet): the front desk can pass work to OpenBot agents"
```

### Task 4: Bütün dal denetimi ve PR

- [ ] **Step 1:** Ayrı bir inceleyici bütün dalı olağan akışı izleyerek inceler: Duet ön büro metni → `council_agents` → `council_agent_send` (bitmeyen iş) → `council_agent_reply`; OpenBot yeniden başladığında; OpenBot hiç yokken.
- [ ] **Step 2:** Bütün testleri çalıştır ve gerçek çıkış kodunu oku: `.venv/bin/pytest -q; echo "exit=$?"` → `exit=0`.
- [ ] **Step 3:** Dalın değiştirdiği dosyalarda ev klasörü yolu ara: `git diff main --name-only | xargs grep -n "/Users/\|/home/" ` → yalnız ana dalda zaten olanlar.
- [ ] **Step 4:** Dalı gönder, PR aç, PR'ın açıldığını GitHub'dan doğrula (numara, durum, son commit); denetimler yeşilse birleştir.
- [ ] **Step 5 (sahibin onayıyla):** Sunucuyu yeni koda geçir (beceri: `projects/council/skills/council-sunucusunu-yeni-koda-gecirme.md`), sonra Hephaistos'a gerçek bir `council_agent_send` çağrısı.
