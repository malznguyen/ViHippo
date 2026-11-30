"""Chạy đầu-cuối trên kho demo (19 văn bản hư cấu), không cần mạng hay LLM."""
import json

from vihippo import config as C
from vihippo.corpus import load_corpus
from vihippo.eval import runner
from vihippo.eval.dataset import load_questions, unknown_gold

QUESTIONS = C.DATA_DIR / "demo" / "questions.jsonl"


def corpus():
    return load_corpus(C.DEMO_CORPUS_DIR, reference_date=C.REFERENCE_DATE)


def test_demo_gold_pids_exist_in_corpus():
    assert unknown_gold(load_questions(QUESTIONS), set(corpus().passages)) == {}


def test_runner_bm25_end_to_end(tmp_path):
    code = runner.main(["--questions", str(QUESTIONS), "--corpus", str(C.DEMO_CORPUS_DIR),
                        "--methods", "bm25", "--out", str(tmp_path)])
    assert code == 0
    summary = json.loads((tmp_path / "summary.json").read_text(encoding="utf-8"))["summary"]
    assert summary["bm25"]["all"]["n"] == 3
    assert set(summary["bm25"]["all"]) >= {"recall@5", "ndcg@10", "mrr"}
    rows = [json.loads(line) for line in (tmp_path / "ranks.jsonl").read_text(encoding="utf-8").splitlines()]
    ielts = next(r for r in rows if r["id"] == "demo_q3_singlehop")
    assert ielts["gold_ranks"]["12/HD-ĐHABC#M2"] is not None
