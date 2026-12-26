"""
AskMyNotes - Flask API
======================
Start:  python app.py      (runs on http://127.0.0.1:5050)

The React app (frontend/) calls these routes:
  GET    /api/sources                  list uploaded notes
  POST   /api/sources                  upload PDF / TXT / MD files
  POST   /api/sources/sample           load the sample lecture notes
  DELETE /api/sources/<id>             remove a source
  GET    /api/sources/<id>/pages/<n>   one page, for the source reader
  POST   /api/ask                      question -> cited answer (RAG)
  POST   /api/summary                  summary of the selected sources
  POST   /api/questions                suggested questions
  POST   /api/study-guide              study guide
  POST   /api/quiz                     multiple-choice quiz
  GET    /api/model                    Naive Bayes accuracy + EDA numbers
  GET    /api/reports/<file>           EDA / evaluation charts made by train_model.py
"""

import json
import os
from pathlib import Path

from flask import Flask, jsonify, request, send_from_directory

import study_tools
from rag import NotesLibrary
from train_model import MODEL_FILE, REPORTS, train

BASE = Path(__file__).parent
ALLOWED = {".pdf", ".txt", ".md"}

if not MODEL_FILE.exists():  # first run: train the Naive Bayes model
    train()

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 30 * 1024 * 1024  # 30 MB per upload
library = NotesLibrary(BASE / "storage" / "library.json", MODEL_FILE)


def selected_ids():
    """The sources ticked in the UI (empty list = use all sources)."""
    return (request.get_json(silent=True) or {}).get("source_ids") or None


def add_files(files):
    added, errors = [], []
    for name, data in files:
        if Path(name).suffix.lower() not in ALLOWED:
            errors.append({"file": name, "error": "Only PDF, TXT and MD files are supported."})
            continue
        try:
            added.append(library.add_source(name, data))
        except ValueError as e:
            errors.append({"file": name, "error": str(e)})
        except Exception:
            errors.append({"file": name, "error": "This file could not be read."})
    return jsonify({"added": added, "errors": errors, "sources": library.sources})


@app.get("/api/sources")
def list_sources():
    return jsonify(library.sources)


@app.post("/api/sources")
def upload():
    files = [(os.path.basename(f.filename or "notes.txt"), f.read()) for f in request.files.getlist("files")]
    if not files:
        return jsonify({"error": "No file received."}), 400
    return add_files(files)


@app.post("/api/sources/sample")
def load_sample():
    loaded = {s["name"] for s in library.sources}
    files = [(p.name, p.read_bytes()) for p in sorted((BASE / "sample_notes").iterdir())
             if p.suffix.lower() in ALLOWED and p.name not in loaded]
    return add_files(files)


@app.delete("/api/sources/<source_id>")
def delete_source(source_id):
    library.remove_source(source_id)
    return jsonify(library.sources)


@app.get("/api/sources/<source_id>/pages/<int:number>")
def get_page(source_id, number):
    source = library.source(source_id)
    if not source or not 1 <= number <= source["pages"]:
        return jsonify({"error": "Page not found."}), 404
    return jsonify({"source": source, "page": number, "sentences": library.page(source_id, number)})


@app.post("/api/ask")
def ask():
    question = ((request.get_json(silent=True) or {}).get("question") or "").strip()
    if not question:
        return jsonify({"error": "Type a question first."}), 400
    if not library.chunks:
        return jsonify({"error": "Add some notes first."}), 400
    return jsonify(library.ask(question, selected_ids()))


@app.post("/api/summary")
def summary():
    chunks = library.selected_chunks(selected_ids())
    return jsonify({"sentences": [study_tools.cite(s) for s in study_tools.summarize(chunks, 5)],
                    "key_terms": [e["term"] for e in study_tools.round_robin(study_tools.glossary(chunks, 30))[:10]]})


@app.post("/api/questions")
def questions():
    return jsonify(study_tools.suggested_questions(library, selected_ids()))


@app.post("/api/study-guide")
def study_guide():
    return jsonify(study_tools.study_guide(library, selected_ids()))


@app.post("/api/quiz")
def quiz():
    return jsonify(study_tools.make_quiz(library, selected_ids(), n=6))


@app.get("/api/model")
def model_info():
    metrics = json.loads((REPORTS / "metrics.json").read_text())
    return jsonify({**metrics, "chunks": len(library.chunks), "sources": len(library.sources),
                    "retriever": "TF-IDF (1-2 word n-grams) + k-Nearest Neighbours, cosine distance, k=4"})


@app.get("/api/reports/<name>")
def report_chart(name):
    return send_from_directory(REPORTS, name)


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5050, debug=False)
