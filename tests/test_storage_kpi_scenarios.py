import sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from warehouse.inventory import default_products, run_policy
from warehouse.policies import ReorderPointPolicy, BaseStockPolicy
from warehouse.kpi import compute_kpis, compare_policies
from warehouse.scenarios import Scenario, PRESET_SCENARIOS, plan_scenarios, best_per_scenario
from warehouse.storage import (WarehouseDB, export_products_csv, import_products_csv,
                               export_results_csv, import_demand_csv)

class TestStorage(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.dir=Path(self.tmp.name)
    def tearDown(self): self.tmp.cleanup()
    def test_db_roundtrip_products(self):
        with WarehouseDB(self.dir/"t.db") as db:
            db.upsert_products(default_products())
            loaded=db.list_products()
        self.assertEqual(len(loaded),5); self.assertEqual(loaded[0].sku,"SKU-001")
    def test_db_upsert_updates(self):
        products=default_products(); products[0].daily_mean=99
        with WarehouseDB(self.dir/"t.db") as db:
            db.upsert_products(default_products()); db.upsert_product(products[0])
            self.assertEqual(db.list_products()[0].daily_mean,99)
    def test_db_demand_series(self):
        with WarehouseDB(self.dir/"t.db") as db:
            db.record_demand("SKU-001",[5,6,7])
            self.assertEqual(db.demand_series("SKU-001"),[5,6,7])
    def test_db_record_and_best_run(self):
        s=run_policy(ReorderPointPolicy(),default_products(),horizon=60,seed=1)
        with WarehouseDB(self.dir/"t.db") as db:
            rid=db.record_run("reorder_point","baseline",s)
            self.assertGreater(rid,0); self.assertEqual(len(db.list_runs()),1)
            self.assertEqual(db.best_run()["policy"],"reorder_point")
    def test_csv_products_roundtrip(self):
        path=self.dir/"p.csv"; export_products_csv(default_products(),path)
        loaded=import_products_csv(path)
        self.assertEqual(len(loaded),5); self.assertEqual(loaded[1].name,"Olive oil 1L")
    def test_csv_results_export(self):
        rows=compare_policies({"rop":run_policy(ReorderPointPolicy(),default_products(),horizon=60,seed=1)})
        path=self.dir/"r.csv"; export_results_csv(rows,path)
        self.assertIn("total_cost",path.read_text(encoding="utf-8"))
    def test_import_demand_csv(self):
        path=self.dir/"d.csv"; path.write_text("sku,demand\nA,5\nA,6\nB,3\n",encoding="utf-8")
        self.assertEqual(import_demand_csv(path),{"A":[5.0,6.0],"B":[3.0]})

class TestKpiScenarios(unittest.TestCase):
    def setUp(self): self.products=default_products()
    def test_kpi_fields(self):
        k=compute_kpis(run_policy(ReorderPointPolicy(),self.products,horizon=90,seed=2))
        for f in ("total_cost","fill_rate_pct","inventory_turnover","days_of_supply","per_sku"):
            self.assertIn(f,k)
        self.assertEqual(len(k["per_sku"]),5)
    def test_compare_ranked(self):
        rows=compare_policies({
            "rop":run_policy(ReorderPointPolicy(),self.products,horizon=90,seed=2),
            "base":run_policy(BaseStockPolicy(),self.products,horizon=90,seed=2)})
        self.assertLessEqual(rows[0]["total_cost"],rows[1]["total_cost"])
        self.assertEqual(rows[0]["cost_vs_best_pct"],0.0)
    def test_scenario_apply_multipliers(self):
        adjusted=Scenario("x",holding_multiplier=2).apply(self.products)
        self.assertAlmostEqual(adjusted[0].holding_cost,self.products[0].holding_cost*2)
    def test_plan_scenarios_count(self):
        rows=plan_scenarios({"rop":ReorderPointPolicy()},self.products,
                            scenarios=PRESET_SCENARIOS[:3])
        self.assertEqual(len(rows),3)
    def test_best_per_scenario(self):
        rows=plan_scenarios({"rop":ReorderPointPolicy(),"base":BaseStockPolicy()},
                            self.products,scenarios=PRESET_SCENARIOS[:2])
        best=best_per_scenario(rows); self.assertEqual(len(best),2)
    def test_surge_costs_more_than_baseline(self):
        rows=plan_scenarios({"rop":ReorderPointPolicy()},self.products,
            scenarios=[Scenario("baseline"),Scenario("surge",demand_multiplier=1.4)])
        self.assertGreater(rows[1]["lost_sales_units"]+rows[1]["total_cost"],
                           rows[0]["total_cost"])

if __name__=="__main__": unittest.main()
