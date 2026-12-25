select fiscal_year, emitter_code, facility_name
from {{ ref('greenhouse_gas_facility_emissions') }}
group by all
having count(*) > 1
