"""site/core.js must reproduce gbs/sim.py for the three live rules: same ships and mask give the same waits."""
import json
import os
import shutil
import subprocess
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from gbs import export, policies, sim

ROOT = Path(__file__).resolve().parents[1]
pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")
RULES = {"fcfs": sim.fcfs, "spt": policies.spt, "maxTons": policies.max_tons}


def _run_js(tmp_path, case):
    cp, op = tmp_path / "case.json", tmp_path / "out.json"
    cp.write_text(json.dumps(case))
    subprocess.run(["node", str(ROOT / "tests" / "js_checks.js"), str(cp), str(op)], check=True, cwd=ROOT)
    return json.loads(op.read_text())


def _python(block, mask, k_h, n_berths):
    f = export.fleet_from_block(block, k_h)
    berths = [sim.Berth(str(i)) for i in range(n_berths)]
    return {n: sim.simulate(f, berths, mask, r).wait_h.tolist() for n, r in RULES.items()}


def _case(block, mask, k_days, n_berths):
    return {"ships": block, "mask": export.pack_bits(mask), "maskLen": int(len(mask)),
            "kDays": k_days, "nBerths": n_berths}


def test_core_js_loads_as_a_browser_script():
    code = ("const vm=require('vm');const fs=require('fs');const ctx={};vm.createContext(ctx);"
            "vm.runInContext(fs.readFileSync('site/core.js','utf8'),ctx);"
            "if(typeof ctx.GBS!=='object'||typeof ctx.GBS.simulate!=='function')process.exit(3);")
    subprocess.run(["node", "-e", code], check=True, cwd=ROOT)


@pytest.mark.parametrize("k_days,n_berths", [(None, 1), (2, 2), (None, 3)])
def test_js_matches_python_on_toy(tmp_path, k_days, n_berths):
    rng = np.random.default_rng(k_days or 0)
    n = 150
    a = np.sort(rng.integers(0, 3000, n))
    sh = pd.DataFrame({"arrival_h": a, "berthed_h": a + rng.integers(0, 200, n), "pre_h": rng.random(n) * 3,
                       "work_h": rng.uniform(5, 60, n), "post_h": rng.random(n) * 4,
                       "tons": rng.integers(20, 80, n) * 1000.0, "cargo": rng.choice(["soy", "corn", "meal"], n),
                       "year": 2018})
    block = export.ships_block(sh)
    mask = rng.random(2500) < 0.25
    k_h = np.inf if k_days is None else k_days * 24
    py = _python(block, mask, k_h, n_berths)
    js = _run_js(tmp_path, _case(block, mask, k_days, n_berths))
    for name in RULES:
        assert np.array_equal(np.array(js[name]), np.array(py[name])), name


@pytest.mark.skipif(not (Path(os.environ.get("GBS_DATA", "~/data/berth")).expanduser() / "work" / "ships.parquet").exists(),
                    reason="local data not present")
@pytest.mark.parametrize("k_days", [None, 7])
def test_js_matches_python_on_three_real_years(tmp_path, k_days):
    block, mask = export.real_block(years=(2021, 2022, 2023))
    k_h = np.inf if k_days is None else k_days * 24
    py = _python(block, mask, k_h, 3)
    js = _run_js(tmp_path, _case(block, mask, k_days, 3))
    for name in RULES:
        assert np.array_equal(np.array(js[name]), np.array(py[name])), name


def test_precomputed_rules_force_the_observed_setting():
    code = ("const G=require('./site/core.js');const out=["
            "G.setting('spt',4,1.1),G.setting('fcfs',4,1),G.setting('rl',4,1.1),"
            "G.setting('rolling_perfect',3,1.1),G.setting('ceiling',4,1),G.setting('hist',4,1.1)];"
            "process.stdout.write(JSON.stringify(out));")
    r = json.loads(subprocess.run(["node", "-e", code], cwd=ROOT, capture_output=True, text=True, check=True).stdout)
    assert r[0] == {"nb": 4, "sp": 1.1, "locked": False}
    assert r[1] == {"nb": 4, "sp": 1, "locked": False}
    for x in r[2:]:
        assert x == {"nb": 3, "sp": 1, "locked": True}
