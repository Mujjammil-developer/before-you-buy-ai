"""
PILLAR: Language

Turns a free-text "what do you need?" query (typed, or transcribed from
Speech) into structured intent: a budget, a purpose, and a list of key
phrases.

Two layers, and both run independently:
  1. Local heuristics (regex + keyword matching) for budget and purpose —
     these always run, no Azure key required, so the app is useful even
     with zero configuration.
  2. Azure AI Language's Key Phrase Extraction REST API for a richer list
     of key phrases to show the user what the app picked up on. Optional —
     if AZURE_LANGUAGE_ENDPOINT / AZURE_LANGUAGE_KEY aren't set, this list
     is just empty and nothing else breaks.
"""

import re
import requests
from config import Config

# Maps everyday words to the purpose values recommendation/decision_engine.py
# understands. Order matters a little (first match wins) but overlaps are rare.
PURPOSE_KEYWORDS = {
    "gaming": "gaming",
    "game": "gaming",
    "college": "study-education",
    "school": "study-education",
    "study": "study-education",
    "education": "study-education",
    "student": "study-education",
    "office": "work-professional",
    "professional": "work-professional",
    "work": "work-professional",
    "business": "business-commercial",
    "commercial": "business-commercial",
    "gift": "gift",
    "fitness": "health-fitness",
    "workout": "health-fitness",
    "health": "health-fitness",
    "hobby": "hobby-recreational",
    "recreational": "hobby-recreational",
    "travel": "travel-outdoor",
    "outdoor": "travel-outdoor",
    "trip": "travel-outdoor",
    "content": "creative-content",
    "creative": "creative-content",
    "editing": "creative-content",
    "resale": "investment-resale",
    "invest": "investment-resale",
    "security": "safety-security",
    "safety": "safety-security",
    "renovation": "renovation-construction",
    "construction": "renovation-construction",
    "home": "home-living",
    "household": "home-living",
    "everyday": "personal-use",
    "personal": "personal-use",
}

_NUMBER_RE = re.compile(r"(\d[\d,]*(?:\.\d+)?)\s*(k|thousand|lakh|lakhs)?", re.IGNORECASE)


def _heuristic_budget(text):
    """Pulls the largest plausible money figure out of free text, e.g.
    'under 50k', '20000 rupees', '1.5 lakh' -> 50000, 20000, 150000."""
    best = 0
    for match in _NUMBER_RE.finditer(text):
        raw = match.group(1).replace(",", "")
        try:
            value = float(raw)
        except ValueError:
            continue
        unit = (match.group(2) or "").lower()
        if unit in ("k", "thousand"):
            value *= 1_000
        elif unit in ("lakh", "lakhs"):
            value *= 100_000
        value = int(value)
        if value > best:
            best = value
    return best


def _heuristic_purpose(text):
    text_low = text.lower()
    for keyword, purpose in PURPOSE_KEYWORDS.items():
        if keyword in text_low:
            return purpose
    return ""


def _azure_key_phrases(text):
    if not Config.has_language():
        return []

    endpoint = Config.AZURE_LANGUAGE_ENDPOINT.rstrip("/")
    url = f"{endpoint}/text/analytics/v3.1/keyPhrases"
    headers = {
        "Ocp-Apim-Subscription-Key": Config.AZURE_LANGUAGE_KEY,
        "Content-Type": "application/json",
    }
    body = {"documents": [{"id": "1", "language": "en", "text": text[:5120]}]}

    try:
        response = requests.post(url, headers=headers, json=body, timeout=10)
        response.raise_for_status()
        data = response.json()
        documents = data.get("documents", [])
        if documents:
            return documents[0].get("keyPhrases", [])
    except Exception:
        pass
    return []


def extract_intent(text):
    """
    text: free-form description of what the user needs, e.g.
        "I need a laptop under 50k for college and light gaming"

    Returns: {"budget": int, "purpose": str, "key_phrases": list[str]}
    Manual form fields (if the user also fills them in) should always win
    over this — treat this as a fallback / auto-fill, not an override.
    """
    text = (text or "").strip()
    if not text:
        return {"budget": 0, "purpose": "", "key_phrases": []}

    return {
        "budget": _heuristic_budget(text),
        "purpose": _heuristic_purpose(text),
        "key_phrases": _azure_key_phrases(text),
    }
