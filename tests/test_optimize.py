import pytest
from src.optisupply.optimize import solve, from_forecast

def item(**kw):
    return dict(id='A',demand=[2,2],lead_time=0,min_order=1,initial_inventory=0,unit_cost=1,order_cost=3,holding_cost=0.5,shortage_cost=20,volume=1,**{}) | kw

def test_known_optimum():
    r=solve([item()],100,100,1)
    assert r['status']=='optimal' and r['objective']==8
    assert [d['order'] for d in r['plans'][0]['days']]==[4,0]

def test_lead_time():
    r=solve([item(lead_time=1)],100,100)
    d=r['plans'][0]['days']; assert d[0]['lost_sales']==2 and d[1]['arrival']==2 and d[1]['order']==0

def test_impossible_service():
    assert solve([item(lead_time=1)],100,100,1)['status']=='infeasible'

def test_shared_budget():
    r=solve([item(order_cost=0),item(id='B',order_cost=0)],3,100)
    assert r['costs']['purchase']<=3
    assert sum(d['lost_sales'] for p in r['plans'] for d in p['days'])==5

def test_capacity():
    r=solve([item(min_order=4)],100,1,1)
    assert r['status']=='infeasible'

def test_minimum_order():
    r=solve([item(demand=[1],min_order=3)],100,10,1)
    assert r['plans'][0]['days'][0]['order']==3

def test_initial_inventory():
    r=solve([item(initial_inventory=4)],100,100,1)
    assert r['costs']['purchase']==0

def test_zero_demand():
    assert solve([item(demand=[0,0])],0,0,1)['objective']==0

def test_invalid():
    with pytest.raises(ValueError): solve([item(demand=[-1])],100,100)

def test_forecast_integration():
    p=item(); p.pop('demand'); p.pop('id')
    r=from_forecast({'results':[{'id':'A','future_forecast':[1.6,2.4]}]}, {'items':{'A':p},'budget':100,'capacity':100,'fill_rate':1})
    assert r['objective']==8

def test_brute_force_crosscheck():
    from itertools import product
    p=item(demand=[2,3],order_cost=2,holding_cost=1)
    costs=[]
    for q0,q1 in product(range(6),repeat=2):
        i0=q0-2; i1=i0+q1-3
        if min(i0,i1)<0 or max(i0,i1)>3: continue
        cost=q0+q1+2*((q0>0)+(q1>0))+i0+i1
        costs.append(cost)
    assert solve([p],100,3,1)['objective']==min(costs)
