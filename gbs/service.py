"""Service time of a ship at berth, rain stoppage and cargo readiness, on an hourly grid starting at T0."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

T0 = pd.Timestamp("2018-01-01 00:00")


@dataclass(frozen=True)
class RainRule:
    """Loading stops in any hour with rain >= theta_mm, plus pre_h hours before and post_h hours after it."""

    theta_mm: float
    pre_h: int
    post_h: int


def stopped_hours(rain: np.ndarray, rule: RainRule) -> np.ndarray:
    wet = np.nan_to_num(rain) >= rule.theta_mm
    out = wet.copy()
    for s in range(1, rule.pre_h + 1):
        out[:-s] |= wet[s:]
    for s in range(1, rule.post_h + 1):
        out[s:] |= wet[:-s]
    return out


def finish_time(start_h: int, work_h: float, stopped: np.ndarray) -> int:
    """First hour at which work_h non-stopped hours have elapsed from start_h (hours past the mask are dry)."""
    need = int(np.ceil(work_h - 1e-9))
    if need <= 0:
        return start_h
    seg = ~stopped[start_h:]
    c = np.cumsum(seg)
    if c.size and c[-1] >= need:
        return start_h + int(np.searchsorted(c, need)) + 1
    done = int(c[-1]) if c.size else 0
    return start_h + seg.size + (need - done)


def union_hours(iv: pd.DataFrame, a: pd.Timestamp, b: pd.Timestamp) -> float:
    """Hours of the union of intervals iv[start, end] clipped to [a, b]."""
    s = iv["start"].clip(lower=a, upper=b).to_numpy()
    e = iv["end"].clip(lower=a, upper=b).to_numpy()
    order = np.argsort(s)
    total, cur_s, cur_e = 0.0, None, None
    for i in order:
        if e[i] <= s[i]:
            continue
        if cur_e is None or s[i] > cur_e:
            if cur_e is not None:
                total += (cur_e - cur_s) / np.timedelta64(1, "h")
            cur_s, cur_e = s[i], e[i]
        else:
            cur_e = max(cur_e, e[i])
    if cur_e is not None:
        total += (cur_e - cur_s) / np.timedelta64(1, "h")
    return float(total)


def observed_mask(iv: pd.DataFrame, t0: pd.Timestamp, n_hours: int) -> np.ndarray:
    """Hourly mask: True when any reported rain stoppage overlaps the hour [h, h+1)."""
    m = np.zeros(n_hours, bool)
    s = np.floor((iv["start"] - t0).dt.total_seconds().to_numpy() / 3600).astype(int)
    e = np.ceil((iv["end"] - t0).dt.total_seconds().to_numpy() / 3600).astype(int)
    for a, b in zip(s, e):
        m[max(a, 0):max(min(b, n_hours), 0)] = True
    return m


def ready_hour(arrival_h: np.ndarray, berthed_h: np.ndarray, k_h: float) -> np.ndarray:
    """Cargo ready k_h hours before the historical berthing, never before arrival (k_h = inf: ready on arrival)."""
    if np.isinf(k_h):
        return np.asarray(arrival_h).copy()
    return np.maximum(arrival_h, np.asarray(berthed_h) - k_h).astype(np.asarray(arrival_h).dtype)


def to_hour(ts: pd.Series, t0: pd.Timestamp = T0) -> np.ndarray:
    return np.floor((ts - t0).dt.total_seconds().to_numpy() / 3600).astype(np.int64)


def ships_table(df: pd.DataFrame, stops: pd.DataFrame, t0: pd.Timestamp = T0) -> pd.DataFrame:
    """Per ship: hour of arrival and historical berthing, berth overheads, dry working hours, tons, cargo, berth."""
    by = dict(tuple(stops.groupby("IDAtracacao")))
    empty = stops.iloc[0:0]
    op = (df["op_end"] - df["op_start"]).dt.total_seconds() / 3600
    rain = [union_hours(by.get(i, empty), a, b) for i, a, b in zip(df["IDAtracacao"], df["op_start"], df["op_end"])]
    return pd.DataFrame({
        "ship_id": df["ship_id"].to_numpy(),
        "arrival_h": to_hour(df["arrival"], t0),
        "berthed_h": to_hour(df["berthed"], t0),
        "pre_h": ((df["op_start"] - df["berthed"]).dt.total_seconds() / 3600).to_numpy(),
        "work_h": np.maximum(op.to_numpy() - np.array(rain), 1.0),
        "rain_h": np.array(rain),
        "post_h": ((df["unberthed"] - df["op_end"]).dt.total_seconds() / 3600).to_numpy(),
        "tons": df["tons"].to_numpy(),
        "cargo": df["cargo"].to_numpy(),
        "berth": df["berth"].to_numpy(),
        "year": df["year"].to_numpy(),
    })
