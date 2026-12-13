# Pano tahta (draggable board) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Replace the round council table of the Pano page with a dark board where every project is one draggable unit (stage ring, folder, its agents and their papers), positions kept in this browser, and agents animate continuously while they really work.

**Architecture:** A new pure module `tahta.js` places units (start order, free-spot search, clamp, saved fractions, a guarded `localStorage` wrapper). `masa.js` keeps its DOM job but each seat becomes one absolutely positioned `.birim` whose inner layout is plain CSS (flex/grid), so a unit's box contains all its parts and units are kept apart by `tahta.js`. Motion lives in `cizim.js` (poses) and `pano.css` (keyframes), with the wave loop in `masa.js`.

**Tech Stack:** Plain ES modules joined by `pano/build.py` (single-line sibling imports only; top-level names must be unique across all modules), `node --test` for `tests/js/pano_*.test.mjs`, `pytest tests/test_pano.py`.

**Spec:** `docs/tasarim/2026-12-12-pano.md`, section "Ekran: tahta" and the 2026-12-13 decision. Read it first.

## Global Constraints

- Brand: tokens colours only; no shadow, gradient, texture; corners flat, fully round or 45° cut; Council Halka for titles (never under 24 px), DM Sans text, DM Mono small labels. One ember (`--kor`) element per screen: the waiting question's ring and its line.
- All on-screen words are plain Turkish, in `METIN` (`pano/kaynak/js/metin.js`); none hard-coded in other modules.
- Every value from the record reaches markup through `kac()` or `textContent`.
- Units never overlap: at least 12 px between any two unit boxes, and between a unit and the question block, the archive button and the reset button. Units stay inside the board horizontally; the board grows downward (page scrolls), never sideways.
- Drag: pointer moves of less than 5 px are a click (opens the booklet). Handles are the folder and the stage ring only. Keyboard: Alt + arrow on a focused folder moves its unit 24 px.
- Positions: `localStorage` key `pano.tahta.1`, value JSON `{ "<slug>": { "fx": 0..1, "fy": 0..1 } }`, fractions of board width and of the visible board height. Every access in try/catch; without storage the board works and forgets. Nothing is sent anywhere.
- Narrow screens (`W < 700`, mode `dar`): the existing vertical rail list, unchanged, no dragging.
- Motion only while an agent's state is `working`; stopped = eyes closed, nothing moves; `prefers-reduced-motion` gives a complete still picture (writing paper shows two waves).
- Public repository: no real names, paths or session ids in code, tests, docs or commits.

## Review Focus

1. A saved layout from a wide window opened in a narrower one: units must be pulled inside and re-separated, never off-board or overlapping. (Task 1 test `saved positions are clamped and separated`.)
2. Garbage or hostile content in `localStorage` (not JSON, wrong types, NaN, huge lists, `__proto__` keys): ignored, no throw. (Task 1 test `saved layout parser rejects junk`.)
3. A unit grows while placed (a second agent arrives) so it would touch a neighbour: the neighbour moves, not the grown unit. (Task 1 test `a grown unit pushes the later one`.)
4. A click on a folder after a drag must not open the booklet; a click without a drag must. (Task 2 manual check in the browser, recorded in the PR.)
5. Storage that throws on access (sandboxed frame): the page draws normally. (Task 1 test `storage wrapper survives a throwing store`.)

---

### Task 1: `tahta.js`: pure board placement and the storage wrapper

**Files:**
- Create: `pano/kaynak/js/tahta.js`
- Modify: `pano/build.py` (add `"tahta"` to `MODULLER` after `"geometri"`)
- Modify: `pano/kaynak/js/geometri.js` (`kip(W)` returns `"dar"` when `W < 700`, else `"tahta"`; delete `koltukAcilari`, `sutunYerlestir`, `KART_YUKSEKLIGI`, `BASLIK`, `SAG_ACILAR`, `UZUN_ACILAR` once Task 2 no longer uses them: do the deletion in Task 2)
- Test: `tests/js/pano_tahta.test.mjs`, `tests/js/pano_geometri.test.mjs` (kip cases)
- Modify: `tests/test_pano.py::test_build_is_one_self_contained_file` (replace `"localStorage" not in html` with: the only `localStorage` uses are inside `tahtaDeposu`, i.e. `html.count("localStorage") == 1` and `'"pano.tahta.1"' in html`)

**Interfaces:**
- Produces (all exported from `tahta.js`; every top-level name is new across the modules):
  - `TAHTA_ARA = 12`, `TAHTA_KENAR = 8`
  - `tahtaDuzeni({ W, Hg, ust, birimler, kayitli, engeller }) -> { yerler: Map<string,{x,y}>, H: number }`
    - `W` board width, `Hg` visible board height, `ust` first free y (below the question when there is one), `birimler: [{slug, w, h}]` in display order, `kayitli: {slug: {fx, fy}}` (may be `{}`), `engeller: [{x, y, w, h}]`.
    - Saved units first, in display order: requested `(fx*W, fy*Hg)`, clamped to `x ∈ [TAHTA_KENAR, W - w - TAHTA_KENAR]`, `y ≥ TAHTA_KENAR`; if it hits anything placed or an obstacle, `bosYer(..., "yakin")`.
    - Then unsaved units in display order: `bosYer` from `(TAHTA_KENAR, ust)` in `"okuma"` order.
    - `H = max(Hg, lowest unit bottom + TAHTA_KENAR, lowest obstacle bottom + TAHTA_KENAR)`.
  - `bosYer(istek: {x, y, w, h}, dolu: [{x,y,w,h}], W, sira: "yakin"|"okuma") -> {x, y}`: candidates on a 8 px lattice with `x ∈ [TAHTA_KENAR, W - w - TAHTA_KENAR]`, `y ≥ TAHTA_KENAR`, free when no box in `dolu` is within `TAHTA_ARA`; `"yakin"` picks the free candidate nearest the request (Euclidean, ties by y then x), `"okuma"` the first free one at or after the request in reading order (y, then x). Always returns a spot (the lattice extends below every box in `dolu`).
  - `ustUsteMi(a, b, ara = TAHTA_ARA) -> boolean`
  - `kaydiOranla(yerler: Map, W, Hg) -> {slug: {fx, fy}}` (fractions rounded to 4 decimals, clamped 0..1)
  - `kaydiCoz(metin: string|null) -> {slug: {fx, fy}}`: `JSON.parse` in try; keeps at most 50 own keys whose value has finite numeric `fx`, `fy`; clamps 0..1; result built with `Object.create(null)`; anything else `{}`.
  - `tahtaDeposu(pencere) -> { oku(): object, yaz(kayit: object): void, sil(): void }`: key `"pano.tahta.1"`; reads `pencere.localStorage` inside try every call (getter may throw); `oku` returns `kaydiCoz(...)`, never throws.

- [ ] **Step 1: Write the failing tests** in `tests/js/pano_tahta.test.mjs`:
  - `start order fills rows left to right under the question`: `W=1200, Hg=700, ust=200`, four units `300×140`: every y ≥ 200; units 0 and 1 share a y and unit 1 is right of unit 0; no pair `ustUsteMi`; all `x + w ≤ 1200 - 8`.
  - `saved positions are clamped and separated`: two units both saved at `{fx: 0.95, fy: 0.2}` on `W=800`: both inside `[8, 800 - w - 8]`, not overlapping.
  - `a grown unit pushes the later one`: unit A saved at (0.1, 0.1) with h 300, unit B saved at a spot that overlapped only after A grew: A keeps its requested spot, B moves, no overlap.
  - `obstacles are avoided`: an obstacle at the top centre; no unit overlaps it.
  - `board grows instead of cutting`: eight `420×220` units on `W=900, Hg=400`: `H > 400` and every unit bottom ≤ `H`.
  - `bosYer reading order vs nearest`: a free request returns itself (snapped to the lattice); a blocked one returns a free spot.
  - `fractions round-trip`: `kaydiOranla` then placing with `kayitli` gives the same x, y within 1 px on the same W, Hg.
  - `saved layout parser rejects junk`: `kaydiCoz(null)`, `"x"`, `"[]"`, `'{"a":{"fx":"1","fy":0}}'`, `'{"a":{"fx":NaN}}'` text, `'{"__proto__":{"fx":0.1,"fy":0.1}}'` (result has no prototype pollution: `({}).fx === undefined`), 60 valid keys (only 50 kept), `{"a":{"fx":3,"fy":-1}}` (clamped to 1 and 0).
  - `storage wrapper survives a throwing store`: a `pencere` whose `localStorage` getter throws: `oku()` returns `{}`, `yaz()` and `sil()` do not throw; with a fake store `{getItem, setItem, removeItem}` the value round-trips under key `pano.tahta.1`.
  - In `pano_geometri.test.mjs`: replace the `kip` test with `kip(390) === "dar"`, `kip(699) === "dar"`, `kip(700) === "tahta"`, `kip(1920) === "tahta"`; drop the seat-angle and column tests together with their functions in Task 2.
- [ ] **Step 2: Run** `node --test tests/js/pano_tahta.test.mjs tests/js/pano_geometri.test.mjs`. Expected: FAIL (module missing).
- [ ] **Step 3: Implement** `tahta.js` and the new `kip` as above. Add `"tahta"` to `MODULLER` in `pano/build.py`.
- [ ] **Step 4: Run** the same command. Expected: PASS.
- [ ] **Step 5: Commit** `feat(pano): board placement and its device-only memory`.

### Task 2: the board in `masa.js`, `pano.css`, `index.html`

**Files:**
- Modify: `pano/kaynak/js/masa.js`, `pano/kaynak/pano.css`, `pano/kaynak/index.html`, `pano/kaynak/js/metin.js`, `pano/kaynak/js/geometri.js` (delete what nothing uses), `pano/kaynak/js/ornek.js`
- Test: `tests/js/pano_dom.test.mjs`

**Interfaces:**
- Consumes: Task 1's `tahtaDuzeni`, `bosYer`, `kaydiOranla`, `tahtaDeposu`, `TAHTA_ARA`, `TAHTA_KENAR`, `kip(W)`.
- Produces:
  - `koltukHtml(k, yazili)` keeps its name and signature; its markup becomes `<section class="koltuk birim" data-p>` → `<div class="birim__tut">` (stage ring then folder) and `<div class="is">` (for each agent: `ajanHtml` output, i.e. the `.ajan` div then the `.kagit` button, in a two-column grid: mascot, paper). Agents sit to the right of the folder; a second agent goes under the first.
  - `tahtaSvg({ W, H, ip }) -> string` replaces `planSvg`: background rings (class `rehber`, centred on the board, radii proportional to `min(W, H)`), the big open C (class `kenar`) at bottom right with its mouth facing out, and when `ip = {x1, y1, x2, y2}` one `<line class="ip" style="stroke:var(--kor)">`. No `--kor` without `ip`.
  - `masaYerlesimi` and `planSvg` are removed (tests that used them are replaced).
  - `METIN.masa.duzenSifirla = "düzeni sıfırla"`, `METIN.masa.tasiIpucu = "Taşımak için tut ve çek; klavyede Alt ve oklar"` (used as the folder's `title`/`aria-description`).
- Behaviour in `masaKur` (mode `tahta`):
  - Units are absolutely positioned (`left/top`), measured with `offsetWidth/offsetHeight`, placed by `tahtaDuzeni` with `kayitli = depo.oku()`.
  - Question block: top centre, width `min(560, W - 32)`; `ust` = its bottom + `TAHTA_ARA`, else `TAHTA_KENAR`. It is also an obstacle. The ember line runs from the centre of `#soru-halka` to the centre of the asking unit's `.asama`; `korHalka(angle, "kor")` turns towards it.
  - Archive button at the bottom-right corner of the visible board (obstacle); its list opens above it if needed.
  - Reset button `#duzen` (`c-dugme c-dugme--k c-dugme--hayalet`, bottom-left, obstacle) shown only when `depo.oku()` has at least one key; click → `depo.sil()`, re-place.
  - Drag: `pointerdown` on `.klasor` or `.asama` inside a `.birim` → capture; once moved ≥ 5 px the unit gets class `tasiniyor` (cursor `grabbing`, nothing else changes) and follows the pointer clamped to the board; `pointerup` → final spot `bosYer({x,y,w,h}, others + obstacles, W, "yakin")`, save `kaydiOranla` of all current positions, and swallow the following `click`. Without a drag the click opens the booklet as today. `pointercancel` puts the unit back.
  - Keyboard: `keydown` Alt+Arrow on a focused `.klasor` → move 24 px, resolve with `bosYer(..., "yakin")`, save; focus stays on the folder.
  - Re-draw (`ciz`) and resize keep dragged positions; a unit being dragged is not moved by a re-draw.
  - Filing (`ucur`): the paper flies in a straight line to the top of its own folder (same keyframe tail as today); remove the arc code and `S.konum`.
  - The waiting agent stays in its unit (remove the `bekleyen` spot).
- `ornek.js`: give one project two agents at the same time (one Claude writing, one Gemini reading) so the sample shows stacked agents; keep the existing cycle working.
- `index.html`: `main` keeps `id="masa"`, `aria-label` becomes "Pano"; add `<button id="duzen" hidden>` inside it; update `claude:search` to describe the board ("koyu bir tahtada sürüklenebilir proje klasörleri…") within 80–600 chars.

- [ ] **Step 1: Write the failing tests** in `pano_dom.test.mjs` (replace the four `layout:` tests):
  - `a seat is one unit holding ring, folder, agents and papers`: `koltukHtml(koltuk({ajanlar: [ajan(), ajan({kagit: "1a..", aile: "gemini"})]}))` has one `class="koltuk birim"`, the `.asama` and `.klasor` inside `birim__tut`, and both `.kagit` buttons inside `class="is"`.
  - `board drawing: ember only with a line`: `tahtaSvg({W: 1280, H: 744, ip: null})` has no `--kor` and has `class="kenar"`; with `ip` it has exactly one `var(--kor)`.
  - `the reset words come from METIN`: `METIN.masa.duzenSifirla === "düzeni sıfırla"`.
  - Keep `hostile text never becomes markup anywhere in a seat` passing with the new markup.
- [ ] **Step 2: Run** `node --test tests/js/pano_dom.test.mjs`. Expected: FAIL.
- [ ] **Step 3: Implement** the markup, `tahtaSvg`, the CSS (`.birim` flex row, `.is` grid `auto auto`, `.mutlak .birim/.soru/.arsiv/#duzen` absolute, `.birim .asama/.klasor/.ajan/.kagit` static, `.birim__tut` cursor `grab`, `.tasiniyor` cursor `grabbing`; dar mode CSS keeps the rail), and the `masaKur` behaviour above.
- [ ] **Step 4: Run** `node --test tests/js/pano_*.test.mjs`. Expected: PASS.
- [ ] **Step 5: Look at it:** `python pano/build.py --cikti <scratch>` and open `<scratch>/index.html#ornek` at 1280×800, 1280×600, 820×1180, 1920×1080 and 390×800: no unit overlaps another or the question (check with `getBoundingClientRect` in the console), drag one, reload: it is where it was dropped; drop onto another unit: it slides to a free spot; click without drag opens the booklet; Alt+Arrow moves a focused folder.
- [ ] **Step 6: Commit** `feat(pano): the board — one draggable unit per project`.

### Task 3: motion that shows real work

**Files:**
- Modify: `pano/kaynak/js/cizim.js`, `pano/kaynak/pano.css`, `pano/kaynak/js/masa.js` (wave timer)
- Test: `tests/js/pano_dom.test.mjs`

**Interfaces:**
- `maskotSvg(aile, hal, boy)` same signature. `hal === "dur"`: eyes are two short horizontal lines (`<line class="cizim goz-kapali" …>`), no circles with class `goz`. `hal === "dusun"`: the open C over the head carries class `dusun-c`.
- CSS: `.ajan[data-hal="yaz"] .kol { animation: kalem 1100ms linear infinite; }` (drop the `.yaziyor` one-shot and its JS re-trigger); `.dusun-c` rotates once per 4000 ms around its own centre; `.mercek` and `.don` as today. Reduced motion: all of these `animation: none`.
- Waves: `DALGA_MS = 1200`; each tick adds one written wave to every working writing paper; on the tick after the fourth, all four are cleared and writing starts again. Reduced motion: no timer; a writing paper shows two written waves.

- [ ] **Step 1: Write the failing tests:**
  - `a stopped mascot has its eyes closed`: `maskotSvg("claude", "dur")` contains `goz-kapali` and no `class="goz"`; same for `"gemini"` and `"diger"`; `maskotSvg("claude", "yaz")` still has `class="goz"`.
  - `a thinking mascot's C turns`: `maskotSvg("gemini", "dusun")` contains `dusun-c`.
  - `motion css is continuous and has a still twin`: read `pano/kaynak/pano.css` with `fs`; it contains `.ajan[data-hal="yaz"] .kol` with `infinite`, a `.dusun-c` rule with `infinite`, and inside the `prefers-reduced-motion` block `.dusun-c` and `.kol` with `animation: none`.
- [ ] **Step 2: Run** `node --test tests/js/pano_dom.test.mjs`. Expected: FAIL.
- [ ] **Step 3: Implement** as above.
- [ ] **Step 4: Run** `node --test tests/js/pano_*.test.mjs`. Expected: PASS.
- [ ] **Step 5: Commit** `feat(pano): agents move all the time they really work`.

### Task 4: build, docs, whole check

**Files:**
- Modify: `pano/README.md` (the board, dragging, "positions are kept only in this browser"; replace "depolama kullanmaz"), `pano/cikti/index.html` (rebuilt)

- [ ] **Step 1:** `python pano/build.py`.
- [ ] **Step 2:** Run `node --test tests/js/pano_*.test.mjs` and `python -m pytest tests/test_pano.py -q`. Expected: all pass.
- [ ] **Step 3:** Run the repository's whole test suite (`python -m pytest -q`). Expected: no new failures.
- [ ] **Step 4: Commit** `docs(pano): the board in the README; fresh build`.
