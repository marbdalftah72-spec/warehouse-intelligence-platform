"""Scenario planner: what-if demand / lead-time / cost shocks."""
from __future__ import annotations
from dataclasses import dataclass, replace
from .inventory import run_policy
from .kpi import compute_kpis

@dataclass
class Scenario:
    name:str; demand_multiplier:float=1.0; lead_time_extra:int=0
    holding_multiplier:float=1.0; shortage_multiplier:float=1.0; horizon:int=365
    def apply(self,products):
        return [replace(p,holding_cost=p.holding_cost*self.holding_multiplier,
                        shortage_cost=p.shortage_cost*self.shortage_multiplier) for p in products]

PRESET_SCENARIOS=[
 Scenario("baseline"),
 Scenario("demand_surge_+40pct",demand_multiplier=1.4),
 Scenario("demand_drop_-30pct",demand_multiplier=0.7),
 Scenario("supplier_delay_+4d",lead_time_extra=4),
 Scenario("storage_cost_x2",holding_multiplier=2.0),
 Scenario("stockout_penalty_x3",shortage_multiplier=3.0),
 Scenario("crisis_surge_and_delay",demand_multiplier=1.4,lead_time_extra=4),
]

def run_scenario(scenario,policy,products,seed=42):
    summary=run_policy(policy,scenario.apply(products),horizon=scenario.horizon,seed=seed,
                       demand_multiplier=scenario.demand_multiplier,
                       lead_time_extra=scenario.lead_time_extra)
    kpis=compute_kpis(summary); kpis["scenario"]=scenario.name
    kpis["policy"]=getattr(policy,"name",type(policy).__name__)
    return kpis

def plan_scenarios(policies,products,scenarios=None,seed=42):
    """policies: {name: policy}. Returns list of KPI dicts."""
    rows=[]
    for scenario in (scenarios or PRESET_SCENARIOS):
        for policy in policies.values():
            if hasattr(policy,"reset"): policy.reset()
            rows.append(run_scenario(scenario,policy,products,seed=seed))
    return rows

def best_per_scenario(rows):
    best={}
    for r in rows:
        if r["scenario"] not in best or r["total_cost"]<best[r["scenario"]]["total_cost"]:
            best[r["scenario"]]=r
    return best
