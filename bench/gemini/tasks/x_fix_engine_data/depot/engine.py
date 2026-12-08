"""The engine: commands change the stock and the holds, and every change is written to the event log."""
from .clock import parse_ts
from .events import EventLog
from .reservations import Hold, Holds
from .stock import Stock
from .units import format_qty, parse_qty


def warehouse_key(name):
    """Warehouse names are case-insensitive and spaces around them do not count."""
    return name.strip().lower()


class Engine:
    def __init__(self, catalog, warehouses):
        """catalog: a units.Catalog. warehouses: {name: offset in minutes from UTC}."""
        self.catalog = catalog
        self.offsets = {warehouse_key(name): int(off) for name, off in warehouses.items()}
        self.stock = Stock()
        self.holds = Holds()
        self.log = EventLog()
        self.now = None
        self._receipts = 0

    # helpers -----------------------------------------------------------------------------------

    def _wh(self, name):
        key = warehouse_key(name)
        if key not in self.offsets:
            raise KeyError("unknown warehouse %s" % name)
        return key

    def sizes(self, sku):
        """(pack, packs_per_case) of a SKU, as parse_qty and format_qty take them."""
        entry = self.catalog.get(sku)
        return entry.pack, entry.packs_per_case

    def qty(self, sku, text):
        return parse_qty(text, *self.sizes(sku))

    def show(self, sku, n):
        return format_qty(n, *self.sizes(sku))

    def _bin(self, wh, sku):
        return self.stock.bin(wh, sku, self.catalog.get(sku).perishable)

    def _clock(self, ts):
        """Move the engine clock to ts (never backwards) and release every hold that expired by then."""
        t = parse_ts(ts) if isinstance(ts, str) else int(ts)
        if self.now is not None and t < self.now:
            raise ValueError("time went backwards")
        self.now = t
        for hold in self.holds.due(t):
            self._bin(hold.warehouse, hold.sku).reserved -= hold.open_qty
            self.log.append(t, "release", {"res": hold.res_id, "wh": hold.warehouse, "sku": hold.sku,
                                           "qty": hold.open_qty, "why": "expired"})
        return t

    # commands ----------------------------------------------------------------------------------

    def tick(self, ts):
        self._clock(ts)

    def receive(self, ts, warehouse, sku, qty, lot, cost, expiry=None):
        t = self._clock(ts)
        wh = self._wh(warehouse)
        n = self.qty(sku, qty)
        self._receipts += 1
        self._bin(wh, sku).receive(lot, n, cost, expiry, self._receipts)
        self.log.append(t, "receive", {"wh": wh, "sku": sku, "lot": lot, "qty": n, "cost": cost,
                                       "expiry": expiry, "seq": self._receipts})
        return n

    def hold(self, ts, res_id, warehouse, sku, qty, ttl_seconds):
        t = self._clock(ts)
        wh = self._wh(warehouse)
        n = self.qty(sku, qty)
        if ttl_seconds <= 0:
            raise ValueError("ttl must be positive")
        stock = self._bin(wh, sku)
        if n <= 0 or n > stock.available:
            raise ValueError("only %d available" % stock.available)
        self.holds.add(Hold(res_id, wh, sku, n, t + ttl_seconds))
        stock.reserved += n
        self.log.append(t, "hold", {"res": res_id, "wh": wh, "sku": sku, "qty": n, "expires": t + ttl_seconds})
        return n

    def extend(self, ts, res_id, ttl_seconds):
        """The hold now expires ttl_seconds after ts."""
        t = self._clock(ts)
        self.holds.extend(res_id, t + ttl_seconds)
        self.log.append(t, "extend", {"res": res_id, "expires": t + ttl_seconds})

    def ship(self, ts, res_id, qty=None):
        """Ship from an open hold (all that is still open when qty is None). Returns the lots used."""
        t = self._clock(ts)
        hold = self.holds.get(res_id)
        n = hold.open_qty if qty is None else self.qty(hold.sku, qty)
        if n <= 0 or n > hold.open_qty:
            raise ValueError("hold %s has %d open" % (res_id, hold.open_qty))
        stock = self._bin(hold.warehouse, hold.sku)
        picks = stock.take(n)
        stock.reserved -= n
        self.holds.reduce(res_id, n)
        self.log.append(t, "ship", {"res": res_id, "wh": hold.warehouse, "sku": hold.sku, "qty": n,
                                    "lots": [list(p) for p in picks]})
        return picks

    def cancel(self, ts, res_id):
        t = self._clock(ts)
        hold = self.holds.close(res_id)
        self._bin(hold.warehouse, hold.sku).reserved -= hold.open_qty
        self.log.append(t, "release", {"res": res_id, "wh": hold.warehouse, "sku": hold.sku,
                                       "qty": hold.open_qty, "why": "cancelled"})

    def adjust(self, ts, warehouse, sku, qty, reason):
        """Write off qty units (damage, count loss). Held stock cannot be written off."""
        t = self._clock(ts)
        wh = self._wh(warehouse)
        n = self.qty(sku, qty)
        stock = self._bin(wh, sku)
        if n <= 0 or n > stock.available:
            raise ValueError("only %d can be written off" % stock.available)
        picks = stock.take(n)
        self.log.append(t, "adjust", {"wh": wh, "sku": sku, "qty": n, "reason": reason,
                                      "lots": [list(p) for p in picks]})
        return picks

    # reading -----------------------------------------------------------------------------------

    def snapshot(self):
        """{warehouse: {sku: {"on_hand", "reserved", "available", "value"}}}, empty bins left out."""
        out = {}
        for (wh, sku), stock in sorted(self.stock.bins.items()):
            if stock.on_hand == 0 and stock.reserved == 0:
                continue
            out.setdefault(wh, {})[sku] = {"on_hand": stock.on_hand, "reserved": stock.reserved,
                                           "available": stock.available, "value": stock.value}
        return out

    # replay ------------------------------------------------------------------------------------

    @classmethod
    def replay(cls, catalog, warehouses, events):
        """A new engine in the state the events describe. The events are applied as recorded:
        nothing is recomputed (lots are taken as listed, releases free the quantity written)."""
        engine = cls(catalog, warehouses)
        for event in events:
            d = event.data
            if event.kind == "receive":
                engine._bin(d["wh"], d["sku"]).receive(d["lot"], d["qty"], d["cost"], d["expiry"], d["seq"])
                engine._receipts = max(engine._receipts, d["seq"])
            elif event.kind == "hold":
                engine.holds.add(Hold(d["res"], d["wh"], d["sku"], d["qty"], d["expires"]))
                engine._bin(d["wh"], d["sku"]).reserved += d["qty"]
            elif event.kind == "extend":
                engine.holds.extend(d["res"], d["expires"])
            elif event.kind == "ship":
                engine._bin(d["wh"], d["sku"]).take_lots([tuple(p) for p in d["lots"]])
                engine._bin(d["wh"], d["sku"]).reserved -= d["qty"]
                engine.holds.reduce(d["res"], d["qty"])
            elif event.kind == "release":
                engine._bin(d["wh"], d["sku"]).reserved -= d["qty"]
                engine.holds.close(d["res"])
            elif event.kind == "adjust":
                engine._bin(d["wh"], d["sku"]).take_lots([tuple(p) for p in d["lots"]])
            engine.log.append(event.ts, event.kind, d)
            engine.now = event.ts
        return engine
