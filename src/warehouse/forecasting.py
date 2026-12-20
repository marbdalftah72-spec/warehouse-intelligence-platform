"""Demand forecasting methods implemented from scratch (stdlib only)."""
from __future__ import annotations
import math
from statistics import mean, pstdev

def _check(series):
    if not series:
        raise ValueError("series must not be empty")
    if any((not isinstance(x,(int,float))) or math.isnan(x) for x in series):
        raise ValueError("series must contain numbers")

def moving_average(series, window=7, horizon=1):
    _check(series); window=max(1,min(window,len(series)))
    level=mean(series[-window:])
    return [level]*horizon

def weighted_moving_average(series, weights=None, horizon=1):
    _check(series)
    if weights is None:
        weights=list(range(1,min(len(series),7)+1))
    w=weights[-len(series):]; data=series[-len(w):]
    level=sum(a*b for a,b in zip(data,w))/sum(w)
    return [level]*horizon

def exponential_smoothing(series, alpha=0.3, horizon=1):
    _check(series)
    if not 0<alpha<=1: raise ValueError("alpha in (0,1]")
    level=float(series[0])
    for x in series[1:]:
        level=alpha*x+(1-alpha)*level
    return [level]*horizon

def holt_linear(series, alpha=0.4, beta=0.2, horizon=1):
    _check(series)
    if len(series)==1: return [float(series[0])]*horizon
    level=float(series[0]); trend=float(series[1]-series[0])
    for x in series[1:]:
        prev=level
        level=alpha*x+(1-alpha)*(level+trend)
        trend=beta*(level-prev)+(1-beta)*trend
    return [max(0.0, level+trend*(h+1)) for h in range(horizon)]

def seasonal_naive(series, season=7, horizon=1):
    _check(series)
    if len(series)<season:
        return moving_average(series,len(series),horizon)
    base=series[-season:]
    return [float(base[h%season]) for h in range(horizon)]

def linear_regression_forecast(series, horizon=1):
    _check(series); n=len(series)
    if n==1: return [float(series[0])]*horizon
    xs=list(range(n)); mx=mean(xs); my=mean(series)
    den=sum((x-mx)**2 for x in xs)
    slope=sum((x-mx)*(y-my) for x,y in zip(xs,series))/den if den else 0.0
    intercept=my-slope*mx
    return [max(0.0, intercept+slope*(n+h)) for h in range(horizon)]

METHODS={
 "moving_average": lambda s,h: moving_average(s,7,h),
 "weighted_moving_average": lambda s,h: weighted_moving_average(s,None,h),
 "exponential_smoothing": lambda s,h: exponential_smoothing(s,0.3,h),
 "holt_linear": lambda s,h: holt_linear(s,0.4,0.2,h),
 "seasonal_naive": lambda s,h: seasonal_naive(s,7,h),
 "linear_regression": lambda s,h: linear_regression_forecast(s,h),
}

def mae(actual,predicted):
    return mean(abs(a-p) for a,p in zip(actual,predicted))
def rmse(actual,predicted):
    return math.sqrt(mean((a-p)**2 for a,p in zip(actual,predicted)))
def mape(actual,predicted):
    pairs=[(a,p) for a,p in zip(actual,predicted) if a!=0]
    if not pairs: return 0.0
    return 100.0*mean(abs(a-p)/abs(a) for a,p in pairs)

def backtest(series, method, holdout=14):
    _check(series)
    if len(series)<=holdout+2: raise ValueError("series too short for holdout")
    train,actual=series[:-holdout],series[-holdout:]
    pred=METHODS[method](train,holdout)
    return {"method":method,"mae":mae(actual,pred),"rmse":rmse(actual,pred),
            "mape":mape(actual,pred),"predicted":pred,"actual":list(actual)}

def best_method(series, holdout=14):
    results=[backtest(series,m,holdout) for m in METHODS]
    return min(results,key=lambda r:r["mae"]), results

def demand_stats(series):
    _check(series)
    return {"mean":mean(series),"std":pstdev(series) if len(series)>1 else 0.0,
            "min":min(series),"max":max(series),"total":sum(series),
            "cv":(pstdev(series)/mean(series)) if len(series)>1 and mean(series) else 0.0}
