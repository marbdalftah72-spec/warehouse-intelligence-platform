#!/usr/bin/env python3
"""Measured simulation benchmark. All numbers come from actual runs."""
import json, sys, time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))
from warehouse.inventory import default_products, run_policy
from warehouse.policies import RandomPolicy, ReorderPointPolicy, BaseStockPolicy, GreedyPolicy, QLearningPolicy
from warehouse.kpi import compare_policies
from warehouse.scenarios import plan_scenarios, best_per_scenario
from warehouse.forecasting import best_method
from warehouse.storage import WarehouseDB, export_products_csv, export_results_csv
import math, random

def main():
    start=time.time(); products=default_products()
    q=QLearningPolicy(); qinfo=q.train(products,episodes=300,horizon=180)
    policies={"random":RandomPolicy(),"reorder_point":ReorderPointPolicy(),
              "base_stock":BaseStockPolicy(),"greedy":GreedyPolicy(),"q_learning":q}
    # Same seed per policy = identical demand stream, fair comparison.
    results={n:run_policy(p,products,horizon=365,seed=42) for n,p in policies.items()}
    rows=compare_policies(results)
    # Robustness: 5 seeds, mean cost per policy (Q reused as trained).
    multi={}
    for name,policy in policies.items():
        costs=[]; fills=[]
        for seed in (1,2,3,4,5):
            s=run_policy(policy,products,horizon=365,seed=seed)
            costs.append(s["total_cost"]); fills.append(s["fill_rate"])
        multi[name]={"mean_cost":round(sum(costs)/len(costs),2),
                     "min_cost":round(min(costs),2),"max_cost":round(max(costs),2),
                     "mean_fill_rate_pct":round(100*sum(fills)/len(fills),2)}
    scenario_rows=plan_scenarios({k:v for k,v in policies.items() if k!="random"},products)
    # Forecasting backtest on synthetic-but-fixed seasonal series (labeled as such).
    rng=random.Random(9)
    series=[max(0,round(24+7*math.sin(2*math.pi*i/7)+0.05*i+rng.gauss(0,2.5))) for i in range(120)]
    best,all_bt=best_method(series,holdout=14)
    out={"label":"simulation — measured from actual model runs, not real sales",
         "products":len(products),"horizon_days":365,"seed":42,
         "q_training":qinfo,"policies_seed42":rows,"policies_5seed":multi,
         "scenarios":scenario_rows,
         "best_per_scenario":{k:{"policy":v["policy"],"total_cost":v["total_cost"],
                                 "fill_rate_pct":v["fill_rate_pct"]} for k,v in best_per_scenario(scenario_rows).items()},
         "forecast_backtest":{"series":"synthetic seasonal series, 120 days, seed 9",
           "best_method":best["method"],
           "methods":[{k:r[k] for k in ("method","mae","rmse","mape")} for r in all_bt]},
         "runtime_seconds":round(time.time()-start,2)}
    (ROOT/"results").mkdir(exist_ok=True)
    (ROOT/"results"/"simulation_results.json").write_text(json.dumps(out,indent=2,ensure_ascii=False),encoding="utf-8")
    export_products_csv(products,ROOT/"results"/"products.csv")
    export_results_csv(rows,ROOT/"results"/"policy_comparison.csv")
    with WarehouseDB(ROOT/"results"/"warehouse.db") as db:
        db.upsert_products(products)
        for name,summary in results.items(): db.record_run(name,"baseline",summary)
    print(json.dumps(out,indent=2,ensure_ascii=False))

if __name__=="__main__":
    main()
