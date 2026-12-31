# Button panels for a Notion page

Small panels, embedded with `/embed` in your own Notion page, whose buttons change rows in your lists: water, sleep,
games, books, habits, and the panels of a home page (below). They need the Notion connection (`council notion setup`) and a server with a public https address.
The page itself is `site/tus/`; it is served next to the site at `/hafiza/tus/`, on the same origin as `/api/panel/`.

## Set up

1. Give the connection access to the lists (in Notion: the ••• menu of each list > Connections).
2. Write `<data>/notion/panels.json` as the user the service runs as, readable by that user alone (`chmod 600`).
   Leave out the panels you do not want. Every id and name below is made up.
3. In Notion, add `/embed` blocks below your COUNCIL page (columns, callouts, synced blocks and sub-pages are fine;
   pages that are rows of a list are not looked into) with the address `.../hafiza/tus/?w=su`, `?w=uyku`, `?w=oyun`,
   `?w=kitap` or `?w=aliskanlik`.
4. `council notion panels on`

```json
{
  "address": "https://memory.example.com/hafiza/tus/",
  "timezone": "Europe/Istanbul",
  "water": {
    "days": "00000000-0000-0000-0000-000000000001",
    "drinks": "00000000-0000-0000-0000-000000000002",
    "goal": 2500,
    "template": "00000000-0000-0000-0000-000000000009",
    "kinds": {"water": "Water", "tea": "Tea", "coffee": "Coffee"},
    "fields": {
      "days": {"date": "Date", "goal": "Goal"},
      "drinks": {"amount": "Amount", "time": "Time", "kind": "Kind", "day": "Day"}
    }
  },
  "sleep": {
    "nights": "00000000-0000-0000-0000-000000000003",
    "quality": ["Great", "Good", "Fair", "Bad"],
    "factors": ["Late meal", "Screen", "Walk"],
    "fields": {"date": "Date", "bed": "Bed", "wake": "Wake", "quality": "Quality", "factors": "Factors"}
  },
  "game": {
    "games": "00000000-0000-0000-0000-000000000004",
    "sessions": "00000000-0000-0000-0000-000000000005",
    "playing": ["Playing"],
    "fields": {
      "games": {"status": "Status", "cover": "Cover"},
      "sessions": {"game": "Game", "date": "Date", "hours": "Hours", "start": "Start", "end": "End"}
    }
  },
  "book": {
    "books": "00000000-0000-0000-0000-000000000006",
    "reading": ["Reading"],
    "fields": {"status": "Status", "page": "Page", "pages": "Pages", "cover": "Cover"}
  },
  "habit": {},
  "people": {
    "people": "00000000-0000-0000-0000-000000000007",
    "fields": {"birthday": "Birthday", "group": "Group"}
  },
  "market": {
    "list": "00000000-0000-0000-0000-000000000008",
    "value": "Market",
    "new": {"Category": "Market"},
    "repeats": {"haftalık": 7, "aylık": 30},
    "template": "",
    "fields": {"list": "Category", "taken": "Taken", "day": "Day", "count": "Count", "repeat": "Repeat"}
  },
  "watch": {
    "shows": "00000000-0000-0000-0000-000000000010",
    "watching": ["İzliyorum"],
    "watched": "İzledim",
    "fields": {"status": "Status", "kind": "Kind", "season": "Season", "episode": "Episode", "seasons": "Seasons",
               "minutes": "Minutes", "finished": "Finished", "cover": "Cover"}
  },
  "podcast": {
    "episodes": "00000000-0000-0000-0000-000000000011",
    "listening": ["Dinliyorum"],
    "queue": ["Dinlenecek"],
    "heard": "Dinledim",
    "fields": {"status": "Status", "minute": "Minute", "minutes": "Minutes", "finished": "Finished", "podcast": "Podcast",
               "cover": "Cover"}
  },
  "month": {},
  "wait": {},
  "doing": {},
  "dates": {},
  "budget": {},
  "pay": {},
  "train": {},
  "plans": {},
  "health": {},
  "memory": {},
  "exam": {"date": "2030-06-14", "goal": 20},
  "today": {},
  "timer": {"names": ["Meditation", "Guitar", "Lesson"]},
  "morning": {},
  "diary": {
    "list": "00000000-0000-0000-0000-000000000012",
    "value": "Journal",
    "template": "",
    "fields": {"date": "Date", "kind": "Kind"}
  },
  "week": {},
  "debt": {"first": {"Loan": 60000}, "pays": {"Loan": "Loan part"}},
  "weather": {"lat": 41.0, "lon": 29.0},
  "note": {"list": "00000000-0000-0000-0000-000000000013", "icon": {"name": "pencil", "color": "purple"}},
  "library": {
    "book": {"fields": {"by": "Author", "year": "Year", "link": "Link"},
             "words": {"now": "Reading", "next": "Next", "wish": "Want to read", "paused": "Paused", "done": "Read", "dropped": "Dropped"}},
    "watch": {"words": {"now": "İzliyorum", "wish": "İzleyeceğim", "done": "İzledim"}, "kinds": {"film": "Film", "series": "Dizi"}},
    "game": {"words": {"now": "Playing", "wish": "Wish list", "paused": ["Paused", "Unfinished"], "done": "Finished"}},
    "podcast": {"episode": {"released": "Date", "link": "Link"}}
  },
  "bring": {"agent": "Nara", "recipe": "projects/shelves/how-to-add.md"},
  "ask": {"agent": "Nara"}
}
```

- The ids are **data source** ids (in Notion: the list's settings > Manage data sources > Copy data source ID).
- `fields` maps the panel's names (left) to your column names (right). Title columns are found by themselves.
- `timezone`: without it the server's own clock zone is used.
- `goal` (ml) is used when today's row has none.
- `template` (optional; `water`, `sleep`, `game`) is a template id of the days, nights or sessions list, or `"default"`:
  new rows are made from it and take its title, icon and contents. The panel's own values stay.
- `icon` (optional; `water`, `people`) gives a new drink or person one of Notion's icons: `{"name": "water", "color": "blue"}`.
- `quality` is four options, best first. They and `factors` must be the option names in Notion.
- `habit` needs no list: habits are COUNCIL's own records (`personal/habits.md`), so a press is answered at once and
  the list in Notion follows in a few seconds. Its embed is `?w=aliskanlik` (`&gorunum=gecmis` for the past half year).
- `cover` (optional; `game`, `book`, `watch`, `podcast`) is a files column: its first picture stands beside the panel's own. An
  episode has none, so there `podcast` names the relation to its podcast and `cover` the column of that list, which the
  connection must be able to read. The answer carries the address Notion signs for an hour, not the picture.
- `playing` may hold several states; their games are offered in its order.
- Time columns (`time`, `bed`, `wake`, `start`, `end`) may be date columns (with a time) or text columns (`HH:MM`).

## The home page panels

All of them are at `/api/panel/<name>`; a panel is on when its name is in `panels.json`.

**From COUNCIL's own records** (`{}` is all they need). They never wait for Notion and need no list. The lists the
Notion connection keeps of these records are read again when such a panel is opened and while it is looked at, so what you
change there is in the panel in a few seconds; the answer says `soon` until then.

| name | shows | presses |
| --- | --- | --- |
| `wait`, `doing` | open tasks that wait for you; tasks being done | `done`, editing |
| `dates` | the next due dates | editing |
| `budget` | this month's budgets | `spend`, `undo` |
| `pay` | payments not yet paid | `paid` (marks the record; sends no money), editing |
| `train` | the week of the routine | `done`, `undo` |
| `plans` | the notes in `personal/plans/` | none |
| `health` | weight and the last of the other measures | `weight`, `undo` |
| `memory` | how much is remembered, the last notes (the same sieve as the copy in Notion) | none |

A record added by a press and then undone is marked as removed; if the connection already made its row in Notion, that
row goes to the trash, so undo then needs Notion to be reachable.

**From your Notion lists.** An answer is kept for up to 20 seconds.

| name | setting | presses |
| --- | --- | --- |
| `month` | `{}`; birthdays are shown when `people` is set up | none |
| `people` | `people`, `fields.birthday`, `fields.group` | editing |
| `market` | `list`; a row is on it when the `list` column is `value` and it is not `taken`, or its `repeat` days have passed since `day`; `new` are the columns a new item gets | `take`, editing |
| `watch` | `shows`; `seasons` is text such as `9,10` (episodes per season), `kind` tells a film (`Film`) | `next`, `undo` |
| `podcast` | `episodes`, the status names | `start`, `forward`, `heard`, `queue`, `undo` |

### The newer ones

| name (`?w=`) | shows | presses |
| --- | --- | --- |
| `exam` (`sinav`) | one question of the day's lesson, the days left, how ready each lesson is | `answer`, `next`, `more`, `lesson` |
| `today` (`bugun`) | what is left of the day from the other panels that are on | `done`, `undone`, `later`, `undo` |
| `timer` (`sayac`) | a timer that ticks the habit of its name when it ends | `start`, `finish`, `stop` |
| `morning` (`sabah`) | how the morning is and what the body says; kept as a health record of the type "Sabah" | `level`, `sign`, `undo` |
| `diary` (`gunluk`) | one sentence a day, a row of your journal | `write`, `undo` |
| `week` (`karne`) | the last seven days beside the seven before | none |
| `debt` (`borc`) | accounts below zero and how much of each is behind | none |
| `weather` | the weather for the small clock (`widget/?w=saat`) and the best hour for a walk | none |

- `exam` reads your own `<data>/notion/panels.questions.json`: `{"lessons": [{"id", "name", "short"}], "questions": [{"lesson",
  "unit", "topic", "text", "options": [five], "answer": 0-4, "why"}]}`. It stays on the server: the right answer goes out only after a
  press. A wrong answer comes back after three days; the lessons take turns, on the last day they are mixed.
- `timer.names`: up to four names; without it your habits. `train.habit`: the habit that is ticked with a workout.
- `debt.first`: what a debt was at first, when COUNCIL has not seen it; `debt.pays`: how the payments of an account begin when they do
  not name it in `to`.
- **Three settings ask somebody outside** and are off until you write them: `library` (below); `weather` sends the place to open-meteo.com, `"air": true` in
  `watch` sends the names of the series you watch to tvmaze.com, once a day, to put the next episode in the calendar (`fields.original`
  names a column with the original title).
- What the panels remember between two looks (your usual glass, a weekly limit for games, days off, excused days ...) is in
  `<data>/notion/panels.kept.json` and `panels.exam.json`, or in the records themselves.

What the others learned with them: `wait`/`today` `later` (tomorrow, the weekend); a payment that `repeat`s opens the next month's when it
is paid; `habit` `excuse`, two days a month that do not break a run; `game` `limit`; `book` `quote` and the day it ends; `podcast` `queue`, for the new
episodes of the podcasts you follow (they come with `library`);
`market` `receipt` and the names bought often; `budget` `fix` and `drop` of the last five; `dates` `plan`, `step`, `unplan`; `month` `add`
and `off`; `health` `lab`; `memory` `search`.

### The shelves

`book`, `game`, `watch` and `podcast` show more than what is open now when their settings name the words and columns for it. Each part
is off until it is named, so an older `panels.json` keeps working.

| panel | add to its settings | what comes with it |
| --- | --- | --- |
| `book` | `"waiting": ["Next", "Want to read"]`, `"read": "Read"`, `fields`: `author`, `order` (a number), `rating`, `started`, `finished` | the queue (`start`, `first`), `finish`, `rate`, a clock to read by (`sit`, `rise`), a `goal` for the year, pages a day |
| `game` | `"statuses": {"playing", "paused", "wish", "done", "dropped"}` with your words, `fields.games`: `rating`, `started`, `finished`, `total` (a formula of all the hours) | the whole collection (`status`, `rate`) |
| `watch` | `"waiting": ["Next", "Want to watch"]`, `fields`: `rating`, `started` | what to begin (`start`), how many this year, `rate` |
| `podcast` | `"podcasts"` (a list), `"show": {"follow", "rating", "cover"}` | the podcasts (`follow`, `rate`) |

`rating` is a select of stars (`★` to `★★★★★`) or a number.

### One page for all of them

`library` (`?w=medya`) shows the four lists together, for a page of its own: what is open now, what comes soon, new episodes, all the
covers of a kind by where they stand, and one work with its episodes, achievements or pages. Its field looks through your lists and,
asked to, outside them.

| press | what it does |
| --- | --- |
| `status`, `rate`, `page` | where a work stands (`now`, `next`, `wish`, `paused`, `done`, `dropped`), its stars, the page of a book |
| `seen` | a series is watched up to this episode; the last one again takes it back |
| `won` | an achievement, on or off (kept in `panels.works.json`, there is no column for it) |
| `queue` | an episode of a podcast goes into the queue |
| `bring` | a work that was found outside becomes a row of its list, filled in |
| `show`, `find` | changes nothing: one work with all that is known, and a search outside (12 a minute) |

- `library.<panel>` adds to that panel's own settings: `fields` for more columns (`by`, `year`, `released`, `finished`, `genres`, `about`,
  `original`, `publisher`, `platforms`, `isbn`, `cast`, `link`, `season_count`, `episode_count`), `words` for the six states (one word or several), `kinds` for what a film
  and a series are called, `template` (one id, or one for each kind), `episode` and `episode_template` for the rows of podcast episodes.
- **What anybody could look up is not asked from you.** Ninety seconds after a start and every six hours the server looks for what your
  lists do not know yet: episodes and their days, pages, achievements, the new episodes of the podcasts you follow. What you are
  watching is looked at every day, the rest once a month. Only empty cells are filled, and a summary only when it is Turkish.
- It asks Wikidata, Wikipedia, Open Library, Steam, TVMaze, iTunes and the feed of a podcast. **All that leaves the server is the title
  of a work, or the id one of them gave it.** Leave `library` out and nobody is asked. What was found stays in
  `<data>/notion/panels.works.json`; it can be deleted, it is found again.

### Notes and agents

| name (`?w=`) | shows | presses |
| --- | --- | --- |
| `note` | nothing to look at: the little window in the corner of the Mac (`mac/hizli-not`) writes with it. A note is a page of `list`, its first line is the title; the same note written on stays the same page, unless you have changed that page in Notion | `write` |
| `bring` (`raf`) | a line to the agent that keeps your shelves, and what it answered | `send`, `clear` |
| `ask` (`sor`) | a line to an agent about the tasks that wait for you | `send`, `clear` |

`agent` is the name of one agent in OpenBot; the server must reach OpenBot (`council_agents` lists who takes messages) and the owner has to
allow messages for that agent there. `recipe` names a note that tells it how. **Whoever has the panel key can write to these two agents.**
A box therefore writes to no other agent, takes 12 messages an hour, three at a time, sends nothing that looks like a password, and tells
the agent that deleting, paying, sharing and sending cannot be asked from there. Leave the names out and the boxes are off.

**The expense book.** `"budget": {"ledger": "projects/money/book.md"}` names a note with lines like `- 24.12 18:05 · 295 TL · market ·
bread and milk`. A new line becomes one `money` record a few minutes later, so `budget` moves by itself; a line whose amount is corrected
corrects its record. A record of the same day and amount that is there already is not doubled, and what the note held at the beginning
is left as it is.

`water` also answers with the last 7 days and `sleep` with the last 7 nights.

The panel's name stands above it. `&sayfa=<id of a Notion page>` in the embed's address makes it a link to that page.

**Editing** (`habit`, `wait`, `doing`, `dates`, `pay`, `people`, `market`): `add`, `edit`, `remove` and `undo`, behind "Düzenle"
in the panel. The answer's `edit` holds the rows with their full names and the cells that can be changed: the next step and
the day of a task, the day and note of a date, the amount and day of a payment, a birthday (1904 stands for a year that is not
known), how many of an item. `remove` puts the row in Notion's trash; `undo` brings it back within ten minutes.

## The look

`?w=tema` is a panel that chooses how all of them look: a small picture of each look, one touch, and every open frame of the page
(panels and small widgets) loads itself again in the new one. It needs no entry in `panels.json`. The server keeps one word
in `<data>/notion/panels.theme`. Each panel's answer carries it as `theme`, so a page that is open on another device follows
within a minute. The small widgets have no key: they read it with a plain `GET /api/panel/theme`, which tells
nothing else; changing it takes the key.

**Pictures that follow.** Notion has no frame lower than 100 pixels, so a divider is a picture in the page, and the pictures on
cards are too. Name them in `panels.json` and the server changes them after each choice, about two a second (`council notion
panels pictures` does it by hand and says what it could not change; the connection must reach those pages):

```json
"pictures": {
  "address": "https://memory.example.com/hafiza/widget/resim",
  "blocks": { "11111111-1111-1111-1111-111111111111": "yolda" },
  "cells": [{ "page": "22222222-2222-2222-2222-222222222222", "column": "Cover", "name": "kart-su" }],
  "lists": [{ "source": "33333333-3333-3333-3333-333333333333", "column": "Cover", "name": "kart-su" }]
}
```

`blocks` are image blocks, `cells` files columns of single pages (a template among them), `lists` the same column in the newest 60
rows of a list. The names are the files in `site/tus/notion/ayirici/`; every look has all of them. Notion keeps its own copy of a
picture by its address. When you have drawn one anew, add `"version": 2` (then 3, …) under `pictures` and run the command above:
the addresses end in `?v=2` and Notion takes the new picture.

The looks are listed in `site/tus/tema.js` (and `TEMALAR` in `site/build.py`). Most share the scenes in `site/tus/` and bring a sheet,
drawings and an `ek.js` with what they draw in their own way; `piksel` and `ascii` have scenes of their own. `notion` and `renkli` are the
same look: the first is in one colour (`notion/mor.css`), the second in many.
`&tema=<name>` in an address holds that frame to one look.

## Commands

```sh
council notion panels on       # a new key into every embed of the address (and into the clocks, below); the old key stops working
council notion panels status
council notion panels pictures # the dividers and card pictures get the look you chose
council notion panels off      # forgets the key: every panel shows "not connected"
council notion panels window | "/Applications/Hızlı Not.app/Contents/MacOS/HizliNot" --anahtar   # a key for the note window of a Mac
```

### A clock that tells the weather

The small widgets need no key. If the settings hold `"weather": {"lat": …, "lon": …}` and `"clock": "https://memory.example.com/hafiza/widget/"`,
`panels on` also puts the key into the embeds of that address that show the time (`?w=saat`, `?w=telefon`). Such a clock asks the
panel `weather` every half hour; COUNCIL asks open-meteo.com, not more often than that, with those two numbers and nothing else.

## The key

256 bits; the server keeps only its SHA-256. It lives in the part of the embed address after `#`, which the browser
does not send to the server or its access log, and goes to the API in the `Authorization` header (scheme `Panel`),
which Caddy redacts in its logs. It opens the panel routes only. Anyone who can read your Notion page can read it
and press your buttons: after sharing or publishing the page, or if in doubt, run `panels on` again.

The note window of the Mac has a key of its own, in the Mac's Keychain. It opens the panel `note` and no other, and `on` and `off`
leave it as it is; `panels window` makes a new one and ends the old.

A night is dated by the evening you went to bed; a new night begins at 18:00. A session belongs to the day it began.
"Undo" takes back only what a panel wrote in the last 10 minutes (and forgets it when the service restarts).
