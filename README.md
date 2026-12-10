# Optimización de inventarios y abastecimiento

Quise explorar cómo una empresa puede equilibrar el costo de mantener inventario con la disponibilidad de productos. Utilicé ventas históricas del conjunto Walmart M5 como aproximación de la demanda y comparé políticas de reposición.

**[Ver demostración interactiva](https://gustavmachine.github.io/optisupply-ai/)** · [English / original technical documentation](README.en.md)

## Resultados y alcance

La evaluación publicada compara 30 series producto-tienda durante 28 días y tres niveles de presupuesto. Los costos, faltantes y ahorros son simulados; no representan resultados de Walmart.

## Herramientas utilizadas

Python, SQLite, Excel, Power BI, optimización matemática.

## Documentación técnica

A continuación se conserva la documentación original, con sus instrucciones, resultados y limitaciones.

## OptiSupply AI
Decision support for multi-item inventory replenishment using observed Walmart M5 sales and explicitly hypothetical operating parameters. Not a Walmart deployment or an estimate of its realized savings.

## F08 benchmark deliverables

| Deliverable | How to use it |
| --- | --- |
| [Historical benchmark dashboard](https://gustavmachine.github.io/optisupply-ai/) | Explore the published replay by policy, item and tested budget. |
| [OptiSupply F08 Excel workbook](bi/OptiSupply_F08.xlsx) | Start on **Overview** for cost and service KPIs. Use **Budget sensitivity** for the three tested budget levels, **Pivot tables** for policy costs and lost units by item–store, and **Baseline ledger** for daily detail. The workbook can be opened offline. |
| [OptiSupply F08 Power BI report](bi/OptiSupply_F08.pbix) | Download the file and open it in Power BI Desktop. Start on the benchmark overview, then use **Daily operations** to filter by policy, item–store and replay day, or **Budget sensitivity** to filter by policy and budget factor. |
| [Benchmark JSON](bi/benchmark.json) | Source snapshot for the workbook and Power BI report. It is the exact JSON embedded in the published dashboard and includes baseline ledger detail and aggregate budget cases. |

The benchmark replays 28 days for 30 M5 item–store series. Historical sales are used as a demand proxy. Costs use hypothetical operating assumptions. Inventory, fill rates, lost units and savings are simulated outcomes. The 75%, 100% and 125% budget cases come from the previously published run. The files above require no M5 download, database build or new optimization.

The Power BI report includes the benchmark snapshot in its Power Query model and opens with data already loaded. **Home → Refresh** reimports that same snapshot. This works offline and requires no external files or credentials. The report was refreshed and reopened in Power BI Desktop. Its measures were reconciled to all four baseline policies and twelve budget cases, and its filters and chart interactions were checked.

## Reproduce
Python 3.12 recommended. `python -m pip install -r requirements.txt` then `python -m pytest -q`.
Download the original M5 competition files after accepting applicable terms: https://www.kaggle.com/competitions/m5-forecasting-accuracy/data . Do not redistribute raw data without permission. Place calendar.csv, sell_prices.csv and sales_train_evaluation.csv in data/raw. Run `python -m src.optisupply.contract data/raw` to check headers and record SHA-256 provenance. Full data profiling is F01.

## F00 design and data contract
The initial phase defined the header contract and tested it with artificial fixtures. See [the design notes](docs/design.md) for phase gates and methodology.

## F01 ingestion
Run `python -m src.optisupply.ingest data/raw data/m5.sqlite --audit data/audit.json` after creating the data directory and obtaining the original files. Existing databases are never overwritten. SQLite is the tested staging backend (DuckDB and Parquet remain planned). Allow substantial disk space for the full longitudinal fact table and indexes. The audit records missing prices without imputing them. The final 28 observed days are excluded from prototype selection. Selection is deterministic round-robin across exploratory zero-share profiles, not a representative random sample. See docs/f01.md.

## F02 forecasting (v0.3.0)
Run `python -m src.optisupply.forecast data/m5.sqlite data/forecast.json --horizon 28 --limit 30`. Five statistical models are implemented and tested. Model selection uses three chronological folds, calibration uses four separate folds, and the last 28 days are untouched until final evaluation. Series selection precedes all evaluation windows. Empirical daily intervals are heuristic, not guaranteed coverage or lead-time demand intervals. Machine learning and real-data evaluation remain pending. See docs/f02.md.

## F03 optimization (v0.4.0)
Run `python -m src.optisupply.optimize examples/scenario.json examples/plan.json`. The sparse SciPy/HiGHS MILP supports shared spending and end-of-period storage limits, deterministic lead times, minimum order quantities and per-item fill rates. See docs/f03.md for assumptions and forecast integration. The example is artificial, not an empirical result.

## F04 economic evaluation
Run `python -m src.optisupply.benchmark examples/benchmark-scenario.json examples/benchmark-result.json`. For observed sales proxy replay, run `python -m src.optisupply.benchmark examples/benchmark-parameters.json data/benchmark.json --database data/m5.sqlite --limit 30`. See docs/f04.md for constraints and limitations. All example outputs use artificial observations and hypothetical costs. The replay MILP is a heuristic policy, not a globally optimal execution plan.

## F05 interactive dashboard (v0.6.0)
Open `web/index.html` in a modern browser or serve it with `python -m http.server 8000 --directory web`. The standalone page embeds the historical benchmark and accepts benchmark JSON imports. Five views cover policy and product filters, precomputed budget scenarios and CSV ledger export. To run the browser checks, install Playwright and Chromium, then run `python tests/browser/check_dashboard.py`. Set `CHROMIUM_EXECUTABLE` to use a system Chromium-based browser. See docs/f05.md.

## F06 business intelligence
See bi/README.md and docs/f06.md. Excel workbook, Power Query sources, DAX measures and CSV exports included. Native desktop validation pending.

## F07 preview: observed-sales workflow
Review the original M5 competition terms before downloading from the public mirror https://huggingface.co/datasets/kashif/M5/tree/main. On Windows run `powershell -ExecutionPolicy Bypass -File run_m5.ps1 -AcceptTerms` from the repository root only after accepting applicable terms. The script installs dependencies, runs tests, downloads three CSVs, creates a manifest, ingests the data, forecasts and benchmarks 30 series, and exports BI CSVs. It stops on failure. Existing databases are intentionally not overwritten; move an incomplete database aside before retrying. Full ingestion may require substantial time and disk space. Import data/benchmark.json in the dashboard manually. The Pages workflow publishes only the bundled artificial demonstration and must be manually enabled and triggered. Do not publish raw M5 data. Network download, PowerShell execution, empirical results, native Excel/Power BI and remote deployment remain unverified. Local hashes establish provenance, not authenticity against an independently published checksum.

## Remote experiment (v0.8.1)

Use a **private repository** and review the original M5 terms before uploading or running any experiment. In Actions, select `M5 real-sales experiment`, choose Run workflow, and explicitly accept the terms. Download the resulting artifact from the completed run. Raw CSVs and the SQLite database are not uploaded. Derived outputs may also be subject to the original terms; do not publish them without checking permission. The workflow has not been executed on GitHub. The demonstration Pages workflow remains separate. The runner needs sufficient disk space and may exceed its time limit on full ingestion.
