with base as (
    select
        patient_id,
        avg(dosage) as avg_dosage,
        count(*) as total_visits
    from {{ source('bronze', 'patient_visits') }}
    group by patient_id
)

select * from base
