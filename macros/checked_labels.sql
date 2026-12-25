{# 「prefix：名前」の列のうち、値が 1（該当する）の名前の配列 #}
{% macro checked_labels(prefix, names) -%}
list_filter([
    {%- for name in names %}
        if("{{ prefix }}：{{ name }}" = '1', '{{ name }}', null){{ ',' if not loop.last }}
    {%- endfor %}
    ], lambda name: name is not null)
{%- endmacro %}
