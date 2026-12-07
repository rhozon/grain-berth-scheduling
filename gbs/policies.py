"""Dispatch rules: each picks one ship from the queue (ties go to the earlier arrival)."""
from __future__ import annotations

import numpy as np

from .sim import Fleet, fcfs


def _pick(queue: np.ndarray, key: np.ndarray, fleet: Fleet) -> int:
    order = np.lexsort((queue, fleet.arrival_h[queue], key))
    return int(queue[order[0]])


def spt(t: int, queue: np.ndarray, fleet: Fleet) -> int:
    """Shortest predicted time at berth first (berthing, dry loading hours, unberthing)."""
    return _pick(queue, (fleet.pre_h + fleet.work_h + fleet.post_h)[queue], fleet)


def max_tons(t: int, queue: np.ndarray, fleet: Fleet) -> int:
    """Largest cargo first."""
    return _pick(queue, -fleet.tons[queue], fleet)


def ready_first(t: int, queue: np.ndarray, fleet: Fleet) -> int:
    """Ship whose cargo has been ready longest first."""
    return _pick(queue, fleet.ready_h[queue], fleet)


RULES = {"fcfs": fcfs, "spt": spt, "max_tons": max_tons, "ready_first": ready_first}
