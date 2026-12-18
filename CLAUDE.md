# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project

영어 단어장 (English vocabulary app): a single-user, no-login Flask app. Save a word + meaning, generate AI example sentences for a word, and take an AI-generated multiple-choice quiz from saved words. See `PRD.md` for the full spec (in Korean) — it defines scope, the 3-stage build plan, and the data shape; check it before changing behavior.

## Running

```
pip install -r requirements.txt
python app.py
```

Serves at `http://127.0.0.1:5000`. No test suite exists.

Requires a `.env` file (gitignored) with `OPENROUTER_API_KEY=...` and optionally `OPENROUTER_MODEL=...` (defaults to `nvidia/nemotron-3.5-lightning:free`, an OpenRouter free-tier model). Set `MOCK_AI=1` to use canned fake responses instead of calling OpenRouter — use this while iterating to avoid burning free-tier call quota.

## Architecture

Three files hold all the logic:

- **`app.py`** — Flask routes and `words.json` persistence (flat JSON file, no DB). Each word record: `{id, word, meaning, examples: [{en, ko}], created_at}`. `GET /api/words` returns newest-first (reversed on read, not on write). IDs are millisecond timestamps generated at insert time.
- **`ai.py`** — all OpenRouter calls go through here; nothing elsewhere touches the API key or the model endpoint. Builds prompts (`example_prompt`, `quiz_prompt`) that force the model to return a bare JSON array (no code fences), then parses/validates that output (`parse_examples`, `parse_quiz`), raising `AIError` on any malformed response so routes can turn it into a user-facing 502. `mock()` supplies the `MOCK_AI=1` fake responses and must stay shaped like real parsed output.
- **`static/index.html` + `static/app.js`** — single-page vanilla JS frontend, no build step. Talks to the Flask API via `fetch`; renders word list, example-sentence buttons, and quiz UI. DOM is built with `createElement`/`textContent`, not `innerHTML`, to avoid XSS from user-entered words/meanings — keep new rendering code consistent with that.

Quiz generation requires at least 3 saved words (`/api/quiz` returns 400 otherwise) and only sends the 10 most recent words to the model.

## Rules

- API 키는 `.env`에서만 읽는다 (`ai.py`의 `os.getenv("OPENROUTER_API_KEY")`). `static/` 폴더의 html·js 파일에는 절대 쓰지 않는다.

## Code review subagent

`.claude/agents/code-reviewer.md` defines a read-only Korean-language reviewer (Read/Grep/Glob only) that specifically checks: the API key never leaks outside `app.py`/`ai.py` (including into `static/`), AI-call failures produce user-facing error messages, and the frontend avoids `innerHTML` injection of user input. Keep these invariants in mind when editing `ai.py` or `static/app.js`.
