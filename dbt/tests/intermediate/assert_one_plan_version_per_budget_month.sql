-- Every budget row belongs to exactly one covering planning version, and every budget row is used.
with used as (select count(planning_version_id) n from {{ ref('int_plan_vs_actual') }}),
b as (select count(*) n from {{ ref('stg_category_budget') }})
select used.n, b.n from used, b where used.n != b.n
