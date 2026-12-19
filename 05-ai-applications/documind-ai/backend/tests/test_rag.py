import json

import httpx
import pytest

from app import rag

FACT = "Der Mietvertrag endet am 31. Juli."
OTHER = "Ein Gedicht über das Meer."


@pytest.fixture
def engine(tmp_path, monkeypatch):
    service = rag.Rag(tmp_path)
    # Exercise persistent Chroma without downloading a neural network in unit tests.
    def embed(texts):
        return [[1., 0.] if "Miet" in t else [0., 1.] for t in texts]

    monkeypatch.setattr(service, "embed", embed)
    service.index("a", "meer.pdf", [OTHER])
    service.index("b", "haus.pdf", ["", FACT])
    return service


def test_retrieval_verified_source_and_deletion(engine, monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "dummy")

    def completion(url, **args):
        body = args["json"]
        assert body["model"] == "openai/gpt-oss-120b"
        assert body["response_format"]["json_schema"]["strict"]
        assert json.loads(body["messages"][1]["content"])["passages"] == {"0": FACT}
        content = json.dumps({"evidence": [{"index": 0, "quote": FACT}]})
        return httpx.Response(200, request=httpx.Request("POST", url),
                              json={"choices": [{"message": {"content": content}}]})

    monkeypatch.setattr(httpx, "post", completion)
    assert engine.ask("Wann endet die Miete?") == (
        FACT, [{"document_id": "b", "filename": "haus.pdf", "page": 2, "excerpt": FACT}]
    )
    engine.delete("b")
    assert engine.ask("Wann endet die Miete?") == (rag.ABSTAIN, [])
    engine.delete("a")
    assert engine.ask("Meer?") == (rag.ABSTAIN, [])


@pytest.mark.parametrize("selection", [
    [], None, [{"quote": "Die Miete kostet 100 Euro.", "index": 0}],
    [{"quote": FACT, "index": -1}], [{"quote": FACT, "index": 1}],
    [{"quote": FACT, "index": False}], [{"quote": "", "index": 0}],
    [{"quote": FACT, "index": 0}, {"quote": "Falsch", "index": 0}],
])
def test_unanswered_or_invalid_evidence(engine, monkeypatch, selection):
    monkeypatch.setattr(rag, "select_evidence", lambda *_: selection)
    assert engine.ask("Wie hoch ist die Miete?") == (
        "In den bereitgestellten PDFs gibt es keine Antwort auf diese Frage.", []
    )


def test_quota_is_not_an_answer(engine, monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "dummy")
    monkeypatch.setattr(httpx, "post", lambda url, **kw: httpx.Response(
        429, request=httpx.Request("POST", url)))
    with pytest.raises(RuntimeError, match="Groq request failed"):
        engine.ask("Miete?")


def test_chunk_overlap():
    parts = list(rag.chunks(" ".join(str(i) for i in range(120))))
    assert parts[0].split()[-16:] == parts[1].split()[:16]
    assert parts[-1].endswith("119")


def test_shorter_replacement_removes_stale_pages(engine):
    engine.index("b", "haus.pdf", ["Mietbeginn ist im Februar."])
    rows = engine.retrieve("Miete")
    assert [row["page"] for row in rows] == [1]
    assert FACT not in rows[0]["excerpt"]


def test_multiple_documents_survive_overlapping_matches(engine, monkeypatch):
    def results(**kwargs):
        return {
            "documents": [[str(i) for i in range(10)]],
            "metadatas": [[{"document_id": uid} for uid in ["a"] * 8 + ["b", "c"]]],
            "distances": [[0.1] * 10],
        }

    monkeypatch.setattr(engine.collection, "query", results)
    assert [row["document_id"] for row in engine.retrieve("Miete")] == ["a"] * 4 + ["b", "c"]
