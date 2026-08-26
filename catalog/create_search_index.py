"""
Run this ONCE to create the Azure AI Search index that the app queries for
alternative products. Reads AZURE_SEARCH_ENDPOINT / AZURE_SEARCH_KEY /
AZURE_SEARCH_INDEX from your .env.

Usage:
    python catalog/create_search_index.py
"""
import os
import sys
import requests
from dotenv import load_dotenv

load_dotenv()

ENDPOINT = os.getenv("AZURE_SEARCH_ENDPOINT", "").strip().rstrip("/")
KEY = os.getenv("AZURE_SEARCH_KEY", "").strip()
INDEX_NAME = os.getenv("AZURE_SEARCH_INDEX", "products").strip()
API_VERSION = "2023-11-01"

if not (ENDPOINT and KEY and INDEX_NAME):
    sys.exit("Missing AZURE_SEARCH_ENDPOINT / AZURE_SEARCH_KEY / AZURE_SEARCH_INDEX in .env")

index_schema = {
    "name": INDEX_NAME,
    "fields": [
        {"name": "id", "type": "Edm.String", "key": True, "filterable": True},
        {"name": "name", "type": "Edm.String", "searchable": True, "filterable": True, "sortable": True},
        {"name": "brand", "type": "Edm.String", "searchable": True, "filterable": True},
        {"name": "category", "type": "Edm.String", "searchable": True, "filterable": True, "facetable": True},
        {"name": "price", "type": "Edm.Double", "filterable": True, "sortable": True, "facetable": True},
        {"name": "purpose_tags", "type": "Collection(Edm.String)", "searchable": True, "filterable": True},
        {"name": "description", "type": "Edm.String", "searchable": True},
        {"name": "rating", "type": "Edm.Double", "filterable": True, "sortable": True},
        {"name": "image_url", "type": "Edm.String", "searchable": False, "filterable": False},
    ],
}

url = f"{ENDPOINT}/indexes/{INDEX_NAME}?api-version={API_VERSION}"
headers = {"Content-Type": "application/json", "api-key": KEY}

response = requests.put(url, headers=headers, json=index_schema, timeout=15)

if response.status_code in (200, 201):
    print(f"Index '{INDEX_NAME}' created/updated successfully.")
else:
    print(f"Failed ({response.status_code}): {response.text}")
