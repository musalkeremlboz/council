"""The connector shelf: a vault note, ``bagdastirici-rafi.md``, that names the connectors the user keeps off.

A connector that is on puts its whole tool list into every session. The note says which ones stay off, what each is
for and how to bring one back; the session start carries one short line about them, so an agent knows a missing tool
can be had. COUNCIL itself switches nothing on or off. The note is plain Markdown, edited by hand or by an agent.
"""
from __future__ import annotations

import logging
import re

SHELF = "bagdastirici-rafi.md"
CLOSED = "Kapalı duranlar"
LINE_CHARS = 400  # the whole line at session start
ITEM_CHARS = 60   # one connector in it

EMPTY = f"""# Bağdaştırıcı rafı

Bağdaştırıcı, yardımcıyı dış bir hizmete bağlayan parçadır. Açık duran her biri araç listesini her oturumun başına
ekler. Seyrek kullanılan ve çok araçlı olanlar kapalı durur, gerekince açılır. Raf boşken hiçbir şey değişmez.

## {CLOSED}

Her satıra bir bağdaştırıcı yazılır: tire, adı, ne işe yaradığı.

## Açık duranlar

Sık kullanılanlar burada durabilir.

## Yardımcı ne yapar

1. İş kapalı duran birini gerektiriyorsa kullanıcıya söyle ve açmak için sor.
2. Uygulamada bağdaştırıcı açma aracın varsa onunla aç; yoksa kullanıcıya hangisini açacağını söyle. Araçlar bir
   sonraki mesajda gelebilir.
3. İş bitince kapat ve haber ver. Kapatmak bütün oturumları etkileyebilir: başka bir oturum kullanıyorsa ya da emin
   değilsen önce sor.
4. Bir bağdaştırıcıyı rafa kullanıcı isteyince ya da onaylayınca ekle.
5. Giriş isteyene kullanıcı kendisi girer. Şifre ve anahtar bu nota yazılmaz.
"""


def closed(text: str) -> list[str]:
    """The list lines under the closed heading, one per connector."""
    m = re.search(rf"^##[ \t]+{CLOSED}[ \t]*$(.*?)(?=^##?[ \t]|\Z)", text, re.M | re.S)
    return [" ".join(x.split()) for x in re.findall(r"^[-*][ \t]+(\S.*)$", m.group(1), re.M)] if m else []


def start_line(store) -> str:
    """One line for the session start, "" when nothing is kept off or the note cannot be read."""
    try:
        items = closed(store.read(SHELF).text)
    except Exception:  # the shelf must never stop the start context from being served
        logging.getLogger("council").warning("connector shelf left out", exc_info=True)
        return ""
    if not items:
        return ""
    head = "[COUNCIL connector shelf] Kept off to keep sessions light: "
    tail = f". If the work needs one, read {SHELF} and ask the user."
    items = [x if len(x) <= ITEM_CHARS else x[:ITEM_CHARS - 1].rstrip() + "…" for x in items]
    for n in range(len(items), 0, -1):
        rest = f"; {len(items) - n} more" if n < len(items) else ""
        line = head + "; ".join(items[:n]) + rest + tail
        if len(line) <= LINE_CHARS:
            return line
    return ""
