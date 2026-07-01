from flask import Flask, request, jsonify
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from dotenv import load_dotenv
from groq import Groq

import uuid
import os
import json
import re
from datetime import datetime

load_dotenv()

app = Flask(__name__)

client = Groq(api_key=os.getenv("GROQ_API_KEY"))

limiter = Limiter(
    get_remote_address,
    app=app,
    default_limits=[],
    storage_uri="memory://",
)

LOG_FILE = "audit_log.json"
submissions = {}


def load_log():
    if not os.path.exists(LOG_FILE):
        return []

    try:
        with open(LOG_FILE, "r") as file:
            return json.load(file)
    except json.JSONDecodeError:
        return []


def save_log(entries):
    with open(LOG_FILE, "w") as file:
        json.dump(entries, file, indent=4)


def add_log_entry(entry):
    entries = load_log()
    entries.append(entry)
    save_log(entries)


def classify_with_groq(text):
    prompt = f"""
You are an AI content detector for a creative writing platform.

Return ONLY valid JSON using this exact format:
{{
  "attribution": "likely_ai",
  "confidence": 0.85,
  "reason": "One short sentence explaining the decision."
}}

Allowed attribution values:
- likely_ai
- likely_human
- uncertain

A confidence closer to 1 means stronger confidence in your attribution.

Text:
{text}
"""

    try:
        completion = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[{"role": "user", "content": prompt}],
            temperature=0
        )

        result = completion.choices[0].message.content
        parsed = json.loads(result)

        return {
            "attribution": parsed.get("attribution", "uncertain"),
            "confidence": float(parsed.get("confidence", 0.5)),
            "reason": parsed.get("reason", "No reason provided.")
        }

    except Exception:
        return {
            "attribution": "uncertain",
            "confidence": 0.5,
            "reason": "Groq signal failed or returned unclear output."
        }


def stylometric_score(text):
    sentences = re.split(r"[.!?]+", text)
    sentences = [s.strip() for s in sentences if s.strip()]

    words = re.findall(r"\b\w+\b", text.lower())
    word_count = len(words)

    if word_count == 0 or len(sentences) == 0:
        return 0.5

    sentence_lengths = [
        len(re.findall(r"\b\w+\b", sentence))
        for sentence in sentences
    ]

    avg_length = sum(sentence_lengths) / len(sentence_lengths)

    variance = sum(
        (length - avg_length) ** 2 for length in sentence_lengths
    ) / len(sentence_lengths)

    unique_words = len(set(words))
    type_token_ratio = unique_words / word_count

    punctuation_count = len(re.findall(r"[!?;:,.]", text))
    punctuation_density = punctuation_count / max(word_count, 1)

    ai_score = 0

    if variance < 8:
        ai_score += 0.35

    if type_token_ratio < 0.55:
        ai_score += 0.35

    if punctuation_density < 0.12:
        ai_score += 0.30

    return round(min(ai_score, 1.0), 2)


def combine_scores(llm_score, style_score):
    return round((0.70 * llm_score) + (0.30 * style_score), 2)


def determine_attribution(final_score):
    if final_score >= 0.70:
        return "likely_ai"
    elif final_score <= 0.39:
        return "likely_human"
    else:
        return "uncertain"


def generate_label(attribution):
    if attribution == "likely_ai":
        return (
            "This content shows strong signs of being AI-generated. "
            "This label is based on multiple detection signals and may be appealed by the creator."
        )

    if attribution == "likely_human":
        return (
            "This content shows strong signs of being human-written. "
            "Detection systems are not perfect, but this submission did not show strong AI-generation patterns."
        )

    return (
        "This content could not be confidently classified as AI-generated or human-written. "
        "Because the result is uncertain, no strong attribution claim is being made."
    )


@app.route("/")
def home():
    return jsonify({
        "message": "Provenance Guard API is running!"
    })


@app.route("/submit", methods=["POST"])
@limiter.limit("10 per minute;100 per day")
def submit():
    data = request.get_json()

    creator_id = data.get("creator_id")
    text = data.get("text")

    if not creator_id or not text:
        return jsonify({"error": "creator_id and text are required"}), 400

    content_id = str(uuid.uuid4())

    groq_result = classify_with_groq(text)

    llm_score = groq_result["confidence"]

    if groq_result["attribution"] == "likely_human":
        llm_score = 1 - llm_score
    elif groq_result["attribution"] == "uncertain":
        llm_score = 0.5

    style_score = stylometric_score(text)
    final_score = combine_scores(llm_score, style_score)
    attribution = determine_attribution(final_score)
    label = generate_label(attribution)

    submissions[content_id] = {
        "content_id": content_id,
        "creator_id": creator_id,
        "text": text,
        "attribution": attribution,
        "confidence": final_score,
        "llm_score": round(llm_score, 2),
        "stylometric_score": style_score,
        "label": label,
        "status": "classified"
    }

    log_entry = {
        "event_type": "classification",
        "content_id": content_id,
        "creator_id": creator_id,
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "attribution": attribution,
        "confidence": final_score,
        "llm_score": round(llm_score, 2),
        "stylometric_score": style_score,
        "groq_reason": groq_result["reason"],
        "status": "classified"
    }

    add_log_entry(log_entry)

    return jsonify(submissions[content_id])


@app.route("/appeal", methods=["POST"])
def appeal():
    data = request.get_json()

    content_id = data.get("content_id")
    creator_reasoning = data.get("creator_reasoning")

    if not content_id or not creator_reasoning:
        return jsonify({
            "error": "content_id and creator_reasoning are required"
        }), 400

    if content_id not in submissions:
        return jsonify({
            "error": "content_id not found. Appeal must use a content_id from this running session."
        }), 404

    submissions[content_id]["status"] = "under_review"
    submissions[content_id]["appeal_reasoning"] = creator_reasoning

    log_entry = {
        "event_type": "appeal",
        "content_id": content_id,
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "creator_reasoning": creator_reasoning,
        "status": "under_review"
    }

    add_log_entry(log_entry)

    return jsonify({
        "message": "Appeal received",
        "content_id": content_id,
        "status": "under_review"
    })


@app.route("/log")
def get_log():
    return jsonify({
        "entries": load_log()
    })


if __name__ == "__main__":
    app.run(debug=True)