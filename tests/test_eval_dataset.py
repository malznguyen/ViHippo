import json

import pytest

from vihippo.eval.dataset import parse_question
from vihippo.eval.runner import evaluate, main, to_markdown


def row(**changes):
    return {"id": "q", "question": "x", "source": "graph", "answers": [], "gold_pids": [],
               "qtype": "unanswerable", "split": "dev", **changes}


def test_empty_answers_and_split_validation():
    assert parse_question(row()).split == "dev"
    with pytest.raises(ValueError):
        parse_question(row(qtype="fact"))
    with pytest.raises(ValueError):
        parse_question(row(split="train"))


def test_summary_excludes_unanswerable_and_groups():
    class Fixed:
        def retrieve(self, question, depth):
            return [("p", 1)]

    questions = [parse_question(row()), parse_question(row(id="a", answers=["a"], gold_pids=["p"],
                                                         qtype="fact", hops=2))]
    rows, summary = evaluate(questions, {"fixed": Fixed()})
    assert rows[0]["scores"] is None
    assert summary["fixed"]["all"] == {"recall@5": 1, "ndcg@10": 1, "mrr": 1,
                                       "n": 1, "n_unanswerable": 1}
    markdown = to_markdown(summary)
    assert "qtype: unanswerable" in markdown
    assert "hops: 2" in markdown
    assert "—" in markdown


def test_runner_filters_split(tmp_path, monkeypatch):
    monkeypatch.setattr("vihippo.eval.runner.C.load_env", lambda: None)
    path = tmp_path / "questions.jsonl"
    path.write_text("\n".join(json.dumps(row(id=split, split=split)) for split in ("dev", "test")),
                    encoding="utf-8")
    out = tmp_path / "out"
    assert main(["--questions", str(path), "--split", "dev", "--out", str(out)]) == 0
    result = json.loads((out / "summary.json").read_text(encoding="utf-8"))
    assert result["meta"]["n_questions"] == 1
    assert result["summary"]["bm25"]["all"]["n_unanswerable"] == 1
