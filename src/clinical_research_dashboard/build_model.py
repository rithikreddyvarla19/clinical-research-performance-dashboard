from __future__ import annotations

import argparse
import csv
import html
from collections import defaultdict
from datetime import date
from pathlib import Path
from statistics import median

REPORT_DATE = date(2026, 3, 31)
REQUIRED_COLUMNS = {
    "trial_id",
    "department",
    "therapeutic_area",
    "activation_submitted",
    "irb_approval_date",
    "contract_executed_date",
    "site_open_date",
    "current_status",
    "milestone_status",
    "enrollment_target",
    "enrolled_to_date",
    "monthly_visits",
    "open_queries",
    "billing_hold_days",
}


class InputDataError(ValueError):
    """Raised when the source extract cannot be transformed safely."""


def parse_date(value: str) -> date | None:
    value = value.strip()
    if not value:
        return None
    return date.fromisoformat(value)


def read_records(path: Path) -> list[dict[str, str]]:
    if not path.is_file():
        raise InputDataError(f"source file does not exist: {path}")
    with path.open("r", newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        columns = set(reader.fieldnames or [])
        missing = sorted(REQUIRED_COLUMNS - columns)
        if missing:
            raise InputDataError(
                f"source file is missing columns: {', '.join(missing)}"
            )
        rows = list(reader)
    if not rows:
        raise InputDataError("source file contains no data rows")
    return rows


def transform_records(
    records: list[dict[str, str]], report_date: date = REPORT_DATE
) -> list[dict[str, object]]:
    transformed: list[dict[str, object]] = []
    for row in records:
        submitted = parse_date(row["activation_submitted"])
        irb = parse_date(row["irb_approval_date"])
        contract = parse_date(row["contract_executed_date"])
        site_open = parse_date(row["site_open_date"])
        activation_end = site_open or report_date
        activation_days = (activation_end - submitted).days if submitted else 0

        latest_ready_date = max(
            [d for d in [irb, contract] if d is not None], default=submitted
        )
        service_delay_days = (
            max((activation_end - latest_ready_date).days, 0)
            if latest_ready_date
            else 0
        )

        target = int(row["enrollment_target"])
        enrolled = int(row["enrolled_to_date"])
        open_queries = int(row["open_queries"])
        billing_hold_days = int(row["billing_hold_days"])
        enrollment_attainment = round(enrolled / target, 4) if target else 0
        is_under_enrolled = (
            row["current_status"] == "Active" and enrollment_attainment < 0.6
        )
        exception_flag = (
            row["milestone_status"] == "Delayed"
            or activation_days > 90
            or billing_hold_days > 14
            or open_queries > 10
            or is_under_enrolled
        )
        review_priority = "Low"
        if exception_flag and (
            billing_hold_days > 14 or open_queries > 10 or activation_days > 120
        ):
            review_priority = "High"
        elif exception_flag:
            review_priority = "Medium"

        transformed.append(
            {
                **row,
                "activation_days": activation_days,
                "service_delay_days": service_delay_days,
                "enrollment_attainment": enrollment_attainment,
                "exception_flag": exception_flag,
                "review_priority": review_priority,
            }
        )
    return transformed


def build_department_dimension(
    facts: list[dict[str, object]],
) -> list[dict[str, object]]:
    grouped: dict[str, list[dict[str, object]]] = defaultdict(list)
    for fact in facts:
        grouped[str(fact["department"])].append(fact)

    rows: list[dict[str, object]] = []
    for department, items in sorted(grouped.items()):
        rows.append(
            {
                "department_name": department,
                "therapeutic_area_count": len(
                    {item["therapeutic_area"] for item in items}
                ),
                "active_studies": sum(
                    item["current_status"] == "Active" for item in items
                ),
                "pending_studies": sum(
                    item["current_status"] == "Pending Activation" for item in items
                ),
                "monthly_visit_load": sum(
                    int(item["monthly_visits"]) for item in items
                ),
                "open_query_count": sum(int(item["open_queries"]) for item in items),
                "billing_hold_days": sum(
                    int(item["billing_hold_days"]) for item in items
                ),
            }
        )
    return rows


def summarize_kpis(facts: list[dict[str, object]]) -> list[dict[str, object]]:
    if not facts:
        raise InputDataError("cannot summarize an empty fact table")
    total = len(facts)
    active = sum(fact["current_status"] == "Active" for fact in facts)
    pending = sum(fact["current_status"] == "Pending Activation" for fact in facts)
    delayed = sum(bool(fact["exception_flag"]) for fact in facts)
    targets = sum(int(fact["enrollment_target"]) for fact in facts)
    enrolled = sum(int(fact["enrolled_to_date"]) for fact in facts)
    activation_days = [int(fact["activation_days"]) for fact in facts]
    service_delay_days = [int(fact["service_delay_days"]) for fact in facts]
    open_queries = sum(int(fact["open_queries"]) for fact in facts)
    billing_hold_days = sum(int(fact["billing_hold_days"]) for fact in facts)
    high_priority = sum(fact["review_priority"] == "High" for fact in facts)
    monthly_visits = sum(int(fact["monthly_visits"]) for fact in facts)

    return [
        {"metric": "Total studies", "value": total, "format": "count"},
        {"metric": "Active studies", "value": active, "format": "count"},
        {"metric": "Pending activation", "value": pending, "format": "count"},
        {"metric": "Delayed or exception studies", "value": delayed, "format": "count"},
        {
            "metric": "Delay rate",
            "value": round(delayed / total, 4),
            "format": "percent",
        },
        {
            "metric": "Average activation days",
            "value": round(sum(activation_days) / total, 1),
            "format": "days",
        },
        {
            "metric": "Median activation days",
            "value": median(activation_days),
            "format": "days",
        },
        {
            "metric": "Average service delay days",
            "value": round(sum(service_delay_days) / total, 1),
            "format": "days",
        },
        {
            "metric": "Enrollment attainment",
            "value": round(enrolled / targets, 4),
            "format": "percent",
        },
        {"metric": "Monthly visit load", "value": monthly_visits, "format": "count"},
        {"metric": "Open queries", "value": open_queries, "format": "count"},
        {"metric": "Billing hold days", "value": billing_hold_days, "format": "days"},
        {"metric": "High priority reviews", "value": high_priority, "format": "count"},
    ]


def write_csv(path: Path, rows: list[dict[str, object]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        return
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def format_metric(value: object, metric_format: str) -> str:
    if metric_format == "percent":
        return f"{float(value) * 100:.1f}%"
    if metric_format == "days":
        return (
            f"{float(value):.1f} days" if isinstance(value, float) else f"{value} days"
        )
    return f"{value}"


def write_dashboard_preview(
    path: Path, kpis: list[dict[str, object]], facts: list[dict[str, object]]
) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    kpi_cards = "\n".join(
        f"<article><span>{html.escape(str(row['metric']))}</span><strong>{format_metric(row['value'], str(row['format']))}</strong></article>"
        for row in kpis
    )
    exception_rows = "\n".join(
        "<tr>"
        f"<td>{html.escape(str(row['trial_id']))}</td>"
        f"<td>{html.escape(str(row['department']))}</td>"
        f"<td>{html.escape(str(row['milestone_status']))}</td>"
        f"<td>{row['activation_days']}</td>"
        f"<td>{row['open_queries']}</td>"
        f"<td>{row['billing_hold_days']}</td>"
        f"<td>{html.escape(str(row['review_priority']))}</td>"
        "</tr>"
        for row in sorted(
            facts,
            key=lambda item: (
                item["review_priority"] != "High",
                -int(item["activation_days"]),
            ),
        )[:10]
    )
    department_totals = build_department_dimension(facts)
    max_visits = max(
        (int(row["monthly_visit_load"]) for row in department_totals), default=0
    )
    department_bars = "\n".join(
        f"<div class='bar-row'><span>{html.escape(str(row['department_name']))}</span>"
        f"<div><i style='width:{int(row['monthly_visit_load']) / max_visits * 100:.0f}%'></i></div>"
        f"<b>{row['monthly_visit_load']}</b></div>"
        for row in department_totals
        if max_visits
    )
    path.write_text(
        f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Clinical Research Performance Dashboard</title>
  <style>
    :root {{ color-scheme: light; --ink:#17202a; --muted:#637083; --line:#d9e1ec; --blue:#2454a6; --teal:#168577; --gold:#b7791f; --red:#b42318; --panel:#f8fafc; }}
    body {{ margin:0; font-family: Arial, sans-serif; color:var(--ink); background:#ffffff; }}
    header {{ padding:28px 36px 18px; border-bottom:1px solid var(--line); }}
    h1 {{ margin:0 0 8px; font-size:28px; }}
    p {{ margin:0; color:var(--muted); }}
    main {{ padding:24px 36px 40px; display:grid; gap:24px; }}
    section {{ display:grid; gap:14px; }}
    .cards {{ display:grid; grid-template-columns:repeat(auto-fit, minmax(180px, 1fr)); gap:12px; }}
    article {{ border:1px solid var(--line); border-radius:8px; padding:14px; background:var(--panel); }}
    article span {{ display:block; color:var(--muted); font-size:12px; text-transform:uppercase; letter-spacing:.04em; }}
    article strong {{ display:block; margin-top:8px; font-size:24px; }}
    .two-col {{ display:grid; grid-template-columns:minmax(280px, 1fr) minmax(360px, 1.4fr); gap:20px; align-items:start; }}
    .bar-row {{ display:grid; grid-template-columns:145px 1fr 44px; gap:10px; align-items:center; font-size:13px; }}
    .bar-row div {{ height:14px; background:#e8eef7; border-radius:3px; overflow:hidden; }}
    .bar-row i {{ display:block; height:100%; background:linear-gradient(90deg, var(--teal), var(--blue)); }}
    table {{ width:100%; border-collapse:collapse; font-size:13px; }}
    th, td {{ border-bottom:1px solid var(--line); padding:9px 8px; text-align:left; }}
    th {{ color:var(--muted); font-size:12px; text-transform:uppercase; }}
    @media (max-width: 780px) {{ header, main {{ padding-left:18px; padding-right:18px; }} .two-col {{ grid-template-columns:1fr; }} }}
  </style>
</head>
<body>
  <header>
    <h1>Clinical Research Performance Dashboard</h1>
    <p>Activation, enrollment, workload, billing review, and exception tracking for a synthetic clinical research portfolio.</p>
  </header>
  <main>
    <section>
      <h2>Executive KPIs</h2>
      <div class="cards">{kpi_cards}</div>
    </section>
    <section class="two-col">
      <div>
        <h2>Monthly Visit Load by Department</h2>
        {department_bars}
      </div>
      <div>
        <h2>Exception Review Queue</h2>
        <table>
          <thead><tr><th>Trial</th><th>Department</th><th>Status</th><th>Activation</th><th>Queries</th><th>Hold</th><th>Priority</th></tr></thead>
          <tbody>{exception_rows}</tbody>
        </table>
      </div>
    </section>
  </main>
</body>
</html>
""",
        encoding="utf-8",
    )


def build(
    raw_path: Path, out_dir: Path, html_path: Path | None = None
) -> dict[str, Path]:
    records = read_records(raw_path)
    facts = transform_records(records)
    departments = build_department_dimension(facts)
    kpis = summarize_kpis(facts)

    fact_path = out_dir / "fact_trial_performance.csv"
    department_path = out_dir / "dim_department.csv"
    kpi_path = out_dir / "kpi_summary.csv"
    write_csv(fact_path, facts)
    write_csv(department_path, departments)
    write_csv(kpi_path, kpis)
    if html_path:
        write_dashboard_preview(html_path, kpis, facts)
    return {"facts": fact_path, "departments": department_path, "kpis": kpi_path}


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Build clinical research dashboard model files."
    )
    parser.add_argument(
        "--raw", type=Path, default=Path("data/raw/trial_activation_records.csv")
    )
    parser.add_argument("--out", type=Path, default=Path("data/model"))
    parser.add_argument(
        "--html", type=Path, default=Path("dashboards/clinical_research_report.html")
    )
    args = parser.parse_args()
    outputs = build(args.raw, args.out, args.html)
    for name, path in outputs.items():
        print(f"Wrote {name}: {path}")
    if args.html:
        print(f"Wrote dashboard preview: {args.html}")


if __name__ == "__main__":
    main()
