import pytest
from src.optisupply.benchmark import replay, benchmark, POLICIES


def item(**kw):
    return dict(id='a',history=[2]*28,actual=[2]*8,initial_inventory=0,lead_time=1,min_order=2,unit_cost=1.,order_cost=2.,holding_cost=.1,shortage_cost=5.,volume=1.,**{}) | kw

@pytest.mark.parametrize('policy',POLICIES)
def test_conservation(policy):
    i=item(); r=replay([i],50,12,policy); stock=0
    for d in r['rows']:
        assert d['arrival']==(r['rows'][d['day']-2]['order'] if d['day']>1 else 0)
        stock+=d['arrival']-d['demand']+d['lost_sales']; assert stock==d['inventory']>=0
        assert d['order']==0 or d['order']>=2
    assert r['budget_used']<=50 and r['total_cost']==pytest.approx(sum(r['costs'].values()))

@pytest.mark.parametrize('policy',POLICIES)
def test_no_future_leakage(policy):
    a=replay([item()],50,12,policy); b=replay([item(actual=[99]*8)],50,12,policy)
    assert a['rows'][0]['order']==b['rows'][0]['order']

@pytest.mark.parametrize('policy',POLICIES)
def test_zero_budget(policy):
    r=replay([item()],0,12,policy); assert r['lost_units']==16 and r['budget_used']==0

def test_sensitivity():
    r=benchmark(dict(items=[item()],budget=50,capacity=12)); assert len(r['sensitivity'])==12

def test_zero_demand():
    assert replay([item(actual=[0]*8)],50,12,'periodic')['fill_rate'] is None

def test_shared_capacity():
    r=replay([item(),item(id='b')],30,5,'periodic'); assert all(sum(x['inventory'] for x in r['rows'] if x['day']==t)<=5 for t in range(1,9))
