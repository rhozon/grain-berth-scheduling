"""Experiments: every rule against first come first served, the value of rain information, and scenarios.

E1  all rules x readiness k x cap on/off, on the whole 2018-2024 queue; metrics on test years 2022-2024 and on all years.
E2  value of rain information: rolling plan with no forecast, a noisy forecast (6 h blocks flipped with prob. p) and
    the true stop mask.
E3  scenarios: every year gets the rain of the driest or the wettest year, one more berth, loading 10% faster.
E4  ship-days saved times a range of daily ship costs, labelled as a scenario.
"""
from __future__ import annotations

import json
import time
from pathlib import Path

import numpy as np
import pandas as pd

from . import cli, policies, rl, rolling
from . import service as sv
from . import sim

CAP_H = 72.0
MAIN_K = (np.inf, 7)
P_NOISE = (0.1, 0.2, 0.3)
SEEDS = (0, 1, 2)
USD_PER_SHIP_DAY = (10_000, 25_000)
MIN_ROOM_H = 1.2  # below 0.05 d of room between first come and ceiling, a share is noise


def _d(x) -> float:
    return float(x) / 24.0


def _count(flags: np.ndarray | None, s: np.ndarray) -> int:
    return 0 if flags is None else int(np.asarray(flags, bool)[s].sum())


def metrics(res: sim.SimResult, fcfs: sim.SimResult, ceiling: sim.SimResult | None = None,
            sel: np.ndarray | None = None) -> dict:
    s = np.ones(len(res.wait_h), bool) if sel is None else np.asarray(sel, bool)
    w, f = res.wait_h[s].astype(float), fcfs.wait_h[s].astype(float)
    worse = w - f
    hit = worse > 0
    out = {"n": int(s.sum()), "mean_wait_d": _d(w.mean()), "p90_wait_d": _d(np.percentile(w, 90)),
           "max_wait_d": _d(w.max()), "ship_days": _d(w.sum()), "gain_vs_fcfs_d": _d(f.mean() - w.mean()),
           "ship_days_saved": _d(f.sum() - w.sum()),
           "n_worse_than_fcfs": int(hit.sum()), "mean_worsening_d": _d(worse[hit].mean()) if hit.any() else 0.0,
           "share_of_ceiling_gain": None,
           "cap_violations": _count(res.cap_violated, s), "cap_breached_by_readiness": _count(res.late_ready, s)}
    if ceiling is not None:
        room = f.mean() - ceiling.wait_h[s].astype(float).mean()
        out["share_of_ceiling_gain"] = float((f.mean() - w.mean()) / room) if room > MIN_ROOM_H else None
    return out


def swap_rain(mm: np.ndarray, year_starts: list[int], source: int) -> np.ndarray:
    """Every year gets the hourly rain of year number `source` (repeated or cut at the year's length)."""
    bounds = list(year_starts) + [len(mm)]
    src = mm[bounds[source]:bounds[source + 1]]
    out = mm.copy()
    for a, b in zip(bounds[:-1], bounds[1:]):
        out[a:b] = np.resize(src, b - a)
    return out


def harvest_stop_share(mask: np.ndarray, idx: pd.DatetimeIndex) -> pd.Series:
    """Share of harvest-month hours (March to July) with loading stopped, by year."""
    h = np.isin(idx.month, rl.HARVEST)
    return pd.Series(np.asarray(mask[:len(idx)], float)[h]).groupby(idx.year[h]).mean()


def _setup():
    sh, df, stops, rain = cli.load()
    c = json.loads((cli.RESULTS / "calibration.json").read_text())["rule"]
    rule = sv.RainRule(c["theta_mm"], c["pre_h"], c["post_h"])
    mm = np.concatenate([rain["mm"].to_numpy(), np.zeros(24 * 365)])
    month = df["arrival"].dt.month.to_numpy()
    return sh, rain, mm, rule, month


def _groups(sh, month) -> dict[str, np.ndarray]:
    test = sh["year"].isin(cli.TEST).to_numpy()
    harvest = np.isin(month, rl.HARVEST)
    return {"all": np.ones(len(sh), bool), "test": test, "test_harvest": test & harvest, "test_off": test & ~harvest}


def _policies(sh, mask, k):
    fit = sh[sh["year"].isin(cli.FIT)]
    t0 = time.time()
    sel = rl.train(rl.QSelector(seed=0), [cli.fleet(fit, k)], cli.berths(), mask, episodes=40)
    rl_info = {"train_s": round(time.time() - t0, 1), "Q": sel.Q.round(3).tolist(), "visits": sel.visits.tolist(),
               "actions": list(rl.ACTIONS)}
    return {"fcfs": lambda: sim.fcfs, "spt": lambda: policies.spt, "max_tons": lambda: policies.max_tons,
            "ready_first": lambda: policies.ready_first, "rl": lambda: rl.as_policy(sel),
            "rolling_none": lambda: rolling.rolling_policy(mode="none"),
            "rolling_perfect": lambda: rolling.rolling_policy(mode="perfect"),
            "ceiling": lambda: rolling.ceiling_policy()}, rl_info


def _run(f, b, mask, make, fcfs_wait=None, cap=None):
    t0 = time.time()
    r = sim.simulate(f, b, mask, make(), fcfs_wait=fcfs_wait, cap_h=cap)
    return r, round(time.time() - t0, 1)


def e1(sh, mask, month, log) -> dict:
    groups = _groups(sh, month)
    out = {}
    for k in cli.K_DAYS:
        f = cli.fleet(sh, k)
        pols, rl_info = _policies(sh, mask, k)
        base, _ = _run(f, cli.berths(), mask, pols["fcfs"])
        kk = "inf" if np.isinf(k) else str(int(k))
        out[kk] = {"rl": rl_info, "cap_h": CAP_H}
        for cap in (None, CAP_H):
            runs, secs = {}, {}
            for name, make in pols.items():
                runs[name], secs[name] = _run(f, cli.berths(), mask, make, base.wait_h if cap else None, cap)
                log(f"E1 k={kk} cap={cap} {name} mean={runs[name].wait_h.mean() / 24:.2f} d ({secs[name]} s)")
            ref = runs["fcfs"]
            out[kk]["cap" if cap else "nocap"] = {
                name: {"seconds": secs[name],
                       **{g: metrics(r, ref, runs["ceiling"], s) for g, s in groups.items()}}
                for name, r in runs.items()}
            if cap is None:
                out[kk]["waits_h"] = {name: r.wait_h.astype(int).tolist() for name, r in runs.items()}
    return out


def e2(sh, mask, month, log) -> dict:
    groups = _groups(sh, month)
    out = {}
    for k in MAIN_K:
        f = cli.fleet(sh, k)
        base, _ = _run(f, cli.berths(), mask, lambda: sim.fcfs)
        kk = "inf" if np.isinf(k) else str(int(k))
        runs = {"none": _run(f, cli.berths(), mask, lambda: rolling.rolling_policy(mode="none"))[0],
                "perfect": _run(f, cli.berths(), mask, lambda: rolling.rolling_policy(mode="perfect"))[0]}
        for p in P_NOISE:
            for sd in SEEDS:
                runs[f"noisy_p{p}_s{sd}"] = _run(f, cli.berths(), mask,
                                                 lambda: rolling.rolling_policy(mode="noisy", p=p, seed=sd))[0]
        for n, r in runs.items():
            log(f"E2 k={kk} {n} mean={r.wait_h.mean() / 24:.2f} d")
        out[kk] = {n: {g: metrics(r, base, None, s) for g, s in groups.items()} for n, r in runs.items()}
    return out


def e3(sh, rain, mm, rule, month, log) -> dict:
    groups = _groups(sh, month)
    years = rain.index.year
    totals = pd.Series(rain["mm"].to_numpy()).groupby(years).sum()
    starts = [int(np.flatnonzero(years == y)[0]) for y in totals.index]
    base_mask = sv.stopped_hours(mm, rule)
    hs = harvest_stop_share(base_mask, rain.index)
    dry, wet = int(hs.idxmin()), int(hs.idxmax())
    rain_info = {"annual_mm": {int(y): round(float(v), 1) for y, v in totals.items()},
                 "harvest_stop_share": {int(y): round(float(v), 4) for y, v in hs.items()}, "dry_year": dry, "wet_year": wet}
    scen = {"reference": (base_mask, 0, 1.0),
            "all_years_dry": (sv.stopped_hours(swap_rain(mm, starts, list(totals.index).index(dry)), rule), 0, 1.0),
            "all_years_wet": (sv.stopped_hours(swap_rain(mm, starts, list(totals.index).index(wet)), rule), 0, 1.0),
            "plus_one_berth": (base_mask, 1, 1.0),
            "loading_10pct_faster": (base_mask, 0, 1.1)}
    rules = {"fcfs": lambda: sim.fcfs, "spt": lambda: policies.spt,
             "rolling_none": lambda: rolling.rolling_policy(mode="none"),
             "rolling_perfect": lambda: rolling.rolling_policy(mode="perfect")}
    out = {"rain": rain_info}
    ref_fcfs = {}
    for k in MAIN_K:
        kk = "inf" if np.isinf(k) else str(int(k))
        out[kk] = {}
        for sname, (m, extra, scale) in scen.items():
            f = cli.fleet(sh, k, work_scale=scale)
            runs = {n: _run(f, cli.berths(extra), m, mk)[0] for n, mk in rules.items()}
            if sname == "reference":
                ref_fcfs[kk] = runs["fcfs"]
            out[kk][sname] = {"stop_share": float(m[:len(rain)].mean()),
                              **{n: {"vs_own_fcfs": {g: metrics(r, runs["fcfs"], None, s) for g, s in groups.items()},
                                     "vs_reference_fcfs": {g: metrics(r, ref_fcfs[kk], None, s) for g, s in groups.items()}}
                                 for n, r in runs.items()}}
            log(f"E3 k={kk} {sname} " + " ".join(f"{n}={r.wait_h.mean() / 24:.2f}" for n, r in runs.items()))
    return out


def e4(main: dict) -> dict:
    out = {"label": "scenario", "usd_per_ship_day": list(USD_PER_SHIP_DAY), "rows": []}
    for kk, v in main.items():
        for name, m in v["nocap"].items():
            if name == "fcfs":
                continue
            sd = m["test"]["ship_days_saved"] / len(cli.TEST)
            out["rows"].append({"k": kk, "rule": name, "ship_days_saved_per_year": sd,
                                "usd_low": sd * USD_PER_SHIP_DAY[0], "usd_high": sd * USD_PER_SHIP_DAY[1]})
    return out


def run_all(which: str = "all") -> None:
    sh, rain, mm, rule, month = _setup()
    mask = sv.stopped_hours(mm, rule)
    logf = cli.RESULTS / "experiments.log"
    logf.write_text("")

    def log(s: str) -> None:
        print(s, flush=True)
        with logf.open("a") as fh:
            fh.write(s + "\n")

    def save(name, obj):
        (cli.RESULTS / name).write_text(json.dumps(obj, indent=1, allow_nan=False, default=lambda o: None))

    if which in ("all", "main"):
        main = e1(sh, mask, month, log)
        waits = {k: v.pop("waits_h") for k, v in main.items()}
        save("exp_main.json", main)
        np.savez_compressed(cli.data.data_dir() / "work" / "waits_main.npz",
                            **{f"{k}_{n}": np.array(w) for k, d in waits.items() for n, w in d.items()})
        save("exp_dollars.json", e4(main))
    if which in ("all", "rain"):
        save("exp_rain_value.json", e2(sh, mask, month, log))
    if which in ("all", "scenarios"):
        save("exp_scenarios.json", e3(sh, rain, mm, rule, month, log))
