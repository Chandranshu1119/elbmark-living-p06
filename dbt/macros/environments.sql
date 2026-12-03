{#
  Environments (see pipeline.yml). Datasets use dbt's default naming, <target dataset>_<layer>:
    prod  dataset p06              -> p06_staging, p06_intermediate, p06_marts   (deployed by CI from main)
    ci    dataset dbt_ci_pr_<n>    -> dbt_ci_pr_<n>_staging, ...                  (built per pull request, dropped after)
    dev   dataset dbt_<user>       -> dbt_<user>_staging, ...                     (one sandbox per developer)
#}

{% macro check_environment() %}
  {#- on-run-start guard: stops a run before it can write to the wrong datasets. -#}
  {%- if execute -%}
    {%- set prod_dataset = var('prod_dataset') -%}
    {%- set writes = invocation_args_dict.get('which') in ['build', 'run', 'seed', 'snapshot', 'run-operation'] -%}
    {%- if target.name == 'prod' -%}
      {%- if target.schema != prod_dataset -%}
        {{ exceptions.raise_compiler_error("prod target must use dataset '" ~ prod_dataset ~ "', got '" ~ target.schema ~ "'") }}
      {%- endif -%}
      {%- if writes and env_var('DBT_PROD_DEPLOY', '') != 'true' -%}
        {{ exceptions.raise_compiler_error("prod is deployed by CI from main (.github/workflows/dbt-deploy.yml). For a manual deploy run: python scripts/pipeline.py run deploy --env prod --allow-prod") }}
      {%- endif -%}
    {%- elif target.schema == prod_dataset or target.schema.startswith(prod_dataset ~ '_') or not target.schema.startswith('dbt_') -%}
      {{ exceptions.raise_compiler_error("target '" ~ target.name ~ "' must use a personal dataset named dbt_<user> (or dbt_ci_*), got '" ~ target.schema ~ "'") }}
    {%- endif -%}
  {%- endif -%}
{% endmacro %}


{% macro drop_environment_datasets(dry_run=false) %}
  {#- Drops this target's layer datasets (dbt_<user>_staging, ...). Refuses to touch prod.
      dbt run-operation drop_environment_datasets --target ci
      dbt run-operation drop_environment_datasets --args '{dry_run: true}' -#}
  {%- if target.name == 'prod' or target.schema == var('prod_dataset') -%}
    {{ exceptions.raise_compiler_error("drop_environment_datasets never runs against prod") }}
  {%- endif -%}
  {%- set schemas = [] -%}
  {%- for node in graph.nodes.values() if node.resource_type in ['model', 'seed', 'snapshot'] -%}
    {%- if node.schema not in schemas -%}{%- do schemas.append(node.schema) -%}{%- endif -%}
  {%- endfor -%}
  {%- for schema in schemas | sort -%}
    {%- if not schema.startswith(target.schema) -%}
      {{ exceptions.raise_compiler_error("refusing to drop " ~ schema ~ ": not under " ~ target.schema) }}
    {%- endif -%}
    {%- if dry_run -%}
      {{ log("would drop " ~ target.database ~ "." ~ schema, info=true) }}
    {%- else -%}
      {%- do adapter.drop_schema(api.Relation.create(database=target.database, schema=schema)) -%}
      {{ log("dropped " ~ target.database ~ "." ~ schema, info=true) }}
    {%- endif -%}
  {%- endfor -%}
{% endmacro %}


{% macro drop_orphaned_relations(dry_run=true) %}
  {#- Drops tables/views in this environment's layer datasets that no dbt model produces any more (renamed or deleted
      models). Only touches datasets that dbt models write to.
      dbt run-operation drop_orphaned_relations                          (preview)
      dbt run-operation drop_orphaned_relations --args '{dry_run: false}' -#}
  {%- set expected = {} -%}
  {%- for node in graph.nodes.values() if node.resource_type in ['model', 'seed', 'snapshot'] and node.config.enabled -%}
    {%- do expected.setdefault(node.schema, []).append((node.alias or node.name) | lower) -%}
  {%- endfor -%}
  {%- set orphans = [] -%}
  {%- for schema, names in expected.items() -%}
    {%- set rels = adapter.list_relations_without_caching(api.Relation.create(database=target.database, schema=schema)) -%}
    {%- for rel in rels if rel.identifier | lower not in names -%}
      {%- do orphans.append(rel) -%}
    {%- endfor -%}
  {%- endfor -%}
  {%- for rel in orphans -%}
    {%- if dry_run -%}
      {{ log("orphan (would drop): " ~ rel, info=true) }}
    {%- else -%}
      {%- do adapter.drop_relation(rel) -%}
      {{ log("dropped orphan: " ~ rel, info=true) }}
    {%- endif -%}
  {%- endfor -%}
  {{ log(orphans | length ~ " orphaned relation(s)" ~ (" found" if dry_run else " dropped"), info=true) }}
{% endmacro %}
