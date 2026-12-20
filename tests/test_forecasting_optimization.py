import sys, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from warehouse.forecasting import *
from warehouse.optimization import *

class TestForecasting(unittest.TestCase):
    def setUp(self): self.s=[10,12,11,13,12,14,13,15,14,16,15,17,16,18,17,19,18,20,19,21,20,22]
    def test_moving_average(self): self.assertAlmostEqual(moving_average([2,4,6],3)[0],4)
    def test_moving_average_horizon(self): self.assertEqual(len(moving_average(self.s,7,5)),5)
    def test_weighted(self): self.assertGreater(weighted_moving_average([1,2,3])[0],2)
    def test_exp_smoothing_constant(self): self.assertAlmostEqual(exponential_smoothing([5]*10)[0],5)
    def test_exp_smoothing_alpha_guard(self):
        with self.assertRaises(ValueError): exponential_smoothing([1,2],alpha=0)
    def test_holt_trend_up(self):
        f=holt_linear(list(range(1,21)),horizon=3)
        self.assertTrue(f[0]<f[1]<f[2]); self.assertGreater(f[0],19)
    def test_seasonal_naive(self): self.assertEqual(seasonal_naive([1,2,3,4,5,6,7],7,3),[1,2,3])
    def test_linear_regression(self): self.assertAlmostEqual(linear_regression_forecast([2,4,6,8])[0],10,places=5)
    def test_empty_raises(self):
        with self.assertRaises(ValueError): moving_average([])
    def test_mae_rmse_mape(self):
        self.assertEqual(mae([10,10],[12,8]),2); self.assertEqual(rmse([10],[13]),3)
        self.assertAlmostEqual(mape([100],[110]),10)
    def test_backtest_keys(self):
        r=backtest(self.s*3,"holt_linear",14)
        self.assertEqual(len(r["predicted"]),14); self.assertIn("mape",r)
    def test_best_method(self):
        best,allr=best_method(self.s*3,14)
        self.assertEqual(len(allr),6); self.assertIn(best["method"],METHODS)
    def test_demand_stats(self):
        d=demand_stats([10,20,30]); self.assertEqual(d["mean"],20); self.assertEqual(d["total"],60)
    def test_all_methods_horizon(self):
        for name,fn in METHODS.items(): self.assertEqual(len(fn(self.s,4)),4,name)

class TestOptimization(unittest.TestCase):
    def test_eoq_known(self): self.assertAlmostEqual(eoq(1000,50,2),223.6068,places=3)
    def test_eoq_guards(self):
        with self.assertRaises(ValueError): eoq(0,50,2)
    def test_z_95(self): self.assertAlmostEqual(z_for_service_level(0.95),1.6449,places=3)
    def test_z_50(self): self.assertAlmostEqual(z_for_service_level(0.5),0.0,places=6)
    def test_z_99(self): self.assertAlmostEqual(z_for_service_level(0.99),2.3263,places=3)
    def test_z_guard(self):
        with self.assertRaises(ValueError): z_for_service_level(1.0)
    def test_safety_stock_grows_with_std(self):
        self.assertGreater(safety_stock(10,4),safety_stock(5,4))
    def test_safety_stock_leadtime_variability(self):
        self.assertGreater(safety_stock(5,4,0.95,lead_time_std=1,daily_mean=20),safety_stock(5,4))
    def test_reorder_point(self):
        self.assertGreater(reorder_point(20,3,5),60)
        self.assertAlmostEqual(reorder_point(20,3,0),60)
    def test_order_up_to(self): self.assertGreater(order_up_to_level(20,3,7,5),200)
    def test_total_cost(self): self.assertGreater(total_annual_cost(1000,224,50,2),0)
    def test_optimize_reorder(self):
        r=optimize_reorder(20,5,3,30,10)
        self.assertGreater(r["eoq"],0); self.assertGreater(r["reorder_point"],60)
        self.assertAlmostEqual(r["annual_demand"],7300)

if __name__=="__main__": unittest.main()
