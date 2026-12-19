"""SQLite owns document visibility. Pending records allow cleanup after a crash."""
import json
import sqlite3
from contextlib import closing, contextmanager
from datetime import datetime, timezone
from uuid import uuid4


def now():
    return datetime.now(timezone.utc).isoformat()


class Store:
    def __init__(self, directory, rag):
        directory.mkdir(parents=True, exist_ok=True)
        self.path = directory / "library.db"
        self.rag = rag
        with self.db() as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS documents (
                    id TEXT PRIMARY KEY, filename TEXT, pages INTEGER,
                    created_at TEXT, content BLOB, ready INTEGER DEFAULT 0
                );
                CREATE TABLE IF NOT EXISTS turns (body TEXT NOT NULL);
            """)
        self.cleanup()

    @contextmanager
    def db(self):
        with closing(sqlite3.connect(self.path)) as conn, conn:
            conn.row_factory = sqlite3.Row
            yield conn

    def cleanup(self):
        with self.db() as db:
            for row in db.execute("SELECT id FROM documents WHERE NOT ready").fetchall():
                self.rag.delete(row["id"])
                db.execute("DELETE FROM documents WHERE id=?", (row["id"],))

    def add(self, uploads):
        records = [dict(id=u.id, filename=u.filename, pages=len(u.pages), created_at=now())
                   for u in uploads]
        with self.db() as db:
            for record, upload in zip(records, uploads):
                db.execute("""
                    INSERT INTO documents (id,filename,pages,created_at,content)
                    VALUES (:id,:filename,:pages,:created_at,:content)
                """, {**record, "content": upload.content})
        try:
            for upload in uploads:
                self.rag.index(upload.id, upload.filename, upload.pages)
            with self.db() as db:
                db.executemany("UPDATE documents SET ready=1 WHERE id=:id", records)
        except Exception:
            self.cleanup()
            raise
        return records

    def documents(self):
        with self.db() as db:
            return [dict(row) for row in db.execute(
                "SELECT id,filename,pages,created_at FROM documents WHERE ready ORDER BY rowid DESC"
            )]

    def file(self, uid):
        with self.db() as db:
            return db.execute(
                "SELECT filename,content FROM documents WHERE ready AND id=?", (uid,)
            ).fetchone()

    def delete(self, uid):
        with self.db() as db:
            found = db.execute("UPDATE documents SET ready=0 WHERE ready AND id=?", (uid,))
            if not found.rowcount:
                return False
            db.execute("""
                DELETE FROM turns WHERE EXISTS (
                    SELECT 1 FROM json_each(turns.body,'$.sources') AS source
                    WHERE json_extract(source.value,'$.document_id')=?
                )
            """, (uid,))
        self.cleanup()
        return True

    def chat(self):
        with self.db() as db:
            return [json.loads(row[0]) for row in db.execute("SELECT body FROM turns ORDER BY rowid")]

    def ask(self, question):
        self.cleanup()
        answer, sources = self.rag.ask(question)
        turn = dict(id=uuid4().hex, question=question, answer=answer, sources=sources,
                    created_at=now())
        with self.db() as db:
            db.execute("INSERT INTO turns VALUES (?)", (json.dumps(turn),))
        return turn

    def clear(self):
        with self.db() as db:
            db.execute("DELETE FROM turns")
