import numpy as np

from gbs import experiments as ex
from gbs import sim


def _res(wait):
    w = np.asarray(wait, float)
    return sim.SimResult(wait_h=w, berthed_h=w, done_h=w + 1, berth=np.zeros(len(w), int))


def test_metrics_zero_gain_for_fcfs():
    f = _res([0, 24, 48, 96])
    m = ex.metrics(f, f)
    assert m["n_worse_than_fcfs"] == 0
    assert m["mean_worsening_d"] == 0
    assert m["gain_vs_fcfs_d"] == 0
    assert m["mean_wait_d"] == 42 / 24
    assert m["ship_days"] == 168 / 24


def test_share_of_ceiling_gain_bounds():
    f, c, r = _res([48, 48, 48]), _res([0, 0, 24]), _res([24, 24, 48])
    assert ex.metrics(c, f, ceiling=c)["share_of_ceiling_gain"] == 1
    assert ex.metrics(f, f, ceiling=c)["share_of_ceiling_gain"] == 0
    assert np.isclose(ex.metrics(r, f, ceiling=c)["share_of_ceiling_gain"], (48 - 32) / (48 - 8))
    worse = ex.metrics(_res([96, 96, 96]), f, ceiling=c)["share_of_ceiling_gain"]
    assert worse < 0
    assert ex.metrics(f, f)["share_of_ceiling_gain"] is None


def test_metrics_subset_and_worsening():
    f, r = _res([0, 24, 48]), _res([24, 0, 0])
    m = ex.metrics(r, f)
    assert m["n_worse_than_fcfs"] == 1 and m["mean_worsening_d"] == 1.0
    m2 = ex.metrics(r, f, sel=np.array([False, True, True]))
    assert m2["n"] == 2 and m2["n_worse_than_fcfs"] == 0


def test_swap_rain_years_keeps_length_and_uses_source_year():
    idx = np.arange(24 * 365 * 3)
    mm = np.zeros(len(idx))
    mm[24 * 365:24 * 365 * 2] = 1.0
    out = ex.swap_rain(mm, year_starts=[0, 24 * 365, 24 * 365 * 2], source=1)
    assert len(out) == len(mm) and out.min() == 1.0


def test_share_of_ceiling_gain_none_when_no_room():
    f, c, r = _res([48, 48, 48]), _res([48, 48, 47]), _res([48, 47, 48])
    assert ex.metrics(r, f, ceiling=c)["share_of_ceiling_gain"] is None


def test_harvest_stop_share_ranks_by_harvest_months_only():
    import pandas as pd
    idx = pd.date_range("2018-01-01", "2019-12-31 23:00", freq="h")
    m = np.zeros(len(idx), bool)
    m[(idx.year == 2018) & (idx.month == 1)] = True   # wet January, dry harvest
    m[(idx.year == 2019) & (idx.month == 4) & (idx.day <= 10)] = True
    s = ex.harvest_stop_share(m, idx)
    assert s[2019] > s[2018] == 0.0


def test_cap_violations_counted_on_selected_ships_only():
    fl_wait = np.array([0, 0, 0, 0])
    r = sim.simulate(_fleet4(), _one_berth(), np.zeros(200, bool), _lifo, fcfs_wait=fl_wait, cap_h=5)
    f = sim.simulate(_fleet4(), _one_berth(), np.zeros(200, bool), sim.fcfs)
    total = ex.metrics(r, f)["cap_violations"]
    assert total > 0
    sel = np.zeros(4, bool)
    assert ex.metrics(r, f, sel=~sel)["cap_violations"] == total
    viol = r.cap_violated
    assert ex.metrics(r, f, sel=~viol)["cap_violations"] == 0
    assert ex.metrics(r, f, sel=viol)["cap_violations"] == total


def _fleet4():
    from tests.test_sim import ships
    return ships([0, 1, 2, 3], [10, 10, 10, 10])


def _one_berth():
    from tests.test_sim import one_berth
    return one_berth()


def _lifo(t, queue, fleet):
    return queue[-1]
