"""Flask backend of the AI-Based Notes Summariser. Start with: python app.py"""
import os

from flask import Flask, Response, jsonify, render_template, request

import config
import database
from file_reader import read_file
from summarizer import SummaryError, has_key, summarize

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = config.MAX_FILE_MB * 1024 * 1024
database.init_db()


def error(message, status=400):
    return jsonify(error=message), status


@app.get("/")
def home():
    return render_template("index.html")


@app.get("/api/dashboard")
def dashboard():
    return jsonify(stats=database.stats(), recent=database.history()[:5], gemini=has_key())


@app.post("/api/upload")
def upload():
    """Receive a PDF or TXT file and send back its text."""
    file = request.files.get("file")
    if not file or not file.filename:
        return error("Choose a file first.")
    try:
        text = read_file(file.filename, file.read())
    except ValueError as err:
        return error(str(err))
    except Exception:
        return error("Could not read this file. It may be damaged or password protected.")
    if not text:
        return error("No text found. Scanned or handwritten pages are not supported.")
    name = os.path.basename(file.filename)
    return jsonify(text=text, filename=name, file_type=name.rsplit(".", 1)[-1].upper())


@app.post("/api/summarize")
def make_summary():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return error("Send the notes as JSON.")
    text = str(data.get("text", "")).strip()
    if len(text.split()) < config.MIN_WORDS:
        return error(f"Add at least {config.MIN_WORDS} words of notes.")
    if len(text) > config.MAX_CHARS:
        return error(f"Notes are too long. The limit is {config.MAX_CHARS:,} characters.")
    try:
        result, engine, warning = summarize(text, data.get("mode", "auto"))
    except SummaryError as err:
        return error(str(err), 502)
    filename = str(data.get("filename") or "").strip()[:100] or " ".join(text.split()[:6])
    file_type = data.get("file_type") if data.get("file_type") in ("PDF", "TXT") else "TEXT"
    summary_id = database.save(filename, file_type, text, engine, result)
    return jsonify(**database.get(summary_id), warning=warning)


@app.get("/api/history")
def history():
    return jsonify(database.history(request.args.get("search", "").strip()))


@app.get("/api/history/<int:summary_id>")
def history_item(summary_id):
    item = database.get(summary_id)
    return jsonify(item) if item else error("Summary not found.", 404)


@app.delete("/api/history/<int:summary_id>")
def history_delete(summary_id):
    return ("", 204) if database.delete(summary_id) else error("Summary not found.", 404)


def bullet_list(items):
    return "\n".join(f"- {item}" for item in items)


@app.get("/api/history/<int:summary_id>/download")
def download(summary_id):
    item = database.get(summary_id)
    if not item:
        return error("Summary not found.", 404)
    r = item["result"]
    text = "\n\n".join([
        f"SUMMARY OF: {item['filename']}\nMade with: {item['engine']}",
        "SHORT SUMMARY\n" + r["short"],
        "DETAILED SUMMARY\n" + r["detailed"],
        "BULLET POINTS\n" + bullet_list(r["bullets"]),
        "IMPORTANT POINTS\n" + bullet_list(r["important"]),
        "KEYWORDS\n" + ", ".join(r["keywords"]),
    ]) + "\n"
    # utf-8-sig lets Windows Notepad show non-English text correctly.
    return Response(text.encode("utf-8-sig"), mimetype="text/plain",
                    headers={"Content-Disposition": f"attachment; filename=summary_{summary_id}.txt"})


@app.errorhandler(413)
def too_large(_):
    return error(f"File is larger than {config.MAX_FILE_MB} MB.", 413)


if __name__ == "__main__":
    print(f"Open http://127.0.0.1:{config.PORT} in your browser")
    app.run(host="127.0.0.1", port=config.PORT, debug=False)
