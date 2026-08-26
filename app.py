from flask import Flask, render_template, request, send_from_directory, jsonify, Response
from werkzeug.utils import secure_filename
import os

from decision_engine import calculate_score      # PILLAR: Decision
from azure_vision import analyze_image            # PILLAR: Vision
from azure_language import extract_intent         # PILLAR: Language
from azure_speech import speech_to_text, text_to_speech   # PILLAR: Speech
from azure_search import get_alternatives         # PILLAR: Search

app = Flask(__name__)

UPLOAD_FOLDER = "uploads"
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

ALLOWED_EXTENSIONS = {"jpg", "jpeg", "png", "webp"}


def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/uploads/<path:filename>")
def uploaded_file(filename):
    return send_from_directory(app.config["UPLOAD_FOLDER"], filename)


@app.route("/speech-to-text", methods=["POST"])
def speech_to_text_endpoint():
    """PILLAR: Speech (voice in). Called by the mic button next to the
    'what do you need?' box. Returns a transcript the frontend drops into
    that text box, which then flows into /analyze like typed text would."""
    audio_file = request.files.get("audio")
    if not audio_file:
        return jsonify({"transcript": None, "error": "No audio received"}), 400

    transcript = speech_to_text(audio_file.read(), content_type=audio_file.mimetype or "audio/wav")
    if transcript is None:
        return jsonify({"transcript": None, "error": "Speech-to-text unavailable, or the audio wasn't recognized"})
    return jsonify({"transcript": transcript})


@app.route("/text-to-speech", methods=["POST"])
def text_to_speech_endpoint():
    """PILLAR: Speech (voice out). Called by the 'Listen to verdict' button
    on the results page."""
    data = request.get_json(silent=True) or {}
    text = (data.get("text") or "").strip()
    if not text:
        return jsonify({"error": "No text provided"}), 400

    audio = text_to_speech(text)
    if audio is None:
        return jsonify({"error": "Speech synthesis unavailable"}), 503
    return Response(audio, mimetype="audio/mpeg")


@app.route("/analyze", methods=["POST"])
def analyze():
    file = request.files.get("image")

    filename = None
    vision_result = None

    # ---- Vision: optional photo -> caption + tags ----
    if file and file.filename != "":
        if not allowed_file(file.filename):
            return "Invalid file format. Use JPG, JPEG, PNG or WEBP.", 400

        filename = secure_filename(file.filename)
        filepath = os.path.join(app.config["UPLOAD_FOLDER"], filename)
        file.save(filepath)

        with open(filepath, "rb") as f:
            vision_result = analyze_image(f.read())

    # ---- Manual product details ----
    name = request.form.get("product_name", "").strip() or "Unnamed product"
    brand = request.form.get("brand", "").strip() or "Not specified"
    category = request.form.get("category", "").strip() or "General"

    price_value = request.form.get("price", "").strip()
    try:
        price = int(float(price_value)) if price_value else 0
    except ValueError:
        price = 0

    product = {
        "name": name,
        "brand": brand,
        "category": category,
        "price": price,
        "confidence": vision_result["confidence"] if vision_result and vision_result.get("confidence") else 100,
        "ai_caption": vision_result["caption"] if vision_result else None,
        "ai_tags": vision_result["tags"] if vision_result else [],
    }

    # ---- Language: parse the free-text "what do you need?" query ----
    # (this text may itself have come from the Speech pillar's mic button)
    query_text = request.form.get("query", "").strip()
    intent = extract_intent(query_text)

    # Manual dropdown/number fields always win when the user filled them in;
    # otherwise fall back to what Language picked up from the free-text query.
    budget_value = request.form.get("budget", "").strip()
    try:
        budget = int(float(budget_value)) if budget_value else intent["budget"]
    except ValueError:
        budget = intent["budget"]

    purpose = request.form.get("purpose", "").strip() or intent["purpose"]
    condition = request.form.get("condition", "").strip()

    requirements = {
        "budget": budget,
        "purpose": purpose,
        "condition": condition,
        "query": query_text,
        "key_phrases": intent["key_phrases"],
    }

    # ---- Decision: score + verdict ----
    result = calculate_score(requirements, product)

    # ---- Search: Azure AI Search catalog first, live web search as fallback ----
    alternatives, alternatives_source = get_alternatives(product, requirements)

    # Plain-language sentence the Speech pillar's "Listen to verdict" button will read aloud
    verdict_speech_text = f"{result['headline']}. Score {result['score']} out of 100. " + ". ".join(result["reasons"])

    return render_template(
        "result.html",
        product=product,
        result=result,
        image=filename,
        requirements=requirements,
        alternatives=alternatives,
        alternatives_source=alternatives_source,
        verdict_speech_text=verdict_speech_text,
    )


if __name__ == "__main__":
    app.run(debug=True)
