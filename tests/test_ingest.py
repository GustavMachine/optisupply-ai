import csv
import sqlite3
import pytest
from src.optisupply.ingest import ingest,select_series

def write(p, header, records):
    with p.open('w',newline='') as f:
        w=csv.writer(f); w.writerow(header); w.writerows(records)

@pytest.fixture
def raw(tmp_path):
    write(tmp_path/'calendar.csv',['d','date','wm_yr_wk'],[['d_1','2011-01-29',1],['d_2','2011-01-30',1],['d_3','2011-01-31',1]])
    write(tmp_path/'sell_prices.csv',['store_id','item_id','wm_yr_wk','sell_price'],[['S','A',1,3]])
    write(tmp_path/'sales_train_evaluation.csv',['id','item_id','dept_id','cat_id','store_id','state_id','d_1','d_2','d_3'],[['a','A','D','C','S','ST',0,2,4],['b','B','D','C','S','ST',0,0,9]])
    return tmp_path

def test_audit(raw):
    a=ingest(raw,raw/'db',days=3,verify=False)
    assert (a['sales'],a['zero_sales'],a['missing_price'],a['positive_sales_missing_price'])==(6,3,3,1)
    with sqlite3.connect(raw/'db') as c:
        assert c.execute('SELECT selling_price FROM observed_sales WHERE id="b" AND day=1').fetchone()==(None,)

def test_training_only(raw):
    ingest(raw,raw/'db',days=3,verify=False)
    with sqlite3.connect(raw/'db') as c:
        before=select_series(c,2)
        c.execute('UPDATE sales SET units=999 WHERE day=3')
        assert select_series(c,2)==before
        assert {r[0]:r[1] for r in before}=={'a':'intermittent','b':'sparse'}

def test_duplicate_price(raw):
    with (raw/'sell_prices.csv').open('a') as f: f.write('S,A,1,2\n')
    with pytest.raises(sqlite3.IntegrityError): ingest(raw,raw/'db',days=3,verify=False)
    assert not (raw/'db').exists()

def test_negative_units(raw):
    p=raw/'sales_train_evaluation.csv'; p.write_text(p.read_text().replace('0,2,4','0,-2,4'))
    with pytest.raises(sqlite3.IntegrityError): ingest(raw,raw/'db',days=3,verify=False)
    assert not (raw/'db').exists()

def test_header_gate(raw):
    with pytest.raises(ValueError): ingest(raw,raw/'db',days=3)
    assert not (raw/'db').exists()

def test_existing_database(raw):
    p=raw/'db'; p.write_text('keep')
    with pytest.raises(FileExistsError): ingest(raw,p,days=3,verify=False)
    assert p.read_text()=='keep'
