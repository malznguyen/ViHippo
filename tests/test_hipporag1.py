import numpy as np
import pytest

from vihippo.retrievers.hipporag1 import score_phrase_graph


def test_phrase_ppr_uses_specificity_and_aggregates_passages():
    igraph = pytest.importorskip("igraph")
    graph = igraph.Graph(n=3, edges=[(0, 1), (1, 2)])
    graph.es["weight"] = [1.0, 1.0]
    keys = ["a", "b", "c"]
    occurrences = {"a": {"p1"}, "b": {"p1", "p2"}, "c": {"p2"}}
    scores = score_phrase_graph(graph, keys, ["p1", "p2"], occurrences, ["a", "b"])
    expected = np.array(graph.personalized_pagerank(directed=False, damping=0.5, weights="weight",
                                                     reset=[1, 0.5, 0]))
    np.testing.assert_allclose(scores, [expected[0] + expected[1], expected[1] + expected[2]])
    np.testing.assert_array_equal(score_phrase_graph(graph, keys, ["p1", "p2"], occurrences, []), [0, 0])
