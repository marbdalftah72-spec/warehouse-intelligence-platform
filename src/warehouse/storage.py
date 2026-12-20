"""SQLite persistence + CSV import/export."""
from __future__ import annotations
import csv, json, sqlite3
from pathlib import Path
from .inventory import Product

SCHEMA="""
CREATE TABLE IF NOT EXISTS products(
 sku TEXT PRIMARY KEY,name TEXT,daily_mean REAL,daily_std REAL,lead_time INTEGER,
 unit_cost REAL,holding_cost REAL,shortage_cost REAL,order_cost REAL,
 initial_inventory INTEGER,capacity INTEGER,seasonality REAL);
CREATE TABLE IF NOT EXISTS demand_history(
 sku TEXT,day INTEGER,demand INTEGER,PRIMARY KEY(sku,day));
CREATE TABLE IF NOT EXISTS simulation_runs(
 id INTEGER PRIMARY KEY AUTOINCREMENT,policy TEXT,scenario TEXT,days INTEGER,
 total_cost REAL,fill_rate REAL,orders INTEGER,created_at TEXT DEFAULT CURRENT_TIMESTAMP,
 details_json TEXT);
"""

class WarehouseDB:
    def __init__(self,path):
        self.path=str(path)
        self.conn=sqlite3.connect(self.path)
        self.conn.row_factory=sqlite3.Row
        self.conn.executescript(SCHEMA); self.conn.commit()
    def close(self): self.conn.close()
    def __enter__(self): return self
    def __exit__(self,*exc): self.close()
    def upsert_product(self,p):
        self.conn.execute("""INSERT INTO products VALUES (?,?,?,?,?,?,?,?,?,?,?,?)
          ON CONFLICT(sku) DO UPDATE SET name=excluded.name,daily_mean=excluded.daily_mean,
          daily_std=excluded.daily_std,lead_time=excluded.lead_time,unit_cost=excluded.unit_cost,
          holding_cost=excluded.holding_cost,shortage_cost=excluded.shortage_cost,
          order_cost=excluded.order_cost,initial_inventory=excluded.initial_inventory,
          capacity=excluded.capacity,seasonality=excluded.seasonality""",
          (p.sku,p.name,p.daily_mean,p.daily_std,p.lead_time,p.unit_cost,p.holding_cost,
           p.shortage_cost,p.order_cost,p.initial_inventory,p.capacity,p.seasonality))
        self.conn.commit()
    def upsert_products(self,products):
        for p in products: self.upsert_product(p)
    def list_products(self):
        rows=self.conn.execute("SELECT * FROM products ORDER BY sku").fetchall()
        return [Product(**dict(r)) for r in rows]
    def record_demand(self,sku,series,start_day=0):
        self.conn.executemany("INSERT OR REPLACE INTO demand_history VALUES (?,?,?)",
            [(sku,start_day+i,int(v)) for i,v in enumerate(series)])
        self.conn.commit()
    def demand_series(self,sku):
        rows=self.conn.execute("SELECT demand FROM demand_history WHERE sku=? ORDER BY day",(sku,)).fetchall()
        return [r[0] for r in rows]
    def record_run(self,policy,scenario,summary):
        cur=self.conn.execute("""INSERT INTO simulation_runs(policy,scenario,days,total_cost,fill_rate,orders,details_json)
          VALUES (?,?,?,?,?,?,?)""",(policy,scenario,summary["days"],summary["total_cost"],
          summary["fill_rate"],summary["orders"],
          json.dumps({k:v for k,v in summary.items() if k!="history"})))
        self.conn.commit(); return cur.lastrowid
    def list_runs(self,limit=20):
        rows=self.conn.execute("SELECT id,policy,scenario,days,total_cost,fill_rate,orders,created_at FROM simulation_runs ORDER BY id DESC LIMIT ?",(limit,)).fetchall()
        return [dict(r) for r in rows]
    def best_run(self):
        row=self.conn.execute("SELECT * FROM simulation_runs ORDER BY total_cost ASC LIMIT 1").fetchone()
        return dict(row) if row else None

PRODUCT_FIELDS=["sku","name","daily_mean","daily_std","lead_time","unit_cost","holding_cost",
                "shortage_cost","order_cost","initial_inventory","capacity","seasonality"]

def export_products_csv(products,path):
    with open(path,"w",newline="",encoding="utf-8") as f:
        w=csv.DictWriter(f,fieldnames=PRODUCT_FIELDS); w.writeheader()
        for p in products: w.writerow({k:getattr(p,k) for k in PRODUCT_FIELDS})
    return str(path)

def import_products_csv(path):
    products=[]
    with open(path,newline="",encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            products.append(Product(
              sku=row["sku"].strip(),name=row["name"].strip(),
              daily_mean=float(row["daily_mean"]),daily_std=float(row["daily_std"]),
              lead_time=int(float(row["lead_time"])),unit_cost=float(row["unit_cost"]),
              holding_cost=float(row["holding_cost"]),shortage_cost=float(row["shortage_cost"]),
              order_cost=float(row["order_cost"]),initial_inventory=int(float(row["initial_inventory"])),
              capacity=int(float(row["capacity"])),seasonality=float(row.get("seasonality") or 0)).validate())
    if not products: raise ValueError("no products in CSV")
    return products

def export_results_csv(rows,path):
    if not rows: raise ValueError("no rows")
    fields=[k for k in rows[0] if k!="per_sku"]
    with open(path,"w",newline="",encoding="utf-8") as f:
        w=csv.DictWriter(f,fieldnames=fields,extrasaction="ignore"); w.writeheader(); w.writerows(rows)
    return str(path)

def import_demand_csv(path):
    series={}
    with open(path,newline="",encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            series.setdefault(row["sku"].strip(),[]).append(float(row["demand"]))
    return series
