import numpy as np
import pandas as pd

from gbs import service as sv


def test_stop_mask_with_buffers():
    rain = np.array([0, 0, 2, 0, 0, 0], float)
    m = sv.stopped_hours(rain, sv.RainRule(0.5, 1, 1))
    assert m.tolist() == [False, True, True, True, False, False]


def test_finish_time_skips_stops():
    stopped = np.array([False, True, True, False, False, False])
    assert sv.finish_time(0, 3, stopped) == 5


def test_finish_time_beyond_mask_runs_free():
    assert sv.finish_time(4, 3, np.array([False, False, True, True, True, False])) == 8


def test_union_hours_merges_overlaps():
    iv = pd.DataFrame({"start": pd.to_datetime(["2022-01-01 01:00", "2022-01-01 02:00", "2022-01-01 08:00"]),
                       "end": pd.to_datetime(["2022-01-01 04:00", "2022-01-01 05:00", "2022-01-01 09:00"])})
    assert sv.union_hours(iv, pd.Timestamp("2022-01-01 00:00"), pd.Timestamp("2022-01-01 08:30")) == 4.5


def test_ready_hour_bounds():
    arrival = np.array([0, 10, 50])
    berthed = np.array([100, 20, 60])
    r = sv.ready_hour(arrival, berthed, k_h=30)
    assert r.tolist() == [70, 10, 50]
    assert sv.ready_hour(arrival, berthed, k_h=np.inf).tolist() == [0, 10, 50]
    assert (sv.ready_hour(arrival, berthed, k_h=0) == berthed).all()


def test_observed_mask_marks_any_reported_rain_hour():
    t0 = pd.Timestamp("2022-01-01 00:00")
    iv = pd.DataFrame({"start": pd.to_datetime(["2022-01-01 02:30"]), "end": pd.to_datetime(["2022-01-01 04:00"])})
    m = sv.observed_mask(iv, t0, 6)
    assert m.tolist() == [False, False, True, True, False, False]


def test_observed_mask_ignores_interval_before_t0():
    t0 = pd.Timestamp("2022-01-01 00:00")
    iv = pd.DataFrame({"start": pd.to_datetime(["2021-12-31 20:00"]), "end": pd.to_datetime(["2021-12-31 22:00"])})
    assert not sv.observed_mask(iv, t0, 6).any()
