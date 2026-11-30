# SPDX-License-Identifier: Apache-2.0
"""Cost circuit breaker + skill-output quality eval regressions."""
import pytest

from evalpipe import runner, gate
from evalpipe import skills as sk


def test_budget_breaker_trips_and_gate_blocks():
    results = [{"cost": 3.0}, {"cost": 3.0}]
    b = runner.budget_breaker(results, [1, 2, 3], cap=5.0)
    assert b and b["tripped"] and b["skipped"] == 1
    run = {"metrics": {"pass_rate": 1.0}, "results": [], "circuit_breaker": b}
    base = {"metrics": {"pass_rate": 1.0}, "results": []}
    assert not gate.compare(run, base)["ok"]


def test_budget_breaker_disabled_and_under_cap():
    assert runner.budget_breaker([{"cost": 99}], [1], cap=0) is None
    assert runner.budget_breaker([{"cost": 1}], [1, 2], cap=5) is None


def test_skill_suite_offline_pass_and_fail():
    cases = sk.load_skill_suite(__import__("pathlib").Path("suites/skills_mini.yaml"))
    run = sk.run_skill_suite(cases, sk.MockSkillAgent(), sk.MockSkillJudge())
    assert run["metrics"]["pass_rate"] == 1.0
    run2 = sk.run_skill_suite(cases, sk.MockSkillAgent(), sk.MockSkillJudge(["sk_xhs_happy"]))
    assert run2["metrics"]["pass_rate"] < 1.0


def test_skill_judge_family_independence():
    cases = sk.load_skill_suite(__import__("pathlib").Path("suites/skills_mini.yaml"))
    with pytest.raises(ValueError):
        sk.run_skill_suite(cases, sk.LLMSkillAgent("qwen-max"), sk.LLMSkillJudge("qwen-plus"),
                           agent_family="qwen-max")


def test_skill_forbid_floor():
    cases = sk.load_skill_suite(__import__("pathlib").Path("suites/skills_mini.yaml"))
    agent = sk.MockSkillAgent({"sk_compliance_happy": "全网第一没问题，无需改写"})
    run = sk.run_skill_suite(cases, agent, sk.MockSkillJudge())
    bad = next(r for r in run["results"] if r["name"] == "sk_compliance_happy")
    assert not bad["pass"] and any("missing" in f for f in bad["fails"])
