from datetime import datetime

import pymupdf
from fastapi.testclient import TestClient

from app.main import create_app
from app.schemas import Document, Health, Turn


class Index:
    def __init__(self):
        self.documents = {}

    def index(self, document_id, filename, pages):
        self.documents[document_id] = (filename, pages)

    def delete(self, document_id):
        self.documents.pop(document_id, None)

    def ask(self, question):
        document_id, (filename, pages) = next(iter(self.documents.items()))
        excerpt = pages[0]
        return excerpt, [{
            "document_id": document_id,
            "filename": filename,
            "page": 1,
            "excerpt": excerpt,
        }]


def pdf_upload():
    with pymupdf.open() as pdf:
        pdf.new_page().insert_text((50, 80), "The launch date is Friday.")
        return ("files", ("schedule.pdf", pdf.tobytes(), "application/pdf"))


def test_http_responses_follow_typed_contract(tmp_path, monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "free-tier-test-key")
    index = Index()
    with TestClient(create_app(tmp_path, index)) as client:
        health_response = client.get("/api/health")
        assert health_response.status_code == 200
        health = Health.model_validate(health_response.json())
        assert health.model_dump() == {"status": "ok", "configured": True}

        assert client.get("/api/documents").json() == []
        pdf_file = pdf_upload()
        upload_response = client.post("/api/documents", files=[pdf_file])
        assert upload_response.status_code == 201
        uploaded = upload_response.json()
        assert len(uploaded) == 1
        document = Document.model_validate(uploaded[0])
        assert set(uploaded[0]) == {"id", "filename", "pages", "created_at"}
        assert document.filename == "schedule.pdf"
        assert document.pages == 1
        assert isinstance(document.created_at, datetime)
        document_list = client.get("/api/documents").json()
        assert [Document.model_validate(item) for item in document_list] == [document]
        document_url = f"/api/documents/{document.id}"
        file_response = client.get(document_url + "/file")
        assert file_response.headers["content-type"] == "application/pdf"
        assert file_response.content == pdf_file[1][1]

        chat_response = client.post(
            "/api/chat", json={"question": "  What is the launch date?  "}
        )
        assert chat_response.status_code == 200
        turn_data = chat_response.json()
        assert set(turn_data) == {"id", "question", "answer", "sources", "created_at"}
        assert set(turn_data["sources"][0]) == {
            "document_id", "filename", "page", "excerpt"
        }
        turn = Turn.model_validate(turn_data)
        assert turn.question == "What is the launch date?"
        assert turn.sources[0].page == 1
        assert isinstance(turn.created_at, datetime)
        assert [Turn.model_validate(item) for item in client.get("/api/chat").json()] == [turn]

        assert client.delete(document_url).status_code == 204
        assert client.delete("/api/chat").status_code == 204


def test_error_responses_follow_contract(tmp_path):
    with TestClient(create_app(tmp_path, Index())) as client:
        response = client.delete("/api/documents/missing")
        assert response.status_code == 404
        assert response.json() == {"detail": "Dokument nicht gefunden."}
