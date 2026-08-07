"""Tokenising and ranking helpers used by the CLI and the tests."""

from __future__ import annotations

import re
from collections import Counter
from pathlib import Path
from typing import Iterable, Sequence

WORD_RE = re.compile(r"[a-z0-9]+(?:'[a-z]+)?")


def normalize(text: str) -> str:
    """Fold a chunk of text to lowercase before tokenising."""
    return text.lower()


def iter_words(text: str) -> Iterable[str]:
    """Yield lowercase tokens, keeping inner apostrophes like don't."""
    for match in WORD_RE.finditer(normalize(text)):
        yield match.group(0)


def count_text(text: str) -> Counter:
    """Count the tokens in a single string."""
    return Counter(iter_words(text))


def count_files(paths: Sequence[Path]) -> Counter:
    """Count the tokens across several files, merged into one Counter."""
    totals: Counter = Counter()
    for path in paths:
        if not path.is_file():
            raise FileNotFoundError(f"not a readable file: {path}")
        totals.update(count_text(path.read_text(encoding="utf-8", errors="replace")))
    return totals


def rank(counts: Counter, top: int = 20) -> list[tuple[str, int]]:
    """Sort by count descending, then by word ascending so ties are stable."""
    if top < 0:
        raise ValueError("top must be zero or greater")
    ordered = sorted(counts.items(), key=lambda item: (-item[1], item[0]))
    return ordered[:top]


def summarize(counts: Counter) -> dict:
    """Return unique/total/average figures for a Counter."""
    total = sum(counts.values())
    average = round(total / len(counts), 2) if counts else 0.0
    return {"unique": len(counts), "total": total, "average": average}
