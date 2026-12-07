// node tests/js_checks.js case.json out.json: runs site/core.js on a case written by test_js_port.py
const fs = require("fs");
const GBS = require("../site/core.js");
const c = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
const mask = GBS.unpackBits(c.mask, c.maskLen);
const fleet = GBS.fleet(c.ships, c.kDays);
const out = {};
for (const name of ["fcfs", "spt", "maxTons"]) {
  out[name] = Array.from(GBS.simulate(fleet, c.nBerths, mask, GBS.rules[name]).wait);
}
fs.writeFileSync(process.argv[3], JSON.stringify(out));
