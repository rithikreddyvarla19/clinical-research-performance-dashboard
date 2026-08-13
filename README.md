# Clinical Research Performance Dashboard

Transforms a synthetic clinical-trial operations extract into auditable fact, dimension, and KPI files. A static HTML report and Power BI formulas consume the same metrics.

The local build produces a clean star-schema export, KPI summary file, and a lightweight HTML preview of the dashboard. Power BI artifacts are included as DAX measures and Power Query scripts so the same logic can be moved into a `.pbix` or Fabric workspace.

## Input and output

Input is `data/raw/trial_activation_records.csv`, with one row per trial. The build writes `fact_trial_performance.csv`, `dim_department.csv`, and `kpi_summary.csv` under `data/model/`.

## What Is Included

- Synthetic clinical research activation and enrollment records
- Python model build that creates fact and dimension tables
- 12+ dashboard KPIs covering activation, enrollment, workload, aging, delays, and billing review pressure
- Power Query cleanup script for analyst handoff
- DAX measure library for Power BI implementation
- Snowflake-compatible star schema DDL
- HTML dashboard preview for quick GitHub review
- Unit tests for the metric logic

## Repository Layout

```text
data/raw/                         Source-style trial operations extract
data/model/                       Generated fact, dimensions, and KPI summary
dashboards/                       Static dashboard preview
docs/                             Data dictionary and dashboard notes
powerbi/dax/                      Power BI measures
powerbi/power_query_m/            Power Query cleanup script
sql/                              Warehouse schema for dashboard layer
src/clinical_research_dashboard/  Local transformation package
tests/                            Metric tests
```

## Quick Start

```bash
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"
python -m clinical_research_dashboard.build_model --raw data/raw/trial_activation_records.csv --out data/model --html dashboards/clinical_research_report.html
python -m pytest -q
```

Open `dashboards/clinical_research_report.html` to review the static dashboard preview.

## Dashboard Pages

1. **Executive Overview**: open studies, average activation cycle time, delayed studies, enrollment attainment, and billing hold exposure.
2. **Activation Funnel**: submitted, IRB approved, contract executed, site open, and stalled records by department.
3. **Department Workload**: active protocols, monthly visit load, open queries, and review ownership.
4. **Exception Review**: delayed studies, long billing holds, under-enrolled studies, and records needing operational follow-up.

## Design choices and constraints

- The standard-library CSV implementation keeps the local build dependency-free. It is appropriate for small extracts, not multi-gigabyte feeds.
- Required columns and empty inputs fail before any output is written.
- `REPORT_DATE` closes open activation intervals for the checked-in fixture. Scheduled runs should pass an explicit reporting date rather than relying on wall-clock time.
- Outputs are full refreshes. Incremental history and slowly changing dimensions are outside this repository's scope.
- Data is synthetic and does not represent patients or actual studies.
