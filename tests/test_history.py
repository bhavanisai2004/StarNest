"""Unit tests for StarNest bounded in-memory MissionHistory service (M04)."""

import threading
from concurrent.futures import ThreadPoolExecutor

from app.services.history import MissionHistory


# TH-01 — Empty history
def test_newly_initialized_history_is_empty() -> None:
    """Newly initialized MissionHistory returns an empty list."""
    history = MissionHistory()
    assert history.get_recent() == []


# TH-02 — Single mission
def test_single_mission_recorded() -> None:
    """Adding one mission stores and returns it."""
    history = MissionHistory()
    history.add("Mission 1")
    assert history.get_recent() == ["Mission 1"]


# TH-03 — Five missions
def test_five_missions_retained_newest_first() -> None:
    """Adding five missions retains all five ordered newest first."""
    history = MissionHistory()
    for i in range(1, 6):
        history.add(f"Mission {i}")

    assert history.get_recent() == [
        "Mission 5",
        "Mission 4",
        "Mission 3",
        "Mission 2",
        "Mission 1",
    ]


# TH-04 & TH-05 — Maximum retention & newest-first eviction
def test_sixth_and_seventh_missions_evict_oldest_entries() -> None:
    """History enforces max 5 entries and evicts oldest missions first."""
    history = MissionHistory()
    for i in range(1, 8):
        history.add(f"Mission {i}")

    recent = history.get_recent()
    assert len(recent) == 5
    assert recent == [
        "Mission 7",
        "Mission 6",
        "Mission 5",
        "Mission 4",
        "Mission 3",
    ]


# TH-10 — Snapshot safety
def test_modifying_returned_snapshot_does_not_mutate_history() -> None:
    """Mutating the list returned by get_recent() leaves internal storage untouched."""
    history = MissionHistory()
    history.add("Mission A")
    history.add("Mission B")

    snapshot = history.get_recent()
    snapshot.append("Tampered")
    snapshot.pop(0)
    snapshot.clear()

    assert history.get_recent() == ["Mission B", "Mission A"]


# TH-13 — Repeated mission descriptions
def test_repeated_mission_descriptions_are_preserved() -> None:
    """Identical successful mission strings are recorded as distinct history entries."""
    history = MissionHistory()
    history.add("Identical brief")
    history.add("Identical brief")
    history.add("Different brief")

    assert history.get_recent() == [
        "Different brief",
        "Identical brief",
        "Identical brief",
    ]


# TH-12 — Concurrent history operations
def test_concurrent_adds_and_reads_do_not_corrupt_history() -> None:
    """Concurrent writes and snapshot reads never exceed capacity or lose integrity."""
    history = MissionHistory()
    worker_count = 12
    barrier = threading.Barrier(worker_count)

    def _worker(idx: int) -> list[str]:
        barrier.wait()
        history.add(f"Concurrent mission {idx}")
        return history.get_recent()

    with ThreadPoolExecutor(max_workers=worker_count) as pool:
        snapshots = list(pool.map(_worker, range(worker_count)))

    for snap in snapshots:
        assert 1 <= len(snap) <= 5

    final_recent = history.get_recent()
    assert len(final_recent) == 5
    assert len(set(final_recent)) == 5
    assert all(entry.startswith("Concurrent mission ") for entry in final_recent)
