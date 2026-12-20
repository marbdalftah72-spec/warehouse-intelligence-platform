"""KPI computation from simulation history."""
from __future__ import annotations
from statistics import mean

def compute_kpis(summary):
    products=summary["products"]; days=max(summary["days"],1)
    avg_inv={}
    history=summary.get("history",[])
    for sku in products:
        vals=[h[sku]["inventory"] for h in history] if history else [products[sku]["ending_inventory"]]
        avg_inv[sku]=mean(vals)
    total_avg=sum(avg_inv.values())
    demand=summary["demand"]
    return {
      "total_cost":round(summary["total_cost"],2),
      "cost_per_day":round(summary["total_cost"]/days,2),
      "fill_rate_pct":round(100*summary["fill_rate"],2),
      "lost_sales_units":summary["lost"],
      "orders_placed":summary["orders"],
      "avg_inventory_units":round(total_avg,1),
      "inventory_turnover":round(demand/total_avg,2) if total_avg else 0.0,
      "days_of_supply":round(total_avg/(demand/days),1) if demand else 0.0,
      "stockout_sku_days":sum(v["stockout_days"] for v in products.values()),
      "holding_cost":round(sum(v["holding"] for v in products.values()),2),
      "shortage_cost":round(sum(v["shortage"] for v in products.values()),2),
      "ordering_cost":round(sum(v["ordering"] for v in products.values()),2),
      "per_sku":{sku:{"fill_rate_pct":round(100*v["fill_rate"],2),
                       "total_cost":round(v["total_cost"],2),
                       "avg_inventory":round(avg_inv[sku],1),
                       "stockout_days":v["stockout_days"],
                       "orders":v["orders"]} for sku,v in products.items()},
    }

def compare_policies(results):
    """results: {policy_name: summary}. Returns ranked list by total cost."""
    rows=[]
    for name,summary in results.items():
        k=compute_kpis(summary); k["policy"]=name; rows.append(k)
    rows.sort(key=lambda r:r["total_cost"])
    if rows:
        best=rows[0]["total_cost"]
        for r in rows:
            r["cost_vs_best_pct"]=round(100*(r["total_cost"]-best)/best,2) if best else 0.0
    return rows
