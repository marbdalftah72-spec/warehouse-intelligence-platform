"""Multi-product warehouse simulation environment."""
from __future__ import annotations
import math, random
from dataclasses import dataclass, field

@dataclass
class Product:
    sku:str; name:str; daily_mean:float; daily_std:float; lead_time:int=3
    unit_cost:float=10.0; holding_cost:float=0.02; shortage_cost:float=2.0
    order_cost:float=25.0; initial_inventory:int=100; capacity:int=1000
    seasonality:float=0.0
    def validate(self):
        if self.daily_mean<0 or self.daily_std<0: raise ValueError("negative demand")
        if self.lead_time<0: raise ValueError("negative lead time")
        return self

def sample_demand(rng, mean, std):
    if mean<=0: return 0
    if std<=0: return int(round(mean))  # deterministic demand
    # Normal approximation clipped at zero.
    return max(0,int(round(rng.gauss(mean,std))))

@dataclass
class WarehouseEnv:
    products:list; horizon:int=365; seed:int=42
    demand_multiplier:float=1.0; lead_time_extra:int=0
    def __post_init__(self):
        for p in self.products: p.validate()
        self.reset()
    def reset(self, seed=None):
        self.rng=random.Random(self.seed if seed is None else seed)
        self.day=0
        self.inventory={p.sku:int(p.initial_inventory) for p in self.products}
        self.pipeline={p.sku:{} for p in self.products}  # arrival_day -> qty
        self.history=[]
        self.totals={p.sku:dict(demand=0,fulfilled=0,lost=0,orders=0,ordered=0,
            holding=0.0,shortage=0.0,ordering=0.0,stockout_days=0) for p in self.products}
        return self.state()
    def state(self):
        return {p.sku:{"inventory":self.inventory[p.sku],
            "pipeline":sum(self.pipeline[p.sku].values()),
            "position":self.inventory[p.sku]+sum(self.pipeline[p.sku].values()),
            "day":self.day} for p in self.products}
    def _demand(self,p):
        seasonal=1.0+p.seasonality*math.sin(2*math.pi*(self.day%7)/7.0)
        trend=1.0+0.0004*self.day
        return sample_demand(self.rng,p.daily_mean*self.demand_multiplier*seasonal*trend,p.daily_std)
    def step(self, actions):
        """actions: {sku: order_qty}. Returns (state, reward, done, info)."""
        day_cost=0.0; info={}
        for p in self.products:
            sku=p.sku
            arrived=self.pipeline[sku].pop(self.day,0)
            self.inventory[sku]+=arrived
            demand=self._demand(p)
            fulfilled=min(self.inventory[sku],demand)
            lost=demand-fulfilled
            self.inventory[sku]-=fulfilled
            qty=max(0,int(actions.get(sku,0)))
            room=max(0,p.capacity-self.inventory[sku]-sum(self.pipeline[sku].values()))
            qty=min(qty,room)
            ordering=0.0
            if qty>0:
                arrival=self.day+p.lead_time+self.lead_time_extra
                if arrival<=self.day:
                    self.inventory[sku]+=qty
                else:
                    self.pipeline[sku][arrival]=self.pipeline[sku].get(arrival,0)+qty
                ordering=p.order_cost
                self.totals[sku]["orders"]+=1; self.totals[sku]["ordered"]+=qty
            holding=self.inventory[sku]*p.holding_cost
            shortage=lost*p.shortage_cost
            t=self.totals[sku]
            t["demand"]+=demand; t["fulfilled"]+=fulfilled; t["lost"]+=lost
            t["holding"]+=holding; t["shortage"]+=shortage; t["ordering"]+=ordering
            if lost>0: t["stockout_days"]+=1
            cost=holding+shortage+ordering; day_cost+=cost
            info[sku]=dict(day=self.day,demand=demand,fulfilled=fulfilled,lost=lost,
                arrived=arrived,ordered=qty,inventory=self.inventory[sku],
                pipeline=sum(self.pipeline[sku].values()),cost=cost)
        self.history.append(info); self.day+=1
        return self.state(),-day_cost,self.day>=self.horizon,info
    def summary(self):
        out={}
        for p in self.products:
            t=dict(self.totals[p.sku])
            t["fill_rate"]=(t["fulfilled"]/t["demand"]) if t["demand"] else 1.0
            t["total_cost"]=t["holding"]+t["shortage"]+t["ordering"]
            t["ending_inventory"]=self.inventory[p.sku]
            out[p.sku]=t
        total_cost=sum(v["total_cost"] for v in out.values())
        demand=sum(v["demand"] for v in out.values()); fulfilled=sum(v["fulfilled"] for v in out.values())
        return {"products":out,"total_cost":total_cost,
                "fill_rate":fulfilled/demand if demand else 1.0,
                "demand":demand,"fulfilled":fulfilled,
                "lost":sum(v["lost"] for v in out.values()),
                "orders":sum(v["orders"] for v in out.values()),
                "days":self.day}

def default_products():
    return [
      Product("SKU-001","Arabic coffee 500g",22,6,3,18,0.03,3.0,30,160,900,0.15),
      Product("SKU-002","Olive oil 1L",14,4,5,42,0.05,5.0,35,120,700,0.05),
      Product("SKU-003","Dates premium 1kg",18,7,4,26,0.04,4.0,30,140,800,0.25),
      Product("SKU-004","Rice 5kg",30,8,2,15,0.02,2.5,25,220,1200,0.0),
      Product("SKU-005","Cleaning kit",9,3,6,12,0.015,2.0,20,80,500,-0.1),
    ]

def run_policy(policy, products=None, horizon=365, seed=42, **env_kw):
    env=WarehouseEnv(products or default_products(),horizon=horizon,seed=seed,**env_kw)
    if hasattr(policy,"reset"): policy.reset()
    done=False
    while not done:
        actions=policy.act(env.state(),env.products,env.day)
        _,_,done,_=env.step(actions)
    result=env.summary(); result["history"]=env.history
    return result
