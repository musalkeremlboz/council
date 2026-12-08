# Gemini worker benchmark

A small, hard, machine-checked benchmark to tell LLM workers apart by quality.
Each worker runs headless in its own empty folder, can read and write files there,
but cannot run code. Eight tasks, two of each kind:

| kind | tasks | scored by |
|---|---|---|
| code fix with hidden tests | `fix_ledger`, `fix_rooms` | share of hidden tests passed |
| seeded logic puzzle | `seat_puzzle`, `sched_puzzle` | exact `ANSWER:` line |
| long-context counting | `log_count`, `csv_orders` | exact `ANSWER:` line |
| many-constraint output file | `json_roster`, `text_acrostic` | share of constraints met |

A task counts as passed only at score 1.0. Puzzles and data files are generated
from a seed, so each run can use a fresh instance; all models in one repeat get
the same seed. The target is that a strong model at medium effort passes about
half of the tasks.

## Run

Check the tasks themselves (no LLM, no quota):

    python3 bench/gemini/selftest.py
    python3 bench/gemini/run.py --models x --dry-run --out dry.jsonl

Real run (spends quota: one worker call per task, model and repeat; the count
is printed before anything starts):

    python3 bench/gemini/run.py --models m1,m2,m3 --repeats 2 --out results.jsonl
    python3 bench/gemini/report.py results.jsonl

Options: `--set base|hard|all` picks the task set (default `base`, the eight
above), `--tasks a,b` picks tasks by name from any set, `--seed N` fixes the base seed (repeat r uses
N + r; without it the seed comes from the clock and is printed), `--concurrency`
sets parallel workers (default 6), `--keep` keeps the worker folders. Results
are appended, one JSON line per run; prompts and responses are not stored.
The worker is started only in `run_worker` in `run.py`.

## Reading the results

A difference between two models counts only if it is larger than the spread
between repeats of the same model. Run at least two repeats before drawing a
conclusion; `report.py` prints that spread when there is more than one repeat.
The note per task says whether it discriminates, or whether every model
passes or fails it (then the task says nothing about the models).

## Hard set

The base set turned out too easy: at medium effort three models scored 8/8, 8/8
and 7/8 (the one miss a timeout). The hard set has six more tasks, all named
`x_...`, each with a 600 s timeout and partial credit, so models can be ranked
even when nobody passes:

| task | what makes it hard | scored by |
|---|---|---|
| `x_repo_bug_a` | real bug of this repository (fix `6ac5f4a`): the delegation report's window; the fix spans four functions | share of the 4 tests the fix added |
| `x_repo_bug_b` | real bug (fix `72d6f25`): one damaged skill note breaks the skills; spans `learn.py` and `context.py` | share of 4 selected test items |
| `x_fix_engine` | 9-file, ~760-line stock engine, six bugs: a wrong heap invariant, two that show only across modules | share of 30 hidden tests (unmodified: 50%) |
| `x_grid_puzzle` | 6x6 cage puzzle, unique, not solvable by simple elimination | share of the 36 cells |
| `x_ledger_trace` | ~3100 lines in three streams merged by time, rates, freezes, floors, reversals, duplicates | share of 6 answer fields |
| `x_spec_writer` | `manifest.txt` with 22 coupled constraints (sums, acrostic, graph counts, checksum) | share of constraints met |

    python3 bench/gemini/run.py --models m1,m2 --set hard --repeats 2 --out hard.jsonl

The repository-bug tasks need the git history (`git archive` of the parent
commit becomes the worker folder; the worker never sees the fix or its tests)
and a Python with pytest and the project's dependencies: the repository's
`.venv` is used when present, `BENCH_REPO_PYTHON` overrides it. Only the
worker's `council/` folder is scored, against the fix commit's `tests/`, and
only the tests the fix added or changed run. `selftest.py` checks that the
parent fails and the real fix passes. Partial scores of the puzzle and the
ledger have a floor from guessing (a random Latin square gets about 6 of 36
cells right), so compare them only between models.
