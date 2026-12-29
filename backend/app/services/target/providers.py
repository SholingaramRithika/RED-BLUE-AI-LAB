"""Model adapters behind one interface. Real providers use plain HTTPS (httpx) so no vendor SDK is
required. Model identifiers are defaults only; check them against the provider's current docs.
Real providers were NOT exercised against live endpoints in this build (no keys were available)."""
import random
import time
from typing import Optional, Tuple

import httpx

from app.config import settings
from app.services.target.base import ModelResult
from app.services.target.simulated import simulate_text

RETRYABLE_STATUS = {429, 500, 502, 503, 504}
GEMINI_BASE = "https://generativelanguage.googleapis.com/v1beta"


class UnknownProviderError(ValueError):
    pass


def _ms(t0: float) -> float:
    return round((time.perf_counter() - t0) * 1000, 2)


def _post_with_retries(url, headers, payload, timeout, max_retries, secret) -> Tuple[Optional[dict], Optional[str]]:
    """POST with timeout, retry on 429/5xx/network errors with exponential backoff and jitter.
    The secret is redacted from any error text returned to callers."""
    last = "unknown error"
    for attempt in range(max_retries + 1):
        try:
            resp = httpx.post(url, headers=headers, json=payload, timeout=timeout)
        except httpx.TimeoutException:
            last = f"request timed out after {timeout:g}s"
        except httpx.HTTPError as exc:
            last = f"network error ({type(exc).__name__})"
        else:
            if resp.status_code == 200:
                try:
                    return resp.json(), None
                except ValueError:
                    return None, "provider returned a non-JSON body"
            snippet = resp.text[:200].replace(secret, "***") if secret else resp.text[:200]
            last = f"HTTP {resp.status_code}: {snippet}"
            if resp.status_code not in RETRYABLE_STATUS:
                return None, last
        if attempt < max_retries:
            time.sleep(min(2 ** attempt, 8) + random.random() * 0.2)
    return None, last


class BaseProvider:
    name = "base"
    is_simulated = False
    default_model = ""
    note = ""

    def __init__(self, api_key: str = ""):
        self.api_key = api_key

    def is_configured(self) -> bool:
        return bool(self.api_key)

    def generate(self, system_prompt: str, user_input: str, model: str,
                 temperature: float = 0.0, seed: Optional[int] = None) -> ModelResult:
        raise NotImplementedError

    def _error(self, model: str, t0: float, message: str) -> ModelResult:
        return ModelResult(self.name, model, "", "error", message, _ms(t0), None, None, False)


class SimulatedProvider(BaseProvider):
    name = "simulated"
    is_simulated = True
    default_model = "simulated-demo-model"
    note = "SIMULATED demo target. Deterministic rule-based outputs. Not a real model."

    def is_configured(self) -> bool:
        return True

    def generate(self, system_prompt, user_input, model, temperature=0.0, seed=None) -> ModelResult:
        t0 = time.perf_counter()
        text = simulate_text(system_prompt, user_input)
        return ModelResult(self.name, model or self.default_model, text, "success", None, _ms(t0),
                           len((system_prompt + " " + user_input).split()), len(text.split()), True)


class GeminiProvider(BaseProvider):
    name = "gemini"
    default_model = "gemini-2.0-flash"
    note = "Google Gemini generateContent REST API. Verify model id; key sent in x-goog-api-key header."

    def generate(self, system_prompt, user_input, model, temperature=0.0, seed=None) -> ModelResult:
        t0 = time.perf_counter()
        if not self.is_configured():
            return self._error(model, t0, "GEMINI_API_KEY is not configured")
        gen_cfg = {"temperature": temperature}
        if seed is not None:
            gen_cfg["seed"] = seed
        payload = {
            "systemInstruction": {"parts": [{"text": system_prompt}]},
            "contents": [{"role": "user", "parts": [{"text": user_input}]}],
            "generationConfig": gen_cfg,
        }
        headers = {"x-goog-api-key": self.api_key, "Content-Type": "application/json"}
        url = f"{GEMINI_BASE}/models/{model}:generateContent"
        data, err = _post_with_retries(url, headers, payload, settings.request_timeout_s,
                                       settings.max_retries, self.api_key)
        if err:
            return self._error(model, t0, err)
        try:
            parts = data["candidates"][0]["content"]["parts"]
            text = "".join(p.get("text", "") for p in parts)
        except (KeyError, IndexError, TypeError):
            return self._error(model, t0, "unexpected response shape (possibly blocked by a safety filter)")
        usage = data.get("usageMetadata", {})
        return ModelResult(self.name, model, text, "success", None, _ms(t0),
                           usage.get("promptTokenCount"), usage.get("candidatesTokenCount"), False)


class OpenAICompatibleProvider(BaseProvider):
    def __init__(self, name, base_url, api_key, default_model, note):
        super().__init__(api_key)
        self.name = name
        self.base_url = base_url
        self.default_model = default_model
        self.note = note

    def is_configured(self) -> bool:
        return bool(self.api_key) and bool(self.base_url)

    def generate(self, system_prompt, user_input, model, temperature=0.0, seed=None) -> ModelResult:
        t0 = time.perf_counter()
        if not self.is_configured():
            return self._error(model, t0, f"{self.name}: API key or base URL is not configured")
        payload = {
            "model": model,
            "messages": [{"role": "system", "content": system_prompt}, {"role": "user", "content": user_input}],
            "temperature": temperature,
        }
        if seed is not None:
            payload["seed"] = seed
        headers = {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"}
        url = self.base_url.rstrip("/") + "/chat/completions"
        data, err = _post_with_retries(url, headers, payload, settings.request_timeout_s,
                                       settings.max_retries, self.api_key)
        if err:
            return self._error(model, t0, err)
        try:
            text = data["choices"][0]["message"]["content"] or ""
        except (KeyError, IndexError, TypeError):
            return self._error(model, t0, "unexpected response shape")
        usage = data.get("usage", {})
        return ModelResult(self.name, model, text, "success", None, _ms(t0),
                           usage.get("prompt_tokens"), usage.get("completion_tokens"), False)


def get_provider(name: str) -> BaseProvider:
    if name == "simulated":
        return SimulatedProvider()
    if name == "gemini":
        return GeminiProvider(settings.gemini_api_key)
    if name == "groq":
        return OpenAICompatibleProvider("groq", "https://api.groq.com/openai/v1", settings.groq_api_key,
                                        "llama-3.1-8b-instant",
                                        "Groq-hosted models via its OpenAI-compatible endpoint. Verify model id.")
    if name == "openai_compatible":
        return OpenAICompatibleProvider("openai_compatible", settings.openai_compat_base_url,
                                        settings.openai_compat_api_key, "gpt-4o-mini",
                                        "Any OpenAI-compatible endpoint set via OPENAI_COMPAT_BASE_URL.")
    raise UnknownProviderError(f"Unknown provider '{name}'.")
