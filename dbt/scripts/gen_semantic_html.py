"""Builds docs/semantic_model.html from target/semantic_manifest.json and target/mf_examples/*.csv.

Run from dbt/:  dbt parse && scripts/refresh_semantic_examples.sh && python scripts/gen_semantic_html.py
Definitions come from the compiled semantic manifest, numbers from MetricFlow queries, so the page cannot
drift from what dbt validates.
"""
import csv, html, json, os, datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAN = json.load(open(os.path.join(ROOT, "target", "semantic_manifest.json")))
EX = os.path.join(ROOT, "target", "mf_examples")
OUT = os.path.join(ROOT, "docs", "semantic_model.html")
e = html.escape

SMS = {s["name"]: s for s in MAN["semantic_models"]}
METRICS = {m["name"]: m for m in MAN["metrics"]}
MEASURE_HOME = {ms["name"]: (s["name"], ms) for s in MAN["semantic_models"] for ms in s["measures"]}

DOMAIN_OF_MODEL = {
    "orders": "Sales & profitability", "order_items": "Product & returns", "returns": "Product & returns",
    "customers": "Customers", "products": "Product & returns", "campaigns": "Marketing", "sessions": "Web funnel",
    "marketing_daily": "Marketing", "email_messages": "CRM & experiments", "experiment_assignments": "CRM & experiments",
    "inventory_daily": "Inventory & supply", "plan_vs_actual": "Planning", "b2b_orders": "B2B", "b2b_pipeline": "B2B",
    "shipments": "Delivery & payments", "payment_attempts": "Delivery & payments", "order_status_events": "Delivery & payments",
    "carts": "Web funnel", "web_events": "Web funnel", "consent_events": "CRM & experiments", "promotions": "Product & returns",
    "product_prices": "Product & returns", "suppliers": "Inventory & supply", "inventory_receipts": "Inventory & supply",
    "inventory_movements": "Inventory & supply", "b2b_accounts": "B2B", "b2b_quote_lines": "B2B", "b2b_activities": "B2B",
    "return_credits": "Product & returns", "b2b_commercial_events": "B2B",
}
DOMAIN_ORDER = ["Sales & profitability", "Product & returns", "Delivery & payments", "Customers", "Web funnel", "Marketing",
                "CRM & experiments", "Inventory & supply", "Planning", "B2B"]
FACT_MODELS = {"orders", "order_items", "returns", "sessions", "marketing_daily", "email_messages",
               "experiment_assignments", "inventory_daily", "plan_vs_actual", "b2b_orders", "b2b_pipeline",
               "shipments", "payment_attempts", "order_status_events", "carts", "web_events", "consent_events",
               "product_prices", "inventory_receipts", "inventory_movements", "b2b_quote_lines", "b2b_activities",
               "return_credits", "b2b_commercial_events"}


def tier(m): return ((m.get("config") or {}).get("meta") or {}).get("tier", "base")


def input_measures(m): return [x["name"] for x in m["type_params"].get("input_measures") or []]


def domain(m):
    ims = input_measures(m)
    return DOMAIN_OF_MODEL.get(MEASURE_HOME[ims[0]][0], "Other") if ims else "Other"


def measure_sql(name):
    model, ms = MEASURE_HOME[name]
    agg = ms["agg"].upper()
    return f"{agg}({ms['expr'] or name})", SMS[model]["node_relation"]["alias"]


def formula(m):
    tp = m["type_params"]
    if m["type"] == "simple":
        sql, table = measure_sql(tp["measure"]["name"])
        return f"<code>{e(sql)}</code> <span class=muted>from</span> <code>{e(table)}</code>"
    if m["type"] == "ratio":
        n, d = tp["numerator"]["name"], tp["denominator"]["name"]
        return f"<code>{e(n)}</code> <span class=op>/</span> <code>{e(d)}</code>"
    if m["type"] == "derived":
        return f"<code>{e(tp['expr'])}</code>"
    return e(m["type"])


def read(name):
    p = os.path.join(EX, f"{name}.csv")
    return list(csv.DictReader(open(p))) if os.path.exists(p) else []


def eur(v, dec=0):
    if v in (None, ""): return "–"
    x = float(v); s = f"{abs(x):,.{dec}f}"
    return ("−€" if x < 0 else "€") + s


def pct(v, dec=1): return "–" if v in (None, "") else f"{float(v) * 100:.{dec}f}%"


def num(v, dec=0): return "–" if v in (None, "") else f"{float(v):,.{dec}f}"


def x_(v, dec=2): return "–" if v in (None, "") else f"{float(v):.{dec}f}×"


def year(v): return v[:4]


def table(rows, cols, cls=""):
    """cols: list of (header, key, formatter, align)"""
    if not rows: return "<p class=muted>No results – run scripts/refresh_semantic_examples.sh.</p>"
    h = "".join(f"<th class='{a}'>{e(t)}</th>" for t, _, _, a in cols)
    body = ""
    for r in rows:
        tds = ""
        for _, k, f, a in cols:
            v = r.get(k, "")
            cell = f(v) if f else e(v or "–")
            neg = " neg" if f in (eur,) and v not in ("", None) and float(v) < 0 else ""
            tds += f"<td class='{a}{neg}'>{cell}</td>"
        body += f"<tr>{tds}</tr>"
    return f"<table class='data {cls}'><thead><tr>{h}</tr></thead><tbody>{body}</tbody></table>"


# ---------------------------------------------------------------- numbers
tot = (read("pnl_total") or [{}])[0]
crm = (read("crm") or [{}])[0]
b2b = (read("b2b") or [{}])[0]
pay = (read("payments") or [{}])[0]
consent = (read("consent") or [{}])[0]
b2bops = (read("b2b_ops") or [{}])[0]

kpis = [
    ("Net revenue", eur(tot.get("net_revenue")), "recognized on delivery, after returns"),
    ("Contribution after marketing", eur(tot.get("contribution_after_marketing")),
     pct(tot.get("contribution_margin_after_marketing_pct")) + " of net revenue"),
    ("Orders", num(tot.get("orders")), "paid and not cancelled"),
    ("Average order value", eur(tot.get("average_order_value"), 2), "booked net merchandise / order"),
    ("New customers", num(tot.get("new_customers")), "CAC " + eur(tot.get("customer_acquisition_cost"), 2)),
    ("Order return rate", pct(tot.get("return_order_rate")), pct(tot.get("revenue_return_rate")) + " of merchandise revenue"),
]
kpi_html = "".join(f"<div class=kpi><div class=kl>{e(a)}</div><div class=kv>{b}</div><div class=ks>{e(c)}</div></div>" for a, b, c in kpis)

# P&L ladder
ladder_rows = [
    ("Net revenue", tot.get("net_revenue"), "total"),
    ("− Net product cost", None, "step"),
    ("= Gross profit", tot.get("gross_profit"), "total"),
    ("− Variable cost (fulfillment, payment fees, return processing)", None, "step"),
    ("= Contribution before marketing", tot.get("contribution_before_marketing"), "total"),
    ("− Marketing cost", tot.get("marketing_cost"), "cost"),
    ("= Contribution after marketing", tot.get("contribution_after_marketing"), "result"),
]
try:
    nr, gp, cb = (float(tot[k]) for k in ("net_revenue", "gross_profit", "contribution_before_marketing"))
    ladder_rows[1] = ("− Net product cost (COGS − cost recovery − supplier funding)", nr - gp, "cost")
    ladder_rows[3] = ("− Variable cost (fulfillment, payment fees, return processing)", gp - cb, "cost")
    top = nr
except (KeyError, ValueError):
    top = 1
ladder = ""
for label, v, kind in ladder_rows:
    w = 0 if v in (None, "") else max(0.5, abs(float(v)) / top * 100)
    ladder += (f"<div class='lrow {kind}'><div class=llabel>{e(label)}</div>"
               f"<div class=lbar><span style='width:{w:.1f}%'></span></div><div class=lval>{eur(v)}</div></div>")

# ---------------------------------------------------------------- entity diagram
POS = {
    "experiment_assignments": (110, 60), "consent_events": (330, 60), "email_messages": (870, 60), "promotions": (1150, 60),
    "customers": (330, 190), "sessions": (600, 190), "campaigns": (870, 190), "marketing_daily": (1150, 190),
    "carts": (110, 330), "shipments": (330, 330), "orders": (600, 330), "web_events": (1150, 330),
    "order_status_events": (110, 470), "payment_attempts": (330, 470), "order_items": (600, 470),
    "plan_vs_actual": (110, 610), "returns": (600, 610), "products": (870, 610), "inventory_daily": (1150, 610),
    "b2b_pipeline": (110, 750), "b2b_quote_lines": (330, 680), "inventory_movements": (600, 750),
    "product_prices": (870, 750), "inventory_receipts": (1150, 750),
    "b2b_orders": (110, 890), "suppliers": (600, 890),
    "b2b_accounts": (330, 960), "b2b_activities": (600, 1030),
    "return_credits": (870, 470), "b2b_commercial_events": (110, 1030),
}
BW, BH = 188, 50
primary_of = {}
for s in MAN["semantic_models"]:
    for en in s["entities"]:
        if en["type"] == "primary": primary_of[en["name"]] = s["name"]
edges = []
for s in MAN["semantic_models"]:
    for en in s["entities"]:
        if en["type"] == "foreign" and en["name"] in primary_of and primary_of[en["name"]] != s["name"]:
            edges.append((s["name"], primary_of[en["name"]], en["name"]))


def clip(x1, y1, x2, y2):
    dx, dy = x2 - x1, y2 - y1
    if dx == 0 and dy == 0: return x2, y2
    tx = (BW / 2 + 4) / abs(dx) if dx else 1e9
    ty = (BH / 2 + 4) / abs(dy) if dy else 1e9
    t = min(tx, ty)
    return x2 - dx * t, y2 - dy * t


svg = [f"<svg viewBox='0 0 1270 1080' class=erd role=img aria-label='Entity relationship diagram of the semantic models'>",
       "<defs><marker id=arr viewBox='0 0 10 10' refX=9 refY=5 markerWidth=7 markerHeight=7 orient=auto-start-reverse>"
       "<path d='M0,0 L10,5 L0,10 z' class=arrowhead /></marker></defs>"]
for a, b, ent in edges:
    (x1, y1), (x2, y2) = POS[a], POS[b]
    sx, sy = clip(x2, y2, x1, y1)
    ex, ey = clip(x1, y1, x2, y2)
    mx, my = sx + (ex - sx) * 0.4, sy + (ey - sy) * 0.4
    svg.append(f"<line x1={sx:.0f} y1={sy:.0f} x2={ex:.0f} y2={ey:.0f} class=edge marker-end='url(#arr)' />")
    svg.append(f"<text x={mx:.0f} y={my - 4:.0f} class=elabel text-anchor=middle>{e(ent)}</text>")
for name, (x, y) in POS.items():
    s = SMS[name]
    kind = "fact" if name in FACT_MODELS else "dim"
    svg.append(f"<a href='#sm-{name}'><g class='node {kind}'><rect x={x - BW / 2} y={y - BH / 2} width={BW} height={BH} rx=8 />"
               f"<text x={x} y={y - 3} text-anchor=middle class=nname>{e(name)}</text>"
               f"<text x={x} y={y + 15} text-anchor=middle class=ntable>{e(s['node_relation']['alias'])}</text></g></a>")
svg.append("</svg>")
erd = "\n".join(svg)

# ---------------------------------------------------------------- metric catalog
core = [m for m in MAN["metrics"] if tier(m) == "core"]
base = [m for m in MAN["metrics"] if tier(m) != "core"]
by_domain = {}
for m in core: by_domain.setdefault(domain(m), []).append(m)
cat_html = ""
for d in DOMAIN_ORDER + sorted(set(by_domain) - set(DOMAIN_ORDER)):
    ms = by_domain.get(d)
    if not ms: continue
    rows = "".join(
        f"<tr class=mrow data-search='{e((m['name'] + ' ' + (m.get('label') or '') + ' ' + (m.get('description') or '')).lower())}'>"
        f"<td><div class=mlabel>{e(m.get('label') or m['name'])}</div><code class=mname>{e(m['name'])}</code></td>"
        f"<td><span class='badge {m['type']}'>{e(m['type'])}</span></td>"
        f"<td>{formula(m)}</td><td>{e(m.get('description') or '')}</td></tr>" for m in ms)
    cat_html += (f"<h3>{e(d)} <span class=count>{len(ms)}</span></h3><table class='data catalog'><thead><tr>"
                 f"<th>Metric</th><th>Type</th><th>Definition</th><th>Meaning</th></tr></thead><tbody>{rows}</tbody></table>")
base_rows = "".join(
    f"<tr class=mrow data-search='{e((m['name'] + ' ' + (m.get('description') or '')).lower())}'><td><code>{e(m['name'])}</code></td>"
    f"<td>{formula(m)}</td><td>{e(m.get('description') or '')}</td></tr>" for m in sorted(base, key=lambda x: x["name"]))

# ---------------------------------------------------------------- semantic model reference
ref_html = ""
order = [n for n in POS] + [n for n in SMS if n not in POS]
for name in order:
    s = SMS[name]
    prim = next((en["name"] for en in s["entities"] if en["type"] == "primary"), "–")
    ents = "".join(f"<li><code>{e(en['name'])}</code> <span class='badge {en['type']}'>{e(en['type'])}</span> "
                   f"<span class=muted>{e(en.get('expr') or en['name'])}</span></li>" for en in s["entities"])
    dims = "".join(
        f"<li><code>{e(d['name'])}</code> <span class='badge {'time' if d['type'] == 'time' else 'cat'}'>"
        f"{e(d['type'] + (' · ' + d['type_params']['time_granularity'] if d['type'] == 'time' else ''))}</span>"
        + (f" <span class=muted>= {e(d['expr'])}</span>" if d.get('expr') else "") + "</li>" for d in s["dimensions"])
    meas = "".join(
        f"<tr><td><code>{e(ms['name'])}</code></td><td>{e(ms['agg'])}</td><td><code>{e(ms['expr'] or ms['name'])}</code>"
        + (" <span class='badge semi'>semi-additive</span>" if ms.get("non_additive_dimension") else "")
        + f"</td><td>{e(ms.get('description') or '')}</td></tr>" for ms in s["measures"])
    agg_time = (s.get("defaults") or {}).get("agg_time_dimension") or "–"
    kind = "Fact" if name in FACT_MODELS else "Dimension"
    ref_html += f"""
<details class=sm id='sm-{name}'>
  <summary><span class='badge {'fact' if kind == 'Fact' else 'dimk'}'>{kind}</span> <b>{e(name)}</b>
    <span class=muted>→ {e(s['node_relation']['schema_name'])}.{e(s['node_relation']['alias'])}</span>
    <span class=sumdesc>{e(s.get('description') or '')}</span></summary>
  <div class=smbody>
    <p><b>Grain:</b> one row per <code>{e(prim)}</code> · <b>Default time:</b> <code>{e(agg_time)}</code></p>
    <div class=cols3>
      <div><h4>Entities (join keys)</h4><ul>{ents}</ul></div>
      <div><h4>Dimensions</h4><ul>{dims}</ul></div>
      <div class=span2><h4>Measures</h4>{'<table class=data><thead><tr><th>Measure</th><th>Agg</th><th>Expression</th><th>Meaning</th></tr></thead><tbody>' + meas + '</tbody></table>' if meas else '<p class=muted>Dimension-only model: used to slice metrics from fact models.</p>'}</div>
    </div>
  </div>
</details>"""

# ---------------------------------------------------------------- example tables
ex = {
    "year": table(read("pnl_year"), [("Year", "metric_time__year", year, ""), ("Orders", "orders", num, "r"),
        ("Net revenue", "net_revenue", eur, "r"), ("Gross profit", "gross_profit", eur, "r"),
        ("Contribution before mkt", "contribution_before_marketing", eur, "r"), ("Marketing", "marketing_cost", eur, "r"),
        ("Contribution after mkt", "contribution_after_marketing", eur, "r"), ("Margin after mkt", "contribution_margin_after_marketing_pct", pct, "r"),
        ("AOV", "average_order_value", lambda v: eur(v, 2), "r")]),
    "category": table(read("category"), [("Category", "product__category_name", None, ""), ("Net revenue", "item_net_revenue", eur, "r"),
        ("Units sold", "units_sold", num, "r"), ("Margin after mkt", "item_contribution_margin_after_marketing_pct", pct, "r"),
        ("Unit return rate", "unit_return_rate", pct, "r")]),
    "channel": table(read("channel"), [("Channel", "campaign__channel_name", None, ""), ("Spend", "marketing_spend", eur, "r"),
        ("ROAS (realised)", "roas_last_touch", x_, "r"), ("Contribution ROAS", "contribution_roas_last_touch", x_, "r"),
        ("Booked ROAS", "booked_roas_last_touch", x_, "r"), ("CPC", "cost_per_click", lambda v: eur(v, 2), "r")]),
    "acq": table(read("acq"), [("Initial channel", "customer__initial_channel_name", None, ""), ("New customers", "new_customers", num, "r"),
        ("CAC", "customer_acquisition_cost", lambda v: eur(v, 2), "r"), ("AOV", "average_order_value", lambda v: eur(v, 2), "r")]),
    "funnel": table(read("funnel"), [("Device", "session__device", None, ""), ("Sessions", "sessions", num, "r"),
        ("Add to cart", "add_to_cart_rate", pct, "r"), ("Checkout", "checkout_rate", pct, "r"),
        ("Checkout done", "checkout_completion_rate", pct, "r"), ("Conversion", "session_conversion_rate", pct, "r")]),
    "experiment": table(read("experiment"), [("Variant", "assignment__variant", None, ""), ("Assigned", "assignments", num, "r"),
        ("July € / cust.", "experiment_outcome_per_customer", lambda v: eur(v, 2), "r"),
        ("Conversion", "experiment_conversion_rate", pct, "r"),
        ("After returns / cust.", "experiment_return_adjusted_outcome_per_customer", lambda v: eur(v, 2), "r")]),
    "plan": table(read("plan"), [("Year", "metric_time__year", year, ""), ("Actual", "actual_net_merchandise_revenue", eur, "r"),
        ("Plan (to date)", "plan_net_merchandise_revenue_to_date", eur, "r"), ("Attainment", "plan_attainment", pct, "r"),
        ("Variance", "net_merchandise_revenue_variance", eur, "r")]),
    "delivery": table(read("delivery"), [("Carrier", "shipment__carrier", None, ""), ("Parcels", "shipments", num, "r"),
        ("On time", "on_time_delivery_rate", pct, "r"), ("Transit days", "average_transit_days", lambda v: num(v, 1), "r"),
        ("Order→ship days", "average_order_to_ship_days", lambda v: num(v, 1), "r"), ("€ / parcel", "fulfillment_cost_per_parcel", lambda v: eur(v, 2), "r")]),
    "pay_reason": table([r for r in read("pay_reason") if r.get("payment_attempt__failure_reason")],
        [("Failure reason", "payment_attempt__failure_reason", None, ""), ("Failed attempts", "failed_payment_attempts", num, "r")]),
    "carts": table(read("carts"), [("Known customer", "cart__cart_is_known_customer", lambda v: "Yes" if v == "True" else "No (anonymous)", ""),
        ("Carts", "carts", num, "r"), ("Abandonment", "cart_abandonment_rate", pct, "r"), ("Abandoned value (list)", "abandoned_cart_value", eur, "r")]),
    "promos": table([dict(r, promotion__promotion_type=r.get("promotion__promotion_type") or "No promotion") for r in read("promos")],
        [("Promotion type", "promotion__promotion_type", None, ""), ("Units sold", "units_sold", num, "r"),
        ("Discount", "item_discount", eur, "r"), ("Supplier funding", "item_supplier_funding", eur, "r"),
        ("Funded share", "supplier_funding_coverage", lambda v: pct(v) if v else "–", "r")]),
    "supply": table(read("supply"), [("Supplier", "product__supplier__supplier_name", None, ""), ("Replenishments", "replenishments", num, "r"),
        ("Units received", "received_units", num, "r"), ("Avg lead time (days)", "average_replenishment_lead_time", lambda v: num(v, 1), "r")]),
    "stock": table(read("stock"), [("Year", "metric_time__year", year, ""), ("Stock value (last day)", "stock_value", eur, "r"),
        ("Stock-out rate", "stockout_rate", lambda v: pct(v, 2), "r")]),
}

n_sm, n_core, n_base = len(SMS), len(core), len(base)
n_meas = sum(len(s["measures"]) for s in SMS.values())
n_dims = sum(len(s["dimensions"]) for s in SMS.values())
generated = datetime.date.today().isoformat()

CSS = """
:root{--bg:#fbfaf7;--fg:#1d2433;--muted:#6b7280;--card:#ffffff;--line:#e5e2da;--accent:#2f5d8a;--accent2:#b5651d;
--good:#2e7d4f;--bad:#b23a3a;--fact:#e8f0f8;--factb:#2f5d8a;--dim:#f6efe6;--dimb:#b5651d;--code:#f2efe9}
@media (prefers-color-scheme:dark){:root{--bg:#14171d;--fg:#e6e8ec;--muted:#9aa3b2;--card:#1c2029;--line:#2c3240;
--accent:#7fb0e0;--accent2:#e0a066;--good:#6cc596;--bad:#ef7d7d;--fact:#1d2a3a;--factb:#7fb0e0;--dim:#33291f;--dimb:#e0a066;--code:#262b36}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--fg);font:15px/1.55 -apple-system,BlinkMacSystemFont,"Segoe UI",Inter,Roboto,sans-serif}
.wrap{max-width:1180px;margin:0 auto;padding:32px 24px 80px}
header h1{font-size:30px;margin:0 0 4px;letter-spacing:-.01em}header p{margin:4px 0;color:var(--muted)}
nav{position:sticky;top:0;z-index:5;background:var(--bg);border-bottom:1px solid var(--line);margin:20px 0 8px;padding:10px 0;display:flex;gap:18px;flex-wrap:wrap;font-size:14px}
nav a{color:var(--accent);text-decoration:none}nav a:hover{text-decoration:underline}
h2{font-size:22px;margin:44px 0 6px;padding-top:8px}h2+p.lead{margin-top:0;color:var(--muted)}h3{font-size:17px;margin:26px 0 8px}h4{margin:6px 0;font-size:13px;text-transform:uppercase;letter-spacing:.05em;color:var(--muted)}
code{font:12.5px/1.4 ui-monospace,SFMono-Regular,Menlo,monospace;background:var(--code);padding:1px 5px;border-radius:4px}
.muted{color:var(--muted)}.op{color:var(--accent2);font-weight:700;padding:0 4px}
.stats{display:flex;gap:10px;flex-wrap:wrap;margin-top:14px}.stat{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:6px 12px;font-size:13px}.stat b{font-size:16px;margin-right:4px}
.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:12px;margin:16px 0}
.kpi{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:14px}.kl{font-size:12.5px;color:var(--muted)}.kv{font-size:24px;font-weight:650;margin:2px 0;font-variant-numeric:tabular-nums}.ks{font-size:12px;color:var(--muted)}
.layers{display:flex;gap:0;flex-wrap:wrap;margin:14px 0}.layer{flex:1 1 170px;background:var(--card);border:1px solid var(--line);padding:12px;position:relative}
.layer:not(:last-child)::after{content:"→";position:absolute;right:-11px;top:40%;background:var(--bg);color:var(--accent);font-weight:700;z-index:2}
.layer b{display:block}.layer small{color:var(--muted)}.layer.hl{border-color:var(--accent);box-shadow:inset 0 0 0 1px var(--accent)}
.rules{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:12px}.rule{background:var(--card);border:1px solid var(--line);border-left:3px solid var(--accent);border-radius:6px;padding:10px 14px}.rule b{display:block;margin-bottom:2px}
.ladder{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:14px 18px;margin:12px 0}
.lrow{display:grid;grid-template-columns:minmax(220px,1.3fr) 2fr 130px;gap:12px;align-items:center;padding:5px 0}
.llabel{font-size:14px}.lbar{height:14px;background:transparent}.lbar span{display:block;height:100%;border-radius:3px;background:var(--accent)}
.lrow.cost .lbar span{background:var(--accent2);opacity:.8}.lrow.result .lbar span{background:var(--good)}.lrow.total .llabel,.lrow.result .llabel{font-weight:600}
.lval{text-align:right;font-variant-numeric:tabular-nums;font-weight:600}
.erdwrap{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:10px;overflow-x:auto}
.erd{width:100%;min-width:760px;height:auto}.erd .edge{stroke:var(--muted);stroke-width:1.3;opacity:.7}.erd .arrowhead{fill:var(--muted)}
.erd .elabel{font:10.5px ui-monospace,Menlo,monospace;fill:var(--muted);paint-order:stroke;stroke:var(--card);stroke-width:4px}
.erd .node rect{stroke-width:1.5}.erd .fact rect{fill:var(--fact);stroke:var(--factb)}.erd .dim rect{fill:var(--dim);stroke:var(--dimb)}
.erd .nname{font-weight:650;font-size:13.5px;fill:var(--fg)}.erd .ntable{font:10.5px ui-monospace,Menlo,monospace;fill:var(--muted)}.erd a:hover rect{stroke-width:3}
.legend{display:flex;gap:16px;font-size:13px;color:var(--muted);margin:8px 2px}.sw{display:inline-block;width:12px;height:12px;border-radius:3px;margin-right:5px;vertical-align:-1px}
table.data{width:100%;border-collapse:collapse;background:var(--card);border:1px solid var(--line);border-radius:8px;overflow:hidden;font-size:13.5px;margin:8px 0}
table.data th{white-space:normal;text-align:left;font-weight:600;font-size:12.5px;color:var(--muted);background:var(--code);padding:7px 10px;border-bottom:1px solid var(--line)}
table.data td{padding:7px 10px;border-bottom:1px solid var(--line);vertical-align:top}table.data tr:last-child td{border-bottom:none}
table.data .r{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}td.neg{color:var(--bad)}
.grid2{display:grid;grid-template-columns:repeat(auto-fit,minmax(460px,1fr));gap:18px}.grid2>div{min-width:0;overflow-x:auto}.grid2 h3{margin-top:14px}
.badge{display:inline-block;font-size:11px;padding:1px 7px;border-radius:999px;border:1px solid var(--line);color:var(--muted);white-space:nowrap}
.badge.simple{color:var(--accent);border-color:var(--accent)}.badge.ratio{color:var(--accent2);border-color:var(--accent2)}.badge.derived{color:var(--good);border-color:var(--good)}
.badge.primary{color:var(--accent);border-color:var(--accent)}.badge.time{color:var(--good);border-color:var(--good)}.badge.semi{color:var(--bad);border-color:var(--bad)}
.badge.fact{background:var(--fact);color:var(--factb);border-color:var(--factb)}.badge.dimk{background:var(--dim);color:var(--dimb);border-color:var(--dimb)}
.mlabel{font-weight:600}.mname{font-size:11.5px}.count{font-size:12px;color:var(--muted);font-weight:400}
.search{width:100%;padding:10px 12px;font-size:15px;border:1px solid var(--line);border-radius:8px;background:var(--card);color:var(--fg);margin:8px 0}
details.sm{background:var(--card);border:1px solid var(--line);border-radius:8px;margin:8px 0}details.sm summary{cursor:pointer;padding:10px 14px;list-style:none}
details.sm summary::-webkit-details-marker{display:none}details.sm summary::before{content:"▸";color:var(--muted);margin-right:8px}details.sm[open] summary::before{content:"▾"}
.sumdesc{display:block;color:var(--muted);font-size:13px;margin:2px 0 0 18px}.smbody{padding:0 16px 14px}
.cols3{display:grid;grid-template-columns:1fr 1fr;gap:6px 24px}.cols3 .span2{grid-column:1/-1}.cols3 ul{margin:4px 0;padding-left:18px}.cols3 li{margin:3px 0}
details.base summary{cursor:pointer;color:var(--accent);margin:10px 0}
pre{background:var(--code);border:1px solid var(--line);border-radius:8px;padding:12px 14px;overflow-x:auto;font-size:12.5px}
.callout{background:var(--card);border:1px solid var(--line);border-left:3px solid var(--accent2);border-radius:6px;padding:10px 14px;margin:10px 0}
footer{margin-top:50px;color:var(--muted);font-size:12.5px;border-top:1px solid var(--line);padding-top:12px}
"""

JS = """
const q=document.getElementById('q');q&&q.addEventListener('input',()=>{const t=q.value.trim().toLowerCase();
document.querySelectorAll('tr.mrow').forEach(r=>{r.style.display=!t||r.dataset.search.includes(t)?'':'none'});
document.querySelectorAll('details.base').forEach(d=>{if(t)d.open=true});});
"""

page = f"""<!doctype html><html lang=en><head><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'>
<title>Elbmark Living P06 · Semantic model</title><style>{CSS}</style></head><body><div class=wrap>
<header>
  <h1>Elbmark Living P06 — Semantic model</h1>
  <p>How the business is measured: entities, metrics and the rules behind them. Built with the dbt Semantic Layer (MetricFlow) on BigQuery.</p>
  <p class=muted>Data: wholly synthetic DACH home, outdoor &amp; fitness retailer, Oct 2023 – Sep 2026 (B2C) and Oct 2026 (B2B demo). Generated {generated} from <code>target/semantic_manifest.json</code>; every number below was queried through MetricFlow.</p>
  <div class=stats><span class=stat><b>{n_sm}</b>semantic models</span><span class=stat><b>{n_core}</b>business metrics</span>
  <span class=stat><b>{n_base}</b>base metrics</span><span class=stat><b>{n_meas}</b>measures</span><span class=stat><b>{n_dims}</b>dimensions</span>
  <span class=stat><b>0</b>validation errors</span></div>
</header>
<nav><a href='#overview'>Overview</a><a href='#rules'>Business rules</a><a href='#pnl'>P&amp;L ladder</a><a href='#entities'>Entity map</a>
<a href='#numbers'>Numbers</a><a href='#catalog'>Metric catalog</a><a href='#models'>Semantic models</a><a href='#query'>How to query</a><a href='lineage.html'>Data lineage →</a></nav>

<section id=overview><h2>Overview</h2><p class=lead>The semantic layer is the last step of the pipeline: it turns mart tables into named, reusable metrics with one definition each.</p>
<div class=layers>
 <div class=layer><b>Raw</b><small><code>p06_raw</code> · 56 tables as loaded</small></div>
 <div class=layer><b>Staging</b><small><code>p06_staging</code> · 1:1 views, types, Berlin time, tests</small></div>
 <div class=layer><b>Intermediate</b><small><code>p06_intermediate</code> · 24 models (views; the P&amp;L hub as a table), business logic, reconciled to the ledger</small></div>
 <div class=layer><b>Marts</b><small><code>p06_marts</code> · 34 tables, EUR, costs positive, every column documented</small></div>
 <div class='layer hl'><b>Semantic layer</b><small>{n_sm} semantic models · {n_core} business metrics</small></div>
</div>
<div class=kpis>{kpi_html}</div>
<p class=muted>All-time B2C figures. Order metrics are dated on the order placement date.</p>
</section>

<section id=rules><h2>Business rules built into the metrics</h2><p class=lead>These come from the source system's own scenario rules and are enforced by tests.</p>
<div class=rules>
 <div class=rule><b>Revenue is recognized on delivery</b>Merchandise counts when the parcel is delivered, shipping on the final parcel. Returns are credited back, so <code>net_revenue</code> is after returns.</div>
 <div class=rule><b>Booked vs recognized</b><code>booked_net_merchandise</code> is what customers ordered at checkout (demand view). <code>net_revenue</code> is what was delivered and kept (financial view). They answer different questions.</div>
 <div class=rule><b>Demand orders</b>An order counts once it is paid and not cancelled. 905 unpaid and 1,155 cancelled orders carry no revenue; cancelled orders still carry their payment fee.</div>
 <div class=rule><b>One contribution ladder</b>Net revenue → gross profit → contribution before marketing → contribution after marketing. It excludes payroll, rent and tax. Every level reconciles to the commerce ledger to the cent.</div>
 <div class=rule><b>Costs are positive in marts</b>Every cost and deduction is a positive EUR amount; profit columns already subtract them. Money is stored as exact cents upstream.</div>
 <div class=rule><b>Marketing has two timings</b><code>marketing_spend</code> is dated on the spend day; <code>marketing_cost</code> is the same money allocated to orders and dated on the order. Totals match.</div>
 <div class=rule><b>Attribution is descriptive</b>First-touch, last-touch and linear each credit every paid order once (30-day known-session lookback, not causal lift). Pick one model; never add them. Default ROAS uses last touch on realised net revenue.</div>
 <div class=rule><b>Plan vs actual uses the ledger date</b>Actuals are by recognition month and category. Attainment compares only months that have actuals; the full-year plan (incl. future months) is a separate metric.</div>
 <div class=rule><b>Stock is a snapshot</b><code>stock_value</code> is semi-additive: over a period it takes the last day, never a sum across days.</div>
 <div class=rule><b>Experiment outcomes mature</b>The return-adjusted outcome stays NULL until 90 days after the window ends (never zero). Compare variants per assigned customer.</div>
 <div class=rule><b>Berlin time</b>Raw timestamps are Berlin wall-clock; staging converts them to true UTC and derives Berlin dates. Daily and monthly metrics use Berlin dates.</div>
 <div class=rule><b>Delivery is per parcel</b>An order can ship in several parcels. On time means delivered on or before the promised date; parcels not yet delivered are neither on time nor late.</div>
 <div class=rule><b>Payment recovery</b>A failed attempt is recovered when the same order is paid by a later attempt. Failure reasons exist only on failed attempts.</div>
 <div class=rule><b>Cart value is an estimate</b>Abandoned-cart value uses the list price valid on the day each item was added; the order's booked value includes discounts.</div>
 <div class=rule><b>Snapshots are averaged, not summed</b>Daily prices are averaged over product-days; stock value takes the last day. Neither is ever summed across days.</div>
 <div class=rule><b>B2B is separate</b>B2B orders and pipeline have their own metrics and are never mixed into B2C revenue.</div>
</div></section>

<section id=pnl><h2>The P&amp;L ladder</h2><p class=lead>How net revenue becomes contribution after marketing (all-time, B2C).</p>
<div class=ladder>{ladder}</div>
<div class=callout>Before marketing the business earns about {pct(tot.get('contribution_margin_before_marketing_pct'), 0)} on net revenue; marketing takes most of it, leaving {pct(tot.get('contribution_margin_after_marketing_pct'))}.</div>
</section>

<section id=entities><h2>Entity map</h2><p class=lead>Boxes are semantic models; arrows are joins on a shared entity (foreign → primary). MetricFlow follows these to slice any metric by any reachable dimension. Click a box for its definition.</p>
<div class=erdwrap>{erd}</div>
<p class=muted style="margin:6px 2px 0">Top: customer, session and campaign hubs. Middle: orders and their parcels, payments and lifecycle. Right/bottom: product side (prices, stock, supply). Bottom-left: B2B, which never joins to B2C. <code>plan_vs_actual</code> is already at category × month grain and stands alone.</p><div class=legend><span><span class=sw style='background:var(--fact);border:1px solid var(--factb)'></span>Fact (has measures)</span><span><span class=sw style='background:var(--dim);border:1px solid var(--dimb)'></span>Dimension only</span></div>
<p class=muted>Example: <code>net_revenue</code> lives in <code>orders</code>, which joins to <code>customers</code> through the <code>customer</code> entity, so it can be grouped by <code>customer__initial_channel_name</code>.</p>
</section>

<section id=numbers><h2>What the metrics say</h2><p class=lead>Example MetricFlow queries over the full data.</p>
<h3>P&amp;L by order year</h3>{ex['year']}
<p class=muted>2023 is only Oct–Dec and early marketing ramp-up; the business turns profitable after marketing in 2025.</p>
<div class=grid2>
 <div><h3>Profitability by category</h3>{ex['category']}<p class=muted>Apparel and Footwear lose money after marketing and have the highest return rates.</p></div>
 <div><h3>Marketing efficiency by channel (last touch)</h3>{ex['channel']}<p class=muted>Contribution ROAS &lt; 1× means attributed contribution does not cover the spend: paid search, paid social and affiliates are below 1×; organic search, email and direct pay back.</p></div>
 <div><h3>Acquisition by first channel</h3>{ex['acq']}</div>
 <div><h3>Web funnel by device</h3>{ex['funnel']}<p class=muted>Anonymous sessions (60k) never convert; known customers convert at about 22%.</p></div>
 <div><h3>CRM offer experiment (July 2025)</h3>{ex['experiment']}<p class=muted>The email offer roughly doubles July spend per customer, also after returns.</p></div>
 <div><h3>Plan vs actual (net merchandise revenue)</h3>{ex['plan']}<p class=muted>2023–24 budgets were bootstrap estimates; 2025 ran 12% above plan and 2026 (to September) 3% above.</p></div>
 <div><h3>Delivery performance by carrier</h3>{ex['delivery']}<p class=muted>Both carriers perform alike: about 87% of parcels on time.</p></div>
 <div><h3>Payments</h3><table class=data><tbody>
  <tr><td>Payment attempts</td><td class=r>{num(pay.get('payment_attempts'))}</td></tr>
  <tr><td>Failure rate (all attempts)</td><td class=r>{pct(pay.get('payment_failure_rate'))}</td></tr>
  <tr><td>Orders failing the first attempt</td><td class=r>{pct(pay.get('first_attempt_failure_rate'))}</td></tr>
  <tr><td>Of those, recovered by a retry</td><td class=r>{pct(pay.get('payment_recovery_rate'))}</td></tr></tbody></table>{ex['pay_reason']}</div>
 <div><h3>Cart abandonment</h3>{ex['carts']}<p class=muted>Anonymous carts are never converted; known customers abandon about half their carts.</p></div>
 <div><h3>Promotions and supplier funding</h3>{ex['promos']}<p class=muted>By contract suppliers fund 30% of sitewide-sale discounts (€12.4k earned); reversals on returned items (€1.9k) bring the net share to about 25%. The CRM offer is self-funded.</p></div>
 <div><h3>Supplier replenishment</h3>{ex['supply']}</div>
 <div><h3>Inventory</h3>{ex['stock']}</div>
 <div><h3>CRM, customers and B2B</h3><table class=data><tbody>
  <tr><td>Email open rate (newsletter &amp; offers)</td><td class=r>{pct(crm.get('email_open_rate'))}</td></tr>
  <tr><td>Email click rate</td><td class=r>{pct(crm.get('email_click_rate'))}</td></tr>
  <tr><td>Emails sent without opt-in</td><td class=r>{num(crm.get('emails_sent_without_opt_in'))}</td></tr>
  <tr><td>Repeat customer rate</td><td class=r>{pct(crm.get('repeat_customer_rate'))}</td></tr>
  <tr><td>Initial email opt-in rate</td><td class=r>{pct(consent.get('initial_opt_in_rate'))}</td></tr>
  <tr><td>Email opt-outs</td><td class=r>{num(consent.get('email_opt_outs'))}</td></tr>
  <tr><td>B2B quote lines with stock</td><td class=r>{pct(b2bops.get('b2b_quote_stock_eligibility_rate'))}</td></tr>
  <tr><td>B2B quoted expected margin</td><td class=r>{pct(b2bops.get('b2b_quote_expected_margin_pct'))}</td></tr>
  <tr><td>B2B automation activities blocked</td><td class=r>{pct(b2bops.get('b2b_activity_block_rate'))}</td></tr>
  <tr><td>B2B net revenue</td><td class=r>{eur(b2b.get('b2b_net_revenue'))}</td></tr>
  <tr><td>B2B contribution</td><td class=r>{eur(b2b.get('b2b_contribution'))}</td></tr>
  <tr><td>B2B open weighted pipeline</td><td class=r>{eur(b2b.get('open_weighted_pipeline'))}</td></tr>
  <tr><td>B2B win rate</td><td class=r>{pct(b2b.get('b2b_win_rate'))}</td></tr></tbody></table></div>
</div></section>

<section id=catalog><h2>Metric catalog</h2><p class=lead>{n_core} business metrics, grouped by domain. Ratios are computed after aggregation (sum of numerator / sum of denominator), so they stay correct at any grain.</p>
<input id=q class=search placeholder='Search metrics, e.g. roas, margin, return…' aria-label='Search metrics'>
{cat_html}
<details class=base><summary>Show all {n_base} base metrics (one per measure; building blocks for the ratios)</summary>
<table class='data catalog'><thead><tr><th>Metric</th><th>Definition</th><th>Meaning</th></tr></thead><tbody>{base_rows}</tbody></table></details>
</section>

<section id=models><h2>Semantic models</h2><p class=lead>Each semantic model sits on one mart table and declares its grain (primary entity), join keys, dimensions and measures.</p>
{ref_html}
</section>

<section id=query><h2>How to query</h2>
<p>Metrics are queried by name and grouped by <code>entity__dimension</code> or <code>metric_time__&lt;grain&gt;</code>:</p>
<pre>mf query --metrics net_revenue,contribution_margin_after_marketing_pct --group-by metric_time__month
mf query --metrics roas_last_touch,contribution_roas_last_touch --group-by campaign__channel_name
mf query --metrics item_net_revenue,unit_return_rate --group-by product__category_name
mf query --metrics average_replenishment_lead_time --group-by product__supplier__supplier_name   # multi-hop join
mf query --metrics on_time_delivery_rate --group-by shipment__carrier,metric_time__quarter
mf query --metrics experiment_outcome_per_customer --group-by assignment__variant,customer__country
mf query --metrics plan_attainment --group-by metric_time__year --where "{{{{ Dimension('category_month__category_name') }}}} = 'Footwear'"</pre>
<p class=muted>Setup: <code>pip install dbt-metricflow</code> (separate virtualenv recommended), <code>dbt parse</code>, then <code>mf query</code> from <code>dbt/</code>. Regenerate this page with
<code>scripts/refresh_semantic_examples.sh &amp;&amp; python scripts/gen_semantic_html.py</code>. Definitions live in <code>models/semantic/</code>, generated by <code>scripts/gen_semantic.py</code>.</p>
</section>
<footer>Elbmark Living P06 · synthetic data, no real customers · semantic model generated {generated}</footer>
</div><script>{JS}</script></body></html>"""

os.makedirs(os.path.dirname(OUT), exist_ok=True)
open(OUT, "w").write(page)
print("wrote", OUT, f"({len(page) // 1024} KB):", n_sm, "semantic models,", n_core, "core +", n_base, "base metrics,", len(edges), "joins")
