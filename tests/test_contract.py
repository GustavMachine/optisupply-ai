import csv
import hashlib
import pytest
from src.optisupply.contract import REQUIRED, inspect

@pytest.fixture
def fixture_files(tmp_path):
    for name, columns in REQUIRED.items():
        with (tmp_path / name).open('w', newline='') as f:
            csv.writer(f).writerow(sorted(columns))
    return tmp_path

def test_manifest(fixture_files):
    result = inspect(fixture_files)
    assert set(result) == set(REQUIRED)
    assert result['calendar.csv']['sha256'] == hashlib.sha256((fixture_files/'calendar.csv').read_bytes()).hexdigest()

def test_missing_column(fixture_files):
    (fixture_files/'calendar.csv').write_text('date,d\n')
    with pytest.raises(ValueError):
        inspect(fixture_files)

def test_duplicate_column(fixture_files):
    (fixture_files/'calendar.csv').write_text('date,d,wm_yr_wk,d\n')
    with pytest.raises(ValueError):
        inspect(fixture_files)

def test_missing_file(fixture_files):
    (fixture_files/'calendar.csv').unlink()
    with pytest.raises(FileNotFoundError):
        inspect(fixture_files)
