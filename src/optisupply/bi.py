"""Export benchmark ledger and dimensional tables for business intelligence."""
import csv
import json
from pathlib import Path


def export(report, destination):
    dest = Path(destination)
    dest.mkdir(parents=True, exist_ok=True)
    rows = []
    for scenario, runs in [('baseline', report['runs'])]:
        for run in runs:
            key = scenario if scenario == 'baseline' else f"budget_{run['budget_factor']:.2f}"
            for r in run['rows']:
                rows.append(dict(scenario=key, policy=run['policy'], **r,
                                 data_status=report['data_status'], economics_status=report['economics_status']))
    def write(name, records):
        with (dest / f'{name}.csv').open('w', newline='', encoding='utf-8') as f:
            w = csv.DictWriter(f, fieldnames=list(records[0])); w.writeheader(); w.writerows(records)
    write('ledger', rows)
    write('sensitivity', [dict(budget_factor=r['budget_factor'], policy=r['policy'], total_cost=r['total_cost'], fill_rate=r['fill_rate'], lost_units=r['lost_units'], average_inventory=r['average_inventory'], budget_used=r['budget_used']) for r in report['sensitivity']])
    for field in ('scenario', 'policy', 'id', 'day'):
        write('dim_' + field, [{field: v} for v in sorted({r[field] for r in rows})])
    return rows


if __name__ == '__main__':
    import sys
    export(json.loads(Path(sys.argv[1]).read_text()), sys.argv[2])
