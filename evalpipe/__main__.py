# SPDX-License-Identifier: Apache-2.0
"""CLI: python -m evalpipe <run|report|backflow|gate|rotate|calibrate|drift> ..."""
from __future__ import annotations
import argparse
import datetime as dt
import json
import sys
from pathlib import Path
from .spec import load_suite
from .adapters import OracleAdapter, MutantAdapter, LLMPatchAdapter, CLIAdapter
from .runner import run_suite
from .report import write_all
from .backflow import write_badcases, route
from .gate import compare
from . import m2


def _adapter(spec: str):
    if spec == "oracle":
        return OracleAdapter()
    if spec.startswith("mutant:"):
        return MutantAdapter(spec.split(":", 1)[1])
    if spec == "llm":
        a = LLMPatchAdapter()
        if not a.available():
            sys.exit("llm 适配器需配置 EVAL_LLM_BASE_URL / EVAL_LLM_API_KEY")
        return a
    if spec.startswith("cli:"):
        return CLIAdapter(json.loads(spec[4:]), name="cli")
    sys.exit(f"unknown adapter: {spec}")


def _history(runs_dir: Path) -> list[dict]:
    out = []
    for f in sorted(runs_dir.glob("*/report.json")):
        try:
            out.append(json.loads(f.read_text(encoding="utf-8")))
        except json.JSONDecodeError:
            pass
    return sorted(out, key=lambda r: r["ts"])


def main():
    ap = argparse.ArgumentParser(prog="evalpipe")
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run"); r.add_argument("suite"); r.add_argument("--adapter", default="oracle")
    r.add_argument("--out", default=None); r.add_argument("--split", default=None)
    r.add_argument("--part", default="dev"); r.add_argument("--docker", action="store_true")
    r.add_argument("--judge", action="store_true")
    rp = sub.add_parser("report"); rp.add_argument("run_json"); rp.add_argument("--out", default=None)
    bf = sub.add_parser("backflow"); bf.add_argument("run_json"); bf.add_argument("--out", default=None)
    g = sub.add_parser("gate"); g.add_argument("run_json"); g.add_argument("--baseline", required=True)
    g.add_argument("--eps", type=float, default=0.02)
    ro = sub.add_parser("rotate"); ro.add_argument("suite"); ro.add_argument("--seed", type=int, default=42)
    ro.add_argument("--frac", type=float, default=0.3); ro.add_argument("--out", default="split.json")
    ca = sub.add_parser("calibrate"); ca.add_argument("run_json"); ca.add_argument("--out", default="calibration.csv")
    ca.add_argument("--labels", default=None)
    dr = sub.add_parser("drift"); dr.add_argument("a"); dr.add_argument("b")
    sk = sub.add_parser("skill-eval")
    sk.add_argument("--suite", default="suites/skills_mini.yaml")
    sk.add_argument("--skills-root", default=None)
    sk.add_argument("--agent-model", default=None)
    sk.add_argument("--judge-model", default=None)
    sk.add_argument("--offline", action="store_true")
    sk.add_argument("--canary-fail", action="store_true")
    sk.add_argument("--out", default=None)
    cr = sub.add_parser("crossreview")
    cr.add_argument("--mode", choices=["spec", "diff"], default="spec")
    cr.add_argument("--spec", nargs="+", required=True)
    cr.add_argument("--boundaries", default="AGENTS.md")
    cr.add_argument("--diff", default=None)
    cr.add_argument("--author", default="qwen-max")
    cr.add_argument("--reviewer", nargs="*", default=None)
    cr.add_argument("--offline", action="store_true")
    cr.add_argument("--canary-blocker", action="store_true")
    cr.add_argument("--out", default=None)
    hg = sub.add_parser("heng"); hg.add_argument("--heng-root", default=None)
    hg.add_argument("--adapter", default="baseline")
    hg.add_argument("--out", default="runs/heng_baseline")
    hg.add_argument("--feed-evolution", action="store_true")
    wh = sub.add_parser("watch-heng"); wh.add_argument("--heng-root", default=None)
    wh.add_argument("--interval", type=int, default=3600)
    wh.add_argument("--baseline", default="baselines/heng_erp_baseline.json")
    args = ap.parse_args()

    if args.cmd == "run":
        tasks = load_suite(args.suite)
        part = None
        if args.split:
            split = json.loads(Path(args.split).read_text(encoding="utf-8"))
            tasks = m2.filter_tasks(tasks, split, args.part)
            part = args.part
        out = Path(args.out or f"runs/{args.adapter.replace(':', '_')}")
        judge = m2.LLMJudge() if args.judge else None
        run = run_suite(tasks, _adapter(args.adapter), out, judge=judge,
                        use_docker=args.docker, split_part=part)
        write_all(run, out, _history(out.parent))
        write_badcases(run, out / "badcases.jsonl")
        if run.get("circuit_breaker", {}).get("tripped"):
            print("COST CIRCUIT BREAKER TRIPPED:", json.dumps(run["circuit_breaker"], ensure_ascii=False))
        m = run["metrics"]
        print(f"run {run['run_id']}  adapter={run['adapter']}  tasks={m['total']}  "
              f"pass={m['pass_rate']:.1%}  unit={m['unit_test_pass_rate']:.1%}  "
              f"probes={m['probes_verified']}/{m['probes_total']}")
        print(f"report: {out/'report.md'}  dashboard: {out/'dashboard.html'}")
    elif args.cmd == "report":
        run = json.loads(Path(args.run_json).read_text(encoding="utf-8"))
        out = Path(args.out or Path(args.run_json).parent)
        write_all(run, out, _history(out.parent))
        print(f"dashboard: {out/'dashboard.html'}")
    elif args.cmd == "backflow":
        run = json.loads(Path(args.run_json).read_text(encoding="utf-8"))
        out = Path(args.out or Path(args.run_json).parent / "backflow")
        counts = route(run, out)
        print("backflow routed:", counts, "->", out)
    elif args.cmd == "gate":
        run = json.loads(Path(args.run_json).read_text(encoding="utf-8"))
        base = json.loads(Path(args.baseline).read_text(encoding="utf-8"))
        res = compare(run, base, args.eps)
        print(json.dumps(res, ensure_ascii=False, indent=2))
        sys.exit(0 if res["ok"] else 1)
    elif args.cmd == "rotate":
        tasks = load_suite(args.suite)
        split = m2.rotate_holdout([t.id for t in tasks], args.seed, args.frac)
        Path(args.out).write_text(json.dumps(split, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"split: dev={len(split['dev'])} holdout={len(split['holdout'])} -> {args.out}")
    elif args.cmd == "calibrate":
        if args.labels:
            print(json.dumps(m2.agreement(Path(args.labels)), ensure_ascii=False))
        else:
            run = json.loads(Path(args.run_json).read_text(encoding="utf-8"))
            n = m2.calibration_sheet(run, Path(args.out))
            print(f"calibration sheet: {n} rows -> {args.out}（人工填写 human_cls 后用 --labels 计算一致性）")
    elif args.cmd == "heng":
        from .heng_bridge import (HengBaselineAdapter, HengMutantAdapter,
                                  run_heng_suite, feed_evolution, DEFAULT_HENG_ROOT)
        hroot = args.heng_root or DEFAULT_HENG_ROOT
        adapter = (HengBaselineAdapter(hroot) if args.adapter == "baseline"
                   else HengMutantAdapter(args.adapter.split(":", 1)[1], hroot))
        out = Path(args.out)
        run = run_heng_suite(hroot, adapter, out)
        write_all(run, out, _history(out.parent))
        write_badcases(run, out / "badcases.jsonl")
        if run.get("circuit_breaker", {}).get("tripped"):
            print("COST CIRCUIT BREAKER TRIPPED:", json.dumps(run["circuit_breaker"], ensure_ascii=False))
        m = run["metrics"]
        print(f"heng run {run['run_id']} adapter={run['adapter']} tasks={m['total']} "
              f"pass={m['pass_rate']:.1%} attribution={m['attribution_distribution']}")
        if args.feed_evolution:
            n = feed_evolution(run, hroot)
            print(f"fed {n} badcases into HengERP evolution case pool")
        print(f"dashboard: {out / 'dashboard.html'}")
    elif args.cmd == "watch-heng":
        import time
        from .heng_bridge import HengBaselineAdapter, run_heng_suite, feed_evolution, DEFAULT_HENG_ROOT
        from .gate import compare as gate_compare
        from .m2 import drift
        hroot = args.heng_root or DEFAULT_HENG_ROOT
        base = json.loads(Path(args.baseline).read_text(encoding="utf-8"))
        prev = None
        while True:
            out = Path(f"runs/auto/{dt.datetime.now():%Y%m%d_%H%M%S}")
            run = run_heng_suite(hroot, HengBaselineAdapter(hroot), out)
            write_all(run, out, _history(out.parent))
            g = gate_compare(run, base)
            fed = feed_evolution(run, hroot)
            d = drift(prev, run) if prev else None
            print(f"[{run['ts']}] pass={run['metrics']['pass_rate']:.1%} gate_ok={g['ok']} "
                  f"fed={fed}" + (f" drift_flag={d['flag']}" if d else ""))
            if not g["ok"]:
                print("GATE VIOLATIONS:", g["violations"])
            prev = run
            time.sleep(args.interval)
    elif args.cmd == "skill-eval":
        from . import skills as skm
        cases = skm.load_skill_suite(Path(args.suite),
                                     Path(args.skills_root) if args.skills_root else None)
        if args.offline:
            agent = skm.MockSkillAgent()
            judge = skm.MockSkillJudge(["sk_xhs_happy"] if args.canary_fail else [])
            af = "mock"
        else:
            if not args.agent_model or not args.judge_model:
                sys.exit("skill-eval real mode needs --agent-model and --judge-model (different families)")
            agent = skm.LLMSkillAgent(args.agent_model)
            judge = skm.LLMSkillJudge(args.judge_model)
            af = args.agent_model
            if not agent.available() or not judge.available():
                sys.exit("skill-eval real mode needs EVAL_LLM_* / JUDGE_LLM_* env")
        run = skm.run_skill_suite(cases, agent, judge, agent_family=af)
        out = Path(args.out) if args.out else None
        if out:
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(json.dumps(run, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"[skill-eval] n={run['metrics']['n']} pass_rate={run['metrics']['pass_rate']} judge={run['judge']}")
        for r in run["results"]:
            if not r["pass"]:
                print("  FAIL", r["name"], r["fails"])
        sys.exit(0 if run["metrics"]["pass_rate"] >= 0.8 else 1)
    elif args.cmd == "crossreview":
        from . import crossreview as crm
        specs = {Path(x).name: Path(x).read_text(encoding="utf-8") for x in args.spec}
        bpath = Path(args.boundaries)
        boundaries = bpath.read_text(encoding="utf-8") if bpath.exists() else ""
        if args.offline:
            script = [{"clause": "R4", "severity": "blocker",
                       "claim": "canary: money action lacks deterministic fallback"}] if args.canary_blocker else []
            reviewers = [crm.MockReviewer("deepseek-chat", script), crm.MockReviewer("gpt-4o")]
        else:
            reviewers = [crm.LLMReviewer(m) for m in (args.reviewer or [])]
            missing = [r.name for r in reviewers if not r.available()]
            if missing or not reviewers:
                sys.exit(f"crossreview needs --reviewer models with REVIEW_LLM_* env (missing: {missing})")
        payload = (crm.spec_payload(specs, boundaries) if args.mode == "spec"
                   else crm.diff_payload(Path(args.diff).read_text(encoding="utf-8"), specs, boundaries))
        report = crm.run_review(payload, args.author, reviewers)
        out = Path(args.out) if args.out else None
        if out:
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
        print(json.dumps(report["gate"], ensure_ascii=False))
        for rv in report["reviews"]:
            print(f"  {rv['reviewer']} ({rv['family']}): {rv['verdict']} objections={len(rv['objections'])}")
        sys.exit(0 if report["gate"]["ok"] else 1)
    elif args.cmd == "drift":
        a = json.loads(Path(args.a).read_text(encoding="utf-8"))
        b = json.loads(Path(args.b).read_text(encoding="utf-8"))
        print(json.dumps(m2.drift(a, b), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
