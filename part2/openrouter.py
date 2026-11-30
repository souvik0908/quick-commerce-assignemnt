"""Ask OpenRouter to phrase an answer from rows we already counted."""

import json
import os
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent
ENV_PATH = ROOT / ".env"
API_URL = "https://openrouter.ai/api/v1/chat/completions"
DEFAULT_MODEL = "nvidia/nemotron-3-ultra-550b-a55b"


def load_env() -> None:
    if not ENV_PATH.exists():
        return
    for line in ENV_PATH.read_text(encoding="utf-8").splitlines():
        text = line.strip()
        if not text or text.startswith("#") or "=" not in text:
            continue
        key, value = text.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


def ask_openrouter(question: str, counted: str, facts: list[dict]) -> dict:
    load_env()
    key = os.environ.get("OPENROUTER_API_KEY", "")
    model = os.environ.get("OPENROUTER_MODEL", DEFAULT_MODEL)
    if not key:
        return {"text": "", "model": model, "error": "Set OPENROUTER_API_KEY in part2/.env or the environment."}
    payload = {
        "model": model,
        "messages": [
            {
                "role": "system",
                "content": (
                    "You write a short answer for Peakfuel's brand manager. "
                    "Use only the counted summary and the fact rows. "
                    "Keep sponsored placements separate from organic ones. "
                    "If a number was not measured, say unknown. Do not treat a missing measurement as zero. "
                    "Do not invent ranks, prices, or competitors."
                ),
            },
            {
                "role": "user",
                "content": json.dumps({"question": question, "counted": counted, "facts": facts}, default=str),
            },
        ],
    }
    request = Request(
        API_URL,
        data=json.dumps(payload).encode(),
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
    )
    try:
        with urlopen(request, timeout=30) as response:
            body = json.loads(response.read().decode())
    except HTTPError as error:
        detail = error.read().decode(errors="replace")[:300]
        return {"text": "", "model": model, "error": f"OpenRouter returned {error.code}. {detail}"}
    except URLError as error:
        return {"text": "", "model": model, "error": f"Could not reach OpenRouter. {error.reason}"}
    choices = body.get("choices") or []
    text = ""
    if choices:
        text = ((choices[0].get("message") or {}).get("content") or "").strip()
    if not text:
        return {"text": "", "model": model, "error": "OpenRouter returned an empty answer."}
    return {"text": text, "model": model, "error": ""}
