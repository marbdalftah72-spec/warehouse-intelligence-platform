"""Stdlib HTTP server: dashboard UI + JSON API."""
from __future__ import annotations
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from .inventory import default_products, run_policy
from .policies import RandomPolicy, ReorderPointPolicy, BaseStockPolicy, GreedyPolicy, QLearningPolicy
from .kpi import compare_policies
from .forecasting import METHODS, best_method
from .scenarios import PRESET_SCENARIOS, plan_scenarios

WEB_DIR=Path(__file__).resolve().parents[2]/"web"
_Q_CACHE={}

def get_policies():
    products=default_products()
    if "q" not in _Q_CACHE:
        q=QLearningPolicy(); q.train(products,episodes=200,horizon=180)
        _Q_CACHE["q"]=q
    return {"random":RandomPolicy(),"reorder_point":ReorderPointPolicy(),
            "base_stock":BaseStockPolicy(),"greedy":GreedyPolicy(),
            "q_learning":_Q_CACHE["q"]}

def benchmark(horizon=365,seed=42):
    products=default_products(); results={}
    for name,policy in get_policies().items():
        results[name]=run_policy(policy,products,horizon=horizon,seed=seed)
    return compare_policies(results)

class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args): pass
    def _send(self,code,body,ctype="application/json; charset=utf-8"):
        data=body if isinstance(body,bytes) else body.encode("utf-8")
        self.send_response(code); self.send_header("Content-Type",ctype)
        self.send_header("Content-Length",str(len(data))); self.end_headers()
        self.wfile.write(data)
    def _json(self,obj,code=200): self._send(code,json.dumps(obj,ensure_ascii=False))
    def do_GET(self):
        path=self.path.split("?")[0]
        if path in ("/","/index.html"):
            f=WEB_DIR/"index.html"
            return self._send(200,f.read_bytes(),"text/html; charset=utf-8")
        if path=="/styles.css":
            return self._send(200,(WEB_DIR/"styles.css").read_bytes(),"text/css; charset=utf-8")
        if path=="/app.js":
            return self._send(200,(WEB_DIR/"app.js").read_bytes(),"text/javascript; charset=utf-8")
        if path=="/api/products":
            return self._json([vars(p) for p in default_products()])
        if path=="/api/benchmark":
            return self._json(benchmark())
        if path=="/api/scenarios":
            pols={k:v for k,v in get_policies().items() if k!="random"}
            return self._json(plan_scenarios(pols,default_products()))
        return self._json({"error":"not found"},404)
    def do_POST(self):
        length=int(self.headers.get("Content-Length",0))
        try: payload=json.loads(self.rfile.read(length) or b"{}")
        except json.JSONDecodeError: return self._json({"error":"bad json"},400)
        if self.path=="/api/forecast":
            series=[float(x) for x in payload.get("series",[])]
            horizon=int(payload.get("horizon",14))
            if len(series)<20: return self._json({"error":"need at least 20 points"},400)
            best,all_results=best_method(series,holdout=min(14,len(series)//3))
            return self._json({"best":best["method"],
                "forecast":METHODS[best["method"]](series,horizon),
                "backtests":[{k:r[k] for k in ("method","mae","rmse","mape")} for r in all_results]})
        if self.path=="/api/simulate":
            horizon=max(30,min(730,int(payload.get("horizon",365))))
            seed=int(payload.get("seed",42))
            return self._json(benchmark(horizon=horizon,seed=seed))
        return self._json({"error":"not found"},404)

def serve(host="127.0.0.1",port=8765):
    server=ThreadingHTTPServer((host,port),Handler)
    print(f"Warehouse Intelligence dashboard: http://{host}:{port}")
    server.serve_forever()
