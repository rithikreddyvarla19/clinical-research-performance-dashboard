create schema if not exists clinical_research_bi;

create or replace table clinical_research_bi.dim_department (
    department_key integer autoincrement,
    department_name varchar not null,
    therapeutic_area_count integer,
    active_studies integer,
    pending_studies integer,
    monthly_visit_load integer,
    open_query_count integer,
    billing_hold_days integer,
    created_at timestamp_ntz default current_timestamp()
);

create or replace table clinical_research_bi.fact_trial_performance (
    trial_id varchar not null,
    protocol_title varchar,
    therapeutic_area varchar,
    department_name varchar,
    principal_investigator varchar,
    sponsor_type varchar,
    activation_submitted date,
    irb_approval_date date,
    contract_executed_date date,
    site_open_date date,
    current_status varchar,
    milestone_status varchar,
    enrollment_target integer,
    enrolled_to_date integer,
    screen_failures integer,
    monthly_visits integer,
    open_queries integer,
    billing_hold_days integer,
    aging_bucket varchar,
    review_owner varchar,
    activation_days integer,
    service_delay_days integer,
    enrollment_attainment number(8, 4),
    exception_flag boolean,
    review_priority varchar,
    loaded_at timestamp_ntz default current_timestamp(),
    constraint pk_fact_trial_performance primary key (trial_id)
);

create or replace view clinical_research_bi.vw_department_workload as
select
    department_name,
    count(*) as study_count,
    count_if(current_status = 'Active') as active_studies,
    count_if(current_status = 'Pending Activation') as pending_activation,
    avg(activation_days) as avg_activation_days,
    sum(monthly_visits) as monthly_visit_load,
    sum(open_queries) as open_queries,
    sum(billing_hold_days) as billing_hold_days,
    count_if(exception_flag) as exception_count
from clinical_research_bi.fact_trial_performance
group by department_name;

create or replace view clinical_research_bi.vw_exception_review as
select
    trial_id,
    protocol_title,
    department_name,
    principal_investigator,
    current_status,
    milestone_status,
    activation_days,
    service_delay_days,
    enrollment_attainment,
    open_queries,
    billing_hold_days,
    review_owner,
    review_priority
from clinical_research_bi.fact_trial_performance
where exception_flag = true
order by
    case review_priority when 'High' then 1 when 'Medium' then 2 else 3 end,
    activation_days desc;
