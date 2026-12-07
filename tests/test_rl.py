import numpy as np

from gbs import rl, sim


def test_q_update_formula():
    q = rl.QSelector(alpha=0.5, gamma=0.9)
    q.Q[3, 1] = 2.0
    q.Q[7, :] = [1.0, 4.0, 0.0, 0.0]
    q.update(3, 1, -10.0, 7)
    assert q.Q[3, 1] == 2.0 + 0.5 * (-10.0 + 0.9 * 4.0 - 2.0)


def test_state_index_in_range():
    q = rl.QSelector()
    for n in (0, 2, 5, 12, 40):
        for wet in (False, True):
            for season in (0, 1):
                assert 0 <= q.state_index(n, wet, season) < q.Q.shape[0]


def test_greedy_after_training_prefers_spt_on_toy():
    rng = np.random.default_rng(0)
    n = 60
    arrival = np.sort(rng.integers(0, 2000, n))
    work = np.where(rng.random(n) < 0.5, 5.0, 60.0)
    f = sim.Fleet(arrival, arrival.copy(), np.zeros(n), work, np.zeros(n), np.ones(n))
    sel = rl.train(rl.QSelector(seed=1), [f], [sim.Berth("212")], np.zeros(20000, bool), episodes=60)
    greedy = rl.as_policy(sel)
    r = sim.simulate(f, [sim.Berth("212")], np.zeros(20000, bool), greedy)
    base = sim.simulate(f, [sim.Berth("212")], np.zeros(20000, bool), sim.fcfs)
    assert r.wait_h.mean() < base.wait_h.mean()
    busy = [s for s in range(sel.Q.shape[0]) if sel.visits[s] > 20 and s % 5 >= 2]
    assert busy and all(int(np.argmax(sel.Q[s])) == rl.ACTIONS.index("spt") for s in busy)
