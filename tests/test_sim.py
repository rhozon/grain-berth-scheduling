import numpy as np

from gbs import sim


def ships(arrival, work, ready=None, pre=0.0, post=0.0, tons=None):
    n = len(arrival)
    return sim.Fleet(arrival_h=np.array(arrival), ready_h=np.array(ready if ready is not None else arrival),
                     pre_h=np.full(n, pre), work_h=np.array(work, float), post_h=np.full(n, post),
                     tons=np.array(tons if tons is not None else [1.0] * n))


def one_berth(**kw):
    return [sim.Berth("212", **kw)]


def test_fcfs_one_berth_hand_computed():
    r = sim.simulate(ships([0, 1, 2], [5, 5, 5]), one_berth(), np.zeros(100, bool), sim.fcfs)
    assert r.wait_h.tolist() == [0, 4, 8]


def test_not_ready_ship_skipped():
    r = sim.simulate(ships([0, 0], [5, 5], ready=[10, 0]), one_berth(), np.zeros(100, bool), sim.fcfs)
    assert r.berthed_h.tolist() == [10, 0]


def test_inactive_berth_unused():
    b = [sim.Berth("212", active_from_h=100), sim.Berth("213")]
    r = sim.simulate(ships([0, 0], [5, 5]), b, np.zeros(200, bool), sim.fcfs)
    assert sorted(r.berthed_h.tolist()) == [0, 5]
    assert set(r.berth.tolist()) == {1}


def test_rain_extends_but_not_wait_of_first():
    stopped = np.zeros(100, bool)
    stopped[1:4] = True
    r = sim.simulate(ships([0, 0], [5, 5]), one_berth(), stopped, sim.fcfs)
    assert r.done_h[0] == 8 and r.wait_h.tolist() == [0, 8]


def lifo(t, queue, fleet):
    return queue[-1]


def test_cap_forces_ship():
    fl = ships([0, 1, 2, 3], [10, 10, 10, 10])
    base = sim.simulate(fl, one_berth(), np.zeros(200, bool), sim.fcfs)
    r = sim.simulate(fl, one_berth(), np.zeros(200, bool), lifo, fcfs_wait=base.wait_h, cap_h=5)
    assert np.argsort(r.berthed_h).tolist() == [0, 3, 1, 2]
    assert r.cap_violations == 2


def test_readiness_beats_cap():
    fl = ships([0, 0], [5, 5], ready=[0, 20])
    r = sim.simulate(fl, one_berth(), np.zeros(100, bool), sim.fcfs, fcfs_wait=np.array([0, 0]), cap_h=0)
    assert r.berthed_h.tolist() == [0, 20]
    assert r.cap_breached_by_readiness == 1 and r.cap_violations == 0


def test_pre_and_post_occupy_berth():
    r = sim.simulate(ships([0, 0], [5, 5], pre=1.5, post=2.0), one_berth(), np.zeros(100, bool), sim.fcfs)
    assert r.berthed_h.tolist() == [0, 9]
