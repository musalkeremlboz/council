"""Quantities and the catalog. Every stored quantity is an integer number of base units ("each")."""
import re

_PART = re.compile(r"^\s*(\d+)\s*([A-Za-z]*)\s*$")
_UNITS = {
    "": "ea", "ea": "ea", "each": "ea",
    "pk": "pk", "pack": "pk", "packs": "pk",
    "cs": "cs", "case": "cs", "cases": "cs",
}


def parse_qty(text, pack=1, packs_per_case=1):
    """Read a quantity written in each / pack / case units and return base units.

    '7' and '7 ea' are 7; '3 pk' is 3 * pack; '2 cs' is 2 * pack * packs_per_case.
    Parts may be joined with '+': '1 cs + 2 pk + 3'. An int is taken as base units.
    Negative, empty or unknown quantities raise ValueError.
    """
    if isinstance(text, bool):
        raise ValueError("not a quantity: %r" % (text,))
    if isinstance(text, int):
        if text < 0:
            raise ValueError("negative quantity")
        return text
    if pack < 1 or packs_per_case < 1:
        raise ValueError("bad pack sizes")
    total = 0
    for part in str(text).split("+"):
        match = _PART.match(part)
        if not match:
            raise ValueError("bad quantity: %r" % (text,))
        count, unit = int(match.group(1)), match.group(2).lower()
        if unit not in _UNITS:
            raise ValueError("unknown unit: %r" % (unit,))
        kind = _UNITS[unit]
        if kind == "ea":
            factor = 1
        elif kind == "pk":
            factor = pack
        else:
            factor = pack * packs_per_case
        total += count * factor
    return total


def format_qty(n, pack=1, packs_per_case=1):
    """Base units written with the largest units first, zero parts left out.

    31 with pack 6 and 4 packs per case is '1 cs + 1 pk + 1 ea'; 0 is '0 ea'.
    With pack 1 there are no packs; with packs_per_case 1 there are no cases.
    """
    if n < 0:
        return "-" + format_qty(-n, pack, packs_per_case)
    parts = []
    case = pack * packs_per_case
    if packs_per_case > 1:
        cases, n = divmod(n, case)
        if cases:
            parts.append("%d cs" % cases)
    if pack > 1:
        packs, n = divmod(n, pack)
        if packs:
            parts.append("%d pk" % packs)
    if n or not parts:
        parts.append("%d ea" % n)
    return " + ".join(parts)


class Sku:
    __slots__ = ("name", "pack", "case_units", "perishable")

    def __init__(self, name, pack, case_units, perishable):
        self.name = name
        self.pack = pack
        self.case_units = case_units
        self.perishable = perishable

    @property
    def packs_per_case(self):
        return self.case_units // self.pack


class Catalog:
    """Known SKUs. pack = units in one pack; case_units = units in one case (a whole number of packs)."""

    def __init__(self):
        self._skus = {}

    def add(self, name, pack=1, case_units=None, perishable=False):
        case_units = pack if case_units is None else case_units
        if pack < 1 or case_units < pack or case_units % pack:
            raise ValueError("a case must hold a whole number of packs")
        if name in self._skus:
            raise ValueError("duplicate sku %s" % name)
        self._skus[name] = Sku(name, pack, case_units, bool(perishable))
        return self._skus[name]

    def get(self, name):
        try:
            return self._skus[name]
        except KeyError:
            raise KeyError("unknown sku %s" % name) from None

    def __contains__(self, name):
        return name in self._skus

    @classmethod
    def from_text(cls, text):
        """One SKU per line: 'name,pack,case_units,perishable' with perishable 'y' or 'n'.

        Blank lines and lines starting with '#' are skipped; spaces around fields are ignored.
        """
        catalog = cls()
        for raw in text.splitlines():
            line = raw.strip()
            if not line or line.startswith("#"):
                continue
            name, pack, case_units, perishable = [f.strip() for f in line.split(",")]
            if perishable not in ("y", "n"):
                raise ValueError("perishable must be y or n: %r" % raw)
            catalog.add(name, int(pack), int(case_units), perishable == "y")
        return catalog
