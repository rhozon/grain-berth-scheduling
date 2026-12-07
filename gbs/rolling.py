"""Rolling-horizon berthing plan: every step_h hours a time-indexed MILP orders the queue over the next horizon_h hours.

Slots of slot_h hours. x[j, s] = 1 if ship j starts in slot s. Each slot holds at most the number of berths free then.
Scheduling a ship in slot s earns H - s*slot_h (earlier is better), so short ships pack first unless rain in the
forecast makes them long; a tiny bonus by age breaks ties toward first come. Between solves the plan's order is kept;
the simulator never leaves a berth idle while a ship waits, so the plan only sets priorities.
"""
from __future__ import annotations

from typing import Literal

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp
from scipy.sparse import coo_matrix

from .sim import Fleet, occupancy_end

Mode = Literal["none", "noisy", "perfect"]


def forecast(stopped: np.ndarray, t: int, horizon_h: int, mode: Mode, rng: np.random.Generator, p: float = 0.2) -> np.ndarray:
    truth = np.zeros(horizon_h, bool)
    seg = stopped[t:t + horizon_h]
    truth[:len(seg)] = seg
    if mode == "none":
        return np.zeros(horizon_h, bool)
    if mode == "perfect":
        return truth
    out = truth.copy()
    for b in range(0, horizon_h, 6):
        if rng.random() < p:
            out[b:b + 6] = ~out[b:b + 6]
    return out


def durations(fleet: Fleet, ids: np.ndarray, t: int, fc: np.ndarray, slot_h: int, n_slots: int) -> np.ndarray:
    """Hours at berth for each ship if it starts at slot s, with fc as the rain mask from hour t on."""
    d = np.zeros((len(ids), n_slots), dtype=np.int64)
    for a, j in enumerate(ids):
        for s in range(n_slots):
            st = s * slot_h
            d[a, s] = occupancy_end(st, j, fleet, fc) - st
    return d


def solve(fleet: Fleet, ids: np.ndarray, entry: np.ndarray, t: int, fc: np.ndarray, cap_free: np.ndarray,
          slot_h: int, deadline: np.ndarray | None = None) -> list[int]:
    """Ships in ids ordered by planned start (unplanned ones last, oldest first)."""
    S = len(cap_free)
    H = S * slot_h
    d = durations(fleet, ids, t, fc, slot_h, S)
    L = np.ceil(d / slot_h).astype(int)
    var, cost, rows, cols = [], [], [], []
    for a, j in enumerate(ids):
        for s in range(S):
            if t + s * slot_h < entry[j]:
                continue
            k = len(var)
            var.append((a, s))
            c = -(H - s * slot_h) - 1e-3 * (t - fleet.arrival_h[j])
            if deadline is not None and t + s * slot_h > deadline[j]:
                c += 10.0 * (t + s * slot_h - deadline[j])
            cost.append(c)
            for u in range(s, min(S, s + L[a, s])):
                rows.append(u)
                cols.append(k)
    if not var:
        return [int(j) for j in ids[np.argsort(fleet.arrival_h[ids], kind="stable")]]
    n = len(var)
    A_cap = coo_matrix((np.ones(len(rows)), (rows, cols)), shape=(S, n))
    one_r = [a for a, _ in var]
    A_one = coo_matrix((np.ones(n), (one_r, np.arange(n))), shape=(len(ids), n))
    res = milp(c=np.array(cost), integrality=np.ones(n),
               bounds=Bounds(0, 1),
               constraints=[LinearConstraint(A_cap, -np.inf, cap_free), LinearConstraint(A_one, -np.inf, 1)],
               options={"time_limit": 30})
    planned = {}
    if res.x is not None:
        for k in np.flatnonzero(res.x > 0.5):
            a, s = var[k]
            planned[int(ids[a])] = s
    rest = [int(j) for j in ids[np.argsort(fleet.arrival_h[ids], kind="stable")] if int(j) not in planned]
    return sorted(planned, key=lambda j: (planned[j], fleet.arrival_h[j])) + rest


class rolling_policy:
    """Policy object for sim.simulate; mode sets the rain forecast, lookahead_arrivals lets it plan ships not yet arrived."""

    def __init__(self, horizon_h: int = 168, step_h: int = 24, mode: Mode = "none", slot_h: int = 6,
                 p: float = 0.2, lookahead_arrivals: bool = False, seed: int = 0):
        self.H, self.step, self.mode, self.slot, self.p = horizon_h, step_h, mode, slot_h, p
        self.ahead = lookahead_arrivals
        self.rng = np.random.default_rng(seed)
        self.last, self.plan = None, []
        self.stopped = None
        self.state = None

    def observe(self, t: int, free_at: np.ndarray, active_to: np.ndarray, stopped: np.ndarray,
                entry: np.ndarray, deadline: np.ndarray | None, waiting: np.ndarray) -> None:
        self.state = (t, free_at, active_to, stopped, entry, deadline, waiting)

    def __call__(self, t: int, queue: np.ndarray, fleet: Fleet) -> int:
        _, free_at, active_to, stopped, entry, deadline, waiting = self.state
        qs = set(int(i) for i in queue)
        if self.last is None or t >= self.last + self.step or not any(j in qs for j in self.plan):
            S = self.H // self.slot
            starts = t + np.arange(S) * self.slot
            cap = np.array([np.sum((free_at <= s0) & (s0 < active_to)) for s0 in starts], dtype=float)
            cap[0] = max(cap[0], 1.0)
            ids = np.array(sorted(set(np.flatnonzero(waiting)) | qs)) if self.ahead else np.array(sorted(qs))
            if self.ahead:
                ids = ids[entry[ids] < t + self.H]
            fc = forecast(stopped, t, self.H + 24 * 30, self.mode, self.rng, self.p)
            self.plan = solve(fleet, ids, entry, t, fc, cap, self.slot, deadline)
            self.last = t
        for j in self.plan:
            if j in qs:
                return j
        return int(queue[0])


def ceiling_policy(horizon_h: int = 720, step_h: int = 168, slot_h: int = 12) -> rolling_policy:
    """Approximate ceiling: perfect rain and arrivals known horizon_h ahead."""
    return rolling_policy(horizon_h=horizon_h, step_h=step_h, mode="perfect", slot_h=slot_h, lookahead_arrivals=True)
