-- 届出物質数は、物質ごとの行の数と一致する。届出の無い物質の行も、同じ物質の 2 行目も無い
with substances as (
    select report_number, count(*) as n, count(distinct substance_number) as distinct_n
    from {{ ref('prtr_releases_and_transfers') }}
    group by report_number
)

select report_number
from {{ ref('prtr_facilities') }} as facilities
full join substances using (report_number)
where facilities.substance_count is distinct from substances.n or substances.n <> substances.distinct_n
