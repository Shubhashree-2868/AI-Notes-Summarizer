"""Database setup and queries (SQLite). Run "python database.py" to create the tables."""
import json
import os
import sqlite3
from contextlib import closing

import config


def connect():
    conn = sqlite3.connect(config.DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    os.makedirs(os.path.dirname(config.DATABASE_PATH), exist_ok=True)
    with open(os.path.join(config.BASE_DIR, "schema.sql"), encoding="utf-8") as f:
        script = f.read()
    with closing(connect()) as conn:
        conn.executescript(script)


def save(filename, file_type, content, engine, result):
    """Store the document and its summary together. Returns the summary id."""
    with closing(connect()) as conn, conn:
        doc = conn.execute(
            "INSERT INTO documents (filename, file_type, word_count, content) VALUES (?, ?, ?, ?)",
            (filename, file_type, len(content.split()), content))
        summary = conn.execute(
            "INSERT INTO summaries (document_id, engine, result) VALUES (?, ?, ?)",
            (doc.lastrowid, engine, json.dumps(result)))
        return summary.lastrowid


SELECT = """SELECT s.id, s.engine, s.created_at, d.filename, d.file_type, d.word_count
            FROM summaries s JOIN documents d ON d.id = s.document_id"""


def history(search=""):
    with closing(connect()) as conn:
        rows = conn.execute(SELECT + " WHERE instr(lower(d.filename), lower(?)) > 0 OR ? = ''"
                            " ORDER BY s.id DESC", (search, search))
        return [dict(row) for row in rows]


def get(summary_id):
    with closing(connect()) as conn:
        row = conn.execute(
            "SELECT s.*, d.filename, d.file_type, d.word_count, d.content FROM summaries s "
            "JOIN documents d ON d.id = s.document_id WHERE s.id = ?", (summary_id,)).fetchone()
    if row is None:
        return None
    item = dict(row)
    item["result"] = json.loads(item["result"])
    return item


def delete(summary_id):
    """Delete the document; its summary is removed automatically (cascade)."""
    with closing(connect()) as conn, conn:
        cur = conn.execute("DELETE FROM documents WHERE id = "
                           "(SELECT document_id FROM summaries WHERE id = ?)", (summary_id,))
        return cur.rowcount > 0


def stats():
    with closing(connect()) as conn:
        row = conn.execute("SELECT COUNT(*) AS documents, COALESCE(SUM(word_count), 0) AS words, "
                           "COALESCE(SUM(file_type = 'PDF'), 0) AS pdfs FROM documents").fetchone()
    return dict(row)


if __name__ == "__main__":
    init_db()
    print("Database ready:", config.DATABASE_PATH)
