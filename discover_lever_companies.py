from __future__ import annotations

import json
import re
import time

import requests

# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------

# Seed list of candidate company names. Confirmed real Lever customers
# are marked; everything else is a reasonable guess based on company
# size/profile (mid-size startups, fintech, crypto, health tech)
CANDIDATE_COMPANY_NAMES = [
    
]

REQUEST_TIMEOUT = 10
REQUEST_DELAY = 0.3
OUTPUT_PATH = "0 JobPostings/lever_companies_found.json"


# ---------------------------------------------------------------------------
# Slug candidate generation
# ---------------------------------------------------------------------------

def generate_slug_candidates(company_name: str) -> list[str]:

    # Generate plausible Lever slugs for a company name

    base = re.sub(r"[^a-z0-9]", "", company_name.lower())

    candidates = [
        base,
        f"{base}mobile",
        f"{base}hq",
        f"{base}inc",
        f"{base}careers",
    ]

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

def probe_slug(slug: str) -> dict | None:
    """Check whether a Lever slug is real by hitting the public postings endpoint."""
    url = f"https://api.lever.co/v0/postings/{slug}"
    params = {"mode": "json"}

    try:
        response = requests.get(url, params=params, timeout=REQUEST_TIMEOUT)
    except requests.RequestException:
        return None

    if response.status_code != 200:
        return None

    try:
        data = response.json()
    except ValueError:
        return None

    if not isinstance(data, list):
        return None

    return {"slug": slug, "total_postings": len(data)}


def find_working_slug(company_name: str) -> dict | None:
    """Try each candidate slug in order, return the first that resolves."""
    for candidate in generate_slug_candidates(company_name):
        result = probe_slug(candidate)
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
        result = find_working_slug(name)

        if result is None:
            print("  No working slug found")
            not_found.append(name)
        else:
            print(f"  Found slug '{result['slug']}' — {result['total_postings']} postings")
            found.append(result)

    with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
        json.dump(found, f, indent=2, ensure_ascii=False)

    print(f"\n{len(found)} of {len(CANDIDATE_COMPANY_NAMES)} companies confirmed on Lever")
    print(f"Saved to {OUTPUT_PATH}")

    if not_found:
        print("\nNo match (not on Lever, or slug guess missed):")
        for name in not_found:
            print(f"  - {name}")


if __name__ == "__main__":
    main()