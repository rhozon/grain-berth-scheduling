# Data gate

The official ANTAQ download hosts were offline on 7 December 2026 (`web.antaq.gov.br` HTTP 522, `ea.antaq.gov.br` HTTP 502,
`web3.antaq.gov.br` no longer resolves). The raw ANTAQ tables were read instead from the mirror published with
Pacheco (2026), Zenodo record 20549767 (doi:10.5281/zenodo.20549160, CC-BY-4.0), which redistributes them unmodified.
`tools/fetch_antaq.py` reads only the needed members of that archive.

## Fields

Every corridor berthing has `Data Chegada` (arrival at the port anchorage), `Data Atracação`, `Data Início Operação`,
`Data Término Operação` and `Data Desatracação`, filled in 100% of grain berthings 2018-2024. `TemposAtracacaoParalisacao`
lists stoppages per berthing with a reason; "Chuva e/ou outras condições climáticas desfavoráveis" is one of them.

## Corridor

Grain export berthings at Paranaguá are almost all at the Corredor de Exportação Leste, berths 212, 213 and 214, which share
one line-up. In 2022, 307 of 372 grain ships berthed there; the rest went to berth 201 (Corredor de Exportação Oeste) and
the public quay, and are left out.

| Year | Ships | Berth 212 | Berth 213 | Berth 214 | Soy Mt | Corn Mt | Meal Mt | Mean wait (days) | p90 wait (days) |
|---|---|---|---|---|---|---|---|---|---|
| 2018 | 338 | 111 | 123 | 104 | 14.20 | 0.93 | 4.61 | 11.3 | 19.4 |
| 2019 | 338 | 105 | 129 | 104 | 10.63 | 5.34 | 4.23 | 10.2 | 18.8 |
| 2020 | 329 | 94 | 127 | 108 | 13.37 | 2.24 | 4.48 | 21.1 | 41.6 |
| 2021 | 284 | 86 | 108 | 90 | 11.19 | 0.78 | 4.35 | 16.0 | 35.5 |
| 2022 | 307 | 97 | 116 | 94 | 8.86 | 4.81 | 4.31 | 14.4 | 26.7 |
| 2023 | 355 | 107 | 142 | 106 | 13.54 | 3.83 | 4.94 | 41.6 | 79.5 |
| 2024 | 297 | 91 | 113 | 93 | 11.08 | 1.07 | 5.71 | 16.8 | 31.5 |

No record was dropped for missing arrival, negative duration or a wait over 120 days.

## Check against official figures

The ANTAQ yearbook sits on the same offline server, so the check uses figures published by Portos do Paraná and the
Paraná state news agency (AEN).

| Item | Official | ANTAQ mirror | Difference |
|---|---|---|---|
| Soy, corn and meal through the corridor terminals, 2019 | 20.23 Mt | 20.20 Mt (corridor) | −0.1% |
| Corn shipped, Paranaguá and Antonina, 2019 | 5.7 Mt | 5.67 Mt (Paranaguá) | −0.5% |
| Corn shipped, Paranaguá and Antonina, 2020 | 2.5 Mt | 2.53 Mt (Paranaguá) | +1.3% |
| Soy shipped, 2021 | 13,208,676 t | 13.25 Mt (Paranaguá) | +0.3% |
| Soy shipped, 2022 | 10,012,450 t | 10.01 Mt (Paranaguá) | 0.0% |
| Soybean meal, 2019 | 4.19 Mt | 4.23 Mt (corridor) | +1.0% |

All within 2%. Gate passed.

## Rain

INMET automatic station A873 (Morretes), 29 km from the port, hourly 2018-2024; gaps filled from A851 (Itapoá, 64 km),
then from an A873 hour of 2018-2021 drawn at the same month and hour of day. Share of primary hours missing: 2018 17.8%, 2019 0%, 2020 3.2%, 2021 15.8%,
2022 27.2%, 2023 0.5%, 2024 1.0%.
