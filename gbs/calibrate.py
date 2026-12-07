"""Calibration of the rain stoppage rule on reported stoppages, and comparison of simulated with observed waits."""
from __future__ import annotations

import itertools

import numpy as np
from scipy.stats import ks_2samp

from .service import RainRule, stopped_hours

THETA = (0.2, 0.5, 1.0, 2.0, 4.0)
BUF = (0, 1, 2, 3)
HARVEST = (3, 4, 5, 6, 7)


def fit_rain_rule(rain: np.ndarray, starts: np.ndarray, ends: np.ndarray, obs_rain_h: np.ndarray) -> tuple[RainRule, float]:
    """Rule on the grid minimising the mean squared error of rain-stopped hours per ship over its operation window."""
    best, best_err = None, np.inf
    for th, pre, post in itertools.product(THETA, BUF, BUF):
        rule = RainRule(th, pre, post)
        c = np.concatenate([[0], np.cumsum(stopped_hours(rain, rule))])
        pred = c[np.clip(ends, 0, len(rain))] - c[np.clip(starts, 0, len(rain))]
        err = float(np.mean((pred - obs_rain_h) ** 2))
        if err < best_err - 1e-12:
            best, best_err = rule, err
    return best, best_err


def _stats(sim_d: np.ndarray, obs_d: np.ndarray) -> dict:
    return {"obs_mean_d": float(np.mean(obs_d)), "sim_mean_d": float(np.mean(sim_d)),
            "obs_p50_d": float(np.median(obs_d)), "sim_p50_d": float(np.median(sim_d)),
            "obs_p90_d": float(np.quantile(obs_d, 0.9)), "sim_p90_d": float(np.quantile(sim_d, 0.9)),
            "ks": float(ks_2samp(sim_d, obs_d).statistic), "n": int(len(obs_d))}


def compare_waits(sim_wait_h: np.ndarray, obs_wait_h: np.ndarray, month: np.ndarray) -> dict:
    """Observed against simulated waits (days) by season: harvest = March to July, off = the rest."""
    h = np.isin(month, HARVEST)
    s, o = np.asarray(sim_wait_h) / 24, np.asarray(obs_wait_h) / 24
    return {"harvest": _stats(s[h], o[h]), "off": _stats(s[~h], o[~h]), "all": _stats(s, o)}


def historical(berthed_h: np.ndarray):
    """Policy that serves the queued ship with the earliest historical berthing (to check the service model alone)."""
    def pick(t, queue, fleet):
        return int(queue[np.argmin(berthed_h[queue])])
    return pick
