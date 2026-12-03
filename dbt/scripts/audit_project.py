"""Data-layer audit: structural rules on the dbt project (in the spirit of dbt_project_evaluator) plus data checks
against the warehouse. Rules live in RULES below; each result is pass / warn / fail with the offending objects.

Run from dbt/ after `dbt build` + `dbt docs generate` on a target (reads target/manifest.json + target/catalog.json):
    python scripts/audit_project.py                         structural rules only (no warehouse access)
    python scripts/audit_project.py --warehouse              + data checks on the datasets the manifest was built for
                                                             (dev dbt_<user>_*, prod p06_*: whichever target ran last)
Exit code 1 when any rule fails. Writes target/audit.json (used by docs/lineage.html).
"""
import argparse, csv, io, json, os, re, subprocess, sys
from collections import defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROJECT = "elbmark_p06"
LAYERS = {"staging": 0, "intermediate": 1, "marts": 2}
PREFIX = {"staging": ("stg_",), "intermediate": ("int_",), "marts": ("fct_", "dim_")}
MATERIALIZED = {"staging": ("view",), "intermediate": ("view", "table"), "marts": ("table",)}
EXEMPT_NAMES = {"metricflow_time_spine"}            # dbt Semantic Layer convention
MAX_VIEW_CHAIN = 4
PARTITION_MB = 10                                   # facts above this size must be partitioned or clustered
DATE_MIN, DATE_MAX = "2023-01-01", "2027-12-31"     # scenario window incl. future budget months
CALENDARS = {"dim_date", "metricflow_time_spine"}  # calendar tables span whole years/ISO weeks by design
PII_HINT = re.compile(r"(^|_)(email|customer_name|contact_name|phone|address|iban)$")

results = []


def rule(rid, area, title, status, items=(), note=""):
    results.append({"id": rid, "area": area, "title": title, "status": status, "items": sorted(set(items))[:200],
                    "count": len(set(items)), "note": note})


def check(rid, area, title, bad, warn_only=False, note=""):
    rule(rid, area, title, ("warn" if warn_only else "fail") if bad else "pass", bad, note)


def load(name):
    p = os.path.join(ROOT, "target", name)
    if not os.path.exists(p): sys.exit(f"missing target/{name}: run `dbt build` and `dbt docs generate` first")
    return json.load(open(p))


def structural(manifest, catalog):
    nodes = manifest["nodes"]
    models = {k: v for k, v in nodes.items() if v["resource_type"] == "model" and v["package_name"] == PROJECT}
    tests = [v for v in nodes.values() if v["resource_type"] == "test"]
    sources = manifest["sources"]
    layer = lambda m: m["fqn"][1]
    children = defaultdict(set)
    for k, v in list(models.items()) + list(manifest.get("semantic_models", {}).items()) + list(manifest.get("exposures", {}).items()):
        for p in v["depends_on"]["nodes"]: children[p].add(k)
    for t in tests:
        for p in t["depends_on"]["nodes"]: children[p]  # touch

    # --- modeling
    stg_sources = {p for m in models.values() if layer(m) == "staging" for p in m["depends_on"]["nodes"] if p.startswith("source.")}
    check("M01", "Modeling", "Every source table is staged", [s["name"] for k, s in sources.items() if k not in stg_sources])
    check("M02", "Modeling", "Only staging reads sources (no direct source refs downstream)",
          [m["name"] for m in models.values() if layer(m) != "staging" and any(p.startswith("source.") for p in m["depends_on"]["nodes"])])
    check("M03", "Modeling", "No model depends on a downstream layer",
          [f"{m['name']} <- {models[p]['name']}" for m in models.values() for p in m["depends_on"]["nodes"]
           if p in models and LAYERS[layer(models[p])] > LAYERS[layer(m)]])
    check("M04", "Modeling", "No dead ends: every staging/intermediate model feeds a downstream model",
          [m["name"] for k, m in models.items() if layer(m) != "marts" and not (children[k] & set(models))])
    marts = [k for k, m in models.items() if layer(m) == "marts" and m["name"] not in EXEMPT_NAMES]
    check("M05", "Modeling", "Every fact table is exposed through the semantic layer or an exposure",
          [models[k]["name"] for k in marts if models[k]["name"].startswith("fct_") and not children[k]],
          note="dimensions are reached through semantic entities")
    # view chain depth
    depth = {}

    def vdepth(k):
        if k in depth: return depth[k]
        m = models[k]
        if m["config"]["materialized"] != "view": depth[k] = 0; return 0
        depth[k] = 1 + max([vdepth(p) for p in m["depends_on"]["nodes"] if p in models] or [0])
        return depth[k]
    for k in models: vdepth(k)
    check("M06", "Modeling", f"View chains are at most {MAX_VIEW_CHAIN} deep (marts are tables)",
          [f"{models[k]['name']} ({d})" for k, d in depth.items() if d > MAX_VIEW_CHAIN], warn_only=True)
    hard = re.compile(r"project-[0-9a-f]{6,}|`?p06_(raw|staging|intermediate|marts)\b")
    check("M07", "Modeling", "No hard-coded project or dataset names in model SQL",
          [m["name"] for m in models.values() if hard.search(m["raw_code"])])

    # --- structure & governance
    check("S01", "Structure", "Naming: stg_ / int_ / fct_ or dim_ by layer",
          [m["name"] for m in models.values() if m["name"] not in EXEMPT_NAMES and not m["name"].startswith(PREFIX[layer(m)])])
    check("S02", "Structure", "Materialization: staging views, intermediate views (tables for hubs), marts tables",
          [f"{m['name']} ({m['config']['materialized']})" for m in models.values() if m["config"]["materialized"] not in MATERIALIZED[layer(m)]])
    check("S03", "Governance", "Access: marts public, staging and intermediate private",
          [m["name"] for m in models.values() if m.get("access") != ("public" if layer(m) == "marts" else "private")])
    check("S04", "Governance", "Every mart has an enforced contract",
          [models[k]["name"] for k in marts + [k for k, m in models.items() if m["name"] in EXEMPT_NAMES]
           if not models[k]["config"].get("contract", {}).get("enforced")])
    check("S05", "Governance", "Every model belongs to a group (ownership)", [m["name"] for m in models.values() if not m.get("group")])
    pii_cols = [f"{m['name']}.{c}" for m in models.values() for c in (catalog["nodes"].get(m["unique_id"], {}).get("columns") or {})
                if PII_HINT.search(c.lower()) and not (m["columns"].get(c.lower(), {}).get("meta", {}).get("pii")
                                                       or m["columns"].get(c.lower(), {}).get("config", {}).get("meta", {}).get("pii"))]
    check("S06", "Governance", "Personal-data columns are tagged meta.pii", pii_cols)
    check("S07", "Governance", "Exposures declare downstream consumers", [] if manifest.get("exposures") else ["no exposures"], warn_only=True)

    # --- documentation
    check("D01", "Documentation", "Every model has a description", [m["name"] for m in models.values() if not m["description"].strip()])
    check("D02", "Documentation", "Every source table has a description",
          [s["name"] for s in sources.values() if not s["description"].strip() or s["description"].startswith("Raw ")])
    undeclared, undescribed, total = [], [], 0
    for k, m in models.items():
        for c in (catalog["nodes"].get(k, {}).get("columns") or {}):
            total += 1
            doc = m["columns"].get(c.lower())
            if not doc: undeclared.append(f"{m['name']}.{c}")
            elif not doc.get("description", "").strip(): undescribed.append(f"{m['name']}.{c}")
    check("D03", "Documentation", f"Every model column is declared in YAML ({total} columns)", undeclared)
    check("D04", "Documentation", "Every declared model column has a description", undescribed)
    check("D05", "Documentation", "Every source column is declared with type and description",
          [f"{s['name']}" for s in sources.values() if not s["columns"]
           or any(not c.get("description") or not c.get("data_type") for c in s["columns"].values())])

    # --- testing
    tests_by_node = defaultdict(lambda: defaultdict(set))
    for t in tests:
        meta = t.get("test_metadata") or {}
        col = (t.get("column_name") or "").lower()
        for p in t["depends_on"]["nodes"]:
            if p == t.get("attached_node") or not t.get("attached_node"):
                tests_by_node[p][meta.get("name", "singular")].add(col)
    nopk = [m["name"] for k, m in models.items()
            if not (tests_by_node[k]["unique"] & tests_by_node[k]["not_null"])]
    check("T01", "Testing", "Every model has a primary key test (unique + not_null on one column)", nopk)
    check("T02", "Testing", "Every model has at least one test", [m["name"] for k, m in models.items() if not tests_by_node[k]])
    # foreign keys in marts: *_id columns that are the primary key of another mart
    pk_of = defaultdict(list)
    for k in marts:
        for c in tests_by_node[k]["unique"] & tests_by_node[k]["not_null"]: pk_of[c].append(models[k]["name"])
    is_b2b = lambda n: n.split("_", 1)[1].startswith("b2b")

    def owner_of(col, model):   # same domain first: B2B marts reference B2B marts, B2C marts B2C ones
        owners = [o for o in pk_of.get(col, []) if o != model]
        same = [o for o in owners if is_b2b(o) == is_b2b(model)]
        return (same or owners or [None])[0]
    missing_rel = []
    for k in marts:
        m = models[k]
        for c in (catalog["nodes"].get(k, {}).get("columns") or {}):
            c = c.lower()
            owner = owner_of(c, m["name"])
            if owner and owner != m["name"] and c.endswith("_id") and c not in tests_by_node[k]["unique"] and c not in tests_by_node[k]["relationships"]:
                missing_rel.append(f"{m['name']}.{c} -> {owner}")
    check("T03", "Testing", "Mart foreign keys have relationships tests", missing_rel, warn_only=True,
          note="a key that matches another mart's primary key should reference it")
    check("T04", "Testing", "Unit tests cover business rules", [] if manifest.get("unit_tests") else ["no unit tests"], warn_only=True)
    return models, sources


def bq(sql, project):
    r = subprocess.run(["bq", f"--project_id={project}", "--location=EU", "query", "--nouse_legacy_sql", "--format=csv",
                        "--max_rows=100000"], input=sql, capture_output=True, text=True)
    if r.returncode != 0: sys.exit(f"BigQuery error:\n{r.stdout}\n{r.stderr}")
    return list(csv.DictReader(io.StringIO("\n".join(l for l in r.stdout.splitlines() if "bqjob" not in l))))


def warehouse(models, sources):
    any_src = next(iter(sources.values()))
    project, raw = any_src["database"], any_src["schema"]
    schema_of = {m["fqn"][1]: m["schema"] for m in models.values()}
    ds = lambda layer: schema_of[layer]
    # W01 source schema drift
    actual = defaultdict(dict)
    for r in bq(f"select table_name, column_name, data_type from `{project}.{raw}.INFORMATION_SCHEMA.COLUMNS`", project):
        actual[r["table_name"]][r["column_name"]] = r["data_type"].lower()
    drift = []
    for s in sources.values():
        declared = {c: (v.get("data_type") or "").lower() for c, v in s["columns"].items()}
        a = actual.get(s["name"], {})
        drift += [f"{s['name']}.{c}: new in warehouse" for c in a if c not in declared]
        drift += [f"{s['name']}.{c}: missing in warehouse" for c in declared if c not in a]
        drift += [f"{s['name']}.{c}: {declared[c]} -> {a[c]}" for c in declared if c in a and declared[c] != a[c]]
    check("W01", "Data", "Raw schema matches the declared source columns (no drift)", drift,
          note="fix: python scripts/gen_staging.py sync-columns")
    # W02 raw -> staging row counts for 1:1 models
    pairs = [(s["name"], f"stg_{s['name']}") for s in sources.values()]
    sql = " union all ".join(f"select '{t}' t, (select count(*) from `{project}.{raw}.{t}`) raw_n, "
                             f"(select count(*) from `{project}.{ds('staging')}.{m}`) stg_n" for t, m in pairs)
    counts = bq(sql, project)
    check("W02", "Data", "Staging keeps every raw row (1:1 row counts)", [f"{r['t']}: {r['raw_n']} vs {r['stg_n']}" for r in counts if r["raw_n"] != r["stg_n"]])
    raw_rows = sum(int(r["raw_n"]) for r in counts)
    # W03-W05 mart profiles
    marts = [m for m in models.values() if m["fqn"][1] == "marts"]
    cols = defaultdict(list)
    for r in bq(f"select table_name, column_name, data_type from `{project}.{ds('marts')}.INFORMATION_SCHEMA.COLUMNS`", project):
        cols[r["table_name"]].append((r["column_name"], r["data_type"]))
    empty, all_null, out_of_range, profile = [], [], [], {}
    for m in marts:
        t = m["alias"] or m["name"]
        cs = cols.get(t, [])
        if not cs: empty.append(f"{t} (missing)"); continue
        parts = ["count(*) as n__"] + [f"countif(`{c}` is null) as `nul__{c}`" for c, _ in cs]
        dates = [c for c, d in cs if d in ("DATE",)] if t not in CALENDARS else []
        parts += [f"cast(min(`{c}`) as string) as `min__{c}`, cast(max(`{c}`) as string) as `max__{c}`" for c in dates]
        r = bq(f"select {', '.join(parts)} from `{project}.{ds('marts')}.{t}`", project)[0]
        n = int(r["n__"]); profile[t] = {"rows": n}
        if n == 0: empty.append(t); continue
        for c, _ in cs:
            if int(r[f"nul__{c}"]) == n: all_null.append(f"{t}.{c}")
        for c in dates:
            lo, hi = r[f"min__{c}"], r[f"max__{c}"]
            if (lo and lo < DATE_MIN) or (hi and hi > DATE_MAX): out_of_range.append(f"{t}.{c}: {lo}..{hi}")
    check("W03", "Data", "No empty marts", empty)
    check("W04", "Data", "No mart column is entirely NULL", all_null, warn_only=True,
          note="expected only where a source is not linked yet (e.g. GA4) or a feature has no events")
    check("W05", "Data", f"Mart dates fall inside {DATE_MIN}..{DATE_MAX}", out_of_range)
    # W06 partitioning of large facts
    sizes = {r["table_id"]: float(r["mb"]) for r in bq(f"select table_id, size_bytes/1e6 mb from `{project}.{ds('marts')}.__TABLES__`", project)}
    unpart = [f"{m['name']} ({sizes.get(m['name'], 0):.0f} MB)" for m in marts if sizes.get(m["name"], 0) > PARTITION_MB
              and not (m["config"].get("partition_by") or m["config"].get("cluster_by"))]
    check("W06", "Performance", f"Marts over {PARTITION_MB} MB are partitioned or clustered", unpart)
    # W07 orphaned relations: tables/views in the layer datasets that no model produces
    expected = defaultdict(set)
    for m in models.values(): expected[m["schema"]].add((m["alias"] or m["name"]).lower())
    orphans = []
    for schema, names in expected.items():
        for r in bq(f"select table_name from `{project}.{schema}.INFORMATION_SCHEMA.TABLES`", project):
            if r["table_name"].lower() not in names: orphans.append(f"{schema}.{r['table_name']}")
    check("W07", "Data", "No orphaned tables or views in the layer datasets", orphans,
          note="fix: dbt run-operation drop_orphaned_relations --args '{dry_run: false}'")
    return {"datasets": sorted(expected), "raw_rows": raw_rows, "mart_rows": sum(p["rows"] for p in profile.values()), "profile": profile}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--warehouse", action="store_true", help="also run data checks against the warehouse")
    a = ap.parse_args()
    manifest, catalog = load("manifest.json"), load("catalog.json")
    models, sources = structural(manifest, catalog)
    stats = warehouse(models, sources) if a.warehouse else {}
    fails = [r for r in results if r["status"] == "fail"]
    warns = [r for r in results if r["status"] == "warn"]
    for r in results:
        mark = {"pass": "PASS", "warn": "WARN", "fail": "FAIL"}[r["status"]]
        print(f"{mark}  {r['id']}  {r['title']}" + (f"  [{r['count']}]" if r["count"] else ""))
        for i in r["items"][:12]: print(f"        - {i}")
        if r["count"] > 12: print(f"        ... {r['count'] - 12} more")
    summary = {"rules": len(results), "passed": len(results) - len(fails) - len(warns), "warnings": len(warns), "failed": len(fails),
               "warehouse_checks": a.warehouse, **stats}
    os.makedirs(os.path.join(ROOT, "target"), exist_ok=True)
    json.dump({"summary": summary, "results": results}, open(os.path.join(ROOT, "target", "audit.json"), "w"), indent=1)
    print(f"\n{summary['passed']} passed, {summary['warnings']} warnings, {summary['failed']} failed ({summary['rules']} rules)")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
