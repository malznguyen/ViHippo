from pathlib import Path

from vihippo.chunking import ChunkMappedRetriever, expand_chunk_ranking, fixed_corpus
from vihippo.corpus import load_corpus


def test_spans_and_fixed_chunk_mapping():
    corpus = load_corpus(Path(__file__).parent / "fixtures" / "relations", reference_date="2025-06-01")
    old = "1/QĐ-ĐHXYZ"
    first = corpus.passages[f"{old}#Đ1.K1"]
    second = corpus.passages[f"{old}#Đ1.K2"]
    assert corpus.docs[old].raw[first.char_start:first.char_end].strip().startswith("1. Nội dung cũ")
    assert corpus.docs[old].raw[second.char_start:second.char_end].strip().startswith("2. Nội dung khác")
    fixed = fixed_corpus(corpus, size=8, overlap=0.25)
    for chunk, pids in fixed.chunk_to_pids.items():
        for pid in pids:
            passage = corpus.passages[pid]
            assert passage.char_start < fixed.passages[chunk].char_end
            assert passage.char_end > fixed.passages[chunk].char_start
    assert any(r.kind == "bai_bo" and r.dst_pid in fixed.passages for r in fixed.relations)
    old_chunks = [c for c, pids in fixed.chunk_to_pids.items() if first.pid in pids]
    assert old_chunks
    for chunk in old_chunks:
        pids = fixed.chunk_to_pids[chunk]
        assert (fixed.passages[chunk].status != "valid") == all(corpus.passages[p].status != "valid" for p in pids)
    assert expand_chunk_ranking([("a", 2), ("b", 1)], {"a": ["p1", "p2"], "b": ["p2", "p3"]}) == [
        ("p1", 2), ("p2", 2), ("p3", 1)]

    class Base:
        name = "x"

        def retrieve(self, question, k):
            return [("a", 2), ("b", 1)]

    fixed.chunk_to_pids = {"a": ["p1", "p2"], "b": ["p2", "p3"]}
    assert ChunkMappedRetriever(Base(), fixed).retrieve("q", 2) == [("p1", 2), ("p2", 2)]


def test_sentence_chunks_use_complete_sentences_and_overlap():
    from vihippo.chunking import sentence_chunks, sentence_spans

    raw = "Một hai ba. Bốn năm sáu. Bảy tám chín. Mười mười một."
    spans = sentence_spans(raw)
    assert len(spans) == 4
    chunks = list(sentence_chunks(raw, size=6, overlap=0.5))
    assert [raw[a:b].strip() for a, b in chunks] == [
        "Một hai ba. Bốn năm sáu.",
        "Bốn năm sáu. Bảy tám chín.",
        "Bảy tám chín. Mười mười một.",
    ]
    assert all(end == len(raw) or raw[end - 1] in ".;\n:" for _, end in chunks)
    for start, end in chunks:
        assert start == 0 or raw[start - 1] in ".;\n:"
        assert end > start
    assert len(sentence_spans("Tiêu đề:\nNội dung một; Nội dung hai.\nKết thúc")) == 4
