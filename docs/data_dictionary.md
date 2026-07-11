# Data Dictionary

## Raw Source

| Field | Description |
| --- | --- |
| `trial_id` | Synthetic protocol identifier used as the grain of the source extract. |
| `protocol_title` | Human-readable protocol name. |
| `therapeutic_area` | Broad therapeutic grouping used for portfolio review. |
| `department` | Operational department responsible for study conduct. |
| `principal_investigator` | Synthetic PI name. |
| `sponsor_type` | Industry, government, foundation, or investigator-initiated sponsor grouping. |
| `activation_submitted` | Date the activation package entered review. |
| `irb_approval_date` | Date IRB approval was received. |
| `contract_executed_date` | Date contracting completed. |
| `site_open_date` | Date the study opened to enrollment. Blank when pending activation. |
| `current_status` | Active or pending activation. |
| `milestone_status` | On Track, At Risk, or Delayed. |
| `enrollment_target` | Target participants for the protocol. |
| `enrolled_to_date` | Current enrollment count. |
| `screen_failures` | Participants screened but not enrolled. |
| `monthly_visits` | Approximate current monthly visit workload. |
| `open_queries` | Open operational or data queries. |
| `billing_hold_days` | Days that billing review has been held. |
| `aging_bucket` | Source-provided aging band. |
| `review_owner` | Team currently carrying the main review responsibility. |

## Generated Model

| Table | Grain | Notes |
| --- | --- | --- |
| `fact_trial_performance.csv` | One row per protocol | Adds activation days, service delay days, enrollment attainment, exception flag, and derived review priority. |
| `dim_department.csv` | One row per department | Department-level workload rollup for Power BI slicers and relationship management. |
| `kpi_summary.csv` | One row per KPI | Executive metric export used by the static dashboard preview. |

## KPI Definitions

- **Activation cycle time**: days from `activation_submitted` to `site_open_date`; pending protocols use the report date.
- **Service delay days**: days after both IRB approval and contract execution are complete before site open; pending protocols use the report date.
- **Enrollment attainment**: `enrolled_to_date / enrollment_target`.
- **Delayed study**: milestone status is delayed, activation is older than 90 days, billing hold exceeds 14 days, or open queries exceed 10.
- **Review priority**: high when a delayed protocol also has billing or query pressure; medium for isolated operational exceptions.
