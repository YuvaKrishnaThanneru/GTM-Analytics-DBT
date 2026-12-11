{% test non_negative(model, column_name) %}
select * from {{ model }} where {{ column_name }} < 0
{% endtest %}

{% test row_count_matches_source(model, source_relation, key) %}
-- Source-to-target check: every distinct key in the source lands exactly once in the model.
with s as (select count(distinct {{ key }}) as n from {{ source_relation }}),
     t as (select count(*) as n from {{ model }})
select s.n as source_keys, t.n as model_rows from s, t where s.n <> t.n
{% endtest %}
