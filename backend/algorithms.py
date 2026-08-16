"""
algorithms.py — Section 2: hand-rolled sorting and searching algorithms.

Public API
----------
Core algorithms (used by endpoints — no side returns):
    insertion_sort(records, key)               → None (mutates in place)
    binary_search(sorted_records, target, key) → int  (index or -1)
    linear_search(records, target, key)        → int  (index or -1)

Counting wrappers (used by benchmark / check_algorithms.py):
    insertion_sort_count(records, key)               → int
    binary_search_count(sorted_records, target, key) → {"index": int, "comparison_count": int}
    linear_search_count(records, target, key)        → {"index": int, "comparison_count": int}

Complexity summary
------------------
insertion_sort  : best O(n)  — already sorted; worst O(n²) — reverse sorted
binary_search   : best O(1)  — mid is target;  worst O(log n)
linear_search   : best O(1)  — first element;  worst O(n)
"""

from __future__ import annotations

from typing import Any


# ============================================================
# Core algorithms
# ============================================================

def insertion_sort(records: list[dict], key: str) -> None:
    """Sort *records* in place by records[i][key] using insertion sort.

    Follows the standard structure: start from index 1, pick each element
    as the 'current' value, shift larger elements one position to the right,
    then insert the current value at the correct position.

    Does not return anything — a bare return (or no return) is correct.

    Args:
        records: List of dicts to sort in place.
        key:     The dict key whose value determines sort order.
    """
    n = len(records)
    for i in range(1, n):
        current = records[i]
        current_val = current[key]
        j = i - 1
        while j >= 0 and records[j][key] > current_val:
            records[j + 1] = records[j]
            j -= 1
        records[j + 1] = current


def binary_search(sorted_records: list[dict], target_value: Any, key: str) -> int:
    """Return the index of the record whose records[i][key] == target_value.

    Assumes *sorted_records* is already sorted in ascending order by *key*
    (e.g. as produced by insertion_sort).

    Args:
        sorted_records: List of dicts sorted ascending by *key*.
        target_value:   Value to search for.
        key:            The dict key to compare against.

    Returns:
        Index of the matching record, or -1 if not found.
    """
    low = 0
    high = len(sorted_records) - 1

    while low <= high:
        mid = (low + high) // 2
        mid_val = sorted_records[mid][key]

        if mid_val == target_value:
            return mid
        elif mid_val < target_value:
            low = mid + 1
        else:
            high = mid - 1

    return -1


def linear_search(records: list[dict], target_value: Any, key: str) -> int:
    """Scan every record in order; return the index of the first match.

    Args:
        records:      List of dicts (need not be sorted).
        target_value: Value to search for.
        key:          The dict key to compare against.

    Returns:
        Index of the first matching record, or -1 if not found.
    """
    for i, record in enumerate(records):
        if record[key] == target_value:
            return i
    return -1


# ============================================================
# Counting wrappers
# ============================================================

def insertion_sort_count(records: list[dict], key: str) -> int:
    """Identical logic to insertion_sort; also counts comparisons.

    Sorts *records* in place (same side-effect as insertion_sort) and
    returns the total number of element comparisons performed.

    Args:
        records: List of dicts to sort in place.
        key:     The dict key whose value determines sort order.

    Returns:
        Total number of key comparisons made during the sort.
    """
    comparisons = 0
    n = len(records)
    for i in range(1, n):
        current = records[i]
        current_val = current[key]
        j = i - 1
        while j >= 0:
            comparisons += 1           # each while-condition test is a comparison
            if records[j][key] > current_val:
                records[j + 1] = records[j]
                j -= 1
            else:
                break
        records[j + 1] = current
    return comparisons


def binary_search_count(
    sorted_records: list[dict],
    target_value: Any,
    key: str,
) -> dict:
    """Identical logic to binary_search; also counts comparisons.

    Args:
        sorted_records: List of dicts sorted ascending by *key*.
        target_value:   Value to search for.
        key:            The dict key to compare against.

    Returns:
        {"index": <int>, "comparison_count": <int>}
        index is the position of the match or -1 if not found.
    """
    low = 0
    high = len(sorted_records) - 1
    comparisons = 0

    while low <= high:
        mid = (low + high) // 2
        mid_val = sorted_records[mid][key]
        comparisons += 1               # equality test

        if mid_val == target_value:
            return {"index": mid, "comparison_count": comparisons}
        elif mid_val < target_value:
            comparisons += 1           # less-than test
            low = mid + 1
        else:
            comparisons += 1           # greater-than branch (implicit)
            high = mid - 1

    return {"index": -1, "comparison_count": comparisons}


def linear_search_count(
    records: list[dict],
    target_value: Any,
    key: str,
) -> dict:
    """Identical logic to linear_search; also counts comparisons.

    Args:
        records:      List of dicts (need not be sorted).
        target_value: Value to search for.
        key:          The dict key to compare against.

    Returns:
        {"index": <int>, "comparison_count": <int>}
        index is the position of the first match or -1 if not found.
        comparison_count equals len(records) when the target is absent.
    """
    comparisons = 0
    for i, record in enumerate(records):
        comparisons += 1               # each equality test
        if record[key] == target_value:
            return {"index": i, "comparison_count": comparisons}
    return {"index": -1, "comparison_count": comparisons}
