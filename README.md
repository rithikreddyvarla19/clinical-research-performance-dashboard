# Clinical Research Performance Dashboard

Power BI-style operating dashboard for clinical research leadership. The project uses synthetic trial activation and enrollment records to model the kind of spreadsheet-heavy workflow a research office would normally manage by hand.

The local build produces a clean star-schema export, KPI summary file, and a lightweight HTML preview of the dashboard. Power BI artifacts are included as DAX measures and Power Query scripts so the same logic can be moved into a `.pbix` or Fabric workspace.

## Why This Exists

Clinical research teams often need to know whether studies are moving through activation on time, where workload is getting stuck, which departments have review backlogs, and whether enrollment or billing issues are quietly building risk. The source data in this repo imitates that operational mess: inconsistent statuses, milestone dates, billing holds, open query counts, and aging buckets.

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

## Notes

The data is synthetic and intentionally small enough to audit by eye. The design goal is to show the end-to-end analytics thinking: clean source records, model business entities, define measures once, and create views a clinical research manager could actually use in a weekly review.
