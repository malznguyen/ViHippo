import hashlib
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from scripts.lock_dev_config import rewrite_defaults
from scripts.rank_tuned_test import tuned_metadata, validate_lock
from scripts.tune_dev import grid_search
from vihippo import config


def test_grid_scores_only_dev_and_restores_defaults():
    original = (config.RRF_WEIGHT_DENSE, config.VALIDITY_MODE, config.DOC_SEED_WEIGHT)
    questions = [SimpleNamespace(id="dev1", split="dev", question="dev", gold_pids=["gold"]),
                 SimpleNamespace(id="test1", split="test", question="NEVER", gold_pids=["gold"])]

    class Retriever:
        calls = 0

        def retrieve(self, question, k):
            assert question == "dev" and k == 20
            self.calls += 1
            return [("gold", 1.0)]

    retriever = Retriever()
    rows, best, best_ranks = grid_search(questions, retriever, expected_dev=1)
    assert len(rows) == 12 and retriever.calls == 12
    assert best["ndcg@10"] == 1 and best["recall@5"] == 1
    assert best_ranks[0]["id"] == "dev1"
    assert (config.RRF_WEIGHT_DENSE, config.VALIDITY_MODE, config.DOC_SEED_WEIGHT) == original


def test_test_ranking_requires_dev_lock_and_matching_dataset(tmp_path):
    dataset = tmp_path / "questions.jsonl"
    dataset.write_text("data", encoding="utf-8")
    tuning = {"split": "dev", "dataset_sha256": hashlib.sha256(dataset.read_bytes()).hexdigest(),
              "selected": {"rrf_weight_dense": .5, "validity_mode": "demote", "doc_seed_weight": 1.0}}
    assert validate_lock(dataset, tuning, (.5, "demote", 1.0)) == (.5, "demote", 1.0)
    tuning_path = tmp_path / "dev_tuning.json"
    tuning_path.write_text(json.dumps(tuning), encoding="utf-8")
    (tmp_path / "dev_selected_ranks.jsonl").write_text("ranks", encoding="utf-8")
    receipt = {"dataset_sha256": tuning["dataset_sha256"],
               "tuning_sha256": hashlib.sha256(tuning_path.read_bytes()).hexdigest(),
               "dev_ranks_sha256": hashlib.sha256((tmp_path / "dev_selected_ranks.jsonl").read_bytes()).hexdigest(),
               "config_sha256": hashlib.sha256(Path("vihippo/config.py").read_bytes()).hexdigest()}
    (tmp_path / "dev_lock.json").write_text(json.dumps(receipt), encoding="utf-8")
    assert validate_lock(dataset, tuning, (.5, "demote", 1.0), run=tmp_path) == (.5, "demote", 1.0)
    receipt["config_sha256"] = "stale"
    (tmp_path / "dev_lock.json").write_text(json.dumps(receipt), encoding="utf-8")
    with pytest.raises(ValueError, match="receipt"):
        validate_lock(dataset, tuning, (.5, "demote", 1.0), run=tmp_path)
    with pytest.raises(ValueError, match="lock selected"):
        validate_lock(dataset, tuning, (1.0, "demote", 1.0))
    dataset.write_text("changed", encoding="utf-8")
    with pytest.raises(ValueError, match="different dataset"):
        validate_lock(dataset, tuning, (.5, "demote", 1.0))


def test_lock_changes_only_the_three_requested_defaults():
    source = ('RRF_WEIGHT_DENSE = float(os.getenv("VIHIPPO_RRF_WEIGHT_DENSE", "1.0"))\n'
              'VALIDITY_MODE = os.getenv("VIHIPPO_VALIDITY_MODE", "demote")\n'
              'DOC_SEED_WEIGHT = float(os.getenv("VIHIPPO_DOC_SEED_WEIGHT", "1.0"))\n')
    selected = {"rrf_weight_dense": .5, "validity_mode": "penalty", "doc_seed_weight": .5}
    result = rewrite_defaults(source, selected)
    assert '"VIHIPPO_RRF_WEIGHT_DENSE", "0.5"' in result
    assert '"VIHIPPO_VALIDITY_MODE", "penalty"' in result
    with pytest.raises(ValueError, match="expected one default"):
        rewrite_defaults("missing", selected)


def test_tuned_metadata_survives_json_roundtrip():
    metadata = tuned_metadata({"dataset_sha256": "digest"}, (1.0, "penalty", 1.0))
    assert json.loads(json.dumps(metadata)) == metadata
