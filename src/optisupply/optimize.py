"""Deterministic multi-item lost-sales lot sizing with shared constraints."""
import argparse
import json
import math
from pathlib import Path
import numpy as np
from scipy.optimize import milp, Bounds, LinearConstraint
from scipy.sparse import coo_matrix


def solve(items, budget, capacity, fill_rate=0.0):
    if not items or not all(math.isfinite(v) and v >= 0 for v in (budget, capacity, fill_rate)) or fill_rate > 1:
        raise ValueError('Invalid scenario')
    T = len(items[0]['demand'])
    if not T or len({i['id'] for i in items}) != len(items):
        raise ValueError('Empty horizon or duplicate IDs')
    N = len(items)*T*4
    c = np.zeros(N); ub = np.full(N, np.inf)
    rr=[]; cc=[]; vv=[]; lo=[]; hi=[]
    def idx(i,t,k): return (i*T+t)*4+k
    def row(terms, lower=-np.inf, upper=np.inf):
        for j,v in terms.items():
            rr.append(len(lo)); cc.append(j); vv.append(v)
        lo.append(lower); hi.append(upper)
    for i,item in enumerate(items):
        d=item['demand']; L=item['lead_time']; m=item['min_order']; initial=item['initial_inventory']
        costs=[item[k] for k in ('unit_cost','order_cost','holding_cost','shortage_cost')]
        vol=item['volume']
        if len(d)!=T or any(not isinstance(v,int) or v<0 for v in [*d,L,m,initial]) or any(not math.isfinite(v) or v<0 for v in costs) or not math.isfinite(vol) or vol<=0:
            raise ValueError('Invalid item parameters')
        # Safe upper bound from storage plus contemporaneous demand, avoiding arbitrary big-M.
        M=max(m, math.floor(capacity/vol)+max(d))
        for t in range(T):
            q,y,I,U=[idx(i,t,k) for k in range(4)]
            c[[q,y,I,U]]=costs
            ub[[q,y,I,U]]=[M if t+L<T else 0,1,math.floor(capacity/vol),d[t]]
            row({q:1,y:-M},upper=0)
            row({q:1,y:-max(1,m)},lower=0)
            terms={I:1,U:-1}
            if t: terms[idx(i,t-1,2)]=-1
            if t>=L: terms[idx(i,t-L,0)]=-1
            rhs=(initial if t==0 else 0)-d[t]
            row(terms,rhs,rhs)
        # Per-item fill rate, not aggregate masking low-volume items.
        row({idx(i,t,3):1 for t in range(T)},upper=(1-fill_rate)*sum(d)+1e-8)
    row({idx(i,t,k):c[idx(i,t,k)] for i in range(len(items)) for t in range(T) for k in (0,1)},upper=budget)
    for t in range(T):
        row({idx(i,t,2):item['volume'] for i,item in enumerate(items)},upper=capacity)
    A=coo_matrix((vv,(rr,cc)),shape=(len(lo),N)).tocsc()
    result=milp(c,integrality=np.ones(N),bounds=Bounds(np.zeros(N),ub),constraints=LinearConstraint(A,lo,hi),options={'mip_rel_gap':0.0})
    if result.status!=0 or result.x is None:
        return {'status': 'infeasible' if result.status==2 else 'not_optimal','solver_message':result.message}
    x=np.rint(result.x).astype(int)
    if np.max(np.abs(result.x-x))>1e-5 or np.any(A@x<np.array(lo)-1e-6) or np.any(A@x>np.array(hi)+1e-6) or np.any(x<0) or np.any(x>ub+1e-6):
        raise RuntimeError('Solution failed independent feasibility check')
    plans=[]
    for i,item in enumerate(items):
        days=[]
        for t,d in enumerate(item['demand']):
            q,y,I,U=map(int,x[idx(i,t,0):idx(i,t,0)+4]); L=item['lead_time']
            days.append(dict(day=t+1,demand=d,order=q,arrival=int(x[idx(i,t-L,0)]) if t>=L else 0,inventory=I,lost_sales=U,order_placed=y))
        plans.append({'id':item['id'],'days':days})
    components={name:float(sum(c[j]*x[j] for j in range(k,N,4))) for k,name in enumerate(['purchase','ordering','holding','shortage'])}
    return {'status':'optimal','objective':sum(components.values()),'costs':components,'plans':plans,'mip_gap':float(result.mip_gap),'data_status':'hypothetical operating scenario'}


def from_forecast(report, parameters):
    """Convert expected sales to integer planning demand using half-up rounding."""
    by_id=parameters['items']; items=[]
    for series in report['results']:
        sid=series['id']
        values=series['future_forecast']
        if any(not math.isfinite(v) or v<0 for v in values): raise ValueError('Invalid forecast')
        items.append({**by_id[sid],'id':sid,'demand':[math.floor(v+0.5) for v in values]})
    return solve(items,parameters['budget'],parameters['capacity'],parameters.get('fill_rate',0))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('scenario',type=Path); p.add_argument('output',type=Path); p.add_argument('--forecast',type=Path)
    a=p.parse_args(); s=json.loads(a.scenario.read_text())
    result=from_forecast(json.loads(a.forecast.read_text()),s) if a.forecast else solve(s['items'],s['budget'],s['capacity'],s.get('fill_rate',0))
    a.output.write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')

if __name__=='__main__': main()
