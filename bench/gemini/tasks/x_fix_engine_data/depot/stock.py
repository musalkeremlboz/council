"""Stock held in bins: one bin per (warehouse, sku), made of lots."""


class Lot:
    __slots__ = ("lot_id", "qty", "expiry", "cost", "seq")

    def __init__(self, lot_id, qty, expiry, cost, seq):
        self.lot_id = lot_id
        self.qty = qty
        self.expiry = expiry  # 'YYYY-MM-DD' or None (the lot does not expire)
        self.cost = cost  # integer cents per base unit
        self.seq = seq  # receipt number, increasing over the whole engine

    def __repr__(self):
        return "Lot(%r, %d, %r)" % (self.lot_id, self.qty, self.expiry)


def pick_order(lot):
    """Sort key of the order lots are taken in (first expiry, first out).

    Lots with an expiry date go first, earliest date first; lots without one go after all dated
    lots. Within the same date (or among undated lots) the lot received first goes first.
    """
    return (lot.expiry is None, lot.expiry or "", lot.seq)


class Bin:
    def __init__(self, perishable=False):
        self.perishable = perishable
        self.lots = []
        self.reserved = 0

    @property
    def on_hand(self):
        return sum(lot.qty for lot in self.lots)

    @property
    def available(self):
        return self.on_hand - self.reserved

    @property
    def value(self):
        """Cents: every unit on hand at the cost of its own lot."""
        return sum(lot.qty * lot.cost for lot in self.lots)

    def receive(self, lot_id, qty, cost, expiry, seq):
        if qty <= 0:
            raise ValueError("a receipt must be positive")
        if cost < 0:
            raise ValueError("negative cost")
        if self.perishable and expiry is None:
            raise ValueError("a perishable lot needs an expiry date")
        if any(lot.lot_id == lot_id for lot in self.lots):
            raise ValueError("lot %s is already in this bin" % lot_id)
        self.lots.append(Lot(lot_id, qty, expiry, cost, seq))

    def plan(self, qty):
        """[(lot_id, n), ...] that taking qty units would use, in pick order; ValueError if short."""
        if qty <= 0:
            raise ValueError("take a positive quantity")
        if qty > self.on_hand:
            raise ValueError("only %d on hand" % self.on_hand)
        out = []
        for lot in sorted(self.lots, key=pick_order):
            if qty == 0:
                break
            n = min(qty, lot.qty)
            out.append((lot.lot_id, n))
            qty -= n
        return out

    def take_lots(self, picks):
        """Remove the given [(lot_id, n), ...]; emptied lots disappear. ValueError if a lot is short."""
        by_id = {lot.lot_id: lot for lot in self.lots}
        for lot_id, n in picks:
            lot = by_id.get(lot_id)
            if lot is None or lot.qty < n:
                raise ValueError("lot %s cannot give %d" % (lot_id, n))
        for lot_id, n in picks:
            by_id[lot_id].qty -= n
        self.lots = [lot for lot in self.lots if lot.qty > 0]

    def take(self, qty):
        picks = self.plan(qty)
        self.take_lots(picks)
        return picks


class Stock:
    def __init__(self):
        self.bins = {}

    def bin(self, warehouse, sku, perishable=False):
        key = (warehouse, sku)
        if key not in self.bins:
            self.bins[key] = Bin(perishable)
        return self.bins[key]

    def find(self, warehouse, sku):
        return self.bins.get((warehouse, sku))
