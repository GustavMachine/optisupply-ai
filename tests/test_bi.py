import json
import csv
from pathlib import Path
import pytest
from src.optisupply.bi import export

@pytest.mark.parametrize('index',range(4))
def test_reconcile(tmp_path,index):
    report=json.loads(Path('examples/benchmark-result.json').read_text())
    rows=export(report,tmp_path)
    run=report['runs'][index]
    selected=[r for r in rows if r['scenario']=='baseline' and r['policy']==run['policy']]
    assert sum(sum(r[k] for k in ('purchase','ordering','holding','shortage')) for r in selected)==pytest.approx(run['total_cost'])
    assert 1-sum(r['lost_sales'] for r in selected)/sum(r['demand'] for r in selected)==pytest.approx(run['fill_rate'])
    assert sum(r['inventory'] for r in selected)/len({r['day'] for r in selected})==pytest.approx(run['average_inventory'])
    assert len(list(csv.DictReader((tmp_path/'ledger.csv').open())))==len(rows)
