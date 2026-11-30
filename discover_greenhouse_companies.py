from __future__ import annotations

import json
import re
import time

import requests

# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------

# Seed list of candidate company names to test.
# Mix of confirmed Greenhouse users and reasonable guesses, weighted toward
# companies with active data teams.
CANDIDATE_COMPANY_NAMES = [
    
]

REQUEST_TIMEOUT = 10
REQUEST_DELAY = 0.3
OUTPUT_PATH = "greenhouse_companies_found.json"


# ---------------------------------------------------------------------------
# Token candidate generation
# ---------------------------------------------------------------------------

def generate_token_candidates(company_name: str) -> list[str]:

    # Generate plausible GH slugs for a company name

    base = re.sub(r"[^a-z0-9]", "", company_name.lower())

    candidates = [
        base,
        f"{base}careers",
        f"{base}hq",
        f"{base}inc",
        f"{base}jobs",
    ]

    # De-duplicate while preserving order.
    seen = set()
    unique_candidates = []
    for c in candidates:
        if c not in seen:
            seen.add(c)
            unique_candidates.append(c)

    return unique_candidates


# ---------------------------------------------------------------------------
# Probing
# ---------------------------------------------------------------------------

def probe_token(token: str) -> dict | None:
    """
    Check whether a Greenhouse board token is real by hitting the public
    jobs endpoint. Returns basic stats if it resolves, None otherwise.
    """
    url = f"https://boards-api.greenhouse.io/v1/boards/{token}/jobs"

    try:
        response = requests.get(url, timeout=REQUEST_TIMEOUT)
    except requests.RequestException:
        return None

    if response.status_code != 200:
        return None

    try:
        data = response.json()
    except ValueError:
        return None

    jobs = data.get("jobs", [])
    # A token can technically resolve with zero jobs. Still worth recording, but flagged.
    return {
        "token": token,
        "total_postings": len(jobs),
    }


def find_working_token(company_name: str) -> dict | None:
    """
    Try each candidate token for a company name in order, return the
    first one that resolves. Stops at the first hit. A company only
    has one real board, so no need to keep testing after a match.
    """
    for candidate in generate_token_candidates(company_name):
        result = probe_token(candidate)
        time.sleep(REQUEST_DELAY)
        if result is not None:
            result["company_name"] = company_name
            return result

    return None


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main() -> None:
    found = []
    not_found = []

    for name in CANDIDATE_COMPANY_NAMES:
        print(f"Probing: {name}")
        result = find_working_token(name)

        if result is None:
            print("  No working token found")
            not_found.append(name)
        else:
            print(f"  Found token '{result['token']}' — {result['total_postings']} postings")
            found.append(result)

    with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
        json.dump(found, f, indent=2, ensure_ascii=False)

    print(f"\n{len(found)} of {len(CANDIDATE_COMPANY_NAMES)} companies confirmed on Greenhouse")
    print(f"Saved to {OUTPUT_PATH}")

    if not_found:
        print("\nNo match (not on Greenhouse, or token guess missed):")
        for name in not_found:
            print(f"  - {name}")


if __name__ == "__main__":
    main()
