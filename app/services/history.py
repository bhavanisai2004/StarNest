"""Thread-safe, bounded in-memory mission history storage."""

import threading
from collections import deque

MAX_HISTORY_ITEMS: int = 5


class MissionHistory:
    """Process-local in-memory store retaining up to the last five mission briefs.

    Intended for single-worker assessment execution; stored descriptions are not
    shared across separate worker processes and do not persist across server restarts.
    """

    def __init__(self) -> None:
        self._items: deque[str] = deque(maxlen=MAX_HISTORY_ITEMS)
        self._lock = threading.Lock()

    def add(self, mission_brief: str) -> None:
        """Record a successfully generated mission description, evicting the oldest if full."""
        with self._lock:
            self._items.append(mission_brief)

    def get_recent(self) -> list[str]:
        """Return an independent snapshot of up to five recent briefs, newest first."""
        with self._lock:
            return list(reversed(self._items))
