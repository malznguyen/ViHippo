import hashlib
import json

import pytest

from scripts.plan_reviewed_budget import observed, project
from scripts.prelabel_retrieval import validate_budget_plan


def test_pilot_projection_counts_reasoning_only_in_completion_and_allows_bounded_run(tmp_path):
    row = {"prompt_tokens": 1000, "completion_tokens": 100, "reasoning_tokens": 40, "cache_hit": False}
    sample = tmp_path / "pilot.jsonl"
    sample.write_text("".join(json.dumps(row) + "\n" for _ in range(20)), encoding="utf-8")
    measured = observed(sample)
    assert measured["reasoning_total"] == 800
    result = project(measured, measured, measured, .2, .01, .3, .1)
    assert result["group_usd"]["v2"] == pytest.approx(272 * (1000 + 6 * 100) / 1_000_000 + .01)
    assert result["allowed"]
    assert not project(measured, measured, measured, .2, .01, .3, 8)["allowed"]


def test_budget_plan_rejects_changed_dataset_or_pilot(tmp_path):
    dataset = tmp_path / "dataset.jsonl"
    dataset.write_text("dataset", encoding="utf-8")
    sources = [tmp_path / f"pilot{i}" for i in range(4)]
    for source in sources:
        source.write_text("usage", encoding="utf-8")
    plan = {"dataset_sha256": hashlib.sha256(dataset.read_bytes()).hexdigest(),
            "source_sha256": {str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in sources},
            "group_usd": {"v2": 1.0}, "total_usd": 1.0, "allowed": True}
    path = tmp_path / "plan.json"
    path.write_text(json.dumps(plan), encoding="utf-8")
    assert validate_budget_plan(path, dataset, "v2")["allowed"]
    sources[0].write_text("changed", encoding="utf-8")
    with pytest.raises(ValueError, match="pilot usage changed"):
        validate_budget_plan(path, dataset, "v2")
