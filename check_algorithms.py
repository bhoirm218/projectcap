"""
check_algorithms.py — Section 2 Task 7

Automated correctness checks for all three algorithms and their counting
variants.  Uses plain if/else — no assert, pytest, or unittest.

Usage:
    python check_algorithms.py

Prints one PASS/FAIL line per case.  Exits normally whether cases pass or
fail (no unhandled exception).
"""
from __future__ import annotations

import sys
import os

sys.path.insert(0, os.path.dirname(__file__))

from backend.algorithms import (
    insertion_sort,
    binary_search,
    linear_search,
    insertion_sort_count,
    binary_search_count,
    linear_search_count,
)


# ── Helpers ────────────────────────────────────────────────

def check(case_name: str, result, expected):
    if result == expected:
        print(f"PASS: {case_name}")
    else:
        print(f"FAIL: {case_name} — expected {expected!r}, got {result!r}")


def check_true(case_name: str, condition: bool):
    if condition:
        print(f"PASS: {case_name}")
    else:
        print(f"FAIL: {case_name} — condition was False")


# ══════════════════════════════════════════════════════════
# Case 1 — insertion_sort on an empty list
# ══════════════════════════════════════════════════════════

empty = []
try:
    insertion_sort(empty, "priority")
    check("1. insertion_sort empty list — list remains empty", empty, [])
except Exception as e:
    print(f"FAIL: 1. insertion_sort empty list — raised {type(e).__name__}: {e}")


# ══════════════════════════════════════════════════════════
# Case 2 — insertion_sort on a single-element list
# ══════════════════════════════════════════════════════════

single = [{"title": "only task", "priority": "high"}]
try:
    insertion_sort(single, "priority")
    check(
        "2. insertion_sort single-element list — element unchanged",
        single,
        [{"title": "only task", "priority": "high"}],
    )
except Exception as e:
    print(f"FAIL: 2. insertion_sort single-element — raised {type(e).__name__}: {e}")


# ══════════════════════════════════════════════════════════
# Case 3 — binary_search: first, last, middle
#
# Sorted list by title (alphabetical)
# ══════════════════════════════════════════════════════════

sorted_list = [
    {"title": "apple"},   # index 0
    {"title": "banana"},  # index 1
    {"title": "cherry"},  # index 2
    {"title": "date"},    # index 3
    {"title": "elderberry"},  # index 4
]

# 3a: found at first index
idx_first = binary_search(sorted_list, "apple", "title")
check("3a. binary_search finds value at first index (index 0)", idx_first, 0)

# 3b: found at last index
idx_last = binary_search(sorted_list, "elderberry", "title")
check("3b. binary_search finds value at last index (index 4)", idx_last, 4)

# 3c: found at middle index
idx_mid = binary_search(sorted_list, "cherry", "title")
check("3c. binary_search finds value at middle index (index 2)", idx_mid, 2)


# ══════════════════════════════════════════════════════════
# Case 4 — binary_search: absent value returns -1
# ══════════════════════════════════════════════════════════

idx_absent = binary_search(sorted_list, "fig", "title")
check("4. binary_search absent value returns -1", idx_absent, -1)


# ══════════════════════════════════════════════════════════
# Case 5 — insertion_sort_count
# 5a: list is correctly sorted after the call
# 5b: return value is a plain int > 0 for a list with >1 element
# ══════════════════════════════════════════════════════════

unsorted = [
    {"title": "zebra",  "rank": 3},
    {"title": "apple",  "rank": 1},
    {"title": "mango",  "rank": 2},
]
try:
    count_val = insertion_sort_count(unsorted, "rank")

    # 5a: verify sorted order by reading back the mutated list
    sorted_ranks = [r["rank"] for r in unsorted]
    check(
        "5a. insertion_sort_count — list is correctly sorted after call",
        sorted_ranks,
        [1, 2, 3],
    )

    # 5b: return value is a plain int > 0
    check_true(
        "5b. insertion_sort_count — returns int > 0 for multi-element list",
        type(count_val) == int and count_val > 0,
    )
except Exception as e:
    print(f"FAIL: 5. insertion_sort_count — raised {type(e).__name__}: {e}")
    print(f"FAIL: 5b. insertion_sort_count — not reached due to exception above")


# ══════════════════════════════════════════════════════════
# Case 6 — binary_search_count
# Returns dict with "index" == expected and "comparison_count" > 0
# ══════════════════════════════════════════════════════════

# Build a small pre-sorted list
sorted_ids = [
    {"id": 10, "title": "alpha"},   # index 0
    {"id": 20, "title": "beta"},    # index 1
    {"id": 30, "title": "gamma"},   # index 2
    {"id": 40, "title": "delta"},   # WAIT — "delta" < "gamma", so correct sorted order:
]
# Re-sort to correct alphabetical order for binary search to work
correctly_sorted = [
    {"id": 10, "title": "alpha"},   # 0
    {"id": 20, "title": "beta"},    # 1
    {"id": 40, "title": "delta"},   # 2
    {"id": 30, "title": "gamma"},   # 3
]

result_bc = binary_search_count(correctly_sorted, "delta", "title")

check(
    "6a. binary_search_count — 'index' equals expected position (2)",
    result_bc["index"],
    2,
)
check_true(
    "6b. binary_search_count — 'comparison_count' is int > 0",
    type(result_bc["comparison_count"]) == int and result_bc["comparison_count"] > 0,
)


# ══════════════════════════════════════════════════════════
# Case 7 — linear_search_count for an absent value
# Returns dict with "index" == -1 and "comparison_count" == len(records)
# ══════════════════════════════════════════════════════════

small_list = [
    {"title": "task one"},
    {"title": "task two"},
    {"title": "task three"},
]
result_lc = linear_search_count(small_list, "task four", "title")

check(
    "7a. linear_search_count absent value — 'index' equals -1",
    result_lc["index"],
    -1,
)
check(
    "7b. linear_search_count absent value — 'comparison_count' equals len(list) (3)",
    result_lc["comparison_count"],
    len(small_list),  # 3
)


# ══════════════════════════════════════════════════════════
# Summary
# ══════════════════════════════════════════════════════════
print("\nAll checks complete.")
