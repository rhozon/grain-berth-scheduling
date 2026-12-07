# Literature and the gap

Every reference below was checked against its DOI (Crossref or DataCite) on 7 December 2026.

## Berth allocation

The berth allocation problem (BAP) asks which ship goes to which berth and when. Imai, Nishimura and
Papadimitriou (2001) set the dynamic, discrete version used here: ships arrive over time and berths are separate
positions. Cordeau et al. (2005) gave models and tabu search for the discrete and continuous cases. The two
surveys by Bierwirth and Meisel (2010, 2015) classify several hundred papers; almost all are about container
terminals.

Bulk ports have their own version. Umang, Bierlaire and Vacca (2013) solved the BAP in a bulk port where the
handling time depends on the cargo and the berth equipment. Dávila de León et al. (2021) combined simulation and
optimization to make bulk berth schedules robust to changes in the data. Zhang et al. (2022) planned loading and
channel traffic together in a dry bulk export port. Bouzekri, Alpan and Giard (2023) added laycans, tides,
conveyors and ship stability for a phosphate port.

## Uncertainty, rolling plans and learning

Real-time and robust versions treat arrivals and handling times as uncertain. Umang, Bierlaire and Erera (2017)
revise the plan as information arrives; Xiang, Liu and Miao (2018) recover a baseline plan after disruptions;
Rodrigues and Agra (2021) solve a two-stage robust model inside a rolling horizon; Ji et al. (2022) re-plan on a
rolling horizon when unscheduled ships arrive. The rolling MILP in this case follows that line: a short-horizon
plan, solved again every day, with the rest of the queue left in arrival order.

Learning methods pick berthing decisions from the state of the queue. Wang, Li and Cao (2024) used a deep
Q-network whose actions are dispatching rules; Jo and Moon (2025) used hierarchical reinforcement learning for
berth and crane decisions. The tabular selector here is the simplest member of that family: Q-learning (Watkins
and Dayan 1992) choosing among four rules. Shortest processing time first, one of those rules, minimises mean
flow time on a single machine (Smith 1956), which is why it is the natural benchmark against first come first
served.

## Weather

Weather enters the BAP in a few recent papers. Guo, Wang and Zheng (2021) estimate handling times under
different weather conditions and then allocate berths at a container terminal. Tang, Jin and Lu (2022) include
weather among the disruptions a proactive container schedule must absorb. Zhao, Zheng and Lv (2026) model port
closures and weather-driven handling times for berths and quay cranes. All three use container terminals and
generated instances.

## Brazilian grain ports

Fliehr, Zimmer and Smith (2019) show how transport and port inefficiencies depress farm-gate soybean prices in
Brazil. Pacheco and Ramos (2026) predict ship turnaround times at Brazilian ports from ANTAQ records, and the
dataset used here, published with a companion article on turnaround prediction, is Pacheco (2026).

## The gap, as tested

The design assumed that little or no work treats rain stoppage in agricultural bulk berthing. The search
corrects that wording: weather in the BAP is studied (Guo et al. 2021; Tang et al. 2022; Zhao et al. 2026), but
for container terminals and with generated data. We found no study that calibrates the rain stoppage of grain
loading to hourly station rain and to the stoppages reported for each ship of a grain export corridor, and then
measures what a rain forecast is worth for the berthing order. That narrower claim is the one the case makes.

## References

Bierwirth, C., & Meisel, F. (2010). A survey of berth allocation and quay crane scheduling problems in container terminals. *European Journal of Operational Research*, 202(3), 615-627. https://doi.org/10.1016/j.ejor.2009.05.031

Bierwirth, C., & Meisel, F. (2015). A follow-up survey of berth allocation and quay crane scheduling problems in container terminals. *European Journal of Operational Research*, 244(3), 675-689. https://doi.org/10.1016/j.ejor.2014.12.030

Bouzekri, H., Alpan, G., & Giard, V. (2023). Integrated laycan and berth allocation problem with ship stability and conveyor routing constraints in bulk ports. *Computers & Industrial Engineering*, 181, 109341. https://doi.org/10.1016/j.cie.2023.109341

Cordeau, J.-F., Laporte, G., Legato, P., & Moccia, L. (2005). Models and tabu search heuristics for the berth-allocation problem. *Transportation Science*, 39(4), 526-538. https://doi.org/10.1287/trsc.1050.0120

Dávila de León, A., Lalla-Ruiz, E., Melián-Batista, B., & Moreno-Vega, J. M. (2021). A simulation-optimization framework for enhancing robustness in bulk berth scheduling. *Engineering Applications of Artificial Intelligence*, 103, 104276. https://doi.org/10.1016/j.engappai.2021.104276

Fliehr, O., Zimmer, Y., & Smith, L. H. (2019). Impacts of transportation and logistics on Brazilian soybean prices and exports. *Transportation Journal*, 58(1), 65-77. https://doi.org/10.5325/transportationj.58.1.0065

Guo, L., Wang, J., & Zheng, J. (2021). Berth allocation problem with uncertain vessel handling times considering weather conditions. *Computers & Industrial Engineering*, 158, 107417. https://doi.org/10.1016/j.cie.2021.107417

Imai, A., Nishimura, E., & Papadimitriou, S. (2001). The dynamic berth allocation problem for a container port. *Transportation Research Part B: Methodological*, 35(4), 401-417. https://doi.org/10.1016/S0191-2615(99)00057-0

Ji, B., Tang, M., Wu, Z., Yu, S. S., Zhou, S., & Fang, X. (2022). Hybrid rolling-horizon optimization for berth allocation and quay crane assignment with unscheduled vessels. *Advanced Engineering Informatics*, 54, 101733. https://doi.org/10.1016/j.aei.2022.101733

Jo, S., & Moon, I. (2025). A hierarchical reinforcement learning approach for real-time berth allocation and quay crane scheduling. *International Journal of Production Research*, 63(24), 10027-10052. https://doi.org/10.1080/00207543.2025.2542518

Pacheco, E. C. B. (2026). *ANTAQ ship-turnaround dataset and reproduction artifacts* [Data set]. Zenodo. CC BY 4.0. https://doi.org/10.5281/zenodo.20549160

Pacheco, E. C. B., & Ramos, J. A. (2026). Traditional machine learning versus large language models for predicting ship turnaround times at Brazilian ports. In *Anais do XIV Symposium on Knowledge Discovery, Mining and Learning (KDMiLe 2026)*, 248-255. https://doi.org/10.5753/kdmile.2026.32084

Rodrigues, F., & Agra, A. (2021). An exact robust approach for the integrated berth allocation and quay crane scheduling problem under uncertain arrival times. *European Journal of Operational Research*, 295(2), 499-516. https://doi.org/10.1016/j.ejor.2021.03.016

Smith, W. E. (1956). Various optimizers for single-stage production. *Naval Research Logistics Quarterly*, 3(1-2), 59-66. https://doi.org/10.1002/nav.3800030106

Tang, S., Jin, J. G., & Lu, C. (2022). Investigation of berth allocation problem in container ports considering the variety of disruption. *Computers & Industrial Engineering*, 172, 108564. https://doi.org/10.1016/j.cie.2022.108564

Umang, N., Bierlaire, M., & Erera, A. L. (2017). Real-time management of berth allocation with stochastic arrival and handling times. *Journal of Scheduling*, 20(1), 67-83. https://doi.org/10.1007/s10951-016-0480-2

Umang, N., Bierlaire, M., & Vacca, I. (2013). Exact and heuristic methods to solve the berth allocation problem in bulk ports. *Transportation Research Part E: Logistics and Transportation Review*, 54, 14-31. https://doi.org/10.1016/j.tre.2013.03.003

Wang, P., Li, J., & Cao, X. (2024). Discrete dynamic berth allocation optimization in container terminal based on deep Q-network. *Mathematics*, 12(23), 3742. https://doi.org/10.3390/math12233742

Watkins, C. J. C. H., & Dayan, P. (1992). Q-learning. *Machine Learning*, 8, 279-292. https://doi.org/10.1007/BF00992698

Xiang, X., Liu, C., & Miao, L. (2018). Reactive strategy for discrete berth allocation and quay crane assignment problems under uncertainty. *Computers & Industrial Engineering*, 126, 196-216. https://doi.org/10.1016/j.cie.2018.09.033

Zhang, X., Li, J., Yang, Z., & Wang, X. (2022). Collaborative optimization for loading operation planning and vessel traffic scheduling in dry bulk ports. *Advanced Engineering Informatics*, 51, 101489. https://doi.org/10.1016/j.aei.2021.101489

Zhao, J., Zheng, H., & Lv, M. (2026). Considering the impact of adverse weather: Integrated scheduling optimization of berths and quay cranes. *Mathematics*, 14(3), 475. https://doi.org/10.3390/math14030475
