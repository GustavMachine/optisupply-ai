import sqlite3
import pytest
from src.optisupply.forecast import predict, metrics, evaluate, run, MODELS
from src.optisupply.ingest import SCHEMA

@pytest.mark.parametrize('model', MODELS)
def test_zero(model):
    assert predict([0]*30,28,model)==[0]*28

def test_weekly():
    assert predict(list(range(7))*10,14,'seasonal_naive')==list(range(7))*2

def test_sba():
    assert predict([0,4]*10,1,'croston')==[2]
    assert predict([0,4]*10,1,'sba')==[1.9]

def test_metrics():
    assert metrics([0,0],[1,1])=={'mae':1,'rmse':1,'wape':None,'bias':1}

def test_holdout_isolation():
    a=[1,2,3,4,5,6,7]*60
    x=evaluate(a)
    y=evaluate(a[:-28]+[999]*28)
    for k in ('model','selection_metrics','test_forecast','lower','upper'):
        assert x[k]==y[k]
    assert x['test_metrics']!=y['test_metrics']

def test_interval():
    r=evaluate([3]*300)
    assert r['test_coverage']==1 and r['test_metrics']['mae']==0
    assert all(0<=l<=p<=u for l,p,u in zip(r['lower'],r['test_forecast'],r['upper']))

def test_short():
    with pytest.raises(ValueError): evaluate([1]*30)

def test_sql_pipeline(tmp_path):
    db=tmp_path/'m5.sqlite'
    with sqlite3.connect(db) as c:
        c.executescript(SCHEMA)
        c.execute("INSERT INTO series VALUES ('s','i','d','c','st','state')")
        c.executemany('INSERT INTO sales VALUES (?,?,?)',[('s',i,i%7) for i in range(1,301)])
    report=run(db)
    assert len(report['results'])==1 and report['results'][0]['test_metrics']['mae']==0
