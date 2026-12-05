"""Talks to the language model through OpenRouter.

One job: send a prompt, get back JSON in the shape we asked for. If the
reply is malformed or the call fails, it retries once, then raises
ServiceDown. The key is sent only to OpenRouter and is never logged.

A prompt may come in two parts, (rules, details). The rules are marked for
caching: they are the same for every learner, so after the first call
OpenRouter serves them from its cache for about a twentieth of the price.
"""

import json
import threading
import time

import httpx

from app.config import Settings
from app.providers.errors import DailyCap, ServiceDown

TIMEOUT_SECONDS = 60


class OpenRouter:
    def __init__(self, settings: Settings):
        self.settings = settings
        self.url = settings.llm_base_url.rstrip("/") + "/chat/completions"
        self._day = ""
        self._calls_today = 0
        self._lock = threading.Lock()
        # Token counts of the latest call and of all calls since the app
        # started, including how many came from the cache. Never any text.
        self.last_usage: dict = {}
        self.usage_totals = {"calls": 0, "prompt": 0, "cached": 0, "cache_written": 0, "output": 0}

    def _count_call(self) -> None:
        """Counts every paid model call, including retries. This is the app's
        own ceiling; the spending limit set on the key is the real guard."""
        today = time.strftime("%Y-%m-%d", time.gmtime())
        with self._lock:
            if today != self._day:
                self._day, self._calls_today = today, 0
            if self._calls_today >= self.settings.daily_model_call_cap:
                raise DailyCap()
            self._calls_today += 1

    def ask_json(
        self, prompt: str | tuple[str, str], schema: dict, name: str, light: bool = False
    ) -> dict:
        """The model's answer as a dictionary that matches `schema`.

        `prompt` is the whole prompt, or (rules, details) to cache the rules.
        `light` asks for the lightest thinking level. It is used for writing
        tasks where nothing is being judged, to keep the wait short."""
        if isinstance(prompt, tuple):
            rules, details = prompt
            content = [
                {"type": "text", "text": rules, "cache_control": {"type": "ephemeral"}},
                {"type": "text", "text": details},
            ]
        else:
            content = prompt
        body = {
            "model": self.settings.llm_model,
            "messages": [{"role": "user", "content": content}],
            "max_tokens": 6000,
            "response_format": {
                "type": "json_schema",
                "json_schema": {"name": name, "strict": True, "schema": schema},
            },
        }
        if self.settings.llm_model.startswith("anthropic/"):
            # OpenRouter can send a Claude call to several hosts, each with its
            # own cache, so caching hit only every other call. Prefer one host;
            # the others still take over if it is down.
            body["provider"] = {"order": ["anthropic"], "allow_fallbacks": True}
        if light or not self.settings.llm_thinking:
            # The model thinks before answering. Some models do not allow
            # thinking to be switched off, so "off" asks for the lightest level.
            body["reasoning"] = {"effort": "low"}
        headers = {
            "Authorization": "Bearer " + self.settings.openrouter_api_key,
            "X-OpenRouter-Title": "Samjhao",
        }

        detail = ""
        for _attempt in (1, 2):
            self._count_call()
            try:
                reply = httpx.post(self.url, json=body, headers=headers, timeout=TIMEOUT_SECONDS)
                if reply.status_code != 200:
                    detail = f"HTTP {reply.status_code}"
                    continue
                data = reply.json()
                answer = _parse(data["choices"][0]["message"]["content"])
                _check_required(answer, schema)
                self._note_usage(name, data.get("usage") or {})
                return answer
            except (httpx.HTTPError, KeyError, IndexError, TypeError, ValueError) as error:
                detail = type(error).__name__
        raise ServiceDown("judging", detail)

    def _note_usage(self, name: str, usage: dict) -> None:
        details = usage.get("prompt_tokens_details") or {}
        last = {
            "call": name,
            "prompt": int(usage.get("prompt_tokens") or 0),
            "cached": int(details.get("cached_tokens") or 0),
            "cache_written": int(details.get("cache_write_tokens") or 0),
            "output": int(usage.get("completion_tokens") or 0),
        }
        with self._lock:
            self.last_usage = last
            self.usage_totals["calls"] += 1
            for key in ("prompt", "cached", "cache_written", "output"):
                self.usage_totals[key] += last[key]


def _parse(text: str) -> dict:
    """The JSON object inside a reply, even if wrapped in a code fence."""
    text = (text or "").strip()
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end < 0:
        raise ValueError("no JSON object in the reply")
    answer = json.loads(text[start : end + 1])
    if not isinstance(answer, dict):
        raise ValueError("the reply is not a JSON object")
    return answer


def _check_required(answer: dict, schema: dict) -> None:
    missing = [name for name in schema.get("required", []) if name not in answer]
    if missing:
        raise ValueError("the reply is missing: " + ", ".join(missing))
