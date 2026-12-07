"""Write site/data.json for the browser app.

Ships carry no identifier: hour of arrival and of the historical berthing, berth overheads and dry loading
hours (0.01 h), tons (rounded to 100 t), cargo code and year. The hourly stop mask is bit-packed. Waits of the
rules that need a solver (rolling plan, ceiling) or training (Q-learning) are precomputed; the app runs first
come first served, shortest first and largest cargo first itself.
"""
from __future__ import annotations

import base64
import json
from pathlib import Path

import numpy as np
import pandas as pd

from . import cli, sim
from . import service as sv

SITE = Path(__file__).resolve().parents[1] / "site"
CARGO = {"soy": 0, "corn": 1, "meal": 2}
PRECOMPUTED = ("rl", "rolling_none", "rolling_perfect", "ceiling")
OFFICIAL = [  # docs/data-gate.md
    {"item": "corridor_2019", "official_mt": 20.23, "mirror_mt": 20.20},
    {"item": "corn_2019", "official_mt": 5.7, "mirror_mt": 5.67},
    {"item": "corn_2020", "official_mt": 2.5, "mirror_mt": 2.53},
    {"item": "soy_2021", "official_mt": 13.208676, "mirror_mt": 13.25},
    {"item": "soy_2022", "official_mt": 10.01245, "mirror_mt": 10.01},
    {"item": "meal_2019", "official_mt": 4.19, "mirror_mt": 4.23},
]


def _finite(x):
    if isinstance(x, dict):
        return {str(k): _finite(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [_finite(v) for v in x]
    if isinstance(x, (float, np.floating)):
        return float(x) if np.isfinite(x) else None
    if isinstance(x, np.integer):
        return int(x)
    return x


def strict_json(obj) -> str:
    """JSON that browsers parse: NaN and infinities become null."""
    return json.dumps(_finite(obj), separators=(",", ":"), allow_nan=False)


def pack_bits(m: np.ndarray) -> str:
    return base64.b64encode(np.packbits(np.asarray(m, bool), bitorder="little").tobytes()).decode("ascii")


def unpack_bits(s: str, n: int) -> np.ndarray:
    return np.unpackbits(np.frombuffer(base64.b64decode(s), np.uint8), bitorder="little")[:n].astype(bool)


def ships_block(sh: pd.DataFrame) -> dict:
    """Only the fields the simulator needs, rounded; never an identifier."""
    r2 = lambda c: [round(float(v), 2) for v in sh[c]]
    return {"a": [int(v) for v in sh["arrival_h"]], "b": [int(v) for v in sh["berthed_h"]],
            "p": r2("pre_h"), "w": r2("work_h"), "q": r2("post_h"),
            "t": [int(round(float(v) / 100.0)) * 100 for v in sh["tons"]],
            "c": [CARGO[v] for v in sh["cargo"]], "y": [int(v) for v in sh["year"]]}


def fleet_from_block(b: dict, k_h: float) -> sim.Fleet:
    a = np.array(b["a"], dtype=np.int64)
    return sim.Fleet(a, sv.ready_hour(a, np.array(b["b"], dtype=np.int64), k_h), np.array(b["p"], float),
                     np.array(b["w"], float), np.array(b["q"], float), np.array(b["t"], float))


def _mask():
    sh, df, stops, rain = cli.load()
    c = json.loads((cli.RESULTS / "calibration.json").read_text())["rule"]
    rule = sv.RainRule(c["theta_mm"], c["pre_h"], c["post_h"])
    mm = np.concatenate([rain["mm"].to_numpy(), np.zeros(24 * 365)])
    return sh, df, rain, sv.stopped_hours(mm, rule)


def real_block(years=tuple(cli.YEARS)) -> tuple[dict, np.ndarray]:
    sh, _, _, mask = _mask()
    return ships_block(sh[sh["year"].isin(years)].reset_index(drop=True)), mask


def _gate(sh: pd.DataFrame, df: pd.DataFrame) -> list[dict]:
    w = (sh["berthed_h"] - sh["arrival_h"]) / 24.0
    rows = []
    for y, g in sh.groupby("year"):
        wy = w[g.index]
        rows.append({"year": int(y), "ships": int(len(g)),
                     **{f"{c}_mt": round(float(g.loc[g["cargo"] == c, "tons"].sum()) / 1e6, 2) for c in CARGO},
                     "mean_wait_d": round(float(wy.mean()), 1), "p90_wait_d": round(float(wy.quantile(0.9)), 1),
                     "mean_rain_stop_h": round(float(g["rain_h"].mean()), 1)})
    return rows


def _validation() -> dict:
    v = json.loads((cli.RESULTS / "validation.json").read_text())
    keep = ("obs_mean_d", "sim_mean_d", "obs_p50_d", "sim_p50_d", "obs_p90_d", "sim_p90_d", "ks", "n")
    out = {}
    for run, per in v.items():
        if not run.endswith("_inmet"):
            continue
        out[run[:-6]] = {p: {s: {k: x for k, x in d.items() if k in keep} for s, d in per[p].items()} for p in per}
    return out


def export(out: Path = SITE / "data.json") -> dict:
    sh, df, rain, mask = _mask()
    res = cli.RESULTS
    main = json.loads((res / "exp_main.json").read_text())
    for v in main.values():
        v["rl"] = {"train_s": v["rl"]["train_s"]}
    waits = np.load(cli.data.data_dir() / "work" / "waits_main.npz")
    pre = {k: {n: [int(x) for x in waits[f"{k}_{n}"]] for n in PRECOMPUTED} for k in main}
    data = {"meta": {"t0": str(sv.T0.date()), "years": list(cli.YEARS), "fit": list(cli.FIT), "test": list(cli.TEST),
                     "berths": list(cli.BERTHS), "kDays": ["inf" if np.isinf(k) else int(k) for k in cli.K_DAYS],
                     "capH": 72, "nShips": int(len(sh)),
                     "calibration": json.loads((res / "calibration.json").read_text())},
            "ships": ships_block(sh), "mask": pack_bits(mask), "maskLen": int(len(mask)), "rainHours": int(len(rain)),
            "waits": pre, "main": main,
            "rainValue": json.loads((res / "exp_rain_value.json").read_text()),
            "scenarios": json.loads((res / "exp_scenarios.json").read_text()),
            "dollars": json.loads((res / "exp_dollars.json").read_text()),
            "validation": _validation(), "gate": {"years": _gate(sh, df), "official": OFFICIAL}}
    s = strict_json(data)
    out.parent.mkdir(exist_ok=True)
    out.write_text(s)
    print(f"{out} {len(s) / 1024:.0f} KB")
    return data


if __name__ == "__main__":
    export()
