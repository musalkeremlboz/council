"""Where the owner writes something down in the page: a quick note, and a line to one of their agents.

A quick note becomes a page in the owner's own list of notes in Notion. A line to an agent
goes through OpenBot's door on this machine (openbot_api.py). Whoever has the panel key can use these boxes, so a box writes
to the one agent its settings name and to no other, says in every message what may be done with it, and takes only a few
messages an hour. What an agent answers is shown as plain words and carried out by nobody.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import logging
import re
import secrets
import time

from . import openbot_api
from .learn import find_secret
from .ledger import Ledger
from .notion_api import Unsure
from .panels_home import NAME_SHOWN, UNKNOWN, UNREACHABLE, Refused, _choice, _title, handle_of


log = logging.getLogger("council.panels")

TALK = ("note", "bring", "ask")
NOTE_MAX, TITLE_MAX = 20_000, 100
NOTES_SHOWN, NOTES_KNOWN = 8, 60
SAID_MAX, ANSWER_MAX = 500, 2000
TALK_KEPT = 8            # the last lines of a box
AN_HOUR, AT_ONCE = 12, 3   # messages a box sends in an hour, and those that wait for an answer together
ASK_AGAIN = 3.0          # seconds between two looks at the same answer
GIVEN_UP = 3600          # an answer that did not come in an hour does not come
READY_FOR = 60.0         # seconds the agents that can be reached are known
NO_SECRETS = "Bu bir şifreye ya da anahtara benziyor, kaydedilmedi."
NO_REPLY = "Cevabı burada görünecek: en çok {n} kısa Türkçe cümle, düz yazı, teknik terim yok."
BRING = ("Kullanıcı bunu Notion'daki raf kutusundan yazdı:\n\n«{text}»\n\nİşin: söylediği oyunu, kitabı, filmi, diziyi ya da "
         "podcast'i doğru rafa eklemek.{recipe} Zaten varsa ikinci kez ekleme, onu söyle. Hangi eser olduğu anlaşılmıyorsa "
         "eklemeden önce tek bir soru sor. Bu kutudan silme, paylaşma, ödeme ve mesaj gönderme istenemez. ")
ASK = ("Kullanıcı bunu Notion'daki \"Beni bekleyenler\" kutusundan soruyor:\n\n«{text}»\n\n{about}İşin: COUNCIL notlarına bakıp "
       "anlatmak: iş ne, şu an ne durumda, kullanıcının yapacağı ilk şey ne. Yalnız bilgi ver: bir şey değiştirme, silme, gönderme. "
       "Bilmediğini uydurma, bilmiyorum de. ")


def _digest(text) -> str:
    return hashlib.sha256(str(text or "").strip().encode()).hexdigest()[:16]


class Talk:
    """Mixed into panels.Panels, which gives it ``config``, ``now``, ``kept`` and the rest."""

    def _start_talk(self, door) -> None:
        self._door = door or openbot_api.Door(wait=0)
        self._looked: dict[str, float] = {}
        self._agents: tuple[float, list[str]] | None = None
        self._ledger = Ledger(self.files)

    def book_in(self) -> None:
        """New lines of the expense book become money records."""
        if self._ledger.step(lambda: self._mine(), self._own_store, self._exact()):
            self.ask(("money", "budget"), True)

    # ---------- quick notes ----------
    # The owner's Mac opens a small window from the corner of the screen (mac/hizli-not) and sends what was typed there. In
    # the page the notes are Notion's own list, so this panel has no picture of its own.
    def _note_rows(self, limit: int = NOTES_SHOWN) -> list[dict]:
        return self._rows(self.config["note"]["list"], {}, newest=True, limit=limit)

    def _state_note(self) -> dict:
        notes = []
        for row in self._note_rows():
            try:
                made = dt.datetime.fromisoformat(row["created_time"]).astimezone(self.now().tzinfo)
            except ValueError:
                made = None
            url = str(row.get("url") or "")
            notes.append({"id": handle_of(row["id"]), "title": _title(row)[:TITLE_MAX], "url": url if url.startswith("https://") else "",
                          **({"date": made.date().isoformat(), "time": f"{made:%H:%M}"} if made else {})})
        return {"notes": notes}

    def _do_note(self, action, args) -> str:
        """The whole text each time. A note that was changed in Notion since is left as it is: the text goes into a new one.
        ``draft`` is the window's own name for the note, by which it is known when an answer got lost."""
        if action != "write":
            raise Refused(UNKNOWN)
        text = str(args.get("text") or "").replace("\r\n", "\n").strip()
        if not 1 <= len(text) <= NOTE_MAX:
            raise Refused(f"Not 1 ile {NOTE_MAX} harf arasında olmalı.")
        if find_secret(text):
            raise Refused(NO_SECRETS)
        first, _, rest = text.partition("\n")
        title = re.sub(r"^(?:#{1,6} |- \[[ x]\] |[-*] |\d+\. )", "", first.strip()) or first.strip()
        body = rest.strip() if len(title) <= TITLE_MAX else text
        source, written = self.config["note"]["list"], self.kept.read().get("notes") or {}
        draft = args.get("draft") if isinstance(args.get("draft"), str) and 8 <= len(args["draft"]) <= 64 else ""
        page = next((p for p, (_, known) in written.items() if handle_of(p) == args.get("note") or draft and known == draft), None)
        if page and not any(r["id"] == page for r in self._note_rows(NOTES_KNOWN)):
            page = None   # thrown away in Notion
        if page and self._note_now(page) == written[page][0]:
            self._update(source, page, {self._heading(source): title[:TITLE_MAX]})
            now = _digest(self._client.call("PATCH", f"/v1/pages/{page}/markdown", {
                "markdown_version": "v2", "type": "replace_content", "replace_content": {"new_str": body}}).get("markdown"))
        else:
            try:
                page = self._create(source, title[:TITLE_MAX], {}, icon=self.config["note"].get("icon"), text=body)
            except Unsure:   # the row may be there all the same
                page = next((r["id"] for r in self._note_rows(3) if _title(r) == title[:TITLE_MAX]), None)
                if not page:
                    raise Refused(UNREACHABLE, 502) from None
            now = self._note_now(page)
        with self.kept.change() as kept:
            notes = kept.setdefault("notes", {})
            notes.pop(page, None)
            notes[page] = [now, draft]
            for old in list(notes)[:-NOTES_KNOWN]:
                del notes[old]
        self._here.extra = {"wrote": handle_of(page)}
        return ""

    def _note_now(self, page: str) -> str:
        """What stands in a note, as a mark to compare."""
        return _digest(self._client.call("GET", f"/v1/pages/{page}/markdown").get("markdown"))

    # ---------- a line to an agent ----------
    def _reachable(self, agent: str) -> bool:
        """Whether OpenBot takes messages for the agent of a box: the owner opens that for each of them."""
        now = time.monotonic()
        if not self._agents or now - self._agents[0] > READY_FOR:
            try:
                self._agents = (now, [a["name"].strip().casefold() for a in self._door.agents()])
            except openbot_api.OpenBotError:
                self._agents = (now, [])
        return agent.casefold() in self._agents[1]

    def _talk_lines(self, panel: str) -> list[dict]:
        return list((self.kept.read().get("talk") or {}).get(panel) or [])

    def _change_line(self, panel: str, key: str, new: dict) -> None:
        with self.kept.change() as kept:
            for x in (kept.get("talk") or {}).get(panel) or []:
                if x["id"] == key:
                    x.update(new)

    def _listen(self, panel: str) -> None:
        """Looks whether an answer has come."""
        now = time.monotonic()
        for x in self._talk_lines(panel):
            if x["status"] not in ("working", "owner") or now - self._looked.get(x["id"], -ASK_AGAIN) < ASK_AGAIN:
                continue
            self._looked[x["id"]] = now
            try:
                new = self._heard(self._door.reply(x["agent"], x["delivery"]))
            except openbot_api.OpenBotError:
                old = (self._exact() - dt.datetime.fromisoformat(x["at"])).total_seconds() > GIVEN_UP
                new = {"status": "failed", "answer": "Cevap gelmedi."} if old else {}
            if new and any(x.get(k) != v for k, v in new.items()):
                self._change_line(panel, x["id"], new)

    @staticmethod
    def _heard(found: dict) -> dict:
        if found["status"] == "done":
            return {"status": "done", "answer": str(found.get("answer") or "").strip()[:ANSWER_MAX] or "Tamam."}
        if found["status"] == "failed":
            return {"status": "failed", "answer": "Ajan bitiremedi."}
        return {"status": "owner", "answer": "Ajan OpenBot'ta senden onay bekliyor."} if found["status"] == "waiting_for_owner" \
            else {"status": "working"}

    def _talk_state(self, panel: str) -> dict:
        agent = str(self.config[panel]["agent"])
        self._listen(panel)
        lines = self._talk_lines(panel)
        return {"agent": agent, "ready": self._reachable(agent), "busy": any(x["status"] == "working" for x in lines),
                "today": self.now().date().isoformat(),
                "talk": [{"id": x["id"], "text": x["text"], "about": x.get("about", ""), "status": x["status"],
                          "answer": x.get("answer", ""), "date": x["at"][:10], "time": x["at"][11:16]} for x in lines]}

    def _state_bring(self) -> dict:
        return self._talk_state("bring")

    def _state_ask(self) -> dict:
        return {**self._talk_state("ask"), "tasks": [
            {"id": handle_of(r["id"]), "name": r["title"][:NAME_SHOWN]} for r in self._tasks("wait")]}

    def _do_bring(self, action, args) -> str:
        recipe = self.config["bring"].get("recipe")
        return self._say("bring", action, args, lambda text: BRING.format(
            text=text, recipe=f" Tarifi: {recipe}." if recipe else "") + NO_REPLY.format(n=2), "")

    def _do_ask(self, action, args) -> str:
        record = None
        if args.get("task"):
            known = {handle_of(r["id"]): r for r in self._tasks("wait")}
            record = known[_choice(args, "task", known)]
        about = ""
        if record:
            cells = [("Sorduğu iş", record["title"]), ("Alan", record.get("area")), ("Sıradaki adım", record.get("next")),
                     ("Son gün", record.get("due")), ("Not", record.get("note"))]
            about = "".join(f"{name}: {' '.join(str(value).split())[:600]}\n" for name, value in cells if value) + "\n"
        return self._say("ask", action, args, lambda text: ASK.format(text=text, about=about) + NO_REPLY.format(n=5),
                         record["title"][:NAME_SHOWN] if record else "")

    def _say(self, panel: str, action, args: dict, words, about: str) -> str:
        if action == "clear":
            with self.kept.change() as kept:
                talk = kept.setdefault("talk", {})
                talk[panel] = [x for x in talk.get(panel) or [] if x["status"] == "working"]
            return ""
        if action != "send":
            raise Refused(UNKNOWN)
        text = " ".join(str(args.get("text") or "").split())
        if not 2 <= len(text) <= SAID_MAX:
            raise Refused(f"Mesaj 2 ile {SAID_MAX} harf arasında olmalı.")
        if find_secret(text):
            raise Refused("Bu bir şifreye ya da anahtara benziyor, gönderilmedi.")
        agent, now, lines = str(self.config[panel]["agent"]), self._exact(), self._talk_lines(panel)
        hour = [t for t in (self.kept.read().get("said") or {}).get(panel) or []
                if 0 <= (now - dt.datetime.fromisoformat(t)).total_seconds() < 3600]
        if len(hour) >= AN_HOUR:
            raise Refused("Bu saat çok yazıldı. Biraz sonra yeniden dene.", 429, "slow")
        if sum(x["status"] == "working" for x in lines) >= AT_ONCE:
            raise Refused("Önceki mesajların cevabı bekleniyor.", 409)
        if not self._reachable(agent):
            raise Refused(f"{agent} şu an mesaj almıyor. OpenBot'ta onun yerel betik izni açılmalı.", 409)
        try:
            found = self._door.send(agent, words(text), "Notion")
        except openbot_api.OpenBotError as e:
            log.warning("an agent was not reached: %s", type(e).__name__)
            raise Refused("Ajana ulaşılamadı. Biraz sonra yeniden dene.", 502) from None
        line = {"id": secrets.token_hex(6), "text": text, "about": about, "at": now.isoformat(timespec="seconds"), "agent": agent,
                "delivery": found["delivery"], **self._heard(found)}
        with self.kept.change() as kept:
            kept.setdefault("said", {})[panel] = [*hour, line["at"]]
            kept.setdefault("talk", {})[panel] = [*lines, line][-TALK_KEPT:]
        return ""
