"""Event simulation of the anchorage queue and the corridor berths on an hourly grid.

A ship joins the queue when it has arrived and its cargo is ready. Whenever a berth is free and the queue is not
empty, the policy picks the next ship. Berth occupancy is pre_h, then work_h dry hours stretched by the rain mask,
then post_h. With a cap, a ship whose wait would pass its first-come-first-served wait plus cap_h is served first.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable

import numpy as np

from .service import finish_time


@dataclass
class Fleet:
    arrival_h: np.ndarray
    ready_h: np.ndarray
    pre_h: np.ndarray
    work_h: np.ndarray
    post_h: np.ndarray
    tons: np.ndarray

    def __len__(self) -> int:
        return len(self.arrival_h)


@dataclass
class Berth:
    name: str
    active_from_h: int = 0
    active_to_h: int = 10**9


@dataclass
class SimResult:
    wait_h: np.ndarray
    berthed_h: np.ndarray
    done_h: np.ndarray
    berth: np.ndarray
    cap_violations: int = 0
    cap_breached_by_readiness: int = 0
    cap_violated: np.ndarray | None = None
    late_ready: np.ndarray | None = None
    order: list = field(default_factory=list)


Policy = Callable[[int, np.ndarray, Fleet], int]


def fcfs(t: int, queue: np.ndarray, fleet: Fleet) -> int:
    return int(queue[0])


def occupancy_end(start: int, i: int, fleet: Fleet, stopped: np.ndarray) -> int:
    w0 = int(np.ceil(start + fleet.pre_h[i] - 1e-9))
    w1 = finish_time(w0, fleet.work_h[i], stopped)
    return int(np.ceil(w1 + fleet.post_h[i] - 1e-9))


def simulate(fleet: Fleet, berths: list[Berth], stopped: np.ndarray, policy: Policy,
             fcfs_wait: np.ndarray | None = None, cap_h: float | None = None) -> SimResult:
    n = len(fleet)
    entry = np.maximum(fleet.arrival_h, fleet.ready_h).astype(np.int64)
    order_in = np.lexsort((np.arange(n), fleet.arrival_h, entry))
    deadline = None
    if cap_h is not None and fcfs_wait is not None:
        deadline = fleet.arrival_h + np.asarray(fcfs_wait) + cap_h
    free_at = np.array([b.active_from_h for b in berths], dtype=np.int64)
    active_to = np.array([b.active_to_h for b in berths], dtype=np.int64)
    berthed = np.full(n, -1, dtype=np.int64)
    done = np.full(n, -1, dtype=np.int64)
    where = np.full(n, -1, dtype=np.int64)
    queue: list[int] = []
    nxt, served, t, seq = 0, 0, 0, []
    while served < n:
        while nxt < n and entry[order_in[nxt]] <= t:
            queue.append(int(order_in[nxt]))
            nxt += 1
        free = [b for b in range(len(berths)) if free_at[b] <= t < active_to[b]]
        while free and queue:
            q = np.array(sorted(queue, key=lambda i: (fleet.arrival_h[i], i)))
            pressed = q[deadline[q] <= t] if deadline is not None else q[:0]
            if not pressed.size and hasattr(policy, "observe"):
                policy.observe(t, free_at, active_to, stopped, entry, deadline, berthed < 0)
            i = int(pressed[np.argmin(deadline[pressed])]) if pressed.size else int(policy(t, q, fleet))
            queue.remove(i)
            b = free.pop(0)
            berthed[i], where[i] = t, b
            done[i] = occupancy_end(t, i, fleet, stopped)
            free_at[b] = done[i]
            served += 1
            seq.append(i)
        cand = [free_at[b] for b in range(len(berths)) if free_at[b] > t and free_at[b] < active_to[b]]
        if nxt < n:
            cand.append(entry[order_in[nxt]])
        if not cand:
            if queue:
                raise RuntimeError("ships left in queue with no berth ever free")
            break
        t = int(min(cand))
    wait = berthed - fleet.arrival_h
    res = SimResult(wait_h=wait, berthed_h=berthed, done_h=done, berth=where, order=seq)
    if deadline is not None:
        res.late_ready = fleet.ready_h > deadline
        res.cap_violated = berthed > np.maximum(deadline, fleet.ready_h)
        res.cap_breached_by_readiness = int(res.late_ready.sum())
        res.cap_violations = int(res.cap_violated.sum())
    return res
