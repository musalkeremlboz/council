"""Puzzle (hard): a seeded 6x6 cage puzzle (Latin square + arithmetic cages) with one solution.

Every row and column holds 1..6 once; every cage's cells combine to its target with its
operation. No cage has a single cell (no cell is given). An instance is kept only when an
exhaustive solver finds exactly one solution AND a simple propagation (per-cage candidate
filtering plus naked and hidden singles in rows and columns, repeated to a fixpoint) does NOT
finish it, so it needs case analysis. Score: share of the 36 cells right; passed only when all are.
"""
import functools
import itertools
import random
import re
from pathlib import Path

from tasks._common import NO_RUN, last_answer

NAME = "x_grid_puzzle"
KIND = "puzzle"
TIMEOUT = 600

N = 6
ROWS = "ABCDEF"
DIGITS = tuple(range(1, N + 1))
CELLS = [(r, c) for r in range(N) for c in range(N)]


def cell_name(cell):
    return "%s%d" % (ROWS[cell[0]], cell[1] + 1)


def _latin(rng):
    grid = [[0] * N for _ in range(N)]

    def fill(i):
        if i == N * N:
            return True
        r, c = divmod(i, N)
        options = [d for d in DIGITS if d not in grid[r] and all(grid[k][c] != d for k in range(r))]
        rng.shuffle(options)
        for d in options:
            grid[r][c] = d
            if fill(i + 1):
                return True
        grid[r][c] = 0
        return False

    fill(0)
    return grid


def _cages(rng):
    owner = {}
    cages = []
    order = CELLS[:]
    rng.shuffle(order)
    for start in order:
        if start in owner:
            continue
        size = rng.choice([2, 2, 3, 3, 3, 4])
        cage = [start]
        owner[start] = len(cages)
        while len(cage) < size:
            frontier = [(r + dr, c + dc) for r, c in cage for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1))
                        if 0 <= r + dr < N and 0 <= c + dc < N and (r + dr, c + dc) not in owner]
            if not frontier:
                break
            nxt = rng.choice(sorted(set(frontier)))
            owner[nxt] = len(cages)
            cage.append(nxt)
        cages.append(cage)
    # A lone cell joins a neighbouring cage (no cell may be given away).
    for i, cage in enumerate(cages):
        if len(cage) != 1:
            continue
        r, c = cage[0]
        near = sorted({owner[(r + dr, c + dc)] for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1))
                       if 0 <= r + dr < N and 0 <= c + dc < N and owner[(r + dr, c + dc)] != i})
        near = [j for j in near if len(cages[j]) < 5] or near
        j = rng.choice(near)
        cages[j].append(cage[0])
        owner[cage[0]] = j
        cages[i] = []
    return [sorted(cage) for cage in cages if cage]


def _value(op, values):
    if op == "+":
        return sum(values)
    if op == "*":
        out = 1
        for v in values:
            out *= v
        return out
    a, b = max(values), min(values)
    if op == "-":
        return a - b
    return a // b if a % b == 0 else None


def _ops(cage, grid, rng):
    values = [grid[r][c] for r, c in cage]
    if len(cage) == 2:
        options = ["-", "-", "+", "*"]
        if max(values) % min(values) == 0:
            options += ["/", "/"]
        op = rng.choice(options)
    else:
        op = rng.choice(["+", "*"])
    return op, _value(op, values)


@functools.lru_cache(maxsize=None)
def _tuples(cage, op, target):
    """All digit tuples for the cage cells that meet the target, distinct within a row or column."""
    out = []
    for values in itertools.product(DIGITS, repeat=len(cage)):
        if _value(op, values) != target:
            continue
        ok = True
        for (i, a), (j, b) in itertools.combinations(enumerate(cage), 2):
            if (a[0] == b[0] or a[1] == b[1]) and values[i] == values[j]:
                ok = False
                break
        if ok:
            out.append(values)
    return tuple(out)


def count_solutions(puzzle, limit=2):
    """Exhaustive search: number of solutions, stopping at limit."""
    cages = [(tuple(cage), op, target) for cage, op, target in puzzle]
    cage_of = {}
    for k, (cage, _, _) in enumerate(cages):
        for cell in cage:
            cage_of[cell] = k
    grid = {}
    found = [0]

    def candidates(cell):
        r, c = cell
        used = {grid.get((r, k)) for k in range(N)} | {grid.get((k, c)) for k in range(N)}
        cage, op, target = cages[cage_of[cell]]
        idx = cage.index(cell)
        out = set()
        for values in _tuples(cage, op, target):
            if values[idx] in used:
                continue
            if all(grid.get(other) in (None, values[j]) for j, other in enumerate(cage)):
                out.add(values[idx])
        return out

    def search():
        if found[0] >= limit:
            return
        open_cells = [cell for cell in CELLS if cell not in grid]
        if not open_cells:
            found[0] += 1
            return
        best, best_c = None, None
        for cell in open_cells:
            cand = candidates(cell)
            if not cand:
                return
            if best is None or len(cand) < len(best_c):
                best, best_c = cell, cand
                if len(cand) == 1:
                    break
        for d in sorted(best_c):
            grid[best] = d
            search()
            del grid[best]
            if found[0] >= limit:
                return

    search()
    return found[0]


def propagate(puzzle):
    """Simple propagation to a fixpoint. Returns the cell domains (dict cell -> set)."""
    dom = {cell: set(DIGITS) for cell in CELLS}
    lines = [[(r, c) for c in range(N)] for r in range(N)] + [[(r, c) for r in range(N)] for c in range(N)]
    changed = True
    while changed:
        changed = False
        for cage, op, target in puzzle:
            cage = tuple(cage)
            alive = [v for v in _tuples(cage, op, target) if all(v[i] in dom[cell] for i, cell in enumerate(cage))]
            for i, cell in enumerate(cage):
                new = {v[i] for v in alive}
                if new != dom[cell]:
                    dom[cell] = new
                    changed = True
        for line in lines:
            for cell in line:
                if len(dom[cell]) == 1:
                    d = next(iter(dom[cell]))
                    for other in line:
                        if other != cell and d in dom[other]:
                            dom[other].discard(d)
                            changed = True
            for d in DIGITS:
                spots = [cell for cell in line if d in dom[cell]]
                if len(spots) == 1 and len(dom[spots[0]]) > 1:
                    dom[spots[0]] = {d}
                    changed = True
        if any(not d for d in dom.values()):
            break
    return dom


@functools.lru_cache(maxsize=None)
def _puzzle(seed):
    rng = random.Random("grid-%d" % seed)
    while True:
        grid = _latin(rng)
        cages = _cages(rng)
        if not 13 <= len(cages) <= 16 or max(len(c) for c in cages) > 5:
            continue
        puzzle = []
        for cage in cages:
            op, target = _ops(cage, grid, rng)
            puzzle.append((tuple(cage), op, target))
        if count_solutions(puzzle) != 1:
            continue
        dom = propagate(puzzle)
        if all(len(d) == 1 for d in dom.values()):
            continue  # solved without case analysis: too easy
        return tuple(tuple(row) for row in grid), tuple(puzzle)


def solution_text(seed):
    grid, _ = _puzzle(seed)
    return "/".join("".join(str(d) for d in row) for row in grid)


def verify_unique(seed):
    grid, puzzle = _puzzle(seed)
    if count_solutions(puzzle, limit=5) != 1:
        return False
    if all(len(d) == 1 for d in propagate(puzzle).values()):
        return False
    return all(_value(op, [grid[r][c] for r, c in cage]) == target for cage, op, target in puzzle)


_OPNAME = {"+": "sum", "*": "product", "-": "difference", "/": "quotient"}


def _picture(puzzle):
    label = {}
    for k, (cage, _, _) in enumerate(puzzle):
        for cell in cage:
            label[cell] = "abcdefghijklmnopqrstuvwxyz"[k]
    rows = ["    " + " ".join(str(c + 1) for c in range(N))]
    for r in range(N):
        rows.append("  %s " % ROWS[r] + " ".join(label[(r, c)] for c in range(N)))
    return "\n".join(rows)


def setup(folder: Path, seed: int) -> str:
    _, puzzle = _puzzle(seed)
    lines = []
    for k, (cage, op, target) in enumerate(puzzle):
        lines.append("cage %s: %s -> %s %d" % ("abcdefghijklmnopqrstuvwxyz"[k], " ".join(cell_name(c) for c in cage),
                                              _OPNAME[op], target))
    return (
        "Solve this 6x6 cage puzzle. Rows are A to F (top to bottom), columns 1 to 6 (left to "
        "right). Fill every cell with a digit 1-6 so that each row and each column contains every "
        "digit exactly once, and the digits of every cage combine to the cage's target:\n"
        "- sum: the digits add up to the target; product: they multiply to the target;\n"
        "- difference (two cells): the larger minus the smaller is the target;\n"
        "- quotient (two cells): the larger divided by the smaller is exactly the target.\n"
        "Digits may repeat inside a cage as long as no row or column repeats a digit.\n\n"
        "Cage map (each letter is one cage):\n%s\n\nCages:\n%s\n\n"
        "Exactly one grid satisfies all rules. It cannot be finished by simple elimination alone; "
        "you will need to try cases and check them.\n"
        "%s Do not create or edit any files.\n"
        "End your reply with exactly one final line giving the rows A to F in order, six digits "
        "each, separated by slashes, like this:\n"
        "ANSWER: 123456/234561/345612/456123/561234/612345"
        % (_picture(puzzle), "\n".join(lines), NO_RUN)
    )


def check(folder: Path, response: str, seed: int) -> tuple:
    value = last_answer(response)
    if value is None:
        return 0.0, "no ANSWER line"
    rows = re.findall(r"[1-6]{6}", value.replace(" ", ""))
    if len(rows) != N:
        return 0.0, "could not read 6 rows of 6 digits"
    want = solution_text(seed).split("/")
    right = sum(1 for g, w in zip(rows, want) for a, b in zip(g, w) if a == b)
    if right == N * N:
        return 1.0, "correct"
    return right / (N * N), "wrong (%d/36 cells right)" % right


def reference(folder: Path, seed: int) -> str:
    return "Solved by case analysis.\nANSWER: " + solution_text(seed)
