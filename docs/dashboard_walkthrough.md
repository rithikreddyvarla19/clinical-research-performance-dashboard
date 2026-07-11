# Dashboard Walkthrough

## Executive Overview

The first page is designed for a weekly clinical research operations meeting. The top row focuses on the four questions leadership usually asks first:

- How many protocols are currently active or waiting to activate?
- How long does activation take from submission to site open?
- Which studies are delayed or at risk?
- Are enrollment and billing review issues creating downstream risk?

The intent is not to flood the page with every available metric. The dashboard keeps exceptions visible and then lets reviewers drill into the department, owner, or protocol causing the issue.

## Activation Funnel

The activation funnel tracks each protocol through submission, IRB approval, contract execution, and site open. Pending protocols are kept in the model instead of dropped so aging and owner-level workload are visible.

Recommended filters:

- Department
- Sponsor type
- Review owner
- Current status
- Aging bucket

## Department Workload

This view groups monthly visits, open queries, active studies, delayed studies, and billing hold days by department. In Power BI, the department table should be used as the slicer source so department naming remains conformed across all visuals.

## Exception Review

The exception table is intentionally operational. A study appears here if it has one or more of these conditions:

- Activation cycle time greater than 90 days
- `milestone_status = Delayed`
- Enrollment attainment below 60% for an active protocol
- Billing hold days greater than 14
- Open queries greater than 10

This page is meant to support follow-up notes after a review meeting, not just display performance.
