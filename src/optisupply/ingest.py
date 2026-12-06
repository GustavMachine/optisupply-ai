"""Streaming M5 CSV ingestion with transactional SQLite staging and audit."""
import argparse
import csv
import json
import math
import sqlite3
from datetime import date, timedelta
from pathlib import Path
from .contract import inspect

SCHEMA = '''
CREATE TABLE calendar(day INTEGER PRIMARY KEY, date TEXT UNIQUE NOT NULL, week INTEGER NOT NULL);
CREATE TABLE series(id TEXT PRIMARY KEY, item TEXT NOT NULL, department TEXT NOT NULL, category TEXT NOT NULL, store TEXT NOT NULL, state TEXT NOT NULL, UNIQUE(item,store));
CREATE TABLE price(store TEXT NOT NULL,item TEXT NOT NULL,week INTEGER NOT NULL,price REAL NOT NULL CHECK(price>0),PRIMARY KEY(store,item,week));
CREATE TABLE sales(id TEXT NOT NULL REFERENCES series(id), day INTEGER NOT NULL REFERENCES calendar(day), units INTEGER NOT NULL CHECK(units>=0),PRIMARY KEY(id,day));
CREATE INDEX sales_day ON sales(day);
CREATE VIEW observed_sales AS SELECT s.id,s.day,c.date,c.week,m.item,m.store,m.department,m.category,m.state,s.units,p.price AS selling_price FROM sales s JOIN calendar c USING(day) JOIN series m USING(id) LEFT JOIN price p ON p.item=m.item AND p.store=m.store AND p.week=c.week;
'''

def rows(path):
    with path.open(encoding='utf-8-sig', newline='') as f:
        yield from csv.DictReader(f)


def day_number(value):
    if not value.startswith('d_') or int(value[2:]) < 1:
        raise ValueError(f'Invalid day: {value}')
    return int(value[2:])


def ingest(root: Path, target: Path, *, days=1941, verify=True):
    if target.exists():
        raise FileExistsError(target)
    if not 1 <= days <= 1941:
        raise ValueError('days must be between 1 and 1941')
    manifest = inspect(root) if verify else None
    con = sqlite3.connect(target)
    try:
        con.execute('PRAGMA foreign_keys=ON')
        con.executescript(SCHEMA)
        with con:
            for r in rows(root/'calendar.csv'):
                con.execute('INSERT INTO calendar VALUES (?,?,?)', (day_number(r['d']),date.fromisoformat(r['date']).isoformat(),int(r['wm_yr_wk'])))
            cal = con.execute('SELECT day,date FROM calendar ORDER BY day').fetchall()
            if not cal or cal[0][0]!=1 or cal[-1][0]<days or any(b[0]!=a[0]+1 or date.fromisoformat(b[1])-date.fromisoformat(a[1])!=timedelta(days=1) for a,b in zip(cal,cal[1:])):
                raise ValueError('Calendar must cover consecutive days')
            for r in rows(root/'sell_prices.csv'):
                p=float(r['sell_price'])
                if not math.isfinite(p) or p<=0: raise ValueError('Invalid selling price')
                if not r['store_id'] or not r['item_id']: raise ValueError('Empty price key')
                con.execute('INSERT INTO price VALUES (?,?,?,?)',(r['store_id'],r['item_id'],int(r['wm_yr_wk']),p))
            for r in rows(root/'sales_train_evaluation.csv'):
                keys=[r[k] for k in ('id','item_id','dept_id','cat_id','store_id','state_id')]
                if not all(keys): raise ValueError('Empty series key')
                con.execute('INSERT INTO series VALUES (?,?,?,?,?,?)',keys)
                con.executemany('INSERT INTO sales VALUES (?,?,?)', ((keys[0],d,int(r[f'd_{d}'])) for d in range(1,days+1)))
            audit={k:con.execute(f'SELECT count(*) FROM {k}').fetchone()[0] for k in ('calendar','price','series','sales')}
            if not audit['series'] or not audit['price']: raise ValueError('Empty source table')
            audit['zero_sales']=con.execute('SELECT count(*) FROM sales WHERE units=0').fetchone()[0]
            audit['missing_price']=con.execute('SELECT count(*) FROM observed_sales WHERE selling_price IS NULL').fetchone()[0]
            audit['positive_sales_missing_price']=con.execute('SELECT count(*) FROM observed_sales WHERE units>0 AND selling_price IS NULL').fetchone()[0]
            audit['source_manifest']=manifest
            audit['days']=days
            audit['source_verified_headers_and_hashes']=verify
        return audit
    except BaseException:
        con.close()
        target.unlink(missing_ok=True)
        raise
    finally:
        con.close()


def select_series(con, train_end, limit=30):
    """Deterministic stratified selection using training observations only."""
    if train_end<1 or limit<1: raise ValueError('Positive cutoff and limit required')
    return con.execute('''WITH stats AS (SELECT id,avg(units) mean_units,avg(CASE WHEN units=0 THEN 1.0 ELSE 0.0 END) zero_share FROM sales WHERE day<=? GROUP BY id), profiles AS (SELECT *,CASE WHEN zero_share>=0.75 THEN 'sparse' WHEN zero_share>=0.25 THEN 'intermittent' ELSE 'regular' END profile FROM stats), ranked AS (SELECT *,row_number() OVER(PARTITION BY profile ORDER BY id) rn FROM profiles) SELECT id,profile,mean_units,zero_share FROM ranked ORDER BY rn,profile,id LIMIT ?''',(train_end,limit)).fetchall()


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('raw',type=Path); p.add_argument('database',type=Path); p.add_argument('--audit',type=Path,required=True)
    a=p.parse_args(); audit=ingest(a.raw,a.database)
    with sqlite3.connect(a.database) as con:
        audit['training_end']=1913
        audit['selected_series']=select_series(con,1913)
    a.audit.write_text(json.dumps(audit,indent=2)+'\n')

if __name__=='__main__': main()
