"""Chronological policy replay with shared constraints and explicit hypothetical costs."""
import argparse
import json
import math
from pathlib import Path
from .forecast import predict
from .optimize import solve

POLICIES = ('periodic', 'reorder', 'forecast', 'milp')


def replay(items, budget, capacity, policy, review=7, horizon=14):
    if policy not in POLICIES or review < 1 or horizon < 1 or not items:
        raise ValueError('Invalid policy or horizon')
    if not all(math.isfinite(x) and x >= 0 for x in (budget, capacity)):
        raise ValueError('Invalid limits')
    T = len(items[0]['actual'])
    if not T or len({i['id'] for i in items}) != len(items):
        raise ValueError('Empty or duplicate series')
    # Use optimizer input validation without solving a large problem.
    for i in items:
        if len(i['actual']) != T or not i['history'] or any(type(v) is not int or v < 0 for v in [*i['actual'], *i['history'], i['lead_time'], i['min_order'], i['initial_inventory']]):
            raise ValueError('Invalid observations')
        if any(not math.isfinite(i[k]) or i[k]<0 for k in ('unit_cost','order_cost','holding_cost','shortage_cost')) or not math.isfinite(i['volume']) or i['volume']<=0:
            raise ValueError('Invalid economics')
    if sum(i['initial_inventory']*i['volume'] for i in items)>capacity:
        raise ValueError('Initial inventory exceeds capacity')
    state={i['id']: {'stock':i['initial_inventory'],'pending':{},'history':list(i['history'])} for i in items}
    remaining=float(budget); rows=[]; costs=dict(purchase=0.,ordering=0.,holding=0.,shortage=0.)
    for t in range(T):
        # Conservative admission: reserve space for ALL committed orders, independent of future sales.
        reserved=sum((state[i['id']]['stock']+sum(state[i['id']]['pending'].values()))*i['volume'] for i in items)
        proposed={}
        for i in items:
            s=state[i['id']]; L=i['lead_time']; position=s['stock']+sum(s['pending'].values()); h=s['history']; avg=sum(h[-28:])/len(h[-28:]); safety=math.ceil(avg*2)
            if policy=='periodic':
                q=max(0,math.ceil(avg*(review+L))+safety-position) if t%review==0 else 0
            elif policy=='reorder':
                q=max(0,math.ceil(avg*(review+L))+safety-position) if position<=math.ceil(avg*L)+safety else 0
            else:
                f=predict(h,max(horizon,L+review),i.get('model','sba'))
                q=max(0,math.ceil(sum(f[:L+review]))+safety-position)
            proposed[i['id']]=q
        if policy=='milp':
            # Existing MILP has no scheduled-arrivals input. Replan only when pipeline is empty;
            # otherwise wait for outstanding orders, avoiding fictitious inventory or arrivals.
            proposed={i['id']:0 for i in items}
            if not any(s['pending'] for s in state.values()):
                H=min(horizon,T-t)
                planning=[{**i,'initial_inventory':state[i['id']]['stock'],'demand':[math.floor(v+0.5) for v in predict(state[i['id']]['history'],H,i.get('model','sba'))]} for i in items]
                plan=solve(planning,remaining,capacity)
                if plan['status']!='optimal': raise RuntimeError('MILP replay: '+plan['status'])
                proposed={p['id']:p['days'][0]['order'] for p in plan['plans']}
        for i in sorted(items,key=lambda x:x['id']):
            sid=i['id']; s=state[sid]; L=i['lead_time']; q=proposed[sid]
            if t+L>=T: q=0
            if q>0:
                q=max(q,i['min_order'],1)
                space=max(0,math.floor((capacity-reserved+1e-9)/i['volume']))
                money=remaining-i['order_cost']
                affordable=0 if money<0 else (q if i['unit_cost']==0 else max(0,math.floor((money+1e-9)/i['unit_cost'])))
                q=min(q,space,affordable)
                if q<max(1,i['min_order']): q=0
            purchase=q*i['unit_cost']; ordering=i['order_cost'] if q else 0.
            remaining-=purchase+ordering; reserved+=q*i['volume']
            if q: s['pending'][t+L]=s['pending'].get(t+L,0)+q
            arrival=s['pending'].pop(t,0); available=s['stock']+arrival
            demand=i['actual'][t]; served=min(available,demand); lost=demand-served; s['stock']=available-served
            holding=s['stock']*i['holding_cost']; shortage=lost*i['shortage_cost']
            for k,v in zip(costs,(purchase,ordering,holding,shortage)): costs[k]+=v
            rows.append(dict(day=t+1,id=sid,demand=demand,order=q,arrival=arrival,inventory=s['stock'],lost_sales=lost,purchase=purchase,ordering=ordering,holding=holding,shortage=shortage))
        for i in items: state[i['id']]['history'].append(i['actual'][t])
        assert remaining>=-1e-6 and sum(s['stock']*i['volume'] for i in items for s in [state[i['id']]])<=capacity+1e-6
    total=sum(r['demand'] for r in rows); lost=sum(r['lost_sales'] for r in rows)
    return dict(policy=policy,costs=costs,total_cost=sum(costs.values()),fill_rate=1-lost/total if total else None,lost_units=lost,average_inventory=sum(r['inventory'] for r in rows)/T,stockout_item_days=sum(r['lost_sales']>0 for r in rows),budget_used=budget-remaining,rows=rows)


def benchmark(scenario):
    items=scenario['items']; budget=scenario['budget']; capacity=scenario['capacity']
    runs=[replay(items,budget,capacity,p,scenario.get('review',7),scenario.get('horizon',14)) for p in POLICIES]
    sensitivity=[]
    for factor in (.75,1.,1.25):
        for p in POLICIES:
            r=replay(items,budget*factor,capacity,p,scenario.get('review',7),scenario.get('horizon',14))
            sensitivity.append({k:v for k,v in r.items() if k!='rows'}|{'budget_factor':factor})
    return {'data_status':scenario.get('data_status','hypothetical example'),'economics_status':'hypothetical','runs':runs,'sensitivity':sensitivity}


def from_database(database, parameters, output, horizon=28, limit=30):
    import sqlite3
    from .forecast import evaluate
    from .ingest import select_series
    with sqlite3.connect(database) as con:
        last=con.execute('SELECT max(day) FROM sales').fetchone()[0]
        if last is None or last<28+9*horizon: raise ValueError('Insufficient history')
        items=[]
        for sid,*_ in select_series(con,last-9*horizon,limit):
            rows=con.execute('SELECT day,units FROM sales WHERE id=? ORDER BY day',(sid,)).fetchall()
            if [r[0] for r in rows]!=list(range(1,last+1)): raise ValueError('Nonconsecutive observations')
            values=[r[1] for r in rows]; history=values[:-horizon]
            items.append({**parameters['defaults'],'id':sid,'history':history,'actual':values[-horizon:],'model':evaluate(history,horizon)['model']})
    return benchmark({**parameters,'items':items,'data_status':'observed sales proxy replay; not actual uncensored demand'})


def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('scenario',type=Path); p.add_argument('output',type=Path); p.add_argument('--database',type=Path); p.add_argument('--limit',type=int,default=30); p.add_argument('--holdout',type=int,default=28); a=p.parse_args()
    s=json.loads(a.scenario.read_text()); result=from_database(a.database,s,a.output,a.holdout,a.limit) if a.database else benchmark(s)
    a.output.write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')

if __name__=='__main__': main()
