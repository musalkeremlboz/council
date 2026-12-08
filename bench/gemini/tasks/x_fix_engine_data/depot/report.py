"""Reports over an engine or over its events."""
from .clock import format_ts, local_day
from .engine import warehouse_key

_COLUMNS = {"receive": "received", "ship": "shipped", "adjust": "written_off"}


def daily(events, warehouses):
    """Units moved per warehouse and local day.

    events: Event objects (an engine's log, or EventLog.parse of its lines). warehouses: the same
    {name: offset minutes} mapping the engine was built with. Each event counts on the calendar day
    of its ts on its own warehouse's clock. Returns
    {warehouse: {day: {"received": n, "shipped": n, "written_off": n}}}, warehouses and days sorted.
    Holds, extensions and releases move nothing and are not counted.
    """
    offsets = {warehouse_key(name): off for name, off in warehouses.items()}
    out = {}
    for event in events:
        column = _COLUMNS.get(event.kind)
        if column is None:
            continue
        wh = event.data["wh"]
        day = local_day(event.ts, offsets[wh])
        row = out.setdefault(wh, {}).setdefault(day, {"received": 0, "shipped": 0, "written_off": 0})
        row[column] += event.data["qty"]
    return {wh: dict(sorted(days.items())) for wh, days in sorted(out.items())}


def low_stock(engine, minimum):
    """[(warehouse, sku, available)] for bins whose available stock is below minimum units,
    fewest available first, then by warehouse and sku. Bins with nothing on hand and nothing held
    (those the snapshot leaves out) are not listed."""
    rows = []
    for (wh, sku), stock in engine.stock.bins.items():
        if stock.on_hand == 0 and stock.reserved == 0:
            continue
        if stock.available < minimum:
            rows.append((wh, sku, stock.available))
    return sorted(rows, key=lambda r: (r[2], r[0], r[1]))


def stock_lines(engine):
    """One line per bin in the snapshot: '<wh> <sku> on hand <q> held <q> free <q>', quantities
    written with format_qty in the SKU's own pack sizes, lines sorted by warehouse then sku."""
    lines = []
    for wh, skus in engine.snapshot().items():
        for sku, row in skus.items():
            lines.append("%s %s on hand %s held %s free %s" % (
                wh, sku, engine.show(sku, row["on_hand"]), engine.show(sku, row["reserved"]),
                engine.show(sku, row["available"])))
    return lines


def hold_lines(engine):
    """One line per open hold, earliest expiry first: '<res> <wh> <sku> <open qty> until <time>'."""
    return ["%s %s %s %s until %s" % (h.res_id, h.warehouse, h.sku, engine.show(h.sku, h.open_qty),
                                       format_ts(h.expires_at))
            for h in engine.holds.open_holds()]
