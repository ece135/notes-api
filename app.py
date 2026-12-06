import json
import logging

from flask import Flask, jsonify, request


class JsonFormatter(logging.Formatter):
    def format(self, record):
        return json.dumps({
            "time": self.formatTime(record),
            "level": record.levelname,
            "message": record.getMessage(),
        })


handler = logging.StreamHandler()
handler.setFormatter(JsonFormatter())
logger = logging.getLogger("notes-app")
logger.setLevel(logging.INFO)
logger.addHandler(handler)

app = Flask(__name__)
notes = []


@app.get("/health")
def health():
    return jsonify(status="ok")


@app.get("/notes")
def list_notes():
    logger.info("notes listed, count=%d", len(notes))
    return jsonify(notes)


@app.post("/notes")
def add_note():
    data = request.get_json(silent=True) or {}
    text = data.get("text", "").strip()
    if not text:
        logger.warning("empty note rejected")
        return jsonify(error="text is required"), 400
    note = {"id": len(notes) + 1, "text": text}
    notes.append(note)
    logger.info("note created id=%d", note["id"])
    return jsonify(note), 201


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)