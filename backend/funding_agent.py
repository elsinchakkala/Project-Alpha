
import json
from pathlib import Path
from datetime import datetime, timezone

import requests
from bs4 import BeautifulSoup


SOURCE_FILE = Path(__file__).parent / "funding_sources.json"
OUTPUT_FILE = Path(__file__).parent / "funding_pages.json"


def load_funding_sources():
    with open(SOURCE_FILE, "r", encoding="utf-8") as file:
        data = json.load(file)

    return data.get("sources", [])


def fetch_source_pages():
    sources = load_funding_sources()
    results = []

    headers = {
        "User-Agent": "ProjectAlphaFundingResearch/1.0"
    }

    for source in sources:
        print("Reading:", source["name"])

        try:
            response = requests.get(
                source["url"],
                headers=headers,
                timeout=20
            )

            response.raise_for_status()

            soup = BeautifulSoup(response.text, "html.parser")

            for element in soup(
                ["script", "style", "noscript"]
            ):
                element.decompose()

            page_title = (
                soup.title.get_text(strip=True)
                if soup.title
                else source["name"]
            )

            page_text = " ".join(
                soup.get_text(" ", strip=True).split()
            )

            results.append({
                "source": source["name"],
                "url": source["url"],
                "page_title": page_title,
                "status": "Fetched",
                "fetched_at": datetime.now(
                    timezone.utc
                ).isoformat(),
                "page_text": page_text[:10000]
            })

            print("Successfully read:", source["name"])

        except requests.RequestException as error:
            results.append({
                "source": source["name"],
                "url": source["url"],
                "status": "Failed",
                "error": str(error)
            })

            print("Could not read:", source["name"])

    with open(OUTPUT_FILE, "w", encoding="utf-8") as file:
        json.dump(results, file, indent=4, ensure_ascii=False)

    print("Page content saved to:", OUTPUT_FILE)


if __name__ == "__main__":
    fetch_source_pages()
