# SPDX-License-Identifier: Apache-2.0
"""Cross-review independence + artifact-only + gate regressions."""
import pytest

from evalpipe import crossreview as cr


def test_same_family_author_reviewer_fails():
    ind = cr.independence("qwen-max", [cr.MockReviewer("qwen-plus")])
    assert not ind["ok"] and ind["violations"]


def test_reviewers_must_span_families():
    ind = cr.independence("qwen-max", [cr.MockReviewer("deepseek-chat"), cr.MockReviewer("deepseek-v3")])
    assert not ind["ok"]


def test_independent_pass():
    ind = cr.independence("qwen-max", [cr.MockReviewer("deepseek-chat"), cr.MockReviewer("gpt-4o")])
    assert ind["ok"]


def test_blocker_fails_gate():
    payload = cr.spec_payload({"tech.md": "..."}, "boundaries")
    reviewers = [cr.MockReviewer("deepseek-chat", [
        {"clause": "R4", "severity": "blocker", "claim": "money without fallback"}]),
        cr.MockReviewer("gpt-4o")]
    rep = cr.run_review(payload, "qwen-max", reviewers)
    assert not rep["gate"]["ok"] and rep["gate"]["blockers"]


def test_clean_passes_and_spec_payload_has_no_code():
    payload = cr.spec_payload({"tech.md": "design"}, "boundaries")
    rep = cr.run_review(payload, "qwen-max", [cr.MockReviewer("deepseek-chat"), cr.MockReviewer("gpt-4o")])
    assert rep["gate"]["ok"]
    for rv in rep["reviews"]:
        assert rv["received_keys"] == ["boundaries", "checklist", "specs", "stage"]


def test_diff_payload_carries_diff_not_reasoning():
    payload = cr.diff_payload("diff --git ...", {"tech.md": "design"}, "b")
    assert "diff" in payload and "author_reasoning" not in payload
