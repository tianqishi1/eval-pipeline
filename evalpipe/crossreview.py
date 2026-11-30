# SPDX-License-Identifier: Apache-2.0
"""Cross-review gate: G0 (spec: BRD/PRD/tech design, NO code) and G3 (diff vs spec).

Independence is enforced at two levels, not by tool brand:
1. model family: author family != every reviewer family; spec stage needs >=2 families;
2. artifact-only handoff: reviewers receive ONLY the artifacts + boundary file + checklist.
   Never the author's reasoning/chain-of-thought; never code at spec stage.
Every objection must cite a checklist clause and be falsifiable; blockers fail the gate.
"""
from __future__ import annotations

import json
import os
from dataclasses import dataclass, field

FAMILY_PREFIXES = [
    ("qwen", "qwen"), ("deepseek", "deepseek"), ("gpt", "openai"), ("o1", "openai"),
    ("o3", "openai"), ("o4", "openai"), ("claude", "anthropic"), ("glm", "glm"),
    ("kimi", "moonshot"), ("moonshot", "moonshot"), ("doubao", "bytedance"),
    ("ernie", "baidu"), ("gemini", "google"),
]


def family(model_id: str) -> str:
    m = (model_id or "").lower()
    for pre, fam in FAMILY_PREFIXES:
        if m.startswith(pre):
            return fam
    return m.split(":")[0] or "unknown"


SPEC_CHECKLIST = [
    "R1 每条 BRD/PRD 需求在技术方案中有对应设计条目（覆盖矩阵）",
    "R2 方案不违反仓库 AGENTS.md 硬约束与风险分层",
    "R3 关键假设显式列出且可证伪（数据/性能/合规）",
    "R4 资金/安全/隐私动作有确定性兜底，不依赖模型自觉",
    "R5 评测方案与验收标准先于实现定义（含失败归因类目）",
    "R6 回滚/降级/灰度路径存在",
]
DIFF_CHECKLIST = [
    "D1 diff 与技术方案逐条对应，无方案外行为",
    "D2 不违反 AGENTS.md 硬约束；边界变更必须标记 L2",
    "D3 行为变更带评测/测试用例（同提交）",
    "D4 无密钥/敏感数据/硬编码本机路径",
    "D5 幂等/并发/失败路径有考虑或显式声明不适用",
]


@dataclass
class Objection:
    clause: str
    severity: str  # blocker | major | minor
    claim: str
    evidence: str = ""


@dataclass
class Review:
    reviewer: str
    family: str
    verdict: str  # pass | object
    objections: list = field(default_factory=list)
    received_keys: list = field(default_factory=list)  # artifact-only audit trail


class MockReviewer:
    """Offline scripted reviewer for CI canaries and tests."""

    def __init__(self, name: str, script: list | None = None):
        self.name = name
        self.script = script or []

    def review(self, payload: dict) -> Review:
        objs = [Objection(**o) for o in self.script]
        return Review(self.name, family(self.name), "object" if objs else "pass",
                      objs, sorted(payload.keys()))


class LLMReviewer:
    def __init__(self, model: str, base_url: str | None = None, api_key: str | None = None):
        self.name = model
        self.base_url = (base_url or os.environ.get(
            "REVIEW_LLM_BASE_URL", os.environ.get("EVAL_LLM_BASE_URL", ""))).rstrip("/")
        self.api_key = api_key or os.environ.get(
            "REVIEW_LLM_API_KEY", os.environ.get("EVAL_LLM_API_KEY", ""))

    def available(self) -> bool:
        return bool(self.base_url and self.api_key)

    def review(self, payload: dict) -> Review:
        import httpx  # lazy: offline canaries/tests need no HTTP dep
        sys = ("You are an independent cross-reviewer. You receive ONLY artifacts, never the "
               'author reasoning. Reply JSON: {"verdict":"pass|object","objections":'
               '[{"clause","severity","claim","evidence"}]}. Every objection cites a checklist '
               "clause id and makes a falsifiable claim; no opinion-only objections.")
        r = httpx.post(self.base_url + "/chat/completions",
                       headers={"Authorization": f"Bearer {self.api_key}"},
                       json={"model": self.name, "temperature": 0,
                             "response_format": {"type": "json_object"},
                             "messages": [{"role": "system", "content": sys},
                                          {"role": "user", "content": json.dumps(payload, ensure_ascii=False)}]},
                       timeout=120)
        r.raise_for_status()
        obj = json.loads(r.json()["choices"][0]["message"]["content"])
        objs = [Objection(o.get("clause", ""), o.get("severity", "major"),
                          o.get("claim", ""), o.get("evidence", ""))
                for o in obj.get("objections", [])]
        return Review(self.name, family(self.name), obj.get("verdict", "object"),
                      objs, sorted(payload.keys()))


def independence(author: str, reviewers: list) -> dict:
    af = family(author)
    rs = [{"model": r.name, "family": family(r.name)} for r in reviewers]
    viol = [f"reviewer {r['model']} same family as author {author}"
            for r in rs if r["family"] == af]
    fams = [r["family"] for r in rs]
    if len(set(fams)) < len(fams):
        viol.append("reviewers share a family; spec stage needs >=2 independent families")
    return {"author_family": af, "reviewers": rs, "ok": not viol, "violations": viol}


def spec_payload(specs: dict, boundaries: str) -> dict:
    # artifact-only: no code, no author reasoning by construction
    return {"stage": "spec", "checklist": SPEC_CHECKLIST, "boundaries": boundaries, "specs": specs}


def diff_payload(diff: str, specs: dict, boundaries: str) -> dict:
    return {"stage": "diff", "checklist": DIFF_CHECKLIST, "boundaries": boundaries,
            "specs": specs, "diff": diff}


def run_review(payload: dict, author: str, reviewers: list) -> dict:
    ind = independence(author, reviewers)
    reviews = [r.review(payload) for r in reviewers]
    blockers = [o for rv in reviews for o in rv.objections if o.severity == "blocker"]
    return {"stage": payload["stage"],
            "gate": {"ok": ind["ok"] and not blockers,
                     "blockers": [o.__dict__ for o in blockers], "independence": ind},
            "reviews": [{"reviewer": rv.reviewer, "family": rv.family, "verdict": rv.verdict,
                         "received_keys": rv.received_keys,
                         "objections": [o.__dict__ for o in rv.objections]} for rv in reviews]}
