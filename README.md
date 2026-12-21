# Warehouse Intelligence Platform

A complete warehouse decision platform I built from scratch in pure Python
(standard library only) with an Arabic RTL + English web dashboard.

It answers one practical question: **when should I reorder, how much, and
what will each replenishment policy actually cost me?**

## What is inside

| Module | What it does |
|---|---|
| `src/warehouse/inventory.py` | Multi-product simulation environment: stochastic daily demand with weekly seasonality and trend, lead-time pipeline, capacity caps, holding / shortage / ordering costs, lost sales |
| `src/warehouse/forecasting.py` | Six forecasting methods from scratch (moving average, weighted MA, exponential smoothing, Holt linear, seasonal naive, linear regression) + backtesting with MAE / RMSE / MAPE and automatic best-method selection |
| `src/warehouse/optimization.py` | EOQ, safety stock, reorder point, order-up-to level, inverse-normal service-level factor, full reorder optimization |
| `src/warehouse/policies.py` | Five replenishment policies: random, reorder-point (EOQ-based), base-stock, greedy, and tabular **Q-learning implemented from scratch** (state buckets, epsilon decay, per-SKU Q-tables) |
| `src/warehouse/kpi.py` | Fill rate, lost sales, turnover, days of supply, stockout SKU-days, cost split, ranked policy comparison |
| `src/warehouse/scenarios.py` | Scenario planner: demand surge/drop, supplier delay, storage-cost and stockout-penalty shocks, combined crisis |
| `src/warehouse/storage.py` | SQLite persistence (products, demand history, simulation runs) + CSV import/export |
| `src/warehouse/server.py` | Stdlib HTTP server: dashboard + JSON API (`/api/benchmark`, `/api/scenarios`, `/api/forecast`, `/api/simulate`, `/api/products`) |
| `web/` | Arabic RTL / English toggle dashboard, KPI cards, policy table, cost chart, scenario table, forecasting panel |
| `src/warehouse/cli.py` | CLI: `benchmark`, `serve`, `export-products`, `import-products` |

## Run it

```bash
cd 03_warehouse_intelligence
PYTHONPATH=src python3 -m warehouse.cli serve --port 8765
# open http://127.0.0.1:8765

PYTHONPATH=src python3 -m warehouse.cli benchmark --days 365 --seed 42 --db results/warehouse.db --csv results/policy_comparison.csv
python3 scripts/run_simulation.py     # full measured benchmark -> results/
python3 -m unittest discover -s tests # 58 tests
```

No dependencies to install. Python 3.10+.

## Measured simulation results

All numbers below are **simulation** results measured from actual runs of
this code (`scripts/run_simulation.py`, output in
`results/simulation_results.json`). They are not real sales or client data.
Setup: 5 products, 365 days, identical demand stream per policy (seed 42),
Q-learning trained for 300 episodes of 180 days first.

| Policy | Total cost | Fill rate | Lost units | Orders | Avg inventory |
|---|---:|---:|---:|---:|---:|
| Reorder point (EOQ) | 12,892.66 | 97.71% | 826 | 184 | 448.6 |
| Q-learning (from scratch) | 13,233.98 | 99.40% | 216 | 202 | 610.6 |
| Random | 53,901.59 | 67.97% | 11,529 | 513 | 225.1 |
| Greedy | 54,423.18 | 97.66% | 844 | 1,807 | 83.9 |
| Base stock | 60,950.97 | 100.00% | 0 | 1,819 | 904.4 |

Honest reading of my own numbers:

- The classic reorder-point policy was the cheapest. My Q-learning agent
  cost 2.65% more but cut lost sales from 826 to 216 units and raised fill
  rate from 97.71% to 99.40%. That trade-off is exactly what a warehouse
  manager should see before choosing.
- Base stock never stocked out, but ordering almost every day made it
  4.7x more expensive than reorder point. Perfect service is not free.
- Q-learning training reduced average episode cost from 26,490.93
  (first 50 episodes) to 8,771.36 (last 50), learning 215 states.
- Across 5 different demand seeds, reorder point averaged 12,937.50 cost
  at 97.62% fill; Q-learning averaged 13,183.29 at 99.33% fill.
- Scenario planner: Q-learning won the demand-surge, supplier-delay and
  stockout-penalty scenarios; reorder point won baseline, demand-drop and
  storage-cost scenarios; base stock only won the combined crisis.
- Forecasting backtest (synthetic seasonal series, 120 days, 14-day
  holdout, labeled synthetic): seasonal naive won with MAE 3.29 and
  MAPE 10.48%, ahead of moving average (MAE 4.04). Holt linear was worst
  on strongly seasonal data (MAE 11.42) — the backtester exists so the
  data picks the method, not habit.

## Tests

58 unit tests, all passing, covering forecasting, optimization formulas,
environment mechanics (pipeline arrivals, capacity, lost sales), every
policy, Q-learning training improvement, SQLite/CSV round-trips, KPIs and
scenario planning.

## Scope and limits

- Demand is modeled, not connected to a live ERP/POS. CSV import is the
  bridge for real product and demand data.
- Q-learning is tabular with bucketed states; it is a transparent,
  inspectable agent, not a deep RL system.
- Costs are configurable per product; defaults are illustrative.


## 📸 Project Snapshot

![Warehouse Intelligence Platform project cover](https://capsule-render.vercel.app/api?type=waving&color=0:0f2027,50:203a43,100:2c5364&height=160&section=header&text=Warehouse%20Intelligence&fontSize=38&fontColor=ffffff&animation=fadeIn)

![Warehouse Intelligence Platform repository card](https://github-readme-stats.vercel.app/api/pin/?username=marbdalftah72-spec&repo=warehouse-intelligence-platform&theme=tokyonight&hide_border=true)

[🌐 Portfolio](https://marbdalftah72-spec.github.io/portfolio/) · [🐙 GitHub Profile](https://github.com/marbdalftah72-spec)
