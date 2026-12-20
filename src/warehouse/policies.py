"""Replenishment policies: baselines + tabular Q-learning from scratch."""
from __future__ import annotations
import math, random
from collections import defaultdict
from .optimization import reorder_point, eoq
from .inventory import WarehouseEnv

class RandomPolicy:
    name="random"
    def __init__(self,seed=7,max_multiple=4): self.rng=random.Random(seed); self.max_multiple=max_multiple
    def reset(self): pass
    def act(self,state,products,day):
        return {p.sku:(self.rng.randint(0,self.max_multiple)*max(1,int(p.daily_mean))
                if self.rng.random()<0.35 else 0) for p in products}

class ReorderPointPolicy:
    name="reorder_point"
    def __init__(self,service_level=0.95): self.service_level=service_level
    def reset(self): pass
    def act(self,state,products,day):
        actions={}
        for p in products:
            rop=reorder_point(p.daily_mean,p.lead_time,p.daily_std,self.service_level)
            q=eoq(p.daily_mean*365,p.order_cost,max(p.holding_cost*365,0.01))
            actions[p.sku]=int(round(q)) if state[p.sku]["position"]<=rop else 0
        return actions

class BaseStockPolicy:
    name="base_stock"
    def __init__(self,cover_days=10): self.cover_days=cover_days
    def reset(self): pass
    def act(self,state,products,day):
        actions={}
        for p in products:
            target=p.daily_mean*(p.lead_time+self.cover_days)+1.65*p.daily_std*math.sqrt(p.lead_time+1)
            actions[p.sku]=max(0,int(round(target-state[p.sku]["position"])))
        return actions

class GreedyPolicy:
    """Order exactly expected lead-time demand whenever position is thin."""
    name="greedy"
    def reset(self): pass
    def act(self,state,products,day):
        actions={}
        for p in products:
            need=p.daily_mean*(p.lead_time+2)-state[p.sku]["position"]
            actions[p.sku]=max(0,int(round(need))) if need>0 else 0
        return actions

class QLearningPolicy:
    """Tabular Q-learning per SKU, implemented from scratch.

    State: (inventory bucket, pipeline bucket) in units of daily mean demand.
    Actions: order 0, 2, 4, 7 or 10 days of mean demand.
    Reward: negative daily cost share for that SKU.
    """
    name="q_learning"
    ACTION_DAYS=(0,2,4,7,10)
    def __init__(self,alpha=0.15,gamma=0.95,epsilon=0.25,seed=11):
        self.alpha=alpha; self.gamma=gamma; self.epsilon=epsilon
        self.rng=random.Random(seed)
        self.q=defaultdict(lambda:[0.0]*len(self.ACTION_DAYS))
        self.trained_episodes=0; self.training_costs=[]
    def reset(self): pass
    @staticmethod
    def _bucket(value,mean):
        ratio=value/max(mean,1.0)
        for i,edge in enumerate((1,2,4,7,11,16)):
            if ratio<edge: return i
        return 6
    def _state_key(self,sku_state,product):
        return (product.sku,
                self._bucket(sku_state["inventory"],product.daily_mean),
                self._bucket(sku_state["pipeline"],product.daily_mean))
    def _choose(self,key,explore):
        if explore and self.rng.random()<self.epsilon:
            return self.rng.randrange(len(self.ACTION_DAYS))
        values=self.q[key]
        return max(range(len(values)),key=lambda i:values[i])
    def act(self,state,products,day):
        actions={}
        for p in products:
            idx=self._choose(self._state_key(state[p.sku],p),explore=False)
            actions[p.sku]=int(round(self.ACTION_DAYS[idx]*p.daily_mean))
        return actions
    def train(self,products,episodes=250,horizon=180,seed=1000):
        for ep in range(episodes):
            env=WarehouseEnv(products,horizon=horizon,seed=seed+ep)
            self.epsilon=max(0.03,0.30*(1-ep/max(episodes,1)))
            done=False; episode_cost=0.0
            while not done:
                state=env.state(); chosen={}
                actions={}
                for p in products:
                    key=self._state_key(state[p.sku],p)
                    idx=self._choose(key,explore=True)
                    chosen[p.sku]=(key,idx)
                    actions[p.sku]=int(round(self.ACTION_DAYS[idx]*p.daily_mean))
                next_state,reward,done,info=env.step(actions)
                episode_cost+=-reward
                for p in products:
                    key,idx=chosen[p.sku]
                    r=-info[p.sku]["cost"]/10.0
                    next_key=self._state_key(next_state[p.sku],p)
                    best_next=0.0 if done else max(self.q[next_key])
                    old=self.q[key][idx]
                    self.q[key][idx]=old+self.alpha*(r+self.gamma*best_next-old)
            self.training_costs.append(episode_cost); self.trained_episodes+=1
        self.epsilon=0.0
        return {"episodes":self.trained_episodes,
                "first50_avg_cost":sum(self.training_costs[:50])/max(1,min(50,len(self.training_costs))),
                "last50_avg_cost":sum(self.training_costs[-50:])/max(1,min(50,len(self.training_costs))),
                "states_learned":len(self.q)}
