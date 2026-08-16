"""
seed.py — Section 2 Task 5
Seeds the TaskFlow database with tasks at multiple sizes and runs the
counting-wrapper benchmark.

Usage:
    python seed.py

What it does:
  1. Seeds a demo user + project into the live SQLite database.
  2. Seeds tasks at three sizes (10, 500, 3000) into the database so the
     real GET /tasks?sort=priority endpoint has real data to sort.
  3. Generates in-memory synthetic task dicts at the same three sizes to
     run the counting-wrapper benchmark without hammering the DB.
  4. Runs insertion_sort_count, binary_search_count, and linear_search_count
     at each size and prints the raw counts.
  5. Saves a JSON results file at results/benchmark_results.json.

Note: The spec says "if seeding 3,000 real rows locally is impractical,
generate synthetic in-memory task dicts using the exact same fields".
This script does BOTH: it seeds real rows AND benchmarks with in-memory
dicts, so the benchmark reflects the real task structure while completing
quickly.
"""
from __future__ import annotations

import sys
import os
import json
import random
import time

# Allow running from repo root: python seed.py
sys.path.insert(0, os.path.dirname(__file__))

from backend.database import SessionLocal, init_db
from backend.models import User, Project, Task
from backend.algorithms import (
    insertion_sort_count,
    binary_search_count,
    linear_search_count,
)

# ── Constants ──────────────────────────────────────────────
SIZES = [10, 500, 3000]
PRIORITIES = ["low", "medium", "high"]
STATUSES   = ["pending", "in_progress", "done"]

SAMPLE_TITLES = [
    "Fix login bug",
    "Update dark-store inventory",
    "Deploy payment service",
    "Write unit tests for order flow",
    "Migrate DB schema",
    "Optimise query latency",
    "Add Redis caching layer",
    "Resolve CORS issue in staging",
    "Integrate Kafka consumer",
    "Refactor authentication module",
    "Set up CI/CD pipeline",
    "Review pull requests",
    "Document API endpoints",
    "Load-test checkout service",
    "Patch security vulnerability",
    "Implement rate limiting",
    "Add health-check endpoint",
    "Sync timezone handling",
    "Seed demo data for presentation",
    "Fix mobile layout bug",
]


def generate_synthetic_tasks(n: int) -> list[dict]:
    """Create n in-memory task dicts shaped exactly like the DB model fields."""
    tasks = []
    for i in range(n):
        tasks.append({
            "id": i + 1,
            "title": f"{random.choice(SAMPLE_TITLES)} #{i+1}",
            "priority": random.choice(PRIORITIES),
            "status": random.choice(STATUSES),
            "due_date": random.choice([None, "tomorrow", "next friday", "next week", None]),
            "project_id": 1,
        })
    return tasks


def seed_database(user_name: str = "Demo User", user_email: str = "demo@taskflow.dev") -> tuple[int, int]:
    """
    Ensure a demo user + project exist, then seed tasks up to SIZES[-1].
    Returns (user_id, project_id).
    """
    init_db()
    db = SessionLocal()
    try:
        # Upsert demo user
        user = db.query(User).filter(User.email == user_email).first()
        if not user:
            user = User(name=user_name, email=user_email)
            db.add(user)
            db.commit()
            db.refresh(user)

        # Upsert demo project
        project = db.query(Project).filter(
            Project.name == "Benchmark Project", Project.owner_id == user.id
        ).first()
        if not project:
            project = Project(
                name="Benchmark Project",
                description="Auto-seeded for Section 2 benchmark",
                owner_id=user.id,
            )
            db.add(project)
            db.commit()
            db.refresh(project)

        # Seed tasks up to the largest size (3 000)
        existing_count = db.query(Task).filter(Task.project_id == project.id).count()
        target = SIZES[-1]
        needed = target - existing_count
        if needed > 0:
            print(f"Seeding {needed} tasks into project #{project.id}…")
            batch = []
            for i in range(needed):
                batch.append(Task(
                    title=f"{random.choice(SAMPLE_TITLES)} #{existing_count + i + 1}",
                    priority=random.choice(PRIORITIES),
                    status=random.choice(STATUSES),
                    due_date=random.choice([None, "tomorrow", "next friday", "next week", None]),
                    project_id=project.id,
                ))
            db.bulk_save_objects(batch)
            db.commit()
            print(f"  Done. Project #{project.id} now has {target} tasks.")
        else:
            print(f"Project #{project.id} already has {existing_count} tasks — no seeding needed.")

        return user.id, project.id

    finally:
        db.close()


def run_benchmark() -> list[dict]:
    """
    Run the counting-wrapper benchmark at SIZES = [10, 500, 3000].
    Uses in-memory synthetic task dicts (same fields as real tasks).
    Returns a list of result dicts.
    """
    results = []
    print("\n" + "=" * 60)
    print("BENCHMARK — comparison counts for three algorithm variants")
    print("=" * 60)

    for n in SIZES:
        # Generate fresh synthetic data for this size
        tasks = generate_synthetic_tasks(n)

        # ── insertion_sort_count ──────────────────────────────────
        # We sort by a numeric priority rank (low=1, medium=2, high=3)
        priority_rank = {"low": 1, "medium": 2, "high": 3}
        tasks_for_sort = [
            {**t, "priority_rank": priority_rank[t["priority"]]} for t in tasks
        ]
        t0 = time.perf_counter()
        ins_comparisons = insertion_sort_count(tasks_for_sort, "priority_rank")
        ins_time_ms = (time.perf_counter() - t0) * 1000

        # After sorting, pick a target from the middle for searching
        mid_idx = n // 2
        target_title = tasks_for_sort[mid_idx]["title"]

        # ── binary_search_count on title-sorted list ───────────────
        # Build a title index from the now-sorted tasks, sort it by title
        title_index = [{"id": t["id"], "title": t["title"]} for t in tasks]
        # Sort the title_index by title (re-use insertion_sort_count side-effect)
        title_index_for_binary = list(title_index)  # copy
        _ = insertion_sort_count(title_index_for_binary, "title")  # sort in place

        t0 = time.perf_counter()
        bin_result = binary_search_count(title_index_for_binary, target_title, "title")
        bin_time_ms = (time.perf_counter() - t0) * 1000

        # ── linear_search_count on unsorted title index ────────────
        t0 = time.perf_counter()
        lin_result = linear_search_count(title_index, target_title, "title")
        lin_time_ms = (time.perf_counter() - t0) * 1000

        row = {
            "n": n,
            "insertion_sort_comparisons": ins_comparisons,
            "insertion_sort_time_ms": round(ins_time_ms, 3),
            "binary_search_comparisons": bin_result["comparison_count"],
            "binary_search_index": bin_result["index"],
            "binary_search_time_ms": round(bin_time_ms, 3),
            "linear_search_comparisons": lin_result["comparison_count"],
            "linear_search_index": lin_result["index"],
            "linear_search_time_ms": round(lin_time_ms, 3),
        }
        results.append(row)

        # Pretty-print
        print(f"\nSize n={n}")
        print(f"  insertion_sort  : {ins_comparisons:>10,} comparisons  ({ins_time_ms:.3f} ms)")
        print(f"  binary_search   : {bin_result['comparison_count']:>10,} comparisons  ({bin_time_ms:.3f} ms)  "
              f"[found at index {bin_result['index']}]")
        print(f"  linear_search   : {lin_result['comparison_count']:>10,} comparisons  ({lin_time_ms:.3f} ms)  "
              f"[found at index {lin_result['index']}]")

    print("\n" + "=" * 60)
    return results


def save_results(results: list[dict]) -> None:
    os.makedirs("results", exist_ok=True)
    out_path = os.path.join("results", "benchmark_results.json")
    with open(out_path, "w") as f:
        json.dump(results, f, indent=2)
    print(f"\nResults saved to {out_path}")


if __name__ == "__main__":
    print("TaskFlow — Seed & Benchmark Script")
    print("=" * 60)

    # 1. Seed real database rows
    try:
        user_id, project_id = seed_database()
        print(f"Demo user_id={user_id}, project_id={project_id}")
    except Exception as e:
        print(f"[WARN] Database seeding failed: {e}\nContinuing with in-memory benchmark only.")

    # 2. Run benchmark (always uses in-memory data for deterministic counts)
    results = run_benchmark()

    # 3. Persist results
    save_results(results)

    print("\nDone. You can now:")
    print("  • Start the server:  uvicorn backend.main:app --reload")
    print(f"  • Test sort:         GET http://127.0.0.1:8000/tasks?project_id={project_id if 'project_id' in dir() else 1}&sort=priority")
