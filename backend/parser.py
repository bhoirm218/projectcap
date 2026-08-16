"""
parser.py — Section 3: deterministic mock AI quick-add parser.

Implements the exact algorithm specified in the assignment brief so that
any two correct implementations produce identical output for the same input.

Public API
----------
    parse_task_description(description: str) -> dict
        Returns {"title": str, "priority": str, "due_date_hint": str | None}

No network calls, no API keys — runs entirely offline.
"""

from __future__ import annotations

import re


# ── Keyword groups ─────────────────────────────────────────────────────────

# Group (i): high-priority keywords  (checked first — wins over group ii)
_HIGH_KEYWORDS: list[str] = ["urgent", "asap"]

# Group (ii): low-priority keywords
_LOW_KEYWORDS: list[str] = ["whenever", "low priority"]

# Date phrases — checked in the exact order the spec mandates
_DATE_PHRASES: list[str] = [
    "today",
    "tomorrow",
    "next week",
    # "next <weekday>" — each matched as one two-word phrase (mon→sun order)
    "next monday",
    "next tuesday",
    "next wednesday",
    "next thursday",
    "next friday",
    "next saturday",
    "next sunday",
    # bare weekday names — only reached if no "next <weekday>" matched
    "monday",
    "tuesday",
    "wednesday",
    "thursday",
    "friday",
    "saturday",
    "sunday",
]

# All group (i) + group (ii) keywords that must be stripped from the title.
# Order matters for the regex: longer phrases ("low priority") before shorter
# sub-words ("low") to avoid partial matches.
_ALL_STRIP_KEYWORDS: list[str] = sorted(
    _HIGH_KEYWORDS + _LOW_KEYWORDS,
    key=len,
    reverse=True,  # longest first
)


def _make_strip_pattern(keywords: list[str]) -> re.Pattern:
    """Build a case-insensitive regex that matches any of *keywords* as whole
    words / phrases within a string."""
    escaped = [re.escape(kw) for kw in keywords]
    # Use word-boundary anchors so "urgent" doesn't match inside "urgently"
    return re.compile(
        r"(?<!\w)(" + "|".join(escaped) + r")(?!\w)",
        re.IGNORECASE,
    )


_STRIP_RE = _make_strip_pattern(_ALL_STRIP_KEYWORDS)


# ── Main parser ────────────────────────────────────────────────────────────

def parse_task_description(description: str) -> dict:
    """Parse a free-text task description into structured fields.

    Algorithm (matches the spec exactly):

    a) Build a lower-cased working copy for keyword matching; keep the
       original-cased description untouched for the title step (d).

    b) Priority — checked in order; first match wins:
       (i)  contains "urgent" or "asap"        → "high"
       (ii) contains "whenever" or "low priority" → "low"
       (iii) neither                             → "medium" (default)
       If both groups match, group (i) wins.

    c) Due-date hint — first match from _DATE_PHRASES wins.
       Matched phrase stored as lower-case text; None if nothing matches.

    d) Title — start from original-cased description; remove every
       occurrence of every group-(i)/(ii) keyword AND every occurrence of
       the matched date phrase (if any); strip leading/trailing whitespace.
       If the result is empty/whitespace-only → "Untitled task".

    Args:
        description: Raw free-text from the user.

    Returns:
        {
            "title":         str,        # never empty
            "priority":      str,        # "low" | "medium" | "high"
            "due_date_hint": str | None, # matched phrase or None
        }
    """
    # ── (a) lower-cased working copy ─────────────────────────────────────
    lower = description.lower()

    # ── (b) priority ──────────────────────────────────────────────────────
    has_high = any(re.search(r"(?<!\w)" + re.escape(kw) + r"(?!\w)", lower)
                   for kw in _HIGH_KEYWORDS)
    has_low  = any(re.search(r"(?<!\w)" + re.escape(kw) + r"(?!\w)", lower)
                   for kw in _LOW_KEYWORDS)

    if has_high:
        priority = "high"
    elif has_low:
        priority = "low"
    else:
        priority = "medium"

    # ── (c) due-date hint ─────────────────────────────────────────────────
    due_date_hint: str | None = None
    matched_date_phrase: str | None = None

    for phrase in _DATE_PHRASES:
        # Match the phrase as a whole unit (word-boundary on each side)
        pattern = r"(?<!\w)" + re.escape(phrase) + r"(?!\w)"
        if re.search(pattern, lower, re.IGNORECASE):
            due_date_hint = phrase          # already lower-case
            matched_date_phrase = phrase
            break

    # ── (d) title ─────────────────────────────────────────────────────────
    title_work = description  # work on original-cased string

    # Remove every occurrence of every group-(i)/(ii) keyword (title-stripping
    # note: not limited to the single keyword that decided priority — remove all)
    title_work = _STRIP_RE.sub("", title_work)

    # Remove every occurrence of the matched date phrase (case-insensitive)
    if matched_date_phrase:
        date_re = re.compile(
            r"(?<!\w)" + re.escape(matched_date_phrase) + r"(?!\w)",
            re.IGNORECASE,
        )
        title_work = date_re.sub("", title_work)

    title = title_work.strip()
    if not title:
        title = "Untitled task"

    return {
        "title":         title,
        "priority":      priority,
        "due_date_hint": due_date_hint,
    }


# ── Prompt structure (role-based, for documentation / optional LLM path) ──

def build_prompt_messages(description: str) -> list[dict]:
    """Return a role-based prompt structure as used by LLM APIs.

    The system message defines the parsing contract; the user message
    carries the free-text input.  This structure is used when an optional
    real-LLM path is enabled via USE_REAL_LLM env var.  The mock parser
    above implements the same contract deterministically.

    Prompting technique: zero-shot — the system message specifies the task
    and the exact output schema without worked examples, keeping token usage
    minimal while relying on the structured instructions for reliability.
    """
    system_msg = (
        "You are a task-parsing assistant. "
        "Given a free-text task description, extract three fields and return "
        "ONLY valid JSON with no extra keys:\n"
        '  "title":         the description with priority/date keywords removed and trimmed\n'
        '  "priority":      exactly one of "low", "medium", "high"\n'
        '  "due_date_hint": a date phrase found in the text, or null\n\n'
        "Priority rules (first match wins):\n"
        '  "urgent" or "asap" present → "high"\n'
        '  "whenever" or "low priority" present → "low"\n'
        '  otherwise → "medium"\n\n'
        "Due-date hint: extract the first match from: today, tomorrow, next week, "
        "next monday–sunday, monday–sunday.  If none match, use null."
    )
    user_msg = description
    return [
        {"role": "system", "content": system_msg},
        {"role": "user",   "content": user_msg},
    ]
