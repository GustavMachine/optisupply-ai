"""Validate source headers and hash files; not a full data audit."""
import csv
import hashlib
import json
from pathlib import Path
import sys

REQUIRED = {
    'calendar.csv': {'date', 'wm_yr_wk', 'd'},
    'sell_prices.csv': {'store_id', 'item_id', 'wm_yr_wk', 'sell_price'},
    'sales_train_evaluation.csv': {'id', 'item_id', 'dept_id', 'cat_id', 'store_id', 'state_id', *(f'd_{i}' for i in range(1, 1942))},
}


def inspect(root: Path) -> dict:
    manifest = {}
    for name, required in REQUIRED.items():
        path = root / name
        with path.open(encoding='utf-8-sig', newline='') as f:
            header = next(csv.reader(f), [])
        missing = required.difference(header)
        if missing or len(header) != len(set(header)):
            raise ValueError(f'{name}: invalid header; missing={sorted(missing)}')
        with path.open('rb') as f:
            digest = hashlib.file_digest(f, 'sha256').hexdigest()
        manifest[name] = {'sha256': digest, 'bytes': path.stat().st_size, 'columns': len(header)}
    return manifest


if __name__ == '__main__':
    print(json.dumps(inspect(Path(sys.argv[1])), indent=2))
