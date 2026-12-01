
import json
from pathlib import Path
from datetime import datetime, timezone

BASE_DIR = Path(__file__).parent
CANDIDATE_FILE = BASE_DIR / "funding_candidates.json"
FUNDING_FILE = BASE_DIR / "funding.json"


def load_candidates():
    if not CANDIDATE_FILE.exists():
        print("No candidate file found.")
        return []

    with open(CANDIDATE_FILE, "r", encoding="utf-8") as file:
        return json.load(file)


def verify_candidates():
    candidates = load_candidates()

    if not candidates:
        print("No funding candidates available.")
        return

    verified = []

    print("\nFunding candidates requiring verification:\n")

    for index, candidate in enumerate(candidates, start=1):
        print(f"{index}. {candidate.get('title', 'Untitled')}")
        print(f"Agency: {candidate.get('agency', 'Unknown')}")
        print(f"Deadline: {candidate.get('deadline', 'Not found')}")
        print(f"Official link: {candidate.get('official_link', '')}")
        print()

        answer = input(
            "Is this an officially confirmed OPEN funding call? (yes/no): "
        ).strip().lower()

        if answer == "yes":
            candidate["status"] = "Open"
            candidate["last_verified"] = datetime.now(
                timezone.utc
            ).isoformat()

            candidate["verification_note"] = (
                "Manually verified as open by the project administrator."
            )

            verified.append(candidate)

    with open(FUNDING_FILE, "w", encoding="utf-8") as file:
        json.dump(
            verified,
            file,
            indent=4,
            ensure_ascii=False
        )

    print("\nVerification completed.")
    print("Verified open opportunities:", len(verified))
    print("Saved to:", FUNDING_FILE)


if __name__ == "__main__":
    verify_candidates()
