
import json
from pathlib import Path


def load_funding_sources():
    """Read the official funding source list."""
    source_file = Path(__file__).parent / "funding_sources.json"

    with open(source_file, "r", encoding="utf-8") as file:
        data = json.load(file)

    return data.get("sources", [])


def collect_sources():
    """Prepare the source information for the funding agent."""
    sources = load_funding_sources()

    collected_sources = []

    for source in sources:
        collected_sources.append({
            "name": source["name"],
            "url": source["url"],
            "country": source["country"],
            "category": source["category"]
        })

    return collected_sources


if __name__ == "__main__":
    sources = collect_sources()

    print("Project Alpha Funding Agent")
    print("--------------------------")
    print("Configured funding sources:", len(sources))

    for source in sources:
        print(source["name"], "-", source["url"])
