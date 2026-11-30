"""
scrape_ats_postings.py

Pulls job postings from public ATS APIs Greenhouse, Lever, and Ashby;
and normalizes them into a common schema.

All three platforms expose public, unauthenticated JSON endpoints for
any company's job board, since companies want their listings to be
crawlable. No scraping, no auth, no rate-limit dodging needed.
"""

from __future__ import annotations

import json
import time
from datetime import datetime, timezone

import requests

# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------

# Greenhouse board token = the "boards.greenhouse.io/<TOKEN>" slug.
# Lever company slug = the "jobs.lever.co/<SLUG>" slug.
# Ashby company slug = the "jobs.ashbyhq.com/<SLUG>" slug.
GREENHOUSE_BOARD_TOKENS = [
    "Figma",
    "Databricks",
    "GitLab",
    "HelloFresh",
    "Celonis",
    "SumUp",
    "Doctolib",
    "Automattic",
    "Instacart",
    "Affirm",
    "Brex",
    "Asana",
    "Webflow",
    "ABC",
    "Fox",
    "TripAdvisor",
    "The New York Times",
    "Forbes",
    "Squarespace",
    "Gusto",
    "Mercury",
    "Carta",
    "Amplitude",
    "Mixpanel",
    "Postman",
    "Vercel",
    "Airtable",
    "Calendly",
    "Duolingo",
    "Coursera",
    "ScaleAI",
    "Anthropic",
    "Dataiku",
    "Fivetran",
    "SigmaComputing",
    "Samsara",
    "Flexport",
    "Faire",
    "Monzo",
    "N26",
    "Nubank",
    "SoFi",
    "Betterment",
    "Wealthfront",
    "Glossier",
    "Marqeta",
    "Bill",
    "Melio",
    "Current",
    "Upstart",
    "Block",
    "Highnote",
    "Alloy",
    "Forter",
    "OneTrust",
    "BigID",
    "Wiz",
    "OrcaSecurity",
    "Fireblocks",
    "Ripple",
    "Gemini",
    "BitGo",
    "Consensys",
    "Talkspace",
    "Calm",
    "CloverHealth",
    "MavenClinic",
    "Forward",
    "OneMedical",
    "Tia",
    "Truepill",
    "FlatironHealth",
    "Komodo Health",
    "Cohere Health",
    "Zocdoc",
    "ModernHealth",
    "Netlify",
    "PlanetScale",
    "LaunchDarkly",
    "NewRelic",
    "Honeycomb",
    "Grafana Labs",
    "Imply",
    "StarTree",
    "Comet",
    "TogetherAI",
    "InflectionAI",
    "StabilityAI",
    "Klaviyo",
    "Attentive",
    "Postscript",
    "ShipBob",
    "Narvar",
    "Route",
    "AfterShip",
    "Yotpo",
    "Bloomreach",
    "Algolia",
    "Contentful",
    "Storyblok",
    "Justworks",
    "Remote.com",
    "Culture Amp",
    "Lattice",
    "Handshake",
    "ZipRecruiter",
    "Twitch",
    "Roblox",
    "Medium",
    "BuzzFeed",
    "VoxMedia",
    "Axios",
    "venturewell",
    "ebury",
    "datacamp",
    "projectaservicesgmbhcokg",
    "moniepoint",
    "cognite",
    "psgconsults",
    "nex",
    "machinifyinc",
    "truebill",
    "simpletechnologysolutions",
    "ecoatmgazelle",
    "kargo22",
    "correlationone",
    "fieldwire",
    "pinterest",
    "ardentmc",
    "dominodatalab",
    "similarweb",
    "figma",
    "healthverity",
    "nebius",
    "inovalon",
    "ridgeline",
    "samsara",
    "roku",
    "hextechnologies",
    "smxtech",
    "andurilindustries",
    "northbeam",
    "emergentlabsinc",
    "array",
    "faire",
    "trustpilot",
    "lyft",
    "avepoint",
    "ixllearning",
    "discord",
    "empowerpharmacy",
    "orium",
    "wing",
    "supermetricsoy",
    "wizinc",
    "bitwarden",
    "careem",
    "eositsolutions",
    "appsflyer",
    "upstart",
    "wargamingen",
    "cribl",
    "abnormalsecurity",
    "dropbox",
    "charliehealth",
    "majorleaguebaseball",
    "hubspotjobs",
    "bursonglobalcareers",
    "feedzai",
    "elevatebio",
    "kaizengaming",
    "intersystems",
    "linqia",
    "ensono",
    "innodatainc",
    "codeandtheory",
    "ivalua",
    "elastic",
    "datadog",
    "flix",
    "pubmatic",
    "materialbank",
    "jumptrading",
    "peloton",
    "ithaka",
    "rubrik",
    "liaisoninternational",
    "helsing",
    "hover",
    "pindropsecurity",
    "sweetgreen",
    "prolificacademicltd",
    "saltsecurity",
    "ogilvy",
    "robinhood",
    "decisions",
    "hellofresh",
    "stepmobile",
    "captiveaire",
    "nexhealth",
    "getyourguide",
    "brex",
    "mongodb",
    "axiomtalentplatform",
    "cordance",
    "monks",
    "waverlyadvisorsllc",
    "coherentsolutions",
    "workato",
    "airbnb",
    "cookunity",
    "gigs",
    "stripe",
    "catonetworks",
    "akunacapital",
    "oddball",
    "ripple",
    "stackadapt",
    "taboola",
    "lenusehealth",
    "launchpotato",
    "xbiglylabs",
    "soldejaneiro",
    "dlhcorporation",
    "gallup",
    "rdccareers",
    "appsflyer",
    "instacart",
    "rewardsnetwork",
    "lilasciences",
    "nansen",
    "tatari",
    "cognism",
    "zoominfo",
    "prenuvo",
    "imc",
    "grvty",
    "interworks",
    "technologyadvice",
    "morsecorp",
    "ebury",
    "540",
    "capitalontap",
    "robotsandpencils",
    "adyen",
    "trgscreen",
    "legendcareers",
    "teachablecareers",
    "expertnetwork",
    "tenableinc",
    "geniussportssn",
    "abinbev",
    "capco",
    "entradatherapeutics",
    "point72",
    "twilio",
    "super",
    "vailexa",
    "impacttech",
    "inmarket",
    "knowbe4",
    "unlockhealth",
    "reddit",
    "linkedin",
    "applovin",
    "later",
    "datacor",
    "cognite",
    "telixus",
    "bugcrowd",
    "chime",
    "sezzleinternships",
    "ascend21",
    "gomotive",
    "erasca",
    "themotleyfool",
    "mozilla",
    "thinkacademyus",
    "remotecom",
    "pathward",
    "fleetio",
    "worldquant",
    "feverup",
    "aperiasolutions",
    "givewell",
    "dept",
    "stubhubinc",
    "pingidentity",
    "redcellpartners",
    "beamhealthcare",
    "kunai",
    "coinbase",
    "rlsbio",
    "toast"
]

LEVER_COMPANY_SLUGS = [
    "MoonPay",
    "Plaid",
    "Kraken",
    "Ro",
    "Carbon Health",
    "Lyra Health",
    "Included Health",
    "Secureframe",
    "Velocity Global",
    "15Five",
    "Whoop",
    "Alloy",
    "Increase",
    "Emburse",
    "Neon",
    "LogRocket",
    "Anyscale",
    "Loop Returns",
    "Xsolla",
    "Portcast",
    "Aleph",
    "Jobgether",
    "Netomi",
    "Binance",
    "Zerocarbonsystems",
    "Oowlish",
    "Finn",
    "Meds",
    "Filevine",
    "Kpler",
    "Lodgify",
    "Gopuff",
    "Amarbank",
    "Allegiantair",
    "Nium",
    "Thunkable",
    "Sunwatercapital",
    "Bluesight",
    "Farfetch",
    "Gridware",
    "Pigment",
    "Contentsquare",
    "Metergysolutions",
    "Mable",
    "Rover",
    "Luxurypresence",
    "Omnidian",
    "veeva",
    "tala",
    "ttecdigital",
    "openx",
    "truezerotech",
    "economicmodeling",
    "zoox",
    "octoenergy",
    "crypto",
    "webfx",
    "jumpcloud",
    "wwprosolutions",
    "hevodata",
    "bigblue",
    "weloglobal",
    "blablacar",
    "truetandem",
    "bpmcpa",
    "teramind",
    "airalo",
    "aipconnect",
    "overmind",
    "lalamove",
    "theinformationlab",
    "ibility",
    "ppgny",
    "scottlogic",
    "paytm",
    "steerbridge",
    "analyticpartners",
    "qonto",
    "fampay",
    "h1",
    "kyivstar",
    "biocatch",
    "certik",
    "greenlight",
    "brevo",
    "bhvr",
    "radformation",
    "totalsystech",
    "storiogroup",
    "ciandt",
]

ASHBY_COMPANY_SLUGS = [
    "openai",
    "notion",
    "deel",
    "reddit",
    "posthog",
    "vercel",
    "multiverse",
    "meridianlink",
    "crewcarbon",
    "satispay",
    "magentic",
    "kairon-health",
    "minerva",
    "statista",
    "jump-app",
    "lindy",
    "happyrobot.ai",
    "graphite",
    "Runway",
        "Modal",
        "Baseten",
        "Hex",
        "Hightouch",
        "atlan",
        "ycombinator",
        "y-combinator",
        "Watershed",
        "Merge",
        "Nylas",
        "Clerk",
        "WorkOS",
        "Resend",
        "Temporal",
        "Airbyte",
        "Prefect",
        "Replit",
        "Cursor",
        "Harvey",
        "Writer",
        "Synthesia",
        "ElevenLabs",
        "Pika",
        "Lumaai",
        "Cognition",
        "Poolside",
        "Roboflow",
        "Encord",
        "fiddler-ai",
        "braintrust",
        "langchain",
        "llamaIndex",
        "pinecone",
        "weaviate",
        "unstructured",
        "assembledhq",
        "vanta",
        "drata",
        "doppler",
        "warp",
        "raycast",
        "linear",
    "unlearn",
    "forus",
    "mercor",
    "ramp",
    "triumph-arcade",
    "sunset",
    "partiful",
    "sciemo",
    "bedrock-robotics",
    "cohere",
    "parafin",
    "tonal",
    "amplify",
    "kalshi",
    "crusoe",
    "january",
    "april",
    "august",
    "sunday",
    "socure",
    "headway",
    "gamma",
    "clair",
    "abridge",
    "hang",
    "quora",
    "arq",
    "openrouter",
    "valence",
    "jobs-valence",
    "haydenai",
    "rox-data-corp",
    "reflow",
    "suno",
    "agentio",
    "koahlabs",
    "nexxen",
    "imprint",
    "probablygenetic",
    "talkiatry",
    "zip",
    "neo-tax",
    "ironcladhq",
    "middesk",
    "sift",
    "bumble",
    "brigit",
    "coreflow",
    "adonis",
    "sentilink",
    "pearlhealth",
    "helion",
    "wealthsimple",
    "abound",
    "chattermill",
    "echo-consulting-group",
    "rula",
    "flaglerhealth",
    "nelo",
    "arena",
    "terac",
    "shoponpickle",
    "revenuecat",
    "mudflap",
    "polarsteps",
    "agzen",
    "claylabs",
    "nerdwallet",
    "optimum",
    "qed-ai",
    "sardine",
    "biggergames",
    "skelar",
    "sprinter-health",
    "sleeper",
    "traba",
    "neon",
    "empirical-security",
    "dex",
    "fundamental",
    "maintainx",
    "jane",
    "dailypay",
    "sarvam",
    "faculty",
    "netspend-careers-page",
    "character",
    "zedfinancial",
    "mdcalc",
    "incrmntal",
    "healthleap",
    "neara",
    "lendable",
    "outtake",
    "strava",
    "aven",
    "handshake",
    "tilthq",
    "constructor",
    "tavily",
    "audiohook",
    "trm-labs",
    "dyneti",
    "nash",
    "carwow",
    "phantom",
    "tarro",
    "e-source",
    "thyme-care",
    "g2",
    "epistemix",
    "paradigm-health",
    "vibe",
    "justplay-gmbh",
    "gen-digital",
    "zoomlogi",
    "polymarket",
    "calibrax",
    "scribdinc",
    "spade",
    "relay",
    "floatme",
    "almedia",
    "profound",
    "hadrian-automation",
    "perplexity",
    "goodie-ai",
    "lovable",
    "acorns",
    "brightwheel",
    "assured",
    "virtahealth",
    "grow-therapy",
    "numeral",
    "relayfi",
    "tremendous",
    "confido",
    "counsel",
    "kraken",
    "andela",
    "cardless",
    "pear-vc",
    "collective",
    "glow",
    "1password",
    "atlas",
    "atlys",
    "sanity",
    "chalk",
    "camber",
    "joko",
    "cartesia",
    "encord",
    "broccoli",
    "simile",
    "sesame",
    "mai",
    "arizent",
    "reflectionai",
    "alchemy",
    "sunset",
    "treeswift",
    "versemedical",
    "base-power",
    "exa",
    "medscout",
    "mapbox",
    "openart",
    "arlo",
    "whoop",
    "outpost",
    "forus",
    "david-ai",
    "permute",
    "runpod",
    "openrouter",
    "permutive",
    "brightwheel",
    "proterahealth",
    "echo-consulting-group",
    "lumin-digital",
    "rogo",
    "decagon",
    "teleskope",
    "atg",
    "mercor",
    "herondata",
    "tigerdata",
    "statista",
    "anyscale",
    "camber",
    "zip",
    "nuna",
    "odyssey",
    "vivian-health",
    "physicalintelligence",
    "bedrock-robotics",
    "aios",
    "astera",
    "wagmo",
    "chaidiscovery",
    "hebbia-ai",
    "sagecare",
    "outmarket",
    "wrapbook",
    "cuspai",
    "siftstack",
    "midnite",
    "rox-data-corp",
    "eightsleep",
    "voxel",
    "periodic-labs",
    "blackbird-labs-inc",
    "perk",
    "tonal",
    "deepgram",
    "firststreet",
    "valon",
    "change",
    "dyna-robotics",
    "poshmark",
    "dataro",
    "hims-and-hers",
    "clarium",
    "qualified-health-pbc",
    "primer",
    "typesafe-ai",
    "global-x-etfs",
    "neko-health",
    "payabli",
    "techtorch",
    "leandata",
    "goventi",
    "hinge-health",
    "eleve-talent",
    "polarsteps",
    "gitbook",
    "skimmer",
    "composio",
    "sunday-natural",
    "runway-ml",
    "hazel",
    "pythnetwork",
    "neonredwood",
    "noibu"
]

# Only keep postings whose title matches one of these (case-insensitive).
# List is kept loose here. There are those uncategorized ones down there
TITLE_KEYWORDS = [
    "data analyst",
    "data scientist",
    "data engineer",
    "data architect",
    "analytics engineer",
    "machine learning engineer",
    "marketing analyst",
    "bi analyst",
    "business intelligence",
    "reporting analyst",
    "insights analyst",
    "data analytics",
    "data science",
    "machine learning science",
    "machine learning scientist",
    "ai scientist",
    "ai science",
    "ai engineer",
    "data engineering",
    "data platform engineer",
    "data infrastructure engineer",
    "etl developer",
    "mlops engineer",
    "data viz",
    "data visualization",
    "data visualizations",
    "database admin",
    "data librarian",   #uncategorized, but still within the data field
    "data archivist",   #uncategorized, but still within the data field
    "data steward",     #uncategorized, but still within the data field
    "data journalist",  #uncategorized, but still within the data field
    "data migration",   #uncategorized, but still within the data field
    "data & analytics"
]

REQUEST_TIMEOUT = 15  # seconds
REQUEST_DELAY = 0.5   # seconds between requests, to be a polite client

OUTPUT_PATH = "0 JobPostings/postings_raw.json"


# ---------------------------------------------------------------------------
# Greenhouse
# ---------------------------------------------------------------------------

def fetch_greenhouse_postings(board_token: str) -> list[dict]:
    """
    Fetch all postings for one company's Greenhouse board.

    Greenhouse's public job board API returns every open posting in one
    call, including full HTML content when content=true is passed.
    Docs: https://developers.greenhouse.io/job-board.html
    """
    url = f"https://boards-api.greenhouse.io/v1/boards/{board_token}/jobs"
    params = {"content": "true"}

    response = requests.get(url, params=params, timeout=REQUEST_TIMEOUT)
    response.raise_for_status()
    data = response.json()

    postings = []
    for job in data.get("jobs", []):
        postings.append({
            "source": "greenhouse",
            "company": board_token,
            "title": job.get("title", ""),
            "location": (job.get("location") or {}).get("name", ""),
            "date_posted": job.get("updated_at", ""),
            "description_html": job.get("content", ""),
            "url": job.get("absolute_url", ""),
            "posting_id": str(job.get("id", "")),
        })

    return postings


# ---------------------------------------------------------------------------
# Lever
# ---------------------------------------------------------------------------

def fetch_lever_postings(company_slug: str) -> list[dict]:
    """
    Fetch all postings for one company's Lever board.

    Lever's public postings API returns full posting content in one call.
    Docs: https://github.com/lever/postings-api
    """
    url = f"https://api.lever.co/v0/postings/{company_slug.lower().strip()}"
    params = {"mode": "json"}

    response = requests.get(url, params=params, timeout=REQUEST_TIMEOUT)
    response.raise_for_status()
    data = response.json()

    postings = []
    for job in data:
        categories = job.get("categories", {}) or {}
        lists = job.get("lists", []) or []
        # Lever splits description into a free-text blob plus structured
        # "lists" (commonly Requirements / Preferred / Responsibilities).
        # Concatenate list sections into the description so downstream
        # skill-extraction sees everything in one place.
        list_text = "\n".join(
            f"{item.get('text', '')}\n{item.get('content', '')}"
            for item in lists
        )
        full_description = f"{job.get('descriptionPlain', '')}\n{list_text}"

        postings.append({
            "source": "lever",
            "company": company_slug,
            "title": job.get("text", ""),
            "location": categories.get("location", ""),
            "date_posted": job.get("createdAt", ""),
            "description_html": full_description,
            "url": job.get("hostedUrl", ""),
            "posting_id": str(job.get("id", "")),
        })

    return postings


# ---------------------------------------------------------------------------
# Ashby
# ---------------------------------------------------------------------------

def fetch_ashby_postings(company_slug: str) -> list[dict]:
    """
    Fetch all postings for one company's Ashby board.

    Ashby's public posting API returns every open posting in one call,
    with full HTML/plain-text description content already included; there's
    no separate "content=true" flag needed like Greenhouse.
    Docs: https://developers.ashbyhq.com/docs/public-job-posting-api

    Note: publishedAt arrives as an ISO 8601 string already (unlike
    Lever, which sometimes sends epoch milliseconds), so it passes
    through normalize_date() unchanged.
    """
    url = f"https://api.ashbyhq.com/posting-api/job-board/{company_slug.lower().strip()}"
    params = {"includeCompensation": "true"}

    response = requests.get(url, params=params, timeout=REQUEST_TIMEOUT)
    response.raise_for_status()
    data = response.json()

    postings = []
    for job in data.get("jobs", []):
        postings.append({
            "source": "ashby",
            "company": company_slug,
            "title": job.get("title", ""),
            "location": job.get("location", ""),
            "date_posted": job.get("publishedAt", ""),
            "description_html": job.get("descriptionHtml") or job.get("descriptionPlain", ""),
            "url": job.get("jobUrl", ""),
            "posting_id": str(job.get("id", "")),
        })

    return postings


# ---------------------------------------------------------------------------
# Filtering / normalization / dedup helpers
# ---------------------------------------------------------------------------

def title_matches_target_roles(title: str) -> bool:
    title_lower = title.lower()
    return any(keyword in title_lower for keyword in TITLE_KEYWORDS)


def normalize_date(raw_date) -> str:
    """
    Greenhouse, Lever, and Ashby all return dates slightly differently.
    And Lever itself is inconsistent, sometimes sending epoch
    milliseconds as an actual JSON number (int/float) and sometimes as
    a numeric string. Handles all cases so this doesn't cause a crash.
    """
    if raw_date is None or raw_date == "":
        return ""

    # Lever: epoch milliseconds as an actual int/float.
    if isinstance(raw_date, (int, float)):
        dt = datetime.fromtimestamp(raw_date / 1000, tz=timezone.utc)
        return dt.isoformat()

    # Lever: epoch milliseconds as a numeric string.
    if isinstance(raw_date, str) and raw_date.isdigit():
        dt = datetime.fromtimestamp(int(raw_date) / 1000, tz=timezone.utc)
        return dt.isoformat()

    # Greenhouse and Ashby: already an ISO string. just pass it through.
    return raw_date


def deduplicate_companies(company_list: list[str], platform_name: str) -> list[str]:
    """
    Remove duplicate company entries from a config list, case- and
    whitespace-insensitive so "Cloudflare" and "cloudflare" (or a
    literal repeat like "Rover" showing up twice) only get scraped once.

    Keeps the FIRST occurrence's exact casing/spelling and drops any
    later duplicate, rather than silently overwriting so that which one
    survives is predictable: whichever appears first in the list.

    Prints what it removed so duplicates don't vanish invisibly.
    I can still double-check to make sure it didn't false-flag 
    two companies with similar names
    """
    seen: set[str] = set()
    deduped: list[str] = []
    removed: list[str] = []

    for name in company_list:
        key = name.strip().lower()
        if key in seen:
            removed.append(name)
            continue
        seen.add(key)
        deduped.append(name)

    if removed:
        print(f"  Removed {len(removed)} duplicate {platform_name} entries: {', '.join(removed)}")

    return deduped


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main() -> None:
    print("Checking for duplicate companies in each config list...")
    greenhouse_tokens = deduplicate_companies(GREENHOUSE_BOARD_TOKENS, "Greenhouse")
    lever_slugs = deduplicate_companies(LEVER_COMPANY_SLUGS, "Lever")
    ashby_slugs = deduplicate_companies(ASHBY_COMPANY_SLUGS, "Ashby")

    all_postings = []

    for token in greenhouse_tokens:
        print(f"Fetching Greenhouse board: {token}")
        try:
            postings = fetch_greenhouse_postings(token)
        except requests.RequestException as e:
            print(f"  Skipped {token} — request failed: {e}")
            continue

        matched = [p for p in postings if title_matches_target_roles(p["title"])]
        print(f"  {len(postings)} total postings, {len(matched)} matched target roles")
        all_postings.extend(matched)
        time.sleep(REQUEST_DELAY)

    for slug in lever_slugs:
        print(f"Fetching Lever board: {slug}")
        try:
            postings = fetch_lever_postings(slug)
        except requests.RequestException as e:
            print(f"  Skipped {slug} — request failed: {e}")
            continue

        matched = [p for p in postings if title_matches_target_roles(p["title"])]
        print(f"  {len(postings)} total postings, {len(matched)} matched target roles")
        all_postings.extend(matched)
        time.sleep(REQUEST_DELAY)

    for slug in ashby_slugs:
        print(f"Fetching Ashby board: {slug}")
        try:
            postings = fetch_ashby_postings(slug)
        except requests.RequestException as e:
            print(f"  Skipped {slug} — request failed: {e}")
            continue

        matched = [p for p in postings if title_matches_target_roles(p["title"])]
        print(f"  {len(postings)} total postings, {len(matched)} matched target roles")
        all_postings.extend(matched)
        time.sleep(REQUEST_DELAY)

    for posting in all_postings:
        posting["date_posted"] = normalize_date(posting["date_posted"])

    with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
        json.dump(all_postings, f, indent=2, ensure_ascii=False)

    print(f"\nSaved {len(all_postings)} matched postings to {OUTPUT_PATH}")


if __name__ == "__main__":
    main()