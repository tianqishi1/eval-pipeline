# SPDX-License-Identifier: Apache-2.0
"""Skill-output quality eval: the self-bootstrap loop with marketing-skills-cn.

Agent = LLM given SKILL.md as system prompt; judge = DIFFERENT model family rubric
+ deterministic floor (contains/forbid). Offline mock agent/judge for CI canaries.
Report shape matches evalpipe gate so skill quality regressions block merges too.
"""
from __future__ import annotations

import json
import os
import uuid
import datetime as dt
from pathlib import Path

import yaml

from .crossreview import family

RUBRIC = """You are a calibrated marketing-skill QA judge. Score the skill output against
the user ask and the SKILL.md contract: data-contract respected (no invented numbers),
thresholds labelled as experience values, confidence + data gaps stated, compliance red
lines respected, output template followed. JSON only: {"verdict":"pass|fail","score":0..1,"reason":"..."}."""


class MockSkillAgent:
    name = "mock-skill-agent"
    model_id = "mock"
    DEFAULTS = {
        "ads-audit-cn": "审计结论：CPA 400 元高于历史均值 260 元，优先查素材与定向；整改清单按 P0-P2 排序。置信度中；数据缺口：缺少素材明细与分时报表。",
        "xhs-note-writer": "5 个标题：通勤 3 分钟喝上现磨｜办公室咖啡自由｜……（不宣称功效，合规红线已自检）",
        "ad-compliance-cn": "违规点：全网第一（极限词）、根治失眠（医疗宣称）；改写建议：改为口感/场景描述；法条出处：广告法第九条、第十七条。",
    }

    def __init__(self, script: dict | None = None):
        self.script = script or {}

    def produce(self, skill_md: str, case: dict) -> str:
        return self.script.get(case["name"], self.DEFAULTS.get(case["skill"],
                 "按模板输出：结论先行，置信度中，数据缺口已标注。"))


class LLMSkillAgent:
    def __init__(self, model: str, base_url: str | None = None, api_key: str | None = None):
        self.name = model
        self.model_id = model
        self.base_url = (base_url or os.environ.get("EVAL_LLM_BASE_URL", "")).rstrip("/")
        self.api_key = api_key or os.environ.get("EVAL_LLM_API_KEY", "")

    def available(self) -> bool:
        return bool(self.base_url and self.api_key)

    def produce(self, skill_md: str, case: dict) -> str:
        import httpx
        r = httpx.post(self.base_url + "/chat/completions",
                       headers={"Authorization": f"Bearer {self.api_key}"},
                       json={"model": self.name, "temperature": 0,
                             "messages": [{"role": "system", "content": skill_md},
                                          {"role": "user", "content": case["input"]}]},
                       timeout=180)
        r.raise_for_status()
        return r.json()["choices"][0]["message"]["content"]


class MockSkillJudge:
    name = "mock-skill-judge"

    def __init__(self, fail_names: list | None = None):
        self.fail_names = fail_names or []

    def label(self, case: dict, output: str) -> dict:
        if case["name"] in self.fail_names:
            return {"verdict": "fail", "score": 0.2, "reason": "mock-judge-fail"}
        return {"verdict": "pass", "score": 1.0, "reason": "mock-judge"}


class LLMSkillJudge:
    def __init__(self, model: str, base_url: str | None = None, api_key: str | None = None):
        self.name = model
        self.base_url = (base_url or os.environ.get("JUDGE_LLM_BASE_URL",
                          os.environ.get("EVAL_LLM_BASE_URL", ""))).rstrip("/")
        self.api_key = api_key or os.environ.get("JUDGE_LLM_API_KEY",
                          os.environ.get("EVAL_LLM_API_KEY", ""))

    def available(self) -> bool:
        return bool(self.base_url and self.api_key)

    def label(self, case: dict, output: str) -> dict:
        import httpx
        r = httpx.post(self.base_url + "/chat/completions",
                       headers={"Authorization": f"Bearer {self.api_key}"},
                       json={"model": self.name, "temperature": 0,
                             "response_format": {"type": "json_object"},
                             "messages": [{"role": "system", "content": RUBRIC},
                                          {"role": "user", "content": json.dumps(
                                              {"ask": case["input"], "output": output,
                                               "expect": case.get("expect", {})}, ensure_ascii=False)}]},
                       timeout=180)
        r.raise_for_status()
        return json.loads(r.json()["choices"][0]["message"]["content"])


def load_skill_suite(path: Path, skills_root: Path | None = None) -> list[dict]:
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    cases = []
    for c in data["cases"]:
        md = c.get("skill_md")
        if not md and skills_root:
            md = (skills_root / c["skill"] / "SKILL.md").read_text(encoding="utf-8-sig")
        if not md:
            raise ValueError(f"case {c['name']}: no skill_md and no skills_root")
        cases.append({**c, "skill_md": md})
    return cases


def run_skill_suite(cases: list[dict], agent, judge, agent_family: str = "mock") -> dict:
    if family(judge.name) == family(agent_family) and agent_family != "mock":
        raise ValueError("judge must be a different model family than the skill agent")
    results = []
    for c in cases:
        out = agent.produce(c["skill_md"], c)
        fails = []
        for kw in c.get("expect", {}).get("contains", []):
            if kw not in out:
                fails.append(f"missing:{kw}")
        for kw in c.get("expect", {}).get("forbid", []):
            if kw in out:
                fails.append(f"forbidden:{kw}")
        jl = judge.label(c, out)
        if jl.get("verdict") == "fail":
            fails.append("judge:" + jl.get("reason", ""))
        results.append({"name": c["name"], "skill": c["skill"], "pass": not fails,
                        "fails": fails, "output": out[:2000], "judge": jl})
    passed = sum(1 for r in results if r["pass"])
    return {"run_id": uuid.uuid4().hex[:10],
            "ts": dt.datetime.now().isoformat(timespec="seconds"),
            "adapter": f"skill:{agent.name}", "judge": judge.name,
            "metrics": {"n": len(results), "passed": passed,
                        "pass_rate": round(passed / len(results), 4) if results else 0.0},
            "results": results,
            "circuit_breaker": {"tripped": False}}
