"""Q-learning agent that picks which dispatch rule to apply at each berthing decision.

State: queue length bucket {0, 1-3, 4-8, 9-15, 16+} x rain stoppage forecast in the next 24 h {no, yes}
x season {off, harvest}. Action: one of the rules in ACTIONS. Reward at a decision: minus the ship-hours spent
waiting since the previous decision. Trained on fit years only.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .policies import RULES
from .service import T0
from .sim import Berth, Fleet, simulate

ACTIONS = ("fcfs", "spt", "max_tons", "ready_first")
BUCKETS = (1, 4, 9, 16)
HARVEST = (3, 4, 5, 6, 7)


class QSelector:
    def __init__(self, alpha: float = 0.1, gamma: float = 0.95, eps0: float = 1.0, decay: float = 0.93, seed: int = 0):
        self.alpha, self.gamma, self.eps0, self.decay = alpha, gamma, eps0, decay
        self.Q = np.zeros((len(BUCKETS) + 1) * 2 * 2 * 1, dtype=float).reshape(-1, 1).repeat(len(ACTIONS), axis=1)
        self.visits = np.zeros(self.Q.shape[0], dtype=int)
        self.rng = np.random.default_rng(seed)
        self.eps = eps0

    def state_index(self, n_queue: int, wet: bool, season: int) -> int:
        b = int(np.searchsorted(BUCKETS, n_queue, side="right"))
        return b + (len(BUCKETS) + 1) * (int(wet) + 2 * int(season))

    def update(self, s: int, a: int, r: float, s2: int) -> None:
        self.Q[s, a] += self.alpha * (r + self.gamma * self.Q[s2].max() - self.Q[s, a])

    def act(self, s: int, explore: bool) -> int:
        if explore and self.rng.random() < self.eps:
            return int(self.rng.integers(len(ACTIONS)))
        q = self.Q[s]
        return int(self.rng.choice(np.flatnonzero(q == q.max()))) if explore else int(np.argmax(q))


class _Agent:
    def __init__(self, sel: QSelector, learn: bool):
        self.sel, self.learn = sel, learn
        self.prev = None
        self.stopped = None

    def observe(self, t, free_at, active_to, stopped, entry, deadline, waiting):
        self.stopped = stopped
        self.waiting_now = int(np.sum(waiting & (entry <= t)))

    def __call__(self, t: int, queue: np.ndarray, fleet: Fleet) -> int:
        wet = bool(self.stopped[t:t + 24].any()) if self.stopped is not None else False
        month = (T0 + pd.Timedelta(hours=int(t))).month
        s = self.sel.state_index(len(queue), wet, int(month in HARVEST))
        self.sel.visits[s] += 1
        if self.learn and self.prev is not None:
            ps, pa, pt, pn = self.prev
            self.sel.update(ps, pa, -float((t - pt) * pn) / 1000.0, s)
        a = self.sel.act(s, explore=self.learn)
        self.prev = (s, a, t, len(queue))
        return RULES[ACTIONS[a]](t, queue, fleet)


def train(sel: QSelector, fleets: list[Fleet], berths: list[Berth], stopped: np.ndarray, episodes: int = 60) -> QSelector:
    for ep in range(episodes):
        sel.eps = sel.eps0 * sel.decay ** ep
        for f in fleets:
            simulate(f, berths, stopped, _Agent(sel, learn=True))
    return sel


def as_policy(sel: QSelector) -> _Agent:
    return _Agent(sel, learn=False)
