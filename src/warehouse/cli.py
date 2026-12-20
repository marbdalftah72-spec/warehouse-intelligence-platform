"""Command line interface."""
from __future__ import annotations
import argparse, json
from .inventory import default_products, run_policy
from .policies import RandomPolicy, ReorderPointPolicy, BaseStockPolicy, GreedyPolicy, QLearningPolicy
from .kpi import compare_policies
from .storage import WarehouseDB, export_products_csv, import_products_csv, export_results_csv
from .server import serve

def build_policies(products,q_episodes=250):
    q=QLearningPolicy(); info=q.train(products,episodes=q_episodes,horizon=180)
    return {"random":RandomPolicy(),"reorder_point":ReorderPointPolicy(),
            "base_stock":BaseStockPolicy(),"greedy":GreedyPolicy(),"q_learning":q},info

def main(argv=None):
    parser=argparse.ArgumentParser(prog="warehouse",description="Warehouse Intelligence Platform")
    sub=parser.add_subparsers(dest="cmd",required=True)
    b=sub.add_parser("benchmark"); b.add_argument("--days",type=int,default=365)
    b.add_argument("--seed",type=int,default=42); b.add_argument("--db",default="")
    b.add_argument("--csv",default="")
    s=sub.add_parser("serve"); s.add_argument("--host",default="127.0.0.1"); s.add_argument("--port",type=int,default=8765)
    e=sub.add_parser("export-products"); e.add_argument("path")
    i=sub.add_parser("import-products"); i.add_argument("path"); i.add_argument("--db",default="warehouse.db")
    args=parser.parse_args(argv)
    if args.cmd=="serve":
        serve(args.host,args.port); return 0
    if args.cmd=="export-products":
        print(export_products_csv(default_products(),args.path)); return 0
    if args.cmd=="import-products":
        products=import_products_csv(args.path)
        with WarehouseDB(args.db) as db: db.upsert_products(products)
        print(f"imported {len(products)} products into {args.db}"); return 0
    products=default_products()
    policies,qinfo=build_policies(products)
    results={name:run_policy(p,products,horizon=args.days,seed=args.seed) for name,p in policies.items()}
    rows=compare_policies(results)
    print(json.dumps({"q_training":qinfo,"policies":rows},indent=2,ensure_ascii=False))
    if args.csv: export_results_csv(rows,args.csv)
    if args.db:
        with WarehouseDB(args.db) as db:
            db.upsert_products(products)
            for name,summary in results.items(): db.record_run(name,"baseline",summary)
    return 0

if __name__=="__main__":
    raise SystemExit(main())
