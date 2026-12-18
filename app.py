import json
import os
import time
from datetime import datetime

from flask import Flask, jsonify, request, send_from_directory

import ai

BASE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(BASE, "words.json")

app = Flask(__name__, static_folder=os.path.join(BASE, "static"))


def load_words():
    if not os.path.exists(DATA):
        return []
    with open(DATA, encoding="utf-8") as f:
        return json.load(f)


def save_words(words):
    with open(DATA, "w", encoding="utf-8") as f:
        json.dump(words, f, ensure_ascii=False, indent=2)


@app.get("/")
def index():
    return send_from_directory(app.static_folder, "index.html")


@app.get("/api/words")
def list_words():
    return jsonify(list(reversed(load_words())))  # 최신순


@app.post("/api/words")
def add_word():
    body = request.get_json(silent=True) or {}
    word = (body.get("word") or "").strip()
    meaning = (body.get("meaning") or "").strip()
    if not word or not meaning:
        return jsonify(error="단어와 뜻을 모두 입력하세요."), 400
    if len(word) > 50 or len(meaning) > 50:
        return jsonify(error="단어와 뜻은 각각 50자 이하로 입력하세요."), 400
    words = load_words()
    item = {
        "id": str(int(time.time() * 1000)),
        "word": word,
        "meaning": meaning,
        "examples": [],
        "created_at": datetime.now().isoformat(timespec="seconds"),
    }
    words.append(item)
    save_words(words)
    return jsonify(item), 201


@app.delete("/api/words/<word_id>")
def delete_word(word_id):
    words = [w for w in load_words() if w["id"] != word_id]
    save_words(words)
    return jsonify(ok=True)


@app.post("/api/words/<word_id>/examples")
def make_examples(word_id):
    words = load_words()
    item = next((w for w in words if w["id"] == word_id), None)
    if item is None:
        return jsonify(error="단어를 찾을 수 없습니다."), 404
    try:
        item["examples"] = ai.parse_examples(ai.ask(ai.example_prompt(item["word"], item["meaning"])))
    except ai.AIError as e:
        return jsonify(error=str(e)), 502
    save_words(words)
    return jsonify(item)


@app.post("/api/quiz")
def make_quiz():
    words = load_words()
    if len(words) < 3:
        return jsonify(error="퀴즈는 단어를 3개 이상 저장해야 풀 수 있어요."), 400
    try:
        quiz = ai.parse_quiz(ai.ask(ai.quiz_prompt(words[-10:])))
    except ai.AIError as e:
        return jsonify(error=str(e)), 502
    return jsonify(quiz)


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
