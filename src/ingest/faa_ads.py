"""Download FAA Airworthiness Directives for ATA 52 (Doors) from the Federal Register API."""
from pathlib import Path

import pandas as pd
import requests

API_URL = "https://www.federalregister.gov/api/v1/documents.json"
OUT_FILE = Path("data/raw/faa_ads_ata52.csv")

params = {
    "conditions[agencies][]": "federal-aviation-administration",
    "conditions[type][]": "RULE",                      # final ADs, not proposals
    "conditions[term]": '"Code 52, Doors"',            # the ATA 52 subject line
    "conditions[publication_date][gte]": "2020-01-01",
    "fields[]": ["document_number", "title", "publication_date",
                 "effective_on", "abstract", "html_url"],
    "per_page": 100,
    "order": "oldest",
}

# 1. Go through all pages
rows = []
page = 1
while True:
    params["page"] = page
    response = requests.get(API_URL, params=params, timeout=30)
    response.raise_for_status()               # stop if the server answered with an error
    data = response.json()

    rows.extend(data.get("results", []))
    print(f"Page {page}: {len(rows)} / {data.get('count')} documents")

    if not data.get("next_page_url"):
        break
    page += 1

# 2. Save
ads = pd.DataFrame(rows)
OUT_FILE.parent.mkdir(parents=True, exist_ok=True)
ads.to_csv(OUT_FILE, index=False)
print(f"\nSaved {len(ads)} ADs to {OUT_FILE}")

# 3. Quick look: ADs mentioning A321 and exits
mask = ads["abstract"].fillna("").str.contains("A321") & \
       ads["abstract"].fillna("").str.contains("exit", case=False)
print("\nA321 + exit ADs:")
print(ads.loc[mask, ["publication_date", "effective_on", "title"]].to_string(index=False))