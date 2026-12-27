"""Extract plain text from uploaded PDF and TXT files."""
import io

from pypdf import PdfReader

import config


def read_file(filename, data):
    name = filename.lower()
    if not name.endswith(config.ALLOWED_TYPES):
        raise ValueError("Only PDF and TXT files are supported.")
    if name.endswith(".txt"):
        # Windows Notepad can save UTF-16, so check for its byte order mark.
        encoding = "utf-16" if data[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8-sig"
        return data.decode(encoding, errors="replace").strip()
    reader = PdfReader(io.BytesIO(data))
    return "\n".join(page.extract_text() or "" for page in reader.pages).strip()
