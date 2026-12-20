#!/usr/bin/env python3
"""LinkedIn images 2400x1800 with real measured simulation numbers."""
import json, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))
from PIL import Image, ImageDraw, ImageFont
from warehouse.optimization import optimize_reorder

W,H=2400,1800
BG=(11,18,32); PANEL=(19,31,51); LINE=(43,67,101); TEXT=(232,238,247)
MUTED=(169,188,210); AMBER=(245,158,11); TEAL=(45,212,191); GREEN=(34,197,94)
BLUE=(59,130,246); RED=(248,113,113)
FB="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FR="/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
def font(size,bold=False): return ImageFont.truetype(FB if bold else FR,size)
def canvas():
    img=Image.new("RGB",(W,H),BG); return img,ImageDraw.Draw(img)
def panel(d,x,y,w,h,r=28):
    d.rounded_rectangle([x,y,x+w,y+h],radius=r,fill=PANEL,outline=LINE,width=3)
def text(d,x,y,s,size=44,color=TEXT,bold=False,anchor="la"):
    d.text((x,y),s,font=font(size,bold),fill=color,anchor=anchor)
def header(d,title,sub):
    d.rectangle([0,0,W,300],fill=(14,42,71))
    d.rectangle([0,300,W,312],fill=AMBER)
    text(d,110,70,title,92,TEXT,True)
    text(d,112,195,sub,46,MUTED)
def footer(d,s="Simulation results measured from actual runs of this code — not real sales"):
    text(d,110,H-95,s,38,MUTED)
def bar(d,x,y,w,h,frac,color):
    d.rounded_rectangle([x,y,x+w,y+h],radius=h//2,fill=(30,45,70))
    if frac>0:
        d.rounded_rectangle([x,y,x+max(h,int(w*frac)),y+h],radius=h//2,fill=color)

data=json.loads((ROOT/"results"/"simulation_results.json").read_text(encoding="utf-8"))
rows=data["policies_seed42"]; by={r["policy"]:r for r in rows}
out=ROOT/"linkedin"; out.mkdir(exist_ok=True)
LABELS={"reorder_point":"Reorder point (EOQ)","q_learning":"Q-learning",
        "random":"Random","greedy":"Greedy","base_stock":"Base stock"}

# 1 — Cover / KPI dashboard
img,d=canvas(); header(d,"Warehouse Intelligence Platform",
    "Inventory simulation  •  Demand forecasting  •  Reorder optimization  •  RL policy comparison")
cards=[("12,892.66","cheapest policy cost\nreorder point"),
       ("99.40%","Q-learning fill rate\n216 lost units vs 826"),
       ("58","unit tests passing\npure Python stdlib"),
       ("5 × 365d","5 SKUs, same demand\nstream, seed 42")]
for i,(v,l) in enumerate(cards):
    x=110+i*555; panel(d,x,390,515,330)
    text(d,x+40,450,v,66,AMBER,True)
    for j,line in enumerate(l.split("\n")): text(d,x+40,565+j*56,line,39,MUTED)
panel(d,110,790,2180,760)
text(d,170,845,"Total cost by replenishment policy (lower is better)",54,TEXT,True)
maxcost=max(r["total_cost"] for r in rows)
for i,r in enumerate(rows):
    y=960+i*112
    text(d,170,y,LABELS[r["policy"]],44,TEXT,True)
    bar(d,800,y+4,980,52,r["total_cost"]/maxcost,GREEN if i==0 else TEAL if r["policy"]=="q_learning" else BLUE)
    text(d,1860,y,f"{r['total_cost']:,.0f}",46,AMBER,True)
text(d,170,1560,"Arabic RTL + English dashboard  •  SQLite + CSV  •  Scenario planner  •  JSON API",44,MUTED)
footer(d); img.save(out/"01_cover.png")

# 2 — Policy comparison table
img,d=canvas(); header(d,"Five policies. One demand stream.",
    "365-day simulation, 5 products, same seed for every policy")
panel(d,110,390,2180,1010)
cols=[("Policy",170),("Cost",860),("Fill %",1130),("Lost",1390),("Orders",1620),("Avg inv.",1890)]
for name,x in cols: text(d,x,450,name,46,TEAL,True)
d.line([170,530,2230,530],fill=LINE,width=3)
for i,r in enumerate(rows):
    y=575+i*150; color=GREEN if i==0 else TEXT
    text(d,170,y,LABELS[r["policy"]],48,color,True)
    text(d,860,y,f"{r['total_cost']:,.2f}",48,color)
    text(d,1130,y,f"{r['fill_rate_pct']:.2f}",48,color)
    text(d,1390,y,f"{r['lost_sales_units']:,}",48,color)
    text(d,1620,y,f"{r['orders_placed']:,}",48,color)
    text(d,1890,y,f"{r['avg_inventory_units']:.1f}",48,color)
    if i<4: d.line([170,y+95,2230,y+95],fill=LINE,width=2)
panel(d,110,1460,2180,210)
text(d,170,1505,"Honest reading: reorder point was cheapest. Q-learning cost +2.65% more",48,TEXT,True)
text(d,170,1575,"but cut lost sales 826 → 216. Base stock hit 100% fill at 4.7x the cost.",48,MUTED)
footer(d); img.save(out/"02_policy_comparison.png")

# 3 — Forecasting + optimization
img,d=canvas(); header(d,"Forecasting that picks its own method",
    "Six methods from scratch, ranked by 14-day backtest (synthetic seasonal series, labeled)")
methods=data["forecast_backtest"]["methods"]
panel(d,110,390,1280,1010)
text(d,170,445,"Backtest MAE by method (lower is better)",50,TEXT,True)
maxmae=max(m["mae"] for m in methods)
for i,m in enumerate(sorted(methods,key=lambda x:x["mae"])):
    y=560+i*135
    text(d,170,y,m["method"].replace("_"," "),42,TEXT,True)
    bar(d,170,y+62,780,44,m["mae"]/maxmae,GREEN if i==0 else BLUE)
    text(d,975,y+54,f"{m['mae']:.2f} / {m['mape']:.1f}%",38,AMBER,True)
panel(d,1450,390,840,1010)
text(d,1510,445,"Reorder optimization",50,TEXT,True)
opt=optimize_reorder(22,6,3,30,0.03*365)
lines=[("Example SKU","Coffee 500g"),("Daily demand","22 ± 6 units"),
       ("Lead time","3 days"),("EOQ",f"{opt['eoq']:.0f} units"),
       ("Safety stock",f"{opt['safety_stock']:.0f} units"),
       ("Reorder point",f"{opt['reorder_point']:.0f} units"),
       ("Orders / year",f"{opt['orders_per_year']:.1f}"),
       ("Cycle length",f"{opt['cycle_days']:.1f} days")]
for i,(k,v) in enumerate(lines):
    y=560+i*100
    text(d,1510,y,k,42,MUTED); text(d,2230,y,v,44,TEXT,True,anchor="ra")
panel(d,110,1460,2180,210)
text(d,170,1505,"Seasonal naive won (MAE 3.29). Holt linear lost badly (MAE 11.42).",48,TEXT,True)
text(d,170,1575,"The backtester exists so the data picks the method — not habit.",48,MUTED)
footer(d); img.save(out/"03_forecasting_optimization.png")

# 4 — Architecture + scenarios
img,d=canvas(); header(d,"Built as a platform, not a notebook",
    "Simulation environment → policies → KPIs → scenarios → dashboard")
boxes=[("Simulation\nEnvironment","demand, pipeline,\ncapacity, costs"),
       ("Forecasting +\nOptimization","6 methods, EOQ,\nsafety stock, ROP"),
       ("Policies","5 policies incl.\nQ-learning agent"),
       ("KPI +\nScenarios","fill rate, turnover,\n7 what-if shocks"),
       ("Dashboard\nAR / EN","RTL toggle, charts,\nJSON API, SQLite")]
for i,(t,s) in enumerate(boxes):
    x=110+i*448; panel(d,x,400,408,380)
    for j,line in enumerate(t.split("\n")): text(d,x+204,450+j*64,line,50,TEAL,True,anchor="ma")
    for j,line in enumerate(s.split("\n")): text(d,x+204,610+j*54,line,36,MUTED,anchor="ma")
    if i<4: text(d,x+428,545,"›",80,AMBER,True,anchor="ma")
panel(d,110,860,2180,640)
text(d,170,915,"Scenario planner — cheapest policy per shock",54,TEXT,True)
scen=data["best_per_scenario"]
names={"baseline":"Baseline","demand_surge_+40pct":"Demand surge +40%",
 "demand_drop_-30pct":"Demand drop −30%","supplier_delay_+4d":"Supplier delay +4 days",
 "storage_cost_x2":"Storage cost x2","stockout_penalty_x3":"Stockout penalty x3",
 "crisis_surge_and_delay":"Crisis: surge + delay"}
items=list(scen.items())
for i,(k,v) in enumerate(items):
    col=i%2; row=i//2; x=170+col*1100; y=1025+row*112
    text(d,x,y,names[k],44,TEXT,True)
    text(d,x,y+54,f"{LABELS[v['policy']]}  •  cost {v['total_cost']:,.0f}  •  fill {v['fill_rate_pct']:.1f}%",42,MUTED)
text(d,170,1560,"Q-learning training: episode cost 26,491 → 8,771 (300 episodes, 215 states)",44,AMBER,True)
footer(d); img.save(out/"04_architecture_scenarios.png")
print("images written")
