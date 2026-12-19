import os
from contextlib import asynccontextmanager
from pathlib import Path
from threading import RLock
from urllib.parse import quote

from fastapi import FastAPI, HTTPException, Response, UploadFile
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from .documents import parse
from .rag import Rag
from .schemas import Document, Health, Turn
from .storage import Store


class Question(BaseModel):
    question: str = Field(min_length=1, max_length=1000)


def create_app(data_dir: Path, rag=None):
    lock = RLock()
    store: Store

    @asynccontextmanager
    async def lifespan(app):
        nonlocal store
        data_dir.mkdir(parents=True, exist_ok=True)
        store = Store(data_dir, rag if rag is not None else Rag(data_dir))
        yield

    app = FastAPI(title="DocuMind AI", lifespan=lifespan, docs_url="/api/docs",
                  openapi_url="/api/openapi.json", redoc_url=None)

    @app.exception_handler(RequestValidationError)
    async def invalid_input(request, exc):
        message = ("Bitte stelle eine Frage mit 1 bis 1.000 Zeichen."
                   if request.url.path == "/api/chat" else "Bitte wähle mindestens eine PDF.")
        return JSONResponse(status_code=422, content={"detail": message})

    @app.get("/api/health", response_model=Health)
    def health():
        return {"status": "ok", "configured": bool(os.getenv("GROQ_API_KEY", "").strip())}

    @app.get("/api/documents", response_model=list[Document])
    def documents():
        return store.documents()

    @app.post("/api/documents", status_code=201, response_model=list[Document])
    def upload(files: list[UploadFile]):
        # PyMuPDF and embedded Chroma share a single writer in this local service.
        with lock:
            uploads = parse(files)
            try:
                return store.add(uploads)
            except Exception as exc:
                raise HTTPException(503, "Indexierung fehlgeschlagen. Bitte erneut versuchen.") from exc

    @app.get("/api/documents/{uid}/file")
    def download(uid: str):
        row = store.file(uid)
        if row is None:
            raise HTTPException(404, "Dokument nicht gefunden.")
        name = quote(row["filename"], safe="")
        return Response(row["content"], media_type="application/pdf", headers={
            "Content-Disposition": f"inline; filename*=UTF-8''{name}",
            "Cache-Control": "no-store",
        })

    @app.delete("/api/documents/{uid}", status_code=204)
    def delete(uid: str):
        with lock:
            if not store.delete(uid):
                raise HTTPException(404, "Dokument nicht gefunden.")

    @app.get("/api/chat", response_model=list[Turn])
    def history():
        return store.chat()

    @app.post("/api/chat", response_model=Turn)
    def chat(body: Question):
        question = body.question.strip()
        if not question:
            raise HTTPException(422, "Bitte gib eine Frage ein.")
        with lock:
            try:
                return store.ask(question)
            except RuntimeError as exc:
                if not health()["configured"]:
                    raise HTTPException(503, "GROQ_API_KEY fehlt in der Serverumgebung.") from exc
                raise HTTPException(503, "Groq ist nicht verfügbar. Prüfe Schlüssel und Freikontingent.") from exc

    @app.delete("/api/chat", status_code=204)
    def clear():
        with lock:
            store.clear()

    return app


app = create_app(Path(os.getenv("DATA_DIR", "data")))
