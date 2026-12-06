# Business intelligence files

Open the [F08 Power BI report](OptiSupply_F08.pbix) in Power BI Desktop for the published M5 benchmark. Its Power Query model embeds the [benchmark snapshot](benchmark.json). The [project README](../README.md#f08-benchmark-deliverables) describes the report and workbook.

## F06 demonstration assembly

All bundled CSVs contain artificial observations and hypothetical costs. Run `python -m src.optisupply.bi examples/benchmark-result.json bi/data` from the root to regenerate.
Create a text parameter `DataFolder` containing the absolute path to bi/data. Create six blank queries, paste the corresponding .pq files into Advanced Editor and name them Ledger, DimScenario, DimPolicy, DimId, DimDay, Sensitivity. Create single-direction one-to-many relationships from each dimension to Ledger on the matching key (scenario, policy, id, day). Relate DimPolicy to Sensitivity on policy. Sensitivity is aggregate only and must not be filtered by item/day. Create each measure from measures.dax individually. Format fill rate and cost reduction as percentages and costs as USD. Use one policy and scenario for inventory KPIs; use policy on the axis for policy comparisons. Do not sum demand across policies. Suggested pages: Executive overview (cost, fill rate, lost units; bar chart by policy), Daily operations (day and item filters; inventory, orders and arrivals), Sensitivity (budget factor vs total cost by policy), Provenance. Use baseline data to reconcile against Excel Overview. Native Power BI execution and PBIX creation pending.
