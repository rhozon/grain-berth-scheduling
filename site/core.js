/* The berth queue of gbs/sim.py, line for line, for the browser: hourly grid, berth occupancy stretched by the
   rain stop mask, and the three rules the app runs live. Same inputs give the same waits as Python, to the hour. */
(function (glob) {
  "use strict";
  var EPS = 1e-9;

  function b64bytes(s) {
    if (typeof Buffer !== "undefined") return new Uint8Array(Buffer.from(s, "base64"));
    var bin = atob(s), out = new Uint8Array(bin.length);
    for (var i = 0; i < bin.length; i++) out[i] = bin.charCodeAt(i);
    return out;
  }

  /* export.pack_bits: little bit order inside each byte. */
  function unpackBits(s, n) {
    var by = b64bytes(s), m = new Uint8Array(n);
    for (var i = 0; i < n; i++) m[i] = (by[i >> 3] >> (i & 7)) & 1;
    return m;
  }

  /* service.ready_hour: cargo ready k days before the historical berthing, never before arrival. */
  function fleet(ships, kDays) {
    var n = ships.a.length, r = new Float64Array(n), inf = kDays === null || kDays === undefined || kDays === "inf";
    for (var i = 0; i < n; i++) r[i] = inf ? ships.a[i] : Math.trunc(Math.max(ships.a[i], ships.b[i] - kDays * 24));
    return { n: n, a: ships.a, r: r, p: ships.p, w: ships.w, q: ships.q, t: ships.t, c: ships.c, y: ships.y };
  }

  /* service.finish_time: first hour by which need dry hours have passed from start (past the mask is dry). */
  function finishTime(start, work, mask) {
    var need = Math.ceil(work - EPS);
    if (need <= 0) return start;
    var count = 0, len = mask.length;
    for (var h = start; h < len; h++) {
      if (!mask[h]) { count++; if (count === need) return h + 1; }
    }
    return Math.max(start, len) + (need - count);
  }

  function occupancyEnd(start, i, f, mask) {
    var w0 = Math.ceil(start + f.p[i] - EPS);
    var w1 = finishTime(w0, f.w[i], mask);
    return Math.ceil(w1 + f.q[i] - EPS);
  }

  /* policies._pick: smallest key, then earlier arrival, then lower index. */
  function pick(queue, key, f) {
    var best = queue[0];
    for (var j = 1; j < queue.length; j++) {
      var i = queue[j], ki = key(i), kb = key(best);
      if (ki < kb || (ki === kb && (f.a[i] < f.a[best] || (f.a[i] === f.a[best] && i < best)))) best = i;
    }
    return best;
  }
  var rules = {
    fcfs: function (t, queue) { return queue[0]; },
    spt: function (t, queue, f) { return pick(queue, function (i) { return f.p[i] + f.w[i] + f.q[i]; }, f); },
    maxTons: function (t, queue, f) { return pick(queue, function (i) { return -f.t[i]; }, f); }
  };

  /* sim.simulate without the cap: a berth never stays idle while a ship waits. */
  function simulate(f, nBerths, mask, rule) {
    var n = f.n, i, b;
    var entry = new Float64Array(n);
    for (i = 0; i < n; i++) entry[i] = Math.trunc(Math.max(f.a[i], f.r[i]));
    var orderIn = [];
    for (i = 0; i < n; i++) orderIn.push(i);
    orderIn.sort(function (x, y) { return entry[x] - entry[y] || f.a[x] - f.a[y] || x - y; });
    var freeAt = new Float64Array(nBerths), berthed = new Float64Array(n).fill(-1), done = new Float64Array(n).fill(-1);
    var where = new Int16Array(n).fill(-1), order = [];
    var queue = [], nxt = 0, served = 0, t = 0;
    var byArrival = function (x, y) { return f.a[x] - f.a[y] || x - y; };
    while (served < n) {
      while (nxt < n && entry[orderIn[nxt]] <= t) queue.push(orderIn[nxt++]);
      var free = [];
      for (b = 0; b < nBerths; b++) if (freeAt[b] <= t) free.push(b);
      while (free.length && queue.length) {
        queue.sort(byArrival);
        i = rule(t, queue, f);
        queue.splice(queue.indexOf(i), 1);
        b = free.shift();
        berthed[i] = t; where[i] = b;
        done[i] = occupancyEnd(t, i, f, mask);
        freeAt[b] = done[i];
        served++; order.push(i);
      }
      var next = Infinity;
      for (b = 0; b < nBerths; b++) if (freeAt[b] > t && freeAt[b] < next) next = freeAt[b];
      if (nxt < n && entry[orderIn[nxt]] < next) next = entry[orderIn[nxt]];
      if (next === Infinity) { if (queue.length) throw new Error("ships left in queue with no berth ever free"); break; }
      t = next;
    }
    var wait = new Float64Array(n);
    for (i = 0; i < n; i++) wait[i] = berthed[i] - f.a[i];
    return { wait: wait, berthed: berthed, done: done, berth: where, order: order };
  }

  /* Live rules run in the browser on any setting; every other rule was computed with 3 berths at the
     observed loading speed, so it and its first come first served reference use that setting. */
  var LIVE_RULES = { fcfs: 1, spt: 1, max_tons: 1 };
  function setting(rule, nb, sp) {
    return LIVE_RULES[rule] ? { nb: nb, sp: sp, locked: false } : { nb: 3, sp: 1, locked: true };
  }

  var api = { unpackBits: unpackBits, fleet: fleet, finishTime: finishTime, occupancyEnd: occupancyEnd,
    rules: rules, simulate: simulate, setting: setting, fcfs: rules.fcfs, spt: rules.spt, maxTons: rules.maxTons };
  if (typeof module !== "undefined" && module.exports) module.exports = api; else glob.GBS = api;
})(this);
