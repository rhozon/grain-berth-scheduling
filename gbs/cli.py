"""Command line: python -m gbs.cli prepare | calibrate | experiments | export"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from . import calibrate as cal
from . import data
from . import service as sv
from . import sim

YEARS = range(2018, 2025)
FIT = range(2018, 2022)
TEST = range(2022, 2025)
BERTHS = ("212", "213", "214")
K_DAYS = (0, 3, 7, 14, np.inf)
RESULTS = Path(__file__).resolve().parents[1] / "results"


def work() -> Path:
    p = data.data_dir() / "work"
    p.mkdir(parents=True, exist_ok=True)
    return p


def prepare() -> None:
    df, log = data.load_berthings(years=YEARS)
    stops = data.rain_stoppages(years=YEARS, ids=df["IDAtracacao"])
    rain = data.load_rain(years=YEARS)
    sv.ships_table(df, stops).to_parquet(work() / "ships.parquet")
    df.to_parquet(work() / "berthings.parquet")
    stops.to_parquet(work() / "rain_stops.parquet")
    rain.to_parquet(work() / "rain.parquet")
    print("drop log", log, "ships", len(df), "rain hours", len(rain))


def load():
    sh = pd.read_parquet(work() / "ships.parquet")
    df = pd.read_parquet(work() / "berthings.parquet")
    stops = pd.read_parquet(work() / "rain_stops.parquet")
    rain = pd.read_parquet(work() / "rain.parquet")
    assert rain.index[0] == sv.T0
    return sh, df, stops, rain


def fleet(sh: pd.DataFrame, k_days: float, work_scale: float = 1.0) -> sim.Fleet:
    a, b = sh["arrival_h"].to_numpy(), sh["berthed_h"].to_numpy()
    return sim.Fleet(a, sv.ready_hour(a, b, k_days * 24), sh["pre_h"].to_numpy(), sh["work_h"].to_numpy() / work_scale,
                     sh["post_h"].to_numpy(), sh["tons"].to_numpy())


def berths(n_extra: int = 0) -> list[sim.Berth]:
    return [sim.Berth(b) for b in BERTHS] + [sim.Berth(f"x{i}") for i in range(n_extra)]


def op_windows(sh: pd.DataFrame) -> tuple[np.ndarray, np.ndarray]:
    s = np.floor(sh["berthed_h"] + sh["pre_h"]).astype(int).to_numpy()
    return s, s + np.round(sh["work_h"] + sh["rain_h"]).astype(int).to_numpy()


def masks(sh, stops, rain, rule: sv.RainRule) -> dict[str, np.ndarray]:
    n = len(rain) + 24 * 365
    mm = np.concatenate([rain["mm"].to_numpy(), np.zeros(24 * 365)])
    return {"reported": sv.observed_mask(stops, sv.T0, n), "inmet": sv.stopped_hours(mm, rule)}


def run_calibration() -> None:
    sh, df, stops, rain = load()
    s, e = op_windows(sh)
    fit = sh["year"].isin(FIT).to_numpy()
    rule, err = cal.fit_rain_rule(rain["mm"].to_numpy(), s[fit], e[fit], sh["rain_h"].to_numpy()[fit])
    c = np.concatenate([[0], np.cumsum(sv.stopped_hours(rain["mm"].to_numpy(), rule))])
    pred = c[np.clip(e, 0, len(rain))] - c[np.clip(s, 0, len(rain))]
    obs = sh["rain_h"].to_numpy()
    test = ~fit
    calib = {"rule": {"theta_mm": rule.theta_mm, "pre_h": rule.pre_h, "post_h": rule.post_h},
             "station": "A873", "backup": "A851",
             "rmse_h_fit": float(np.sqrt(err)), "rmse_h_test": float(np.sqrt(np.mean((pred[test] - obs[test]) ** 2))),
             "corr_fit": float(np.corrcoef(pred[fit], obs[fit])[0, 1]), "corr_test": float(np.corrcoef(pred[test], obs[test])[0, 1]),
             "mean_rain_h_obs": float(obs.mean()), "mean_rain_h_pred": float(pred.mean())}
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / "calibration.json").write_text(json.dumps(calib, indent=2))
    print(json.dumps(calib, indent=2))

    obs_w = (sh["berthed_h"] - sh["arrival_h"]).to_numpy()
    month = df["arrival"].dt.month.to_numpy()
    val = {}
    for mname, mask in masks(sh, stops, rain, rule).items():
        r = sim.simulate(fleet(sh, 0), berths(), mask, cal.historical(sh["berthed_h"].to_numpy()))
        val[f"historical_order_k0_{mname}"] = {p: cal.compare_waits(r.wait_h[sel], obs_w[sel], month[sel])
                                               for p, sel in (("fit", fit), ("test", test))}
        for k in K_DAYS:
            r = sim.simulate(fleet(sh, k), berths(), mask, sim.fcfs)
            val[f"fcfs_k{k}_{mname}"] = {p: cal.compare_waits(r.wait_h[sel], obs_w[sel], month[sel])
                                         for p, sel in (("fit", fit), ("test", test))}
    (RESULTS / "validation.json").write_text(json.dumps(val, indent=2, default=str))
    rows = [(k, p, s_, v[p][s_]["obs_mean_d"], v[p][s_]["sim_mean_d"], v[p][s_]["ks"])
            for k, v in val.items() for p in ("fit", "test") for s_ in ("harvest", "off")]
    print(pd.DataFrame(rows, columns=["run", "period", "season", "obs", "sim", "ks"]).round(2).to_string())


def main(argv: list[str]) -> None:
    cmd = argv[0] if argv else "calibrate"
    if cmd == "experiments":
        from . import experiments
        experiments.run_all(argv[1] if len(argv) > 1 else "all")
        return
    {"prepare": prepare, "calibrate": run_calibration}[cmd]()


if __name__ == "__main__":
    main(sys.argv[1:])
