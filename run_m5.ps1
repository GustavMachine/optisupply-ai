param([switch]$AcceptTerms)
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
if (-not $AcceptTerms) { throw 'Review M5 terms before running with -AcceptTerms.' }
function Run-Python { & python @args; if ($LASTEXITCODE -ne 0) { throw 'Python command failed' } }
Run-Python -m pip install -r requirements.txt
Run-Python -m pytest -q
Run-Python -m src.optisupply.download data/raw --accept-terms
Run-Python -m src.optisupply.ingest data/raw data/m5.sqlite --audit data/audit.json
Run-Python -m src.optisupply.forecast data/m5.sqlite data/forecast.json --horizon 28 --limit 30
Run-Python -m src.optisupply.benchmark examples/benchmark-parameters.json data/benchmark.json --database data/m5.sqlite --limit 30
Run-Python -m src.optisupply.bi data/benchmark.json data/bi
