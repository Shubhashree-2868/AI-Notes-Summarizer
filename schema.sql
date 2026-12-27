-- One row for every set of notes (uploaded file or pasted text).
CREATE TABLE IF NOT EXISTS documents (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    filename    TEXT NOT NULL,
    file_type   TEXT NOT NULL,
    word_count  INTEGER NOT NULL,
    content     TEXT NOT NULL,
    uploaded_at TEXT DEFAULT CURRENT_TIMESTAMP
);

-- The summaries made from a document.
CREATE TABLE IF NOT EXISTS summaries (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    document_id INTEGER NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
    engine      TEXT NOT NULL,
    result      TEXT NOT NULL,   -- JSON: short, detailed, bullets, important, keywords
    created_at  TEXT DEFAULT CURRENT_TIMESTAMP
);
