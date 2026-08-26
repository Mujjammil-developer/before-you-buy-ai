import os
from dotenv import load_dotenv

load_dotenv()


class Config:
    """
    Every setting below is OPTIONAL. Leave any (or all) of them blank in
    your .env file and the corresponding pillar just gets skipped — nothing
    else in the app breaks. Fill in only the pillars you want:
      - Vision   -> AZURE_VISION_ENDPOINT / AZURE_VISION_KEY
      - Language -> AZURE_LANGUAGE_ENDPOINT / AZURE_LANGUAGE_KEY
      - Search   -> AZURE_SEARCH_ENDPOINT / AZURE_SEARCH_KEY / AZURE_SEARCH_INDEX
      - Speech   -> AZURE_SPEECH_KEY / AZURE_SPEECH_REGION
      - Decision -> no Azure key needed, this is decision_engine.py
    """

    AZURE_VISION_ENDPOINT = os.getenv("AZURE_VISION_ENDPOINT", "").strip()
    AZURE_VISION_KEY = os.getenv("AZURE_VISION_KEY", "").strip()

    AZURE_LANGUAGE_ENDPOINT = os.getenv("AZURE_LANGUAGE_ENDPOINT", "").strip()
    AZURE_LANGUAGE_KEY = os.getenv("AZURE_LANGUAGE_KEY", "").strip()

    AZURE_SEARCH_ENDPOINT = os.getenv("AZURE_SEARCH_ENDPOINT", "").strip()
    AZURE_SEARCH_KEY = os.getenv("AZURE_SEARCH_KEY", "").strip()
    AZURE_SEARCH_INDEX = os.getenv("AZURE_SEARCH_INDEX", "products").strip()

    AZURE_SPEECH_KEY = os.getenv("AZURE_SPEECH_KEY", "").strip()
    AZURE_SPEECH_REGION = os.getenv("AZURE_SPEECH_REGION", "").strip()

    # Fallback live web search, used only when the Azure Search catalog has no
    # good match. Bing Search API was retired by Microsoft in August 2025, so
    # this uses Google Custom Search JSON API instead (free tier: 100 queries/day).
    GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY", "").strip()
    GOOGLE_CSE_ID = os.getenv("GOOGLE_CSE_ID", "").strip()

    @classmethod
    def has_vision(cls):
        return bool(cls.AZURE_VISION_ENDPOINT and cls.AZURE_VISION_KEY)

    @classmethod
    def has_language(cls):
        return bool(cls.AZURE_LANGUAGE_ENDPOINT and cls.AZURE_LANGUAGE_KEY)

    @classmethod
    def has_search(cls):
        return bool(cls.AZURE_SEARCH_ENDPOINT and cls.AZURE_SEARCH_KEY and cls.AZURE_SEARCH_INDEX)

    @classmethod
    def has_speech(cls):
        return bool(cls.AZURE_SPEECH_KEY and cls.AZURE_SPEECH_REGION)

    @classmethod
    def has_web_fallback(cls):
        return bool(cls.GOOGLE_API_KEY and cls.GOOGLE_CSE_ID)
