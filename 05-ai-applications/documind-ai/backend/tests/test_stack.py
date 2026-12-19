"""Offline system test. Only the outbound completion endpoint is simulated."""
import json
import os

import httpx
import pymupdf
import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from app.rag import ABSTAIN

pytestmark = pytest.mark.skipif(
    os.getenv("RUN_SEMANTIC_TESTS") != "1", reason="requires the local embedding model"
)


def test_pdf_to_citation_with_real_index(tmp_path, monkeypatch):
    calls = []
    fact = "Die monatliche Miete liegt bei 740 Euro."
    monkeypatch.setenv("GROQ_API_KEY", "local-test")

    def completion(url, **options):
        assert url == "https://api.groq.com/openai/v1/chat/completions"
        assert options["headers"]["Authorization"] == "Bearer local-test"
        payload = json.loads(options["json"]["messages"][1]["content"])
        calls.append(payload["question"])
        selection = []
        if payload["question"] == "Wie hoch ist die Miete?":
            assert payload["passages"]["0"] == fact
            selection = [{"index": 0, "quote": fact}]
        content = json.dumps({"evidence": selection})
        return httpx.Response(200, request=httpx.Request("POST", url),
                              json={"choices": [{"message": {"content": content}}]})

    monkeypatch.setattr(httpx, "post", completion)
    with pymupdf.open() as pdf:
        pdf.new_page().insert_text((40, 40), "Inhalt")
        pdf.new_page().insert_text((40, 40), fact)
        data = pdf.tobytes()

    with TestClient(create_app(tmp_path)) as client:
        upload = client.post("/api/documents", files={"files": ("wohnung.pdf", data)})
        assert upload.status_code == 201
        uid = upload.json()[0]["id"]
        question = {"question": "Wie hoch ist die Miete?"}
        answer = client.post("/api/chat", json=question).json()
        assert answer["answer"] == fact
        assert answer["sources"] == [
            dict(document_id=uid, filename="wohnung.pdf", page=2, excerpt=fact)
        ]
        missing = client.post("/api/chat", json={"question": "Wann steigt die Miete?"}).json()
        assert missing["answer"] == ABSTAIN and missing["sources"] == []
        assert client.get("/api/chat").json() == [answer, missing]
        assert client.delete("/api/documents/" + uid).status_code == 204
        before = len(calls)
        assert client.post("/api/chat", json=question).json()["answer"] == ABSTAIN
        assert len(calls) == before
