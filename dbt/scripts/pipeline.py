"""Metadata-driven pipeline runner. Every environment and job is defined in pipeline.yml; nothing here is job-specific.

Run from dbt/:
    python scripts/pipeline.py list                                   # environments and jobs
    python scripts/pipeline.py run build                              # dev: full build into dbt_<user>_*
    python scripts/pipeline.py run layer --layer marts                # dev: one layer
    python scripts/pipeline.py run ci --env ci --state prod-state     # CI: slim build of changed models
    python scripts/pipeline.py run deploy --env prod --allow-prod     # prod (normally only GitHub Actions)
    python scripts/pipeline.py run deploy --env prod --dry-run        # print the commands only
    python scripts/pipeline.py check                                  # validate pipeline.yml against the project

Each run writes target/pipeline_run.json (per-step status, timings, dbt result counts) and, in GitHub Actions,
a job summary.
"""
import argparse, json, os, re, shlex, shutil, subprocess, sys, time
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent          # dbt/
PIPELINE = ROOT / "pipeline.yml"
GENERATED_CHECKS = [["scripts/gen_staging.py", "check"], ["scripts/gen_semantic.py", "check"]]


def load(path): return yaml.safe_load(open(path))


def dbt_executable():
    """dbt installed next to this Python wins over whatever `dbt` is first on PATH (pins from requirements.txt)."""
    local = Path(sys.executable).parent / "dbt"
    return str(local) if local.exists() else (shutil.which("dbt") or "dbt")


def in_ci(): return os.environ.get("GITHUB_ACTIONS") == "true"


def result_counts():
    f = ROOT / "target" / "run_results.json"
    if not f.exists(): return {}
    counts = {}
    for r in json.load(open(f)).get("results", []):
        counts[r["status"]] = counts.get(r["status"], 0) + 1
    return counts


def run_job(cfg, args):
    job = cfg["jobs"].get(args.job) or sys.exit(f"unknown job '{args.job}'. Jobs: {', '.join(cfg['jobs'])}")
    env_name = args.env or job["environments"][0]
    if env_name not in job["environments"]:
        sys.exit(f"job '{args.job}' runs in {job['environments']}, not '{env_name}'")
    env = cfg["environments"][env_name]

    child_env = dict(os.environ)
    if env.get("protected"):
        if not (in_ci() or args.allow_prod):
            sys.exit(f"'{env_name}' is protected: it is deployed by GitHub Actions. Add --allow-prod for a manual run.")
        child_env["DBT_PROD_DEPLOY"] = "true"   # the only way past the check_environment() guard in dbt
    if "{layer}" in json.dumps(job["steps"]) and args.layer not in cfg["layers"]:
        sys.exit(f"job '{args.job}' needs --layer, one of {cfg['layers']}")

    dbt = dbt_executable()
    fmt = {"layer": args.layer or "", "state": args.state or ""}

    def sub(text):   # only the known placeholders; other braces (e.g. --args '{dry_run: false}') stay as written
        for k, v in fmt.items(): text = text.replace("{" + k + "}", v)
        return text
    steps_out, ok = [], True
    print(f"== job {args.job} | env {env_name} (target {env['target']}, dataset {env['dataset']}) | {dbt}")
    try:
        for step in job["steps"]:
            name = sub(step["name"])
            if "check" in step:
                cmds = [[sys.executable, *c] for c in GENERATED_CHECKS]
            elif "script" in step:
                cmds = [[sys.executable, *shlex.split(sub(step["script"]))]]
            else:
                command = step["dbt"]
                if step.get("requires_state") and not (args.state and (Path(args.state) / "manifest.json").exists()):
                    print(f"-- {name}: no prod manifest in --state, using fallback")
                    command = step["fallback"]
                cmds = [[dbt, *shlex.split(sub(command)), "--target", env["target"]]]
            t0 = time.time()
            for cmd in cmds:
                print(f"-- {name}: {' '.join(shlex.quote(c) for c in cmd)}", flush=True)
                if args.dry_run: continue
                rc = subprocess.run(cmd, cwd=ROOT, env=child_env).returncode
                if rc != 0:
                    ok = False; break
            rec = {"step": name, "ok": ok, "seconds": round(time.time() - t0, 1)}
            if "dbt" in step and not args.dry_run: rec["results"] = result_counts()
            steps_out.append(rec)
            if not ok:
                print(f"!! step '{name}' failed; later steps skipped"); break
    finally:
        if env.get("drop_after_run") and not args.dry_run and not args.keep:
            print("-- cleanup: drop this run's datasets")
            subprocess.run([dbt, "run-operation", "drop_environment_datasets", "--target", env["target"]], cwd=ROOT, env=child_env)

    summary = {"job": args.job, "environment": env_name, "target": env["target"], "ok": ok,
               "dry_run": args.dry_run, "steps": steps_out}
    (ROOT / "target").mkdir(exist_ok=True)
    (ROOT / "target" / "pipeline_run.json").write_text(json.dumps(summary, indent=2))
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        lines = [f"### {args.job} on {env_name}: {'passed' if ok else 'FAILED'}", "", "| Step | Status | Seconds | dbt results |", "|---|---|---|---|"]
        lines += [f"| {s['step']} | {'ok' if s['ok'] else 'failed'} | {s['seconds']} | {s.get('results', '')} |" for s in steps_out]
        open(os.environ["GITHUB_STEP_SUMMARY"], "a").write("\n".join(lines) + "\n")
    print(f"== {'passed' if ok else 'FAILED'}: " + "; ".join(f"{s['step']} {s.get('results', 'ok' if s['ok'] else 'failed')}" for s in steps_out))
    return 0 if ok else 1


def check(cfg):
    """Validates pipeline.yml against the rest of the project, so metadata cannot silently drift."""
    errors = []
    project = load(ROOT / "dbt_project.yml")
    selectors = {s["name"] for s in load(ROOT / "selectors.yml")["selectors"]}
    ci_profile = load(ROOT / "ci" / "profiles.yml")[project["profile"]]["outputs"]
    example = load(ROOT / "profiles.yml.example")[project["profile"]]["outputs"]

    if cfg["project"] != project["name"]: errors.append(f"project {cfg['project']} != dbt_project name {project['name']}")
    prod_ds = project["vars"]["prod_dataset"]
    prods = [n for n, e in cfg["environments"].items() if e.get("protected")]
    if len(prods) != 1: errors.append(f"exactly one protected (prod) environment expected, found {prods}")
    for n, e in cfg["environments"].items():
        if e.get("default_job") not in cfg["jobs"]: errors.append(f"environment {n}: default_job {e.get('default_job')} is not a job")
        if e.get("protected"):
            if e["dataset"] != prod_ds: errors.append(f"environment {n}: dataset {e['dataset']} != dbt_project var prod_dataset {prod_ds}")
        elif not e["dataset"].startswith("dbt_"): errors.append(f"environment {n}: non-prod dataset must start with dbt_")
        if e["target"] in ci_profile and e["target"] != "ci" and ci_profile[e["target"]]["dataset"] != e["dataset"]:
            errors.append(f"ci/profiles.yml {e['target']} dataset differs from pipeline.yml")
        if e["target"] in example and e.get("protected") and example[e["target"]]["dataset"] != e["dataset"]:
            errors.append(f"profiles.yml.example {e['target']} dataset differs from pipeline.yml")
    for layer in cfg["layers"]:
        if layer not in selectors: errors.append(f"layer {layer} has no selector in selectors.yml")
        if layer not in project["models"][project["name"]]: errors.append(f"layer {layer} has no folder config in dbt_project.yml")
    for jn, job in cfg["jobs"].items():
        for en in job["environments"]:
            if en not in cfg["environments"]: errors.append(f"job {jn}: unknown environment {en}")
        for step in job["steps"]:
            for cmd in [step.get("dbt", ""), step.get("fallback", "")]:
                for sel in re.findall(r"--selector\s+(\S+)", cmd):
                    if sel != "{layer}" and sel not in selectors: errors.append(f"job {jn}: selector {sel} not in selectors.yml")
            if step.get("requires_state") and "fallback" not in step: errors.append(f"job {jn}: requires_state step needs a fallback")
            if "script" in step and not (ROOT / shlex.split(step["script"])[0]).exists():
                errors.append(f"job {jn}: script {step['script']} not found")
            if sum(k in step for k in ("check", "script", "dbt")) != 1: errors.append(f"job {jn}: step '{step.get('name')}' needs exactly one of check/script/dbt")
        if job.get("schedule"):
            crons = []
            for wf in (ROOT.parent / ".github" / "workflows").glob("*.yml"):
                text = open(wf).read()
                if f"--env" in text and f"run {jn}" in text:
                    crons += re.findall(r"cron:\s*\"([^\"]+)\"", text)
            if job["schedule"] not in crons: errors.append(f"job {jn}: schedule '{job['schedule']}' not found in the workflow that runs it (found {crons})")
    for e in errors: print("ERROR:", e)
    print(f"pipeline.yml: {len(cfg['environments'])} environments, {len(cfg['jobs'])} jobs, {len(errors)} errors")
    return 1 if errors else 0


def list_all(cfg):
    for n, e in cfg["environments"].items():
        print(f"env {n:5} target={e['target']:5} dataset={e['dataset']:20} {e['who']}")
    for n, j in cfg["jobs"].items():
        print(f"job {n:7} envs={','.join(j['environments']):9} {j['description'].split('. ')[0].rstrip('.')}." + (f" Schedule {j['schedule']}." if j.get("schedule") else ""))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("list"); sub.add_parser("check")
    r = sub.add_parser("run")
    r.add_argument("job")
    r.add_argument("--env")
    r.add_argument("--layer")
    r.add_argument("--state", help="directory with the prod manifest.json (slim CI)")
    r.add_argument("--allow-prod", action="store_true", help="permit a manual run of a protected environment")
    r.add_argument("--keep", action="store_true", help="do not drop datasets of drop_after_run environments")
    r.add_argument("--dry-run", action="store_true")
    a = p.parse_args()
    cfg = load(PIPELINE)
    sys.exit({"list": lambda: list_all(cfg) or 0, "check": lambda: check(cfg), "run": lambda: run_job(cfg, a)}[a.cmd]())


if __name__ == "__main__":
    main()
