import numpy as np

from gbs import policies as pol
from gbs import sim


def fleet(work, tons=None, arrival=None, ready=None):
    n = len(work)
    a = np.array(arrival if arrival is not None else [0] * n)
    return sim.Fleet(a, np.array(ready if ready is not None else a), np.zeros(n), np.array(work, float), np.zeros(n),
                     np.array(tons if tons is not None else [1.0] * n))


def test_spt_picks_shortest():
    assert pol.spt(0, np.array([0, 1, 2]), fleet([30, 10, 20])) == 1


def test_max_tons_picks_largest():
    assert pol.max_tons(0, np.array([0, 1, 2]), fleet([5, 5, 5], tons=[50e3, 70e3, 60e3])) == 1


def test_ties_broken_by_arrival():
    f = fleet([10, 10, 10], arrival=[5, 1, 3])
    assert pol.spt(0, np.array([1, 2, 0]), f) == 1


def test_ready_first_picks_earliest_ready():
    f = fleet([10, 10], arrival=[0, 0], ready=[8, 3])
    assert pol.ready_first(10, np.array([0, 1]), f) == 1
