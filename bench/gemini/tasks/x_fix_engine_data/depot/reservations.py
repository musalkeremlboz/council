"""Holds: stock set aside for an order until it ships, is cancelled or expires."""
from .heap import IndexedHeap


class Hold:
    __slots__ = ("res_id", "warehouse", "sku", "requested", "open_qty", "expires_at")

    def __init__(self, res_id, warehouse, sku, qty, expires_at):
        self.res_id = res_id
        self.warehouse = warehouse
        self.sku = sku
        self.requested = qty  # what the hold was placed for; never changes
        self.open_qty = qty  # what is still held: requested minus what has shipped
        self.expires_at = expires_at  # epoch seconds

    def as_dict(self):
        return {"res": self.res_id, "wh": self.warehouse, "sku": self.sku,
                "requested": self.requested, "open": self.open_qty, "expires": self.expires_at}


class Holds:
    """Open holds by id, with a heap of their expiry times."""

    def __init__(self):
        self._holds = {}
        self._expiry = IndexedHeap()

    def __len__(self):
        return len(self._holds)

    def __contains__(self, res_id):
        return res_id in self._holds

    def get(self, res_id):
        try:
            return self._holds[res_id]
        except KeyError:
            raise KeyError("no open hold %s" % res_id) from None

    def add(self, hold):
        if hold.res_id in self._holds:
            raise ValueError("hold %s is already open" % hold.res_id)
        if hold.open_qty <= 0:
            raise ValueError("a hold must be positive")
        self._holds[hold.res_id] = hold
        self._expiry.push(hold.res_id, hold.expires_at)

    def reduce(self, res_id, qty):
        """Take qty off an open hold; a hold that reaches 0 is closed. Returns what is still open."""
        hold = self.get(res_id)
        if qty <= 0 or qty > hold.open_qty:
            raise ValueError("hold %s has %d open" % (res_id, hold.open_qty))
        hold.open_qty -= qty
        if hold.open_qty == 0:
            self.close(res_id)
        return hold.open_qty

    def close(self, res_id):
        hold = self.get(res_id)
        del self._holds[res_id]
        self._expiry.remove(res_id)
        return hold

    def extend(self, res_id, expires_at):
        hold = self.get(res_id)
        hold.expires_at = expires_at
        self._expiry.update(res_id, expires_at)

    def due(self, now):
        """Close and return every hold with expires_at <= now, earliest expiry first (ties: placed first)."""
        out = []
        while self._expiry:
            res_id, expires_at = self._expiry.peek()
            if expires_at > now:
                break
            self._expiry.pop()
            out.append(self._holds.pop(res_id))
        return out

    def open_holds(self):
        """Open holds, earliest expiry first."""
        return [self._holds[k] for k in self._expiry.keys_in_order()]
