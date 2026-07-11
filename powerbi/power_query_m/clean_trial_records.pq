let
    Source = Csv.Document(
        File.Contents("data/raw/trial_activation_records.csv"),
        [Delimiter = ",", Columns = 20, Encoding = 65001, QuoteStyle = QuoteStyle.Csv]
    ),
    PromotedHeaders = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    TrimmedText = Table.TransformColumns(
        PromotedHeaders,
        List.Transform(
            Table.ColumnNames(PromotedHeaders),
            each {_, each if _ is text then Text.Trim(_) else _, type any}
        )
    ),
    TypedColumns = Table.TransformColumnTypes(
        TrimmedText,
        {
            {"trial_id", type text},
            {"protocol_title", type text},
            {"therapeutic_area", type text},
            {"department", type text},
            {"principal_investigator", type text},
            {"sponsor_type", type text},
            {"activation_submitted", type date},
            {"irb_approval_date", type date},
            {"contract_executed_date", type date},
            {"site_open_date", type nullable date},
            {"current_status", type text},
            {"milestone_status", type text},
            {"enrollment_target", Int64.Type},
            {"enrolled_to_date", Int64.Type},
            {"screen_failures", Int64.Type},
            {"monthly_visits", Int64.Type},
            {"open_queries", Int64.Type},
            {"billing_hold_days", Int64.Type},
            {"aging_bucket", type text},
            {"review_owner", type text}
        }
    ),
    CleanStatus = Table.TransformColumns(
        TypedColumns,
        {
            {"current_status", each Text.Proper(_), type text},
            {"milestone_status", each Text.Proper(_), type text},
            {"department", each Text.Proper(_), type text}
        }
    ),
    AddedEnrollmentAttainment = Table.AddColumn(
        CleanStatus,
        "enrollment_attainment",
        each if [enrollment_target] = 0 then null else Number.Round([enrolled_to_date] / [enrollment_target], 4),
        type number
    ),
    AddedExceptionFlag = Table.AddColumn(
        AddedEnrollmentAttainment,
        "exception_flag",
        each [milestone_status] = "Delayed" or [open_queries] > 10 or [billing_hold_days] > 14,
        type logical
    )
in
    AddedExceptionFlag
