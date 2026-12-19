"""Optional LLM provider switch. The LLM may only REPHRASE an already computed, grounded
rationale; it never sees raw logs beyond the template text and never decides anything.
Default provider is `none` -> fully offline. Keys are read from env/.env and never logged."""
from __future__ import annotations

import json
import urllib.request
from typing import Callable, Optional

from app.core.config import setting

PROMPT = ("Rephrase the following teacher-facing explanation in clear, friendly {lang} for a teacher. "
          "Keep every quoted phrase exactly, keep the competence id, do not add numbers, quotes, facts or ids. "
          "Return only the rephrased text.\n\n{text}")


def provider_name() -> str:
    return (setting("LLM_PROVIDER", "none") or "none").strip().lower()


def is_offline() -> bool:
    name = provider_name()
    key = {"gemini": "GEMINI_API_KEY", "anthropic": "ANTHROPIC_API_KEY", "groq": "GROQ_API_KEY",
           "openai": "OPENAI_API_KEY"}.get(name)
    return name == "none" or not key or not setting(key)


def _post(url: str, headers: dict, body: dict) -> dict:
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers={"content-type": "application/json", **headers})
    with urllib.request.urlopen(req, timeout=15) as resp:  # noqa: S310 - fixed provider URLs
        return json.loads(resp.read())


def _call(text: str, lang: str) -> Optional[str]:
    name = provider_name()
    prompt = PROMPT.format(lang="German" if lang == "de" else "English", text=text)
    try:
        if name == "anthropic":
            r = _post("https://api.anthropic.com/v1/messages",
                      {"x-api-key": setting("ANTHROPIC_API_KEY"), "anthropic-version": "2023-06-01"},
                      {"model": "claude-haiku-5-5", "max_tokens": 300, "messages": [{"role": "user", "content": prompt}]})
            return r["content"][0]["text"].strip()
        if name == "gemini":
            key = setting("GEMINI_API_KEY")
            r = _post(f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent?key={key}",
                      {}, {"contents": [{"parts": [{"text": prompt}]}]})
            return r["candidates"][0]["content"]["parts"][0]["text"].strip()
        if name in ("groq", "openai"):
            url = ("https://api.groq.com/openai/v1/chat/completions" if name == "groq"
                   else "https://api.openai.com/v1/chat/completions")
            model = "llama-3.1-8b-instant" if name == "groq" else "gpt-4o-mini"
            key = setting("GROQ_API_KEY" if name == "groq" else "OPENAI_API_KEY")
            r = _post(url, {"authorization": f"Bearer {key}"},
                      {"model": model, "messages": [{"role": "user", "content": prompt}], "max_tokens": 300})
            return r["choices"][0]["message"]["content"].strip()
    except Exception:  # network/key errors -> template fallback, never crash, never log the key
        return None
    return None


def get_paraphraser() -> Optional[Callable[[str, str], Optional[str]]]:
    return None if is_offline() else _call
