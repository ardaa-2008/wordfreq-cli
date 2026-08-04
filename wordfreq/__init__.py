"""Count word frequencies in text files and keep past runs in sqlite."""

from .counter import count_files, count_text, rank, summarize
from .store import RunStore

__all__ = ["RunStore", "count_files", "count_text", "rank", "summarize"]
__version__ = "0.1.0"
