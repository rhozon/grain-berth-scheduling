# Which grain ship berths next? Rain, cargo and the berthing order at Paranaguá

Grain ships queue at the anchorage of Paranaguá, Brazil, for the three berths of the East Export Corridor
(212, 213 and 214). Loading stops when it rains. This project replays every grain berthing at the corridor
from 2018 to 2024 (2,248 ships, ANTAQ records) on an hourly grid with the rain measured at the nearest INMET
station, and asks how much of the waiting a different berthing order would save: first come first served,
shortest time at berth first, largest cargo first, cargo ready longest first, a Q-learning agent that picks
among those rules, and a rolling-horizon MILP plan with no rain forecast, a noisy one or the true rain. A plan
that also knows future arrivals gives an approximate ceiling.

Case study page: <https://rhozon.github.io/portfolio/grain-berth-scheduling.html>

## What is in it

| Path | What |
|---|---|
| `tools/fetch_antaq.py` | Reads the needed ANTAQ tables from the Zenodo mirror by HTTP range requests |
| `tools/fetch_inmet.py` | INMET hourly station files for Paraná and Santa Catarina |
| `tools/gate_report.py` | The data gate: corridor counts, port totals, rain coverage (`docs/data-gate.md`) |
| `gbs/data.py` | Corridor grain berthings, rain stoppages per ship, hourly rain (UTC to local; gaps filled from the backup station, then by drawing an hour of the same month and hour from 2018-2021) |
| `gbs/service.py` | Time at berth: overheads, dry loading hours, rain stop mask, cargo readiness |
| `gbs/sim.py` | Event simulation of the anchorage queue and the berths on an hourly grid, with an optional wait cap |
| `gbs/calibrate.py` | Rain rule fitted to the reported rain stoppages; observed against simulated waits |
| `gbs/policies.py` | Dispatching rules |
| `gbs/rolling.py` | Rolling-horizon time-indexed MILP (HiGHS through SciPy) and the ceiling |
| `gbs/rl.py` | Tabular Q-learning that picks the rule at each berthing |
| `gbs/experiments.py` | E1 rules, E2 value of rain information, E3 scenarios, E4 money as a scenario |
| `gbs/export.py` | `site/data.json` for the browser app, with no ship identifier |
| `site/core.js` | The queue in JavaScript, checked against Python to the hour in the tests |
| `site/sim.js`, `site/sim.css` | The app on the case page (`site/index.html` previews it locally) |
| `docs/literature.md` | Literature, the gap as tested, references checked against their DOIs |

## Run it

Python 3.11 or later and Node 18 or later. Data go to `~/data/berth` or `$GBS_DATA`.

```bash
pip install -e ".[dev]"
python -I tools/fetch_antaq.py      # range reads of the needed tables from the mirror
python -I tools/fetch_inmet.py      # INMET yearly zips, 2018-2024
python -m gbs.cli prepare           # ships, stoppages and rain tables (about 1 minute)
python -m gbs.cli calibrate         # rain rule and validation (about 1 minute)
python -m gbs.cli experiments       # E1-E4 (about 1 hour on one core; the ceiling takes most of it)
python -m gbs.export                # site/data.json
pytest -v
```

## Data

- ANTAQ, Estatístico Aquaviário: tables Atracacao, TemposAtracacao, TemposAtracacaoParalisacao, Carga and
  Mercadoria, 2018-2024. The ANTAQ download hosts were offline on 7 December 2026, so the tables were read from
  the unmodified mirror published by Pacheco (2026), Zenodo, doi:10.5281/zenodo.20549160, CC BY 4.0. The
  corridor totals match official figures within 2% (`docs/data-gate.md`). The design planned 2010-2025; the
  mirror covers 2018-2024 in full, so that is the period.
- INMET automatic stations A873 Morretes (29 km from the port) and A851 Itapoá (64 km), hourly rain.

The app data hold, per ship, only hours of arrival and of historical berthing, berth overheads, dry loading
hours, tons rounded to 100 t, cargo and year: no name, IMO number, operator or terminal company.

## How the model works

A ship joins the queue when it has arrived and its cargo is ready. Cargo readiness is not in the records, so it
is a sensitivity: ready k days before the historical berthing, never before arrival, with k in {0, 3, 7, 14, ∞}.
k = 0 means the cargo arrived exactly when the ship berthed in history; k = ∞ means it was ready on arrival.
A berth takes the berthing overhead, then the dry loading hours stretched by the rain stop mask, then the
unberthing overhead. Loading stops in an hour with 0.2 mm or more at A873, plus 2 hours before (rule fitted on
2018-2021 to the reported rain stoppages, checked on 2022-2024). Berths are interchangeable and never idle while
a ship waits. Arrivals are taken as given.

With the historical order and k = 0 no ship can berth before it did in history, so this check tests the time
at berth (overheads, dry loading hours, rain rule), not the queue: the simulated waits by season stay on the
observed ones in both periods (Kolmogorov-Smirnov distance at most 0.03).

## Results

Mean wait in days on the test years 2022-2024 (959 ships), the whole 2018-2024 queue simulated, no cap.

| Cargo ready | First come | Shortest first | Largest first | Q-learning | MILP, no forecast | MILP, true rain | Ceiling |
|---|---|---|---|---|---|---|---|
| at historical berthing (k = 0) | 25.31 | 25.31 | 25.30 | 25.30 | 25.31 | 25.31 | 25.30 |
| 7 days before | 20.24 | 20.06 | 20.33 | 20.08 | 20.14 | 20.12 | 20.03 |
| 14 days before | 15.70 | 15.41 | 15.95 | 15.74 | 15.73 | 15.58 | 15.30 |
| on arrival (k = ∞) | 7.41 | 5.43 | 8.22 | 6.96 | 5.77 | 5.33 | 5.12 |

1. **The queue is not for berths.** With cargo ready only when the ship berthed in history, no
   order moves the mean wait by more than 0.02 days. With cargo ready on arrival, first come first served
   would have cut the mean wait of 2022-2024 from 25.3 to 7.4 days. Cargo reaching the terminal is the likely
   main cause of the rest, but the records cannot separate it from line-up rules, documents, tide windows or
   the ships' own readiness.
2. **Order matters only once cargo is ready.** On arrival, shortest time at berth first saves 2.0 days per
   ship and gets 87% of the ceiling's gain, but it is unfair: 160 ships wait longer than under first come
   first served, by 17 days on average, and the longest wait goes from 47 to 187 days. A cap of three days
   over the first come first served wait brings the longest wait back to 51 days and keeps 0.7 of the 2.0
   days. The cap is a priority, not a hard limit: with every berth busy a ship can pass it, which happened to
   230 of the 959 test-year ships.
3. **Rain information is worth little for the order.** With cargo ready on arrival, the MILP plan that knows
   the rain beats the same plan without a forecast by 0.44 days per ship, and a noisy forecast lands in
   between (gains of 1.67 to 1.99 days across noise levels and seeds, against 1.64 and 2.08). It beats the
   shortest-first rule, which uses no forecast, by only 0.09 days. With cargo 7 days before berthing every
   version gains 0.08 to 0.12 days, and the differences are within the spread between seeds.
4. **Rain matters for capacity.** Giving every year the rain of the driest harvest (2020) or of the wettest
   (2023) moves the first come first served mean wait over 2018-2024 from 5.2 to 8.2 days (cargo ready on
   arrival). One more berth takes it from 6.7 to 1.1 days; loading 10% faster to 3.9.
5. **The Q-learning selector** trained on 2018-2021 gets 0.45 days on the test years, less than a quarter of
   what shortest first gets alone.

In money, as a scenario only: shortest first with cargo ready on arrival saves about 630 ship-days a year,
US$ 6 to 16 million at US$ 10,000 to 25,000 per ship-day.

Every number, including all years, p90, ships made worse and cap violations, is in `results/`.

## Limits

Tide and channel restrictions, equipment failures and hold changes are not modelled as stops; berth 201 (West
Corridor) and the public quay are left out; arrivals are fixed, so a better order cannot change when ships come;
berths are interchangeable; the ceiling is a rolling plan that knows arrivals 30 days ahead and the true rain,
not a proven optimum. The dollar figures are a scenario: ship-days saved times US$ 10,000 to 25,000 per day.

## License

MIT for the code. The data keep the terms of their sources (ANTAQ public data through the CC BY 4.0 mirror;
INMET public data).
