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


def test_runner_bm25_end_to_end(tmp_path, monkeypatch):
    monkeypatch.setattr(C, "load_env", lambda: None)
    code = runner.main(["--questions", str(QUESTIONS), "--corpus", str(C.DEMO_CORPUS_DIR),
                        "--methods", "bm25", "--out", str(tmp_path)])
    assert code == 0
    summary = json.loads((tmp_path / "summary.json").read_text(encoding="utf-8"))["summary"]
    assert summary["bm25"]["all"]["n"] == 6
    assert summary["bm25"]["all"]["n_unanswerable"] == 1
    assert set(summary["bm25"]["all"]) >= {"recall@5", "ndcg@10", "mrr"}
    rows = [json.loads(line) for line in (tmp_path / "ranks.jsonl").read_text(encoding="utf-8").splitlines()]
    ielts = next(r for r in rows if r["id"] == "demo_q3_singlehop")
    assert ielts["gold_ranks"]["12/HD-ĐHABC#M2"] is not None


def test_new_demo_questions_cover_refs_and_historical():
    from vihippo.normalize import find_doc_refs

    questions = {q.id: q for q in load_questions(QUESTIONS)}
    data = corpus()
    for qid, doc_id in (("demo_q4_doc_245", "245/QĐ-ĐHABC"), ("demo_q5_doc_100", "100/QĐ-ĐHABC")):
        assert questions[qid].split == "dev"
        assert doc_id in {ref.doc_id for ref in find_doc_refs(questions[qid].question, data)}
    refs = find_doc_refs(questions["demo_q5_doc_100"].question, data)
    regulation = next(ref for ref in refs if ref.doc_id == "Quy chế|Đào tạo trình độ thạc sĩ")
    assert (regulation.dieu, regulation.khoan) == (2, 1)
    assert next(ref for ref in refs if ref.doc_id == "100/QĐ-ĐHABC").dieu is None
    historical = questions["demo_q6_previous"]
    assert data.passages[historical.gold_pids[0]].status == "amended"
    no_answer = questions["demo_q7_unanswerable"]
    assert no_answer.qtype == "unanswerable" and no_answer.gold_pids == [] and no_answer.answers == []
