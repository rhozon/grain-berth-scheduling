import json

import numpy as np
import pandas as pd

from gbs import export


def test_strict_json_nan_to_null():
    s = export.strict_json({"a": float("nan"), "b": [1.0, float("inf"), {"c": np.float64("nan")}], "d": np.int64(2)})
    assert json.loads(s) == {"a": None, "b": [1.0, None, {"c": None}], "d": 2}


def test_bits_round_trip():
    m = np.random.default_rng(0).random(1003) < 0.3
    assert np.array_equal(export.unpack_bits(export.pack_bits(m), len(m)), m)


def test_no_identifiers_in_export():
    sh = pd.DataFrame({"ship_id": ["IMO9412345", "IMO9876543"], "ship_name": ["SEA STAR", "OCEAN"],
                       "arrival_h": [5, 9], "berthed_h": [30, 40], "pre_h": [1.234, 2.0], "work_h": [40.0, 55.555],
                       "rain_h": [3.0, 0.0], "post_h": [2.0, 1.5], "tons": [61234.0, 70049.0],
                       "cargo": ["soy", "corn"], "berth": ["212", "214"], "year": [2018, 2018]})
    block = export.ships_block(sh)
    s = json.dumps(block)
    for bad in ("IMO", "SEA STAR", "OCEAN", "ship_id", "ship_name", "imo", "name"):
        assert bad not in s
    assert set(block) == {"a", "b", "p", "w", "q", "t", "c", "y"}
    assert block["t"] == [61200, 70000] and block["c"] == [0, 1] and block["p"] == [1.23, 2.0]
