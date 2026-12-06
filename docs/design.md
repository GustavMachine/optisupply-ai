# Design and acceptance gates

## Dataset decision
M5: 3,049 items, 10 stores, 30,490 item-store series; daily sales, weekly selling prices, calendar. Selected over Olist (better shipment analysis) and UCI Online Retail II (transaction analysis). Subjective weighted scores 90, 77, 70 respectively (weights 25/25/10/10/15/15; scores 5/5/3/2/5/5, 3/3/5/5/5/4, 4/4/2/1/4/4). Sales are not unconstrained demand: stockouts and lost sales are not observed. Prices are not procurement costs. No actual stock, supplier lead times, capacity or procurement budget. Keep observed, derived and scenario fields separate. Raw dataset not bundled; access and licensing remain to be checked.

## Architecture
CSV -> DuckDB SQL -> Parquet star schema -> rolling origin forecast -> SciPy HiGHS LP/MILP -> independent simulation -> web/Excel/Power BI exports. Static web dashboard consumes precomputed scenario outputs; no claim of live solver on GitHub Pages. Python CLI executes new scenarios locally.

## Phase gates
- F00: source links, scope, data contract, testable scaffold, limitations.
- F01: actual file hashes, row counts, key uniqueness, calendar and price joins, zero/missing distinction, reproducible SKU selection from training only; reject invalid rows with audit trail.
- F02: seasonal naive, moving average, Croston/SBA, gradient boosting, quantile predictions; rolling origins, MAE/RMSSE/pinball, untouched final 28 days, no future feature leakage. Fit/tune only on earlier windows. Zero denominators reported as undefined. Forecast horizons 28 days; initial scope 30 item-store series selected reproducibly across demand profiles.
- F03: LP relaxation and MILP; independent feasibility checker; solver status, gap, time limit; brute-force tiny oracle. Demand forecast only at decision time. Integer quantities, binary setup, lead-time arrival, budget and capacity, MOQ, fill-rate constraint, terminal inventory treatment.
- F04: historical sales replay as demand proxy; fixed lead time and hypothetical costs, common warm-up and initial stock, baseline periodic order-up-to and reorder point versus rolling MILP; implement first decision only; no future realized demand in policy. Record cost components, fill rate, lost units, average inventory, order counts and sensitivity. Report infeasible scenarios; no guaranteed improvement. Identical budget/capacity and service constraints or explicitly mark baseline violations. Sensitivity: lead time, shortage penalty, budget, cost ratios. Compare Pareto tradeoffs; report terminal stock/pipeline.
- F05: static interactive dashboard with SKU/store/policy/scenario filters, cost waterfall, inventory trajectories, uncertainty, service-cost frontier; consistency against exported tables; accessibility and browser tests.
- F06: Excel formula workbook and small Solver model with manual validation instructions; Power BI star schema, DAX and M queries, reconciliation against Python. Native PBIX and Excel Solver execution require compatible desktop apps; do not claim validation before execution.
- F07: English README, CI, locked dependencies, run manifest, reproducibility guide, limitations, portfolio case study. Clean run and tests, no private data, license review, deploy when user authorizes.

## Mathematical contract
For each SKU and time period, order q integer, order flag y binary, stock I nonnegative, lost demand U between 0 and demand d. Inventory balance I[t]=I[t-1]+arrivals[t]-d[t]+U[t]. Arrivals are earlier orders shifted by lead time plus initial pipeline. MOQ*y <= q <= M*y with finite valid M. Budget constrains ordered procurement spend; storage constrains end-period inventory. Fill rate = 1-sum(U)/sum(d), undefined for zero demand. Minimize procurement + setup + holding + shortage penalties; explicitly account for terminal stock and outstanding orders in comparisons. Use lost sales rather than backorders for retail replay. No supplier routing claims. Separate scenario cost from observed sales revenue. All currency assumptions documented.

## References
- M5 data: https://www.kaggle.com/competitions/m5-forecasting-accuracy
- Makridakis et al. (2022), M5 accuracy: https://doi.org/10.1016/j.ijforecast.2021.11.013
- Wagner & Whitin (1958): https://doi.org/10.1287/mnsc.5.1.89
- Syntetos & Boylan (2005): https://doi.org/10.1016/j.ijforecast.2004.10.001
- Hyndman & Athanasopoulos: https://otexts.robjhyndman.com/fpp3/toolbox.html
- SciPy MILP: https://docs.scipy.org/doc/scipy/reference/generated/scipy.optimize.milp.html
- Olist: https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce
- UCI: https://archive.ics.uci.edu/dataset/502/online+retail+ii
