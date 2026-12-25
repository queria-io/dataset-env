select report_number
from {{ ref('prtr_facilities') }}
group by report_number
having count(*) > 1 or any_value(fiscal_year) is null
