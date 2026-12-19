import pymupdf
import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from app.rag import ABSTAIN


def pdf(name, *pages, encrypted=False):
    with pymupdf.open() as doc:
        for text in pages:
            doc.new_page().insert_text((50, 80), text)
        options = dict(encryption=pymupdf.PDF_ENCRYPT_AES_256, user_pw="secret") if encrypted else {}
        return ("files", (name, doc.tobytes(**options), "application/pdf"))


class Index:
    def __init__(self):
        self.items = {}

    def delete(self, uid):
        self.items.pop(uid, None)

    def index(self, document_id, filename, pages):
        self.items[document_id] = (filename, pages)
        if filename == "fail.pdf":
            raise RuntimeError()

    def ask(self, question):
        for uid, (name, pages) in self.items.items():
            for i, page in enumerate(pages, 1):
                if question in page:
                    return page, [dict(document_id=uid, filename=name, page=i, excerpt=page)]
        return ABSTAIN, []


def test_persistent_conversation_and_documents(tmp_path):
    index = Index()
    with TestClient(create_app(tmp_path, index)) as client:
        batch = [pdf("eins.pdf", "Eins"), pdf("../grün.pdf", "", "Der Termin ist Freitag.")]
        upload = client.post("/api/documents", files=batch)
        assert upload.status_code == 201
        first, second = upload.json()
        assert second["filename"] == "grün.pdf" and second["pages"] == 2
        url = "/api/documents/" + second["id"]
        assert client.get(url + "/file").content == batch[1][1][1]
        answer = client.post("/api/chat", json={"question": "Termin"}).json()
        assert answer["sources"][0]["page"] == 2
        assert answer["sources"][0]["filename"] == "grün.pdf"
    with TestClient(create_app(tmp_path, index)) as client:
        assert client.get("/api/chat").json() == [answer]
        assert len(client.get("/api/documents").json()) == 2
        assert client.delete(url).status_code == 204
        assert client.delete(url).status_code == 404
        assert client.get(url + "/file").status_code == 404
        assert client.get("/api/chat").json() == []
        assert client.get("/api/documents").json() == [first]
        assert client.post("/api/chat", json={"question": "Termin"}).json()["answer"] == ABSTAIN
        assert client.delete("/api/chat").status_code == 204
        assert client.get("/api/chat").json() == []


@pytest.mark.parametrize("bad, status", [
    (pdf("scan.pdf", ""), 422), (pdf("protected.pdf", "Text", encrypted=True), 422),
    (pdf("wrong.txt", "Text"), 422), (("files", ("fake.pdf", b"no")), 422),
    (("files", ("broken.pdf", b"%PDF-1.6 garbage")), 422), (pdf("fail.pdf", "Text"), 503),
])
def test_bad_batch_is_atomic(tmp_path, bad, status):
    index = Index()
    with TestClient(create_app(tmp_path, index)) as client:
        result = client.post("/api/documents", files=[pdf("ok.pdf", "Text"), bad])
        assert result.status_code == status
        assert not index.items
        assert client.get("/api/documents").json() == []


def test_validation_and_provider_failure(tmp_path, monkeypatch):
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    index = Index()
    with TestClient(create_app(tmp_path, index)) as client:
        assert not client.get("/api/health").json()["configured"]
        for path, data in [("chat", {}), ("chat", {"question": "x" * 1001}), ("documents", {})]:
            invalid = client.post("/api/" + path, json=data)
            assert invalid.status_code == 422
            assert isinstance(invalid.json()["detail"], str)
        assert client.post("/api/chat", json={"question": "  "}).status_code == 422
        assert client.post("/api/documents", files=[pdf("x.pdf", "A")] * 11).status_code == 413

        def unavailable(_):
            raise RuntimeError("private")

        index.ask = unavailable
        result = client.post("/api/chat", json={"question": "Was?"})
        assert result.status_code == 503 and "private" not in result.text
        assert client.get("/api/chat").json() == []
