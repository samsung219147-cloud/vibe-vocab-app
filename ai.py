"""OpenRouter 호출 모듈. API 키는 서버(.env)에서만 읽는다."""
import json
import os

import requests
from dotenv import load_dotenv

load_dotenv()

MODEL = os.getenv("OPENROUTER_MODEL", "nvidia/nemotron-3.5-lightning:free")
URL = "https://openrouter.ai/api/v1/chat/completions"
RETRY_MSG = "잠시 후 다시 시도해 주세요."


class AIError(Exception):
    pass


def ask(prompt: str) -> str:
    if os.getenv("MOCK_AI") == "1":  # 테스트용 가짜 응답 (무료 호출 횟수 절약)
        return mock(prompt)
    key = os.getenv("OPENROUTER_API_KEY")
    if not key:
        raise AIError("서버에 API 키가 설정되지 않았습니다. " + RETRY_MSG)
    try:
        r = requests.post(
            URL,
            headers={"Authorization": f"Bearer {key}"},
            json={"model": MODEL, "messages": [{"role": "user", "content": prompt}]},
            timeout=45,
        )
        if r.status_code != 200:
            raise AIError(f"AI 호출에 실패했습니다(HTTP {r.status_code}). " + RETRY_MSG)
        return r.json()["choices"][0]["message"]["content"].strip()
    except requests.RequestException:
        raise AIError("AI 서버에 연결하지 못했습니다. " + RETRY_MSG)
    except (KeyError, IndexError, ValueError, TypeError):
        raise AIError("AI 응답 형식이 올바르지 않습니다. " + RETRY_MSG)


def _json_array(text: str):
    start, end = text.find("["), text.rfind("]")
    if start < 0 or end < 0:
        raise ValueError("no array")
    return json.loads(text[start : end + 1])


def example_prompt(word: str, meaning: str) -> str:
    return (
        f"영어 단어 '{word}'(뜻: {meaning})를 쓴 쉬운 영어 예문 2개를 만들어라. "
        "반드시 JSON 배열만 출력하라(코드블록 금지). "
        '형식: [{"en": "영어 예문", "ko": "한국어 번역"}]'
    )


def parse_examples(text: str) -> list:
    try:
        items = _json_array(text)
        result = [{"en": str(i["en"]), "ko": str(i["ko"])} for i in items]
        if not result:
            raise ValueError("empty")
        return result[:2]
    except (ValueError, KeyError, TypeError):
        raise AIError("예문 형식을 읽지 못했습니다. " + RETRY_MSG)


def quiz_prompt(words: list) -> str:
    listing = ", ".join(f"{w['word']}({w['meaning']})" for w in words)
    return (
        f"다음 단어들로 4지선다 퀴즈 3문제를 만들어라: {listing}\n"
        "반드시 JSON 배열만 출력하라(코드블록 금지). 형식: "
        '[{"question": "...", "choices": ["..","..","..",".."], "answer": 0}] '
        "answer는 정답 보기의 0부터 시작하는 번호다."
    )


def parse_quiz(text: str) -> list:
    try:
        quiz = _json_array(text)
        for q in quiz:
            assert q["question"] and len(q["choices"]) >= 2 and 0 <= int(q["answer"]) < len(q["choices"])
        if not quiz:
            raise ValueError("empty")
        return quiz[:3]
    except (ValueError, KeyError, TypeError, AssertionError):
        raise AIError("퀴즈 형식을 읽지 못했습니다. " + RETRY_MSG)


def mock(prompt: str) -> str:
    if "퀴즈" in prompt:
        return json.dumps(
            [
                {"question": f"[가짜] 문제 {i}: 'apple'의 뜻은?", "choices": ["사과", "바나나", "포도", "귤"], "answer": 0}
                for i in (1, 2, 3)
            ],
            ensure_ascii=False,
        )
    return json.dumps(
        [
            {"en": "[가짜 응답] I eat an apple every day.", "ko": "나는 매일 사과를 먹는다."},
            {"en": "[가짜 응답] She gave me a red apple.", "ko": "그녀는 나에게 빨간 사과를 주었다."},
        ],
        ensure_ascii=False,
    )
