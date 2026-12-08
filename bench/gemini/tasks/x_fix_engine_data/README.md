# depot

A small stock and reservation engine. Stock sits in bins (one per warehouse and SKU) made of
lots; orders place holds on stock; holds ship, are cancelled or expire. Every change is written
to an event log, and replaying the log gives back the same state.

All quantities are stored as integers in base units ("each"). All times inside the engine are
integer epoch seconds (UTC). Money is integer cents.

## units.py

- `parse_qty(text, pack=1, packs_per_case=1)`: `"7"` and `"7 ea"` are 7; `"3 pk"` is
  `3 * pack`; `"2 cs"` is `2 * pack * packs_per_case`. Unit words `each`, `pack`, `packs`,
  `case`, `cases` are accepted, in any letter case. Parts may be joined with `+`:
  `"1 cs + 2 pk + 3"`. An `int` is taken as base units. Negative, empty or unknown quantities
  raise `ValueError`.
- `format_qty(n, pack=1, packs_per_case=1)`: largest units first, zero parts left out, parts
  joined with `" + "`: 31 with pack 6 and 4 packs per case is `"1 cs + 1 pk + 1 ea"`; 0 is
  `"0 ea"`. With `packs_per_case` 1 there are no cases; with `pack` 1 there are no packs.
- `Catalog.add(name, pack=1, case_units=None, perishable=False)`: `pack` is the number of units
  in one pack, `case_units` the number of **units** in one case (default: one pack). A case must
  hold a whole number of packs, otherwise `ValueError`. So a SKU with pack 6 and case_units 24
  has 4 packs per case, and `"1 cs"` of it is 24 units.
- `Catalog.from_text(text)`: one SKU per line, `name,pack,case_units,perishable` with perishable
  `y` or `n`; blank lines and lines starting with `#` are skipped.

## clock.py

- `parse_ts(text)`: `YYYY-MM-DDTHH:MM[:SS]` followed by `Z` or `+HH:MM` / `-HH:MM` -> epoch
  seconds. Anything else (including a missing offset) raises `ValueError`.
- `local_day(epoch, offset_minutes)`: the date `YYYY-MM-DD` of that moment on a clock running at
  UTC + offset_minutes.
- `format_ts(epoch)`: `YYYY-MM-DDTHH:MM:SSZ`.

## heap.py

`IndexedHeap`: a binary min-heap of keys ordered by `(priority, insertion order)`; equal
priorities come out in the order they were pushed. A key is in the heap at most once.
`push(key, priority)` (KeyError if present), `peek()` -> `(key, priority)` or None, `pop()` ->
`(key, priority)` (IndexError when empty), `remove(key)` -> priority (KeyError if absent),
`update(key, priority)` (the key keeps its insertion order for ties), `priority(key)`,
`keys_in_order()`, `len()`, `in`. Every operation keeps the heap valid, whatever the sequence
of operations.

## stock.py

A `Bin` holds lots. `on_hand` is the sum of its lots, `reserved` is what open holds set aside,
`available = on_hand - reserved`, and `value` is the sum over lots of `qty * cost`.

- `receive(lot_id, qty, cost, expiry, seq)`: qty > 0; a lot id may appear once per bin; a lot of
  a perishable SKU must have an expiry date (`YYYY-MM-DD`); others may have `None`.
- Stock is always taken **first expiry, first out**: dated lots first, earliest date first; lots
  without an expiry date only after every dated lot. Between lots with the same date (or between
  undated lots) the one received first goes first. `pick_order(lot)` is that sort key.
- `plan(qty)` -> `[(lot_id, n), ...]` in that order; `take(qty)` plans and removes; emptied lots
  disappear. Taking more than `on_hand` raises `ValueError`.

## events.py

`EventLog.append(ts, kind, data)` numbers events 1, 2, 3, ...; kinds are `receive`, `hold`,
`ship`, `release`, `adjust`, `extend`. `lines()` gives one JSON object per event.
`EventLog.parse(lines)` reads them back: blank lines are skipped; a line whose `seq` was already
read is a duplicate delivery, skipped if identical and `ValueError` if it differs; otherwise seq
must go up by exactly one from 1 and ts must never decrease (`ValueError`).

## engine.py

`Engine(catalog, warehouses)` with `warehouses = {name: offset minutes from UTC}`. Warehouse
names are case-insensitive and surrounding spaces do not count: the engine stores and logs them
in lower case (`warehouse_key`). An unknown warehouse raises `KeyError`. Quantities may be given
as text in the SKU's own units (its pack and case sizes from the catalog) or as int base units.

Every command takes `ts` (ISO text or epoch int) first. Time never goes backwards (`ValueError`).
Before a command does anything else, every open hold whose expiry time is **at or before** `ts`
is released (earliest expiry first; equal expiries in the order the holds were placed), each with
a `release` event (`why: "expired"`) whose `qty` is what was still held.

- `receive(ts, wh, sku, qty, lot, cost, expiry=None)` -> units received.
- `hold(ts, res_id, wh, sku, qty, ttl_seconds)`: sets aside qty units that must be available;
  the hold expires at `ts + ttl_seconds`. Otherwise `ValueError` and nothing changes.
- `extend(ts, res_id, ttl_seconds)`: the hold now expires `ttl_seconds` after `ts`.
- `ship(ts, res_id, qty=None)`: ships qty (all that is still open when None) from the hold,
  taking lots first expiry first out; a hold with nothing left open is closed. Returns the lots.
- `cancel(ts, res_id)`: releases what is still held (`release`, `why: "cancelled"`).
- `adjust(ts, wh, sku, qty, reason)`: writes off qty units, at most what is available (held stock
  cannot be written off); lots are taken first expiry first out.
- `tick(ts)`: only moves the clock (and so releases expired holds).
- `snapshot()`: `{wh: {sku: {"on_hand", "reserved", "available", "value"}}}`; bins with nothing
  on hand and nothing held are left out.
- `Engine.replay(catalog, warehouses, events)`: a new engine in exactly the state the events
  describe (same snapshot, same open holds with the same open quantities and expiry times, same
  event lines). Events are applied as recorded, nothing is recomputed.

## report.py

- `daily(events, warehouses)`: `{wh: {day: {"received", "shipped", "written_off"}}}` in units,
  where `warehouses` is the same mapping the engine was built with (any letter case). Each
  `receive`, `ship` and `adjust` event counts on the local day of its ts on its own warehouse's
  clock; other kinds are not counted. A warehouse missing from the mapping raises `KeyError`.
- `low_stock(engine, minimum)`: `[(wh, sku, available)]` for snapshot bins with available below
  minimum, fewest first, then by warehouse and sku.
- `stock_lines(engine)`: `"<wh> <sku> on hand <q> held <q> free <q>"` per snapshot bin, each
  quantity written with `format_qty` in the SKU's own pack sizes.
- `hold_lines(engine)`: `"<res> <wh> <sku> <open qty> until <format_ts(expiry)>"` per open hold,
  earliest expiry first (equal expiries: placed first).
