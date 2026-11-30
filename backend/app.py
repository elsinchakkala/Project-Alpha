
import json
from pathlib import Path

from flask import Flask, jsonify
from funding_agent import load_funding_sources

app = Flask(__name__)

PAGES_FILE = Path(__file__).parent / "funding_pages.json"


@app.route("/")
def home():
    return jsonify({
        "message": "Project Alpha Backend is running!",
        "status": "success"
    })


@app.route("/health")
def health():
    return jsonify({
        "status": "healthy"
    })


@app.route("/funding")
def funding():
    return jsonify([])


@app.route("/sources")
def sources():
    return jsonify(load_funding_sources())


@app.route("/funding-pages")
def funding_pages():
    if not PAGES_FILE.exists():
        return jsonify({
            "message": "Funding pages have not been collected yet.",
            "status": "not_collected"
        }), 200

    with open(PAGES_FILE, "r", encoding="utf-8") as file:
        pages = json.load(file)

    return jsonify(pages)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)

