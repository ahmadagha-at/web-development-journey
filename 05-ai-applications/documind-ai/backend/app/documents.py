from dataclasses import dataclass
from uuid import uuid4

import pymupdf
from fastapi import HTTPException, UploadFile

MB = 1024 * 1024


@dataclass
class Upload:
    id: str
    filename: str
    content: bytes
    pages: list[str]


def parse(files: list[UploadFile]) -> list[Upload]:
    if len(files) > 10:
        raise HTTPException(413, "Maximal 10 PDFs pro Upload.")
    uploads = []
    total = characters = 0
    for file in files:
        name = (file.filename or "").replace("\\", "/").split("/")[-1].strip()
        if not name.lower().endswith(".pdf") or len(name) > 220 or not name.isprintable():
            raise HTTPException(422, "Bitte wähle eine PDF mit gültigem Dateinamen.")
        content = file.file.read(20 * MB + 1)
        total += len(content)
        if len(content) > 20 * MB or total > 50 * MB:
            raise HTTPException(413, "Maximal 20 MB pro PDF und 50 MB insgesamt.")
        if not content.startswith(b"%PDF-"):
            raise HTTPException(422, f"{name} ist keine gültige PDF.")
        try:
            with pymupdf.open(stream=content, filetype="pdf") as doc:
                if doc.needs_pass:
                    raise HTTPException(422, f"{name} ist passwortgeschützt.")
                if len(doc) > 300:
                    raise HTTPException(413, "Maximal 300 Seiten pro Datei.")
                pages = []
                for page in doc:
                    text = page.get_text("text", sort=True).strip()
                    characters += len(text)
                    if characters > 2_000_000:
                        raise HTTPException(413, "Der Upload enthält zu viel Text.")
                    pages.append(text)
        except (RuntimeError, ValueError, pymupdf.FileDataError) as exc:
            raise HTTPException(422, f"{name} kann nicht gelesen werden.") from exc
        if not any(pages):
            raise HTTPException(422, f"{name} enthält keinen lesbaren Text. Scans benötigen OCR.")
        uploads.append(Upload(uuid4().hex, name, content, pages))
    return uploads
