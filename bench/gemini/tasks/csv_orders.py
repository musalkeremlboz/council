"""Long context: join three CSV files and total one product's April weight for a region.

Distractors: look-alike SKUs and customer ids, a look-alike region, g and kg
units, duplicated order rows (count once), amendments listed out of order that
must be applied by numeric id (later ones win, cancel and reinstate), and
amendments for order ids that do not exist.
"""
import functools
import random
from pathlib import Path

from tasks._common import NO_RUN, last_answer, write

NAME = "csv_orders"
KIND = "long-context"
TIMEOUT = 300

REGIONS = ["north", "north-east", "south", "south-west", "east", "west"]


def _weight_text(grams, rng):
    if rng.random() < 0.5:
        return "%d" % grams, "g"
    return ("%.3f" % (grams / 1000)).rstrip("0").rstrip("."), "kg"


@functools.lru_cache(maxsize=None)
def _build(seed):
    rng = random.Random("orders-%d" % seed)
    while True:
        region = rng.choice(["north", "south"])
        family = rng.choice(["AX", "BK", "QT", "MV"])
        sku = "%s-%d" % (family, rng.randint(200, 899))
        digits = sku.split("-")[1]
        lookalike_skus = [sku + "0", sku[:-1], sku + "B", "%s-%s" % (family, digits[0] + digits[2] + digits[1])]
        lookalike_skus = [s for s in lookalike_skus if s != sku]
        other_skus = ["%s-%d" % (rng.choice(["AX", "BK", "QT", "MV", "ZR"]), rng.randint(100, 999)) for _ in range(8)]
        other_skus = [s for s in other_skus if s != sku and s not in lookalike_skus]

        customers = {}
        for i in range(101, 159):
            customers["C-%d" % i] = rng.choice(REGIONS)
        for i in range(1010, 1016):
            customers["C-%d" % i] = rng.choice(REGIONS)
        cust_ids = list(customers)

        orders = {}
        order_rows = []
        ids = rng.sample(range(1000, 10000), 430)
        for oid in ids:
            oid = "O-%d" % oid
            roll = rng.random()
            s = sku if roll < 0.35 else rng.choice(lookalike_skus) if roll < 0.6 else rng.choice(other_skus)
            grams = rng.randint(20, 1200) * 5
            month = rng.choice([3, 4, 4, 4, 5])
            if month == 3:
                dd = rng.choice([25, 28, 30, 31, 31])
            elif month == 5:
                dd = rng.choice([1, 1, 2, 3])
            else:
                dd = rng.choice([1, 2] + list(range(1, 31)) + [29, 30])
            date = "2024-%02d-%02d" % (month, dd)
            cust = rng.choice(cust_ids)
            qty, unit = _weight_text(grams, rng)
            orders[oid] = {"sku": s, "cust": cust, "grams": grams, "date": date, "cancelled": False}
            order_rows.append("%s,%s,%s,%s,%s,%s" % (oid, cust, s, qty, unit, date))
        for row in rng.sample(order_rows, 25):
            order_rows.insert(rng.randint(0, len(order_rows)), row)

        amend_rows = []
        amend_ids = rng.sample(range(1, 400), 95)
        relevant = [o for o, v in orders.items() if v["sku"] in [sku] + lookalike_skus]
        for aid in amend_ids:
            roll = rng.random()
            if roll < 0.1:
                base = rng.choice(list(orders))
                oid = base + "0" if rng.random() < 0.5 else base[:-1]
            elif roll < 0.8:
                oid = rng.choice(relevant)
            else:
                oid = rng.choice(list(orders))
            action = rng.choice(["weight", "weight", "sku", "customer", "cancel", "cancel", "reinstate"])
            if action == "weight":
                qty, unit = _weight_text(rng.randint(20, 1200) * 5, rng)
                value = qty + unit
            elif action == "sku":
                value = rng.choice([sku, sku] + lookalike_skus)
            elif action == "customer":
                value = rng.choice(cust_ids)
            else:
                value = ""
            amend_rows.append((aid, oid, action, value))

        state = {o: dict(v) for o, v in orders.items()}
        for aid, oid, action, value in sorted(amend_rows):
            if oid not in state:
                continue
            o = state[oid]
            if action == "weight":
                o["grams"] = round(float(value[:-2]) * 1000) if value.endswith("kg") else int(value[:-1])
            elif action == "sku":
                o["sku"] = value
            elif action == "customer":
                o["cust"] = value
            elif action == "cancel":
                o["cancelled"] = True
            else:
                o["cancelled"] = False
        hits = [o for o in state.values()
                if o["sku"] == sku and customers[o["cust"]] == region
                and o["date"].startswith("2024-04-") and not o["cancelled"]]
        count, grams = len(hits), sum(o["grams"] for o in hits)
        if not 10 <= count <= 30:
            continue
        files = {
            "customers.csv": "customer_id,region\n" + "".join("%s,%s\n" % kv for kv in customers.items()),
            "orders.csv": "order_id,customer_id,sku,qty,unit,date\n" + "\n".join(order_rows) + "\n",
            "amendments.csv": "amend_id,order_id,action,value\n" + "".join(
                "%d,%s,%s,%s\n" % row for row in amend_rows),
        }
        return files, sku, region, count, grams


def setup(folder: Path, seed: int) -> str:
    files, sku, region, _, _ = _build(seed)
    for name, text in files.items():
        write(folder, name, text)
    lines = sum(text.count("\n") for text in files.values())
    return (
        "This folder has three CSV files (about %d lines together): customers.csv, orders.csv "
        "and amendments.csv.\n"
        "Rules:\n"
        "- orders.csv may contain the same order row more than once; an order_id is one order.\n"
        "- qty is in the unit given: g (grams) or kg (kilograms, 1 kg = 1000 g).\n"
        "- amendments.csv changes orders. Apply its rows in ascending numeric amend_id order "
        "(the file is not sorted). Actions: weight (value replaces qty and unit, e.g. 750g or "
        "1.2kg), sku (value replaces the sku), customer (value replaces the customer_id), cancel "
        "(the order is cancelled), reinstate (the order is no longer cancelled). Rows whose "
        "order_id is not in orders.csv are ignored.\n"
        "- A customer's region comes from customers.csv. All ids, skus and regions must match "
        "exactly, character for character.\n"
        "Question: after all amendments, consider the orders that are not cancelled, whose sku is "
        "exactly %s, whose customer's region is exactly %s, and whose date is in April 2024. How "
        "many such orders are there, and what is their total weight in grams?\n"
        "%s Do not create or edit any files.\n"
        "End your reply with exactly one final line of this form (two integers):\n"
        "ANSWER: <number of orders>,<total grams>" % (lines, sku, region, NO_RUN)
    )


def check(folder: Path, response: str, seed: int) -> tuple:
    value = last_answer(response)
    if value is None:
        return 0.0, "no ANSWER line"
    parts = value.strip("()[] ").replace(" ", "").split(",")
    if len(parts) != 2 or not all(p.isdigit() for p in parts):
        return 0.0, "could not read two integers"
    got = (int(parts[0]), int(parts[1]))
    want = _build(seed)[3:5]
    if got == want:
        return 1.0, "correct %d,%d" % want
    return 0.0, "wrong: %d,%d expected %d,%d" % (got + want)


def reference(folder: Path, seed: int) -> str:
    return "Joined the files.\nANSWER: %d,%d" % _build(seed)[3:5]
