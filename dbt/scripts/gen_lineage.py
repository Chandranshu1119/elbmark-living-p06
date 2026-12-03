"""Builds docs/lineage.html: model-level and column-level lineage of the whole data layer, plus the audit results.

    raw sources -> staging -> intermediate -> marts -> semantic models -> exposures

Run from dbt/ after `dbt build` + `dbt docs generate` (reads target/manifest.json, target/catalog.json and, if present,
target/audit.json from scripts/audit_project.py). Column lineage is parsed from each model's compiled SQL with sqlglot
(installed with dbt-metricflow). Dataset names are shown as in prod (p06_<layer>) whichever target built the manifest.
"""
import html, json, os, re, sys
from collections import defaultdict

import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "docs", "lineage.html")
PROJECT = "elbmark_p06"
COLS = ["raw", "staging", "intermediate", "marts", "semantic", "exposure"]
COL_TITLE = {"raw": "Raw (source)", "staging": "Staging", "intermediate": "Intermediate", "marts": "Marts",
             "semantic": "Semantic models", "exposure": "Exposures"}


def load(name, required=True):
    p = os.path.join(ROOT, "target", name)
    if not os.path.exists(p):
        if required: sys.exit(f"missing target/{name}: run `dbt build` and `dbt docs generate` first")
        return None
    return json.load(open(p))


def column_lineage(models, sources, catalog):
    """{model uid: {column: [[parent uid, parent column], ...]}} from compiled SQL. Unparseable models are reported."""
    try:
        from sqlglot import exp
        from sqlglot.lineage import lineage
    except ImportError:
        print("sqlglot not installed: column lineage skipped (pip install sqlglot)"); return {}, []
    schema, rel = {}, {}

    def put(db, ds, t, cols, uid):
        schema.setdefault(db, {}).setdefault(ds, {})[t] = cols
        rel[(ds.lower(), t.lower())] = uid
    for uid, s in sources.items():
        put(s["database"], s["schema"], s["identifier"] or s["name"],
            {c: (v.get("data_type") or "STRING").upper() for c, v in s["columns"].items()}, uid)
    for uid, m in models.items():
        cols = catalog["nodes"].get(uid, {}).get("columns", {})
        put(m["database"], m["schema"], m["alias"] or m["name"], {v["name"]: v["type"] for v in cols.values()}, uid)
    out, failed = {}, []
    for uid, m in models.items():
        sql = m.get("compiled_code")
        if not sql: failed.append(m["name"]); continue
        try:
            nodes = lineage(None, sql=sql, schema=schema, dialect="bigquery")
        except Exception as e:  # noqa: BLE001 - any parser gap: keep model-level lineage
            failed.append(f"{m['name']} ({type(e).__name__})"); continue
        cmap = {}
        for col, node in nodes.items():
            ups = set()
            for nd in node.walk():
                if isinstance(nd.source, exp.Table) and not nd.downstream:
                    puid = rel.get((nd.source.db.lower(), nd.source.name.lower()))
                    if puid: ups.add((puid, nd.name.split(".")[-1].strip('"`').lower()))
            cmap[col.strip('"`').lower()] = sorted([list(u) for u in ups])
        out[uid] = cmap
    return out, failed


def order_columns(nodes, edges):
    """Barycenter ordering per column to reduce edge crossings (a few sweeps left->right and back)."""
    by_col = defaultdict(list)
    for uid, n in nodes.items(): by_col[n["col"]].append(uid)
    for c in by_col: by_col[c].sort(key=lambda u: (nodes[u].get("group", ""), nodes[u]["name"]))
    pos = {u: i for c in by_col for i, u in enumerate(by_col[c])}
    parents, children = defaultdict(list), defaultdict(list)
    for a, b in edges: parents[b].append(a); children[a].append(b)
    for sweep in range(6):
        seq = COLS[1:] if sweep % 2 == 0 else COLS[-2::-1]
        for c in seq:
            nb = parents if sweep % 2 == 0 else children
            def key(u):
                ps = [pos[p] / max(1, len(by_col[nodes[p]["col"]])) for p in nb[u] if nodes[p]["col"] != c]
                return sum(ps) / len(ps) if ps else pos[u] / max(1, len(by_col[c]))
            by_col[c].sort(key=key)
            for i, u in enumerate(by_col[c]): pos[u] = i
    return by_col


def main():
    manifest, catalog = load("manifest.json"), load("catalog.json")
    audit = load("audit.json", required=False)
    project_cfg = yaml.safe_load(open(os.path.join(ROOT, "dbt_project.yml")))
    prod = project_cfg["vars"]["prod_dataset"]
    models = {k: v for k, v in manifest["nodes"].items() if v["resource_type"] == "model" and v["package_name"] == PROJECT}
    sources = manifest["sources"]
    tests = [v for v in manifest["nodes"].values() if v["resource_type"] == "test"]
    sems, metrics, exposures = manifest.get("semantic_models", {}), manifest.get("metrics", {}), manifest.get("exposures", {})

    tests_on = defaultdict(int)
    for t in tests:
        for p in t["depends_on"]["nodes"]: tests_on[p] += 1
    for u in manifest.get("unit_tests", {}).values():
        for p in u["depends_on"]["nodes"]: tests_on[p] += 1

    nodes, edges = {}, []
    for uid, s in sources.items():
        nodes[uid] = {"name": s["name"], "col": "raw", "desc": s["description"], "dataset": f"{s['schema']}.{s['name']}",
                      "kind": "source", "columns": [{"n": c, "t": (v.get("data_type") or "").upper(), "d": v.get("description", "")}
                                                    for c, v in s["columns"].items()]}
    for uid, m in models.items():
        layer = m["fqn"][1]
        cat_cols = sorted(catalog["nodes"].get(uid, {}).get("columns", {}).values(), key=lambda c: c["index"])
        nodes[uid] = {"name": m["name"], "col": layer, "desc": m["description"], "group": m["fqn"][2] if len(m["fqn"]) > 3 else "",
                      "dataset": f"{prod}_{layer}.{m['alias'] or m['name']}", "kind": m["config"]["materialized"],
                      "contract": bool(m["config"].get("contract", {}).get("enforced")), "access": m.get("access"),
                      "tests": tests_on[uid], "path": m["original_file_path"],
                      "columns": [{"n": c["name"].lower(), "t": c["type"],
                                   "d": m["columns"].get(c["name"].lower(), {}).get("description", ""),
                                   "pii": bool(m["columns"].get(c["name"].lower(), {}).get("config", {}).get("meta", {}).get("pii"))}
                                  for c in cat_cols]}
        edges += [(p, uid) for p in m["depends_on"]["nodes"] if p in models or p in sources]
    metric_sem = defaultdict(list)
    for mid, mt in metrics.items():
        for p in mt["depends_on"]["nodes"]:
            if p in sems: metric_sem[p].append(mt["name"])
    for uid, s in sems.items():
        mods = [p for p in s["depends_on"]["nodes"] if p in models]
        nodes[uid] = {"name": s["name"], "col": "semantic", "desc": s.get("description") or "", "kind": "semantic model",
                      "measures": [x["name"] for x in s.get("measures", [])], "metrics": sorted(set(metric_sem[uid])),
                      "entities": [f"{e['name']} ({e['type']})" for e in s.get("entities", [])]}
        edges += [(p, uid) for p in mods]
    for uid, e in exposures.items():
        nodes[uid] = {"name": e["name"], "col": "exposure", "desc": e.get("description", ""), "kind": e["type"], "url": e.get("url"),
                      "owner": (e.get("owner") or {}).get("name")}
        ups = set()
        for p in e["depends_on"]["nodes"]:
            if p in models or p in sems: ups.add(p)
            elif p in metrics:
                ups |= {q for q in metrics[p]["depends_on"]["nodes"] if q in sems}
        edges += [(p, uid) for p in ups]
    edges = sorted(set(edges))

    collin, failed = column_lineage(models, sources, catalog)
    resolved = sum(1 for cm in collin.values() for ups in cm.values() if ups)
    computed = sum(1 for cm in collin.values() for ups in cm.values() if not ups)   # count(*), literals: no input column
    total_cols = sum(len(cm) for cm in collin.values())

    # layout
    by_col = order_columns(nodes, edges)
    W, NH, GAP, TOP, XGAP = 186, 20, 4, 34, 46
    xs = {c: 10 + i * (W + XGAP) for i, c in enumerate(COLS)}
    for c, uids in by_col.items():
        for i, u in enumerate(uids): nodes[u]["x"], nodes[u]["y"] = xs[c], TOP + i * (NH + GAP)
    height = TOP + max(len(v) for v in by_col.values()) * (NH + GAP) + 10
    width = xs[COLS[-1]] + W + 10

    counts = {c: len(by_col.get(c, [])) for c in COLS}
    n_model_cols = sum(len(n["columns"]) for n in nodes.values() if n["col"] in ("staging", "intermediate", "marts"))
    documented = sum(1 for n in nodes.values() if n["col"] in ("staging", "intermediate", "marts") for c in n["columns"] if c["d"])
    raw_cols = sum(len(n["columns"]) for n in nodes.values() if n["col"] == "raw")
    stats = {"sources": counts["raw"], "staging": counts["staging"], "intermediate": counts["intermediate"], "marts": counts["marts"],
             "semantic": counts["semantic"], "metrics": len(metrics), "exposures": counts["exposure"],
             "data_tests": len(tests), "unit_tests": len(manifest.get("unit_tests", {})), "model_columns": n_model_cols,
             "documented": documented, "raw_columns": raw_cols, "col_lineage": resolved, "col_computed": computed, "col_total": total_cols,
             "col_failed": failed}
    data = {"nodes": nodes, "edges": edges, "collin": collin, "stats": stats, "audit": audit,
            "layout": {"w": width, "h": height, "nw": W, "nh": NH, "xs": xs, "titles": COL_TITLE}, "prod": prod}
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    open(OUT, "w").write(PAGE.replace("__DATA__", json.dumps(data, separators=(",", ":")).replace("</", "<\\/")))
    print(f"wrote {os.path.relpath(OUT, ROOT)}: {len(nodes)} nodes, {len(edges)} edges, "
          f"column lineage {resolved}/{total_cols} columns" + (f", unparsed: {failed}" if failed else ""))


PAGE = r"""<!doctype html><html lang=en><head><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
<title>Elbmark Living P06 · Data lineage</title><style>
:root{--bg:#fbfaf7;--fg:#1d2433;--muted:#6b7280;--card:#fff;--line:#e5e2da;--accent:#2f5d8a;--accent2:#b5651d;--good:#2e7d4f;--warn:#a26a00;--bad:#b23a3a;--code:#f2efe9;
--raw:#eceae4;--rawb:#8a8578;--stg:#e8f0f8;--stgb:#2f5d8a;--int:#efe9f6;--intb:#6a4c93;--mart:#e6f2ea;--martb:#2e7d4f;--sem:#f6efe6;--semb:#b5651d;--exp:#f8e8e8;--expb:#b23a3a}
@media (prefers-color-scheme:dark){:root{--bg:#14171d;--fg:#e6e8ec;--muted:#9aa3b2;--card:#1c2029;--line:#2c3240;--accent:#7fb0e0;--accent2:#e0a066;--good:#6cc596;--warn:#e3b341;--bad:#ef7d7d;--code:#262b36;
--raw:#24272e;--rawb:#9a958a;--stg:#1d2a3a;--stgb:#7fb0e0;--int:#2a2238;--intb:#b39ddb;--mart:#1d3326;--martb:#6cc596;--sem:#33291f;--semb:#e0a066;--exp:#3a2020;--expb:#ef7d7d}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--fg);font:15px/1.55 -apple-system,BlinkMacSystemFont,"Segoe UI",Inter,Roboto,sans-serif}
.wrap{max-width:1500px;margin:0 auto;padding:28px 24px 80px}h1{font-size:30px;margin:0 0 4px;letter-spacing:-.01em}header p{margin:4px 0;color:var(--muted)}
h2{font-size:22px;margin:40px 0 6px}h2+p.lead{margin-top:0;color:var(--muted)}code{font:12.5px/1.4 ui-monospace,SFMono-Regular,Menlo,monospace;background:var(--code);padding:1px 5px;border-radius:4px}
nav{position:sticky;top:0;z-index:5;background:var(--bg);border-bottom:1px solid var(--line);margin:18px 0 8px;padding:10px 0;display:flex;gap:18px;flex-wrap:wrap;font-size:14px}nav a{color:var(--accent);text-decoration:none}
.muted{color:var(--muted)}.stats{display:flex;gap:10px;flex-wrap:wrap;margin-top:14px}.stat{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:6px 12px;font-size:13px}.stat b{font-size:16px;margin-right:4px}
.flow{display:flex;flex-wrap:wrap;margin:14px 0}.step{flex:1 1 160px;background:var(--card);border:1px solid var(--line);border-top:4px solid var(--b);padding:10px 12px;position:relative}
.step:not(:last-child)::after{content:"→";position:absolute;right:-10px;top:38%;background:var(--bg);color:var(--accent);font-weight:700;z-index:2}.step b{display:block}.step small{color:var(--muted);display:block;line-height:1.4}
.tools{display:flex;gap:10px;flex-wrap:wrap;align-items:center;margin:10px 0}.tools input{font:inherit;padding:6px 10px;border:1px solid var(--line);border-radius:6px;background:var(--card);color:var(--fg);min-width:260px}
.chip{font-size:12.5px;padding:3px 10px;border:1px solid var(--line);border-radius:999px;background:var(--card);color:var(--fg);cursor:pointer}.chip.on{border-color:var(--accent);color:var(--accent);box-shadow:inset 0 0 0 1px var(--accent)}
.lin{display:grid;grid-template-columns:minmax(0,1fr) 380px;gap:14px;align-items:start}@media (max-width:1100px){.lin{grid-template-columns:1fr}}
.graph{background:var(--card);border:1px solid var(--line);border-radius:10px;overflow:auto;max-height:82vh}.graph svg{display:block;width:100%;min-width:880px;height:auto}
svg text{font:11.5px ui-monospace,SFMono-Regular,Menlo,monospace;fill:var(--fg);pointer-events:none}svg .ct{font:600 12.5px -apple-system,Segoe UI,sans-serif;fill:var(--muted)}
.n rect{stroke-width:1.2;rx:4}.n{cursor:pointer}.n:hover rect{stroke-width:2.4}
.raw rect{fill:var(--raw);stroke:var(--rawb)}.staging rect{fill:var(--stg);stroke:var(--stgb)}.intermediate rect{fill:var(--int);stroke:var(--intb)}.marts rect{fill:var(--mart);stroke:var(--martb)}.semantic rect{fill:var(--sem);stroke:var(--semb)}.exposure rect{fill:var(--exp);stroke:var(--expb)}
.e{fill:none;stroke:var(--muted);stroke-width:1;opacity:.22}.dim .n{opacity:.16}.dim .e{opacity:.04}.dim .n.hi{opacity:1}.dim .e.hi{opacity:.85;stroke:var(--accent);stroke-width:1.6}.n.sel rect{stroke-width:3;stroke:var(--accent2)}.n.colhi rect{stroke:var(--accent2);stroke-width:2.6}
.panel{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:14px 16px;position:sticky;top:56px;max-height:84vh;overflow:auto;font-size:14px}
.panel h3{margin:0 0 2px;font-size:17px;word-break:break-all}.panel .meta{color:var(--muted);font-size:12.5px;margin:2px 0 8px}.panel p{margin:6px 0}
.badge{display:inline-block;font-size:11px;padding:1px 7px;border-radius:999px;border:1px solid var(--line);color:var(--muted);margin-right:4px;white-space:nowrap}
.badge.ok{color:var(--good);border-color:var(--good)}.badge.pii{color:var(--bad);border-color:var(--bad)}
.links a{color:var(--accent);cursor:pointer;margin-right:8px;font:12px ui-monospace,Menlo,monospace;display:inline-block}
table.c{width:100%;border-collapse:collapse;font-size:12.5px;margin-top:6px}table.c td{border-top:1px solid var(--line);padding:5px 4px;vertical-align:top}
table.c td.cn{font:12px ui-monospace,Menlo,monospace;white-space:nowrap}table.c tr.tr{cursor:pointer}table.c tr.tr:hover td{background:var(--code)}table.c .t{color:var(--muted);font-size:11px}
.trace{margin:8px 0;padding:8px 10px;background:var(--code);border-radius:8px;font:12px/1.6 ui-monospace,Menlo,monospace;overflow-x:auto}.trace ul{margin:0;padding-left:16px}.trace li{white-space:nowrap}
.legend{display:flex;gap:14px;flex-wrap:wrap;font-size:13px;color:var(--muted);margin:6px 0}.sw{display:inline-block;width:12px;height:12px;border-radius:3px;margin-right:5px;vertical-align:-1px;border:1px solid}
table.a{width:100%;border-collapse:collapse;background:var(--card);border:1px solid var(--line);border-radius:8px;overflow:hidden;font-size:13.5px}
table.a th{text-align:left;font-size:12.5px;color:var(--muted);background:var(--code);padding:7px 10px}table.a td{padding:7px 10px;border-top:1px solid var(--line);vertical-align:top}
.st{font-weight:700;font-size:12px}.st.pass{color:var(--good)}.st.warn{color:var(--warn)}.st.fail{color:var(--bad)}details summary{cursor:pointer;color:var(--muted);font-size:12.5px}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:12px}.card{background:var(--card);border:1px solid var(--line);border-left:3px solid var(--accent);border-radius:6px;padding:10px 14px}.card b{display:block}
</style></head><body><div class=wrap>
<header><h1>Elbmark Living P06 — Data lineage</h1>
<p>Every table and column from the raw source to the semantic layer, with the checks that guard each step. dbt on BigQuery (EU).</p>
<p class=muted>Generated by <code>dbt/scripts/gen_lineage.py</code> from the dbt manifest and catalog. Column lineage is parsed from each model's compiled SQL. Dataset names are the production ones.</p>
<div class=stats id=stats></div></header>
<nav><a href=#flow>Layers</a><a href=#lineage>Lineage explorer</a><a href=#audit>Audit</a><a href=#guarantees>What is guaranteed</a><a href=#regen>Regenerate</a></nav>
<section id=flow><h2>Layers</h2><p class=lead>Each layer has one job. Only marts are public; BI tools and analysts read nothing else.</p><div class=flow id=flowrow></div></section>
<section id=lineage><h2>Lineage explorer</h2><p class=lead>Click any box to see its upstream and downstream lineage, its columns and their descriptions. Click a column to trace it back to the raw source. Links are shareable, e.g. <a href='#m=fct_orders&amp;c=net_revenue_eur'>fct_orders.net_revenue_eur</a>.</p>
<div class=tools><input id=q placeholder="Search a table or column, e.g. net_revenue_eur" autocomplete=off><span id=chips></span><button class=chip id=clear>Clear</button></div>
<div class=legend id=legend></div>
<div class=lin><div class=graph><svg id=g></svg></div><aside class=panel id=panel><p class=muted>Select a table on the left, or search for a table or column.</p></aside></div></section>
<section id=audit><h2>Audit</h2><p class=lead id=auditlead></p><div id=audittable></div></section>
<section id=guarantees><h2>What is guaranteed</h2><div class=grid>
<div class=card><b>Nothing is lost between layers</b>Every raw table has a 1:1 staging view with identical row counts; every staging and intermediate model feeds a mart (no dead ends); orphaned warehouse objects are dropped on every deploy.</div>
<div class=card><b>Money reconciles to the cent</b>Order and item P&amp;L, marketing allocation, parcel costs, return credits and B2B events are each tested against the commerce ledger or their source event stream.</div>
<div class=card><b>Keys hold</b>Every model has a primary-key test (unique + not null) and every foreign key in staging and marts has a relationships test.</div>
<div class=card><b>Marts are a contract</b>Column names and types of all marts are enforced at build time; money is NUMERIC(31,2) EUR. Breaking changes fail the build, not the dashboard.</div>
<div class=card><b>Everything is documented</b>Every source table and column, and every column of every model, has a description from one glossary; descriptions are written to BigQuery for marts.</div>
<div class=card><b>Raw schema drift is caught</b>Raw columns and types are declared in <code>_sources.yml</code>; the audit compares them with BigQuery on every deploy.</div>
<div class=card><b>Personal data is tagged</b>Names and emails carry <code>meta.pii</code> from source to mart.</div>
<div class=card><b>Environments are isolated</b>dev / ci / prod write to separate datasets; prod is built only by the deploy pipeline.</div>
</div></section>
<section id=regen><h2>Regenerate</h2><p>From <code>dbt/</code>: <code>python scripts/pipeline.py run build</code> (dev) runs the build, docs, column-doc check, audit and this page. Prod: the <code>deploy</code> job in <code>pipeline.yml</code>. Standalone: <code>dbt docs generate &amp;&amp; python scripts/audit_project.py --warehouse &amp;&amp; python scripts/gen_lineage.py</code>.</p></section>
</div>
<script>
const D=__DATA__;
const N=D.nodes,L=D.layout,S=D.stats,$=s=>document.querySelector(s),esc=s=>String(s??'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const fmt=n=>Number(n).toLocaleString('en');
// stats
const pct=(a,b)=>b?Math.round(1000*a/b)/10+'%':'n/a';
$('#stats').innerHTML=[[S.sources,'raw tables'],[S.staging,'staging models'],[S.intermediate,'intermediate models'],[S.marts,'marts'],[S.semantic,'semantic models'],[S.metrics,'metrics'],
 [fmt(S.data_tests),'data tests'],[S.unit_tests,'unit tests'],[pct(S.documented,S.model_columns),'of '+fmt(S.model_columns)+' model columns documented'],
 [fmt(S.col_lineage),'columns traced to their inputs (+'+S.col_computed+' computed in place: counts, constants)'],[S.col_failed.length,'models without column lineage']]
 .map(([b,t])=>`<span class=stat><b>${b}</b>${t}</span>`).join('');
const COLORS={raw:'raw',staging:'stg',intermediate:'int',marts:'mart',semantic:'sem',exposure:'exp'};
const DS={raw:'p06_raw',staging:D.prod+'_staging',intermediate:D.prod+'_intermediate',marts:D.prod+'_marts',semantic:'dbt Semantic Layer',exposure:'consumers'};
const JOB={raw:'Loaded as-is from the synthetic extract. Never edited.',staging:'1:1 views: names, types, Berlin time to UTC, booleans, JSON. Keys and enums tested.',
 intermediate:'Business logic, one grain per model; ledger reconciliation and P&L in cents.',marts:'Facts and dimensions in EUR. Enforced contracts, public.',
 semantic:'Entities, measures and metrics with one definition each (MetricFlow).',exposure:'Declared downstream consumers.'};
$('#flowrow').innerHTML=Object.keys(COLORS).map(c=>`<div class=step style="--b:var(--${COLORS[c]}b)"><b>${L.titles[c]} · ${c==='raw'?S.sources:c==='semantic'?S.semantic:c==='exposure'?S.exposures:S[c]}</b><small><code>${DS[c]}</code></small><small>${JOB[c]}</small></div>`).join('');
$('#legend').innerHTML=Object.keys(COLORS).map(c=>`<span><span class=sw style="background:var(--${COLORS[c]});border-color:var(--${COLORS[c]}b)"></span>${L.titles[c]}</span>`).join('')+'<span>Lines: depends on</span>';
// graph
const up={},dn={};for(const k in N){up[k]=[];dn[k]=[]}for(const[a,b]of D.edges){up[b].push(a);dn[a].push(b)}
const svg=$('#g');svg.setAttribute('viewBox',`0 0 ${L.w} ${L.h}`);
let h='';for(const c in L.xs)h+=`<text class=ct x=${L.xs[c]+4} y=18>${L.titles[c]}</text>`;
const mid=k=>N[k].y+L.nh/2;
D.edges.forEach(([a,b],i)=>{const A=N[a],B=N[b];let d;
 if(A.col===B.col){const x=A.x+L.nw,r=Math.min(60,12+Math.abs(mid(a)-mid(b))/6);d=`M${x},${mid(a)} C${x+r},${mid(a)} ${x+r},${mid(b)} ${x},${mid(b)}`}
 else{const x1=A.x+L.nw,x2=B.x,dx=(x2-x1)/2;d=`M${x1},${mid(a)} C${x1+dx},${mid(a)} ${x2-dx},${mid(b)} ${x2},${mid(b)}`}
 h+=`<path class=e id=e${i} d="${d}"/>`});
for(const k in N){const n=N[k],lab=n.name.length>25?n.name.slice(0,24)+'…':n.name;
 h+=`<g class="n ${n.col}" data-k="${esc(k)}" transform="translate(${n.x},${n.y})"><rect width=${L.nw} height=${L.nh}></rect><text x=6 y=14>${esc(lab)}</text><title>${esc(n.name)}</title></g>`}
svg.innerHTML=h;
const nodeEl={};svg.querySelectorAll('.n').forEach(g=>{nodeEl[g.dataset.k]=g;g.addEventListener('click',()=>select(g.dataset.k))});
const edgeEls=[...svg.querySelectorAll('.e')];
function walk(k,m,seen){for(const p of m[k]||[])if(!seen.has(p)){seen.add(p);walk(p,m,seen)}return seen}
function highlight(keys,colKeys){svg.classList.toggle('dim',!!keys);for(const k in nodeEl){nodeEl[k].classList.toggle('hi',!!keys&&keys.has(k));nodeEl[k].classList.toggle('colhi',!!colKeys&&colKeys.has(k))}
 D.edges.forEach(([a,b],i)=>edgeEls[i].classList.toggle('hi',!!keys&&keys.has(a)&&keys.has(b)))}
let selected=null;
function select(k,col){selected=k;history.replaceState(null,'','#m='+encodeURIComponent(N[k].name)+(col?'&c='+encodeURIComponent(col):''));for(const x in nodeEl)nodeEl[x].classList.toggle('sel',x===k);
 const s=new Set([k,...walk(k,up,new Set()),...walk(k,dn,new Set())]);highlight(s);
 nodeEl[k].scrollIntoView({block:'nearest',inline:'nearest',behavior:'smooth'});panel(k,col)}
const link=k=>`<a data-k="${esc(k)}">${esc(N[k].name)}</a>`;
function panel(k,col){const n=N[k];let x=`<h3>${esc(n.name)}</h3><div class=meta>${L.titles[n.col]}${n.dataset?' · <code>'+esc(n.dataset)+'</code>':''}</div>`;
 const b=[];if(n.kind)b.push(`<span class=badge>${esc(n.kind)}</span>`);if(n.access)b.push(`<span class=badge>${n.access}</span>`);if(n.contract)b.push('<span class="badge ok">contract enforced</span>');
 if(n.tests)b.push(`<span class="badge ok">${n.tests} tests</span>`);x+=b.join('');x+=`<p>${esc(n.desc)}</p>`;
 if(n.path)x+=`<div class=meta>${esc(n.path)}</div>`;
 if(up[k].length)x+=`<h4 class=muted>Upstream (${up[k].length})</h4><div class=links>${up[k].map(link).join('')}</div>`;
 if(dn[k].length)x+=`<h4 class=muted>Downstream (${dn[k].length})</h4><div class=links>${dn[k].map(link).join('')}</div>`;
 if(n.metrics&&n.metrics.length)x+=`<h4 class=muted>Metrics (${n.metrics.length})</h4><div class=links>${n.metrics.map(m=>`<code>${esc(m)}</code>`).join(' ')}</div>`;
 if(n.entities)x+=`<h4 class=muted>Entities</h4><div class=muted style="font-size:12.5px">${n.entities.map(esc).join(', ')}</div>`;
 if(n.url)x+=`<p><a href="${esc(n.url)}">${esc(n.url)}</a></p>`;
 if(n.columns&&n.columns.length){x+=`<div id=tr></div><h4 class=muted>Columns (${n.columns.length})${D.collin[k]?' · click to trace':''}</h4><table class=c>`;
  for(const c of n.columns)x+=`<tr class="${D.collin[k]?'tr':''}" data-c="${esc(c.n)}"><td class=cn>${esc(c.n)}<div class=t>${esc(c.t)}</div></td><td>${esc(c.d)}${c.pii?' <span class="badge pii">PII</span>':''}</td></tr>`;x+='</table>'}
 $('#panel').innerHTML=x;$('#panel').scrollTop=0;
 $('#panel').querySelectorAll('.links a').forEach(a=>a.onclick=()=>select(a.dataset.k));
 $('#panel').querySelectorAll('tr.tr').forEach(r=>r.onclick=()=>trace(k,r.dataset.c));
 if(col)trace(k,col)}
function trace(k,c){const seen=new Set([k]);
 function tree(k,c,depth){const ups=(D.collin[k]||{})[c];if(!ups||!ups.length)return N[k].col==='raw'?'':'<ul><li class=muted>(computed here, no column input)</li></ul>';if(depth>12)return '';
  return '<ul>'+ups.map(([pk,pc])=>{seen.add(pk);return `<li>← <a data-k="${esc(pk)}" data-c="${esc(pc)}">${esc(N[pk].name)}.<b>${esc(pc)}</b></a>${tree(pk,pc,depth+1)}</li>`}).join('')+'</ul>'}
 const t=tree(k,c,0);const box=$('#tr');box.innerHTML=`<div class=trace><b>${esc(N[k].name)}.${esc(c)}</b>${t}</div>`;
 box.querySelectorAll('a').forEach(a=>a.onclick=()=>select(a.dataset.k,a.dataset.c));
 const s=new Set([k,...walk(k,up,new Set()),...walk(k,dn,new Set())]);highlight(s,seen)}
// search + domain chips
const groups=[...new Set(Object.values(N).filter(n=>n.col==='marts').map(n=>n.group))].sort();
$('#chips').innerHTML=groups.map(g=>`<button class=chip data-g="${g}">${g}</button>`).join(' ');
document.querySelectorAll('.chip[data-g]').forEach(ch=>ch.onclick=()=>{const on=!ch.classList.contains('on');document.querySelectorAll('.chip[data-g]').forEach(c=>c.classList.remove('on'));
 if(!on){highlight(null);return}ch.classList.add('on');const s=new Set();for(const k in N)if(N[k].col==='marts'&&N[k].group===ch.dataset.g){s.add(k);walk(k,up,s);walk(k,dn,s)}highlight(s);
 $('#panel').innerHTML=`<h3>${ch.dataset.g}</h3><p class=muted>Marts in this domain with everything upstream and downstream.</p><div class=links>${[...s].filter(k=>N[k].col==='marts').map(link).join('')}</div>`;
 $('#panel').querySelectorAll('.links a').forEach(a=>a.onclick=()=>select(a.dataset.k))});
$('#clear').onclick=()=>{highlight(null);for(const x in nodeEl)nodeEl[x].classList.remove('sel');document.querySelectorAll('.chip.on').forEach(c=>c.classList.remove('on'));$('#q').value=''};
$('#q').oninput=e=>{const q=e.target.value.trim().toLowerCase();if(q.length<2){highlight(null);return}
 const hitT=[],hitC=[];for(const k in N){if(N[k].name.toLowerCase().includes(q))hitT.push(k);for(const c of N[k].columns||[])if(c.n.includes(q))hitC.push([k,c.n])}
 const s=new Set([...hitT,...hitC.map(x=>x[0])]);highlight(s);
 $('#panel').innerHTML=`<h3>Search: ${esc(q)}</h3><p class=muted>${hitT.length} tables, ${hitC.length} columns</p><div class=links>${hitT.slice(0,80).map(link).join('')}</div>`+
  (hitC.length?`<table class=c>${hitC.slice(0,150).map(([k,c])=>`<tr class=tr data-k="${esc(k)}" data-c="${esc(c)}"><td class=cn>${esc(N[k].name)}</td><td class=cn>${esc(c)}</td></tr>`).join('')}</table>`:'');
 $('#panel').querySelectorAll('.links a').forEach(a=>a.onclick=()=>select(a.dataset.k));$('#panel').querySelectorAll('tr.tr').forEach(r=>r.onclick=()=>select(r.dataset.k,r.dataset.c))};
// audit
const A=D.audit;if(A){const s=A.summary;$('#auditlead').innerHTML=`${s.rules} rules: <b class="st pass">${s.passed} passed</b>, <b class="st warn">${s.warnings} warnings</b>, <b class="st fail">${s.failed} failed</b>`+(s.warehouse_checks?` · data checks ran on <code>${(s.datasets||[]).join(', ')}</code> (${fmt(s.raw_rows)} raw rows, ${fmt(s.mart_rows)} mart rows)`:' · structural rules only');
 $('#audittable').innerHTML='<table class=a><tr><th>Rule</th><th>Area</th><th>Check</th><th>Status</th></tr>'+A.results.map(r=>`<tr><td><code>${r.id}</code></td><td>${r.area}</td><td>${esc(r.title)}${r.note?`<div class=muted style="font-size:12.5px">${esc(r.note)}</div>`:''}${r.items.length?`<details><summary>${r.count} item(s)</summary><div style="font:12px ui-monospace,Menlo,monospace">${r.items.map(esc).join('<br>')}</div></details>`:''}</td><td><span class="st ${r.status}">${r.status.toUpperCase()}</span></td></tr>`).join('')+'</table>'}
else $('#auditlead').textContent='Run scripts/audit_project.py to include the audit.';
// deep links: #m=<table>&c=<column>
const hp=new URLSearchParams(location.hash.slice(1));if(hp.get('m')){const k=Object.keys(N).find(k=>N[k].name===hp.get('m'));if(k)select(k,hp.get('c')||undefined)}
</script></body></html>"""

if __name__ == "__main__":
    main()
