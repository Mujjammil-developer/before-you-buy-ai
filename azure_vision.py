"""
PILLAR: Vision

Calls Azure AI Vision's 'Analyze Image' REST API to get a caption and tags
for an uploaded product photo. Completely optional — if
AZURE_VISION_ENDPOINT / AZURE_VISION_KEY aren't set, analyze_image() simply
returns None and the app falls back to whatever the user typed into the form.
"""

import requests
from config import Config


def analyze_image(image_bytes):
    """
    Returns a dict like:
        {"caption": "a laptop on a desk", "tags": ["laptop", "computer", "desk"], "confidence": 91}
    or None if Vision isn't configured or the call fails for any reason.
    """
    if not Config.has_vision():
        return None

    endpoint = Config.AZURE_VISION_ENDPOINT.rstrip("/")
    url = f"{endpoint}/vision/v3.2/analyze"
    params = {"visualFeatures": "Tags,Description,Categories"}
    headers = {
        "Ocp-Apim-Subscription-Key": Config.AZURE_VISION_KEY,
        "Content-Type": "application/octet-stream",
    }

    try:
        response = requests.post(url, params=params, headers=headers, data=image_bytes, timeout=10)
        response.raise_for_status()
        data = response.json()

        description = data.get("description", {})
        captions = description.get("captions", [])
        caption = captions[0]["text"] if captions else None
        confidence = round(captions[0]["confidence"] * 100) if captions else None
        tags = [t["name"] for t in data.get("tags", [])][:8]

        if not caption and not tags:
            return None

        return {
            "caption": caption,
            "tags": tags,
            "confidence": confidence,
        }
    except Exception:
        # Any failure (network, bad key, quota, etc.) is treated as "no data available".
        return None
