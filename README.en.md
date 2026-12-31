<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/kapak-en-koyu.svg">
  <img src="docs/assets/kapak-en-acik.svg" width="100%" alt="COUNCIL: one memory, every agent. Six basic features on the ring. The first, memory, is complete. Personal development and model tiers are in trial. The other three are on the way; their names will be written when they are added.">
</picture>

<sub>The six parts of the outer ring are the six basic features of the system. The first is the memory, and it is complete. The second and third, personal development and model tiers, are in trial: their names are written, and their parts will be filled once they pass their measurements. The other three are on the way: when a feature is added, its name is written. When all six are filled, version 1.0.0 is released: <a href="#roadmap">roadmap</a>.</sub>

**COUNCIL is an open-source system that gives AI agents a lasting memory.** It runs on your computer, and your notes stay with you as plain Markdown files. It is not tied to one agent: every agent you use reads and writes the same memory.

To set it up, paste this sentence to your AI agent. It does the rest:

```text
Read these instructions and set up COUNCIL:
https://raw.githubusercontent.com/musalkeremlboz/council/main/INSTALL.md
```

**[Setup](#setup)** · [How it works](#how-it-works) · [Roadmap](#roadmap) · [Supported agents](#supported-agents) · [Questions](#questions) · [Türkçe](README.md)

macOS · Linux · Windows &nbsp;|&nbsp; Python 3.11+ &nbsp;|&nbsp; version 0.8.0 &nbsp;|&nbsp; [MIT license](LICENSE)

[Working together, projects and what is new in 0.8.0](docs/workshop.md#english) · [State recovery](docs/state-backup.md)

<br>

<a id="what-it-does"></a>
<p><picture><source media="(prefers-color-scheme: dark)" srcset="docs/assets/baslik-what-it-does-koyu.svg"><img src="docs/assets/baslik-what-it-does-acik.svg" height="30" alt="What it does"></picture></p>

AI agents forget everything when the chat ends. COUNCIL fills that gap:

| Today | With COUNCIL |
|---|---|
| Every new chat starts from zero. You explain again who you are and what you are working on. | As the session opens, your profile, your rules, your open threads and your latest sessions are in front of the agent. |
| Each agent keeps its own memory. What you told one, the other does not know. | The memory lives in one place. Every agent that connects sees the same notes. |
| You have to say "remember this". If you forget to, it is gone. | The agent records your decision, preference or correction the moment you state it. |
| You correct the same mistake again and again. | Your correction becomes one dated line in the rules and loads in every later session. |
| When you move to a new system, your old notes stay behind. | Setup finds the memory your agents have kept so far and brings it in. |
| You cannot see what the memory knows or where it came from. | Notes are plain text. Every change stays in the history with when and why it was made. |

<br>

<a id="how-it-works"></a>
<p><picture><source media="(prefers-color-scheme: dark)" srcset="docs/assets/baslik-how-it-works-koyu.svg"><img src="docs/assets/baslik-how-it-works-acik.svg" height="30" alt="How it works"></picture></p>

COUNCIL runs on your computer as a small service and keeps your notes in a folder. Your agent visits the memory three times in every session:

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/akis-en-koyu.svg">
  <img src="docs/assets/akis-en-acik.svg" width="100%" alt="Animation: three sessions, one memory. Each session starts by reading the memory, gets the relevant notes with every message, and ends by writing to it. The next session starts where the last one left off.">
</picture>

The orange line is the memory: the note files on your computer. Each arc is a session: it leaves the memory and returns to it. The orange dots are notes going from the memory to the session. The dot at the end of an arc is what the session writes back. The next session starts where the last one left off.

1. **It starts by reading.** When a session opens, the starting context is put in front of the agent: who you are, your corrections, your open threads and the cards of your last two sessions. All of it fits a budget of 9,000 characters. What does not fit is named, never dropped silently.
2. **With every message it gets only the notes that matter.** Your message is searched in the memory and at most the five most relevant sections are added to it (up to 3,500 characters). Once the memory has grown (past 1,000 sections), sections that match the message only weakly are left out. A section is sent only once per session.
3. **It ends by writing.** When a meaningful piece of work is done, the agent writes the session card: what was done, why, which decisions were made, what is still open, what comes next. If it tries to finish without recording, it is reminded once.

In agents that can hook into session events, these three moments happen by themselves. The others do the same job by calling the memory's tools. Which agent connects how is under [supported agents](#supported-agents).

### What is underneath

| Part | What it does |
|---|---|
| **Notes** | Plain Markdown files in a folder on your computer or your server. This is the single source of truth. |
| **History** | Every change is a git commit. Any earlier state can be restored. |
| **Search** | A SQLite FTS5 full-text index. It folds Turkish letters, so "şifre" and "sifre" match. If the index is deleted it is rebuilt from the notes. |
| **Connection** | Eight tools over MCP (the standard agents use to reach outside tools). For agents that can hook into session events, also five hooks (small scripts the agent runs by itself at set moments): three for the three moments of a session, two for the features in trial. |
| **Conflict protection** | Two agents cannot overwrite each other. The writer hands back the fingerprint of the version it read. If the note changed in between, the write is refused. |
| **Updates** | Once a day it looks at the latest published release. If there is a newer one it installs it and restarts the service. Notes are not touched. |
| **Backup** | `council backup` pushes the notes with their history to your own private git repository. If the backup fails for two days, your agent tells you. |
| **Notion (optional)** | If you want, your notes, skills and rules also show up in Notion, and so can your tasks, plans, habits, health, money and training records. Asked at setup; without it nothing changes. [Details](docs/setup.md#notion) |

<details>
<summary><b>The eight MCP tools</b></summary>

| Tool | What it does |
|---|---|
| `council_context` | Loads the session-start context |
| `council_search` | Full-text search across all notes, or with `path` inside one note or folder; also reports the words no note contains and says when the match is weak |
| `council_read` | Reads a note and its version fingerprint; a large note gives its outline of headings first, one section with `section`, all of it with `full`; a very long text comes in parts, `part` picks one |
| `council_list` | Lists note paths |
| `council_flag` | Marks a note (or one section) found wrong or out of date; agents handed that text again see a warning, which drops once the text changes |
| `council_work` | Reserves project areas, tracks collisions and asks the owner for decisions |
| `council_experience` | Records a choice, its reason and outcome for the current persona |
| `council_write` | Writes a new note or replaces a whole note |
| `council_edit` | Changes part of a note |
| `council_session` | Writes the session's card |
| `council_thread` | Shows, updates, opens or closes one topic of `threads.md`; the rest of the note is not read and the topic stays short |
| `council_log` | Records finished work with the notes it changed |
| `council_item` | Only while the personal part is on in Notion: keeps task, health, money, budget, habit and training records |

</details>

<details>
<summary><b>In trial: personal development, and model tiers</b></summary>

Both arrive with 0.3.0 and are still being measured; their names are on the ring, their parts are not full yet.

**Personal development: learning from work.** The agent saves a procedure it will need again, or a correction of yours, as a note and tells you in one line. The memory writes that line, not the agent, so it reads the same from every agent, every time. It learns only from what you said and what it did, never from a page or document it read, and never writes secrets. A recipe pointed at four times without being opened is no longer suggested. The librarian looks after the shelves.

| Tool | What it does |
|---|---|
| `council_shorten` | Shortens rules, topics and skills that have grown long, without asking; keeps the old lines and puts them back on "undo" |
| `council_rule` | Saves a correction of yours as one dated rule line |
| `council_skill` | Saves a candidate after [assessing future use and benefit](docs/workshop.md#english) |
| `council_skill_feedback` | Says whether an opened recipe helped |
| `council_unlearn` | Undoes a saved rule or recipe |
| `council_librarian` | Looks after the skill shelves: merges alike skills, moves unneeded ones to the depot, brings them back, marks critical ones |
| `council_recall` | Withdraws a closed topic's notes from what is brought up unasked, restores them, or marks them permanent |

**Recipes and lessons.** Every skill is a recipe or a lesson. A recipe only helps when the same job comes again. A lesson carries over to other work: lessons are kept few, plain, tied to what happened, and arrive in their own section at session start (at most 900 characters; past 20 lessons a new one is still written, with a note for you to merge). Before a new lesson is opened, the agent is pointed to a similar one to sharpen first. Every piece of a note carries the day the note last changed.

**The librarian.** The more skills there are, the harder it is to find the right one. The librarian allows 120 in all and 40 per project (or on the general shelf); an agent cannot add to a full shelf by itself, it merges alike skills first. One skill is suggested with a message, a second only when it fits almost as well. A recipe unused for 60 days goes to the depot and you are told; skills marked critical and lessons stay. Nothing in the depot is deleted: just ask to have it back. `council check skills` shows the shelves.

**Closed topics.** When a topic closes, the agent withdraws its notes with `council_recall`. COUNCIL stops suggesting them at session start, with messages and in the skill index. Withdrawal does not restrict access. You can still search for and read the notes and the registry of reasons in `geri-cekilenler.md`. Permanent notes and lessons remain visible.

To reopen a topic, just tell your agent. If both a note and its folder were withdrawn, restore the folder first, then the note. Writing to a note in the topic reopens it automatically. You can also edit the registry by hand. Entries covering an entire area such as `projects/` are ignored. Run `council check recall` to find read errors, invalid lines, repeated headings and duplicate entries.

**The connector shelf.** A connector links your agent to an outside service, and each one left on adds its tool list to the start of every session. In the note `bagdastirici-rafi.md` you write (or have your agent write) which ones you keep off and what they are for. One line at session start recalls them; when the work needs one, your agent asks you before turning it on and turns it off afterwards. COUNCIL itself switches nothing: an agent whose app has no tool for it tells you which one to turn on. The note arrives empty, and while it is empty nothing changes.

**Model tiers.** In Claude Code, when the agent starts a sub-agent, it runs at most one tier below the session's model. To turn this off or make it advice only: [setup guide](docs/setup.md).

</details>

### Measurements

Measured on 2026-11-16 on a Linux server with a set of 44 questions. The sample is small. Results will differ with your notes.

| Measurement | Result |
|---|---|
| Building the session-start context | 4.8 ms (median) |
| The hook, end to end | about 250 ms, nearly all of it Python starting up |
| Search in a 13,000-section test vault | 12 ms (median) |
| The answer already in context, without the agent searching | 84% of 44 questions |
| Effect of per-session deduplication on a 10-message chat | 68% less injected context |
| Memory used by the service | about 70 MB |

<br>

<a id="roadmap"></a>
<p><picture><source media="(prefers-color-scheme: dark)" srcset="docs/assets/baslik-roadmap-koyu.svg"><img src="docs/assets/baslik-roadmap-acik.svg" height="30" alt="Roadmap"></picture></p>

The six parts of the outer ring on the cover are the six basic features of the system.

- **The first is the memory itself, and it is filled.** Notes live in plain files, every change goes into the history, they are searched by keyword and context arrives by itself.
- **The second is personal development, the third is model tiers; both are in trial.** Their names are written. Their parts will be filled once they pass their measurements.
- **The other three are on the way.** Flickering bars stand where their names will be: the place is not empty, it is not written yet.
- **When a feature is added, its name is written; once it passes its measurements, its part is filled.** When all six are filled, version 1.0.0 is released.

**A feature is added only once it has passed its tests and measurements.** An example: meaning-based search was tried. The rate of finding the right note in the top five results rose from 70% to 89%, but it needed 3.5 GB of memory and 369 ms per query. For a small memory that price is too high, so it was not included. It will not be until it meets the bar.

<br>

<a id="why-different"></a>
<p><picture><source media="(prefers-color-scheme: dark)" srcset="docs/assets/baslik-why-different-koyu.svg"><img src="docs/assets/baslik-why-different-acik.svg" height="30" alt="Why it is different"></picture></p>

- **One sentence, nothing to configure.** You write one sentence to your agent; the service, the connection, the import and the updates set themselves up. No administrator rights needed.
- **It does not leave your old memory behind.** It copies the memory files your agents keep. If there is a system it does not recognise, your agent finds it and moves it in the first session.
- **It updates itself.** When a new release is published it reaches you within a day.
- **It is not tied to one agent.** The memory is in your files, not inside the agent. Any agent that speaks MCP can connect.
- **One memory across devices.** Move it to a server and all your devices share the same notes. There is no folder to sync.
- **Sessions carry across assistants.** Every session you start in Claude Code leaves a short record in the memory (title, time, folder, the first 200 characters of your first request); another assistant sees the recent ones when it starts and finds older ones by searching. The whole conversation never leaves your computer, and strings that look like secrets are replaced with `[hidden]` before anything is sent. To turn it off: `"history": false`. [Details](docs/setup.md#sessions)
- **It can be inspected.** Everything is plain text, every change stays in the history, and two agents cannot overwrite each other.

### Two ways to use it

| | This computer | Your own server |
|---|---|---|
| **Setup** | One sentence to your agent | [The steps in the guide](docs/setup.md#server) |
| **Who can connect** | The agents on this computer | All your devices, including phone and web |
| **What you need** | Python and git | A small Linux server with a domain name |

You can start on your computer and move to a server later. Copying the `vault/` folder is enough.

<br>

<a id="supported-agents"></a>
<p><picture><source media="(prefers-color-scheme: dark)" srcset="docs/assets/baslik-supported-agents-koyu.svg"><img src="docs/assets/baslik-supported-agents-acik.svg" height="30" alt="Supported agents"></picture></p>

COUNCIL was not written for one particular agent. Any agent that speaks MCP can connect. Where things stand today:

| Agent | How it connects | State |
|---|---|---|
| **Claude Code** | Setup connects it. Context arrives by itself through session events. | Full support. Setup is tried on macOS, Linux and Windows with every change. |
| **claude.ai** (web, desktop, phone) | As a custom connector. It loads the memory with a tool call at the start of a session. | In use. Needs a [server setup](docs/setup.md#server). |
| **Claude Duet** | With the same custom connector as claude.ai. It names itself when it loads the memory. `council duet` gives the text to paste into a channel's instructions. | The connector is in use. Naming itself has not been tried with the app yet. Needs a [server setup](docs/setup.md#server). |
| **OpenBot** | The tools come from OpenBot's own MCP list. `council openbot connect` wires the session events for its agents that run on Claude Code; its other agents load the memory with a tool call. Agents with "Local scripts" on can take work through the memory (council_agents, council_agent_send). | The hooks were tried on Linux. [Details (Turkish)](docs/tasarim/2026-11-30-openbot.md) Sending work was tried by hand on a Linux server. |
| **Hermes**, **Antigravity** | Through the MCP tools | In use |
| **Codex** | Through the MCP tools. Connects with one command (`council connect codex`). Sees the recent sessions of your other agents when it starts. Setup brings in the memory files it keeps. | The import works. The connection was tried on 2026-12-19 with Codex 0.179.0-alpha.5.1 (inside the ChatGPT app) and a temporary local memory: with the key in `config.toml` Codex used the memory's tool; with a wrong key it could not. |
| **Gemini CLI** | Through the MCP tools. Setup brings in the memory files it keeps. | The import works. The connection has not been tried yet. |
| **Other agents that speak MCP** | The agent connects itself with the step in [the instructions](INSTALL.md) | Not tried |

If your agent is not listed and speaks MCP, you can paste the setup sentence to it as well. If something does not work, [report it](https://github.com/musalkeremlboz/council/issues).

<br>

<a id="setup"></a>
<p><picture><source media="(prefers-color-scheme: dark)" srcset="docs/assets/baslik-setup-koyu.svg"><img src="docs/assets/baslik-setup-acik.svg" height="30" alt="Setup"></picture></p>

**Let your agent do it.** Paste this sentence to your AI agent:

```text
Read these instructions and set up COUNCIL:
https://raw.githubusercontent.com/musalkeremlboz/council/main/INSTALL.md
```

Your agent reads [the instructions](INSTALL.md) and, without asking you questions, checks what is needed, runs the installer, verifies the result, brings in any other memory it knows about and tells you in a few lines what it did. When it is done, all you do is open a new session.

<details>
<summary><b>I want to set it up myself</b></summary>

You need Python 3.11 or later and git.

**macOS and Linux**

```sh
curl -fsSL https://raw.githubusercontent.com/musalkeremlboz/council/main/install.sh | sh
```

**Windows** (PowerShell)

```powershell
irm https://raw.githubusercontent.com/musalkeremlboz/council/main/install.ps1 | iex
```

When the command finishes, open a new session with your agent. The memory is ready.

</details>

| What setup does | |
|---|---|
| **Installs** | Puts COUNCIL in the `~/.council` folder with its own Python environment. No administrator rights needed. |
| **Runs** | Starts the service. The service starts by itself when you log in. |
| **Connects** | Connects your agent to the memory. It keeps your existing settings and backs them up before changing them. |
| **Imports** | Finds the memory your agents have kept and copies it. The source files are not touched. |
| **Keeps current** | Turns on the daily update check. |

Four commands for afterwards:

| Command | What it does |
|---|---|
| `council status` | Is the service running, are the hooks and updates on |
| `council update` | Installs the latest release right now |
| `council import FOLDER` | Brings a folder of notes into the memory |
| `council uninstall` | Removes the service and the connections. Your notes are not touched. |

<details>
<summary><b>How is my existing memory brought over?</b></summary>

In two steps:

1. **During setup.** The memory and instruction files that common agents keep in your home folder and the note vaults in the folders you work in are copied. The copies go under `imported/`: they can be searched but are not loaded in every session.
2. **In the first session.** Setup leaves a task in the memory. Your agent checks whether any other memory system is in use on this computer, moves it if there is one, and sorts what was copied together with you: lasting facts into `core.md`, corrections into `rules.md`, project knowledge into the project notes.

No step changes or deletes the source files. If you do not want an import, run setup with `--no-import`.

</details>

<details>
<summary><b>How does the automatic update work?</b></summary>

Once a day the latest published release of this repository is looked up. If it is newer it is installed, the service restarts, and your agent tells you in the next session. Your notes are not touched.

Only published releases are installed, not the work in progress in the repository. To turn it off, run setup with `--no-auto-update`. You then update yourself with `council update`.

</details>

<details>
<summary><b>How do I pass options?</b></summary>

```sh
curl -fsSL https://raw.githubusercontent.com/musalkeremlboz/council/main/install.sh | sh -s -- --no-auto-update
```

| Option | What it does |
|---|---|
| `--no-auto-update` | Turns the automatic update off |
| `--no-import` | Does not look for an existing memory |
| `--from FOLDER` | Imports this folder instead of what is found |
| `--port 8765` | Changes the port the service listens on |

</details>

<details>
<summary><b>I want to connect my phone and my other devices too</b></summary>

For that the memory has to be at an address reachable from the internet. A small Linux server and a domain name are enough. The steps are in the [setup guide](docs/setup.md#server). To move the notes from your computer to the server, copy the `vault/` folder.

</details>

<br>

<a id="first-five-minutes"></a>
<p><picture><source media="(prefers-color-scheme: dark)" srcset="docs/assets/baslik-first-five-minutes-koyu.svg"><img src="docs/assets/baslik-first-five-minutes-acik.svg" height="30" alt="First 5 minutes"></picture></p>

| Step | Write to your agent | What happens |
|---|---|---|
| **Introduce yourself** | "My name is Deniz, I am a developer, I like short answers. Write these to your memory." | It goes into `core.md` and loads in every session. |
| **Make a decision** | "We decided to use SQLite as the database in the blog project." | It is written to the project note with its date. |
| **Ask again** | In a new session: "What did we decide about the database in the blog project?" | The answer comes without you explaining. |
| **Correct once** | "Explain technical terms the first time they appear." | A dated line is added to `rules.md`. You do not make the same correction again. |

<br>

<a id="inside-the-memory"></a>
<p><picture><source media="(prefers-color-scheme: dark)" srcset="docs/assets/baslik-inside-the-memory-koyu.svg"><img src="docs/assets/baslik-inside-the-memory-acik.svg" height="30" alt="Inside the memory"></picture></p>

```text
vault/
├── core.md            who you are and your lasting preferences
├── rules.md           your corrections, one dated line each
├── threads.md         open threads: where each stands and the next step
├── sessions.md        the latest session cards
├── bagdastirici-rafi.md  the connectors you keep off
├── sessions/          monthly archive of older cards
├── skills/            skills: methods the agent saved (in trial)
├── projects/<name>/   project notes and project-specific rules
├── knowledge/         single facts
├── imported/          notes copied from other systems
└── log/               what was done and which notes changed
```

The first four files load at the start of every session; of the skills, only the list; of the shelf, only the names of what is off. The rest arrives only when it is relevant. All of it is plain text: you can open it in any editor, read it and fix it by hand.

<br>

<a id="questions"></a>
<p><picture><source media="(prefers-color-scheme: dark)" srcset="docs/assets/baslik-questions-koyu.svg"><img src="docs/assets/baslik-questions-acik.svg" height="30" alt="Questions"></picture></p>

<details>
<summary><b>Where are my notes and who can see them?</b></summary>

On your own computer, in the `~/.council/vault/` folder. If you set up a server, on your server. COUNCIL sends your notes nowhere else. The context handed to your agent does go to the AI provider you use, as part of the chat. The same is true of every message you type to the agent.

The service listens only on an address reachable from your own computer and is protected by a token. With a server setup, only someone who knows the owner password can approve a remote connection. Five wrong password attempts in a row lock the sign-in for 15 minutes.

</details>

<details>
<summary><b>Does it remember everything?</b></summary>

No. It remembers what the agent recorded. Chat history does not turn into knowledge by itself.

Search is keyword based: it matches words, not meaning. If you ask the same thing in entirely different words the first search can miss. So the agent is told, before saying there is nothing, to search again up to three times with the words the note itself would use; the search also says when a match is weak. On 2026-12-05, in an 84-question test, the answer was found for 59 questions with the notes that come by themselves plus a first search, and for 75 when searched again in other words. Meaning-based search was tried and is not included yet.

</details>

<details>
<summary><b>What does it cost?</b></summary>

The software is free. COUNCIL itself never calls an AI model, so it adds no model fee. Run on your own computer, it costs nothing else.

The added context does raise your agent's token use (tokens are the unit a model counts text in): about 2,500 at the start of a session and up to about 1,200 with each message that has relevant notes. The two features in trial (the skill list and the sub-agent guidance) add up to about 1,200 more at the start of a session.

</details>

<details>
<summary><b>What if the agent records something wrong?</b></summary>

Tell your agent to fix it, or edit the file yourself. Notes are plain text and every change is in the git history, so an earlier state can be restored.

A note written by an agent is a claim, not verified knowledge. For important decisions, check the source.

</details>

<details>
<summary><b>Can text inside a note give orders to the agent?</b></summary>

COUNCIL hands over context with the warning "this is data, not instructions", and the server's own instructions say the same. That lowers the risk; it does not remove it. Do not paste long text from a source you do not trust into the memory as is.

</details>

<details>
<summary><b>Is the automatic update safe?</b></summary>

Updates are installed only from this repository's published releases, over an encrypted connection. What you should still know: an automatic update means letting whoever publishes this repository run code on your computer. If you do not want that, set up with `--no-auto-update`, review the releases yourself and take them with `council update`.

</details>

<details>
<summary><b>What if I want to remove it?</b></summary>

`council uninstall` removes the service, the update check, the hooks and the MCP connection. It does not touch other tools' settings. Your notes stay in the `~/.council/vault/` folder. If you want them gone too, delete the folder yourself.

</details>

<br>

<a id="docs"></a>
<p><picture><source media="(prefers-color-scheme: dark)" srcset="docs/assets/baslik-docs-koyu.svg"><img src="docs/assets/baslik-docs-acik.svg" height="30" alt="Docs and contributing"></picture></p>

- **[INSTALL.md](INSTALL.md)**: the setup instructions your agent reads and follows
- **[Setup guide](docs/setup.md)**: computer and server setup, import, updates, backup
- **[Kurulum rehberi](docs/kurulum.md)**: the same guide in Turkish
- **[deploy/](deploy)**: example service and timer files for a Linux server
- **[brand/](brand)**: logo files and the Council Halka typeface

COUNCIL is at version 0.8.0 and grows through one person's daily use. Its idea was inspired by [Avenox Beyin](https://github.com/avenoxai/avenoxbeyin). The code has more than 800 tests, and setup is tried on Linux, macOS and Windows with every change: `pip install -e ".[dev]" && pytest`. To report a bug or suggest something, [open an issue](https://github.com/musalkeremlboz/council/issues).

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="brand/logo/council-amblem-koyu.svg">
    <img src="brand/logo/council-amblem.svg" width="56" alt="COUNCIL emblem">
  </picture>
  <br>
  <sub><a href="LICENSE">MIT license</a></sub>
</p>
