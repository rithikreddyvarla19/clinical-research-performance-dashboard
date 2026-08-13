from pathlib import Path

import pytest

from clinical_research_dashboard.build_model import (
    InputDataError,
    build,
    read_records,
    summarize_kpis,
    transform_records,
)


def test_transform_flags_delayed_and_billing_exceptions():
    records = [
        {
            "trial_id": "CR-X",
            "protocol_title": "Synthetic Trial",
            "therapeutic_area": "Cardiology",
            "department": "Cardiology",
            "principal_investigator": "Dr. Test",
            "sponsor_type": "Industry",
            "activation_submitted": "2025-01-01",
            "irb_approval_date": "2025-01-20",
            "contract_executed_date": "2025-02-01",
            "site_open_date": "2025-02-20",
            "current_status": "Active",
            "milestone_status": "On Track",
            "enrollment_target": "100",
            "enrolled_to_date": "20",
            "screen_failures": "4",
            "monthly_visits": "10",
            "open_queries": "2",
            "billing_hold_days": "20",
            "aging_bucket": "31-60 days",
            "review_owner": "Budget",
        }
    ]

    [fact] = transform_records(records)

    assert fact["exception_flag"] is True
    assert fact["review_priority"] == "High"
    assert fact["activation_days"] == 50
    assert fact["enrollment_attainment"] == 0.2


def test_kpi_summary_uses_all_records():
    facts = transform_records(
        [
            {
                "trial_id": "CR-1",
                "protocol_title": "One",
                "therapeutic_area": "Oncology",
                "department": "Oncology",
                "principal_investigator": "Dr. One",
                "sponsor_type": "Foundation",
                "activation_submitted": "2025-01-01",
                "irb_approval_date": "2025-01-15",
                "contract_executed_date": "2025-02-01",
                "site_open_date": "2025-03-01",
                "current_status": "Active",
                "milestone_status": "On Track",
                "enrollment_target": "50",
                "enrolled_to_date": "25",
                "screen_failures": "5",
                "monthly_visits": "20",
                "open_queries": "0",
                "billing_hold_days": "0",
                "aging_bucket": "0-30 days",
                "review_owner": "Regulatory",
            },
            {
                "trial_id": "CR-2",
                "protocol_title": "Two",
                "therapeutic_area": "Neurology",
                "department": "Neurology",
                "principal_investigator": "Dr. Two",
                "sponsor_type": "Industry",
                "activation_submitted": "2025-01-01",
                "irb_approval_date": "2025-02-01",
                "contract_executed_date": "2025-03-01",
                "site_open_date": "",
                "current_status": "Pending Activation",
                "milestone_status": "Delayed",
                "enrollment_target": "50",
                "enrolled_to_date": "0",
                "screen_failures": "0",
                "monthly_visits": "0",
                "open_queries": "12",
                "billing_hold_days": "0",
                "aging_bucket": "90+ days",
                "review_owner": "Contracts",
            },
        ]
    )

    summary = {row["metric"]: row["value"] for row in summarize_kpis(facts)}

    assert summary["Total studies"] == 2
    assert summary["Delayed or exception studies"] == 2
    assert summary["Enrollment attainment"] == 0.25


def test_build_writes_expected_outputs(tmp_path):
    raw = (
        Path(__file__).resolve().parents[1]
        / "data"
        / "raw"
        / "trial_activation_records.csv"
    )
    out_dir = tmp_path / "model"
    html_path = tmp_path / "dashboard.html"

    outputs = build(raw, out_dir, html_path)

    assert outputs["facts"].exists()
    assert outputs["departments"].exists()
    assert outputs["kpis"].exists()
    assert html_path.exists()


def test_empty_summary_is_rejected():
    with pytest.raises(InputDataError, match="empty fact table"):
        summarize_kpis([])


def test_missing_source_columns_are_reported(tmp_path):
    source = tmp_path / "bad.csv"
    source.write_text("trial_id,department\nCR-1,Cardiology\n", encoding="utf-8")

    with pytest.raises(InputDataError, match="missing columns"):
        read_records(source)
