

from flask import Flask, jsonify
from funding_agent import collect_sources

app = Flask(__name__)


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
    opportunities = [
        {
            "title": "Sample Research Funding Call",
            "agency": "Sample Funding Agency",
            "research_area": "Computer Science",
            "deadline": "To be announced",
            "eligibility": "Researchers and faculty members",
            "status": "Sample Data",
            "official_link": ""
        }
    ]

    return jsonify(opportunities)


@app.route("/sources")
def sources():
    return jsonify(collect_sources())


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
