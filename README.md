# Before You Buy AI

A Flask app that scores **any** product against your budget, condition, and
intended purpose, and gives a plain-language YES / MAYBE / NO verdict — built
around five coordinated Azure AI pillars.

## The five pillars

| Pillar | File | What it does |
|---|---|---|
| **Vision** | `azure_vision.py` | Captions and tags an uploaded product photo |
| **Language** | `azure_language.py` | Parses a free-text "what do you need?" query into a budget and purpose |
| **Speech** | `azure_speech.py` | Mic input (speech-to-text) for that query, and a "Listen to verdict" button (text-to-speech) |
| **Search** | `azure_search.py` | Finds alternative products — your Azure AI Search catalog first, live web search as fallback |
| **Decision** | `decision_engine.py` | Scores the product and produces the BUY / CONSIDER / AVOID verdict |

**Every pillar is optional.** Leave any (or all) of the keys in `.env` blank
and the app still runs end to end — it just skips that step. There is no
minimum configuration required.

## How a request flows

1. User speaks or types what they need (**Speech** → **Language**), optionally
   uploads a photo (**Vision**), and fills in whatever manual fields they want.
2. `app.py`'s `/analyze` route merges all of that into one `requirements` +
   `product` pair — manual fields always win over what Language guessed.
3. **Decision** scores it and produces a verdict.
4. **Search** looks for alternatives to show alongside the verdict.
5. The results page can also read the verdict aloud via **Speech**.

## Run

1. Create a virtual environment.
2. Install dependencies: `pip install -r requirements.txt`
3. Copy `.env.example` to `.env` and fill in whichever pillars you want.
4. Run: `python app.py`
5. Open `http://127.0.0.1:5000`

## Setting up each pillar

### Vision
Fill in `AZURE_VISION_ENDPOINT` / `AZURE_VISION_KEY` from an Azure AI Vision
resource. An uploaded photo will get an AI caption + tags shown under the
product card.

### Language
Fill in `AZURE_LANGUAGE_ENDPOINT` / `AZURE_LANGUAGE_KEY` from an Azure AI
Language resource to get a richer key-phrase list shown to the user. Budget
and purpose extraction from the free-text box works even without this set —
that part uses local keyword/number matching in `azure_language.py`, no key
required.

### Speech
Fill in `AZURE_SPEECH_KEY` / `AZURE_SPEECH_REGION` from an Azure AI Speech
resource. This powers both directions: the mic button (speech-to-text) next
to the query box, and the "Listen to verdict" button (text-to-speech) on the
results page.

### Search
You need an Azure AI Search resource with a `products` index containing
fields like `name`, `brand`, `category`, `price`, `rating`, `description`.
Add to `.env`:
```
AZURE_SEARCH_ENDPOINT=https://your-service.search.windows.net
AZURE_SEARCH_KEY=your-admin-key
AZURE_SEARCH_INDEX=products
```

**Live web fallback** (only kicks in if the catalog has no match): Microsoft
retired the standalone Bing Search API in August 2025, so this uses **Google
Custom Search JSON API** instead (free tier: 100 queries/day):
```
GOOGLE_API_KEY=your-key
GOOGLE_CSE_ID=your-search-engine-id
```

### Decision
No key needed — `decision_engine.py` is a transparent, rule-based scoring
model. If you later want it to *learn* from what users click on rather than
follow a fixed formula, this is the natural place to swap in Azure
Personalizer.

## Files
- `app.py` — routes, form handling, ties all five pillars together
- `decision_engine.py` — PILLAR: Decision — scoring + the YES/MAYBE/NO headline
- `azure_search.py` — PILLAR: Search — catalog query + web fallback
- `azure_vision.py` — PILLAR: Vision — photo captioning
- `azure_language.py` — PILLAR: Language — free-text → budget/purpose/key phrases
- `azure_speech.py` — PILLAR: Speech — speech-to-text + text-to-speech
- `config.py` — reads `.env`, exposes `has_vision()` / `has_language()` /
  `has_search()` / `has_speech()` / `has_web_fallback()` flags used throughout
- `templates/`, `static/` — the UI
