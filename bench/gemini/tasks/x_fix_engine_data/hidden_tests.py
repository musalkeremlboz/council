"""Hidden tests for the depot package. Each test_* function runs in its own process."""
import json
import random

from depot import (Bin, Catalog, Engine, EventLog, IndexedHeap, daily, format_qty, format_ts,
                   hold_lines, local_day, low_stock, parse_qty, parse_ts, pick_order, stock_lines)

T0 = "2024-03-01T08:00:00Z"
E0 = 1709280000  # parse_ts(T0)


def _raises(exc, fn, *args, **kwargs):
    try:
        fn(*args, **kwargs)
    except exc:
        return True
    return False


def _catalog():
    return Catalog.from_text(
        "# name,pack,case_units,perishable\n"
        "milk, 6, 24, y\n"
        "\n"
        "bolt,10,100,n\n"
        "lamp,1,1,n\n"
        "soap,4,48,n\n")


def _engine(warehouses=None):
    return Engine(_catalog(), warehouses or {"North": 0, "south": -300})


def _state(engine):
    holds = [h.as_dict() for h in engine.holds.open_holds()]
    return engine.snapshot(), holds, engine.log.lines()


# units ------------------------------------------------------------------------------------------

def test_parse_and_format_quantities():
    assert parse_qty("7") == 7 and parse_qty("7 ea") == 7 and parse_qty(5) == 5
    assert parse_qty("3 pk", 6, 4) == 18 and parse_qty("2 CS", 6, 4) == 48
    assert parse_qty("1 case + 2 packs + 3", 6, 4) == 39
    for bad in ("-1", "", "3 box", "x", "2 pk +"):
        assert _raises(ValueError, parse_qty, bad, 6, 4), bad
    assert format_qty(31, 6, 4) == "1 cs + 1 pk + 1 ea"
    assert format_qty(0, 6, 4) == "0 ea" and format_qty(24, 6, 4) == "1 cs"
    assert format_qty(12, 6, 1) == "2 pk" and format_qty(7) == "7 ea"


def test_catalog_sizes():
    c = _catalog()
    assert c.get("milk").pack == 6 and c.get("milk").case_units == 24 and c.get("milk").perishable
    assert c.get("bolt").packs_per_case == 10 and not c.get("bolt").perishable
    assert _raises(ValueError, Catalog().add, "x", 6, 20)
    assert _raises(KeyError, c.get, "nail")


# clock ------------------------------------------------------------------------------------------

def test_timestamps():
    assert parse_ts(T0) == E0
    assert parse_ts("2024-03-01T13:30:00+05:30") == E0
    assert parse_ts("2024-03-01T05:00-03:00") == E0
    assert _raises(ValueError, parse_ts, "2024-03-01T08:00:00")
    assert local_day(E0 + 16 * 3600, 0) == "2024-03-02"
    assert local_day(E0 + 15 * 3600, 0) == "2024-03-01"
    assert local_day(E0 - 9 * 3600, 60) == "2024-03-01" and local_day(E0 - 9 * 3600, 0) == "2024-02-29"
    assert format_ts(E0) == "2024-03-01T08:00:00Z"


# heap -------------------------------------------------------------------------------------------

def test_heap_ties_come_out_in_push_order():
    h = IndexedHeap()
    for key, p in [("a", 5), ("b", 3), ("c", 5), ("d", 3), ("e", 1)]:
        h.push(key, p)
    assert [h.pop()[0] for _ in range(5)] == ["e", "b", "d", "a", "c"]
    assert _raises(IndexError, h.pop)


def test_heap_remove_from_another_subtree():
    h = IndexedHeap()
    for key, p in [("a", 36), ("b", 30), ("c", 26), ("d", 13), ("e", 6), ("f", 5), ("g", 10)]:
        h.push(key, p)
    assert h.remove("a") == 36
    assert h.peek() == ("f", 5)
    assert [h.pop() for _ in range(len(h))] == [("f", 5), ("e", 6), ("g", 10), ("d", 13), ("c", 26), ("b", 30)]


def test_heap_update_keeps_tie_order():
    h = IndexedHeap()
    for key, p in [("a", 5), ("b", 7), ("c", 9)]:
        h.push(key, p)
    h.update("c", 5)
    h.update("a", 8)
    assert h.priority("c") == 5 and "a" in h and len(h) == 3
    assert h.keys_in_order() == ["c", "b", "a"]
    assert [h.pop()[0] for _ in range(3)] == ["c", "b", "a"]


def test_heap_random_operations_match_a_sorted_list():
    rng = random.Random(7)
    h, ref, count = IndexedHeap(), {}, 0
    for step in range(600):
        op = rng.random()
        if op < 0.45 or not ref:
            key = "k%d" % step
            p = rng.randint(0, 40)
            h.push(key, p)
            ref[key] = (p, count)
            count += 1
        elif op < 0.7:
            key = rng.choice(sorted(ref))
            assert h.remove(key) == ref.pop(key)[0]
        elif op < 0.85:
            key = rng.choice(sorted(ref))
            p = rng.randint(0, 40)
            h.update(key, p)
            ref[key] = (p, ref[key][1])
        else:
            want = min(ref, key=lambda k: ref[k])
            assert h.pop() == (want, ref.pop(want)[0]), step
    assert h.keys_in_order() == sorted(ref, key=lambda k: ref[k])
    assert [h.pop()[0] for _ in range(len(h))] == sorted(ref, key=lambda k: ref[k])


# stock ------------------------------------------------------------------------------------------

def test_dated_lots_go_earliest_first():
    b = Bin(perishable=True)
    b.receive("L1", 5, 100, "2024-05-10", 1)
    b.receive("L2", 5, 100, "2024-04-01", 2)
    b.receive("L3", 5, 100, "2024-04-01", 3)
    assert b.plan(12) == [("L2", 5), ("L3", 5), ("L1", 2)]
    assert b.take(7) == [("L2", 5), ("L3", 2)] and b.on_hand == 8


def test_undated_lots_go_after_every_dated_lot():
    b = Bin()
    b.receive("U1", 4, 50, None, 1)
    b.receive("D1", 4, 50, "2030-01-01", 2)
    b.receive("U2", 4, 50, None, 3)
    b.receive("D2", 4, 50, "2029-06-30", 4)
    assert [lot.lot_id for lot in sorted(b.lots, key=pick_order)] == ["D2", "D1", "U1", "U2"]
    assert b.plan(10) == [("D2", 4), ("D1", 4), ("U1", 2)]


def test_bin_rules():
    b = Bin(perishable=True)
    assert _raises(ValueError, b.receive, "L1", 5, 100, None, 1)
    b.receive("L1", 5, 100, "2024-04-01", 1)
    assert _raises(ValueError, b.receive, "L1", 1, 100, "2024-04-02", 2)
    assert _raises(ValueError, b.take, 6)
    assert b.value == 500


# events -----------------------------------------------------------------------------------------

def test_log_lines_read_back():
    log = EventLog()
    log.append(10, "receive", {"wh": "n", "qty": 3})
    log.append(10, "hold", {"res": "r1", "qty": 2})
    log.append(15, "release", {"res": "r1", "qty": 2})
    events = EventLog.parse(log.lines())
    assert [(e.seq, e.ts, e.kind) for e in events] == [(1, 10, "receive"), (2, 10, "hold"), (3, 15, "release")]
    assert _raises(ValueError, log.append, 14, "ship", {})


def test_parse_skips_identical_duplicates_only():
    log = EventLog()
    log.append(10, "receive", {"wh": "n", "qty": 3})
    log.append(11, "adjust", {"wh": "n", "qty": 1})
    a, b = log.lines()
    assert len(EventLog.parse([a, "", a, b, b])) == 2
    changed = json.loads(b)
    changed["data"]["qty"] = 2
    assert _raises(ValueError, EventLog.parse, [a, b, json.dumps(changed)])
    assert _raises(ValueError, EventLog.parse, [b, a])


# engine -----------------------------------------------------------------------------------------

def test_receive_and_snapshot():
    e = _engine()
    assert e.receive(T0, " NORTH ", "lamp", "3", "A", 250) == 3
    assert e.receive(E0 + 60, "north", "soap", "1 cs + 2 pk + 1", "B", 30) == 57
    assert e.snapshot() == {"north": {
        "lamp": {"on_hand": 3, "reserved": 0, "available": 3, "value": 750},
        "soap": {"on_hand": 57, "reserved": 0, "available": 57, "value": 1710}}}
    assert _raises(KeyError, e.receive, E0 + 60, "east", "lamp", "1", "C", 1)


def test_case_quantities_use_the_skus_own_sizes():
    e = _engine()
    assert e.receive(T0, "north", "milk", "2 cs", "M1", 40, "2024-03-20") == 48
    assert e.receive(T0, "north", "bolt", "1 cs + 3 pk", "B1", 2) == 130
    assert e.hold(T0, "r1", "north", "milk", "1 cs + 1 pk", 3600) == 30
    assert e.snapshot()["north"]["milk"]["available"] == 18


def test_a_hold_needs_available_stock():
    e = _engine()
    e.receive(T0, "north", "lamp", 5, "A", 100)
    e.hold(T0, "r1", "north", "lamp", 4, 600)
    assert _raises(ValueError, e.hold, T0, "r2", "north", "lamp", 2, 600)
    assert _raises(ValueError, e.hold, T0, "r1", "north", "lamp", 1, 600)
    assert e.snapshot()["north"]["lamp"] == {"on_hand": 5, "reserved": 4, "available": 1, "value": 500}
    assert len(e.log) == 2


def test_partial_shipments_take_lots_in_expiry_order():
    e = _engine()
    e.receive(T0, "south", "milk", 10, "late", 40, "2024-03-30")
    e.receive(T0, "south", "milk", 6, "early", 45, "2024-03-10")
    e.hold(T0, "r1", "south", "milk", 12, 3600)
    assert e.ship(E0 + 10, "r1", 8) == [("early", 6), ("late", 2)]
    assert e.ship(E0 + 20, "r1") == [("late", 4)]
    assert "r1" not in e.holds
    assert e.snapshot() == {"south": {"milk": {"on_hand": 4, "reserved": 0, "available": 4, "value": 160}}}


def test_shipping_takes_dated_lots_before_undated_ones():
    e = _engine()
    e.receive(T0, "north", "bolt", "5 pk", "old", 3)
    e.receive(E0 + 5, "north", "bolt", "5 pk", "dated", 3, "2026-01-01")
    e.hold(E0 + 10, "r1", "north", "bolt", "6 pk", 600)
    assert e.ship(E0 + 20, "r1") == [("dated", 50), ("old", 10)]


def test_a_hold_expires_at_its_expiry_time_not_after():
    e = _engine()
    e.receive(T0, "north", "lamp", 5, "A", 100)
    e.hold(T0, "r1", "north", "lamp", 3, 60)
    e.tick(E0 + 59)
    assert "r1" in e.holds
    e.tick(E0 + 60)
    assert "r1" not in e.holds
    last = json.loads(e.log.lines()[-1])
    assert last["kind"] == "release" and last["data"]["why"] == "expired" and last["data"]["qty"] == 3
    assert e.snapshot()["north"]["lamp"]["available"] == 5


def test_cancelled_holds_leave_the_others_to_expire_in_order():
    e = _engine()
    e.receive(T0, "north", "lamp", 100, "A", 1)
    for res, ttl in [("a", 360), ("b", 300), ("c", 260), ("d", 130), ("e", 60), ("f", 50), ("g", 100)]:
        e.hold(T0, res, "north", "lamp", 1, ttl)
    e.cancel(E0 + 1, "a")
    e.tick(E0 + 270)
    released = [json.loads(x)["data"]["res"] for x in e.log.lines() if json.loads(x)["kind"] == "release"]
    assert released == ["a", "f", "e", "g", "d", "c"]
    assert [h.res_id for h in e.holds.open_holds()] == ["b"]
    assert e.snapshot()["north"]["lamp"]["reserved"] == 1


def test_extending_a_hold_moves_its_expiry():
    e = _engine()
    e.receive(T0, "north", "lamp", 10, "A", 1)
    e.hold(T0, "r1", "north", "lamp", 2, 100)
    e.hold(T0, "r2", "north", "lamp", 2, 200)
    e.extend(E0 + 50, "r1", 500)
    e.tick(E0 + 300)
    assert [h.res_id for h in e.holds.open_holds()] == ["r1"]
    assert e.holds.get("r1").expires_at == E0 + 550


def test_held_stock_cannot_be_written_off():
    e = _engine()
    e.receive(T0, "north", "lamp", 10, "A", 5)
    e.hold(T0, "r1", "north", "lamp", 7, 100)
    assert _raises(ValueError, e.adjust, E0 + 1, "north", "lamp", 4, "broken")
    assert e.adjust(E0 + 1, "north", "lamp", 3, "broken") == [("A", 3)]
    assert e.snapshot()["north"]["lamp"] == {"on_hand": 7, "reserved": 7, "available": 0, "value": 35}
    assert _raises(ValueError, e.tick, E0)


def test_replay_of_a_simple_log():
    e = _engine()
    e.receive(T0, "north", "lamp", 10, "A", 5)
    e.hold(E0 + 1, "r1", "north", "lamp", 4, 100)
    e.ship(E0 + 2, "r1")
    e.adjust(E0 + 3, "north", "lamp", 1, "count")
    again = Engine.replay(_catalog(), {"North": 0, "south": -300}, e.log)
    assert _state(again) == _state(e)


def test_replay_after_a_partial_shipment_and_expiry():
    e = _engine()
    e.receive(T0, "north", "lamp", 10, "A", 5)
    e.hold(E0 + 1, "r1", "north", "lamp", 6, 100)
    e.ship(E0 + 2, "r1", 4)
    e.hold(E0 + 3, "r2", "north", "lamp", 3, 500)
    e.tick(E0 + 200)
    assert e.snapshot()["north"]["lamp"] == {"on_hand": 6, "reserved": 3, "available": 3, "value": 30}
    again = Engine.replay(_catalog(), {"north": 0, "south": -300}, e.log)
    assert _state(again) == _state(e)


def test_replay_from_lines_with_duplicate_deliveries():
    e = _engine()
    e.receive(T0, "south", "milk", "1 cs", "M1", 40, "2024-03-09")
    e.receive(T0, "south", "milk", "2 pk", "M2", 41, "2024-03-08")
    e.hold(E0 + 1, "r1", "south", "milk", "3 pk", 3600)
    e.ship(E0 + 2, "r1", "1 pk")
    e.hold(E0 + 3, "r2", "south", "milk", 5, 7200)
    e.cancel(E0 + 4, "r2")
    e.tick(E0 + 4000)
    lines = e.log.lines()
    noisy = lines[:3] + [lines[1]] + lines[3:] + [lines[-1]]
    again = Engine.replay(_catalog(), {"north": 0, "south": -300}, EventLog.parse(noisy))
    assert _state(again) == _state(e)
    assert again.snapshot()["south"]["milk"] == {"on_hand": 30, "reserved": 0, "available": 30, "value": 1206}


# report -----------------------------------------------------------------------------------------

def test_daily_counts_on_each_warehouses_clock():
    e = _engine({"north": 0, "South": -300})
    e.receive("2024-03-01T03:00:00Z", "south", "lamp", 5, "A", 1)
    e.receive("2024-03-01T06:00:00Z", "south", "lamp", 2, "B", 1)
    e.receive("2024-03-01T06:00:00Z", "north", "lamp", 4, "C", 1)
    e.adjust("2024-03-01T23:30:00Z", "north", "lamp", 1, "x")
    assert daily(e.log, {"north": 0, "South": -300}) == {
        "north": {"2024-03-01": {"received": 4, "shipped": 0, "written_off": 1}},
        "south": {"2024-02-29": {"received": 5, "shipped": 0, "written_off": 0},
                  "2024-03-01": {"received": 2, "shipped": 0, "written_off": 0}}}


def test_daily_takes_warehouse_names_in_any_case():
    warehouses = {"North": 330, "South": -300}
    e = _engine(warehouses)
    e.receive("2024-03-01T20:00:00Z", "NORTH", "lamp", 6, "A", 1)
    e.hold("2024-03-01T20:00:00Z", "r1", "north", "lamp", 4, 4 * 3600)
    e.ship("2024-03-01T18:00:00-05:00", "r1", 4)
    e.receive("2024-03-02T02:00:00Z", "South", "lamp", 1, "B", 1)
    report = daily(EventLog.parse(e.log.lines()), warehouses)
    assert report == {
        "north": {"2024-03-02": {"received": 6, "shipped": 4, "written_off": 0}},
        "south": {"2024-03-01": {"received": 1, "shipped": 0, "written_off": 0}}}
    assert _raises(KeyError, daily, e.log, {"north": 0})


def test_low_stock_order():
    e = _engine()
    e.receive(T0, "south", "lamp", 3, "A", 1)
    e.receive(T0, "north", "lamp", 3, "B", 1)
    e.receive(T0, "north", "bolt", 50, "C", 1)
    e.receive(T0, "north", "soap", 2, "D", 1)
    e.hold(T0, "r1", "north", "lamp", 2, 60)
    e.hold(T0, "r2", "north", "soap", 2, 60)
    assert low_stock(e, 4) == [("north", "soap", 0), ("north", "lamp", 1), ("south", "lamp", 3)]
    e.ship(E0 + 1, "r2")
    assert low_stock(e, 4) == [("north", "lamp", 1), ("south", "lamp", 3)]


def test_stock_lines_use_each_skus_pack_sizes():
    e = _engine()
    e.receive(T0, "north", "milk", "1 cs + 1 pk + 1", "M", 40, "2024-04-01")
    e.receive(T0, "north", "soap", "13 pk", "S", 10)
    e.hold(T0, "r1", "north", "milk", "1 cs", 60)
    assert stock_lines(e) == [
        "north milk on hand 1 cs + 1 pk + 1 ea held 1 cs free 1 pk + 1 ea",
        "north soap on hand 1 cs + 1 pk held 0 ea free 1 cs + 1 pk"]


def test_hold_lines_follow_expiry_then_placement():
    e = _engine()
    e.receive(T0, "north", "soap", "2 cs", "S", 1)
    e.hold(T0, "r1", "north", "soap", "1 pk", 600)
    e.hold(T0, "r2", "north", "soap", 3, 300)
    e.hold(E0 + 100, "r3", "north", "soap", "2 pk", 500)
    e.hold(E0 + 200, "r4", "north", "soap", 1, 100)
    assert hold_lines(e) == [
        "r2 north soap 3 ea until 2024-03-01T08:05:00Z",
        "r4 north soap 1 ea until 2024-03-01T08:05:00Z",
        "r1 north soap 1 pk until 2024-03-01T08:10:00Z",
        "r3 north soap 2 pk until 2024-03-01T08:10:00Z"]
    assert stock_lines(e) == ["north soap on hand 2 cs held 4 pk free 1 cs + 8 pk"]


def test_a_day_in_two_warehouses():
    warehouses = {"North": 60, "South": -300}
    e = Engine(_catalog(), warehouses)
    e.receive("2024-03-01T07:00:00Z", "north", "bolt", "2 cs", "B1", 2)
    e.receive("2024-03-01T07:00:00Z", "north", "bolt", "4 pk", "B0", 2, "2024-12-31")
    e.receive("2024-03-01T07:30:00Z", "south", "milk", "3 pk", "M1", 40, "2024-03-05")
    e.hold("2024-03-01T08:00:00Z", "o1", "north", "bolt", "1 cs", 3600)
    e.hold("2024-03-01T08:00:00Z", "o2", "south", "milk", "2 pk", 3600)
    e.hold("2024-03-01T08:10:00Z", "o3", "north", "bolt", "3 pk", 1800)
    e.ship("2024-03-01T08:20:00Z", "o1", "5 pk")
    e.cancel("2024-03-01T08:25:00Z", "o3")
    e.ship("2024-03-01T08:40:00Z", "o2", "1 pk")
    e.tick("2024-03-01T23:30:00Z")
    assert e.snapshot() == {
        "north": {"bolt": {"on_hand": 190, "reserved": 0, "available": 190, "value": 380}},
        "south": {"milk": {"on_hand": 12, "reserved": 0, "available": 12, "value": 480}}}
    assert daily(e.log, warehouses) == {
        "north": {"2024-03-01": {"received": 240, "shipped": 50, "written_off": 0}},
        "south": {"2024-03-01": {"received": 18, "shipped": 6, "written_off": 0}}}
    again = Engine.replay(_catalog(), warehouses, EventLog.parse(e.log.lines()))
    assert _state(again) == _state(e)
    lots = {lot.lot_id: lot.qty for lot in e.stock.find("north", "bolt").lots}
    assert lots == {"B1": 190}
