# AI-Based Notes Summariser

# AI Notes Summarizer

🌐 **Live Demo:** https://ai-notes-summarizer-ok8a.onrender.com

## Introduction
Students often have long notes and little time to revise. This web application reads notes
(PDF, TXT or pasted text) and produces summaries, important points and keywords using AI and
Natural Language Processing (NLP).

## Objectives
* Reduce the time needed to revise lengthy notes.
* Show a practical use of AI/NLP in education.
* Connect a web frontend, a Python backend and a database.

## Technologies used
| Part | Technology |
| --- | --- |
| Frontend | HTML, CSS, JavaScript |
| Backend | Python, Flask |
| Database | SQLite |
| AI | Google Gemini API (language model), TF-IDF + TextRank (offline NLP) |
| PDF reading | pypdf |

## Features
* Upload PDF or TXT files (click or drag and drop), or paste text
* Short summary, detailed summary, bullet points and important points
* Keyword extraction
* Original text and summary shown side by side (stacked on phones)
* Copy, and download as a TXT file
* History with search, open and delete
* Dashboard with statistics
* Responsive layout, light and dark theme

## Installation and running in VS Code
1. Install Python 3.9 or newer from https://python.org (on Windows, tick **Add Python to PATH**).
2. Install VS Code and its **Python** extension.
3. Extract the ZIP file. In VS Code choose **File > Open Folder** and select `ai-notes-summariser`
   (the folder that directly contains `app.py`).
4. Open **Terminal > New Terminal** and run the commands for your system.

Windows:

    python -m venv venv
    venv\Scripts\python -m pip install -r requirements.txt
    venv\Scripts\python app.py

macOS / Linux:

    python3 -m venv venv
    venv/bin/python -m pip install -r requirements.txt
    venv/bin/python app.py

5. Open http://127.0.0.1:5000 in your browser. Press `Ctrl+C` in the terminal to stop.

The database is created automatically. No XAMPP or separate database server is needed.
Installing the packages needs internet once.

To use the F5 key instead, first pick the `venv` interpreter
(`Ctrl+Shift+P` > **Python: Select Interpreter**).

## API key setup (for Gemini AI)
The app works without a key using offline NLP. For AI-written summaries:

1. Sign in at https://aistudio.google.com and create an API key.
2. Copy `.env.example` and name the copy `.env`.
3. Paste the key: `GEMINI_API_KEY=your_key`
4. Stop the app and run it again. The sidebar shows **Gemini AI connected**.

Gemini mode sends your notes to Google, so do not use private information. Never share your
`.env` file. Free limits and model names change; if the model is not found, change
`GEMINI_MODEL` in `.env`.

## Frontend explanation
* `templates/index.html` holds four screens: Dashboard, Summarise, History and About.
* `static/css/style.css` holds the colour theme and mobile layout.
* `static/js/script.js` switches screens, sends requests with `fetch()` and shows results.

## Backend explanation
| File | Job |
| --- | --- |
| `app.py` | Flask routes |
| `summarizer.py` | Gemini and TextRank summarisation |
| `file_reader.py` | Text extraction from PDF/TXT |
| `database.py` | SQLite queries |
| `config.py` | Settings |

| Method | Route | Purpose |
| --- | --- | --- |
| GET | `/api/dashboard` | Statistics and recent items |
| POST | `/api/upload` | File to text |
| POST | `/api/summarize` | Create and save a summary |
| GET | `/api/history?search=` | List summaries |
| GET | `/api/history/<id>` | One summary |
| GET | `/api/history/<id>/download` | TXT file |
| DELETE | `/api/history/<id>` | Delete |

**Flow:** upload file -> Flask extracts text -> AI summarises -> saved in SQLite -> shown in browser.

### How the AI works
* **Gemini (abstractive):** the notes and instructions are sent to the model, which writes new
  sentences and returns them as JSON.
* **Offline (extractive):** text is split into sentences. TF-IDF gives words weights, cosine
  similarity links related sentences, and TextRank scores the best connected ones. Important
  points also get extra score for phrases such as "is defined" or "important". This is a
  classical NLP method, not a trained neural network, and works best with English.
* **Automatic:** Gemini if a key is set, otherwise offline; also falls back if Gemini fails.

## Database explanation
Defined in `schema.sql` and stored in `instance/notes.db`.

* `documents`: id, filename, file_type, word_count, content, uploaded_at
* `summaries`: id, document_id (foreign key), engine, result (JSON), created_at

Deleting a document also deletes its summary (`ON DELETE CASCADE`). The extracted text is
stored, not the original file. To reset everything, stop the app and delete the `instance` folder.

## Sample input
The `samples` folder has `computer_networks.pdf`, `computer_networks.txt` and `photosynthesis.txt`.

## Expected output
Upload `samples/computer_networks.pdf` and click **Summarise**. You will see the original text,
a short summary of a few sentences, a longer detailed summary, bullet points, important points
and keywords such as *network* and *layer*. Exact wording depends on the engine.

## Testing
    venv\Scripts\python -m unittest discover tests      (Windows)
    venv/bin/python -m unittest discover tests          (macOS / Linux)

## Troubleshooting
* `python is not recognized`: reinstall Python with **Add to PATH**, or try `py` instead.
* `No module named flask`: run the install command again using the `venv` path above.
* Port 5000 busy (common on macOS): add `PORT=5001` to `.env` and open port 5001.

## Limitations
No OCR for scanned or handwritten pages. Single user, no login; meant to run on your own computer.
Summaries can miss or misstate details, so check them against the notes.

## Future enhancements
OCR for scanned notes, DOCX support, user accounts, quiz and flashcard generation,
translation, voice reading and a local transformer model.
