import sys
from types import SimpleNamespace

import pytest

from vihippo.eval.runner import build_retrievers


def test_profiles_require_openie_confirmation(tmp_path, monkeypatch, capsys):
    created = []

    class Engine:
        def __init__(self, corpus, profile):
            self.openie_state_path = tmp_path / profile / "state.json"
            self.openie_results_path = tmp_path / profile / "results.json"
            self.ready_to_retrieve = True
            self.indexed = False
            created.append((profile, self))

        def index_corpus(self, yes=False):
            self.indexed = True

    monkeypatch.setitem(sys.modules, "vihippo.engine", SimpleNamespace(ViHippoRAG=Engine))
    corpus = SimpleNamespace(passages={"pid": SimpleNamespace(content="văn bản")})
    monkeypatch.setattr("builtins.input", lambda _: "n")
    with pytest.raises(RuntimeError):
        build_retrievers(["vihippo"], corpus)
    assert not created[-1][1].indexed
    assert "1 đoạn" in capsys.readouterr().out
    result = build_retrievers(["hipporag2", "vihippo", "vihippo-no-rules", "vihippo-legacy"], corpus, yes=True)
    assert set(result) == {"hipporag2", "vihippo", "vihippo-no-rules", "vihippo-legacy"}
    assert [profile for profile, _ in created[1:]] == ["orig", "v2", "legacy-v1"]
    assert all(engine.indexed for _, engine in created[1:])
