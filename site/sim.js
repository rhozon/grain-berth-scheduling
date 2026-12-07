/* Interactive part of the grain berth scheduling case. Plain JavaScript + Chart.js, from data.json
   (python -m gbs.export). The queue itself is core.js, the line-for-line port of gbs/sim.py. */
(function () {
  'use strict';
  var root = document.getElementById('gbs-app');
  if (!root || !window.GBS) return;
  var G = window.GBS;
  var PT = (document.documentElement.lang || '').toLowerCase().indexOf('pt') === 0;
  var LOC = PT ? 'pt-BR' : 'en-US';
  var COL = { spt: '#0d9488', fcfs: '#c2410c', rolling: '#7c3aed', ceiling: '#0369a1', obs: '#64748b', rain: '#0369a1' };
  var CARGO_COL = ['#0d9488', '#c2410c', '#7c3aed'];
  var RULES = ['fcfs', 'spt', 'max_tons', 'ready_first', 'rl', 'rolling_none', 'rolling_perfect', 'ceiling'];
  var LIVE = { fcfs: 'fcfs', spt: 'spt', max_tons: 'maxTons' };
  var T = PT ? {
    loading: 'Carregando...', failed: 'Não foi possível carregar os dados. Recarregue a página para tentar de novo.',
    tabs: ['Fila ao vivo', 'Comparar regras', 'Valor da informação de chuva', 'Cenários', 'Dados e validação'],
    rule: 'Regra de atracação', year: 'Ano', k: 'Carga pronta antes da atracação histórica', berths: 'Berços', speedL: 'Velocidade de embarque',
    kInf: 'na chegada (sem espera por carga)', kDays: '{k} dias antes', k0: 'só na atracação histórica',
    sp1: 'como foi', sp11: '10% mais rápida', b3: '3 (212, 213, 214)', b4: '4 (um berço a mais)',
    play: 'Rodar', pause: 'Pausar', step: 'Horas por quadro',
    rn: { fcfs: 'Ordem de chegada', spt: 'Menor tempo no berço primeiro', max_tons: 'Maior carga primeiro', ready_first: 'Carga pronta há mais tempo primeiro',
      rl: 'Q-learning (escolhe a regra)', rolling_none: 'Plano MILP sem previsão de chuva', rolling_perfect: 'Plano MILP com a chuva certa', ceiling: 'Teto (chuva e chegadas conhecidas)',
      hist: 'Ordem histórica (registros da ANTAQ)' },
    pre: 'pré-calculada', liveNote: 'Ordem de chegada, menor tempo e maior carga rodam no seu navegador. As outras regras precisam de solver ou treino e vêm pré-calculadas, com 3 berços e a velocidade observada; com elas e com a ordem histórica, berços e velocidade ficam travados nesse cenário, inclusive na referência de ordem de chegada.',
    cMean: 'Espera média no ano', cFcfs: 'Ordem de chegada, mesmo cenário', cObs: 'Espera observada no ano', cQueue: 'Navios na fila agora', cRain: 'Horas paradas por chuva no ano',
    days: 'dias', ships: 'navios',
    lgWait: 'aguardando berço (carga pronta)', lgCargo: 'aguardando carga', lgSoy: 'soja', lgCorn: 'milho', lgMeal: 'farelo', lgStop: 'hora parada por chuva',
    stageNote: 'Fundeadouro à esquerda: cada ponto é um navio que chegou e não atracou. Cheio, a carga já está pronta e ele só espera berço; vazado, ainda espera carga. À direita, os berços do Corredor de Exportação Leste com o progresso do embarque. A faixa de baixo mostra as horas paradas por chuva nos últimos 30 dias.',
    anchor: 'Fundeadouro', berth: 'Berço', stopNow: 'chovendo: embarque parado', dry: 'embarque normal',
    cmpK: 'Carga pronta', cap: 'Teto de espera (ordem de chegada + 3 dias)', capOn: 'com teto', capOff: 'sem teto', period: 'Navios', pTest: 'anos de teste, 2022-2024', pAll: 'todos, 2018-2024',
    cmpT: 'Espera média e p90 por regra (dias)', mean: 'Média', p90: 'p90',
    cmpH: ['Regra', 'Média (d)', 'p90 (d)', 'Máx. (d)', 'Ganho vs chegada (d)', 'Navios piores que na chegada', 'Piora média deles (d)', 'Parte do ganho do teto', 'Violações do teto', 'Teto rompido pela carga'],
    kCurveT: 'Espera média conforme a carga fica pronta mais cedo (anos de teste, sem teto)', kAx: 'Carga pronta antes da atracação histórica', dAx: 'Espera média (dias)', obsL: 'Observado',
    kCurveNote: 'Com a carga pronta só quando o navio de fato atracou (0 dias), nenhuma regra muda a espera: a fila é de carga, não de berço. A ordem passa a importar quando a carga fica pronta antes.',
    rvK: 'Carga pronta', rvT: 'Ganho sobre a ordem de chegada (dias por navio, anos de teste)',
    rvPlan: 'Plano MILP', rvH: ['Regra', 'Previsão de chuva', 'Espera média (d)', 'Ganho vs chegada (d)', 'Navios-dia poupados por ano'],
    rvNone: 'sem previsão', rvPerfect: 'chuva certa', rvNoisy: 'ruidosa, {p}% dos blocos de 6 h trocados (média de 3 sementes)',
    rvNote: 'A diferença entre o plano com a chuva certa e o plano sem previsão é o valor da informação de chuva para a ordem de atracação. A última barra é a regra simples do menor tempo no berço, que não usa previsão.',
    scK: 'Carga pronta', scT: 'Espera média por cenário (dias, todos os navios 2018-2024; cenário não envolve ajuste)', scH: ['Cenário', 'Horas paradas', 'Chegada', 'Menor tempo', 'MILP sem previsão', 'MILP com chuva certa'],
    scN: { reference: 'Referência (chuva observada)', all_years_dry: 'Todo ano com a chuva da safra mais seca ({y})', all_years_wet: 'Todo ano com a chuva da safra mais chuvosa ({y})',
      plus_one_berth: 'Um berço a mais', loading_10pct_faster: 'Embarque 10% mais rápido' },
    rainT: 'Horas de embarque paradas por chuva na safra (mar-jul), por ano', mm: '% das horas',
    usdT: 'Em dinheiro, como cenário', usdH: ['Carga pronta', 'Regra', 'Navios-dia poupados por ano', 'US$ por ano (baixo)', 'US$ por ano (alto)'],
    usdNote: 'Cenário, não estimativa: navios-dia poupados vezes uma faixa de US$ {lo} a {hi} por navio-dia, ordem de grandeza do custo diário de um graneleiro parado. Anos de teste, sem teto.',
    gateT: 'Navios de grãos no Corredor de Exportação Leste por ano', gateH: ['Ano', 'Navios', 'Soja Mt', 'Milho Mt', 'Farelo Mt', 'Espera média (d)', 'p90 (d)', 'Horas paradas por chuva por navio'],
    offT: 'Conferência com números oficiais', offH: ['Item', 'Oficial (Mt)', 'Espelho ANTAQ (Mt)', 'Diferença'],
    offN: { corridor_2019: 'Soja, milho e farelo nos terminais do corredor, 2019', corn_2019: 'Milho embarcado, 2019', corn_2020: 'Milho embarcado, 2020',
      soy_2021: 'Soja embarcada, 2021', soy_2022: 'Soja embarcada, 2022', meal_2019: 'Farelo de soja, 2019' },
    valT: 'Espera observada e simulada (dias)', valH: ['Simulação', 'Período', 'Safra', 'Observada', 'Simulada', 'p90 obs.', 'p90 sim.', 'KS'],
    valN: { historical_order_k0: 'Ordem histórica, carga pronta na atracação', fcfs_k0: 'Chegada, carga na atracação', fcfs_k3: 'Chegada, carga 3 dias antes',
      fcfs_k7: 'Chegada, carga 7 dias antes', fcfs_k14: 'Chegada, carga 14 dias antes', fcfs_kinf: 'Chegada, carga pronta na chegada' },
    fit: 'ajuste 2018-2021', test: 'teste 2022-2024', harvest: 'safra (mar-jul)', off: 'entressafra',
    calT: 'Regra de chuva calibrada', calS: 'Para o embarque quando chove {th} mm ou mais na hora, mais {pre} h antes e {post} h depois. Erro quadrático médio das horas paradas por navio: {fit} h no ajuste e {te} h no teste (correlação {cf} e {ct}).',
    valNote: 'A ordem histórica com a carga pronta só na atracação reproduz a espera observada nos dois períodos. Com a carga pronta na chegada, a espera cai para poucos dias: a maior parte da espera observada não é falta de berço.'
  } : {
    loading: 'Loading...', failed: 'Could not load the data. Reload the page to try again.',
    tabs: ['Live queue', 'Compare rules', 'Value of rain information', 'Scenarios', 'Data and validation'],
    rule: 'Berthing rule', year: 'Year', k: 'Cargo ready before the historical berthing', berths: 'Berths', speedL: 'Loading speed',
    kInf: 'on arrival (no wait for cargo)', kDays: '{k} days before', k0: 'only at the historical berthing',
    sp1: 'as observed', sp11: '10% faster', b3: '3 (212, 213, 214)', b4: '4 (one more berth)',
    play: 'Play', pause: 'Pause', step: 'Hours per frame',
    rn: { fcfs: 'First come, first served', spt: 'Shortest time at berth first', max_tons: 'Largest cargo first', ready_first: 'Cargo ready longest first',
      rl: 'Q-learning (picks the rule)', rolling_none: 'MILP plan, no rain forecast', rolling_perfect: 'MILP plan, true rain', ceiling: 'Ceiling (rain and arrivals known)',
      hist: 'Historical order (ANTAQ records)' },
    pre: 'precomputed', liveNote: 'First come first served, shortest first and largest first run in your browser. The other rules need a solver or training and are precomputed, with 3 berths and the observed loading speed; with them and with the historical order, berths and speed are locked to that setting, the first come first served reference included.',
    cMean: 'Mean wait in the year', cFcfs: 'First come first served, same setting', cObs: 'Observed wait in the year', cQueue: 'Ships waiting now', cRain: 'Hours stopped by rain in the year',
    days: 'days', ships: 'ships',
    lgWait: 'waiting for a berth (cargo ready)', lgCargo: 'waiting for cargo', lgSoy: 'soybeans', lgCorn: 'corn', lgMeal: 'soybean meal', lgStop: 'hour stopped by rain',
    stageNote: 'Anchorage on the left: each dot is a ship that has arrived and not berthed. Filled, its cargo is ready and it only waits for a berth; hollow, it still waits for cargo. On the right, the berths of the East Export Corridor with loading progress. The strip at the bottom shows the hours stopped by rain over the last 30 days.',
    anchor: 'Anchorage', berth: 'Berth', stopNow: 'raining: loading stopped', dry: 'loading',
    cmpK: 'Cargo ready', cap: 'Wait cap (first come first served + 3 days)', capOn: 'with cap', capOff: 'no cap', period: 'Ships', pTest: 'test years, 2022-2024', pAll: 'all, 2018-2024',
    cmpT: 'Mean and p90 wait by rule (days)', mean: 'Mean', p90: 'p90',
    cmpH: ['Rule', 'Mean (d)', 'p90 (d)', 'Max (d)', 'Gain vs first come (d)', 'Ships worse than first come', 'Their mean loss (d)', 'Share of ceiling gain', 'Cap violations', 'Cap broken by cargo'],
    kCurveT: 'Mean wait as cargo is ready earlier (test years, no cap)', kAx: 'Cargo ready before the historical berthing', dAx: 'Mean wait (days)', obsL: 'Observed',
    kCurveNote: 'With cargo ready only when the ship actually berthed (0 days), no rule changes the wait: the queue is for cargo, not for berths. Order starts to matter when cargo is ready earlier.',
    rvK: 'Cargo ready', rvT: 'Gain over first come first served (days per ship, test years)',
    rvPlan: 'MILP plan', rvH: ['Rule', 'Rain forecast', 'Mean wait (d)', 'Gain vs first come (d)', 'Ship-days saved per year'],
    rvNone: 'none', rvPerfect: 'true rain', rvNoisy: 'noisy, {p}% of 6 h blocks flipped (mean of 3 seeds)',
    rvNote: 'The gap between the plan that knows the rain and the plan with no forecast is what rain information is worth for the berthing order. The last bar is the simple shortest-first rule, which uses no forecast.',
    scK: 'Cargo ready', scT: 'Mean wait by scenario (days, all ships 2018-2024; scenarios involve no fitting)', scH: ['Scenario', 'Hours stopped', 'First come', 'Shortest first', 'MILP, no forecast', 'MILP, true rain'],
    scN: { reference: 'Reference (observed rain)', all_years_dry: 'Every year gets the rain of the driest harvest ({y})', all_years_wet: 'Every year gets the rain of the wettest harvest ({y})',
      plus_one_berth: 'One more berth', loading_10pct_faster: 'Loading 10% faster' },
    rainT: 'Loading hours stopped by rain in the harvest (Mar-Jul), by year', mm: '% of hours',
    usdT: 'In money, as a scenario', usdH: ['Cargo ready', 'Rule', 'Ship-days saved per year', 'US$ per year (low)', 'US$ per year (high)'],
    usdNote: 'A scenario, not an estimate: ship-days saved times a range of US$ {lo} to {hi} per ship-day, the order of magnitude of the daily cost of an idle bulk carrier. Test years, no cap.',
    gateT: 'Grain ships at the East Export Corridor by year', gateH: ['Year', 'Ships', 'Soy Mt', 'Corn Mt', 'Meal Mt', 'Mean wait (d)', 'p90 (d)', 'Rain stop hours per ship'],
    offT: 'Check against official figures', offH: ['Item', 'Official (Mt)', 'ANTAQ mirror (Mt)', 'Difference'],
    offN: { corridor_2019: 'Soy, corn and meal through the corridor terminals, 2019', corn_2019: 'Corn shipped, 2019', corn_2020: 'Corn shipped, 2020',
      soy_2021: 'Soybeans shipped, 2021', soy_2022: 'Soybeans shipped, 2022', meal_2019: 'Soybean meal, 2019' },
    valT: 'Observed and simulated wait (days)', valH: ['Simulation', 'Period', 'Season', 'Observed', 'Simulated', 'p90 obs.', 'p90 sim.', 'KS'],
    valN: { historical_order_k0: 'Historical order, cargo ready at berthing', fcfs_k0: 'First come, cargo at berthing', fcfs_k3: 'First come, cargo 3 days before',
      fcfs_k7: 'First come, cargo 7 days before', fcfs_k14: 'First come, cargo 14 days before', fcfs_kinf: 'First come, cargo ready on arrival' },
    fit: 'fit 2018-2021', test: 'test 2022-2024', harvest: 'harvest (Mar-Jul)', off: 'off season',
    calT: 'Calibrated rain rule', calS: 'Loading stops when {th} mm or more falls in the hour, plus {pre} h before and {post} h after. Root mean squared error of stop hours per ship: {fit} h in the fit and {te} h in the test (correlation {cf} and {ct}).',
    valNote: 'The historical order with cargo ready only at berthing reproduces the observed wait in both periods. With cargo ready on arrival, the wait drops to a few days: most of the observed wait is not a shortage of berths.'
  };

  // ------------------------------------------------------------ helpers
  function el(tag, attrs, kids) {
    var x = document.createElement(tag);
    if (attrs) for (var k in attrs) {
      if (k === 'text') x.textContent = attrs[k];
      else if (k.slice(0, 2) === 'on') x.addEventListener(k.slice(2), attrs[k]);
      else x.setAttribute(k, attrs[k]);
    }
    (kids || []).forEach(function (c) { if (c != null) x.appendChild(typeof c === 'string' ? document.createTextNode(c) : c); });
    return x;
  }
  function num(v, d) { return v == null || !isFinite(v) ? 'n/a' : Number(v).toLocaleString(LOC, { minimumFractionDigits: d, maximumFractionDigits: d }); }
  function pct(v, d) {
    if (v == null || !isFinite(v)) return 'n/a';
    d = d === undefined ? 0 : d;
    var x = 100 * v; if (Math.abs(x) < 0.5 * Math.pow(10, -d)) x = 0;
    return num(x, d) + '%';
  }
  function fill(s, o) { return s.replace(/\{(\w+)\}/g, function (_, k) { return o[k]; }); }
  function ctl(label, input) { return el('label', { 'class': 'gbs-ctl' }, [el('span', { text: label }), input]); }
  function select(opts, val, on) {
    var s = el('select', { onchange: function () { on(s.value); } });
    opts.forEach(function (o) { var op = el('option', { value: o[0], text: o[1] }); if (String(o[0]) === String(val)) op.selected = true; s.appendChild(op); });
    return s;
  }
  function card(l, v, s) { return el('div', { 'class': 'gbs-card' }, [el('div', { 'class': 'gbs-card-l', text: l }), el('div', { 'class': 'gbs-card-v', text: v }), s ? el('div', { 'class': 'gbs-card-s', text: s }) : null]); }
  function table(head, rows) {
    var t = el('table', { 'class': 'gbs-table' }), th = el('tr');
    head.forEach(function (h) { th.appendChild(el('th', { text: h })); });
    t.appendChild(el('thead', null, [th]));
    var tb = el('tbody');
    rows.forEach(function (r) { var tr = el('tr'); r.forEach(function (c) { tr.appendChild(el('td', { text: c })); }); tb.appendChild(tr); });
    t.appendChild(tb);
    return t;
  }
  var charts = {};
  function chart(id, holder, cfg) {
    if (charts[id]) charts[id].destroy();
    var box = el('div', { 'class': 'gbs-chart' }), cv = el('canvas');
    box.appendChild(cv); holder.appendChild(box);
    cfg.options = cfg.options || {};
    cfg.options.responsive = true; cfg.options.maintainAspectRatio = false; cfg.options.animation = false; cfg.options.locale = LOC;
    charts[id] = new Chart(cv, cfg);
    return charts[id];
  }
  function kLabel(k) { return k === 'inf' ? T.kInf : k === '0' || k === 0 ? T.k0 : fill(T.kDays, { k: k }); }
  function mean(a) { var s = 0; for (var i = 0; i < a.length; i++) s += a[i]; return a.length ? s / a.length : NaN; }

  // ------------------------------------------------------------ state
  var D, MASK, S = { tab: 0, rule: 'spt', year: 2023, k: 'inf', nb: 3, sp: 1, t: 0, step: 6, playing: false, cmpK: 'inf', cap: 'nocap', grp: 'test', rvK: 'inf', scK: 'inf' };
  var RUN = null, FC = null, timer = null, body, tabsBox;

  function yearStart(y) { return Math.round((Date.UTC(y, 0, 1) - Date.UTC(2018, 0, 1)) / 3600000); }

  /* Berths for a precomputed order: each ship to the first free berth when it berths. */
  function replay(f, berthed, nb) {
    var n = f.n, idx = [], done = new Float64Array(n), where = new Int16Array(n), freeAt = new Float64Array(nb), i, b;
    for (i = 0; i < n; i++) idx.push(i);
    idx.sort(function (x, y) { return berthed[x] - berthed[y] || x - y; });
    idx.forEach(function (i) {
      var best = -1;
      for (b = 0; b < nb; b++) if (freeAt[b] <= berthed[i]) { best = b; break; }
      if (best < 0) { best = 0; for (b = 1; b < nb; b++) if (freeAt[b] < freeAt[best]) best = b; }
      done[i] = G.occupancyEnd(berthed[i], i, f, MASK);
      where[i] = best; freeAt[best] = done[i];
    });
    return { berthed: berthed, done: done, berth: where };
  }

  function fleetFor(k, sp) {
    var f = G.fleet(D.ships, k === 'inf' ? null : Number(k));
    if (sp !== 1) { var w = new Float64Array(f.n); for (var i = 0; i < f.n; i++) w[i] = D.ships.w[i] / sp; f.w = w; }
    return f;
  }

  function compute() {
    var st = G.setting(S.rule, S.nb, S.sp), f = fleetFor(S.k, st.sp), r;
    FC = G.simulate(f, st.nb, MASK, G.rules.fcfs);
    if (LIVE[S.rule]) r = G.simulate(f, st.nb, MASK, G.rules[LIVE[S.rule]]);
    else if (S.rule === 'hist') r = replay(f, Float64Array.from(D.ships.b), st.nb);
    else {
      var w = D.waits[S.k][S.rule], b = new Float64Array(f.n);
      for (var i = 0; i < f.n; i++) b[i] = D.ships.a[i] + w[i];
      r = replay(f, b, 3);
    }
    RUN = { f: f, r: r, nb: st.nb };
    if (nbSel) { nbSel.disabled = spSel.disabled = st.locked; nbSel.value = String(st.nb); spSel.value = String(st.sp); }
  }

  // ------------------------------------------------------------ live queue
  var stage, cardsBox, clock, slider, playBtn, nbSel, spSel;
  function yearWaits(r, y) {
    var out = [];
    for (var i = 0; i < D.ships.a.length; i++) if (D.ships.y[i] === y) out.push((r.berthed[i] - D.ships.a[i]) / 24);
    return out;
  }
  function drawCards() {
    var y = S.year, obs = [];
    for (var i = 0; i < D.ships.a.length; i++) if (D.ships.y[i] === y) obs.push((D.ships.b[i] - D.ships.a[i]) / 24);
    var y0 = yearStart(y), y1 = yearStart(y + 1), stop = 0;
    for (var h = y0; h < y1; h++) stop += MASK[h];
    cardsBox.innerHTML = '';
    [card(T.cMean, num(mean(yearWaits(RUN.r, y)), 1) + ' ' + T.days, T.rn[S.rule]),
      card(T.cFcfs, num(mean(yearWaits(FC, y)), 1) + ' ' + T.days),
      card(T.cObs, num(mean(obs), 1) + ' ' + T.days, obs.length + ' ' + T.ships),
      card(T.cRain, num(stop, 0), pct(stop / (y1 - y0), 0))].forEach(function (c) { cardsBox.appendChild(c); });
  }
  function draw() {
    if (!stage) return;
    var W = stage.clientWidth || 600, H = W < 500 ? 300 : 260, dpr = window.devicePixelRatio || 1;
    if (stage.width !== Math.round(W * dpr) || stage.height !== Math.round(H * dpr)) { stage.width = Math.round(W * dpr); stage.height = Math.round(H * dpr); stage.style.height = H + 'px'; }
    var c = stage.getContext('2d'); c.setTransform(dpr, 0, 0, dpr, 0, 0); c.clearRect(0, 0, W, H);
    var t = S.t, f = RUN.f, r = RUN.r, nb = RUN.nb, n = f.n, i;
    var ink = getComputedStyle(root).color || '#334155';
    var stripH = 34, top = 22, splitX = Math.round(W * (W < 500 ? 0.48 : 0.55));
    c.font = '600 12px "Source Sans 3", sans-serif'; c.fillStyle = ink;
    c.fillText(T.anchor, 8, 15); c.fillText(T.berth + 's', splitX + 8, 15);
    // anchorage
    var waiting = [];
    for (i = 0; i < n; i++) if (f.a[i] <= t && r.berthed[i] > t) waiting.push(i);
    waiting.sort(function (x, y) { return f.a[x] - f.a[y]; });
    var dot = W < 500 ? 9 : 11, cols = Math.max(1, Math.floor((splitX - 16) / dot)), maxRows = Math.floor((H - stripH - top - 12) / dot);
    waiting.slice(0, cols * maxRows).forEach(function (s, j) {
      var x = 8 + (j % cols) * dot + dot / 2, y = top + 6 + Math.floor(j / cols) * dot + dot / 2;
      c.beginPath(); c.arc(x, y, dot / 2 - 1.5, 0, 2 * Math.PI);
      if (f.r[s] <= t) { c.fillStyle = CARGO_COL[f.c[s]]; c.fill(); } else { c.strokeStyle = CARGO_COL[f.c[s]]; c.lineWidth = 1.5; c.stroke(); }
    });
    c.fillStyle = ink; c.font = '500 11px "IBM Plex Mono", monospace';
    c.fillText(waiting.length + ' ' + T.ships, 8, H - stripH - 6);
    // berths
    var bh = (H - stripH - top - 12) / nb;
    for (var b = 0; b < nb; b++) {
      var y0 = top + 4 + b * bh, bw = W - splitX - 16;
      c.strokeStyle = 'rgba(127,127,127,.45)'; c.lineWidth = 1; c.strokeRect(splitX + 8, y0, bw, bh - 6);
      c.fillStyle = ink; c.font = '500 11px "IBM Plex Mono", monospace';
      c.fillText(b < 3 ? D.meta.berths[b] : '+1', splitX + 12, y0 + 14);
      for (i = 0; i < n; i++) {
        if (r.berth[i] === b && r.berthed[i] <= t && t < r.done[i]) {
          var p = (t - r.berthed[i]) / Math.max(1, r.done[i] - r.berthed[i]);
          c.fillStyle = CARGO_COL[f.c[i]]; c.globalAlpha = 0.25; c.fillRect(splitX + 46, y0 + 6, bw - 44, bh - 18);
          c.globalAlpha = 1; c.fillRect(splitX + 46, y0 + 6, (bw - 44) * p, bh - 18);
          c.fillStyle = ink; c.fillText(num(f.t[i] / 1000, 0) + ' kt', splitX + 50, y0 + bh - 16);
          break;
        }
      }
    }
    // rain strip, last 30 days
    var sy = H - stripH + 6, span = 24 * 30, x0 = 8, sw = W - 16;
    c.fillStyle = 'rgba(127,127,127,.12)'; c.fillRect(x0, sy, sw, stripH - 12);
    c.fillStyle = COL.rain;
    for (var h = Math.max(0, t - span); h < t; h++) if (MASK[h]) c.fillRect(x0 + sw * (h - (t - span)) / span, sy, Math.max(1, sw / span), stripH - 12);
    c.fillStyle = ink; c.font = '500 11px "Source Sans 3", sans-serif';
    c.textAlign = 'right'; c.fillText(MASK[t] ? T.stopNow : T.dry, x0 + sw, sy - 3); c.textAlign = 'left';
    var d = new Date(Date.UTC(2018, 0, 1) + t * 3600000);
    clock.textContent = d.toISOString().slice(0, 10) + ' ' + d.toISOString().slice(11, 13) + 'h';
    slider.value = String(t - yearStart(S.year));
  }
  function stop() { S.playing = false; if (timer) { clearInterval(timer); timer = null; } if (playBtn) playBtn.textContent = T.play; }
  function play() {
    if (S.playing) { stop(); return; }
    S.playing = true; playBtn.textContent = T.pause;
    timer = setInterval(function () {
      S.t += S.step;
      if (S.t >= yearStart(S.year + 1)) { S.t = yearStart(S.year + 1) - 1; stop(); }
      draw();
    }, 60);
  }
  function liveTab() {
    var ruleOpts = ['fcfs', 'spt', 'max_tons'].map(function (x) { return [x, T.rn[x]]; })
      .concat(['hist'].map(function (x) { return [x, T.rn[x]]; }))
      .concat(['rl', 'rolling_none', 'rolling_perfect', 'ceiling'].map(function (x) { return [x, T.rn[x] + ' (' + T.pre + ')']; }));
    var years = D.meta.years.map(function (y) { return [y, String(y)]; });
    var ks = D.meta.kDays.map(function (k) { return [String(k), kLabel(String(k))]; });
    body.appendChild(el('div', { 'class': 'gbs-ctls' }, [
      ctl(T.rule, select(ruleOpts, S.rule, function (v) { S.rule = v; refresh(); })),
      ctl(T.year, select(years, S.year, function (v) { S.year = Number(v); S.t = yearStart(S.year); refresh(); })),
      ctl(T.k, select(ks, S.k, function (v) { S.k = v; refresh(); })),
      ctl(T.berths, nbSel = select([[3, T.b3], [4, T.b4]], S.nb, function (v) { S.nb = Number(v); refresh(); })),
      ctl(T.speedL, spSel = select([[1, T.sp1], [1.1, T.sp11]], S.sp, function (v) { S.sp = Number(v); refresh(); }))]));
    body.appendChild(el('p', { 'class': 'gbs-note', text: T.liveNote }));
    cardsBox = el('div', { 'class': 'gbs-cards' }); body.appendChild(cardsBox);
    playBtn = el('button', { 'class': 'main', type: 'button', text: T.play, onclick: play });
    clock = el('span', { 'class': 'gbs-clock' });
    slider = el('input', { type: 'range', min: '0', max: String(yearStart(S.year + 1) - yearStart(S.year) - 1), step: '1', 'aria-label': T.year,
      oninput: function () { S.t = yearStart(S.year) + Number(slider.value); draw(); } });
    body.appendChild(el('div', { 'class': 'gbs-btns' }, [playBtn,
      select([[1, '1 h'], [6, '6 h'], [24, '24 h'], [72, '72 h']], S.step, function (v) { S.step = Number(v); }), slider, clock]));
    stage = el('canvas', { 'class': 'gbs-stage', role: 'img', 'aria-label': T.stageNote });
    body.appendChild(stage);
    var lg = el('div', { 'class': 'gbs-legend' });
    [[CARGO_COL[0], T.lgSoy], [CARGO_COL[1], T.lgCorn], [CARGO_COL[2], T.lgMeal]].forEach(function (x) {
      lg.appendChild(el('span', null, [el('i', { style: 'background:' + x[0] }), x[1]]));
    });
    lg.appendChild(el('span', null, [el('i', { style: 'background:#475569' }), T.lgWait]));
    lg.appendChild(el('span', null, [el('i', { 'class': 'hollow', style: 'border-color:#475569' }), T.lgCargo]));
    lg.appendChild(el('span', null, [el('i', { 'class': 'sq', style: 'background:' + COL.rain }), T.lgStop]));
    body.appendChild(lg);
    body.appendChild(el('p', { 'class': 'gbs-note', text: T.stageNote }));
    function refresh() {
      stop(); compute();
      slider.max = String(yearStart(S.year + 1) - yearStart(S.year) - 1);
      if (S.t < yearStart(S.year) || S.t >= yearStart(S.year + 1)) S.t = yearStart(S.year);
      drawCards(); draw();
    }
    if (S.t < yearStart(S.year) || S.t >= yearStart(S.year + 1)) S.t = yearStart(S.year) + 24 * 120;
    compute(); drawCards(); draw();
  }

  // ------------------------------------------------------------ compare rules
  function cmpTab() {
    var ks = Object.keys(D.main).map(function (k) { return [k, kLabel(k)]; });
    var holder = el('div');
    body.appendChild(el('div', { 'class': 'gbs-ctls' }, [
      ctl(T.cmpK, select(ks, S.cmpK, function (v) { S.cmpK = v; drawCmp(); })),
      ctl(T.cap, select([['nocap', T.capOff], ['cap', T.capOn]], S.cap, function (v) { S.cap = v; drawCmp(); })),
      ctl(T.period, select([['test', T.pTest], ['all', T.pAll]], S.grp, function (v) { S.grp = v; drawCmp(); }))]));
    body.appendChild(holder);
    function drawCmp() {
      holder.innerHTML = '';
      var m = D.main[S.cmpK][S.cap];
      chart('cmp', holder, { type: 'bar', data: { labels: RULES.map(function (x) { return T.rn[x]; }), datasets: [
        { label: T.mean, data: RULES.map(function (x) { return m[x][S.grp].mean_wait_d; }), backgroundColor: COL.spt, borderRadius: 4 },
        { label: T.p90, data: RULES.map(function (x) { return m[x][S.grp].p90_wait_d; }), backgroundColor: COL.ceiling, borderRadius: 4 }] },
        options: { indexAxis: 'y', plugins: { title: { display: true, text: T.cmpT } },
          scales: { x: { title: { display: true, text: T.dAx } }, y: { ticks: { autoSkip: false, font: { size: 11 } } } } } });
      holder.appendChild(table(T.cmpH, RULES.map(function (x) {
        var r = m[x][S.grp];
        return [T.rn[x], num(r.mean_wait_d, 2), num(r.p90_wait_d, 1), num(r.max_wait_d, 1), num(r.gain_vs_fcfs_d, 2), String(r.n_worse_than_fcfs),
          num(r.mean_worsening_d, 2), x === 'fcfs' ? '0%' : pct(r.share_of_ceiling_gain, 0), S.cap === 'cap' ? String(r.cap_violations) : 'n/a',
          S.cap === 'cap' ? String(r.cap_breached_by_readiness) : 'n/a'];
      })));
    }
    drawCmp();
    // k curve
    var kk = Object.keys(D.main), obs = [];
    for (var i = 0; i < D.ships.a.length; i++) if (D.meta.test.indexOf(D.ships.y[i]) >= 0) obs.push((D.ships.b[i] - D.ships.a[i]) / 24);
    var ob = mean(obs), kc = el('div');
    body.appendChild(kc);
    function ln(rule, color) { return { label: T.rn[rule], data: kk.map(function (k) { return D.main[k].nocap[rule].test.mean_wait_d; }), borderColor: color, backgroundColor: color, borderWidth: 2, pointRadius: 3 }; }
    chart('kc', kc, { type: 'line', data: { labels: kk.map(function (k) { return k === 'inf' ? '∞' : k; }), datasets: [
      ln('fcfs', COL.fcfs), ln('spt', COL.spt), ln('rolling_perfect', COL.rolling), ln('ceiling', COL.ceiling),
      { label: T.obsL, data: kk.map(function () { return ob; }), borderColor: COL.obs, borderDash: [5, 4], borderWidth: 2, pointRadius: 0 }] },
      options: { plugins: { title: { display: true, text: T.kCurveT } },
        scales: { x: { title: { display: true, text: T.kAx + ' (' + T.days + ')' } }, y: { title: { display: true, text: T.dAx }, beginAtZero: true } } } });
    body.appendChild(el('p', { 'class': 'gbs-say', text: T.kCurveNote }));
  }

  // ------------------------------------------------------------ rain information
  function rainTab() {
    var holder = el('div');
    body.appendChild(el('div', { 'class': 'gbs-ctls' }, [ctl(T.rvK, select(Object.keys(D.rainValue).map(function (k) { return [k, kLabel(k)]; }), S.rvK, function (v) { S.rvK = v; drawRv(); }))]));
    body.appendChild(holder);
    function drawRv() {
      holder.innerHTML = '';
      var R = D.rainValue[S.rvK], rows = [], labels = [], vals = [], yrs = D.meta.test.length;
      function add(label, ms) {
        var g = mean(ms.map(function (m) { return m.test.gain_vs_fcfs_d; })), w = mean(ms.map(function (m) { return m.test.mean_wait_d; })),
          sd = mean(ms.map(function (m) { return m.test.ship_days_saved; })) / yrs;
        rows.push([T.rvPlan, label, num(w, 2), num(g, 2), num(sd, 0)]); labels.push(label); vals.push(g);
      }
      add(T.rvNone, [R.none]);
      [0.3, 0.2, 0.1].forEach(function (p) {
        var ms = Object.keys(R).filter(function (k) { return k.indexOf('noisy_p' + p + '_') === 0; }).map(function (k) { return R[k]; });
        if (ms.length) add(fill(T.rvNoisy, { p: Math.round(p * 100) }), ms);
      });
      add(T.rvPerfect, [R.perfect]);
      var sp = D.main[S.rvK] && D.main[S.rvK].nocap.spt.test;
      if (sp) { rows.push([T.rn.spt, '', num(sp.mean_wait_d, 2), num(sp.gain_vs_fcfs_d, 2), num(sp.ship_days_saved / yrs, 0)]); labels.push(T.rn.spt); vals.push(sp.gain_vs_fcfs_d); }
      chart('rv', holder, { type: 'bar', data: { labels: labels, datasets: [{ label: T.rvT, data: vals, borderRadius: 4,
        backgroundColor: vals.map(function (v, i) { return sp && i === vals.length - 1 ? COL.spt : COL.rolling; }) }] },
        options: { indexAxis: 'y', plugins: { legend: { display: false }, title: { display: true, text: T.rvT } },
          scales: { x: { title: { display: true, text: T.days } }, y: { ticks: { autoSkip: false, font: { size: 11 } } } } } });
      holder.appendChild(table(T.rvH, rows));
    }
    drawRv();
    body.appendChild(el('p', { 'class': 'gbs-say', text: T.rvNote }));
  }

  // ------------------------------------------------------------ scenarios
  function scenTab() {
    var Sc = D.scenarios, holder = el('div'), ks = Object.keys(Sc).filter(function (k) { return k !== 'rain'; });
    body.appendChild(el('div', { 'class': 'gbs-ctls' }, [ctl(T.scK, select(ks.map(function (k) { return [k, kLabel(k)]; }), S.scK, function (v) { S.scK = v; drawSc(); }))]));
    body.appendChild(holder);
    function drawSc() {
      holder.innerHTML = '';
      var X = Sc[S.scK];
      holder.appendChild(el('h4', { text: T.scT }));
      holder.appendChild(table(T.scH, Object.keys(X).map(function (s) {
        var nm = fill(T.scN[s] || s, { y: s === 'all_years_dry' ? Sc.rain.dry_year : Sc.rain.wet_year });
        return [nm, pct(X[s].stop_share, 1)].concat(['fcfs', 'spt', 'rolling_none', 'rolling_perfect'].map(function (r) { return num(X[s][r].vs_own_fcfs.all.mean_wait_d, 2); }));
      })));
    }
    drawSc();
    var am = Sc.rain.harvest_stop_share || Sc.rain.annual_mm, ys = Object.keys(am), rc = el('div');
    body.appendChild(rc);
    chart('rain', rc, { type: 'bar', data: { labels: ys, datasets: [{ label: T.rainT, data: ys.map(function (y) { return Sc.rain.harvest_stop_share ? 100 * am[y] : am[y]; }), backgroundColor: COL.rain, borderRadius: 4 }] },
      options: { plugins: { legend: { display: false }, title: { display: true, text: T.rainT } }, scales: { y: { title: { display: true, text: T.mm } } } } });
    var U = D.dollars;
    body.appendChild(el('h4', { text: T.usdT }));
    body.appendChild(table(T.usdH, U.rows.filter(function (r) { return ['spt', 'rolling_perfect', 'ceiling'].indexOf(r.rule) >= 0 && ['7', '14', 'inf'].indexOf(r.k) >= 0; }).map(function (r) {
      return [kLabel(r.k), T.rn[r.rule], num(r.ship_days_saved_per_year, 0), num(r.usd_low / 1e6, 1) + ' M', num(r.usd_high / 1e6, 1) + ' M'];
    })));
    body.appendChild(el('p', { 'class': 'gbs-note', text: fill(T.usdNote, { lo: num(U.usd_per_ship_day[0], 0), hi: num(U.usd_per_ship_day[1], 0) }) }));
  }

  // ------------------------------------------------------------ data and validation
  function dataTab() {
    body.appendChild(el('h4', { text: T.gateT }));
    body.appendChild(table(T.gateH, D.gate.years.map(function (r) {
      return [String(r.year), String(r.ships), num(r.soy_mt, 2), num(r.corn_mt, 2), num(r.meal_mt, 2), num(r.mean_wait_d, 1), num(r.p90_wait_d, 1), num(r.mean_rain_stop_h, 1)];
    })));
    body.appendChild(el('h4', { text: T.offT }));
    body.appendChild(table(T.offH, D.gate.official.map(function (r) {
      return [T.offN[r.item] || r.item, num(r.official_mt, 2), num(r.mirror_mt, 2), pct(r.mirror_mt / r.official_mt - 1, 1)];
    })));
    var C = D.meta.calibration;
    body.appendChild(el('h4', { text: T.calT }));
    body.appendChild(el('p', { 'class': 'gbs-note', text: fill(T.calS, { th: num(C.rule.theta_mm, 1), pre: C.rule.pre_h, post: C.rule.post_h,
      fit: num(C.rmse_h_fit, 1), te: num(C.rmse_h_test, 1), cf: num(C.corr_fit, 2), ct: num(C.corr_test, 2) }) }));
    body.appendChild(el('h4', { text: T.valT }));
    var rows = [];
    Object.keys(D.validation).forEach(function (run) {
      ['fit', 'test'].forEach(function (p) {
        ['harvest', 'off'].forEach(function (s) {
          var v = D.validation[run][p][s];
          rows.push([T.valN[run] || run, T[p], T[s], num(v.obs_mean_d, 1), num(v.sim_mean_d, 1), num(v.obs_p90_d, 1), num(v.sim_p90_d, 1), num(v.ks, 2)]);
        });
      });
    });
    body.appendChild(table(T.valH, rows));
    body.appendChild(el('p', { 'class': 'gbs-say', text: T.valNote }));
  }

  // ------------------------------------------------------------ shell
  function render() {
    stop();
    Object.keys(charts).forEach(function (k) { charts[k].destroy(); delete charts[k]; });
    stage = null;
    Array.prototype.forEach.call(tabsBox.children, function (b, i) { b.className = i === S.tab ? 'on' : ''; });
    body.innerHTML = '';
    [liveTab, cmpTab, rainTab, scenTab, dataTab][S.tab]();
  }
  function build() {
    root.innerHTML = '';
    tabsBox = el('div', { 'class': 'gbs-tabs', role: 'tablist' });
    T.tabs.forEach(function (name, i) { tabsBox.appendChild(el('button', { type: 'button', role: 'tab', text: name, onclick: function () { S.tab = i; render(); } })); });
    body = el('div');
    root.appendChild(tabsBox); root.appendChild(body);
    window.addEventListener('resize', function () { if (stage) draw(); });
  }

  root.textContent = T.loading;
  fetch(root.getAttribute('data-src')).then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); }).then(function (d) {
    D = d; MASK = G.unpackBits(D.mask, D.maskLen); build(); render();
  }).catch(function (e) { if (window.console) console.error(e); root.textContent = T.failed; });
})();
