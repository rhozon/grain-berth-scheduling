import numpy as np

from gbs import calibrate as cal
from gbs import service as sv


def test_fit_recovers_known_rule():
    rng = np.random.default_rng(0)
    rain = np.where(rng.random(5000) < 0.08, rng.exponential(2.0, 5000), 0.0)
    true = sv.RainRule(1.0, 1, 2)
    mask = sv.stopped_hours(rain, true)
    starts = np.arange(10, 4900, 60)
    ends = starts + 40
    obs = np.array([mask[a:b].sum() for a, b in zip(starts, ends)], float)
    rule, err = cal.fit_rain_rule(rain, starts, ends, obs)
    assert rule == true and err == 0.0


def test_validate_keys():
    sim_w = np.array([10.0, 20, 30, 40]) * 24
    obs_w = np.array([12.0, 18, 33, 41]) * 24
    month = np.array([4, 5, 10, 11])
    out = cal.compare_waits(sim_w, obs_w, month)
    for season in ("harvest", "off", "all"):
        assert set(out[season]) == {"obs_mean_d", "sim_mean_d", "obs_p50_d", "sim_p50_d", "obs_p90_d", "sim_p90_d", "ks", "n"}
    assert out["harvest"]["n"] == 2 and out["off"]["n"] == 2
