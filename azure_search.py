"""
PILLAR: Search

Finds alternative/related products to show alongside the verdict.

Order of operations:
1. Try the Azure AI Search catalog (fast, structured, has real prices/ratings).
2. If that returns nothing usable, fall back to a live Google web search
   (Bing Search API was retired by Microsoft in Aug 2025, so this uses
   Google Custom Search JSON API instead).
3. If neither is configured, return an empty list — the app still works,
   it just won't show an alternatives section.

Every network call here is wrapped so a failure (bad key, quota, timeout,
no internet) never breaks the results page — it just falls through to the
next option or an empty list.
"""

import requests
from config import Config

AZURE_API_VERSION = "2023-11-01"


def _search_azure_catalog(category, purpose, budget, exclude_name=None, top=5):
    if not Config.has_search():
        return []

    endpoint = Config.AZURE_SEARCH_ENDPOINT.rstrip("/")
    url = f"{endpoint}/indexes/{Config.AZURE_SEARCH_INDEX}/docs/search?api-version={AZURE_API_VERSION}"
    headers = {"Content-Type": "application/json", "api-key": Config.AZURE_SEARCH_KEY}

    query_text = " ".join(part for part in [category, purpose.replace("-", " ") if purpose else ""] if part).strip()
    body = {
        "search": query_text or "*",
        "top": top,
        "queryType": "simple",
    }

    # Give a generous price ceiling (30% above budget) so useful nearby options
    # still surface instead of only showing options far under budget.
    if budget:
        body["filter"] = f"price le {round(budget * 1.3)}"

    try:
        response = requests.post(url, headers=headers, json=body, timeout=10)
        response.raise_for_status()
        data = response.json()
        results = []
        for doc in data.get("value", []):
            if exclude_name and doc.get("name", "").strip().lower() == exclude_name.strip().lower():
                continue
            results.append({
                "name": doc.get("name"),
                "brand": doc.get("brand"),
                "category": doc.get("category"),
                "price": doc.get("price"),
                "rating": doc.get("rating"),
                "description": doc.get("description"),
                "url": None,
                "source": "catalog",
            })
        return results[:top]
    except Exception:
        return []


def _search_web_fallback(product_name, category, top=5):
    if not Config.has_web_fallback():
        return []

    query = f"{product_name} {category} alternatives buy online".strip()
    url = "https://www.googleapis.com/customsearch/v1"
    params = {
        "key": Config.GOOGLE_API_KEY,
        "cx": Config.GOOGLE_CSE_ID,
        "q": query,
        "num": min(top, 10),
    }

    try:
        response = requests.get(url, params=params, timeout=10)
        response.raise_for_status()
        data = response.json()
        results = []
        for item in data.get("items", [])[:top]:
            results.append({
                "name": item.get("title"),
                "brand": None,
                "category": category,
                "price": None,
                "rating": None,
                "description": item.get("snippet"),
                "url": item.get("link"),
                "source": "web",
            })
        return results
    except Exception:
        return []


def get_alternatives(product, requirements):
    """
    product: dict with name, category, price
    requirements: dict with budget, purpose
    Returns (alternatives: list[dict], source: "catalog" | "web" | None)
    """
    category = product.get("category", "")
    purpose = requirements.get("purpose", "")
    budget = requirements.get("budget", 0)
    name = product.get("name", "")

    catalog_results = _search_azure_catalog(category, purpose, budget, exclude_name=name)
    if catalog_results:
        return catalog_results, "catalog"

    web_results = _search_web_fallback(name, category)
    if web_results:
        return web_results, "web"

    return [], None
