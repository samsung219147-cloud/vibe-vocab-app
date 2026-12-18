import json
import os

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
    return jsonify(load_words())


@app.post("/api/words")
def add_word():
    body = request.get_json(silent=True) or {}
    word = (body.get("word") or "").strip()
    meaning = (body.get("meaning") or "").strip()
    if not word or not meaning:
        return jsonify(error="단어와 뜻을 모두 입력하세요."), 400
    words = load_words()
    new_id = max([w["id"] for w in words], default=0) + 1
    item = {"id": new_id, "word": word, "meaning": meaning, "examples": ""}
    words.append(item)
    save_words(words)
    return jsonify(item), 201


@app.delete("/api/words/<int:word_id>")
def delete_word(word_id):
    words = [w for w in load_words() if w["id"] != word_id]
    save_words(words)
    return jsonify(ok=True)


@app.post("/api/words/<int:word_id>/example")
def make_example(word_id):
    words = load_words()
    item = next((w for w in words if w["id"] == word_id), None)
    if item is None:
        return jsonify(error="단어를 찾을 수 없습니다."), 404
    try:
        item["examples"] = ai.ask(ai.example_prompt(item["word"], item["meaning"]))
    except ai.AIError as e:
        return jsonify(error=str(e)), 502
    save_words(words)
    return jsonify(item)


@app.post("/api/quiz")
def make_quiz():
    words = load_words()
    if not words:
        return jsonify(error="먼저 단어를 저장하세요."), 400
    try:
        quiz = ai.parse_quiz(ai.ask(ai.quiz_prompt(words[:10])))
    except ai.AIError as e:
        return jsonify(error=str(e)), 502
    return jsonify(quiz)


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
