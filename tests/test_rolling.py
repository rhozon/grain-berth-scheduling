import numpy as np

from gbs import policies as pol
from gbs import rolling as rl
from gbs import sim


def toy():
    work = [40.0, 10.0, 25.0, 5.0]
    return sim.Fleet(np.zeros(4, int), np.zeros(4, int), np.zeros(4), np.array(work), np.zeros(4), np.ones(4))


def test_rolling_never_worse_than_fcfs_on_toy():
    f, b, dry = toy(), [sim.Berth("212")], np.zeros(500, bool)
    base = sim.simulate(f, b, dry, sim.fcfs)
    r = sim.simulate(f, b, dry, rl.rolling_policy(horizon_h=168, step_h=24, mode="none", slot_h=1))
    assert r.wait_h.sum() <= base.wait_h.sum()
    assert r.wait_h.sum() == 60  # SPT order 3, 1, 2, 0: waits 0, 5, 15, 40


def test_rolling_respects_readiness():
    f = toy()
    f.ready_h = np.array([0, 0, 0, 30])
    r = sim.simulate(f, [sim.Berth("212")], np.zeros(500, bool), rl.rolling_policy(mode="none", slot_h=1))
    assert r.berthed_h[3] >= 30


def test_forecast_modes():
    truth = np.zeros(200, bool)
    truth[50:60] = True
    rng = np.random.default_rng(1)
    assert not rl.forecast(truth, 0, 168, "none", rng).any()
    assert (rl.forecast(truth, 0, 168, "perfect", rng) == truth[:168]).all()
    noisy = rl.forecast(truth, 0, 168, "noisy", rng, p=0.2)
    assert noisy.shape == (168,)


def test_durations_use_forecast():
    f = sim.Fleet(np.zeros(1, int), np.zeros(1, int), np.array([1.0]), np.array([4.0]), np.array([1.0]), np.ones(1))
    fc = np.zeros(48, bool)
    fc[2:5] = True
    d = rl.durations(f, np.array([0]), 0, fc, slot_h=1, n_slots=10)
    assert d[0, 0] == 9 and d[0, 6] == 6
