"""OpenRouter 호출 모듈. API 키는 서버(.env)에서만 읽는다."""
import json
import os

import requests
from dotenv import load_dotenv

load_dotenv()

MODEL = os.getenv("OPENROUTER_MODEL", "google/gemma-4-31b-it:free")
URL = "https://openrouter.ai/api/v1/chat/completions"


class AIError(Exception):
    pass


def ask(prompt: str) -> str:
    if os.getenv("MOCK_AI") == "1":  # 테스트용 가짜 응답 (무료 호출 횟수 절약)
        return mock(prompt)
    key = os.getenv("OPENROUTER_API_KEY")
    if not key:
        raise AIError("서버에 OPENROUTER_API_KEY가 설정되지 않았습니다. .env를 확인하세요.")
    try:
        r = requests.post(
            URL,
            headers={"Authorization": f"Bearer {key}"},
            json={"model": MODEL, "messages": [{"role": "user", "content": prompt}]},
            timeout=45,
        )
    except requests.RequestException:
        raise AIError("AI 서버에 연결하지 못했습니다.")
    if r.status_code != 200:
        raise AIError(f"AI 호출 실패 (HTTP {r.status_code}). 잠시 후 다시 시도하세요.")
    try:
        return r.json()["choices"][0]["message"]["content"].strip()
    except (KeyError, IndexError, ValueError):
        raise AIError("AI 응답 형식이 올바르지 않습니다.")


def example_prompt(word: str, meaning: str) -> str:
    return (
        f"영어 단어 '{word}'(뜻: {meaning})를 쓴 쉬운 영어 예문 2개를 만들고, "
        "각 예문 아래에 한국어 번역을 붙여라. 다른 설명은 쓰지 마라."
    )


def quiz_prompt(words: list) -> str:
    listing = ", ".join(f"{w['word']}({w['meaning']})" for w in words)
    return (
        f"다음 단어들로 객관식 퀴즈 3문제를 만들어라: {listing}\n"
        "보기는 4개씩이다. 반드시 JSON 배열만 출력하라(코드블록 금지). 형식: "
        '[{"question": "...", "choices": ["..","..","..",".."], "answer": 0}] '
        "answer는 정답 보기의 0부터 시작하는 번호다."
    )


def parse_quiz(text: str) -> list:
    text = text.strip()
    if text.startswith("```"):
        text = text.strip("`")
        text = text[text.find("["):]
    start, end = text.find("["), text.rfind("]")
    try:
        quiz = json.loads(text[start : end + 1])
        for q in quiz:
            assert q["question"] and len(q["choices"]) >= 2 and 0 <= int(q["answer"]) < len(q["choices"])
        return quiz
    except (ValueError, KeyError, TypeError, AssertionError):
        raise AIError("퀴즈 형식을 읽지 못했습니다. 다시 시도하세요.")


def mock(prompt: str) -> str:
    if "JSON" in prompt:
        return json.dumps(
            [
                {"question": f"[가짜] 문제 {i}: 'apple'의 뜻은?", "choices": ["사과", "바나나", "포도", "귤"], "answer": 0}
                for i in (1, 2, 3)
            ],
            ensure_ascii=False,
        )
    return "[가짜 응답] I eat an apple every day.\n나는 매일 사과를 먹는다."
