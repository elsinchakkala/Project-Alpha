
import json
import re
from pathlib import Path
from datetime import datetime, timezone
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup


SOURCE_FILE = Path(__file__).parent / "funding_sources.json"
OUTPUT_FILE = Path(__file__).parent / "funding_pages.json"
CANDIDATE_FILE = Path(__file__).parent / "funding_candidates.json"

MAX_LINKS_PER_SOURCE = 6

LINK_KEYWORDS = [
    "call for proposals",
    "call for applications",
    "funding opportunity",
    "research grant",
    "grant",
    "proposal",
    "funding",
    "application",
    "scheme",
    "opportunity",
    "notification"
]

CALL_KEYWORDS = [
    "call for proposals",
    "call for applications",
    "funding opportunity",
    "research grant",
    "applications invited",
    "submit proposal",
    "inviting proposals",
    "expression of interest"
]

GENERIC_PAGE_KEYWORDS = [
    "home page",
    "homepage",
    "login",
    "sign in",
    "dashboard",
    "portal",
    "electronic project proposal management system",
    "e-pms",
    "e-promis",
    "latest updates",
    "call for proposals"
]

DEADLINE_KEYWORDS = [
    "deadline",
    "last date",
    "closing date",
    "submit by",
    "applications close",
    "submission date",
    "due date"
]

MONTHS = (
    "January|February|March|April|May|June|July|August|"
    "September|October|November|December"
)

DATE_PATTERN = re.compile(
    r"\b(?:"
    r"\d{1,2}[/-]\d{1,2}[/-]\d{2,4}"
    r"|\d{4}-\d{2}-\d{2}"
    r"|\d{1,2}\s+(?:" + MONTHS + r")\s+\d{4}"
    r"|(?:" + MONTHS + r")\s+\d{1,2},?\s+\d{4}"
    r")\b",
    re.IGNORECASE
)


def load_funding_sources():
    with open(SOURCE_FILE, "r", encoding="utf-8") as file:
        data = json.load(file)

    return data.get("sources", [])


def get_page_text(soup):
    for element in soup(["script", "style", "noscript"]):
        element.decompose()

    return " ".join(soup.get_text(" ", strip=True).split())


def fetch_page(session, url):
    response = session.get(url, timeout=20)
    response.raise_for_status()

    content_type = response.headers.get("Content-Type", "").lower()

    if "text/html" not in content_type and "application/xhtml" not in content_type:
        return None

    soup = BeautifulSoup(response.text, "html.parser")

    page_title = (
        soup.title.get_text(strip=True)
        if soup.title
        else url
    )

    page_text = get_page_text(soup)

    return {
        "url": response.url,
        "page_title": page_title,
        "page_text": page_text,
        "soup": soup
    }


def find_relevant_links(soup, base_url):
    links = []

    for anchor in soup.find_all("a", href=True):
        link_text = anchor.get_text(" ", strip=True)
        full_url = urljoin(base_url, anchor["href"])

        parsed = urlparse(full_url)

        if parsed.scheme not in ("http", "https"):
            continue

        if parsed.path.lower().endswith(
            (".pdf", ".doc", ".docx", ".xls", ".xlsx")
        ):
            continue

        searchable_text = (
            link_text + " " + parsed.path
        ).lower()

        score = sum(
            1 for keyword in LINK_KEYWORDS
            if keyword in searchable_text
        )

        if score > 0:
            links.append({
                "url": full_url,
                "link_text": link_text or full_url,
                "score": score
            })

    links.sort(key=lambda item: item["score"], reverse=True)

    unique_links = []
    seen_urls = set()

    for link in links:
        if link["url"] not in seen_urls:
            seen_urls.add(link["url"])
            unique_links.append(link)

    return unique_links[:MAX_LINKS_PER_SOURCE]


def extract_deadline_text(page_text):
    found_dates = []

    for keyword in DEADLINE_KEYWORDS:
        for match in re.finditer(
            re.escape(keyword),
            page_text,
            re.IGNORECASE
        ):
            start = max(0, match.start() - 100)
            end = min(len(page_text), match.end() + 250)

            context = page_text[start:end]

            for date_match in DATE_PATTERN.finditer(context):
                date_text = date_match.group(0)

                if date_text not in found_dates:
                    found_dates.append(date_text)

    return found_dates


def looks_like_funding_call(page_text):
    text = page_text.lower()

    return any(
        keyword in text
        for keyword in CALL_KEYWORDS
    )


def is_generic_page(title, url):
    text = (title + " " + url).lower()

    return any(
        keyword in text
        for keyword in GENERIC_PAGE_KEYWORDS
    )


def collect_candidates(pages):
    candidates = []
    seen_urls = set()
    seen_titles = set()

    today = datetime.now(timezone.utc).date()

    for page in pages:
        if page.get("status") != "Fetched":
            continue

        title = page.get("page_title", "").strip()
        url = page.get("url", "").strip()
        page_text = page.get("page_text", "")

        if not title or not url:
            continue

        if is_generic_page(title, url):
            continue

        if not looks_like_funding_call(page_text):
            continue

        normalized_url = url.split("#")[0].rstrip("/").lower()
        normalized_title = re.sub(
            r"\s+", " ", title.lower()
        ).strip()

        if normalized_url in seen_urls:
            continue

        if normalized_title in seen_titles:
            continue

        deadline_dates = extract_deadline_text(page_text)

        candidates.append({
            "title": title,
            "agency": page.get("source", "Unknown"),
            "research_area": "Not extracted",
            "opening_date": "Not extracted",
            "deadline": (
                ", ".join(deadline_dates)
                if deadline_dates
                else "Not found"
            ),
            "funding_amount": "Not extracted",
            "eligibility": "Not extracted",
            "status": "Needs verification",
            "official_link": url,
            "last_verified": page.get("fetched_at", ""),
            "verification_note": (
                "Candidate identified from an official source. "
                "Deadline and open status must be checked manually."
            )
        })

        seen_urls.add(normalized_url)
        seen_titles.add(normalized_title)

    return candidates


def fetch_source_pages():
    sources = load_funding_sources()
    results = []

    headers = {
        "User-Agent": "ProjectAlphaFundingResearch/1.0"
    }

    with requests.Session() as session:
        session.headers.update(headers)

        for source in sources:
            print("Reading:", source["name"])

            try:
                main_page = fetch_page(session, source["url"])

                if main_page is None:
                    raise ValueError(
                        "Source did not return an HTML page"
                    )

                fetched_at = datetime.now(
                    timezone.utc
                ).isoformat()

                results.append({
                    "source": source["name"],
                    "url": main_page["url"],
                    "page_title": main_page["page_title"],
                    "status": "Fetched",
                    "fetched_at": fetched_at,
                    "page_text": main_page["page_text"][:10000]
                })

                relevant_links = find_relevant_links(
                    main_page["soup"],
                    main_page["url"]
                )

                for link in relevant_links:
                    try:
                        print(
                            "Reading linked page:",
                            link["link_text"]
                        )

                        linked_page = fetch_page(
                            session,
                            link["url"]
                        )

                        if linked_page is None:
                            continue

                        results.append({
                            "source": source["name"],
                            "url": linked_page["url"],
                            "page_title": linked_page["page_title"],
                            "status": "Fetched",
                            "fetched_at": datetime.now(
                                timezone.utc
                            ).isoformat(),
                            "page_text": linked_page["page_text"][:10000]
                        })

                    except requests.RequestException as error:
                        print(
                            "Could not read linked page:",
                            error
                        )

                print("Successfully read:", source["name"])

            except (requests.RequestException, ValueError) as error:
                results.append({
                    "source": source["name"],
                    "url": source["url"],
                    "status": "Failed",
                    "error": str(error)
                })

                print("Could not read:", source["name"])

    with open(OUTPUT_FILE, "w", encoding="utf-8") as file:
        json.dump(
            results,
            file,
            indent=4,
            ensure_ascii=False
        )

    candidates = collect_candidates(results)

    with open(CANDIDATE_FILE, "w", encoding="utf-8") as file:
        json.dump(
            candidates,
            file,
            indent=4,
            ensure_ascii=False
        )

    print("Page content saved to:", OUTPUT_FILE)
    print("Funding candidates saved to:", CANDIDATE_FILE)
    print("Candidates found:", len(candidates))


if __name__ == "__main__":
    fetch_source_pages()
