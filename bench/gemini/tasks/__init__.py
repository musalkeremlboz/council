"""Benchmark tasks. Each module exposes NAME, KIND, TIMEOUT, setup, check and reference."""
import importlib

TASK_MODULES = [
    "fix_ledger",
    "fix_rooms",
    "seat_puzzle",
    "sched_puzzle",
    "log_count",
    "csv_orders",
    "json_roster",
    "text_acrostic",
]

# The hard set: built after the base set turned out too easy (see README.md, "Hard set").
HARD_TASK_MODULES = [
    "x_repo_bug_a",
    "x_repo_bug_b",
    "x_fix_engine",
    "x_grid_puzzle",
    "x_ledger_trace",
    "x_spec_writer",
]

SETS = {
    "base": TASK_MODULES,
    "hard": HARD_TASK_MODULES,
    "all": TASK_MODULES + HARD_TASK_MODULES,
}


def load_all(which="base"):
    """The task modules of one set: base (the original eight, the default), hard, or all."""
    return [importlib.import_module("tasks." + name) for name in SETS[which]]
