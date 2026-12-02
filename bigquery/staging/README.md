# Superseded

These hand-written view scripts predate the dbt project. Staging is now built by dbt (`dbt/models/staging`), which
writes the same view names into `p06_staging`. Do not run these scripts: they would overwrite the dbt views with
the old logic (no timezone fix, no renames).
