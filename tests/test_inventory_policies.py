import sys, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from warehouse.inventory import Product, WarehouseEnv, default_products, run_policy, sample_demand
import random
from warehouse.policies import *

def one_product(**kw):
    base=dict(sku="A",name="A",daily_mean=10,daily_std=0,lead_time=2,
              initial_inventory=100,capacity=1000)
    base.update(kw); return [Product(**base)]

class TestEnv(unittest.TestCase):
    def test_default_products(self): self.assertEqual(len(default_products()),5)
    def test_step_deterministic_demand(self):
        env=WarehouseEnv(one_product(),horizon=5,seed=1)
        _,reward,done,info=env.step({"A":0})
        self.assertEqual(info["A"]["demand"],10); self.assertFalse(done)
    def test_pipeline_arrival(self):
        env=WarehouseEnv(one_product(initial_inventory=0),horizon=5,seed=1)
        env.step({"A":50}); env.step({"A":0})
        _,_,_,info=env.step({"A":0})
        self.assertEqual(info["A"]["arrived"],50)
    def test_capacity_cap(self):
        env=WarehouseEnv(one_product(capacity=120),horizon=5,seed=1)
        _,_,_,info=env.step({"A":9999})
        # 100 initial - 10 demand = 90 on hand, capacity 120 -> room for 30.
        self.assertEqual(info["A"]["ordered"],30)
    def test_lost_sales(self):
        env=WarehouseEnv(one_product(initial_inventory=3),horizon=5,seed=1)
        _,_,_,info=env.step({"A":0})
        self.assertEqual(info["A"]["lost"],7)
    def test_negative_order_ignored(self):
        env=WarehouseEnv(one_product(),horizon=5,seed=1)
        _,_,_,info=env.step({"A":-50}); self.assertEqual(info["A"]["ordered"],0)
    def test_summary_fill_rate(self):
        s=run_policy(GreedyPolicy(),one_product(),horizon=60,seed=3)
        self.assertGreater(s["fill_rate"],0.9); self.assertEqual(s["days"],60)
    def test_same_seed_same_result(self):
        a=run_policy(ReorderPointPolicy(),default_products(),horizon=90,seed=42)
        b=run_policy(ReorderPointPolicy(),default_products(),horizon=90,seed=42)
        self.assertEqual(a["total_cost"],b["total_cost"])
    def test_demand_multiplier(self):
        a=run_policy(GreedyPolicy(),default_products(),horizon=90,seed=42)
        b=run_policy(GreedyPolicy(),default_products(),horizon=90,seed=42,demand_multiplier=1.5)
        self.assertGreater(b["demand"],a["demand"])
    def test_sample_demand_zero_mean(self): self.assertEqual(sample_demand(random.Random(1),0,0),0)
    def test_product_validation(self):
        with self.assertRaises(ValueError): Product("X","X",-1,0).validate()

class TestPolicies(unittest.TestCase):
    def setUp(self): self.products=default_products()
    def test_random_acts_all_skus(self):
        env=WarehouseEnv(self.products,horizon=10)
        actions=RandomPolicy().act(env.state(),self.products,0)
        self.assertEqual(set(actions),{p.sku for p in self.products})
    def test_reorder_orders_when_low(self):
        env=WarehouseEnv(one_product(initial_inventory=5),horizon=10)
        self.assertGreater(ReorderPointPolicy().act(env.state(),one_product(),0)["A"],0)
    def test_base_stock_tops_up(self):
        env=WarehouseEnv(one_product(initial_inventory=0),horizon=10)
        self.assertGreater(BaseStockPolicy().act(env.state(),one_product(),0)["A"],50)
    def test_greedy_no_order_when_full(self):
        env=WarehouseEnv(one_product(initial_inventory=500),horizon=10)
        self.assertEqual(GreedyPolicy().act(env.state(),one_product(),0)["A"],0)
    def test_policies_beat_random_cost(self):
        costs={n:run_policy(p,self.products,horizon=365,seed=42)["total_cost"]
               for n,p in [("random",RandomPolicy()),("rop",ReorderPointPolicy()),
                           ("base",BaseStockPolicy()),("greedy",GreedyPolicy())]}
        self.assertLess(min(costs["rop"],costs["base"],costs["greedy"]),costs["random"])
    def test_q_learning_trains_and_acts(self):
        q=QLearningPolicy(); info=q.train(self.products,episodes=30,horizon=90)
        self.assertEqual(info["episodes"],30); self.assertGreater(info["states_learned"],0)
        env=WarehouseEnv(self.products,horizon=10)
        actions=q.act(env.state(),self.products,0)
        self.assertEqual(set(actions),{p.sku for p in self.products})
        self.assertTrue(all(v>=0 for v in actions.values()))
    def test_q_learning_improves(self):
        q=QLearningPolicy(); info=q.train(self.products,episodes=200,horizon=180)
        self.assertLess(info["last50_avg_cost"],info["first50_avg_cost"])
    def test_q_bucket_bounds(self):
        self.assertEqual(QLearningPolicy._bucket(0,10),0)
        self.assertEqual(QLearningPolicy._bucket(10000,10),6)

if __name__=="__main__": unittest.main()
