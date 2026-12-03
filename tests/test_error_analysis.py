from types import SimpleNamespace

from scripts.analyze_errors import classify, select_failures


def test_error_selection_is_test_only_seeded_and_covers_types():
    questions = [SimpleNamespace(id=f"q{i}", split="test", gold_pids=["g"], qtype=("a" if i % 2 else "b"))
                 for i in range(8)]
    questions.append(SimpleNamespace(id="dev", split="dev", gold_pids=["g"], qtype="a"))
    ranks = {q.id: {"top": ["other"]} for q in questions}
    qa = {q.id: {"scores": {"em": 0}} for q in questions}
    chosen = select_failures(questions, ranks, qa, limit=4)
    assert len(chosen) == 4 and {q.qtype for q in chosen} == {"a", "b"}
    assert all(q.split == "test" for q in chosen)
    assert [q.id for q in chosen] == [q.id for q in select_failures(questions, ranks, qa, limit=4)]


def test_error_causes_are_observation_based():
    trace = SimpleNamespace(fallback=None, seeds=[1], ppr_ranking=[("g", 1)],
                            fused_ranking=[("x", 1)], ranking=[("x", 1)])
    assert classify(trace, ["g"], {"scores": {"em": 0}}) == "RRF kéo tụt"
    assert classify(trace, ["g"], {"scores": {"em": 0}}, True) == "OpenIE lỗi trên đoạn vàng"
    assert classify(trace, ["g"], {"scores": {"em": 0}}, filter_parse_failed=True) == "LLM lọc bộ ba sai định dạng"
