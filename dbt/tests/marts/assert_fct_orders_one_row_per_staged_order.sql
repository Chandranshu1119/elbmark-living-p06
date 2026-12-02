select s.n as staged, f.n as mart
from (select count(*) n from {{ ref('stg_orders') }}) s,
     (select count(*) n from {{ ref('fct_orders') }}) f
where s.n != f.n
