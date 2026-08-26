"""
PILLAR: Speech

Two directions, both optional (require AZURE_SPEECH_KEY + AZURE_SPEECH_REGION):

  speech_to_text() - transcribes a short voice recording from the mic button
                      next to the "what do you need?" box, so the user can
                      talk instead of type. The transcript is then handed to
                      azure_language.extract_intent() exactly like typed text.

  text_to_speech()  - turns the final verdict into spoken audio for the
                       "Listen to verdict" button on the results page.

If Speech isn't configured, both functions just return None and the
relevant buttons in the UI quietly report that speech isn't available.
"""

import html
import requests
from config import Config


def speech_to_text(audio_bytes, content_type="audio/wav"):
    """
    audio_bytes: raw recorded audio (e.g. from the browser's MediaRecorder)
    content_type: the audio's mime type, e.g. "audio/wav" or "audio/webm"
    Returns the transcript string, or None if unavailable / unrecognized.
    """
    if not Config.has_speech() or not audio_bytes:
        return None

    url = f"https://{Config.AZURE_SPEECH_REGION}.stt.speech.microsoft.com/speech/recognition/conversation/cognitiveservices/v1"
    params = {"language": "en-US"}
    headers = {
        "Ocp-Apim-Subscription-Key": Config.AZURE_SPEECH_KEY,
        "Content-Type": content_type,
        "Accept": "application/json",
    }

    try:
        response = requests.post(url, params=params, headers=headers, data=audio_bytes, timeout=15)
        response.raise_for_status()
        data = response.json()
        if data.get("RecognitionStatus") == "Success":
            return data.get("DisplayText")
        return None
    except Exception:
        return None


def text_to_speech(text, voice="en-US-JennyNeural"):
    """
    text: the sentence(s) to speak, e.g. the verdict headline + reasons.
    Returns raw MP3 bytes, or None if unavailable.
    """
    if not Config.has_speech() or not text:
        return None

    url = f"https://{Config.AZURE_SPEECH_REGION}.tts.speech.microsoft.com/cognitiveservices/v1"
    headers = {
        "Ocp-Apim-Subscription-Key": Config.AZURE_SPEECH_KEY,
        "Content-Type": "application/ssml+xml",
        "X-Microsoft-OutputFormat": "audio-16khz-64kbitrate-mono-mp3",
    }
    safe_text = html.escape(text)
    ssml = (
        "<speak version='1.0' xml:lang='en-US'>"
        f"<voice xml:lang='en-US' xml:gender='Female' name='{voice}'>{safe_text}</voice>"
        "</speak>"
    )

    try:
        response = requests.post(url, headers=headers, data=ssml.encode("utf-8"), timeout=15)
        response.raise_for_status()
        return response.content
    except Exception:
        return None
