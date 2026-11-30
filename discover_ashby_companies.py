from __future__ import annotations

import json
import re
import time

import requests

# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------

# Seed list of candidate company names.
# Skips companies already confirmed and seeded directly in
# scrape_ats_postings.py's ASHBY_COMPANY_SLUGS (openai, ramp, notion,
# deel, reddit, posthog, vercel, linear, multiverse, and the batch found
# via search-result verification) to avoid wasted probes on known hits.
CANDIDATE_COMPANY_NAMES = [
    
]

REQUEST_TIMEOUT = 10
REQUEST_DELAY = 0.3
OUTPUT_PATH = "ashby_companies_found.json"


# ---------------------------------------------------------------------------
# Slug candidate generation
# ---------------------------------------------------------------------------

def generate_slug_candidates(company_name: str) -> list[str]:

    # Generate plausible Ashby slugs for a company name

    base = re.sub(r"[^a-z0-9]", "", company_name.lower())
    hyphenated = re.sub(r"[^a-z0-9]+", "-", company_name.lower()).strip("-")

    candidates = [
        base,
        hyphenated,
        f"{base}ai",
        f"{base}hq",
        f"{base}inc",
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
    """Check whether an Ashby slug is real by hitting the public posting-api endpoint."""
    url = f"https://api.ashbyhq.com/posting-api/job-board/{slug}"
    params = {"includeCompensation": "true"}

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

    jobs = data.get("jobs")
    if jobs is None:
        return None

    return {"slug": slug, "total_postings": len(jobs)}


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

    print(f"\n{len(found)} of {len(CANDIDATE_COMPANY_NAMES)} companies confirmed on Ashby")
    print(f"Saved to {OUTPUT_PATH}")

    if not_found:
        print("\nNo match (not on Ashby, or slug guess missed):")
        for name in not_found:
            print(f"  - {name}")


if __name__ == "__main__":
    main()
