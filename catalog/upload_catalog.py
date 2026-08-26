"""
Run this AFTER create_search_index.py to push products/sample_catalog.json
into your Azure AI Search index. Re-run any time you edit the catalog file —
it upserts by 'id', so existing entries just get updated.

Usage:
    python catalog/upload_catalog.py
    python catalog/upload_catalog.py path/to/your_own_catalog.json
"""
import os
import sys
import json
import requests
from dotenv import load_dotenv

load_dotenv()

ENDPOINT = os.getenv("AZURE_SEARCH_ENDPOINT", "").strip().rstrip("/")
KEY = os.getenv("AZURE_SEARCH_KEY", "").strip()
INDEX_NAME = os.getenv("AZURE_SEARCH_INDEX", "products").strip()
API_VERSION = "2023-11-01"

if not (ENDPOINT and KEY and INDEX_NAME):
    sys.exit("Missing AZURE_SEARCH_ENDPOINT / AZURE_SEARCH_KEY / AZURE_SEARCH_INDEX in .env")

catalog_path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(
    os.path.dirname(__file__), "sample_catalog.json"
)

with open(catalog_path, "r", encoding="utf-8") as f:
    products = json.load(f)

# Azure Search wants each document tagged with an @search.action.
payload = {
    "value": [{**p, "@search.action": "mergeOrUpload"} for p in products]
}

url = f"{ENDPOINT}/indexes/{INDEX_NAME}/docs/index?api-version={API_VERSION}"
headers = {"Content-Type": "application/json", "api-key": KEY}

response = requests.post(url, headers=headers, json=payload, timeout=20)

if response.status_code in (200, 201):
    print(f"Uploaded {len(products)} products to '{INDEX_NAME}'.")
else:
    print(f"Failed ({response.status_code}): {response.text}")
