"""Inventory optimization formulas implemented from scratch."""
from __future__ import annotations
import math

def _positive(name,v):
    if v<=0: raise ValueError(f"{name} must be positive")

def eoq(annual_demand, order_cost, holding_cost_per_unit_year):
    _positive("annual_demand",annual_demand); _positive("order_cost",order_cost)
    _positive("holding_cost",holding_cost_per_unit_year)
    return math.sqrt(2*annual_demand*order_cost/holding_cost_per_unit_year)

def z_for_service_level(service_level):
    """Inverse standard normal CDF (Acklam approximation)."""
    if not 0<service_level<1: raise ValueError("service_level in (0,1)")
    a=[-3.969683028665376e+01,2.209460984245205e+02,-2.759285984469534e+02,
       1.383577518672690e+02,-3.066479806614716e+01,2.506628277459239e+00]
    b=[-5.447609879822406e+01,1.615858368580409e+02,-1.556989798598866e+02,
       6.680131188771972e+01,-1.328068155288572e+01]
    c=[-7.784894002430293e-03,-3.223964580411365e-01,-2.400758277161838e+00,
       -2.549732539343734e+00,4.374664141464968e+00,2.938163982698783e+00]
    d=[7.784695709041462e-03,3.224671290700398e-01,2.445134137142996e+00,
       3.754408661907416e+00]
    plow,phigh=0.02425,1-0.02425; p=service_level
    if p<plow:
        q=math.sqrt(-2*math.log(p))
        return (((((c[0]*q+c[1])*q+c[2])*q+c[3])*q+c[4])*q+c[5])/((((d[0]*q+d[1])*q+d[2])*q+d[3])*q+1)
    if p>phigh:
        q=math.sqrt(-2*math.log(1-p))
        return -(((((c[0]*q+c[1])*q+c[2])*q+c[3])*q+c[4])*q+c[5])/((((d[0]*q+d[1])*q+d[2])*q+d[3])*q+1)
    q=p-0.5; r=q*q
    return (((((a[0]*r+a[1])*r+a[2])*r+a[3])*r+a[4])*r+a[5])*q/(((((b[0]*r+b[1])*r+b[2])*r+b[3])*r+b[4])*r+1)

def safety_stock(daily_std, lead_time_days, service_level=0.95, lead_time_std=0.0, daily_mean=0.0):
    if daily_std<0 or lead_time_days<0: raise ValueError("negative input")
    z=z_for_service_level(service_level)
    var=lead_time_days*daily_std**2 + (daily_mean**2)*(lead_time_std**2)
    return z*math.sqrt(var)

def reorder_point(daily_mean, lead_time_days, daily_std=0.0, service_level=0.95, lead_time_std=0.0):
    return daily_mean*lead_time_days + safety_stock(daily_std,lead_time_days,service_level,lead_time_std,daily_mean)

def order_up_to_level(daily_mean, lead_time_days, review_period_days, daily_std=0.0, service_level=0.95):
    cover=lead_time_days+review_period_days
    return daily_mean*cover + safety_stock(daily_std,cover,service_level)

def total_annual_cost(annual_demand, order_qty, order_cost, holding_cost, unit_cost=0.0):
    _positive("order_qty",order_qty)
    return (annual_demand/order_qty)*order_cost + (order_qty/2)*holding_cost + annual_demand*unit_cost

def optimize_reorder(daily_mean,daily_std,lead_time_days,order_cost,holding_cost_per_unit_year,
                     service_level=0.95):
    annual=daily_mean*365
    q=eoq(annual,order_cost,holding_cost_per_unit_year)
    rop=reorder_point(daily_mean,lead_time_days,daily_std,service_level)
    return {"annual_demand":annual,"eoq":q,"reorder_point":rop,
            "safety_stock":rop-daily_mean*lead_time_days,
            "orders_per_year":annual/q,
            "cycle_days":q/daily_mean if daily_mean else 0.0,
            "annual_cost":total_annual_cost(annual,q,order_cost,holding_cost_per_unit_year)}
