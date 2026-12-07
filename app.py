import json
import logging
import os
import random
import time

from flask import Flask, Response, g, jsonify, request
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest

STUDENT_INFO = os.getenv("STUDENT_INFO", "Ece Buse Koçak")


class JsonFormatter(logging.Formatter):
    def format(self, record):
        return json.dumps(
            {
                "time": self.formatTime(record),
                "level": record.levelname,
                "message": record.getMessage(),
                "student": STUDENT_INFO,
            },
            ensure_ascii=False,
        )


handler = logging.StreamHandler()
handler.setFormatter(JsonFormatter())
logger = logging.getLogger("notes-app")
logger.setLevel(logging.INFO)
logger.addHandler(handler)

REQUEST_COUNT = Counter(
    "http_requests_total", "Total HTTP requests", ["method", "endpoint", "status"]
)
REQUEST_LATENCY = Histogram(
    "http_request_duration_seconds", "Request latency in seconds", ["endpoint"]
)

app = Flask(__name__)
notes = []


@app.before_request
def start_timer():
    g.start = time.time()


@app.after_request
def record_metrics(response):
    endpoint = request.url_rule.rule if request.url_rule else "unknown"
    REQUEST_COUNT.labels(request.method, endpoint, response.status_code).inc()
    REQUEST_LATENCY.labels(endpoint).observe(time.time() - g.start)
    return response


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


@app.get("/slow")
def slow():
    delay = random.uniform(1, 3)
    logger.warning("slow request, delay=%.2fs", delay)
    time.sleep(delay)
    return jsonify(status="slow done", delay=round(delay, 2))


@app.get("/error")
def error():
    logger.error("simulated server error")
    return jsonify(error="simulated error"), 500


@app.get("/metrics")
def metrics():
    return Response(generate_latest(), mimetype=CONTENT_TYPE_LATEST)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)